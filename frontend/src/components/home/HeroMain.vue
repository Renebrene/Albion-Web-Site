<template>
  <div class="hero-main" @mouseenter="onHeroEnter" @mouseleave="onHeroLeave">
    <!-- ЛЕВАЯ ПОЛОВИНА: слайдер (3/4 высоты) + акционные объявления (1/4) -->
    <div class="hero-left">
      <section class="hero-stage" aria-label="Главные предложения">
        <div
          class="hero-stage-track"
          :style="{ transform: `translateX(${-index * 100}%)` }"
        >
          <article
            v-for="(item, hi) in items"
            :key="item.id || hi"
            class="hero-stage-slide"
            :aria-hidden="hi === index ? null : 'true'"
            :inert="hi === index ? null : true"
          >
            <div class="hero-stage-bg" :style="heroBgStyle(hi, item)"></div>
            <div class="hero-stage-veil"></div>

            <div class="hero-stage-content">
              <div class="hero-brandline">
                <span class="hero-eyebrow">
                  <i aria-hidden="true"></i>
                  {{ item.eyebrow || 'Группа компаний' }}
                </span>
              </div>

              <h2 class="hero-title">{{ item.title || 'АЛЬБИОН' }}</h2>

              <div class="hero-stage-body">
                <p v-if="item.slogan" class="hero-slogan">
                  {{ item.slogan }}
                </p>

                <div class="hero-stage-bottom">
                  <p
                    v-if="item.text"
                    class="hero-text"
                    v-html="safeHtml(item.text)"
                  ></p>

                  <!-- Факт для слайда «Комплексные рекламные решения». -->
                  <div v-if="isComplexSlide(item, hi)" class="hero-facts">
                    <div class="hero-fact">
                      <span>рекламных поверхностей</span>
                      <b>{{ surfacesCountLabel }}</b>
                    </div>
                  </div>

                  <div
                    v-if="item.extra === 'network_stats' && netStats"
                    class="hero-net"
                  >
                    <div class="hero-net-row hero-net-row--totals">
                      <div class="hero-net-cell">
                        <span class="hero-net-label">конструкций</span>
                        <b class="hero-net-value">{{
                          netStats.constructions
                        }}</b>
                      </div>
                      <div class="hero-net-cell">
                        <span class="hero-net-label">сторон</span>
                        <b class="hero-net-value">{{ netStats.sides }}</b>
                      </div>
                      <div class="hero-net-cell">
                        <span class="hero-net-label">поверхностей</span>
                        <b class="hero-net-value">{{ netStats.surfaces }}</b>
                      </div>
                    </div>

                    <div class="hero-net-row hero-net-row--formats">
                      <div
                        v-for="f in netStats.formats || []"
                        :key="f.name"
                        class="hero-net-cell"
                      >
                        <span class="hero-net-label">{{ f.name }}</span>
                        <b class="hero-net-value">{{ f.count }}</b>
                      </div>
                    </div>
                  </div>
                  <div v-if="itemButtons(item).length" class="hero-actions">
                    <template v-for="btn in itemButtons(item)" :key="btn.key">
                      <q-btn
                        v-if="isFormButton(btn)"
                        unelevated
                        no-caps
                        rounded
                        class="hero-btn"
                        :class="{ 'hero-btn--ghost': btn.variant === 'ghost' }"
                        :label="btn.label"
                        @click="emit('open-form')"
                      />
                      <q-btn
                        v-else-if="isInternalUrl(btn.url)"
                        unelevated
                        no-caps
                        rounded
                        class="hero-btn"
                        :class="{ 'hero-btn--ghost': btn.variant === 'ghost' }"
                        :label="btn.label"
                        :to="btn.url"
                      />
                      <q-btn
                        v-else
                        unelevated
                        no-caps
                        rounded
                        class="hero-btn"
                        :class="{ 'hero-btn--ghost': btn.variant === 'ghost' }"
                        :label="btn.label"
                        :href="btn.url"
                        target="_blank"
                        rel="noopener noreferrer"
                      />
                    </template>
                  </div>
                </div>
              </div>
            </div>
          </article>
        </div>

        <!-- Управление каруселью -->
        <div v-if="items.length > 1" class="hero-stage-controls">
          <div class="hero-dots" role="tablist" aria-label="Слайды">
            <button
              v-for="(item, i) in items"
              :key="item.id || i"
              type="button"
              class="hero-dot"
              :class="{ 'is-active': i === index }"
              :aria-label="`Слайд ${i + 1}`"
              :aria-current="i === index ? 'true' : null"
              role="tab"
              @click="go(i)"
            ></button>
          </div>

          <span class="hero-counter">
            {{ String(index + 1).padStart(2, '0') }} /
            {{ String(items.length).padStart(2, '0') }}
          </span>

          <div class="hero-nav">
            <q-btn
              round
              dense
              flat
              class="hero-nav-btn"
              icon="chevron_left"
              aria-label="Предыдущий слайд"
              @click="prev"
            />
            <q-btn
              round
              dense
              flat
              class="hero-nav-btn"
              icon="chevron_right"
              aria-label="Следующий слайд"
              @click="next"
            />
          </div>
        </div>
      </section>
    </div>

    <!-- Правая колонка: специальное предложение + модули (высота как у слайда) -->
    <aside class="hero-side-modules" aria-label="Специальные модули">
      <section
        class="hero-promo hero-promo--solo"
        aria-label="Специальное предложение"
      >
        <div class="hero-promo-head">
          <div class="hero-promo-heading">
            <span class="hero-promo-eyebrow">СПЕЦИАЛЬНОЕ ПРЕДЛОЖЕНИЕ</span>
          </div>
        </div>

        <div
          v-if="promoItems.length"
          class="hero-promo-item hero-promo-item--solo"
        >
          <span class="hero-promo-media">
            <video
              v-if="promoItems[0].video"
              :src="promoItems[0].video"
              :poster="promoItems[0].poster || promoItems[0].image || undefined"
              class="hero-promo-bg hero-promo-video"
              autoplay
              muted
              loop
              playsinline
              preload="metadata"
            ></video>
            <img
              v-else-if="promoItems[0].image"
              :src="promoItems[0].image"
              :alt="promoItems[0].title"
              class="hero-promo-bg"
              loading="lazy"
              decoding="async"
            />
            <span v-else class="hero-promo-bg hero-promo-bg--empty"></span>
          </span>
          <span class="hero-promo-copy" :style="promoFontStyle(promoItems[0])">
            <a
              v-if="promoItems[0].external"
              :href="promoItems[0].href"
              target="_blank"
              rel="noopener noreferrer"
              class="hero-promo-link"
            >
              <span
                class="hero-promo-item-title"
                v-html="safeHtml(promoItems[0].title)"
              ></span>
              <span
                v-if="promoItems[0].text"
                class="hero-promo-item-text"
                v-html="safeHtml(promoItems[0].text)"
              ></span>
            </a>
            <RouterLink v-else :to="promoItems[0].href" class="hero-promo-link">
              <span
                class="hero-promo-item-title"
                v-html="safeHtml(promoItems[0].title)"
              ></span>
              <span
                v-if="promoItems[0].text"
                class="hero-promo-item-text"
                v-html="safeHtml(promoItems[0].text)"
              ></span>
            </RouterLink>
          </span>
        </div>
        <div v-else class="hero-promo-empty">
          Скоро здесь появится специальное предложение.
        </div>
      </section>

      <section
        class="hero-promo hero-promo--video hero-phone"
        aria-label="Видео-заставки"
      >
        <div class="hero-phone-left" aria-hidden="true">
          <span class="hero-phone-camera"></span>
          <span class="hero-phone-speaker"></span>
        </div>
        <div class="hero-video-wrap hero-phone-screen">
          <div class="hero-video-frame">
            <video
              v-if="activeVideo"
              :key="activeVideo.id || activeVideo.video"
              ref="videoEl"
              :src="activeVideo.video"
              :poster="activeVideo.poster || undefined"
              class="hero-video-el"
              :autoplay="!videoPaused"
              muted
              playsinline
              preload="metadata"
              :loop="videoPlaylist.length <= 1"
              @ended="nextVideo"
            ></video>
            <div
              v-else
              class="hero-promo-empty hero-promo-empty--soft hero-video-empty"
            >
              Модуль готовится к размещению.
            </div>
          </div>
        </div>
        <div class="hero-phone-right">
          <button
            type="button"
            class="hero-phone-home"
            :class="{ 'is-paused': videoPaused }"
            :aria-label="
              videoPaused ? 'Воспроизвести видео' : 'Остановить видео'
            "
            :title="videoPaused ? 'Воспроизвести' : 'Остановить'"
            @click="toggleVideoPlayback"
          >
            <span class="hero-phone-home-inner"></span>
          </button>
        </div>
      </section>
    </aside>

    <!-- Направления деятельности: нижний ряд, растянут вправо под модули -->
    <section class="hero-directions-row" aria-label="Направления деятельности">
      <RouterLink
        v-for="dir in DIRECTIONS"
        :key="dir.title"
        :to="dir.to"
        class="hero-dir-link"
      >
        <q-card flat class="hero-dir-card" v-ripple>
          <div class="hero-dir-top">
            <span class="hero-dir-icon">
              <q-icon :name="dir.icon" size="28px" />
            </span>
            <q-icon
              name="arrow_outward"
              size="18px"
              class="hero-dir-arrow"
              aria-hidden="true"
            />
          </div>
          <div class="hero-dir-title" v-html="dir.title"></div>
        </q-card>
      </RouterLink>
    </section>

    <!-- 1/4: прокручиваемая лента новостей -->
    <aside class="hero-news" aria-label="Новости">
      <div class="hero-news-head">
        <span class="hero-news-head-title">Новости</span>
        <q-btn
          flat
          dense
          no-caps
          class="hero-news-all"
          label="Все"
          to="/novosti"
          icon-right="arrow_forward"
        />
      </div>

      <div class="hero-news-scroll">
        <RouterLink
          v-for="item in newsItems"
          :key="item.slug || item.id"
          :to="`/novosti/${item.slug}`"
          class="hero-news-item"
        >
          <q-img
            v-if="thumbFor(item)"
            :src="thumbFor(item)"
            :alt="item.title"
            fit="cover"
            ratio="1"
            class="hero-news-thumb"
          />
          <span v-else class="hero-news-thumb hero-news-thumb--empty">
            <q-icon name="newspaper" size="20px" />
          </span>

          <span class="hero-news-body">
            <span
              v-if="item._day"
              class="hero-news-date"
              :aria-label="`${item._day} ${item._month}`"
            >
              <b class="hero-news-day">{{ item._day }}</b>
              <span class="hero-news-month">{{ item._month }}</span>
            </span>
            <span class="hero-news-title">{{ item.title }}</span>
          </span>
        </RouterLink>

        <div v-if="!newsItems.length" class="hero-news-empty">
          Новостей пока нет
        </div>
      </div>
    </aside>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import DOMPurify from 'dompurify'

