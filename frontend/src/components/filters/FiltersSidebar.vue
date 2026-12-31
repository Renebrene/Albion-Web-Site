<template>
  <aside class="filters-sidebar" :class="{ 'is-disabled': disabled }">
    <div class="sidebar-head">
      <h2>
        {{
          mode === 'list'
            ? countLabel || 'Список конструкций'
            : 'Интерактивная карта'
        }}
      </h2>
    </div>

    <!--
      Результаты умного чата — самостоятельная выборка: фильтры каталога к
      ней не применяются. Поэтому контролы погашены и объяснены, иначе они
      выглядят рабочими, но ни на что не влияют.
    -->
    <section
      v-if="disabled"
      class="filter-section filters-disabled-note"
      role="status"
    >
      Показаны результаты умного чата — фильтры каталога к ним не применяются.
      Нажмите «Сбросить» на плашке, чтобы вернуться к каталогу.
    </section>

    <!-- Активный поиск по точке: чем сужена выдача и как это снять -->
    <section v-if="pointFilter" class="filter-section point-filter-section">
      <div class="section-label">Поиск по точке</div>

      <div class="point-filter-row">
        <span class="point-filter-text">
          {{ pointFilter.title }}
        </span>

        <button
          type="button"
          class="point-filter-remove"
          title="Убрать точку и показать весь каталог"
          @click="emit('remove-point')"
        >
          снять
        </button>
      </div>

      <div v-if="pointFilter.address" class="point-filter-address">
        {{ pointFilter.address }}
      </div>
    </section>

    <section v-if="layout !== 'new'" class="filter-section">
      <div class="section-title-row month-title-row">
        <div class="section-label">Свободные месяцы</div>

        <div class="logic-wrap">
          <span
            class="logic-help"
            tabindex="0"
            role="button"
            aria-label="Пояснение: И — одновременно все свободные месяцы, ИЛИ — свободен хотя бы один месяц из запрошенных"
          >
            ?
            <span class="logic-tooltip">
              И – одновременно все свободные месяцы, ИЛИ – свободен хотя бы один
              месяц из запрошенных
            </span>
          </span>

          <div class="logic-switch">
            <button
              type="button"
              :class="{ active: monthLogic === 'AND' }"
              :aria-pressed="monthLogic === 'AND'"
              :disabled="disabled || monthSelectionCount <= 1"
              :title="
                monthSelectionCount <= 1
                  ? 'Выберите больше одного месяца'
                  : 'Все выбранные месяцы должны быть свободны'
              "
              @click="$emit('update:monthLogic', 'AND')"
            >
              И
            </button>

            <button
              type="button"
              :class="{ active: monthLogic === 'OR' }"
              :aria-pressed="monthLogic === 'OR'"
              :disabled="disabled || monthSelectionCount <= 1"
              :title="
                monthSelectionCount <= 1
                  ? 'Выберите больше одного месяца'
                  : 'Свободен хотя бы один из выбранных месяцев'
              "
              @click="$emit('update:monthLogic', 'OR')"
            >
              ИЛИ
            </button>
          </div>
        </div>
      </div>

      <div class="chips">
        <button
          v-for="month in months"
          :key="month.value"
          type="button"
          class="chip"
          :class="{
            active: isMonthActive(month.value),
            'is-unavailable': isMonthUnavailable(month.value)
          }"
          :aria-pressed="isMonthActive(month.value)"
          :disabled="disabled || isMonthUnavailable(month.value)"
          :title="monthTitle(month.value)"
          @click="toggleMonth(month.value)"
        >
          {{ month.label }}
        </button>
      </div>
    </section>

    <section v-if="layout !== 'new'" class="filter-section">
      <div class="section-label">Формат</div>

      <div class="chips">
        <button
          v-for="type in types"
          :key="type"
          type="button"
          class="chip"
          :class="{
            active: isTypeActive(type),
            'is-unavailable': isTypeUnavailable(type)
          }"
          :aria-pressed="isTypeActive(type)"
          :disabled="isTypeDisabled(type)"
          :title="typeTitle(type)"
          @click="toggleType(type)"
        >
          {{ type }}
        </button>
      </div>
    </section>

    <section class="filter-section cities-section">
      <div class="section-title-row">
        <div class="section-label">
          Города / районы ({{ selectedCities.length }} из {{ cities.length }})
        </div>

        <div class="city-actions">
          <button
            type="button"
            title="Очистить выбор — будут показаны все города"
            aria-label="Очистить выбор городов"
            :disabled="disabled"
            @click="clearCities"
          >
            <q-icon name="filter_alt_off" size="16px" />
          </button>
        </div>
      </div>

      <div class="cities-list">
        <div
          v-for="city in sortedCities"
          :key="city"
          class="city-row"
          :class="{ active: selectedCities.includes(city) }"
        >
          <button
            type="button"
            class="city-check-button"
            :aria-label="`Выбрать город ${city}`"
            :aria-pressed="selectedCities.includes(city)"
            :disabled="disabled"
            @click.stop="toggleCity(city)"
          >
            <span class="city-check">
              <span v-if="selectedCities.includes(city)">✓</span>
            </span>
          </button>

          <button
            type="button"
            class="city-name-button"
            :disabled="disabled"
            @click="onCityNameClick(city)"
          >
            <span class="city-name">{{ city }}</span>
          </button>
        </div>
      </div>
    </section>
  </aside>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  /* Текущий режим рабочей области: 'map' | 'list' — от него зависит заголовок. */
  mode: {
    type: String,
    default: 'map'
  },

  /* Например, «1567 рекламных сторон» — заголовок в режиме «Список». */
  countLabel: {
    type: String,
    default: ''
  },

  /*
   * Фильтры недоступны: сейчас так помечаются результаты умного чата —
   * это самостоятельная выборка, к которой фильтры каталога не применяются.
   * Контролы гасятся, а не молча игнорируются.
   */
  disabled: {
    type: Boolean,
    default: false
  },

  /* Вариант отображения: old | new. */
  layout: {
    type: String,
    default: 'old'
  },

  /*
   * Активный поиск по точке: строка-фильтр в блоке фильтров, чтобы было
   * видно, чем сужена выдача. null — точки нет.
   */
  pointFilter: {
    type: Object,
    default: null
  },

  selectedMonths: {
    type: Array,
    default: () => []
  },

  monthLogic: {
    type: String,
    default: 'OR'
  },

  selectedTypes: {
    type: Array,
    default: () => []
  },

  selectedCities: {
    type: Array,
    default: () => []
  },

  months: {
    type: Array,
    default: () => []
  },

  types: {
    type: Array,
    default: () => []
  },

  cities: {
    type: Array,
    default: () => []
  },

  /*
   * Экспериментальная логика: списки форматов и месяцев, доступных в
   * выбранных городах. null — ограничение выключено (текущая логика).
   */
  availableTypes: {
    type: Array,
    default: null
  },

  availableMonths: {
    type: Array,
    default: null
  }
})

