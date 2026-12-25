/*
 * Праздничные слои поверх логотипа.
 *
 * Список слоёв хранится в настройках внешнего вида (ключ `holiday_layers`).
 * Слой включается либо по датам (auto), либо вручную — флагом enabled.
 * Активным считается последний подходящий слой списка: новый сгенерированный
 * слой перекрывает предыдущие.
 */
import { computed, ref } from 'vue'

export const HOLIDAY_PRESETS = [
  {
    id: 'new_year',
    title: 'Новый год',
    icon: '🎄',
    start: '12-01',
    end: '01-31'
  },
  {
    id: 'feb23',
    title: '23 февраля',
    icon: '⭐',
    start: '02-20',
    end: '02-24'
  },
  {
    id: 'mar8',
    title: '8 Марта',
    icon: '🌷',
    start: '03-05',
    end: '03-09'
  },
  {
    id: 'may9',
    title: '9 Мая',
    icon: '🎖️',
    start: '05-07',
    end: '05-10'
  }
]

export const DEFAULT_HOLIDAY_LAYERS = [
  {
    id: 'new-year',
    preset: 'new_year',
    title: 'Новый год',
    enabled: true,
    auto: true,
    start: '12-01',
    end: '01-31'
  },
  {
    id: 'defenders-day',
    preset: 'feb23',
    title: '23 февраля',
    enabled: true,
    auto: true,
    start: '02-20',
    end: '02-24'
  },
  {
    id: 'womens-day',
    preset: 'mar8',
    title: '8 Марта',
    enabled: true,
    auto: true,
    start: '03-05',
    end: '03-09'
  },
  {
    id: 'victory-day',
    preset: 'may9',
    title: '9 Мая',
    enabled: true,
    auto: true,
    start: '05-07',
    end: '05-10'
  }
]

const DATE_RE = /^(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$/

export function presetOf(id) {
  return HOLIDAY_PRESETS.find(preset => preset.id === id) || null
}

export function normalizeHolidayLayer(raw, index = 0) {
  if (!raw || typeof raw !== 'object') {
    return null
  }

  const preset = String(raw.preset || '')
  const presetInfo = presetOf(preset)

  if (!presetInfo) {
    return null
  }

  const start = DATE_RE.test(String(raw.start || ''))
    ? String(raw.start)
    : presetInfo.start
  const end = DATE_RE.test(String(raw.end || ''))
    ? String(raw.end)
    : presetInfo.end

  return {
    id:
      String(raw.id || '').trim() ||
      `${preset}-${Date.now()}-${index}`.replace(/[^\w-]+/g, '-'),
    preset,
    title: String(raw.title || presetInfo.title).trim() || presetInfo.title,
    enabled: raw.enabled !== false,
    auto: raw.auto !== false,
    start,
    end
  }
}

export function normalizeHolidayLayers(raw) {
  let source = raw

  if (typeof raw === 'string') {
    if (!raw.trim()) {
      source = DEFAULT_HOLIDAY_LAYERS
    } else {
      try {
        source = JSON.parse(raw)
      } catch {
        source = DEFAULT_HOLIDAY_LAYERS
      }
    }
  }

  if (!Array.isArray(source)) {
    source = DEFAULT_HOLIDAY_LAYERS
  }

  return source
    .map((item, index) => normalizeHolidayLayer(item, index))
    .filter(Boolean)
}

function dateKey(date) {
  return (date.getMonth() + 1) * 100 + date.getDate()
}

function monthDayKey(value) {
  const match = String(value || '').match(/^(\d{2})-(\d{2})$/)

  if (!match) {
    return null
  }

  return Number(match[1]) * 100 + Number(match[2])
}

function isDateInRange(date, start, end) {
  const current = dateKey(date)
  const from = monthDayKey(start)
  const to = monthDayKey(end)

  if (from === null || to === null) {
    return false
  }

  if (from <= to) {
    return current >= from && current <= to
  }

  /* Новогодний диапазон переходит через год: декабрь → январь. */
  return current >= from || current <= to
}

export function isHolidayLayerActive(layer, date = new Date()) {
  if (!layer || layer.enabled === false) {
    return false
  }

  if (!layer.auto) {
    return true
  }

  return isDateInRange(date, layer.start, layer.end)
}

const holidayLayers = ref([...DEFAULT_HOLIDAY_LAYERS])
const holidayDate = ref(new Date())

export function refreshHolidayDate(date = new Date()) {
  holidayDate.value = date
}

export function setHolidayLayers(raw) {
  holidayLayers.value = normalizeHolidayLayers(raw)
  refreshHolidayDate()
}

export function serializeHolidayLayers(layers) {
  return JSON.stringify(normalizeHolidayLayers(layers))
}

const activeLayer = computed(() => {
  const layers = holidayLayers.value

  for (let i = layers.length - 1; i >= 0; i -= 1) {
    if (isHolidayLayerActive(layers[i], holidayDate.value)) {
      return layers[i]
    }
  }

  return null
})

export function useHolidayDecor() {
  return {
    holidayLayers,
    activeLayer,
    activePreset: computed(() => activeLayer.value?.preset || ''),
    refreshHolidayDate
  }
}