import { normalizeMedia } from '../news/NewsMediaCarousel.vue'
import { isFormButton, itemButtons } from './slides/slideButtons'

const props = defineProps({
  items: {
    type: Array,
    default: () => []
  },
  news: {
    type: Array,
    default: () => []
  },
  promos: {
    type: Array,
    default: () => []
  },
  videos: {
    type: Array,
    default: () => []
  },
  about: {
    type: Object,
    default: null
  },
  netStats: {
    type: Object,
    default: null
  }
})

const emit = defineEmits(['open-form'])

const index = ref(0)

/* Направления: четыре прямоугольных модуля по 1/4 ширины. */
const DIRECTIONS = [
  {
    title: 'Размещение наружной рекламы',
    icon: 'campaign',
    to: '/napravleniya?tab=outdoor'
  },
  {
    title: 'Изготовление и монтаж вывесок',
    icon: 'construction',
    to: '/napravleniya?tab=signs'
  },
  {
    title: 'Светофорные объекты и инсталляции',
    icon: 'traffic',
    to: '/napravleniya?tab=traffic-light'
  },
  {
    title: 'Цифровая<br>полиграфия',
    icon: 'print',
    to: '/napravleniya?tab=print'
  }
]

function isInternalUrl(url) {
  return String(url || '').startsWith('/')
}

