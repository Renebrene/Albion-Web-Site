const API_URL = '/api'

/*
 * Ответ ассистента может идти долго (LLM-fallback). Бэкенд ограничивает
 * этапы (20 с на ответ + 5 с в очереди), а прокси — 60 с, поэтому клиент
 * ждёт столько же, а не бесконечно: зависший запрос оставлял чат
 * заблокированным навсегда (loading не снимался).
 */
const REQUEST_TIMEOUT_MS = 60000
const RESET_TIMEOUT_MS = 15000

function requestError(message, code) {
  const error = new Error(message)

  error.code = code

  return error
}

async function request(url, options = {}) {
  const {
    signal: externalSignal,
    timeoutMs = REQUEST_TIMEOUT_MS,
    ...rest
  } = options

  const controller = new AbortController()
  let timedOut = false

  const abortFromExternal = () => controller.abort()

  if (externalSignal) {
    if (externalSignal.aborted) {
      controller.abort()
    } else {
      externalSignal.addEventListener('abort', abortFromExternal, {
        once: true
      })
    }
  }

  const timer = setTimeout(() => {
    timedOut = true
    controller.abort()
  }, timeoutMs)

  try {
    const response = await fetch(`${API_URL}${url}`, {
      ...rest,
      headers: {
        'Content-Type': 'application/json',
        ...rest.headers
      },
      signal: controller.signal
    })

    const data = await response.json().catch(() => ({}))

    if (!response.ok) {
      throw new Error(data.detail || `API error: ${response.status}`)
    }

    return data
  } catch (error) {
    /* Таймаут отличается от ручной отмены: в первом случае сообщение
       пользователя остаётся в истории, во втором — откатывается. */
    if (timedOut) {
      throw requestError('Помощник не ответил вовремя', 'timeout')
    }

    if (error?.name === 'AbortError') {
      throw requestError('Запрос отменён', 'aborted')
    }

    throw error
  } finally {
    clearTimeout(timer)
    externalSignal?.removeEventListener('abort', abortFromExternal)
  }
}

export function sendChatMessage(payload, signal) {
  return request('/chat/message', {
    method: 'POST',
    signal,
    body: JSON.stringify(payload)
  })
}

/* Варианты ветвления умного чата: города/форматы из БД конструкций. */
export function getChatBranchOptions() {
  return request('/chat/branch-options', {
    method: 'GET',
    timeoutMs: RESET_TIMEOUT_MS
  })
}

/*
 * Потоковый ответ: сервер присылает SSE-события `results` (карточки готовы,
 * LLM ещё думает) и `answer` (финальный текст). Если поток недоступен,
 * вызывающий код может откатиться на обычный sendChatMessage.
 */
export async function sendChatMessageStream(
  payload,
  { signal: externalSignal, onEvent, timeoutMs = REQUEST_TIMEOUT_MS } = {}
) {
  const controller = new AbortController()
  let timedOut = false

  const abortFromExternal = () => controller.abort()

  if (externalSignal) {
    if (externalSignal.aborted) {
      controller.abort()
    } else {
      externalSignal.addEventListener('abort', abortFromExternal, {
        once: true
      })
    }
  }

  const timer = setTimeout(() => {
    timedOut = true
    controller.abort()
  }, timeoutMs)

  try {
    const response = await fetch(`${API_URL}/chat/message/stream`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
      signal: controller.signal
    })

    if (!response.ok) {
      const data = await response.json().catch(() => ({}))
      const error = new Error(data.detail || `API error: ${response.status}`)
      error.status = response.status
      throw error
    }

    if (!response.body) {
      throw new Error('Потоковый ответ недоступен')
    }

    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''
    let finished = false

    const dispatch = frame => {
      let event = 'message'
      const dataLines = []

      for (const line of frame.split('\n')) {
        if (line.startsWith('event:')) {
          event = line.slice(6).trim()
        } else if (line.startsWith('data:')) {
          dataLines.push(line.slice(5).trimStart())
        }
      }

      if (!dataLines.length) return

      const data = JSON.parse(dataLines.join('\n'))
      onEvent?.(event, data)

      if (event === 'answer') {
        finished = true
      }
    }

    while (true) {
      const { done, value } = await reader.read()

      if (done) break

      buffer += decoder.decode(value, { stream: true })

      let boundary = buffer.indexOf('\n\n')
      while (boundary !== -1) {
        const frame = buffer.slice(0, boundary)
        buffer = buffer.slice(boundary + 2)
        dispatch(frame)
        boundary = buffer.indexOf('\n\n')
      }
    }

    buffer += decoder.decode()

    if (buffer.trim()) {
      dispatch(buffer)
    }

    if (!finished) {
      throw new Error('Потоковый ответ оборвался')
    }
  } catch (error) {
    if (timedOut) {
      throw requestError('Помощник не ответил вовремя', 'timeout')
    }

    if (error?.name === 'AbortError') {
      throw requestError('Запрос отменён', 'aborted')
    }

    throw error
  } finally {
    clearTimeout(timer)
    externalSignal?.removeEventListener('abort', abortFromExternal)
  }
}

export function resetChat(sessionId) {
  return request('/chat/reset', {
    method: 'POST',
    timeoutMs: RESET_TIMEOUT_MS,
    body: JSON.stringify({ session_id: sessionId })
  })
}
