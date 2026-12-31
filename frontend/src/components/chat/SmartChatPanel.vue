<template>
  <section
    class="chat-panel"
    :class="[`chat-panel--${variant}`, { 'is-expanded': expanded }]"
    aria-label="Спроси помощника"
  >
    <div v-if="variant !== 'compact'" class="chat-title">
      <span
        v-if="variant !== 'compact'"
        class="chat-title-icon"
        aria-hidden="true"
      >
        ✦
      </span>
      <span v-if="variant !== 'compact' && chatNumber" class="chat-title-count">
        {{ chatNumber }}
      </span>

      <span
        v-if="lastResponse?.roadrunner_mode === 'active'"
        class="chat-rr-badge"
      >
        🚦 Roadrunner · 15 мин
      </span>

      <!-- Подсказка-заглушка — в один ряд со значком и номером. -->
      <span
        v-if="variant !== 'compact' && !messages.length"
        class="chat-title-hint"
      >
        Спросите про конструкции, цену, доступность или загрузку.
      </span>

      <!-- Развернуть чат вниз до конца страницы. -->
      <q-btn
        v-if="variant !== 'compact'"
        class="chat-expand"
        flat
        dense
        round
        :icon="expanded ? 'unfold_less' : 'unfold_more'"
        :title="expanded ? 'Свернуть чат' : 'Развернуть чат вниз'"
        @click="expanded = !expanded"
      />

      <q-btn
        v-if="pageLink"
        class="chat-title-link"
        outline
        dense
        no-caps
        color="primary"
        to="/chat"
        label="Открыть на странице"
        @click="$emit('close')"
      />
    </div>

    <div
      ref="sessionRef"
      class="chat-session"
      :style="{ '--cols': columns }"
      role="log"
      aria-live="polite"
    >
      <div v-if="!messages.length" class="chat-greeting">
        <span class="chat-avatar" aria-hidden="true">✦</span>

        <div class="chat-greeting-body">
          <div class="chat-greeting-text">
            {{ BRANCH_GREETING }}
          </div>

          <div class="chat-branch chat-branch--greeting">
            <div class="chat-branch-question">С чего начнём?</div>
            <div class="chat-branch-options">
              <button
                type="button"
                class="chat-branch-option"
                :disabled="loading || branchLoading"
                @click="startBranch('city')"
              >
                Подобрать по городу
              </button>
              <button
                type="button"
                class="chat-branch-option"
                :disabled="loading || branchLoading"
                @click="startBranch('format')"
              >
                Подобрать по формату
              </button>
              <button
                type="button"
                class="chat-branch-option"
                :disabled="loading || branchLoading"
                @click="startBranch('free')"
              >
                Свободные на месяц
              </button>
            </div>
            <div v-if="branchFailed" class="chat-branch-note">
              Не удалось загрузить варианты из базы. Можно просто написать
              вопрос в поле ниже.
            </div>
          </div>

          <div class="chat-suggestions">
            <button
              v-for="prompt in quickPrompts"
              :key="prompt"
              type="button"
              class="chat-suggestion"
              :disabled="loading"
              @click="send(prompt)"
            >
              {{ prompt }}
            </button>
          </div>
        </div>
      </div>

      <article
        v-for="(exchange, index) in exchanges"
        :key="`exchange-${index}`"
        class="chat-module"
      >
        <div v-if="exchange.question" class="chat-message chat-message-user">
          <div class="chat-message-row">
            <div class="chat-bubble">{{ exchange.question.text }}</div>
            <button
              type="button"
              class="chat-copy"
              :title="
                copiedKey === `q-${index}` ? 'Скопировано' : 'Скопировать'
              "
              @click="copyMessage(exchange.question, `q-${index}`)"
            >
              <q-icon
                :name="copiedKey === `q-${index}` ? 'check' : 'content_copy'"
                size="14px"
              />
            </button>
          </div>
        </div>

        <template
          v-for="(message, ai) in exchange.answers"
          :key="`answer-${index}-${ai}`"
        >
          <div
            class="chat-message chat-message-assistant"
            :class="{ 'chat-message-error': message.error }"
          >
            <div class="chat-message-row">
              <span
                v-if="variant === 'compact'"
                class="chat-avatar chat-avatar--sm"
                aria-hidden="true"
              >
                ✦
              </span>
              <div class="chat-bubble">{{ message.text }}</div>
              <button
                type="button"
                class="chat-copy"
                :title="
                  copiedKey === `a-${index}-${ai}`
                    ? 'Скопировано'
                    : 'Скопировать'
                "
                @click="copyMessage(message, `a-${index}-${ai}`)"
              >
                <q-icon
                  :name="
                    copiedKey === `a-${index}-${ai}` ? 'check' : 'content_copy'
                  "
                  size="14px"
                />
              </button>
            </div>
            <!-- Ветвление умного чата: вопросы и варианты из БД конструкций. -->
            <div v-if="message.branch" class="chat-branch">
              <div
                class="chat-branch-options"
                :class="{
                  'chat-branch-options--scroll': message.branch.step === 'city'
                }"
              >
                <button
                  v-for="option in branchChoices(message.branch)"
                  :key="`${option.value}-${option.label}`"
                  type="button"
                  class="chat-branch-option"
                  :disabled="loading"
                  @click="chooseBranch(message, option)"
                >
                  <span>{{ option.label }}</span>
                  <span v-if="option.count" class="chat-branch-count">
                    {{ option.count }}
                  </span>
                </button>
              </div>
            </div>

            <div v-if="message.warnings?.length" class="chat-warning">
              {{ message.warnings.join(' ') }}
            </div>

            <!-- Готовые сценарии Roadrunner: нажатие отправляет промт в чат. -->
            <div
              v-if="
                message.promptSuggestions?.length &&
                ai === exchange.answers.length - 1 &&
                index === exchanges.length - 1
              "
              class="chat-prompt-suggestions"
            >
              <button
                v-for="prompt in message.promptSuggestions"
                :key="prompt"
                type="button"
                class="chat-prompt-suggestion"
                :disabled="loading"
                @click="send(prompt)"
              >
                {{ prompt }}
              </button>
            </div>

            <!-- Ошибку видно по оформлению, и её можно повторить, не
                 набирая вопрос заново. -->
            <div
              v-if="message.error && exchange.question"
              class="chat-retry-row"
            >
              <q-btn
                flat
                dense
                no-caps
                size="sm"
                label="Повторить"
                :disable="loading"
                @click="retryExchange(exchange)"
              />
            </div>
          </div>

          <div v-if="message.clarification" class="chat-options">
            <q-btn
              v-for="option in message.clarification.options"
              :key="option.value"
              outline
              dense
              no-caps
              :label="option.label"
              :disable="loading"
              @click="send(option.value)"
            />
          </div>

          <template v-for="block in resultBlocks(message)" :key="block.key">
            <div v-if="block.title" class="chat-block-title">
              {{ block.title }}
            </div>

            <div class="chat-results">
              <article
                v-for="(point, position) in block.points"
                :key="point.key"
                class="chat-result"
              >
                <div class="chat-result-num">{{ position + 1 }}</div>

                <div class="chat-result-photo-col">
                  <button
                    v-if="hasMedia(point.primary)"
                    type="button"
                    class="chat-result-photo"
                    :title="point.address"
                    @click="openMediaViewer(point.primary)"
                  >
                    <img
                      :src="mediaSrc(point.primary)"
                      :alt="point.address"
                      loading="lazy"
                    />
                  </button>
                  <div v-else class="chat-result-photo is-empty" />

                  <div
                    v-if="point.price != null"
                    class="chat-result-photo-price"
                  >
                    {{ formatPrice(point.price) }} ₽
                  </div>
                </div>

                <div class="chat-result-info">
                  <div class="chat-result-line chat-result-format">
                    <span class="chat-result-type">{{ point.type }}</span>
                    <span
                      v-if="variant === 'compact' && point.price != null"
                      class="chat-result-price"
                    >
                      {{ formatPrice(point.price) }} ₽
                    </span>
                  </div>
                  <div
                    v-if="point.city"
                    class="chat-result-line chat-result-city"
                  >
                    {{ point.city }}
                  </div>
                  <div class="chat-result-line chat-result-address">
                    {{ point.address }}
                  </div>
                  <div
                    v-if="point.sides"
                    class="chat-result-line chat-result-side"
                  >
                    Сторона: {{ point.sides }}
                  </div>
                </div>

                <div class="chat-result-sides">
                  <div
                    v-for="side in point.blocks"
                    :key="side.key"
                    class="chat-side"
                  >
                    <!-- Свёрнутый режим «по сторонам»: одна строка на сторону,
                         месяц свободен, если свободна хоть одна поверхность. -->
                    <div
                      v-if="collapseToSides && side.kind === 'dynamic'"
                      class="chat-side-row"
                    >
                      <span class="chat-side-label">{{ side.parent }}</span>

                      <div class="chat-months">
                        <button
                          v-for="month in sideMonthChips(side)"
                          :key="month.full"
                          type="button"
                          class="chat-month"
                          :class="{
                            'is-selected': month.selected,
                            'is-disabled': !month.canPick,
                            [`state-${month.state}`]: true
                          }"
                          :disabled="!month.canPick"
                          :title="month.title"
                          @click="onSideMonthClick(side, month)"
                        >
                          {{ month.short }}
                        </button>
                      </div>
                    </div>

                    <template v-else>
                      <div
                        v-for="(row, ri) in side.items"
                        :key="row.id"
                        class="chat-side-row"
                      >
                        <span v-if="ri === 0" class="chat-side-label">
                          {{ side.parent }}
                        </span>

                        <div class="chat-months">
                          <button
                            v-for="month in rowMonthChips(row)"
                            :key="month.full"
                            type="button"
                            class="chat-month"
                            :class="{
                              'is-selected': month.selected,
                              'is-disabled': !month.canPick,
                              [`state-${month.state}`]: true
                            }"
                            :disabled="!month.canPick"
                            :title="month.title"
                            @click="onRowMonthClick(row, month)"
                          >
                            {{ month.short }}
                          </button>
                        </div>

                        <span class="chat-side-load">{{ loadLabel(row) }}</span>
                      </div>
                    </template>
                  </div>
                </div>
              </article>
            </div>
          </template>

          <div v-if="hasOpenActions(message)" class="chat-open-actions">
            <q-btn
              v-if="message.actions.map?.available"
              flat
              dense
              no-caps
              icon="map"
              label="Показать на карте"
              @click="openChatResults(message, 'map')"
            />
            <q-btn
              v-if="message.actions.list?.available"
              flat
              dense
              no-caps
              icon="list"
              label="Показать списком"
              @click="openChatResults(message, 'list')"
            />
          </div>
        </template>
      </article>
    </div>

    <form class="chat-input" @submit.prevent="submit">
      <!-- Поле остаётся доступным, пока ждём ответ: можно набирать
           следующий вопрос (отправка всё равно заблокирована). -->
      <div class="chat-composer">
        <textarea
          v-model="draft"
          rows="4"
          maxlength="2000"
          placeholder="Напишите вопрос..."
          @keydown.ctrl.enter.prevent="submit"
        />

        <q-btn
          unelevated
          round
          dense
          class="chat-send"
          icon="send"
          type="submit"
          aria-label="Отправить"
          :loading="loading"
          :disable="!draft.trim() || loading"
        />
      </div>

      <div class="chat-input-actions">
        <span class="chat-composer-hint">
          <kbd>Ctrl+Enter</kbd> — отправить
        </span>

        <div class="chat-input-tools">
          <!-- Пока ждём ответ, даём прервать ожидание: иначе зависший запрос
               блокировал бы чат до перезагрузки страницы. -->
          <q-btn v-if="loading" flat dense no-caps label="Стоп" @click="stop" />
          <q-btn
            flat
            dense
            no-caps
            label="Очистить"
            :disable="loading || (!messages.length && !draft)"
            @click="reset"
          />
        </div>
      </div>
    </form>
  </section>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import { getChatBranchOptions } from '../../services/chatApi'
