let installed = false

function send(payload) {
  try {
    const body = JSON.stringify({
      ...payload,
      url: window.location.href,
      ts: new Date().toISOString()
    })
    if (navigator.sendBeacon) {
      const blob = new Blob([body], { type: 'application/json' })
      navigator.sendBeacon('/api/client-log', blob)
      return
    }
    void fetch('/api/client-log', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body,
      keepalive: true
    }).catch(() => {})
  } catch {
    /* ignore */
  }
}

export function installClientErrorMonitor() {
  if (installed || typeof window === 'undefined') return
  installed = true

  window.addEventListener('error', event => {
    try {
      const err = event.error
      send({
        type: 'error',
        message: event.message || err?.message || 'Unknown error',
        source: event.filename || '',
        line: event.lineno || 0,
        col: event.colno || 0,
        stack: err?.stack || ''
      })
    } catch {
      /* ignore */
    }
  })

  window.addEventListener('unhandledrejection', event => {
    try {
      const reason = event.reason
      send({
        type: 'unhandledrejection',
        message: reason?.message || String(reason || 'Unhandled rejection'),
        stack: reason?.stack || '',
        source: '',
        line: 0,
        col: 0
      })
    } catch {
      /* ignore */
    }
  })
}
