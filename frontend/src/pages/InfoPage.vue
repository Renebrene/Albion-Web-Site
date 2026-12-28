<template>
  <q-page class="info-page" :class="{ 'info-page--fill': fillLayout }">
    <h1 class="sr-only"> Информация </h1>
    <div class="info-shell" :class="{ 'info-shell--fill': fillLayout }">
      <nav v-if="tabs.length" class="info-tabs" role="tablist">
        <button
          v-for="tab in tabs"
          :key="tab.id"
          type="button"
          role="tab"
          class="info-tab"
          :class="{ 'is-active': activeTab && activeTab.id === tab.id }"
          :aria-selected="activeTab && activeTab.id === tab.id"
          @click="selectTab(tab)"
        >
          {{ tab.title }}
        </button>
      </nav>

      <div v-if="loading" class="info-state">
        <q-spinner size="28px" />
      </div>

      <div v-else-if="!tabs.length" class="info-state">
        Раздел находится в разработке.
      </div>

      <section v-else class="info-body" role="tabpanel">
        <!-- Traffic-light: светофор + текст + фото до подвала -->
        <div
          v-if="activeTab.kind === 'traffic-light'"
          class="traffic-light-layout"
        >
          <div class="tl-layout">
            <!-- Колонка 1: светофор (кастомный HTML / картинка / 3D) -->
            <div class="tl-light">
              <div
                v-if="safeTlCustomHtml"
                class="tl-custom-html"
                v-html="safeTlCustomHtml"
              ></div>

              <img
                v-else-if="tlData.image_url"
                :src="tlData.image_url"
                alt="Светофор"
                class="tl-image"
              />

              <div v-else class="tl-image-placeholder">
                <TrafficLight3D
                  :height="180"
                  :auto-cycle="true"
                  :cycle-speed="1"
                />
              </div>
            </div>

            <!-- Колонка 2: объединённый текст (половина прежней ширины) -->
            <article class="tl-content" role="tabpanel">
              <div v-if="tlText" class="tl-text">{{ tlText }}</div>
              <div v-else class="tl-empty">Информация скоро появится.</div>
            </article>

            <!-- Колонка 3: фотографии справа на освободившемся месте -->
            <div class="tl-photo-gallery">
              <button
                v-for="(photo, index) in tlData.photos"
                :key="index"
                type="button"
                class="tl-photo-thumb"
                :aria-label="photo.label || 'Открыть фото'"
                @click="openPhotoViewer(photo, index)"
              >
                <img :src="photo.url" :alt="photo.label || 'Фото светофора'" />
              </button>
              <div v-if="!tlData.photos.length" class="tl-photo-empty">
                Фотографии не добавлены.
              </div>
            </div>
          </div>
        </div>

        <!-- 3D-улица: отдельная закладка -->
        <div v-else-if="activeTab.kind === 'street'" class="street-layout">
          <iframe
            src="/api/info/traffic-light/code"
            class="street-frame"
            sandbox="allow-scripts"
            referrerpolicy="no-referrer"
            loading="lazy"
            title="Светофорные объекты — анимированная городская дорога"
          ></iframe>
        </div>

        <!-- Города и районы: адаптированный слайд «География рекламной сети» -->
        <div v-else-if="activeTab.kind === 'geo'" class="info-geo-panel">
          <GeoSlide
            embedded
            :slide="geoSlideData"
            v-model:expanded="geoExpanded"
          />
        </div>

        <!-- Обычная закладка: текст из админки -->
        <div v-else class="text-layout">
          <p v-if="tabContent" class="text-content">{{ tabContent }}</p>
          <div v-else class="info-state info-state--inline">
            Раздел находится в разработке.
          </div>
        </div>
      </section>
    </div>
  </q-page>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import DOMPurify from 'dompurify'
import TrafficLight3D from '@/components/common/TrafficLight3D.vue'
import GeoSlide from '@/components/home/slides/GeoSlide.vue'
import { usePhotoViewer } from '@/composables/usePhotoViewer'

const route = useRoute()
const { openPhoto, setCurrent } = usePhotoViewer()

const tabs = ref([])
const activeTab = ref(null)
const geo = ref({ settings: {}, locations: [], attractions: [] })
const geoExpanded = ref(null)
const loading = ref(true)

/* Закладки, которые занимают всю высоту до подвала. */
const FILL_KINDS = ['geo', 'traffic-light', 'street']
const fillLayout = computed(
  () => Boolean(activeTab.value) && FILL_KINDS.includes(activeTab.value.kind)
)