import { useChatWorkspace } from '../../composables/useChatWorkspace'
import { usePhotoViewer } from '../../composables/usePhotoViewer'
import { usePortfolio } from '../../composables/usePortfolio'
import { useSmartChat } from '../../composables/useSmartChat'
import { copyToClipboard } from '../../services/portfolioExport'
import {
  MONTHS,
  MONTH_ORDER,
  buildMonthList,
  monthsFromItems,
  dedupeSides,
  groupByPoint,
  groupSides,
  parentSide
} from '../../utils/constructionGroups'
import { getAvailabilityState, isFree } from '../../utils/availability'
import { availableMode } from '../../config/availableMode'

const props = defineProps({
  initialDraft: {
    type: String,
    default: ''
  },
  /*
   * Оформление окна:
   *   'compact' — маленькое окно в шапке (выпадающее меню);
   *   'page'    — большое окно на странице /chat.
   * Варианты стилизуются независимо (см. .chat-panel--compact / --page).
   */
  variant: {
    type: String,
    default: 'compact'
  },
  /* Показать ссылку «Открыть на странице» (в выпадающем меню шапки). */
  pageLink: {
    type: Boolean,
    default: false
  },
  /* Число столбцов сетки модулей (большое окно). */
  columns: {
    type: Number,
    default: 1
  },
  /* Ключ независимого чата: у каждого чатика своё состояние. */
  chatKey: {
    type: String,
    default: 'default'
  },
  /* Номер чата (порядковый) — показывается после значка. */
  chatNumber: {
    type: Number,
    default: null
  }
})

