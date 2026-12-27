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
              :disabled="disabled || selectedMonths.length <= 1"
              :title="
                selectedMonths.length <= 1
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
              :disabled="disabled || selectedMonths.length <= 1"
              :title="
                selectedMonths.length <= 1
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
          :class="{ active: selectedMonths.includes(month.value) }"
          :aria-pressed="selectedMonths.includes(month.value)"
          :disabled="disabled"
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
          :class="{ active: selectedTypes.includes(type) }"
          :aria-pressed="selectedTypes.includes(type)"
          :disabled="
            disabled ||
            (selectedTypes.length === 1 && selectedTypes.includes(type))
          "
          :title="
            disabled
              ? 'Недоступно в результатах умного чата'
              : selectedTypes.length === 1 && selectedTypes.includes(type)
                ? 'Должен остаться хотя бы один формат'
                : undefined
          "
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

      <div
        ref="citiesListRef"
        class="cities-list"
        @mouseenter="pauseCityScroll"
        @mouseleave="resumeCityScroll"
        @focusin="pauseCityScroll"
        @focusout="resumeCityScroll"
      >
        <template
          v-for="copy in sortedCities.length > 8 ? [0, 1] : [0]"
          :key="'copy-' + copy"
        >
          <div
            v-for="city in sortedCities"
            :key="copy + '-' + city"
            class="city-row"
            :class="{ active: selectedCities.includes(city) }"
            :aria-hidden="copy === 1 ? 'true' : undefined"
          >
            <button
              type="button"
              class="city-check-button"
              :aria-label="copy === 1 ? undefined : `Выбрать город ${city}`"
              :aria-pressed="selectedCities.includes(city)"
              :disabled="disabled"
              :tabindex="copy === 1 ? -1 : undefined"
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
              :tabindex="copy === 1 ? -1 : undefined"
              @click="onCityNameClick(city)"
            >
              <span class="city-name">{{ city }}</span>
            </button>
          </div>
        </template>
      </div>
    </section>
  </aside>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'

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

/* Бесконечный автоскролл списка городов/районов (пауза при наведении/фокусе). */
const citiesListRef = ref(null)
let cityScrollRaf = null
let cityScrollPaused = false
let cityScrollLastTs = 0

function pauseCityScroll() {
  cityScrollPaused = true
}

function resumeCityScroll() {
  cityScrollPaused = false
}

function stopCityScroll() {
  if (cityScrollRaf) {
    cancelAnimationFrame(cityScrollRaf)
    cityScrollRaf = null
  }
}

function startCityScroll() {
  stopCityScroll()
  cityScrollLastTs = 0
  const step = ts => {
    const el = citiesListRef.value
    if (!el) {
      cityScrollRaf = requestAnimationFrame(step)
      return
    }
    const reduceMotion =
      document.documentElement.classList.contains('a11y-reduce-motion')
    if (!cityScrollPaused && !reduceMotion) {
      if (!cityScrollLastTs) cityScrollLastTs = ts
      const dt = Math.min(40, ts - cityScrollLastTs)
      cityScrollLastTs = ts
      const max = el.scrollHeight - el.clientHeight
      if (max > 8) {
        el.scrollTop += dt * 0.02
        /* Бесшовный цикл: вторая половина — дубликат списка. */
        const half = el.scrollHeight / 2
        if (half > 0 && el.scrollTop >= half) {
          el.scrollTop -= half
        } else if (el.scrollTop >= max - 1) {
          el.scrollTop = 0
        }
      }
    } else {
      cityScrollLastTs = 0
    }
    cityScrollRaf = requestAnimationFrame(step)
  }
  cityScrollRaf = requestAnimationFrame(step)
}

onMounted(() => {
  startCityScroll()
})

onBeforeUnmount(() => {
  stopCityScroll()
})

watch(
  () => props.cities?.length || 0,
  () => {
    const el = citiesListRef.value
    if (el) el.scrollTop = 0
  }
)

function toggleMonth(value) {
  if (props.disabled) {
    return
  }

  const values = [...props.selectedMonths]
  const index = values.indexOf(value)

  if (index === -1) {
    values.push(value)
  } else {
    /* Как и с форматами: минимум один месяц должен остаться выбранным. */
    if (values.length <= 1) {
      return
    }

    values.splice(index, 1)
  }

  emit('update:selectedMonths', values)
}

function toggleType(value) {
  if (props.disabled) {
    return
  }

  const values = [...props.selectedTypes]
  const index = values.indexOf(value)

  if (index === -1) {
    values.push(value)
  } else {
    // Нельзя снять последний выбранный формат.
    if (values.length === 1) {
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
/* Последний оставшийся выбранный формат: активный, но не кликабельный. */
.chip.active:disabled {
  opacity: 1;
  cursor: default;
}

.chip.active {
  border-color: var(--albion-accent);
  background: var(--albion-accent);
  color: #fff;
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