const emit = defineEmits([
  'update:selectedMonths',
  'update:monthLogic',
  'update:selectedTypes',
  'update:selectedCities',
  'focus-city',
  'remove-point'
])

/* Выбранные города поднимаем наверх списка. */
const sortedCities = computed(() => {
  const selected = new Set(props.selectedCities || [])
  if (!selected.size) return props.cities || []
  const list = props.cities || []
  const top = []
  const rest = []
  for (const city of list) {
    if (selected.has(city)) top.push(city)
    else rest.push(city)
  }
  return [...top, ...rest]
})

const unavailableMonths = computed(() => {
  if (!Array.isArray(props.availableMonths)) {
    return new Set()
  }

  const available = new Set(props.availableMonths)

  return new Set(
    (props.months || [])
      .map(month => month.value)
      .filter(value => !available.has(value))
  )
})

const unavailableTypes = computed(() => {
  if (!Array.isArray(props.availableTypes)) {
    return new Set()
  }

  const available = new Set(props.availableTypes)

  return new Set((props.types || []).filter(type => !available.has(type)))
})

/* Выбранные и доступные сейчас — именно они считаются активными. */
const activeSelectedMonths = computed(() =>
  (props.selectedMonths || []).filter(
    value => !unavailableMonths.value.has(value)
  )
)