function safeHtml(value) {
  return DOMPurify.sanitize(String(value || ''))
}

function promoFontStyle(item) {
  const raw = String(item?.font_size || '14')
    .trim()
    .toLowerCase()
  const map = { s: 12, m: 14, l: 18, xl: 24 }
  let pt = map[raw]
  if (!pt) {
    const n = Number(raw.replace('pt', '').replace('px', ''))
    pt = Number.isFinite(n) ? n : 14
  }
  pt = Math.max(6, Math.round(pt))
  const textPt = Math.max(6, Math.round(pt * 0.8))
  return {
    '--promo-title-size': pt + 'pt',
    '--promo-text-size': textPt + 'pt'
  }
}

/* Слайд «Комплексные рекламные решения» — факты с данными из БД. */
function isComplexSlide(item, hi) {
  return hi === 0 || /комплексные\s+рекламные\s+решения/i.test(item?.text || '')
}

const foundedYear = computed(() => {
  const stats = props.about?.stats
  const founding = Array.isArray(stats)
    ? stats.find(s => /основан/i.test(String(s?.label || '')))
    : null

  if (founding?.value) {
    return String(founding.value)
  }

  const fromEyebrow = String(props.about?.eyebrow || '').match(
    /\b(19|20)\d{2}\b/
  )
  return fromEyebrow ? fromEyebrow[0] : '1995'
})

function formatNumber(value) {
  const number = Number(value)
  if (!Number.isFinite(number)) return String(value ?? '—')
  return String(Math.round(number)).replace(/\B(?=(\d{3})+(?!\d))/g, ' ')
}

const surfacesCountLabel = computed(() => {
  const count = props.netStats?.surfaces
  return count === undefined || count === null ? '—' : formatNumber(count)
})

const MONTHS_SHORT = [
  'янв',
  'фев',
  'мар',
  'апр',
  'май',
  'июн',
  'июл',
  'авг',
  'сен',
  'окт',
  'ноя',
  'дек'
]

/* Дата новости: крупное число и короткое название месяца под ним. */
function newsDateParts(item) {
  const value = item?.published_at || item?.date
  if (!value) return { day: '', month: '' }

  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return { day: '', month: '' }

  return {
    day: String(date.getDate()),
    month: MONTHS_SHORT[date.getMonth()] || ''
  }
}

/* Новости: мини-фото (вариант thumb/card), дата и заголовок. */
const newsItems = computed(() =>
  [...props.news]
    .filter(item => item && item.slug)
    .sort((a, b) => {
      const da = new Date(a.published_at || a.date || 0).getTime()
      const db = new Date(b.published_at || b.date || 0).getTime()
      return db - da
    })
    .map(item => {
      const media = normalizeMedia(item.media, ['thumb', 'card'])
      const cover = media.find(entry => entry.isCover) || media[0]

      return {
        ...item,
        _thumb: cover?.url || '',
        ...newsDateParts(item)
      }
    })
)

/* Специальные предложения: отдельная сущность из админки.
   Фолбэк на отмеченные новости, если промо ещё не заведены. */
const ROSTOV_SCREENS_URL =
  '/vozmozhnosti?city=' + encodeURIComponent('Ростов-на-Дону') + '&mode=list'

const promoItems = computed(() => {
  const direct = (props.promos || [])
    .filter(item => item && (item.title || item.image || item.video))
    .map(item => ({
      id: item.id,
      title: item.title || '',
      text: item.text || '',
      href: item.url || ROSTOV_SCREENS_URL,
      image: item.image || '',
      video: item.video || '',
      poster: item.poster || item.image || '',
      font_size: item.font_size || 'm',
      external: Boolean(item.url) && !isInternalUrl(item.url)
    }))

  if (direct.length) {
    return direct.slice(0, 2)
  }

  const featured = newsItems.value.filter(item => item.is_featured)
  return (featured.length ? featured : newsItems.value)
    .slice(0, 2)
    .map(item => ({
      id: item.id,
      title: item.title || '',
      text: '',
      href: `/novosti/${item.slug}`,
      image: item._thumb || '',
      video: '',
      poster: item._thumb || '',
      font_size: 'm',
      external: false
    }))
})

/* Видео-заставки для безымянного модуля (плейлист из админки). */
const videoPlaylist = computed(() =>
  (props.videos || []).filter(v => v && v.video)
)
const videoIndex = ref(0)
const videoEl = ref(null)
const videoPaused = ref(false)

function toggleVideoPlayback() {
  const el = videoEl.value
  if (!el) return
  if (el.paused) {
    const p = el.play()
    if (p && typeof p.catch === 'function') p.catch(() => {})
    videoPaused.value = false
  } else {
    el.pause()
    videoPaused.value = true
  }
}

const activeVideo = computed(
  () => videoPlaylist.value[videoIndex.value] || null
)

function nextVideo() {
  const total = videoPlaylist.value.length
  if (!total) return
  videoIndex.value = (videoIndex.value + 1) % total
}

watch(videoPlaylist, list => {
  if (!list.length) {
    videoIndex.value = 0
    return
  }
  if (videoIndex.value >= list.length) videoIndex.value = 0
})

function thumbFor(item) {
  return item?._thumb || ''
}

/* ---------------- Карусель: переключение и автопрокрутка ---------------- */

function count() {
  return props.items.length
}

function go(i) {
  const total = count()
  if (!total) return
  index.value = ((i % total) + total) % total
  restartAutoplay()
}

function next() {
  if (count() > 1) go(index.value + 1)
}

function prev() {
  if (count() > 1) go(index.value - 1)
}

const AUTOPLAY_MS = 8000
const hovered = ref(false)

function onHeroEnter() {
  hovered.value = true
  syncAutoplay()
}

function onHeroLeave() {
  hovered.value = false
  syncAutoplay()
}
let timer = null
let mounted = false

const prefersReducedMotion = ref(false)
let reduceQuery = null

if (typeof window !== 'undefined' && window.matchMedia) {
  reduceQuery = window.matchMedia('(prefers-reduced-motion: reduce)')
  prefersReducedMotion.value = reduceQuery.matches
}

