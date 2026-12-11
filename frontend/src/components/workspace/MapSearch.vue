<template>
  <div class="search-box">
    <div class="search-card">
      <div class="count">{{ count }}</div>

      <input
        :value="modelValue"
        type="search"
        :placeholder="disabled ? disabledPlaceholder : placeholder"
        :disabled="disabled"
        autocomplete="off"
        role="combobox"
        aria-autocomplete="list"
        aria-controls="search-suggestions"
        :aria-expanded="showSuggestions ? 'true' : 'false'"
        :aria-activedescendant="activeDescendant"
        @input="onInput"
        @focus="onFocus"
        @keydown="onKeydown"
        @blur="onBlur"
      />

      <div v-if="showMode" class="search-mode">
        <button
          v-if="!isOfflineMap"
          type="button"
          :class="{ active: mode === 'address' }"
          @click="setMode('address')"
        >
          Адрес
        </button>

        <button
          type="button"
          :class="{ active: mode === 'coords' }"
          @click="setMode('coords')"
        >
          Координаты
        </button>
      </div>

      <!--
        Кнопка «Найти» нужна только там, где поиск запускается вручную —
        в режиме точки (геокодер). В карте и списке фильтр применяется на
        лету, и кнопка ничего не делала.
      -->
      <button
        v-if="showMode"
        type="button"
        class="search-icon"
        title="Найти"
        :disabled="disabled"
        @click="onSearch"
      >
        ⌕
      </button>

      <button
        v-if="hasValue"
        type="button"
        class="clear-button"
        title="Очистить поле"
        aria-label="Очистить поле"
        :disabled="disabled"
        @mousedown.prevent
        @click="clearField"
      >
        <span aria-hidden="true">×</span>
      </button>
    </div>

    <div v-if="loading" class="search-hint" role="status">Ищем адрес…</div>
    <div v-else-if="error" class="search-hint search-hint--error" role="alert">
      {{ error }}
    </div>
    <div
      v-else-if="isPointMode && isOfflineMap"
      class="search-hint"
      role="status"
    >
      Оффлайн-карта: геокодер недоступен, поиск по адресу отключён.
    </div>

    <!-- Подсказки адреса: выпадающий список по режиму поиска. -->
    <div
      v-if="showSuggestions"
      id="search-suggestions"
      ref="suggestionsRef"
      class="search-suggestions"
      role="listbox"
      aria-label="Подсказки адреса"
    >
      <div v-if="suggestLoading" class="search-suggestion-state" role="status">
        Ищем адрес…
      </div>
      <div
        v-else-if="suggestError"
        class="search-suggestion-state search-suggestion-state--error"
        role="alert"
      >
        {{ suggestError }}
      </div>
      <button
        v-for="(suggestion, index) in suggestions"
        :id="suggestionOptionId(index)"
        :key="suggestion.id || index"
        type="button"
        class="search-suggestion"
        :class="{ 'is-active': index === activeIndex }"
        role="option"
        :aria-selected="index === activeIndex ? 'true' : 'false'"
        @mousedown.prevent
        @mouseenter="activeIndex = index"
        @click="selectSuggestion(suggestion)"
      >
        <span class="search-suggestion-title">
          {{ suggestion.title }}
        </span>
        <span v-if="suggestion.subtitle" class="search-suggestion-sub">
          {{ suggestion.subtitle }}
        </span>
      </button>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'

import { mapEffectiveEngine } from '../../config/mapConfig'
import { suggestAddress } from '../../services/geoApi'
import { searchQueryForCatalog } from '../../utils/layout'