const activeSelectedTypes = computed(() =>
  (props.selectedTypes || []).filter(type => !unavailableTypes.value.has(type))
)

const monthSelectionCount = computed(() => activeSelectedMonths.value.length)

function isMonthUnavailable(value) {
  return unavailableMonths.value.has(value)
}

function isMonthActive(value) {
  return !isMonthUnavailable(value) && props.selectedMonths.includes(value)
}

function monthTitle(value) {
  if (!isMonthUnavailable(value)) {
    return undefined
  }

  return 'В выбранных городах и районах нет свободных конструкций в этот месяц'
}

function isTypeUnavailable(type) {
  return unavailableTypes.value.has(type)
}

function isTypeActive(type) {
  return !isTypeUnavailable(type) && props.selectedTypes.includes(type)
}

function isTypeDisabled(type) {
  if (props.disabled || isTypeUnavailable(type)) {
    return true
  }

  return (
    activeSelectedTypes.value.length === 1 &&
    activeSelectedTypes.value.includes(type)
  )
}

function typeTitle(type) {
  if (props.disabled) {
    return 'Недоступно в результатах умного чата'
  }

  if (isTypeUnavailable(type)) {
    return 'Формат не представлен в выбранных городах и районах'
  }

  if (
    activeSelectedTypes.value.length === 1 &&
    activeSelectedTypes.value.includes(type)
  ) {
    return 'Должен остаться хотя бы один формат'
  }

  return undefined
}

function toggleMonth(value) {
  if (props.disabled || isMonthUnavailable(value)) {
    return
  }

  const values = [...props.selectedMonths]
  const index = values.indexOf(value)

  if (index === -1) {
    values.push(value)
  } else {
    /* Как и с форматами: минимум один доступный месяц должен остаться. */
    if (activeSelectedMonths.value.length <= 1) {
      return
    }

    values.splice(index, 1)
  }

  emit('update:selectedMonths', values)
}

function toggleType(value) {
  if (props.disabled || isTypeUnavailable(value)) {
    return
  }

  const values = [...props.selectedTypes]
  const index = values.indexOf(value)

  if (index === -1) {
    values.push(value)
  } else {
    // Нельзя снять последний выбранный доступный формат.
    if (activeSelectedTypes.value.length === 1) {
      return
    }

    values.splice(index, 1)
  }

  emit('update:selectedTypes', values)
}

function focusCity(value) {
  emit('focus-city', value)
}

/*
 * Название города:
 * - в карте — просто переносит карту к городу (выбор — чекбоксом);
 * - в списке карта скрыта, переносить нечего, поэтому клик работает
 *   как чекбокс: отмечает/снимает город в мультивыборе.
 */
function onCityNameClick(value) {
  if (props.disabled) {
    return
  }

  if (props.mode !== 'list') {
    focusCity(value)
    return
  }

  toggleCity(value)
}

function toggleCity(value) {
  if (props.disabled) {
    return
  }

  const values = [...props.selectedCities]
  const index = values.indexOf(value)

  if (index === -1) {
    values.push(value)
  } else {
    values.splice(index, 1)
  }

  emit('update:selectedCities', values)
}

/*
 * Пустой массив = «выбрано всё»: фильтр по городу не применяется,
 * все чекбоксы сняты. Это же состояние получается после снятия
 * последнего чекбокса.
 */
function clearCities() {
  if (props.disabled) {
    return
  }

  emit('update:selectedCities', [])
}
</script>

