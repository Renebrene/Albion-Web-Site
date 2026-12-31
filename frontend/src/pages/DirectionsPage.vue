<template>
  <q-page
    class="dir-page"
    :class="{ 'dir-page--fill': activeKey === 'traffic-light' }"
  >
    <h1 class="sr-only">Направления деятельности</h1>
    <div
      class="dir-shell"
      :class="{ 'dir-shell--fill': activeKey === 'traffic-light' }"
    >
      <nav class="dir-tabs" role="tablist" aria-label="Разделы деятельности">
        <button
          v-for="tab in tabs"
          :key="tab.key"
          type="button"
          role="tab"
          class="dir-tab"
          :class="{
            'is-active': activeKey === tab.key,
            'dir-tab--two-line': tab.key === 'print'
          }"
          :aria-selected="activeKey === tab.key"
          @click="activeKey = tab.key"
        >
          {{ tab.title }}
        </button>
      </nav>

      <div v-if="loading" class="dir-state">
        <q-spinner size="28px" />
      </div>

      <section v-else class="dir-body" role="tabpanel">
        <!-- НАПРАВЛЕНИЯ ДЕЯТЕЛЬНОСТИ (по умолчанию) -->
        <div v-if="activeKey === 'activities'" class="dir-card">
          <div class="dir-kicker">{{ about.eyebrow || 'ALBION' }}</div>
          <h2 class="dir-title">
            {{ about.activities?.title || 'Направления деятельности' }}
          </h2>
          <p v-if="about.intro" class="dir-text">{{ about.intro }}</p>
          <div
            v-if="about.activities?.items?.length"
            class="dir-activities"
            style="margin-top: 20px"
          >
            <div
              v-for="(item, index) in about.activities.items"
              :key="index"
              class="dir-activity"
            >
              <span>{{ String(index + 1).padStart(2, '0') }}</span>
              <strong>{{ item }}</strong>
            </div>
          </div>
          <p v-else class="dir-muted">Информация скоро появится.</p>
        </div>

        <!-- РАЗМЕЩЕНИЕ НАРУЖНОЙ РЕКЛАМЫ -->
        <div v-else-if="activeKey === 'outdoor'" class="dir-card">
          <h2 class="dir-card-title">Размещение наружной рекламы</h2>
          <p class="dir-text" style="margin-top: 0"
            >Размещение рекламы на собственной сети рекламных конструкций в
            Ростове-на-Дону и городах области.</p
          >
          <div class="dir-actions">
            <q-btn
              unelevated
              no-caps
              class="dir-btn dir-btn--primary"
              to="/vozmozhnosti"
              label="Смотреть карту"
            />
          </div>
          <h3 v-if="about.network?.cities?.length" class="dir-subtitle">{{
            about.network?.title || 'Города присутствия'
          }}</h3>
          <div v-if="about.network?.cities?.length" class="dir-chips">
            <router-link
              v-for="city in about.network.cities"
              :key="city"
              class="dir-chip"
              :to="{ path: '/vozmozhnosti', query: { city } }"
            >
              {{ city }}
            </router-link>
          </div>
          <ul v-if="about.network?.highways?.length" class="dir-highways">
            <li v-for="highway in about.network.highways" :key="highway">{{
              highway
            }}</li>
          </ul>
        </div>

        <!-- ИЗГОТОВЛЕНИЕ И МОНТАЖ ВЫВЕСОК -->
        <div v-else-if="activeKey === 'signs'" class="dir-card">
          <h2 class="dir-card-title">Изготовление и монтаж вывесок</h2>
          <div v-if="about.production?.items?.length" class="dir-production">
            <div
              v-for="item in about.production.items"
              :key="item.title"
              class="dir-production-item"
            >
              <div class="dir-production-title">{{ item.title }}</div>
              <div class="dir-production-text">{{ item.text }}</div>
            </div>
          </div>
          <p v-else class="dir-muted">Информация скоро появится.</p>
        </div>

        <!-- ЦИФРОВАЯ ПОЛИГРАФИЯ -->
        <div v-else-if="activeKey === 'print'" class="dir-card">
          <h2 class="dir-card-title">Цифровая полиграфия</h2>
          <p class="dir-muted">Раздел находится в разработке.</p>
        </div>

        <!-- СВЕТОФОРНЫЕ ОБЪЕКТЫ -->
        <div
          v-else-if="activeKey === 'traffic-light'"
          class="traffic-light-layout"
        >
          <div class="tl-layout">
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

            <article class="tl-content" role="tabpanel">
              <div v-if="tlText" class="tl-text">{{ tlText }}</div>
              <div v-else class="tl-empty">Информация скоро появится.</div>
            </article>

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

        <!-- ДРУГОЕ -->
        <div v-else class="dir-card">
          <h2 class="dir-card-title">Другое</h2>
          <p class="dir-muted">Раздел находится в разработке.</p>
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
import { usePhotoViewer } from '@/composables/usePhotoViewer'
import { getAbout } from '../services/api'

