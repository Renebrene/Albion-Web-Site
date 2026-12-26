import { ref } from 'vue'

const STORAGE_KEY = 'albion-a11y'

const defaults = {
  theme: 'light',
  fontSize: 'normal', // normal | large | xlarge
  contrast: 'normal', // normal | high
  underlineLinks: false,
  reduceMotion: false,
  tts: false
}

function load() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return { ...defaults }
    const parsed = JSON.parse(raw)
    return { ...defaults, ...parsed }
  } catch {
    return { ...defaults }
  }
}

const state = ref(load())

function save() {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state.value))
  } catch {
    /* ignore */
  }
}

function apply() {
  if (typeof document === 'undefined') return
  const root = document.documentElement
  const s = state.value

  root.dataset.theme = s.theme === 'dark' ? 'dark' : 'light'
  root.style.colorScheme = s.theme === 'dark' ? 'dark' : 'light'

  root.dataset.fontSize = s.fontSize
  const fontMap = { normal: '16px', large: '19px', xlarge: '22px' }
  root.style.setProperty('--albion-font-size', fontMap[s.fontSize] || '16px')

  root.dataset.contrast = s.contrast === 'high' ? 'high' : 'normal'
  root.classList.toggle('a11y-underline-links', !!s.underlineLinks)
  root.classList.toggle('a11y-reduce-motion', !!s.reduceMotion)
  root.classList.toggle('a11y-tts', !!s.tts)
}

function set(key, value) {
  state.value = { ...state.value, [key]: value }
  save()
  apply()
}

function toggle(key) {
  set(key, !state.value[key])
}

function reset() {
  state.value = { ...defaults }
  save()
  apply()
  stopSpeaking()
}

function speakText(text) {
  if (typeof window === 'undefined' || !window.speechSynthesis) return
  const value = String(text || '').trim()
  if (!value) return
  window.speechSynthesis.cancel()
  const utter = new SpeechSynthesisUtterance(value)
  utter.lang = 'ru-RU'
  utter.rate = 1
  utter.onend = () => {}
  utter.onerror = () => {}
  window.speechSynthesis.speak(utter)
}

function stopSpeaking() {
  if (typeof window === 'undefined' || !window.speechSynthesis) return
  window.speechSynthesis.cancel()
}

function speakElement(el) {
  if (!el) return
  const text =
    el.getAttribute('aria-label') ||
    el.getAttribute('title') ||
    el.innerText ||
    el.textContent ||
    ''
  speakText(text)
}

let initialized = false
let clickHandler = null

export function initAccessibility() {
  if (initialized || typeof document === 'undefined') return
  initialized = true
  apply()

  clickHandler = event => {
    if (!state.value.tts) return
    const target = event.target
    if (!(target instanceof Element)) return
    // Don't hijack form controls' normal behavior; speak on explicit opt-in markers or main content.
    const speakTarget = target.closest(
      '[data-speak], a, button, h1, h2, h3, h4, h5, h6, p, li, td, th, label'
    )
    if (!speakTarget) return
    // Avoid speaking when user is selecting text.
    const selection = window.getSelection && window.getSelection().toString()
    if (selection) return
    speakElement(speakTarget)
  }

  document.addEventListener('click', clickHandler, true)
}

export function destroyAccessibility() {
  if (clickHandler && typeof document !== 'undefined') {
    document.removeEventListener('click', clickHandler, true)
    clickHandler = null
  }
  initialized = false
}

export function useAccessibility() {
  return {
    a11y: state,
    setA11y: set,
    toggleA11y: toggle,
    resetA11y: reset,
    applyA11y: apply,
    speakText,
    stopSpeaking
  }
}