defineEmits(['close'])

const draft = ref(props.initialDraft)

/* Быстрые запросы в пустом компактном окне. */
const quickPrompts = [
  'Свободные щиты на декабрь',
  'Пиллары до 40 000 ₽',
  'Загрузка в декабре'
]

/* Развёрнут ли чат вниз (до конца страницы). */
const expanded = ref(false)

/*
 * Сворачивать поверхности до одной строки на сторону.
 *   маленькое окно — всегда;
 *   большое окно — по настройке «Внешний вид» (available_mode).
 */
const collapseToSides = computed(
  () => props.variant === 'compact' || availableMode.value === 'sides'
)
const {
  messages,
  loading,
  lastResponse,
  send,
  stop,
  reset,
  dropExchange,
  roadrunnerActive,
  persist
} = useSmartChat(props.chatKey)

/*
 * Ветвление «умного чата»: сначала приветствие, затем вопросы с вариантами
 * выбора, которые приходят из БД конструкций (города и форматы).
 */
const BRANCH_GREETING =
  'Здравствуйте! Помогу подобрать рекламную конструкцию по базе сети «Альбион». Ответьте на пару вопросов — покажу подходящие варианты.'

const branchData = ref(null)
const branchLoading = ref(false)
const branchFailed = ref(false)

async function loadBranchOptions() {
  if (branchData.value || branchLoading.value) return branchData.value

  branchLoading.value = true
  branchFailed.value = false

  try {
    const data = await getChatBranchOptions()
    branchData.value = {
      cities: Array.isArray(data.cities) ? data.cities : [],
      formats: Array.isArray(data.formats) ? data.formats : [],
      months: Array.isArray(data.months) ? data.months : [],
      formatsByCity:
        data && typeof data.formats_by_city === 'object' && data.formats_by_city
          ? data.formats_by_city
          : {}
    }
    return branchData.value
  } catch {
    branchFailed.value = true
    return null
  } finally {
    branchLoading.value = false
  }
}

onMounted(loadBranchOptions)

function branchQuestionText(meta) {
  if (meta.step === 'city') {
    return meta.mode === 'free'
      ? 'В каком городе или районе ищем свободные конструкции?'
      : 'Выберите город или район:'
  }

  if (meta.step === 'format') {
    return 'Какой формат конструкции интересует?'
  }

  if (meta.step === 'month') {
    return meta.mode === 'free'
      ? 'На какой месяц ищем свободные конструкции?'
      : 'На какой период планируете размещение?'
  }

  return 'Выберите вариант:'
}

function branchChoices(meta) {
  if (!meta || !branchData.value) return []

  if (meta.step === 'city') {
    return branchData.value.cities
  }

  if (meta.step === 'format') {
    let formats = branchData.value.formats

    // Если город уже выбран, показываем только форматы, доступные в нём.
    if (meta.city) {
      const byCity = branchData.value.formatsByCity || {}
      const hasMap =
        byCity && typeof byCity === 'object' && Object.keys(byCity).length > 0

      if (hasMap) {
        const allowed =
          byCity[meta.city] || byCity[String(meta.city).trim()] || null

        if (Array.isArray(allowed)) {
          const allowedSet = new Set(allowed.map(value => String(value)))
          formats = formats.filter(format =>
            allowedSet.has(String(format.value))
          )
        } else {
          // Город не найден в карте — форматов нет.
          formats = []
        }
      }
    }

    return [...formats, { value: '', label: 'Любой формат', count: null }]
  }

  if (meta.step === 'month') {
    const months = branchData.value.months.map(month => ({
      value: month.value,
      label: month.label,
      monthName: month.name,
      count: null
    }))

    if (meta.mode === 'free') {
      return months
    }

    return [
      ...months,
      { value: '', label: 'Без привязки к месяцу', monthName: '' }
    ]
  }

  return []
}

function pushBranchQuestion(meta) {
  messages.value.push({
    role: 'assistant',
    text: branchQuestionText(meta),
    pending: false,
    branch: meta
  })
}

function buildBranchQuery(meta, option) {
  const city = meta.city || ''
  const month = option.monthName || ''

  if (meta.mode === 'free') {
    return `Свободные конструкции в ${city} на ${month}`
  }

  const format = meta.format || ''
  const subject = format || 'Все конструкции'
  const period = month ? ` на ${month}` : ''

  return `${subject} в ${city}${period}`
}

async function startBranch(mode) {
  if (loading.value || branchLoading.value) return

  const data = await loadBranchOptions()

  if (!data) return

  const labels = {
    city: 'Подобрать по городу',
    format: 'Подобрать по формату',
    free: 'Свободные на месяц'
  }

  const meta = {
    mode,
    step: mode === 'format' ? 'format' : 'city',
    city: null,
    format: null
  }

  messages.value.push({
    role: 'assistant',
    text: `${BRANCH_GREETING}\n\nС чего начнём?`,
    pending: false
  })
  messages.value.push({ role: 'user', text: labels[mode] || labels.city })
  pushBranchQuestion(meta)
  persist()
}

function chooseBranch(message, option) {
  if (!message?.branch || loading.value) return

  const meta = message.branch

  message.branch = null

  if (meta.step === 'city') {
    messages.value.push({ role: 'user', text: option.label })

    pushBranchQuestion({
      ...meta,
      city: option.value,
      step: meta.mode === 'free' ? 'month' : 'format'
    })
    persist()
    return
  }

  if (meta.step === 'format') {
    messages.value.push({ role: 'user', text: option.label })

    pushBranchQuestion({
      ...meta,
      format: option.value || null,
      step: 'month'
    })
    persist()
    return
  }

  if (meta.step === 'month') {
    persist()
    void send(buildBranchQuery(meta, option))
  }
}

/*
 * Месяцы чата — из месяцев его результатов (а не из глобального списка):
 * так чат работает и без открытия карты. Если результатов ещё нет —
 * берём глобальный список (может быть пустым).
 */