/* Слайд «География рекламной сети» для закладки «Города и районы». */
const GEO_INFO_BUTTONS = [
  {
    label: 'Перейти на интерактивную карту',
    url: '/vozmozhnosti',
    variant: 'primary'
  }
]

const geoSlideData = computed(() => ({
  text: 'География рекламной сети компании "Альбион"',
  buttons: GEO_INFO_BUTTONS,
  geo: geo.value
}))

const tabContent = computed(() => {
  const content = activeTab.value?.content || ''
  return content.trim()
})

/* Данные traffic-light: разобраны из JSON в content. */
const tlData = ref({
  image_url: null,
  custom_html: '',
  text: '',
  photos: []
})

/* Админский HTML рендерим через v-html, поэтому обязательно санитизируем. */
const safeTlCustomHtml = computed(() =>
  DOMPurify.sanitize(tlData.value.custom_html || '')
)

/* Объединённый текст раздела (без переключения годов). */
const tlText = computed(() => (tlData.value.text || '').trim())

function openPhotoViewer(photo, index) {
  const photos = tlData.value.photos
  openPhoto({
    images: photos.map(p => ({
      url: p.url,
      label: p.label || 'Фото светофора'
    })),
    title: 'Светофорные объекты'
  })
  // Устанавливаем текущий индекс.
  setCurrent(index)
}

function selectTab(tab) {
  activeTab.value = tab
}

function parseTrafficLightContent(contentText) {
  const raw = String(contentText || '').trim()

  if (!raw) {
    tlData.value = {
      image_url: null,
      custom_html: '',
      text: '',
      photos: []
    }
    return
  }

  try {
    const data = JSON.parse(raw)
    if (typeof data === 'object' && data !== null) {
      tlData.value = {
        image_url: data.image_url || null,
        custom_html: data.custom_html || '',
        text: data.text || '',
        photos: (data.photos || []).filter(p => p && p.url)
      }
    } else {
      tlData.value = {
        image_url: null,
        custom_html: '',
        text: String(data),
        photos: []
      }
    }
  } catch {
    // Если не JSON — считаем весь текст обычным.
    tlData.value = {
      image_url: null,
      custom_html: '',
      text: raw,
      photos: []
    }
  }
}

/*
 * Контент traffic-light разбираем при каждой смене активной вкладки —
 * и по клику, и при открытии по ссылке /informaciya?tab=..., и при
 * первичной загрузке (активной становится первая вкладка).
 */
watch(
  () => activeTab.value,
  tab => {
    if (tab && tab.kind === 'traffic-light') {
      parseTrafficLightContent(tab.content)
    }
  },
  { immediate: true }
)

/* Открыть закладку по ссылке вида /informaciya?tab=<id|название>. */
function applyQueryTab() {
  const wanted = String(route.query.tab || '')
    .trim()
    .toLowerCase()

  if (!wanted || !tabs.value.length) return

  const match =
    tabs.value.find(tab => String(tab.id) === wanted) ||
    tabs.value.find(
      tab =>
        String(tab.title || '')
          .trim()
          .toLowerCase() === wanted
    ) ||
    tabs.value.find(tab =>
      String(tab.title || '')
        .trim()
        .toLowerCase()
        .includes(wanted)
    )

  if (match) {
    activeTab.value = match
  }
}

async function load() {
  loading.value = true

  try {
    const response = await fetch('/api/info')

    if (!response.ok) {
      throw new Error(`API error: ${response.status}`)
    }

    const data = await response.json()

    tabs.value = Array.isArray(data.tabs) ? data.tabs : []
    geo.value = data.geo || { settings: {}, locations: [], attractions: [] }
    activeTab.value = tabs.value[0] || null
    applyQueryTab()
  } catch (exc) {
    console.warn('Не удалось загрузить страницу «Информация»:', exc)
    tabs.value = []
    activeTab.value = null
  } finally {
    loading.value = false
  }
}

watch(() => route.query.tab, applyQueryTab)

onMounted(load)
</script>

<style scoped>
.info-page {
  /* Гасим min-height от Quasar q-page (он проставляет её инлайном) — иначе
     страница всегда выше экрана и появляется прокрутка. */
  min-height: auto !important;

  background: #d3dbe0;
}

.info-shell {
  width: min(1720px, 96%);
  margin: 0 auto;
  padding: 34px 0 44px;
}

