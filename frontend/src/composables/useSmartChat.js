import { computed, ref } from 'vue'

import {
  resetChat,
  sendChatMessage,
  sendChatMessageStream
} from '../services/chatApi'

/*
 * Версия схемы хранения: при изменении формата ответа старые сохранённые
 * результаты (например, с устаревшей занятостью) не восстанавливаются.
 */
const STORAGE_VERSION = 2

/* Пасхалка «светофор»: режим Roadrunner живёт 15 минут. */
const ROADRUNNER_TTL_MS = 15 * 60 * 1000

/*
 * Чат — не singleton: в большом окне может быть несколько независимых
 * чатиков. Состояние хранится по ключу (chatKey).
 */
const registry = new Map()

/*
 * Мгновенная доставка сценария в баннер. Баннер живёт в iframe, поэтому
 * BroadcastChannel работает и внутри одной страницы, и между вкладками.
 * Дополнительно шлём событие окна — его перехватывает RoadBannerSlide
 * и передаёт в iframe через postMessage.
 */
const ROADRUNNER_CHANNEL = 'albion-roadrunner'
let roadrunnerChannel = null

function broadcastRoadrunnerScenario(payload) {
  if (!payload) return

  try {
    if (typeof BroadcastChannel !== 'undefined') {
      roadrunnerChannel ||= new BroadcastChannel(ROADRUNNER_CHANNEL)
      roadrunnerChannel.postMessage({ type: 'scenario', payload })
    }
  } catch {
    /* BroadcastChannel может быть недоступен */
  }

  try {
    if (typeof window !== 'undefined') {
      window.dispatchEvent(
        new CustomEvent('albion:roadrunner-scenario', { detail: payload })
      )
    }
  } catch {
    /* ignore */
  }
}

function readChatMode(storageKey) {
  try {
    const saved = sessionStorage.getItem(storageKey)
    return saved === 'conversation' || saved === 'site' ? saved : 'default'
  } catch {
    return 'default'
  }
}

function chatModeCommand(text) {
  const normalized = String(text || '')
    .trim()
    .toLowerCase()
    .replace(/ё/g, 'е')
    .replace(/[.!?…]+$/g, '')
    .trim()

  if (normalized === 'беседа') return 'conversation'
  if (normalized === 'сайт') return 'site'
  if (
    normalized === 'поиск' ||
    normalized === 'конструкции' ||
    normalized === 'поиск конструкций'
  ) {
    return 'default'
  }

  return null
}