const route = useRoute()
const { openPhoto, setCurrent } = usePhotoViewer()

const tabs = [
  { key: 'activities', title: 'НАПРАВЛЕНИЯ ДЕЯТЕЛЬНОСТИ' },
  { key: 'outdoor', title: 'РАЗМЕЩЕНИЕ НАРУЖНОЙ РЕКЛАМЫ' },
  { key: 'signs', title: 'ИЗГОТОВЛЕНИЕ И МОНТАЖ ВЫВЕСОК' },
  { key: 'print', title: 'ЦИФРОВАЯ ПОЛИГРАФИЯ' },
  { key: 'traffic-light', title: 'СВЕТОФОРНЫЕ ОБЪЕКТЫ И ИНСТАЛЛЯЦИИ' },
  { key: 'other', title: 'ДРУГОЕ' }
]

const activeKey = ref('activities')
const loading = ref(true)
const about = ref({
  eyebrow: '',
  title: '',
  intro: '',
  network: { title: '', cities: [], highways: [] },
  activities: { title: '', items: [] },
  production: { title: '', items: [] }
})

const tlData = ref({
  image_url: null,
  custom_html: '',
  text: '',
  photos: []
})

const safeTlCustomHtml = computed(() =>
  DOMPurify.sanitize(tlData.value.custom_html || '')
)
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
  setCurrent(index)
}

function applyQueryTab() {
  const wanted = String(route.query.tab || '')
    .trim()
    .toLowerCase()
  if (!wanted) return
  const match =
    tabs.find(tab => tab.key === wanted) ||
    tabs.find(tab => tab.title.toLowerCase() === wanted) ||
    tabs.find(tab => tab.title.toLowerCase().includes(wanted))
  if (match) activeKey.value = match.key
}

watch(() => route.query.tab, applyQueryTab)

onMounted(async () => {
  loading.value = true
  try {
    const [aboutRes, tlRes] = await Promise.all([
      getAbout().catch(() => null),
      fetch('/api/info/traffic-light')
        .then(r => (r.ok ? r.json() : null))
        .catch(() => null)
    ])
    if (aboutRes && typeof aboutRes === 'object') {
      about.value = { ...about.value, ...aboutRes }
    }
    if (tlRes && typeof tlRes === 'object') {
      tlData.value = {
        image_url: tlRes.image_url || null,
        custom_html: tlRes.custom_html || '',
        text: tlRes.text || '',
        photos: (tlRes.photos || []).filter(p => p && p.url)
      }
    }
  } finally {
    loading.value = false
  }
  applyQueryTab()
})
</script>

<style scoped>
.dir-page {
  min-height: auto !important;
  background: #d3dbe0;
  color: #17212b;
}

.dir-shell {
  width: min(1720px, 96%);
  margin: 0 auto;
  padding: 34px 0 44px;
  display: flex;
  flex-direction: column;
  box-sizing: border-box;
  min-height: calc(
    100dvh - var(--albion-header-h, 78px) - var(--albion-footer-h, 46px)
  );
}

.dir-shell--fill {
  height: calc(
    100dvh - var(--albion-header-h, 78px) - var(--albion-footer-h, 46px)
  );
  padding-bottom: 0;
}

/* ---- Закладки (как в «Информации») ---- */
.dir-tabs {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: center;
  gap: 6px 26px;
  border-bottom: 1px solid #dfe4e7;
  margin-bottom: 22px;
  flex: 0 0 auto;
}

