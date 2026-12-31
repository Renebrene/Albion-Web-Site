import { ref } from 'vue'

/*
 * Экспериментальная логика левой панели фильтров: при выборе городов и
 * районов недоступные в них форматы и месяцы становятся светло-серыми и
 * некликабельными. По умолчанию выключена — сохраняется текущая логика.
 */
const enabled = ref(false)

export function setFilterAvailability(value) {
  enabled.value = ['true', '1', 'on', 'yes'].includes(
    String(value ?? '')
      .trim()
      .toLowerCase()
  )
}

export function useFilterAvailability() {
  return { filterAvailabilityEnabled: enabled }
}