/*
 * «Города и районы», «Светофорные объекты» и «3D УЛИЦА» занимают всю
 * доступную высоту до подвала: контент тянется вниз, а не обрывается
 * на фиксированной высоте.
 */
.info-shell--fill {
  display: flex;
  flex-direction: column;
  box-sizing: border-box;
  height: calc(
    100dvh - var(--albion-header-h, 78px) - var(--albion-footer-h, 46px)
  );
  padding-bottom: 0;
}

.info-shell--fill .info-tabs {
  flex: 0 0 auto;
}

.info-shell--fill .info-body {
  flex: 1 1 auto;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

/* ---- Закладки ---- */

.info-tabs {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: center;
  gap: 6px 26px;
  border-bottom: 1px solid #dfe4e7;
  margin-bottom: 22px;
}

.info-tab {
  position: relative;
  display: inline-flex;
  align-items: flex-end;
  justify-content: center;
  max-width: 220px;
  min-height: 42px;
  padding: 0 2px 12px;
  border: 0;
  background: transparent;
  color: #a7b2bb;
  font-size: 11px;
  font-weight: 800;
  line-height: 1.35;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  text-align: center;
  text-wrap: balance;
  cursor: pointer;
  transition: color 0.18s ease;
}

.info-tab::after {
  content: '';
  position: absolute;
  left: 0;
  right: 0;
  bottom: -1px;
  height: 2px;
  background: var(--albion-accent);
  transform: scaleX(0);
  transition: transform 0.18s ease;
}

.info-tab:hover {
  color: #17212b;
}

.info-tab.is-active {
  color: var(--albion-accent, #e31e24);
}

.info-tab.is-active::after {
  transform: scaleX(1);
}

/* ---- Состояния ---- */

.info-state {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 80px 20px;
  color: #5b6873;
  font-size: 14px;
  text-align: center;
}

.info-state--inline {
  padding: 60px 20px;
}

/* ---- Текстовая закладка ---- */

.text-layout {
  max-width: 820px;
  margin: 0 auto;
}

.text-content {
  margin: 0;
  color: #3a4750;
  font-size: 16px;
  line-height: 1.75;
  white-space: pre-line;
}

/* ---- Города и районы (слайд «География рекламной сети») ---- */

.info-geo-panel {
  flex: 1 1 auto;
  min-height: 0;
  height: 100%;
  display: flex;
  flex-direction: column;

  padding: clamp(16px, 2vw, 28px);
  border-radius: 18px;
  overflow: hidden;

  background:
    radial-gradient(
      ellipse at 75% 15%,
      rgba(64, 110, 140, 0.35),
      transparent 55%
    ),
    linear-gradient(135deg, #1b2730, #111920);

  color: #fff;
  box-shadow: 0 30px 70px -38px rgba(0, 0, 0, 0.65);
}

/* ---- Traffic-light новая версия ---- */

/*
 * Закладка: три колонки (светофор, текст, фото). Текст и сетка фото
 * растянуты до подвала и прокручиваются внутри своих колонок.
 */
.traffic-light-layout {
  display: flex;
  flex-direction: column;
  flex: 1 1 auto;
  min-height: 0;
  height: 100%;
}

/*
 * Три колонки: компактный светофор сверху слева → текст → фотографии
 * справа сеткой 4 колонки (остальные фото прокручиваются внутри).
 */
.tl-layout {
  display: grid;
  grid-template-columns: 150px minmax(0, 1fr) minmax(0, 1fr);
  gap: 16px;
  align-items: stretch;
  flex: 1 1 auto;
  min-height: 0;
  height: 100%;
}

/* Светофор: кастомный HTML, картинка или 3D-заглушка. */
.tl-light {
  align-self: start;
  width: 100%;
  height: 220px;
  min-height: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  border-radius: 12px;
  background: #0b0e13;
}

.tl-image {
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
  border-radius: 12px;
  background: #0b0e13;
}

.tl-image-placeholder {
  width: 100%;
  display: flex;
  justify-content: center;
}

/* Произвольный HTML-код из админки (заменяет блок светофора). */
.tl-custom-html {
  width: 100%;
  max-height: 100%;
  overflow: hidden;
  border-radius: 12px;
}

.tl-custom-html :deep(img),
.tl-custom-html :deep(video),
.tl-custom-html :deep(svg),
.tl-custom-html :deep(iframe) {
  display: block;
  max-width: 100%;
  max-height: 100%;
  margin: 0 auto;
  border-radius: 12px;
}

/* Содержимое: тянется до подвала, длинный текст листается внутри. */
.tl-content {
  min-height: 0;
  height: 100%;
  max-height: none;
  overflow-y: auto;
  padding-right: 8px;
  color: #3a4750;
  font-size: 14px;
  line-height: 1.55;
  scrollbar-width: thin;
  scrollbar-color: rgba(23, 33, 43, 0.3) transparent;
}

/* Объединённый текст: сохраняем переносы строк. */
.tl-text {
  color: #3a4750;
  font-size: 14px;
  line-height: 1.55;
  white-space: pre-wrap;
}

.tl-empty {
  color: #89949b;
  font-size: 15px;
  padding: 20px 0;
}

/*
 * Фотографии справа: квадратные превью в 4 колонки, сетка тянется до
 * подвала; лишние фото прокручиваются внутри колонки. На узких экранах —
 * горизонтальная лента.
 */
.tl-photo-gallery {
  min-width: 0;
  min-height: 0;
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  grid-auto-rows: max-content;
  align-content: start;
  gap: 6px;
  width: 100%;
  height: 100%;
  overflow-x: hidden;
  overflow-y: auto;
  padding-right: 2px;
  scrollbar-width: thin;
  scrollbar-color: rgba(23, 33, 43, 0.3) transparent;
}

.tl-photo-thumb {
  width: 100%;
  height: auto;
  aspect-ratio: 1 / 1;
  min-width: 0;
  min-height: 0;
  padding: 0;
  border-radius: 8px;
  overflow: hidden;
  cursor: pointer;
  border: 2px solid transparent;
  background: #0b0e13;
  transition:
    border-color 0.15s ease,
    transform 0.15s ease,
    box-shadow 0.15s ease;
}

.tl-photo-thumb:hover {
  border-color: var(--albion-accent, #ff4d3d);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.28);
  transform: translateY(-2px);
}

.tl-photo-thumb img {
  width: 100%;
  height: 100%;
  object-fit: contain;
  display: block;
}

.tl-photo-empty {
  grid-column: 1 / -1;
  color: #89949b;
  font-size: 13px;
  padding: 20px;
  text-align: center;
  width: 100%;
}

/* 3D-улица в отдельной закладке: занимает всё место до подвала. */
.street-layout {
  position: relative;
  flex: 1 1 auto;
  min-height: 0;
  height: 100%;
  overflow: hidden;
  border-radius: 14px 14px 0 0;
  background: #9fd4ec;
}

.street-frame {
  display: block;
  width: 100%;
  height: 100%;
  border: 0;
}

/* ---- Адаптив ---- */

@media (max-width: 820px) {
  .info-shell {
    padding: 36px 0 60px;
  }

  .info-shell--fill {
    height: auto;
    padding-bottom: 44px;
  }

  .info-shell--fill .info-body {
    display: block;
  }

  .info-tabs {
    gap: 4px 20px;
  }

  .info-tab {
    font-size: 11px;
  }

  .info-geo-panel {
    height: auto;
    min-height: 520px;
    padding: 16px;
    border-radius: 14px;
  }

  .traffic-light-layout {
    height: auto;
    flex: none;
  }

  /* На мобильном панели идут друг под другом. */
  .tl-layout {
    grid-template-columns: 1fr;
    height: auto;
    gap: 18px;
  }

  .tl-light {
    height: 200px;
    min-height: 0;
  }

  .tl-content {
    height: auto;
    max-height: none;
    overflow: visible;
    padding-right: 0;
  }

  .tl-image,
  .tl-custom-html,
  .tl-custom-html :deep(img),
  .tl-custom-html :deep(video),
  .tl-custom-html :deep(svg),
  .tl-custom-html :deep(iframe) {
    max-height: 200px;
  }

  .tl-photo-gallery {
    display: flex;
    height: 96px;
    overflow-x: auto;
    overflow-y: hidden;
    -webkit-overflow-scrolling: touch;
  }

  /* На мобильном фото фиксированной ширины — лента прокручивается. */
  .tl-photo-thumb {
    flex: 0 0 auto;
    width: 96px;
    height: 96px;
    aspect-ratio: auto;
  }

  .street-layout {
    height: 60vh;
    min-height: 320px;
    border-radius: 14px;
  }
}
</style>