<style scoped>
.filters-sidebar {
  height: 100%;
  /* Прокручивается только список городов/районов (см. .cities-list):
     остальные фильтры всегда на виду. */
  overflow: hidden;
  display: flex;
  flex-direction: column;
  background: #fff;
  border-right: 1px solid #e5e9eb;
  /* Верхний отступ переехал в .sidebar-head — чтобы его фон закрывал
     прокручиваемые фильтры, когда заголовок закреплён. */
  padding: 0 20px 30px;
}

/* Заголовок «Интерактивная карта» закреплён: фильтры прокручиваются под
   ним, а не уносят его вверх. */
.sidebar-head {
  position: sticky;
  top: 0;
  z-index: 5;

  padding: 28px 0 22px;

  background: #fff;
}

/* Отступ до первого блока даёт padding-bottom заголовка, второй не нужен. */
.sidebar-head + .filter-section {
  margin-top: 0;
}

/* Пояснение вместо активных фильтров (результаты умного чата). */
.filters-disabled-note {
  padding: 10px 12px;

  border-radius: 9px;
  background: #f5f7f8;

  color: #52606a;

  font-size: 11px;
  line-height: 1.45;
}

/* Погашенные фильтры не должны выглядеть рабочими. */
.filters-sidebar.is-disabled .filter-section:not(.filters-disabled-note) {
  opacity: 0.6;
}

.filters-sidebar.is-disabled button:disabled {
  cursor: not-allowed;
}

.filters-sidebar.is-disabled .city-name-button:hover .city-name {
  color: inherit;
}

.eyebrow {
  margin-bottom: 6px;
  color: var(--albion-accent);
  font-size: 9px;
  font-weight: 900;
  letter-spacing: 1.8px;
}

.sidebar-head h2 {
  margin: 0;
  color: #17212b;
  font-size: 21px;
  line-height: 1.1;
  letter-spacing: -0.4px;
}

.filter-section {
  margin-top: 22px;
  flex-shrink: 0;
}

/* Блок городов забирает оставшуюся высоту панели, а прокручивается
   только сам список (см. .cities-list). */