const chatMonths = computed(() => {
  const names = new Set()
  const items = []

  const addNumber = value => {
    const number = Number(value)

    if (Number.isInteger(number) && number >= 1 && number <= 12) {
      names.add(MONTH_ORDER[number - 1])
    }
  }

  for (const message of messages.value || []) {
    /* Backend query uses numeric months; rich items use numeric keys. */
    const query = message?.query

    if (query?.month) addNumber(query.month)

    if (Array.isArray(query?.months)) {
      query.months.forEach(addNumber)
    }

    const results = message?.results?.items

    if (Array.isArray(results)) {
      items.push(...results)
    }
  }

  if (!names.size) {
    for (const item of items) {
      const monthly = item?.monthly_prices || item?.monthly || {}

      Object.keys(monthly).forEach(addNumber)
    }
  }

  if (names.size) {
    /* Порядок — календарный, а не по упоминанию в вопросе («ноябрь и
       октябрь» должны дать ОКТ, НОЯ, как на карте и в списке). */
    const ordered = [...names].sort(
      (left, right) => MONTH_ORDER.indexOf(left) - MONTH_ORDER.indexOf(right)
    )

    return buildMonthList(ordered)
  }

  const fallback = monthsFromItems(items)

  return fallback.length ? buildMonthList(fallback) : MONTHS
})
const { openPhoto } = usePhotoViewer()
const router = useRouter()
const { setResultIds } = useChatWorkspace()

/*
 * «Показать на карте / списком» — открывает результаты ответа на странице
 * рекламных возможностей (/vozmozhnosti?chat=1), где они фильтруются по id
 * из useChatWorkspace.resultIds.
 */
function hasOpenActions(message) {
  return Boolean(
    message?.actions &&
    (message.actions.map?.available || message.actions.list?.available)
  )
}

function openChatResults(message, mode) {
  const fromActions = message?.actions?.map?.item_ids

  const fromResults = (message?.results?.items || [])
    .map(item => item?.id)
    .filter(id => id !== undefined && id !== null)

  setResultIds(
    Array.isArray(fromActions) && fromActions.length ? fromActions : fromResults
  )

  router.push({ path: '/vozmozhnosti', query: { chat: '1', mode } })
}
const { isMonthSelected, toggleMonth, toggleSideMonth } = usePortfolio()

/*
 * Сессия — список независимых модулей: один модуль = один вопрос
 * пользователя и все ответы на него (с результатами и подсказками).
 */
const exchanges = computed(() => {
  const list = []
  let current = null

  messages.value.forEach(message => {
    if (message.role === 'user') {
      current = { question: message, answers: [] }
      list.push(current)
      return
    }

    if (!current) {
      current = { question: null, answers: [] }
      list.push(current)
    }

    current.answers.push(message)
  })

  return list
})

/* Ключ сообщения, текст которого только что скопирован (для иконки-галочки). */
const copiedKey = ref('')

/*
 * Лента не прокручивалась: в компактном окне новый ответ легко оказывался
 * вне видимости. Прокручиваем к последнему сообщению при его появлении.
 */
const sessionRef = ref(null)

watch(
  () => messages.value.length,
  async () => {
    await nextTick()

    const el = sessionRef.value

    if (el) {
      el.scrollTop = el.scrollHeight
    }
  }
)

/*
 * Повтор неудачного запроса: неудавшийся модуль (вопрос и плашку ошибки)
 * убираем и отправляем тот же вопрос заново — иначе вопрос задваивался.
 */
function retryExchange(exchange) {
  const text = String(exchange?.question?.text || '').trim()

  if (!text || loading.value) {
    return
  }

  dropExchange(exchange.question)
  void send(text)
}
let copyTimer = null

async function copyMessage(message, key) {
  const ok = await copyToClipboard(message?.text || '')

  if (!ok) {
    return
  }

  copiedKey.value = key

  if (copyTimer) {
    clearTimeout(copyTimer)
  }

  copyTimer = window.setTimeout(() => {
    copyTimer = null

    if (copiedKey.value === key) {
      copiedKey.value = ''
    }
  }, 1500)
}

function submit() {
  const text = draft.value.trim()

  /* При идущей отправке send() ничего не сделает — не теряем черновик. */
  if (!text || loading.value) {
    return
  }

  draft.value = ''

  void send(text).then(async result => {
    /*
     * Текст возвращаем только после «Стоп» — при ошибке вопрос уже остался
     * в ленте с плашкой, и возврат текста его бы задвоил.
     */
    if (result?.status === 'stopped' && !draft.value) {
      draft.value = text
    }

    /* После ошибки чат сброшен в начало — фокус в поле для нового вопроса. */
    if (result?.status === 'error') {
      await nextTick()
      const el = document.querySelector('.chat-input')
      if (el) el.focus()
    }
  })
}

onBeforeUnmount(() => {
  if (copyTimer) {
    clearTimeout(copyTimer)
    copyTimer = null
  }
})

/*
 * Один Intl.NumberFormat на модуль: в шаблоне цена форматируется для
 * каждой карточки и каждого месяца, а создание форматтера на каждый
 * вызов заметно грело рендер длинной истории.
 */
const priceFormatter = new Intl.NumberFormat('ru-RU')

function formatPrice(value) {
  return priceFormatter.format(value)
}

/* ------------------------------------------------- превью */

function hasMedia(item) {
  /*
   * `item.map` — исходная ссылка на страницу Яндекс.Диска, а не картинка:
   * её нельзя показать как изображение, поэтому в наличие медиа не входит.
   */
  return Boolean(
    item.photo ||
    item.photo_thumb ||
    item.photo_large ||
    item.photo_url ||
    item.map_thumb ||
    item.map_card ||
    item.map_large
  )
}

/* Превью: миниатюра фото, при её отсутствии — карта. */
function mediaSrc(item) {
  return (
    item.photo_thumb ||
    item.photo ||
    item.photo_large ||
    item.photo_url ||
    item.map_thumb ||
    item.map_card ||
    item.map_large ||
    ''
  )
}

/* Клик по превью — общий просмотрщик со всеми доступными изображениями. */
function openMediaViewer(item) {
  const photoUrl = item.photo_large || item.photo || item.photo_url || ''
  const mapUrl = item.map_large || item.map_card || item.map_thumb || ''
  const images = []

  if (photoUrl) {
    images.push({ url: photoUrl, label: 'Фото' })
  }

  if (mapUrl) {
    images.push({ url: mapUrl, label: 'Карта' })
  }

  if (!images.length) {
    return
  }

  openPhoto({
    images,
    title: item.address || item.type || 'Конструкция'
  })
}

/* ----------------------------------------------- портфель: выбор месяцев */