function createStore(key) {
  const storageKey = `albion_smart_chat_v${STORAGE_VERSION}_${key}`
  const chatModeStorageKey = `albion_chat_mode_${key}`
  const roadrunnerStorageKey = `albion_roadrunner_mode_${key}`

  const roadrunnerActive = ref(false)
  let roadrunnerTimer = null

  function clearRoadrunnerTimer() {
    if (roadrunnerTimer) {
      clearTimeout(roadrunnerTimer)
      roadrunnerTimer = null
    }
  }

  function setRoadrunnerMode(active) {
    roadrunnerActive.value = active
    clearRoadrunnerTimer()

    try {
      sessionStorage.setItem(
        roadrunnerStorageKey,
        JSON.stringify({ until: active ? Date.now() + ROADRUNNER_TTL_MS : 0 })
      )
    } catch {
      /* storage может быть недоступен */
    }

    if (active) {
      roadrunnerTimer = setTimeout(() => {
        roadrunnerActive.value = false
        roadrunnerTimer = null
        messages.value.push({
          role: 'assistant',
          text: 'Режим Roadrunner завершён автоматически (прошло 15 минут).',
          pending: false
        })
        try {
          sessionStorage.setItem(
            roadrunnerStorageKey,
            JSON.stringify({ until: 0 })
          )
        } catch {
          /* ignore */
        }
        persist()
      }, ROADRUNNER_TTL_MS)
    }
  }

  function restoreRoadrunner() {
    try {
      const saved = JSON.parse(
        sessionStorage.getItem(roadrunnerStorageKey) || '{}'
      )
      const remaining = Number(saved.until || 0) - Date.now()
      if (remaining > 0) {
        roadrunnerActive.value = true
        roadrunnerTimer = setTimeout(() => setRoadrunnerMode(false), remaining)
      }
    } catch {
      /* ignore */
    }
  }

  const sessionId = ref(null)
  const chatMode = ref(readChatMode(chatModeStorageKey))
  const messages = ref([])
  const lastResponse = ref(null)
  const loading = ref(false)
  const error = ref('')

  /*
   * Поколение состояния: reset/dispose/hydrate увеличивают его, чтобы
   * поздний ответ старого запроса не воскресил очищенный чат.
   */
  let generation = 0

  /*
   * Активный запрос ответа: нужен кнопке «Стоп» и сбросу, чтобы прервать
   * ожидание, а не блокировать чат до перезагрузки страницы.
   */
  let activeController = null
  let stopRequested = false

  function invalidate() {
    generation += 1
    loading.value = false
    stopRequested = false
    activeController?.abort()
    activeController = null
  }

  function restore() {
    try {
      const saved = JSON.parse(sessionStorage.getItem(storageKey) || '{}')

      if (saved.version !== STORAGE_VERSION) {
        sessionId.value = null
        messages.value = []
        lastResponse.value = null
        return
      }

      sessionId.value = saved.sessionId || null
      messages.value = Array.isArray(saved.messages) ? saved.messages : []

      /*
       * lastResponse отдельно не храним: он дублирует последний ответ
       * ассистента и раздувает sessionStorage. Собираем обратно из
       * сообщений — данные там те же.
       */
      lastResponse.value = lastResponseFromMessages()
    } catch {
      sessionId.value = null
      messages.value = []
      lastResponse.value = null
    }
  }

  /* Ответ последнего успешного сообщения ассистента — из истории. */
  function lastResponseFromMessages() {
    for (let index = messages.value.length - 1; index >= 0; index -= 1) {
      const message = messages.value[index]

      if (message?.role !== 'assistant' || message.error) {
        continue
      }

      return {
        session_id: sessionId.value,
        answer: message.text,
        pending: message.pending,
        clarification: message.clarification,
        results: message.results,
        suggestions: message.suggestions,
        actions: message.actions,
        query: message.query,
        warnings: message.warnings
      }
    }

    return null
  }

  /*
   * Облегчённый снимок: результаты поиска (позиции с фото и ссылками)
   * тяжёлые, а sessionStorage ограничен. При переполнении оставляем их
   * только у последнего ответа, вместо того чтобы молча перестать
   * сохранять чат вовсе.
   */
  function messagesForStorage() {
    const slice = messages.value.slice(-50)

    let lastWithResults = -1

    for (let index = slice.length - 1; index >= 0; index -= 1) {
      if (slice[index]?.results) {
        lastWithResults = index
        break
      }
    }

    return slice.map((message, index) =>
      index === lastWithResults ? message : { ...message, results: undefined }
    )
  }

  function persist() {
    const base = {
      version: STORAGE_VERSION,
      sessionId: sessionId.value
    }

    try {
      sessionStorage.setItem(
        storageKey,
        JSON.stringify({ ...base, messages: messages.value.slice(-50) })
      )
    } catch {
      /* Квота: пробуем снимок без тяжёлых результатов в старых ответах. */
      try {
        sessionStorage.setItem(
          storageKey,
          JSON.stringify({ ...base, messages: messagesForStorage() })
        )
      } catch {
        // Private browsing or disabled storage should not break chat.
      }
    }

    try {
      // Старый ключ без версии больше не нужен.
      sessionStorage.removeItem('albion_smart_chat')
    } catch {
      /* storage может быть недоступен */
    }
  }

  function setChatMode(mode) {
    chatMode.value =
      mode === 'conversation' || mode === 'site' ? mode : 'default'

    try {
      sessionStorage.setItem(chatModeStorageKey, chatMode.value)
    } catch {
      /* private browsing / disabled storage */
    }
  }

  restore()
  restoreRoadrunner()

  /*
   * Результат send() — не «ответ или нет», а что именно произошло:
   *   { status: 'ok', response } — ответ получен;
   *   { status: 'stopped' }      — пользователь нажал «Стоп»: сообщение убрано
   *                                из ленты, текст можно вернуть в поле ввода;
   *   { status: 'error' }        — ошибка или таймаут: вопрос остался в ленте
   *                                и рядом плашка с «Повторить»;
   *   { status: 'ignored' }      — запрос устарел (чат сброшен) или отправка
   *                                уже идёт.
   * Текст в поле ввода возвращается только при 'stopped': в остальных случаях
   * вопрос уже отражён в ленте, и возврат текста его задваивал.
   */
  async function send(message, context = {}) {
    const text = String(message || '').trim()
    if (!text) return { status: 'ignored' }

    const commandMode = chatModeCommand(text)

    if (commandMode !== null) {
      let reply

      if (commandMode === 'conversation') {
        reply =
          'Режим беседы включён. Спрашивайте что угодно — отвечает нейросеть. ' +
          'Кодовое слово «сайт» включит поиск по сайту, «поиск» — поиск конструкций.'
      } else if (commandMode === 'site') {
        reply =
          'Режим поиска по сайту включён. Ищу в новостях, информации, ' +
          'технических требованиях, страницах и меню. ' +
          'Кодовое слово «беседа» включит обычный режим.'
      } else {
        reply =
          'Режим поиска конструкций включён. ' +
          'Кодовое слово «беседа» — беседа, «сайт» — поиск по сайту.'
      }

      error.value = ''
      setChatMode(commandMode)
      setRoadrunnerMode(false)
      messages.value.push({ role: 'user', text })
      messages.value.push({ role: 'assistant', text: reply, pending: false })
      lastResponse.value = { answer: reply }
      persist()

      return { status: 'ok', response: lastResponse.value }
    }

    if (loading.value) return { status: 'ignored' }

    const requestGeneration = generation
    const controller = new AbortController()

    error.value = ''
    loading.value = true
    stopRequested = false
    activeController = controller
    messages.value.push({ role: 'user', text })

    /* Индекс оптимистичного сообщения: при отмене откатываем его. */
    const messageIndex = messages.value.length - 1

    /*
     * Потоковый ответ: сначала `results` с карточками, потом `answer` с
     * финальным текстом. Держим индекс сообщения, чтобы заменить первый
     * кадр финальным, а не добавлять два ответа подряд.
     */
    let assistantIndex = null
    let streamedResponse = null

    const applyResponse = response => {
      sessionId.value = response.session_id
      streamedResponse = response
      lastResponse.value = response

      // Сценарий уже сохранён на бэкенде; сразу передаём его баннеру,
      // чтобы не ждать двухсекундного опроса.
      if (response.roadrunner_scenario) {
        broadcastRoadrunnerScenario(response.roadrunner_scenario)
      }

      if (response.roadrunner_mode === 'active') {
        if (!roadrunnerActive.value) setRoadrunnerMode(true)
      } else if (response.roadrunner_mode === 'exited') {
        setRoadrunnerMode(false)
      }

      const nextMessage = {
        role: 'assistant',
        text: response.answer,
        pending: response.pending,
        clarification: response.clarification,
        results: response.results,
        suggestions: response.suggestions,
        promptSuggestions: response.prompt_suggestions || [],
        actions: response.actions,
        query: response.query,
        warnings: response.warnings
      }

      if (assistantIndex === null) {
        messages.value.push(nextMessage)
        assistantIndex = messages.value.length - 1
      } else {
        messages.value.splice(assistantIndex, 1, nextMessage)
      }

      /* Первый кадр тоже переживает перезагрузку страницы. */
      persist()
    }

    const payload = {
      session_id: sessionId.value,
      request_id:
        typeof crypto?.randomUUID === 'function'
          ? crypto.randomUUID()
          : undefined,
      message: text,
      context,
      chat_key: key,
      mode: roadrunnerActive.value ? 'roadrunner' : chatMode.value
    }

    try {
      try {
        await sendChatMessageStream(payload, {
          signal: controller.signal,
          onEvent: (event, data) => {
            if (generation !== requestGeneration) return

            if (event === 'error') {
              throw new Error(data.detail || 'Не удалось получить ответ')
            }

            if (event === 'results' || event === 'answer') {
              applyResponse(data)
            }
          }
        })
      } catch (exc) {
        /*
         * Старый бэкенд без SSE: 404/405 безопасно повторяем обычным
         * запросом, сервер ещё ничего не изменил.
         */
        if (exc?.status !== 404 && exc?.status !== 405) {
          throw exc
        }

        applyResponse(await sendChatMessage(payload, controller.signal))
      }

      /* Чат очистили/пересоздали, пока шёл запрос — ответ уже не нужен. */
      if (generation !== requestGeneration) {
        return { status: 'ignored' }
      }

      if (!streamedResponse) {
        throw new Error('Пустой ответ помощника')
      }

      return { status: 'ok', response: streamedResponse }
    } catch (exc) {
      if (generation !== requestGeneration) {
        return { status: 'ignored' }
      }

      /*
       * Пользователь нажал «Стоп»: считаем, что сообщение не отправлено, —
       * убираем его из ленты и разрешаем панели вернуть текст в поле.
       */
      if (stopRequested || exc?.code === 'aborted') {
        if (assistantIndex !== null) {
          messages.value.splice(assistantIndex, 1)
        }

        if (messages.value[messageIndex]?.role === 'user') {
          messages.value.splice(messageIndex, 1)
        }

        return { status: 'stopped' }
      }

      error.value =
        exc?.code === 'timeout'
          ? 'Помощник не ответил вовремя. Попробуйте ещё раз.'
          : exc?.message || 'Не удалось обратиться к помощнику.'

      /*
       * Если карточки уже пришли, не выбрасываем их: показываем ошибку в
       * том же ответе, чтобы найденные варианты остались на экране.
       */
      if (assistantIndex !== null) {
        messages.value.splice(assistantIndex, 1, {
          ...messages.value[assistantIndex],
          text: `Ошибка: ${error.value}`,
          error: true,
          pending: false
        })
      } else {
        messages.value.push({
          role: 'assistant',
          text: `Ошибка: ${error.value}`,
          error: true
        })
      }
      persist()

      /*
       * И при ошибке, и при таймауте вопрос остаётся в истории (после
       * таймаута запрос мог дойти до сервера), рядом — плашка с «Повторить».
       * Текст в поле ввода не возвращаем: он бы задвоил вопрос.
       */
      return { status: 'error' }
    } finally {
      if (activeController === controller) {
        activeController = null
      }

      if (generation === requestGeneration) {
        loading.value = false
      }
    }
  }

  /*
   * Убрать из ленты модуль «вопрос + ответы на него».
   * Нужно для повтора неудачного запроса: иначе вопрос, отправленный
   * заново, показывался в ленте дважды, а рядом оставалась плашка ошибки.
   */
  function dropExchange(question) {
    const index = messages.value.indexOf(question)

    if (index === -1) {
      return
    }

    /* Модуль тянется до следующего вопроса (или до конца ленты). */
    let end = index + 1

    while (end < messages.value.length && messages.value[end].role !== 'user') {
      end += 1
    }

    messages.value.splice(index, end - index)
    persist()
  }

  /* Пользователь прервал ожидание ответа (кнопка «Стоп»). */
  function stop() {
    if (!loading.value || !activeController) {
      return
    }

    stopRequested = true
    activeController.abort()
  }

  async function reset() {
    generation += 1
    const resetGeneration = generation
    const activeSession = sessionId.value

    /* Незавершённый ответ уже не нужен: прерываем запрос. */
    stopRequested = false
    activeController?.abort()
    activeController = null

    /* Блокируем новые отправки, пока чистим серверную сессию. */
    loading.value = true

    if (activeSession) {
      try {
        await resetChat(activeSession)
      } catch {
        // Local reset remains useful when the server session has expired.
      }
    }

    /* Пока ждали сервер, чат могли сбросить/пересоздать ещё раз. */
    if (generation !== resetGeneration) {
      return
    }

    sessionId.value = null
    messages.value = []
    lastResponse.value = null
    error.value = ''
    loading.value = false
    setRoadrunnerMode(false)
    setChatMode('default')
    persist()
  }

  return {
    sessionId,
    chatMode,
    messages,
    lastResponse,
    results: computed(() => lastResponse.value?.results?.items || []),
    roadrunnerActive,
    loading,
    error,
    send,
    stop,
    reset,
    dropExchange,
    persist,
    invalidate
  }
}