function paused() {
  return (
    hovered.value ||
    (typeof document !== 'undefined' && document.hidden) ||
    prefersReducedMotion.value
  )
}

function syncAutoplay() {
  if (paused()) {
    if (timer) {
      clearInterval(timer)
      timer = null
    }
    return
  }

  restartAutoplay()
}

function restartAutoplay() {
  if (!mounted) return

  if (timer) {
    clearInterval(timer)
    timer = null
  }

  if (paused() || count() < 2) return

  timer = setInterval(() => {
    index.value = (index.value + 1) % count()
  }, AUTOPLAY_MS)
}

function onVisibilityChange() {
  syncAutoplay()
}

function onReduceMotionChange(event) {
  prefersReducedMotion.value = event.matches
  syncAutoplay()
}

/* Ленивая загрузка фонов: текущий и следующий кадры. */
const loadedBgs = reactive(new Set())

function markBg(i) {
  const total = count()
  if (!total) return
  loadedBgs.add(((i % total) + total) % total)
  loadedBgs.add((((i + 1) % total) + total) % total)
}

function heroBgStyle(hi, item) {
  if (item?.image && loadedBgs.has(hi)) {
    return { backgroundImage: `url('${item.image}')` }
  }
  return undefined
}

watch(index, value => markBg(value))
watch(
  () => props.items.length,
  () => {
    index.value = 0
    loadedBgs.clear()
    markBg(0)
    restartAutoplay()
  }
)

watch(prefersReducedMotion, syncAutoplay)

onMounted(() => {
  mounted = true
  markBg(index.value)
  reduceQuery?.addEventListener?.('change', onReduceMotionChange)
  document.addEventListener('visibilitychange', onVisibilityChange)
  restartAutoplay()
})

onBeforeUnmount(() => {
  mounted = false
  if (timer) {
    clearInterval(timer)
    timer = null
  }
  reduceQuery?.removeEventListener?.('change', onReduceMotionChange)
  document.removeEventListener('visibilitychange', onVisibilityChange)
})

defineExpose({ next, prev, go })
</script>