const MONTH_NUM_TO_NAME = {
  1: 'Январь',
  2: 'Февраль',
  3: 'Март',
  4: 'Апрель',
  5: 'Май',
  6: 'Июнь',
  7: 'Июль',
  8: 'Август',
  9: 'Сентябрь',
  10: 'Октябрь',
  11: 'Ноябрь',
  12: 'Декабрь'
}

/*
 * LOAD («загрузка») — не статус, а процент заполнения: у видеоэкранов так
 * приходит 8%, 33% и т.п. Оставляем ту же заглушку, что и в каталоге
 * (см. LOAD_PLACEHOLDER в utils/availability), чтобы решал сырой текст
 * месяца, а не «занято» для любого процента.
 */
const STATUS_LABELS = {
  FREE: 'Свободно',
  RESERVED: 'Резерв',
  PENDING: 'На утверждении',
  SOLD: 'Занято',
  LOAD: 'Доступность'
}

function monthNameOf(key) {
  return MONTH_NUM_TO_NAME[Number(key)] || String(key)
}

/*
 * Приводит результат чата к «поверхности» в формате каталога
 * (ключи месяцев — полные русские названия), чтобы переиспользовать
 * общий портфель и те же правила добавления месяцев, что на карте/в списке.
 */
function surfaceOf(item) {
  const monthPrices = {}
  const statuses = {}
  const monthTexts = {}

  Object.entries(item.monthly_prices || {}).forEach(([key, value]) => {
    monthPrices[monthNameOf(key)] = value
  })

  Object.entries(item.monthly_statuses || {}).forEach(([key, value]) => {
    const normalized = String(value || '').toUpperCase()
    statuses[monthNameOf(key)] =
      STATUS_LABELS[normalized] || String(value || '')
  })

  Object.entries(item.month_texts || {}).forEach(([key, value]) => {
    const name = monthNameOf(key)
    monthTexts[name] = value || statuses[name] || ''
  })

  return {
    id: item.id,
    lat: item.lat,
    lng: item.lng,
    address: item.address,
    city: item.city,
    /*
     * Подпись стороны — сразу без индекса поверхности: в портфель позиция
     * уходит стороной, и на главной/«Чате» синхронизации с каталогом нет,
     * поэтому нормализовать больше негде.
     */
    side: parentSide(item.side, item.type || item.media_type),
    type: item.type || item.media_type,
    size: item.size,
    price: item.price,
    load_percent: item.load_percent,
    photo: item.photo || item.photo_large || '',
    photo_thumb: item.photo_thumb,
    photo_large: item.photo_large,
    map: item.map,
    map_card: item.map_card,
    map_thumb: item.map_thumb,
    map_large: item.map_large,
    month_prices: monthPrices,
    statuses,
    months: monthTexts
  }
}

/*
 * Поверхности одной конструкции → одна карточка, как в каталоге:
 * группируем по точке, затем по стороне (kind: dynamic/static/video).
 */
/*
 * Стороны для строки «СТОРОНА»: только те, что свободны под запрос
 * (есть хотя бы один свободный месяц доступности из базы).
 */
function sidesLabel(blocks) {
  const all = blocks.map(side => side.parent).filter(Boolean)

  const free = blocks
    .filter(side =>
      side.items.some(row =>
        chatMonths.value.some(month => isFree(row, month.full))
      )
    )
    .map(side => side.parent)
    .filter(Boolean)

  return (free.length ? free : all).join(' · ')
}

function groupPoints(items) {
  const surfaces = (items || []).map(surfaceOf)

  return groupByPoint(surfaces).map(point => {
    const first = point.items[0] || {}
    const blocks = groupSides(dedupeSides(point.items)).map((side, index) => ({
      key: `${point.key}-${index}`,
      parent: side.parent,
      kind: side.kind,
      items: side.items
    }))

    return {
      key: point.key,
      primary: first,
      type: String(first.type || 'Конструкция').trim(),
      // Стороны: только свободные под запрос (есть свободный месяц).
      sides: sidesLabel(blocks),
      address: String(first.address || first.name || 'Адрес не указан').trim(),
      city: String(first.city || '').trim(),
      price: first.price,
      blocks
    }
  })
}

/*
 * Блоки результата под конкретным сообщением: основной список и
 * предложения-альтернативы. Так каждый новый вопрос открывает свой блок.
 */
function resultBlocks(message) {
  const blocks = []

  if (message.results?.count) {
    blocks.push({
      key: 'results',
      title: '',
      points: groupPoints(message.results.items)
    })
  }

  ;(message.suggestions || []).forEach((suggestion, index) => {
    if (suggestion.items?.length) {
      blocks.push({
        key: `suggestion-${index}`,
        title: suggestion.title,
        points: groupPoints(suggestion.items)
      })
    }
  })

  return blocks
}

/* --- портфель --- */

function onRowMonthClick(row, month) {
  /* Снять месяц можно всегда — даже если он перестал быть свободным. */
  if (!isMonthSelected(row.id, month.full) && rowLocked(row, month.full)) {
    return
  }

  toggleMonth(row, month.full, row.month_prices[month.full])
}

/* --- доступность конкретной поверхности (row — уже формат каталога) --- */

function rowLocked(row, monthFull) {
  return !isFree(row, monthFull)
}

/* --- чипы месяцев в стиле портфеля --- */

/* Подсказка при наведении: месяц, цена и возможность выбора. */
function monthTitle(full, price, state, selected) {
  if (selected) {
    return `${full}: выбран${price != null ? ` · ${formatPrice(price)} ₽` : ''} — нажмите, чтобы убрать`
  }

  if (state !== 'free') {
    return `${full}: ${state === 'reserve' ? 'в резерве' : 'занято'} — выбрать нельзя`
  }

  return price != null
    ? `${full}: ${formatPrice(price)} ₽ — нажмите, чтобы добавить`
    : `${full}: свободен — нажмите, чтобы добавить (цена не указана)`
}

/* Одна строка на сторону: цена — первая непустая среди поверхностей. */
function sideMonthPrice(side, monthFull) {
  for (const row of side?.items || []) {
    const price = row.month_prices?.[monthFull]

    if (price != null) {
      return price
    }
  }

  return null
}

function sideMonthChips(side) {
  return chatMonths.value.map(month => {
    const state = isSideFree(side, month.full) ? 'free' : 'busy'
    const selected = isSideMonthSelected(side, month.full)
    const price = sideMonthPrice(side, month.full)

    return {
      full: month.full,
      short: month.short,
      state,
      selected,
      canPick: selected || state === 'free',
      title: monthTitle(month.full, price, state, selected)
    }
  })
}