.dir-tab {
  position: relative;
  display: inline-flex;
  align-items: flex-end;
  justify-content: center;
  max-width: 170px;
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

/* «Цифровая полиграфия» — всегда в две строки. */
.dir-tab--two-line {
  max-width: 110px;
}

.dir-tab::after {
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

.dir-tab:hover {
  color: #17212b;
}
.dir-tab.is-active {
  color: var(--albion-accent, #e31e24);
}
.dir-tab.is-active::after {
  transform: scaleX(1);
}

.dir-state {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 80px 20px;
  color: #5b6873;
}

.dir-body {
  flex: 1 1 auto;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.dir-card {
  max-width: 1100px;
  width: 100%;
  margin: 0 auto;
  background: #fff;
  border-radius: 18px;
  padding: clamp(20px, 3.5vw, 32px);
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.045);
}

.dir-kicker {
  color: var(--albion-accent, #e12a1f);
  font-size: 11px;
  font-weight: 900;
  letter-spacing: 2px;
}

.dir-title {
  margin: 10px 0 0;
  font-size: clamp(28px, 4vw, 42px);
  font-weight: 800;
  line-height: 1.12;
}

.dir-text {
  margin: 16px 0 0;
  max-width: 760px;
  font-size: 16px;
  line-height: 1.65;
  color: #3d4a55;
  white-space: pre-line;
}

.dir-muted {
  margin: 0;
  color: #7a868f;
  font-size: 15px;
}

.dir-actions {
  margin-top: 24px;
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.dir-btn {
  min-height: 44px;
  padding: 0 22px;
  border-radius: 9px;
  font-size: 14px;
  font-weight: 800;
}

.dir-btn--primary {
  background: #17212b;
  color: #fff;
}

.dir-card-title {
  margin: 0 0 18px;
  font-size: clamp(21px, 3vw, 27px);
  font-weight: 800;
  line-height: 1.25;
}

.dir-activities {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}

.dir-activity {
  min-height: 72px;
  padding: 13px;
  background: #f6f4f1;
  border-radius: 10px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 8px;
}

.dir-activity span {
  font-size: 10px;
  font-weight: 700;
  color: #9a938b;
}

.dir-activity strong {
  font-size: 14px;
  line-height: 1.4;
}

.dir-production {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 14px;
}

.dir-production-item {
  padding: 18px;
  background: #f6f4f1;
  border-radius: 10px;
}

.dir-production-title {
  font-size: 15px;
  font-weight: 800;
  margin-bottom: 8px;
}

.dir-production-text {
  font-size: 14px;
  line-height: 1.55;
  color: #4a5660;
}

.dir-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.dir-chip {
  padding: 10px 16px;
  border-radius: 999px;
  background: #f3f5f6;
  color: #17212b;
  text-decoration: none;
  font-size: 13px;
  font-weight: 700;
}

.dir-chip:hover {
  background: #e8ecee;
}

.dir-highways {
  margin: 18px 0 0;
  padding-left: 18px;
  color: #4a5660;
  line-height: 1.7;
}

.dir-subtitle {
  margin: 24px 0 12px;
  font-size: 18px;
  font-weight: 800;
  color: #17212b;
}

/* ---- Светофорные объекты (как в «Информации») ---- */
.traffic-light-layout {
  display: flex;
  flex-direction: column;
  flex: 1 1 auto;
  min-height: 0;
  height: 100%;
}

.tl-layout {
  display: grid;
  grid-template-columns: 150px minmax(0, 1fr) minmax(0, 1fr);
  gap: 16px;
  align-items: stretch;
  flex: 1 1 auto;
  min-height: 0;
  height: 100%;
}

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

@media (max-width: 820px) {
  .dir-shell {
    padding: 36px 0 60px;
    min-height: auto;
  }
  .dir-shell--fill {
    height: auto;
    padding-bottom: 44px;
  }
  .dir-tabs {
    gap: 4px 20px;
  }
  .dir-tab {
    font-size: 11px;
  }
  .dir-activities {
    grid-template-columns: 1fr;
  }
  .dir-production {
    grid-template-columns: 1fr;
  }
  .traffic-light-layout {
    height: auto;
    flex: none;
  }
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
  .tl-photo-thumb {
    flex: 0 0 auto;
    width: 96px;
    height: 96px;
    aspect-ratio: auto;
  }
}
</style>