.cities-section {
  flex: 1 1 0;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

/* Строка активного поиска по точке. */
.point-filter-row {
  display: flex;
  align-items: center;
  justify-content: space-between;

  gap: 8px;
}

.point-filter-text {
  font-size: 12px;
  font-weight: 700;
}

.point-filter-remove {
  padding: 2px 8px;

  border: 1px dashed currentColor;
  border-radius: 6px;

  background: transparent;

  color: var(--albion-accent, #e12a1f);
  cursor: pointer;

  font-size: 11px;
  font-weight: 800;
}

.point-filter-remove:hover {
  background: rgba(225, 42, 31, 0.08);
}

.point-filter-address {
  margin-top: 4px;

  color: #66727c;

  font-size: 11px;
  line-height: 1.35;
}

.section-label {
  margin-bottom: 9px;
  color: #68757e;
  font-size: 9px;
  font-weight: 900;
  letter-spacing: 1px;
  text-transform: uppercase;
}

.logic-wrap {
  display: flex;
  align-items: center;
  gap: 6px;
}

.logic-help {
  /* position намеренно не задаём: тултип позиционируется относительно
     всей строки (см. .month-title-row), иначе он уходит влево за край. */
  width: 16px;
  height: 16px;
  flex: 0 0 16px;

  display: inline-flex;
  align-items: center;
  justify-content: center;

  border-radius: 50%;
  border: 1px solid #cdd5da;
  background: #f7f8f9;

  color: #6b7881;
  font-size: 10px;
  font-weight: 800;

  cursor: help;
}

.logic-tooltip {
  position: absolute;
  top: calc(100% + 8px);
  right: 0;

  /* Ширина ограничена шириной строки, чтобы тултип не выходил за сайдбар
     (у сайдбара overflow-y: auto — всё, что вылезает влево, обрезается). */
  width: min(240px, 100%);
  padding: 8px 10px;

  border-radius: 8px;
  background: #17212b;
  color: #fff;

  font-size: 11px;
  font-weight: 400;
  line-height: 1.4;
  letter-spacing: 0;

  text-transform: none;
  white-space: normal;
  word-wrap: break-word;

  opacity: 0;
  visibility: hidden;
  pointer-events: none;

  transition:
    opacity 0.15s ease,
    visibility 0.15s ease;

  z-index: 30;
}

.logic-help:hover .logic-tooltip,
.logic-help:focus .logic-tooltip {
  opacity: 1;
  visibility: visible;
}

.logic-switch {
  display: flex;
  gap: 2px;
  padding: 2px;
  border-radius: 7px;
  background: #f1f3f4;
}

.logic-switch button {
  min-width: 27px;
  height: 22px;
  padding: 0 6px;
  border: 0;
  border-radius: 5px;
  background: transparent;
  color: #7b878f;
  cursor: pointer;
  font-size: 8px;
  font-weight: 900;
}

.logic-switch button.active {
  background: #fff;
  color: #17212b;
  box-shadow: 0 1px 4px rgba(20, 30, 40, 0.1);
}

.chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.chip {
  padding: 7px 9px;
  border: 1px solid #e1e6e9;
  border-radius: 8px;
  background: #fff;
  color: #52606a;
  cursor: pointer;
  font-size: 10px;
  font-weight: 700;
  transition: 0.12s ease;
}

.chip:hover:not(:disabled) {
  border-color: #d1d8dc;
}

.chip:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}
/* Последний оставшийся выбранный формат: активный, но не кликабельный.
   !important перебивает глобальные стили Quasar для [disabled]. */
.chip.active:disabled {
  opacity: 1 !important;
  cursor: default !important;
}

.chip.active {
  border-color: var(--albion-accent);
  background: var(--albion-accent);
  color: #fff;
}

/* Экспериментальная логика: нет в выбранных городах/районах — светло-серый
   и некликабельный, даже если чип остался в выбранном наборе. */
.chip.is-unavailable,
.chip.is-unavailable:disabled {
  border-color: #e7ebee;
  background: #f1f3f5;
  color: #b9c1c7;
  opacity: 1 !important;
  cursor: not-allowed !important;
  box-shadow: none;
}

.section-title-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 9px;
}

/* Строка «Свободные месяцы» — точка привязки тултипа подсказки. */
.month-title-row {
  position: relative;
}

.section-title-row .section-label {
  margin-bottom: 0;
}

.city-actions {
  display: flex;
  gap: 6px;
}

.city-actions button {
  width: 26px;
  height: 26px;

  display: grid;
  place-items: center;

  padding: 0;

  border: 0;
  border-radius: 7px;

  background: transparent;
  color: #68757e;

  cursor: pointer;

  transition:
    background 0.15s ease,
    color 0.15s ease;
}

.city-actions button:hover {
  background: #f0f3f4;
  color: #17212b;
}

.cities-list {
  flex: 1 1 auto;
  min-height: 80px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.city-row {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  min-height: 28px;
  padding: 3px 7px;
  border-radius: 7px;
  background: transparent;
  color: #52606a;
}

.city-row:hover {
  background: #f5f6f7;
}

.city-row.active {
  color: #17212b;
}

.city-check-button,
.city-name-button {
  margin: 0;
  padding: 0;
  border: 0;
  background: transparent;
  cursor: pointer;
}

.city-check-button {
  flex: 0 0 14px;
  width: 14px;
  height: 20px;
  display: grid;
  place-items: center;
}

.city-check {
  width: 14px;
  height: 14px;
  display: grid;
  place-items: center;
  border: 1px solid #d4dadd;
  border-radius: 4px;
  background: #fff;
  color: #fff;
  font-size: 9px;
  font-weight: 900;
}

.city-row.active .city-check {
  border-color: var(--albion-accent);
  background: var(--albion-accent);
}

.city-name-button {
  flex: 1;
  min-width: 0;
  text-align: left;
  color: inherit;
}

.city-name-button:hover .city-name {
  color: var(--albion-accent);
}

.city-name {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 11px;
  font-weight: 600;
}
</style>