/* Строка поверхности: своя доступность и цена. */
function rowMonthChips(row) {
  return chatMonths.value.map(month => {
    const state = getAvailabilityState(row, month.full)
    const selected = isMonthSelected(row.id, month.full)
    const price = row.month_prices?.[month.full] ?? null

    return {
      full: month.full,
      short: month.short,
      state,
      selected,
      canPick: selected || state === 'free',
      title: monthTitle(month.full, price, state, selected)
    }
  })
}

function isSideFree(side, monthFull) {
  return (side?.items || []).some(row => isFree(row, monthFull))
}

function isSideMonthSelected(side, monthFull) {
  return (side?.items || []).some(row => isMonthSelected(row.id, monthFull))
}

/*
 * Клик по месяцу свёрнутой стороны: в портфеле одна позиция на сторону,
 * поэтому месяц добавляет/снимает toggleSideMonth. Раньше он уходил КАЖДОЙ
 * поверхности стороны — у призматрона одна сторона превращалась в 2–3
 * позиции с двойной суммой в заявке и выгрузке.
 */
function onSideMonthClick(side, month) {
  toggleSideMonth(side?.items || [], month.full)
}

/* Загруженность поверхности (для строки динамической стороны). */
function loadLabel(row) {
  return row.load_percent == null ? '' : `Загрузка ${row.load_percent}%`
}
</script>

<style scoped>
.chat-panel {
  display: flex;
  flex-direction: column;
  gap: 14px;
  width: 100%;
  min-width: 0;
}
.chat-title {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #17212b;
  font-size: 14px;
  font-weight: 900;
  letter-spacing: 0.04em;
  text-transform: uppercase;
}
.chat-title-icon {
  color: var(--albion-accent);
  font-size: 15px;
}
/* Подсказка-заглушка в шапке чата. */
.chat-rr-badge {
  padding: 3px 8px;
  border: 1px solid #f5b301;
  border-radius: 999px;
  background: #fffbeb;
  color: #92400e;
  font-size: 11px;
  font-weight: 700;
  white-space: nowrap;
}

.chat-title-hint {
  color: #5b6873;
  font-size: 13px;
  font-weight: 400;
  letter-spacing: 0;
  text-transform: none;
  white-space: normal;
}
/* Кнопка разворота — прижата вправо. */
.chat-expand {
  margin-left: auto;
  color: #5f6c76;
}
.chat-expand:hover {
  color: var(--albion-accent);
}
.chat-title-link {
  margin-left: auto;
  font-size: 10px;
  font-weight: 800;
  letter-spacing: 0.02em;
  text-transform: none;
  white-space: nowrap;
}
.chat-title-count {
  display: grid;
  place-items: center;
  min-width: 20px;
  height: 20px;
  padding: 0 6px;
  border-radius: 10px;
  background: var(--albion-accent);
  color: #fff;
  font-size: 11px;
  font-weight: 900;
}
/* Сетка модулей сессии; число столбцов задаётся переключателем на странице. */
.chat-session {
  display: grid;
  grid-template-columns: repeat(var(--cols, 1), minmax(0, 1fr));
  grid-auto-rows: auto;
  gap: 14px;
  align-content: start;
  max-height: 70vh;
  overflow: auto;
  padding-right: 4px;
  margin-right: -4px;
}
/* Модуль = один вопрос и его ответы: независимый блок сессии. */
.chat-module {
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-height: 0;
  padding: 12px;
  border: 1px solid #eef1f3;
  border-radius: 12px;
  background: #fff;
  overflow: hidden;
}
/* Внутри модуля прокручивается только список результатов. */
.chat-module .chat-results {
  flex: 1 1 auto;
  min-height: 0;
  max-height: none;
}
.chat-module .chat-message,
.chat-module .chat-options,
.chat-module .chat-block-title {
  flex: 0 0 auto;
}
.chat-empty,
.chat-warning {
  color: #5b6873;
  font-size: 13px;
}