<style scoped>
.hero-main {
  --hero-gap: clamp(8px, 0.8vw, 14px);

  display: grid;
  grid-template-columns: minmax(0, 2fr) minmax(0, 1fr) minmax(0, 1fr);
  grid-template-rows: minmax(440px, 1fr) minmax(80px, auto);
  gap: var(--hero-gap);

  width: 100%;
  height: 100%;
  min-height: 0;

  padding: var(--hero-gap);

  /* При нехватке высоты (маленькое окно / крупный масштаб) сетка
     прокручивается внутри слайда, а не сжимает и не накладывает модули. */
  overflow-x: hidden;
  overflow-y: auto;
  overscroll-behavior: contain;
  scrollbar-width: thin;
  scrollbar-color: rgba(23, 33, 43, 0.22) transparent;

  background: #d3dbe0;
  color: var(--albion-text, #17212b);
}

/* ------------------------------- левая половина ------------------------------- */

.hero-left {
  grid-column: 1;
  grid-row: 1;

  display: flex;
  flex-direction: column;

  min-width: 0;
  min-height: 0;
  height: 100%;
}

.hero-stage {
  position: relative;
  min-width: 0;
  min-height: 0;
  height: 100%;
  overflow: hidden;
  border-radius: var(--albion-radius-cards, 18px);
  background: #121b23;
  box-shadow: 0 14px 34px rgba(23, 33, 43, 0.12);
}

.hero-stage-track {
  display: flex;
  height: 100%;
  transition: transform 0.7s cubic-bezier(0.65, 0.05, 0.36, 1);
  will-change: transform;
}

.hero-stage-slide {
  position: relative;
  flex: 0 0 100%;
  min-width: 0;
  height: 100%;
  overflow: hidden;
}

.hero-stage-bg {
  position: absolute;
  inset: 0;

  background-color: #14202a;
  background-image:
    radial-gradient(
      circle at 78% 18%,
      rgba(225, 42, 31, 0.35),
      transparent 46%
    ),
    linear-gradient(135deg, #1d2c38 0%, #0e151b 62%, #121b23 100%);
  background-position: center;
  background-size: cover;
  background-repeat: no-repeat;

  transition: transform 1.1s ease;
}

.hero-stage-slide[aria-hidden='true'] .hero-stage-bg {
  transform: scale(1.04);
}

.hero-stage-veil {
  position: absolute;
  inset: 0;

  background:
    linear-gradient(
      90deg,
      rgba(5, 10, 14, 0.92) 0%,
      rgba(5, 10, 14, 0.68) 48%,
      rgba(5, 10, 14, 0.2) 100%
    ),
    linear-gradient(0deg, rgba(5, 10, 14, 0.78) 0%, transparent 46%);
}

.hero-stage-content {
  position: relative;
  z-index: 1;

  display: flex;
  flex-direction: column;
  align-items: flex-start;

  gap: clamp(8px, 1vh, 14px);

  height: 100%;
  min-height: 0;

  padding: clamp(20px, 2.8vw, 48px);
  padding-bottom: clamp(62px, 7.5vh, 82px);

  overflow: hidden;
}

.hero-brandline {
  display: flex;
  align-items: center;
  gap: 10px;
}

.hero-eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 8px;

  padding: 7px 14px;

  border: 1px solid rgba(255, 255, 255, 0.18);
  border-radius: 999px;

  background: rgba(255, 255, 255, 0.08);
  backdrop-filter: blur(8px);

  color: rgba(255, 255, 255, 0.92);

  font-size: clamp(10px, 0.72vw, 12px);
  font-weight: 800;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.hero-eyebrow i {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--albion-accent, #e12a1f);
  box-shadow: 0 0 0 4px rgba(225, 42, 31, 0.2);
}

.hero-title {
  margin: 0;

  color: #fff;

  font-size: clamp(32px, 3.8vw, 68px);
  font-weight: 900;
  line-height: 0.96;
  letter-spacing: -0.015em;
  text-align: left;
}

.hero-text {
  margin: 0;
  max-width: 34em;

  color: rgba(255, 255, 255, 0.86);

  font-size: clamp(13px, 1.05vw, 18px);
  line-height: 1.48;
  text-align: left;
}

.hero-slogan {
  margin: 0;
  max-width: 26em;

  color: #fff;

  font-size: clamp(15px, 1.35vw, 23px);
  font-weight: 800;
  line-height: 1.18;
}

.hero-facts {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.hero-fact {
  display: flex;
  flex-direction: column;
  gap: 3px;

  min-width: 132px;
  padding: 10px 16px;

  border: 1px solid rgba(255, 255, 255, 0.14);
  border-radius: 14px;

  background: rgba(10, 16, 21, 0.46);
  backdrop-filter: blur(8px);
}

.hero-fact b {
  color: #fff;
  font-size: clamp(22px, 2.1vw, 34px);
  font-weight: 900;
  line-height: 1;
}

.hero-fact span {
  color: rgba(255, 255, 255, 0.66);
  font-size: clamp(9px, 0.72vw, 11px);
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.hero-net {
  display: flex;
  flex-direction: column;
  gap: 10px;

  padding: 12px 16px;

  border: 1px solid rgba(255, 255, 255, 0.14);
  border-radius: 14px;

  background: rgba(10, 16, 21, 0.46);
  backdrop-filter: blur(8px);
}

.hero-net-row {
  display: flex;
  flex-wrap: wrap;
  gap: clamp(14px, 1.8vw, 28px);
}

.hero-net-row--formats {
  padding-top: 10px;
  border-top: 1px solid rgba(255, 255, 255, 0.12);
}

.hero-net-cell {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.hero-net-label {
  color: rgba(255, 255, 255, 0.62);
  font-size: clamp(8px, 0.65vw, 10px);
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.hero-net-value {
  color: #fff;
  font-weight: 900;
  line-height: 1;
}

.hero-net-row--totals .hero-net-value {
  font-size: clamp(20px, 1.9vw, 30px);
}

.hero-net-row--formats .hero-net-value {
  font-size: clamp(14px, 1.2vw, 18px);
  font-weight: 800;
}

.hero-stage-body {
  flex: 1 1 auto;
  align-self: stretch;
  min-height: 0;
  width: 100%;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  justify-content: flex-start;
  gap: clamp(10px, 1.2vh, 16px);
  overflow: hidden;
  padding-top: 0;
}

.hero-stage-bottom {
  margin-top: auto;
  width: 100%;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: clamp(8px, 1vh, 12px);
  padding-bottom: 2px;
}

.hero-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 0;
  min-height: 0;
  align-items: flex-end;
  align-self: flex-start;
}

.hero-actions :deep(.hero-btn) {
  min-height: 42px;
  padding: 0 22px;

  border: 0;
  border-radius: 999px;

  background: var(--albion-accent, #e12a1f);
  color: #fff;

  font-size: 12px;
  font-weight: 800;
  letter-spacing: 0.04em;
}

.hero-actions :deep(.hero-btn--ghost) {
  background: rgba(255, 255, 255, 0.08);
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.5);
  backdrop-filter: blur(8px);
}

/* Управление каруселью */
.hero-stage-controls {
  position: absolute;
  left: clamp(20px, 2.8vw, 48px);
  right: clamp(20px, 2.8vw, 48px);
  bottom: clamp(14px, 2vh, 22px);
  z-index: 3;

  display: flex;
  align-items: center;
  gap: 14px;
}

.hero-dots {
  display: flex;
  gap: 2px;
}

/* Хит-зона 24×24, видимая точка 8px. */
.hero-dot {
  position: relative;
  width: 24px;
  height: 24px;
  padding: 0;
  border: 0;
  background: transparent;
  cursor: pointer;
}

.hero-dot::after {
  content: '';
  position: absolute;
  top: 50%;
  left: 50%;
  width: 8px;
  height: 8px;
  transform: translate(-50%, -50%);
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.34);
  transition:
    background 0.15s ease,
    width 0.15s ease;
}

.hero-dot.is-active::after {
  width: 22px;
  border-radius: 999px;
  background: #fff;
}

.hero-counter {
  color: rgba(255, 255, 255, 0.66);
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 0.08em;
}

.hero-nav {
  display: flex;
  gap: 6px;
  margin-left: auto;
}

.hero-nav :deep(.hero-nav-btn) {
  width: 36px;
  height: 36px;

  background: rgba(255, 255, 255, 0.12);
  color: #fff;

  transition:
    background 0.15s ease,
    transform 0.15s ease;
}

.hero-nav :deep(.hero-nav-btn:hover) {
  background: rgba(255, 255, 255, 0.24);
  transform: translateY(-1px);
}

/* --------------------------- специальные предложения --------------------------- */

.hero-promo {
  display: flex;
  flex-direction: column;

  min-width: 0;
  min-height: 0;

  padding: clamp(10px, 0.9vw, 15px) clamp(12px, 1vw, 16px);

  overflow: hidden;

  border: 1px solid #e5e9ec;
  border-radius: var(--albion-radius-cards, 16px);
  background: #fff;
  box-shadow: 0 10px 24px rgba(23, 33, 43, 0.05);
}

.hero-promo-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;

  flex: 0 0 auto;

  margin-bottom: 8px;
}

.hero-promo-heading {
  display: flex;
  flex-direction: column;
  gap: 1px;
  min-width: 0;
}

.hero-promo-eyebrow {
  color: var(--albion-accent, #e12a1f);
  font-size: clamp(12px, 0.95vw, 15px);
  font-weight: 900;
  line-height: 1.1;
  letter-spacing: 0.02em;
  text-transform: uppercase;
}

.hero-promo-all {
  color: #5b6873;
  font-size: 10px;
  font-weight: 800;
}

.hero-promo-all:hover {
  color: var(--albion-accent, #e12a1f);
}

.hero-promo-list {
  display: flex;
  gap: 10px;

  flex: 1 1 auto;
  min-height: 0;

  overflow-x: auto;
  overflow-y: hidden;
  overscroll-behavior-x: contain;
  -webkit-overflow-scrolling: touch;
  scroll-snap-type: x proximity;

  scrollbar-width: thin;
  scrollbar-color: rgba(23, 33, 43, 0.18) transparent;
}

.hero-promo-list::-webkit-scrollbar {
  height: 4px;
}

.hero-promo-list::-webkit-scrollbar-thumb {
  border-radius: 999px;
  background: rgba(23, 33, 43, 0.18);
}

.hero-promo-item {
  position: relative;

  display: flex;
  align-items: flex-end;

  flex: 0 0 calc(50% - 5px);
  min-width: 180px;
  min-height: 0;

  overflow: hidden;

  border: 1px solid #dde3e7;
  border-radius: 12px;
  background: #2a343d;

  color: #fff;
  text-decoration: none;

  scroll-snap-align: start;

  transition:
    transform 0.18s ease,
    box-shadow 0.18s ease,
    border-color 0.18s ease;
}

.hero-promo-item:hover,
.hero-promo-item:focus-visible {
  border-color: rgba(225, 42, 31, 0.45);
  box-shadow: 0 10px 22px rgba(23, 33, 43, 0.16);
  transform: translateY(-1px);
}

.hero-promo-bg {
  position: absolute;
  inset: 0;

  width: 100%;
  height: 100%;

  object-fit: cover;
  object-position: center;

  background: linear-gradient(135deg, #49545d, #1d2730);
}

.hero-promo-bg--empty {
  display: block;
}

.hero-promo-overlay {
  position: absolute;
  inset: 0;

  background: linear-gradient(
    180deg,
    rgba(10, 14, 18, 0.08) 0%,
    rgba(10, 14, 18, 0.18) 30%,
    rgba(10, 14, 18, 0.78) 100%
  );
}

.hero-promo-copy {
  position: relative;
  z-index: 1;

  display: flex;
  flex-direction: column;
  gap: 4px;

  padding: 12px 2px 2px;
  min-width: 0;
}

.hero-promo-link {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 4px;

  color: inherit;
  text-decoration: none;
  cursor: pointer;
}

.hero-promo-link:hover .hero-promo-item-title,
.hero-promo-link:focus-visible .hero-promo-item-title,
.hero-promo-link:hover .hero-promo-item-text,
.hero-promo-link:focus-visible .hero-promo-item-text {
  color: var(--albion-accent, #e12a1f);
  text-decoration: underline;
  text-decoration-thickness: 2px;
  text-underline-offset: 3px;
}

.hero-promo-item-title {
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;

  color: #17212b;
  font-size: var(--promo-title-size, clamp(12px, 0.95vw, 15px));
  font-weight: 800;
  line-height: 1.2;
  white-space: pre-line;
}

.hero-promo-item-text {
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;

  color: #5b6873;
  font-size: var(--promo-text-size, 12px);
  line-height: 1.35;
  white-space: pre-line;
}

.hero-promo-item--solo .hero-promo-item-title {
  color: #17212b;
  text-shadow: none;
}

.hero-promo-item--solo .hero-promo-item-text {
  color: #5b6873;
}

/* Текст спецпредложения — по центру модуля и по горизонтали, и по высоте. */
.hero-promo-item--solo .hero-promo-copy {
  flex: 1 1 auto;
  width: 100%;
  align-items: center;
  justify-content: center;
  text-align: center;
}

.hero-promo-item--solo .hero-promo-link {
  width: 100%;
  align-items: center;
  text-align: center;
}

.hero-promo-item--solo .hero-promo-item-title,
.hero-promo-item--solo .hero-promo-item-text {
  width: 100%;
  text-align: center;
}

/* В спецпредложении заголовок показываем целиком, без обрезки строк. */
.hero-promo-item--solo .hero-promo-item-title {
  display: block;
  overflow: visible;
  -webkit-line-clamp: unset;
}

.hero-promo-empty {
  display: flex;
  align-items: center;

  flex: 1 1 auto;
  min-height: 0;

  color: #7b8791;
  font-size: 11px;
  line-height: 1.35;
}

/* ------------------------------- правая колонка модулей ------------------------------- */

.hero-side-modules {
  grid-column: 2;
  grid-row: 1;

  display: grid;
  grid-template-rows: minmax(0, 1fr) auto;
  gap: var(--hero-gap);
  min-width: 0;
  min-height: 0;
  height: 100%;
}

.hero-side-modules .hero-promo {
  min-height: 0;
  height: 100%;
}

.hero-promo--solo,
.hero-promo--placeholder {
  min-height: 0;
}

.hero-promo-item--solo {
  display: flex;
  flex-direction: column;
  align-items: stretch;
  flex: 1 1 auto;
  width: 100%;
  min-width: 0;
  max-width: none;
  min-height: 0;
  background: transparent;
  border: 0;
  box-shadow: none;
}

.hero-promo-item--solo:hover,
.hero-promo-item--solo:focus-visible {
  transform: none;
  box-shadow: none;
  border-color: transparent;
}

.hero-promo-media {
  position: relative;
  display: block;
  width: 100%;
  aspect-ratio: 2 / 1;
  overflow: hidden;
  border-radius: 12px;
  background: #2a343d;
  /* В низком окне медиа уступает место тексту, а не выталкивает его. */
  flex: 0 1 auto;
  min-height: 72px;
}

.hero-promo-eyebrow--muted {
  color: #8a949d;
}

.hero-promo-empty--soft {
  color: #9aa5ae;
}

.hero-promo--video {
  padding: 10px;
  overflow: hidden;
  align-self: end;
  height: auto;
  border-radius: var(--albion-radius-cards, 16px);
}

.hero-phone {
  padding: 10px 12px;
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 10px;
  background: linear-gradient(180deg, #fbfbfc 0%, #eceff2 100%);
  border: 2px solid #cfd6dc;
  border-radius: 34px;
  box-shadow:
    0 12px 28px rgba(23, 33, 43, 0.14),
    inset 0 1px 0 rgba(255, 255, 255, 0.95),
    inset 0 -2px 0 rgba(0, 0, 0, 0.04);
  aspect-ratio: auto;
}

.hero-phone-left,
.hero-phone-right {
  flex: 0 0 34px;
  display: flex;
  align-items: center;
  justify-content: center;
  min-width: 0;
}

.hero-phone-left {
  flex-direction: column;
  gap: 10px;
}

.hero-phone-camera {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: radial-gradient(circle at 30% 30%, #5b6670, #111 70%);
  box-shadow: 0 0 0 2px #2a2f34;
}

.hero-phone-speaker {
  width: 6px;
  height: 46px;
  border-radius: 999px;
  background: #2b3137;
  box-shadow: inset 0 1px 2px rgba(255, 255, 255, 0.15);
}

.hero-phone-right {
  justify-content: center;
}

.hero-phone-home {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  border: 2px solid #b9c2ca;
  background: linear-gradient(180deg, #f7f8f9, #e7ebee);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: inset 0 1px 2px rgba(255, 255, 255, 0.9);
  padding: 0;
  cursor: pointer;
  position: relative;
}
.hero-phone-home:focus-visible {
  outline: 2px solid #9aa5ae;
  outline-offset: 2px;
}
.hero-phone-home.is-paused::after {
  content: '';
  position: absolute;
  width: 2px;
  height: 24px;
  background: #d23b2f;
  border-radius: 2px;
  transform: rotate(35deg);
}

.hero-phone-home-inner {
  width: 12px;
  height: 12px;
  border: 1px solid #bfc8d0;
  border-radius: 3px;
  background: transparent;
}

.hero-video-wrap {
  width: 100%;
  height: 100%;
  min-height: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #fff;
  overflow: hidden;
  container-type: size;
  border-radius: inherit;
}

.hero-phone-screen {
  flex: 1 1 auto;
  min-width: 0;
  height: auto;
  aspect-ratio: 16 / 9;
  background: #fff;
  border-radius: 2px;
  border: 0;
  box-shadow: none;
}

.hero-video-frame {
  width: 100%;
  height: 100%;
  position: relative;
  background: #fff;
  border-radius: 0;
  overflow: hidden;
}

.hero-video-el {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  display: block;
  object-fit: contain;
  background: #000;
  border-radius: 0;
}

.hero-video-empty {
  width: 100%;
  height: 100%;
  padding: 16px;
  background: #000;
  color: #9aa5ae;
}

.hero-promo-video {
  object-fit: cover;
}

/* ------------------------------- направления (нижний ряд) ------------------------------- */

.hero-directions-row {
  grid-column: 1 / span 2;
  grid-row: 2;

  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: var(--hero-gap);

  min-width: 0;
  min-height: 0;
}

.hero-directions {
  display: flex;
  flex-direction: column;
  gap: var(--hero-gap);

  min-width: 0;
  min-height: 0;
  height: 100%;
}

.hero-dir-link {
  flex: 1 1 0;
  min-height: 0;

  display: flex;

  color: inherit;
  text-decoration: none;
}

.hero-dir-link :deep(.hero-dir-card) {
  flex: 1 1 auto;

  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 12px;

  min-width: 0;
  min-height: 0;

  padding: clamp(14px, 1.5vw, 24px);

  overflow: hidden;

  border: 1px solid #e5e9ec;
  border-radius: var(--albion-radius-cards, 16px);

  background:
    radial-gradient(
      circle at 100% 0%,
      rgba(225, 42, 31, 0.06),
      transparent 55%
    ),
    #fff;

  color: #17212b;

  box-shadow: 0 10px 24px rgba(23, 33, 43, 0.05);

  transition:
    background 0.2s ease,
    border-color 0.2s ease,
    transform 0.2s ease,
    box-shadow 0.2s ease;
}

.hero-dir-link:hover :deep(.hero-dir-card),
.hero-dir-link:focus-visible :deep(.hero-dir-card) {
  border-color: rgba(225, 42, 31, 0.28);
  background:
    radial-gradient(
      circle at 100% 0%,
      rgba(225, 42, 31, 0.12),
      transparent 60%
    ),
    #fff;
  box-shadow: 0 14px 30px rgba(225, 42, 31, 0.1);
  transform: translateY(-2px);
}

.hero-dir-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
}

.hero-dir-icon {
  display: grid;
  place-items: center;

  flex: 0 0 auto;

  width: 42px;
  height: 42px;

  border-radius: 12px;

  background: var(--albion-accent, #e12a1f);
  color: #fff;

  box-shadow: 0 8px 18px rgba(225, 42, 31, 0.26);
}

.hero-dir-arrow {
  color: #9aa5ae;
  transition:
    color 0.2s ease,
    transform 0.2s ease;
}

.hero-dir-link:hover .hero-dir-arrow {
  color: var(--albion-accent, #e12a1f);
  transform: translate(2px, -2px);
}

.hero-dir-title {
  color: #17212b;

  font-size: clamp(14px, 1.22vw, 21px);
  font-weight: 800;
  line-height: 1.16;
  letter-spacing: -0.01em;
  text-wrap: balance;
  overflow-wrap: anywhere;
  hyphens: auto;
}

.hero-directions-row .hero-dir-link {
  min-width: 0;
}

.hero-directions-row .hero-dir-card {
  padding: 14px 16px;
  gap: 14px;
  align-items: center;
  flex-direction: row;
  justify-content: space-between;
  overflow: visible;
}

.hero-directions-row .hero-dir-top {
  display: contents;
}

.hero-directions-row .hero-dir-arrow {
  display: none;
}

.hero-directions-row .hero-dir-title {
  flex: 1 1 auto;
  font-size: clamp(12px, 1vw, 17px);
  line-height: 1.25;
  text-align: center;
  text-transform: uppercase;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
  text-wrap: balance;
}

.hero-directions-row .hero-dir-icon {
  width: 52px;
  height: 52px;
  border-radius: 0;
  flex: 0 0 auto;
}

/* ------------------------------- лента новостей ------------------------------- */

.hero-news {
  grid-column: 3;
  grid-row: 1 / span 2;

  display: flex;
  flex-direction: column;

  min-width: 0;
  min-height: 0;
  height: 100%;

  overflow: hidden;

  border: 1px solid #e5e9ec;
  border-radius: var(--albion-radius-cards, 16px);

  background: #fff;
  box-shadow: 0 10px 24px rgba(23, 33, 43, 0.05);
}

.hero-news-head {
  flex: 0 0 auto;

  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;

  padding: clamp(12px, 1.2vw, 18px) clamp(12px, 1.2vw, 20px)
    clamp(8px, 0.8vw, 12px);

  border-bottom: 1px solid #edf0f2;
}

.hero-news-head-title {
  color: #17212b;
  font-size: clamp(12px, 0.95vw, 15px);
  font-weight: 900;
  letter-spacing: 0.1em;
  text-transform: uppercase;
}

.hero-news-all {
  color: #6b7882;
  font-size: 11px;
  font-weight: 800;
}

.hero-news-all:hover {
  color: var(--albion-accent, #e12a1f);
}

.hero-news-scroll {
  flex: 1 1 auto;
  min-height: 0;

  display: flex;
  flex-direction: column;
  gap: 2px;

  padding: 6px clamp(6px, 0.5vw, 10px) 10px;

  overflow-y: auto;
  overscroll-behavior: contain;
  -webkit-overflow-scrolling: touch;

  /* Едва видимый скроллбар ленты новостей. */
  scrollbar-width: thin;
  scrollbar-color: rgba(23, 33, 43, 0.14) transparent;
}

.hero-news-scroll::-webkit-scrollbar {
  width: 4px;
}

.hero-news-scroll::-webkit-scrollbar-track {
  background: transparent;
}

.hero-news-scroll::-webkit-scrollbar-thumb {
  border-radius: 999px;
  background: rgba(23, 33, 43, 0.12);
}

.hero-news-scroll:hover::-webkit-scrollbar-thumb {
  background: rgba(23, 33, 43, 0.26);
}

.hero-news-item {
  display: flex;
  align-items: center;
  gap: 9px;

  padding: 7px 8px;

  border-radius: 12px;

  color: inherit;
  text-decoration: none;

  transition: background 0.15s ease;
}

.hero-news-item:hover,
.hero-news-item:focus-visible {
  background: #f4f6f8;
}

.hero-news-thumb {
  flex: 0 0 auto;

  width: 46px;
  height: 46px;

  border-radius: 10px;
  overflow: hidden;

  background: #eef1f3;
}

.hero-news-thumb--empty {
  display: grid;
  place-items: center;

  color: #9aa5ae;
}

.hero-news-body {
  display: flex;
  align-items: center;
  gap: 9px;

  min-width: 0;
  text-align: left;
}

.hero-news-date {
  flex: 0 0 auto;

  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;

  width: 34px;

  color: #17212b;
  line-height: 1;
}

.hero-news-day {
  font-size: 21px;
  font-weight: 900;
  letter-spacing: -0.02em;
}

.hero-news-month {
  margin-top: 3px;

  color: #7c8892;
  font-size: 9px;
  font-weight: 800;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}

.hero-news-title {
  color: #17212b;

  font-size: clamp(11px, 0.82vw, 13px);
  font-weight: 700;
  line-height: 1.26;
  text-align: left;

  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.hero-news-empty {
  padding: 20px 10px;
  color: #8a959e;
  font-size: 12px;
}

/* ------------------------------- адаптив ------------------------------- */

/*
 * Средние и узкие экраны (планшеты, крупный масштаб браузера): модули
 * перестраиваются в вертикальный поток и при необходимости прокручиваются
 * внутри слайда. Ни один блок не сжимается до нуля и не наезжает на соседний.
 */
@media (max-width: 1100px) {
  .hero-main {
    display: flex;
    flex-direction: column;
    align-items: stretch;
    gap: 10px;

    padding: 10px;

    overflow-x: hidden;
    overflow-y: auto;
    overscroll-behavior: contain;
    -webkit-overflow-scrolling: touch;
  }

  .hero-left,
  .hero-side-modules,
  .hero-directions-row,
  .hero-news {
    flex: 0 0 auto;
    width: 100%;
    height: auto;
    min-width: 0;
    min-height: 0;
  }

  .hero-left {
    display: block;
  }

  .hero-stage {
    height: clamp(380px, 54vh, 580px);
    min-height: 380px;
  }

  .hero-side-modules {
    display: grid;
    grid-template-columns: minmax(0, 1.15fr) minmax(0, 0.85fr);
    grid-template-rows: none;
    align-items: start;
    gap: 10px;
  }

  .hero-side-modules .hero-promo {
    height: auto;
    min-height: 0;
  }

  .hero-promo {
    min-height: 0;
  }

  .hero-promo-item--solo {
    flex: 0 0 auto;
  }

  .hero-phone {
    align-self: center;
    height: auto;
  }

  .hero-directions-row {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
  }

  .hero-directions {
    flex: 0 0 auto;
    height: auto;

    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
  }

  .hero-dir-link {
    min-height: 0;
  }

  .hero-directions-row .hero-dir-card {
    min-height: 78px;
    padding: 12px 14px;
    gap: 12px;
  }

  .hero-directions-row .hero-dir-icon {
    width: 46px;
    height: 46px;
  }

  .hero-directions-row .hero-dir-title {
    display: block;
    overflow: visible;
    font-size: clamp(12px, 1.35vw, 16px);
    line-height: 1.22;
    -webkit-line-clamp: unset;
  }

  .hero-news {
    height: clamp(260px, 34vh, 360px);
  }
}

@media (max-width: 700px) {
  .hero-side-modules {
    grid-template-columns: 1fr;
  }

  .hero-phone {
    width: 100%;
    max-width: 520px;
    margin-inline: auto;
  }

  .hero-promo-item {
    flex-basis: 86%;
    min-width: 0;
  }
}

@media (max-width: 560px) {
  .hero-stage {
    height: clamp(430px, 62vh, 560px);
    min-height: 430px;
  }

  .hero-directions-row {
    grid-template-columns: 1fr;
  }

  .hero-directions {
    grid-template-columns: 1fr;
  }

  .hero-directions-row .hero-dir-card {
    min-height: 72px;
  }

  .hero-promo-item {
    flex-basis: 86%;
    min-width: 0;
  }
}

@media (prefers-reduced-motion: reduce) {
  .hero-stage-track {
    transition: none;
  }

  .hero-nav :deep(.hero-nav-btn),
  .hero-dir-link :deep(.hero-dir-card),
  .hero-dir-arrow {
    transition: none;
  }
}
</style>