export function useSmartChat(key = 'default') {
  if (!registry.has(key)) {
    registry.set(key, createStore(key))
  }

  return registry.get(key)
}

/* Текстовый снимок чата — для сохранения в личном кабинете. */
export function chatSnapshot(key) {
  const store = useSmartChat(key)

  return {
    sessionId: store.sessionId.value,
    messages: store.messages.value,
    lastResponse: store.lastResponse.value
  }
}

/* Восстановление чата из сохранённого снимка. */
export function hydrateChat(key, snapshot) {
  const store = useSmartChat(key)

  /* Старый in-flight ответ не должен перезаписать восстановленный чат. */
  store.invalidate()

  store.sessionId.value = snapshot?.sessionId || null
  store.messages.value = Array.isArray(snapshot?.messages)
    ? snapshot.messages
    : []
  store.lastResponse.value = snapshot?.lastResponse || null

  store.persist()
}

/*
 * Полное удаление чата из рабочего пространства: чистим и память (реестр),
 * и sessionStorage. Нужно кнопке «Очистить» — чаты исчезают из отображения
 * (в журнале на сервере текстовая история остаётся).
 */
export function disposeChat(key) {
  const storageKey = `albion_smart_chat_v${STORAGE_VERSION}_${key}`

  /* Поздний ответ по удалённому чату не должен снова его сохранить. */
  registry.get(key)?.invalidate()

  try {
    sessionStorage.removeItem(storageKey)
    sessionStorage.removeItem(`albion_roadrunner_mode_${key}`)
  } catch {
    /* storage может быть недоступен */
  }

  registry.delete(key)
}