/* Аватар ассистента в ленте компактного окна. */
.chat-avatar {
  display: grid;
  place-items: center;

  flex: 0 0 auto;

  width: 30px;
  height: 30px;

  border-radius: 9px;

  background: linear-gradient(145deg, #17212b, #33414e);
  color: #fff;

  font-size: 13px;
}
.chat-avatar--sm {
  width: 26px;
  height: 26px;

  margin-top: 1px;

  border-radius: 8px;

  font-size: 11px;
}

/* Приветствие в пустом окне. */
.chat-greeting {
  display: flex;
  align-items: flex-start;
  gap: 9px;

  margin-bottom: 18px;
}
.chat-greeting-body {
  min-width: 0;
}
.chat-greeting-text {
  padding: 11px 13px;

  border-radius: 4px 14px 14px 14px;

  background: #f4f6f7;

  color: #26323d;

  font-size: 12.5px;
  line-height: 1.5;
}
.chat-prompt-suggestions {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 6px;
  margin: 8px 0 4px;
}

.chat-prompt-suggestion {
  max-width: 100%;
  padding: 7px 11px;
  border: 1px solid var(--albion-accent, #d94f3d);
  border-radius: 8px;
  background: #fff;
  color: #4d5b66;
  font-family: inherit;
  font-size: 11px;
  font-weight: 600;
  text-align: left;
  cursor: pointer;
  transition: 0.15s ease;
}

.chat-prompt-suggestion:hover:not(:disabled) {
  background: #fff6f5;
  color: var(--albion-accent, #d94f3d);
}

.chat-prompt-suggestion:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

.chat-suggestions {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;

  margin-top: 8px;
}
.chat-suggestion {
  padding: 7px 10px;

  border: 1px solid #dfe5e8;
  border-radius: 999px;

  background: #fff;
  color: #4d5b66;

  font-family: inherit;
  font-size: 10.5px;
  font-weight: 700;

  cursor: pointer;

  transition: 0.15s ease;
}
.chat-suggestion:hover:not(:disabled) {
  border-color: var(--albion-accent);
  background: #fff6f5;
  color: var(--albion-accent);
}
.chat-suggestion:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

/* Ветвление умного чата: вопросы и кнопки-варианты из БД конструкций. */
.chat-branch {
  margin-top: 8px;
}
.chat-branch-question {
  margin-bottom: 6px;
  color: #5b6873;
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 0.04em;
  text-transform: uppercase;
}
.chat-branch-options {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.chat-branch-options--scroll {
  max-height: 218px;
  overflow-y: auto;
  padding-right: 2px;
}
.chat-branch-option {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 11px;
  border: 1px solid #d6dee3;
  border-radius: 9px;
  background: #fff;
  color: #26323d;
  font-family: inherit;
  font-size: 11.5px;
  font-weight: 700;
  line-height: 1.2;
  text-align: left;
  cursor: pointer;
  transition:
    border-color 0.15s ease,
    background 0.15s ease,
    color 0.15s ease;
}
.chat-branch-option:hover:not(:disabled) {
  border-color: var(--albion-accent, #e2231a);
  background: #fff6f5;
  color: var(--albion-accent, #e2231a);
}
.chat-branch-option:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}
.chat-branch-count {
  flex: 0 0 auto;
  padding: 1px 5px;
  border-radius: 999px;
  background: #eef2f4;
  color: #5b6873;
  font-size: 10px;
  font-weight: 800;
}
.chat-branch-note {
  margin-top: 6px;
  color: #89949b;
  font-size: 11px;
  line-height: 1.4;
}
.chat-message-user {
  align-self: flex-end;
}
.chat-message-assistant {
  align-self: flex-start;
}

/* Сообщение об ошибке: отличается от обычного ответа ассистента. */
.chat-message-error .chat-bubble {
  border: 1px solid #efc1bd;
  background: #fdf2f1;
  color: #b3261e;
}

.chat-retry-row {
  margin-top: 4px;
}
.chat-bubble {
  max-width: 90%;
  padding: 9px 12px;
  border-radius: 10px;
  background: #f1f4f6;
  color: #17212b;
  white-space: pre-wrap;
}
.chat-message-user .chat-bubble {
  background: #17212b;
  color: #fff;
}
.chat-message-row {
  display: flex;
  align-items: flex-end;
  gap: 4px;
  max-width: 100%;
}
.chat-message-user .chat-message-row {
  flex-direction: row-reverse;
}
.chat-copy {
  flex: 0 0 auto;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  padding: 0;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: #5f6c76;
  cursor: pointer;
  opacity: 0.6;
  transition: 0.15s ease;
}
.chat-copy:hover {
  opacity: 1;
  color: var(--albion-accent);
}
.chat-options,
.chat-input-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
/* «Показать на карте / списком» под результатами ответа. */
.chat-open-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin: 4px 0 2px;
}
.chat-results {
  max-height: 340px;
  overflow: auto;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.chat-block-title {
  margin: 4px 0 2px;
  color: #5b6873;
  font-size: 11px;
  font-weight: 900;
  letter-spacing: 0.04em;
  text-transform: uppercase;
}
.chat-result {
  display: grid;
  /* Номер · превью · текстовая информация · месяцы и портфель. */
  grid-template-columns: 22px auto minmax(0, 1fr) auto;
  gap: 12px;
  align-items: start;
  padding: 10px 12px;
  border: 1px solid #eef1f3;
  border-radius: 12px;
  background: #fafbfc;
}
.chat-result-num {
  color: #5b6873;
  font-size: 12px;
  font-weight: 900;
  line-height: 1.4;
}
.chat-result-sides {
  display: flex;
  flex-direction: column;
  align-items: stretch;
  gap: 8px;
  min-width: 0;
}
.chat-result-info {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
  /* Узкий текст с переносами — место отдаётся блоку месяцев. */
  max-width: 320px;
}
.chat-result-line {
  line-height: 1.35;
}
/* ФОРМАТ , рядом РАЗМЕР */
.chat-result-format {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 8px;
}
.chat-result-type {
  color: #17212b;
  font-size: 14px;
  font-weight: 900;
  letter-spacing: 0.01em;
}
/* АДРЕС */
.chat-result-address {
  color: #17212b;
  font-size: 13px;
  font-weight: 900;
}
/* ГОРОД */
.chat-result-city {
  color: #5b6873;
  font-size: 12px;
  font-weight: 400;
}
/* СТОРОНА */
.chat-result-side {
  color: #5b6873;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.02em;
  text-transform: uppercase;
}
.chat-result-photo {
  flex: 0 0 auto;
  align-self: start;
  width: 120px;
  aspect-ratio: 16 / 10;
  padding: 0;
  border: 1px solid #e3e8ec;
  border-radius: 8px;
  background: #f3f5f6;
  overflow: hidden;
  cursor: pointer;
  transition: border-color 0.15s ease;
}
.chat-result-photo:hover {
  border-color: var(--albion-accent);
}
.chat-result-photo.is-empty {
  border: 0;
  background: transparent;
  cursor: default;
}
.chat-result-photo-col {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}
/* Цена под фотографией. */
.chat-result-photo-price {
  color: #17212b;
  font-size: 12px;
  font-weight: 900;
  white-space: nowrap;
}
.chat-result-photo img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.chat-side {
  display: flex;
  flex-direction: column;
  width: 100%;
  gap: 6px;
  padding-top: 8px;
  margin-top: 8px;
  border-top: 1px solid #edf0f2;
}
.chat-side-label {
  flex: 0 0 auto;
  /* Общая колонка букв: A/B/C встают на одну вертикаль. */
  min-width: 16px;
  color: #17212b;
  font-size: 11px;
  font-weight: 900;
  letter-spacing: 0.04em;
}
.chat-side-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}
.chat-side-load {
  color: #5f6c76;
  font-size: 10px;
  font-weight: 700;
}
.chat-months {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}
.chat-month {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 6px;
  border: 0;
  border-radius: 6px;
  background: #eef1f3;
  color: #5f6c76;
  font-family: inherit;
  font-size: 9px;
  font-weight: 900;
  letter-spacing: 0.04em;
  white-space: nowrap;
  cursor: pointer;
  transition: 0.15s ease;
}
/* Палитра статусов — как в портфеле и на карточках карты. */
.chat-month.state-free {
  background: #dff3e4;
  color: #16803a;
}
.chat-month.state-reserve {
  background: #fff0d2;
  color: #b96b00;
}
.chat-month.state-busy {
  background: #f9dede;
  color: #c62828;
}
.chat-month.state-free:not(:disabled):hover {
  filter: brightness(0.95);
}
/* В режиме выбора месяцы без статуса «свободно» недоступны. */
.chat-month.is-disabled,
.chat-month:disabled {
  opacity: 0.8;
  cursor: not-allowed;
}
.chat-month.is-selected {
  background: var(--albion-accent);
  color: #fff;
}
.chat-month.is-selected:hover {
  filter: brightness(0.94);
}
/* Composer: поле и круглая кнопка отправки в одной рамке. */
.chat-composer {
  display: flex;
  align-items: flex-end;
  gap: 8px;

  padding: 7px 7px 7px 13px;

  border: 1px solid #dce2e6;
  border-radius: 15px;

  background: #fafbfb;

  transition:
    border-color 0.15s ease,
    box-shadow 0.15s ease,
    background 0.15s ease;
}
.chat-composer:focus-within {
  border-color: #9aa6ad;
  background: #fff;
  box-shadow: 0 0 0 3px rgba(23, 33, 43, 0.05);
}
.chat-composer textarea {
  flex: 1 1 auto;

  min-width: 0;
  max-height: 110px;

  padding: 6px 0;

  border: 0;
  outline: 0;

  background: transparent;

  color: #17212b;

  font: inherit;
  font-size: 12.5px;
  line-height: 1.45;

  resize: none;
}
.chat-composer textarea::placeholder {
  color: #9da8af;
}
.chat-send {
  flex: 0 0 auto;

  width: 34px;
  height: 34px;
  min-height: 34px;

  background: var(--albion-accent);
  color: #fff;

  box-shadow: 0 6px 14px rgba(225, 42, 31, 0.25);
}
.chat-send:hover {
  background: var(--albion-accent);
  filter: brightness(0.94);
}
.chat-input-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;

  margin-top: 7px;
}
.chat-input-tools {
  display: flex;
  align-items: center;
  gap: 2px;
}
.chat-composer-hint {
  color: #9aa5ac;

  font-size: 9.5px;
  font-weight: 600;
}
.chat-composer-hint kbd {
  font: inherit;
  color: #7b878f;
}
/* ============================================================
 * Варианты окна: стилизуются независимо.
 *   .chat-panel--compact — маленькое окно в шапке;
 *   .chat-panel--page    — большое окно на странице /chat.
 * Общие правила выше применяются к обоим вариантам; здесь — отличия.
 * ============================================================ */

/* Маленькое окно — единая лента сообщений, без карточек-модулей. */
.chat-panel--compact {
  height: 100%;
  gap: 0;
}
.chat-panel--compact .chat-session {
  grid-template-columns: minmax(0, 1fr);
  gap: 0;

  flex: 1 1 auto;
  max-height: none;

  padding: 16px 18px 6px;
}
.chat-panel--compact .chat-module {
  gap: 10px;

  padding: 0;

  border: 0;
  border-radius: 0;

  background: transparent;

  overflow: visible;
}
.chat-panel--compact .chat-module + .chat-module {
  margin-top: 18px;
}
.chat-panel--compact .chat-message {
  max-width: 100%;
}
.chat-panel--compact .chat-message-user {
  max-width: 88%;
}
.chat-panel--compact .chat-message-assistant {
  max-width: 94%;
}
.chat-panel--compact .chat-bubble {
  max-width: 100%;

  padding: 10px 13px;

  border-radius: 4px 14px 14px 14px;

  font-size: 12.5px;
  line-height: 1.5;
}
.chat-panel--compact .chat-message-user .chat-bubble {
  border-radius: 14px 4px 14px 14px;
}
.chat-panel--compact .chat-message-row {
  gap: 7px;
}
.chat-panel--compact .chat-module .chat-results {
  max-height: none;
}
.chat-panel--compact .chat-results {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
}
.chat-panel--compact .chat-block-title {
  grid-column: 1 / -1;
  margin: 2px 0 0;
}
/* Компактная карточка конструкции: фото · формат/адрес/цена · месяцы. */
.chat-panel--compact .chat-result {
  grid-template-columns: 14px 56px minmax(0, 1fr);
  gap: 8px;

  padding: 8px;

  border-color: #e8ecee;
  border-radius: 12px;

  background: #fff;

  box-shadow: 0 2px 6px rgba(20, 30, 40, 0.04);
}
.chat-panel--compact .chat-result-num {
  padding-top: 2px;

  color: #93a0a8;

  font-size: 10px;
}
.chat-panel--compact .chat-result-photo,
.chat-panel--compact .chat-result-photo.is-empty {
  width: 56px;
  height: 56px;
  aspect-ratio: 1;

  border-radius: 8px;

  background: #eef2f4;
}
.chat-panel--compact .chat-result-photo.is-empty {
  border: 1px solid #e8ecee;
}
.chat-panel--compact .chat-result-photo-price {
  display: none;
}
.chat-panel--compact .chat-result-info {
  gap: 2px;
  max-width: none;
}
.chat-panel--compact .chat-result-type {
  overflow: hidden;

  font-size: 11px;

  text-overflow: ellipsis;
  white-space: nowrap;
}
.chat-panel--compact .chat-result-price {
  margin-left: auto;

  color: var(--albion-accent);

  font-size: 10.5px;
  font-weight: 900;

  white-space: nowrap;
}
.chat-panel--compact .chat-result-address {
  display: -webkit-box;
  overflow: hidden;

  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;

  font-size: 10.5px;
  font-weight: 700;

  line-height: 1.3;
}
.chat-panel--compact .chat-result-city,
.chat-panel--compact .chat-result-side {
  font-size: 10px;
}
.chat-panel--compact .chat-result-sides {
  grid-column: 1 / -1;

  gap: 5px;

  min-width: 0;
}
.chat-panel--compact .chat-side {
  gap: 4px;

  padding-top: 6px;
  margin-top: 6px;
}
.chat-panel--compact .chat-side-row {
  gap: 5px;
}
.chat-panel--compact .chat-month {
  padding: 2px 5px;

  font-size: 8px;
}
.chat-panel--compact .chat-side-load {
  font-size: 9px;
}
.chat-panel--compact .chat-input {
  flex: 0 0 auto;

  padding: 10px 16px 12px;

  border-top: 1px solid #e7ebee;
  background: #fff;
}

/* Большое окно: на всю ширину страницы, число столбцов — из переключателя. */
.chat-panel--page .chat-session {
  grid-template-columns: repeat(var(--cols, 1), minmax(0, 1fr));
  max-height: 70vh;
}
/* Список результатов внутри модуля — со скроллом, чтобы модуль не разрастался. */
.chat-panel--page .chat-module .chat-results {
  max-height: 420px;
}
/* Развёрнутый чат: список тянется вниз до конца страницы. */
.chat-panel--page.is-expanded .chat-session {
  max-height: calc(100vh - var(--albion-header-h, 78px) - 300px);
}
.chat-panel--page.is-expanded .chat-module .chat-results {
  max-height: calc(100vh - var(--albion-header-h, 78px) - 460px);
}

@media (max-width: 760px) {
  .chat-result {
    grid-template-columns: 22px minmax(0, 1fr);
  }
  .chat-result-photo-col,
  .chat-result-info,
  .chat-result-sides {
    grid-column: 2;
  }
  .chat-result-sides {
    align-items: stretch;
  }
  .chat-result-photo-col {
    align-items: stretch;
  }
  .chat-result-photo {
    width: 100%;
  }
}
</style>