const props = defineProps({
  modelValue: {
    type: String,
    default: ''
  },

  /* Число найденного; в режиме точки до фиксации приходит прочерк. */
  count: {
    type: [Number, String],
    default: 0
  },

  /* Переключатель Координаты/Адрес — только в режиме поиска по точке. */
  showMode: {
    type: Boolean,
    default: false
  },

  /* map | list | point — от него зависит набор подсказок. */
  workspaceMode: {
    type: String,
    default: 'map'
  },

  /* Синхронные подсказки по адресам конструкций (каталог). */
  constructionSuggestions: {
    type: Function,
    default: null
  },

  mode: {
    type: String,
    default: 'coords'
  },

  /* Ошибка геокодирования/координат — показывается под строкой поиска. */
  error: {
    type: String,
    default: ''
  },

  /* Идёт поиск адреса на сервере (не подсказки). */
  loading: {
    type: Boolean,
    default: false
  },

  /* Строка поиска недоступна (например, в результатах умного чата). */
  disabled: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits([
  'update:modelValue',
  'update:mode',
  'search',
  'select-suggestion'
])

/* Оффлайн-карта (PMTiles) работает без геокодера. */
const isOfflineMap = computed(() => mapEffectiveEngine.value === 'pmtiles')

const placeholder = computed(() => {
  if (!props.showMode) {
    return 'Адрес, город, улица или формат'
  }

  if (isOfflineMap.value) {
    return 'Геокодер недоступен в оффлайн-режиме'
  }

  return props.mode === 'coords'
    ? 'Координаты: 47.2315, 39.7233'
    : 'Введите адрес'
})

const disabledPlaceholder = 'Фильтры недоступны в результатах чата'

/*
 * В карте и списке подсказки — адреса конструкций из каталога.
 * Геокодер используется только в режиме точки.
 */
const suggestions = ref([])
const suggestLoading = ref(false)
const suggestError = ref('')
let suggestTimer = null
let suggestSeq = 0
let blurTimer = null

/* Активная подсказка для клавиатуры: -1 — ни одна. */
const activeIndex = ref(-1)
const suggestionsRef = ref(null)

const hasValue = computed(() => String(props.modelValue || '').length > 0)

const activeSuggestion = computed(() =>
  activeIndex.value >= 0 ? suggestions.value[activeIndex.value] || null : null
)

function suggestionOptionId(index) {
  return `search-suggestion-opt-${index}`
}

const activeDescendant = computed(() => {
  const index = activeIndex.value

  return index >= 0 && suggestions.value[index]
    ? suggestionOptionId(index)
    : undefined
})

function clearBlurTimer() {
  if (blurTimer) {
    clearTimeout(blurTimer)
    blurTimer = null
  }
}

/*
 * Набор подсказок зависит от режима:
 *   список и карта — только адреса конструкций из каталога;
 *   точка — только геокодер (в режиме «Адрес»).
 */
const isPointMode = computed(() => props.workspaceMode === 'point')

const canGeocode = computed(
  () => isPointMode.value && props.mode === 'address' && !isOfflineMap.value
)

const canUseConstruction = computed(
  () => props.workspaceMode === 'map' || props.workspaceMode === 'list'
)

const canSuggest = computed(() => canGeocode.value || canUseConstruction.value)

const showSuggestions = computed(
  () =>
    canSuggest.value &&
    (suggestLoading.value || suggestError.value || suggestions.value.length > 0)
)

function clearField() {
  clearSuggestions()
  emit('update:modelValue', '')
}

function clearSuggestions() {
  suggestions.value = []
  suggestError.value = ''
  suggestLoading.value = false
  suggestSeq += 1
  activeIndex.value = -1

  clearBlurTimer()

  if (suggestTimer) {
    clearTimeout(suggestTimer)
    suggestTimer = null
  }
}

/* Выбранная стрелками подсказка не должна уезжать за пределы списка. */
async function scrollActiveIntoView() {
  await nextTick()

  const list = suggestionsRef.value

  if (!list) {
    return
  }

  const active = list.querySelector('.search-suggestion.is-active')

  active?.scrollIntoView({ block: 'nearest' })
}

/*
 * Клавиатура в подсказках: ↑/↓ — выбор, Enter — подставить, Esc — закрыть.
 * Без этого список был доступен только мышью.
 */
function onKeydown(event) {
  const key = event.key

  if (key === 'Escape') {
    clearSuggestions()
    return
  }

  if (key === 'Enter') {
    if (activeSuggestion.value) {
      event.preventDefault()
      selectSuggestion(activeSuggestion.value)
      return
    }

    /* Enter без стрелок выбирает первую подсказку — сразу переход к точке. */
    if (suggestions.value.length) {
      event.preventDefault()
      selectSuggestion(suggestions.value[0])
      return
    }

    onSearch()
    return
  }

  if (key !== 'ArrowDown' && key !== 'ArrowUp') {
    return
  }

  const count = suggestions.value.length

  if (!count) {
    return
  }

  /* Иначе каретка прыгает в начало/конец поля. */
  event.preventDefault()

  const step = key === 'ArrowDown' ? 1 : -1

  activeIndex.value =
    activeIndex.value < 0
      ? step > 0
        ? 0
        : count - 1
      : (activeIndex.value + step + count) % count

  void scrollActiveIntoView()
}

async function loadSuggestions(query) {
  const value = String(query || '').trim()

  if (value.length < 3) {
    suggestions.value = []
    return
  }

  /*
   * Набрали латиницей («rjcvjyfdnjd»)? Геокодер понимает только
   * русский текст — переводим раскладку и спрашиваем его уже по-русски.
   */
  const geocodeQuery = searchQueryForCatalog(value)

  const seq = ++suggestSeq
  suggestLoading.value = true
  suggestError.value = ''

  try {
    const result = await suggestAddress(geocodeQuery)

    if (seq !== suggestSeq) {
      return
    }

    const local = suggestions.value.filter(
      suggestion => suggestion.kind === 'construction'
    )
    const remote = Array.isArray(result?.suggestions) ? result.suggestions : []
    const seen = new Set(local.map(item => item.display_name))

    suggestions.value = [
      ...local,
      ...remote.filter(item => !seen.has(item.display_name))
    ]

    activeIndex.value = -1
  } catch (error) {
    if (seq === suggestSeq && !suggestions.value.length) {
      suggestError.value = 'Не удалось получить подсказки адреса'
    }
  } finally {
    if (seq === suggestSeq) {
      suggestLoading.value = false
    }
  }
}

function onInput(event) {
  const value = event.target.value

  emit('update:modelValue', value)
  clearSuggestions()

  if (!canSuggest.value || value.trim().length < 3) {
    return
  }

  /* Адреса конструкций показываем сразу, без запроса к геокодеру. */
  if (
    canUseConstruction.value &&
    typeof props.constructionSuggestions === 'function'
  ) {
    const local = props.constructionSuggestions(searchQueryForCatalog(value))

    suggestions.value = Array.isArray(local) ? local : []
  }

  if (!canGeocode.value) {
    return
  }

  suggestTimer = setTimeout(() => {
    suggestTimer = null
    void loadSuggestions(value)
  }, 300)
}

function selectSuggestion(suggestion) {
  /*
   * Само поле не перезаписываем: в карте/списке пользователь продолжает
   * видеть свой запрос, а в point-режиме адрес в поле выставит родитель
   * (там он же фиксирует точку).
   */
  clearSuggestions()
  emit('select-suggestion', suggestion)
}

function setMode(mode) {
  clearSuggestions()
  emit('update:mode', mode)
}

function onBlur() {
  /* Даём сработать клику по подсказке, затем закрываем список. */
  clearBlurTimer()
  blurTimer = window.setTimeout(() => {
    blurTimer = null
    clearSuggestions()
  }, 150)
}

function onFocus() {
  /* Вернулись в поле — старый blur-таймер не должен гасить новые подсказки. */
  clearBlurTimer()
}

function onSearch() {
  clearSuggestions()

  /*
   * Отправка латиницей: подставляем в поле русский вариант, чтобы
   * и поиск, и URL содержали то, что реально ищется в каталоге.
   */
  const converted = searchQueryForCatalog(props.modelValue)

  if (converted && converted !== String(props.modelValue || '').trim()) {
    emit('update:modelValue', converted)
  }

  emit('search')
}

watch(
  () => [props.mode, props.showMode, props.workspaceMode],
  () => clearSuggestions()
)

/* В оффлайн-режиме адресный геокодер недоступен — остаются координаты. */
watch(
  isOfflineMap,
  offline => {
    if (offline && props.mode === 'address') {
      emit('update:mode', 'coords')
    }
  },
  { immediate: true }
)

onBeforeUnmount(clearSuggestions)
</script>

<style scoped>
.search-box {
  position: relative;

  /* Занимает всё оставшееся место в строке с переключателем режимов,
     но может сжиматься на узких экранах. */
  flex: 1 1 240px;
  width: auto;
  min-width: 0;
  max-width: 100%;
}

.search-card {
  position: static;

  width: 100%;
  max-width: 100%;
  height: 38px;

  display: flex;
  align-items: center;
  gap: 6px;

  padding: 0 6px 0 9px;

  background: rgba(255, 255, 255, 0.97);

  border: 1px solid rgba(220, 225, 228, 0.9);

  border-radius: 11px;

  box-shadow: 0 8px 26px rgba(25, 35, 45, 0.13);
}

.search-card:focus-within {
  border-color: #17212b;
  box-shadow: 0 0 0 3px rgba(23, 33, 43, 0.07);
}

/* счётчик — слева */
.count {
  padding: 4px 7px;

  border-radius: 8px;

  background: #17212b;

  color: #fff;

  font-size: 11px;
  font-weight: 800;

  white-space: nowrap;
}

.search-card input {
  min-width: 0;
  flex: 1;

  border: 0;
  outline: 0;

  background: transparent;

  color: #17212b;

  font-size: 12px;
}

.search-card input::placeholder {
  color: #9aa5ac;
}

.search-card input[type='search']::-webkit-search-cancel-button {
  display: none;
}

.search-card input[type='search']::-webkit-search-decoration {
  display: none;
}

/* Своя кнопка очистки: крестик в кружочке в конце строки. */
.clear-button {
  flex: 0 0 auto;

  width: 22px;
  height: 22px;
  padding: 0;

  border: 1px solid rgba(23, 33, 43, 0.18);
  border-radius: 50%;

  background: rgba(23, 33, 43, 0.06);
  color: #17212b;

  font-size: 15px;
  font-weight: 700;
  line-height: 1;

  cursor: pointer;
}

.clear-button:hover {
  background: rgba(23, 33, 43, 0.12);
  border-color: rgba(23, 33, 43, 0.32);
}

.clear-button:focus-visible {
  outline: 2px solid rgba(23, 33, 43, 0.32);
  outline-offset: 2px;
}

.clear-button:disabled {
  cursor: not-allowed;
  opacity: 0.45;
}

/* Строка поиска выключена (например, в результатах чата). */
.search-card input:disabled {
  cursor: not-allowed;
  color: #8d979e;
}

.search-card input:disabled::placeholder {
  color: #8d979e;
}

.search-icon:disabled {
  cursor: not-allowed;
  opacity: 0.45;
}

/* Переключатель Координаты/Адрес — на краю поля */
.search-mode {
  flex: 0 0 auto;

  display: flex;
  gap: 2px;

  padding: 2px;

  border-radius: 7px;
  background: #f1f3f4;
}

.search-mode button {
  height: 22px;
  padding: 0 6px;

  border: 0;
  border-radius: 5px;

  background: transparent;
  color: #7b878f;

  cursor: pointer;

  font-size: 9px;
  font-weight: 800;

  white-space: nowrap;
}

.search-mode button.active {
  background: #fff;
  color: #17212b;
  box-shadow: 0 1px 4px rgba(20, 30, 40, 0.12);
}

/* иконка поиска — справа */
.search-icon {
  flex: 0 0 28px;
  width: 28px;
  height: 28px;

  display: flex;
  align-items: center;
  justify-content: center;

  border: 0;
  border-radius: 8px;

  background: transparent;

  color: #5b6873;

  font-size: 23px;

  cursor: pointer;

  transition: background 0.18s ease;
}

.search-icon:hover {
  background: #f0f3f4;
}

/* Статус геокодирования — под строкой поиска. */
.search-hint {
  position: absolute;
  top: calc(100% + 6px);
  left: 0;
  right: 0;
  z-index: 19;

  padding: 8px 12px;

  border: 1px solid rgba(220, 225, 228, 0.9);
  border-radius: 10px;

  background: rgba(255, 255, 255, 0.99);
  color: #5f6c76;

  font-size: 12px;
}

.search-hint--error {
  border-color: #e0a6a1;
  color: #8f1d16;
}

/* Подсказки адреса — под строкой поиска */
.search-suggestions {
  position: absolute;
  top: calc(100% + 6px);
  left: 0;
  right: 0;
  z-index: 20;

  display: flex;
  flex-direction: column;

  max-height: 320px;
  padding: 5px;

  overflow-y: auto;

  background: rgba(255, 255, 255, 0.99);

  border: 1px solid rgba(220, 225, 228, 0.9);
  border-radius: 12px;

  box-shadow: 0 16px 40px rgba(25, 35, 45, 0.18);
}

.search-suggestion {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 2px;

  width: 100%;
  padding: 8px 10px;

  border: 0;
  border-radius: 8px;

  background: transparent;

  text-align: left;

  cursor: pointer;
}

.search-suggestion:hover,
.search-suggestion:focus-visible,
.search-suggestion.is-active {
  background: #f0f3f4;
}

.search-suggestion-title {
  color: #17212b;

  font-size: 12px;
  font-weight: 700;
}

.search-suggestion-sub {
  color: #7b878f;

  font-size: 11px;
}

.search-suggestion-state {
  padding: 9px 10px;

  color: #7b878f;

  font-size: 12px;
}

.search-suggestion-state--error {
  color: #8f1d16;
}
</style>
