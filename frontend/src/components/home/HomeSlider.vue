<template>
  <section ref="rootRef" class="home-slider">
    <div v-if="loading" class="home-state" role="status">
      Загрузка главной страницы…
    </div>

    <div
      v-else-if="loadError"
      class="home-state home-state--error"
      role="alert"
    >
      <p>{{ loadError }}</p>
      <button type="button" class="slide-btn" @click="load"> Повторить </button>
    </div>

    <div
      class="slides-track"
      :style="{ transform: `translateY(${-index * 100}%)` }"
    >
      <article
        v-for="(slide, slideIndex) in slides"
        :key="slide.id"
        class="slide"
        :class="{
          'is-active': slideIndex === index,
          'slide--hero': slide.kind === 'hero'
        }"
        :aria-hidden="slideIndex === index ? null : 'true'"
        :inert="slideIndex === index ? null : true"
      >
        <div class="slide-bg" :style="slideBgStyle(slide, slideIndex)">
          <div class="slide-veil"></div>
        </div>

        <div
          class="slide-inner"
          :class="{ 'slide-inner--bleed': isBleedKind(slide.kind) }"
        >
          <!-- ============ ПЕРВЫЙ СЛАЙД: hero (карусель + направления + новости) ============ -->
          <template v-if="slide.kind === 'hero'">
            <HeroMain
              ref="heroRefs"
              :items="heroItems(slide)"
              :news="news"
              :promos="promos"
              :videos="heroVideos"
              :about="about"
              :net-stats="netStats"
              @open-form="gotoFormSlide"
            />
          </template>

          <!-- ============ ГОРОДА/РАЙОНЫ + ДОСТОПРИМЕЧАТЕЛЬНОСТИ ============ -->
          <GeoSlide
            v-else-if="slide.kind === 'geo'"
            ref="geoSlideRefs"
            v-model:expanded="geoExpanded"
            :slide="slide"
            :active="slideIndex === index"
            @open-form="gotoFormSlide"
          />

          <!-- ============ СВЕТОФОРНЫЕ ОБЪЕКТЫ (КОД БАННЕРА) ============ -->
          <RoadBannerSlide
            v-else-if="slide.kind === 'road-banner'"
            :slide="slide"
            :active="slideIndex === index"
          />

          <!-- ============ НОВОСТИ ============ -->
          <NewsSlide
            v-else-if="slide.kind === 'news'"
            :slide="slide"
            :news="news"
            @open-form="gotoFormSlide"
          />

          <!-- ============ ФОРМА ОБРАТНОЙ СВЯЗИ ============ -->
          <FeedbackSlide
            v-else-if="slide.kind === 'form'"
            :slide="slide"
            @sent="goMainSlide"
            @cancel="goMainSlide"
          />

          <!-- ============ Простой текстовый слайд ============ -->
          <TextSlide v-else :slide="slide" @open-form="gotoFormSlide" />
        </div>
      </article>
    </div>

    <div v-if="slides.length > 1" class="v-dots">
      <button
        v-for="(slide, i) in slides"
        :key="slide.id"
        type="button"
        class="v-dot"
        :class="{ 'is-active': i === index }"
        :aria-label="`Слайд ${i + 1}`"
        @click="goto(i)"
      ></button>
    </div>

    <!-- Кнопка «наверх» — на всех слайдах, кроме первого -->
    <button
      v-if="slides.length > 1 && index > 0"
      type="button"
      class="to-top"
      aria-label="Наверх, к первому слайду"
      @click="goto(0)"
      >↑</button
    >
  </section>
</template>

<script setup>
import { onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { safeCmsUrl } from '../../utils/safeCmsUrl'
import { OPEN_HOME_SLIDE_EVENT } from '../../utils/homeSlideNavigation'
import HeroMain from './HeroMain.vue'
import FeedbackSlide from './slides/FeedbackSlide.vue'
import GeoSlide from './slides/GeoSlide.vue'
import NewsSlide from './slides/NewsSlide.vue'
import RoadBannerSlide from './slides/RoadBannerSlide.vue'
import TextSlide from './slides/TextSlide.vue'

const route = useRoute()
const router = useRouter()

const rootRef = ref(null)
const slides = ref([])
const index = ref(0)
const loading = ref(true)
const loadError = ref('')

/*
 * Ленивая загрузка фонов слайдов.
 *
 * Раньше background-image ставился сразу всем слайдам, и браузер тянул
 * все фоны при открытии главной. Теперь фон грузится только у активного
 * слайда и его соседей (чтобы переход был плавным без «мигания»), а
 * остальные — по мере активации (см. markSlideBg / slideBgStyle).
 */
const loadedSlideBgs = reactive(new Set())

const news = ref([])
const promos = ref([])
const heroVideos = ref([])
const about = ref(null)
const netStats = ref(null)

/* Слайды, которым нужен контент на всю площадь (без центрирующих отступов). */
function isBleedKind(kind) {
  return kind === 'hero' || kind === 'road-banner'
}

/* Слайд-карусель hero сам управляет автопрокруткой; родитель только
   дёргает prev/next с клавиатуры. */
const heroRefs = ref([])

/*
 * Geo-слайд: ссылка нужна для стрелок клавиатуры и сброса при уходе со
 * слайда, а состояние модалки держим у себя — родитель решает, листать
 * ли слайды колесом (при открытой модалке — нет).
 */
const geoSlideRefs = ref([])
const geoExpanded = ref(null)

/* Карточки верхнего слайда (горизонтальная карусель). */
function heroItems(slide) {
  const items = ((slide && slide.items) || []).filter(
    i => i.is_active !== false
  )

  if (items.length) {
    return items
  }

  return [
    {
      id: 'fallback',
      eyebrow: 'Группа компаний',
      title: 'АЛЬБИОН',
      text: (about.value && about.value.intro) || (slide && slide.text) || '',
      slogan: (about.value && about.value.title) || '',
      button_label: (slide && slide.button_label) || 'Смотреть карту',
      button_url: (slide && slide.button_url) || '/vozmozhnosti',
      button2_label: 'Деятельность',
      button2_url: '/napravleniya',
      image: (slide && slide.image) || ''
    }
  ]
}

// ---------------------------------------------------------------- кнопки слайдов

/*
 * Кнопки приходят из home_slide_buttons (slide.buttons / item.buttons):
 * { label, url, variant: 'primary' | 'ghost' }. Если список пуст — берём
 * legacy-поля (button_label/button2_label и т.п.), чтобы старый контент
 * продолжал работать.
 */

/*
 * Помечает слайд и его соседей как «нужно загрузить фон».
 * Соседей — заранее, чтобы при листании картинка уже была в кэше.
 */
function markSlideBg(i) {
  const count = slides.value.length

  if (!count) {
    return
  }

  for (const offset of [0, -1, 1]) {
    const idx = i + offset

    if (idx >= 0 && idx < count) {
      loadedSlideBgs.add(idx)
    }
  }
}

watch([index, () => slides.value.length], () => markSlideBg(index.value), {
  immediate: true
})

/* Фон слайда с вертикальным параллаксом. */
function slideBgStyle(slide, i) {
  const style = {
    transform: `scale(1.12) translateY(${(i - index.value) * 12}%)`
  }

  // Картинку подставляем только когда фон уже разрешено грузить.
  if (slide && slide.image && loadedSlideBgs.has(i)) {
    style.backgroundImage = `url('${slide.image}')`
  }

  return style
}

let wheelLock = 0

async function load() {
  loading.value = true
  loadError.value = ''

  try {
    const res = await fetch('/api/home')

    if (!res.ok) {
      throw new Error(`HTTP ${res.status}`)
    }

    const data = await res.json()
    slides.value = Array.isArray(data.slides) ? data.slides : []
    promos.value = Array.isArray(data.promos) ? data.promos : []
    heroVideos.value = Array.isArray(data.videos) ? data.videos : []
  } catch (exc) {
    slides.value = []
    loadError.value =
      'Не удалось загрузить главную страницу. Проверьте соединение и повторите.'
    loading.value = false
    return
  }

  loading.value = false
  applyRouteSlide()

  const kinds = new Set(slides.value.map(s => s.kind))

  if (kinds.has('hero')) {
    try {
      const res = await fetch('/api/about')

      if (!res.ok) {
        throw new Error(`HTTP ${res.status}`)
      }

      about.value = await res.json()
    } catch (exc) {
      /* ignore */
    }

    try {
      const res = await fetch('/api/constructions/stats')

      if (!res.ok) {
        throw new Error(`HTTP ${res.status}`)
      }

      netStats.value = await res.json()
    } catch (exc) {
      /* ignore */
    }
  }

  if (kinds.has('news') || kinds.has('hero')) {
    try {
      const res = await fetch('/api/news')

      if (!res.ok) {
        throw new Error(`HTTP ${res.status}`)
      }

      const data = await res.json()
      news.value = Array.isArray(data) ? data : data.items || []
    } catch (exc) {
      /* ignore */
    }
  }
}

/* Ссылка внутри v-for — массив: берём живой экземпляр компонента. */
function geoSlideApi() {
  const list = geoSlideRefs.value

  return Array.isArray(list) ? list.find(Boolean) : list
}

function heroApi() {
  const list = heroRefs.value

  return Array.isArray(list) ? list.find(Boolean) : list
}

function goto(i) {
  const count = slides.value.length
  if (!count) return
  index.value = Math.max(0, Math.min(count - 1, i))
}

/* Перейти к слайду «Обратная связь» (форма) на этой же странице. */
function gotoFormSlide() {
  openSlideByKind('form')
}

function openSlideByKind(kind) {
  const target = slides.value.findIndex(slide => slide.kind === kind)
  if (target >= 0) goto(target)
}

/* Открыть слайд по параметру /?slide=<kind> (например, из подвала). */
function applyRouteSlide() {
  if (loading.value || !slides.value.length) return

  const kind = String(route.query.slide || '').trim()
  if (kind) openSlideByKind(kind)
}

/* После отправки/отмены формы — на главный (первый) слайд. */
function goMainSlide() {
  if (route.query.slide) {
    router.replace({ path: '/' })
  }
  goto(0)
}

function onHomeSlideRequest(event) {
  const kind = event?.detail?.kind
  if (kind) openSlideByKind(kind)
}

function onWheel(event) {
  if (geoExpanded.value) return

  /* Горизонтальный трекпад и Ctrl+wheel (zoom) не листают слайды. */
  if (event.ctrlKey || event.deltaY === 0) return

  if (slides.value.length < 2) return

  /*
   * Внутренние прокручиваемые блоки (лента новостей, мобильная раскладка
   * hero) сначала прокручиваются сами. Как только блок докручен до края в
   * направлении колеса — колесо листает вертикальные слайды дальше.
   */
  const goingDown = event.deltaY > 0
  const target = event.target
  if (target instanceof Element) {
    let el = target

    while (el && el !== rootRef.value) {
      const style = window.getComputedStyle(el)

      if (
        /(auto|scroll)/.test(style.overflowY) &&
        el.scrollHeight > el.clientHeight + 1
      ) {
        const atTop = el.scrollTop <= 0
        const atBottom = el.scrollTop + el.clientHeight >= el.scrollHeight - 1
        const canScrollInside = goingDown ? !atBottom : !atTop

        if (canScrollInside) {
          return
        }

        break
      }

      el = el.parentElement
    }
  }

  const dir = goingDown ? 1 : -1

  /*
   * Список городов/районов больше не прокручивается вручную (это бегущая
   * строка), поэтому прежняя проверка scrollTop только глушила колесо
   * вниз над этим блоком: scrollTop всегда 0, «докручен до края» никогда
   * не выполнялось. Теперь слайд листается одинаково в обе стороны.
   */

  const now = Date.now()
  if (now < wheelLock) {
    event.preventDefault()
    return
  }

  const next = index.value + dir

  if (next < 0 || next > slides.value.length - 1) {
    return
  }

  event.preventDefault()
  wheelLock = now + 900
  index.value = next
}

function onKey(event) {
  const tag = (event.target && event.target.tagName) || ''
  if (['INPUT', 'TEXTAREA'].includes(tag)) return

  if (event.key === 'Escape' && geoExpanded.value) {
    geoExpanded.value = null
    return
  }

  // При открытом окне описания ←/→ переключают карточки колоды.
  if (geoExpanded.value) {
    if (event.key === 'ArrowRight') {
      geoSlideApi()?.move(1)
    } else if (event.key === 'ArrowLeft') {
      geoSlideApi()?.move(-1)
    }

    return
  }

  if (event.key === 'ArrowDown' || event.key === 'PageDown') {
    goto(index.value + 1)
  } else if (event.key === 'ArrowUp' || event.key === 'PageUp') {
    goto(index.value - 1)
  } else if (event.key === 'ArrowRight') {
    heroApi()?.next()
  } else if (event.key === 'ArrowLeft') {
    heroApi()?.prev()
  }
}

watch(index, () => {
  geoExpanded.value = null
  geoSlideApi()?.reset()
})

watch(
  () => route.query.slide,
  () => applyRouteSlide()
)

onMounted(() => {
  load()

  const el = rootRef.value
  if (el) el.addEventListener('wheel', onWheel, { passive: false })
  window.addEventListener('keydown', onKey)
  window.addEventListener(OPEN_HOME_SLIDE_EVENT, onHomeSlideRequest)
})

onBeforeUnmount(() => {
  const el = rootRef.value
  if (el) el.removeEventListener('wheel', onWheel)
  window.removeEventListener('keydown', onKey)
  window.removeEventListener(OPEN_HOME_SLIDE_EVENT, onHomeSlideRequest)
})
</script>

<style scoped>
.home-slider {
  position: fixed;
  top: var(--albion-header-h, 96px);
  right: 0;
  bottom: var(--albion-footer-h, 46px);
  left: 0;
  z-index: 1;
  overflow: hidden;
  background: var(--albion-bg, #f3f5f6);
}
.home-state {
  position: absolute;
  inset: 0;
  z-index: 5;
  display: grid;
  place-content: center;
  gap: 16px;
  padding: 24px;
  color: var(--albion-text, #17212b);
  font-size: 15px;
  text-align: center;
  background: rgba(243, 245, 246, 0.96);
}
.home-state--error {
  color: #a5281f;
}
.home-state .slide-btn {
  justify-self: center;
}
.slides-track {
  height: 100%;
  transition: transform 0.75s cubic-bezier(0.65, 0.05, 0.36, 1);
  will-change: transform;
}
.slide {
  position: relative;
  height: 100%;
  overflow: hidden;
}
.slide-bg {
  position: absolute;
  inset: 0;
  background-size: cover;
  background-position: center;
  transform: scale(1.08);
  transition: transform 1.2s ease;
}
.slide.is-active .slide-bg {
  transform: scale(1);
}
.slide-veil {
  position: absolute;
  inset: 0;
  background: linear-gradient(
    180deg,
    rgba(6, 12, 16, 0.55),
    rgba(6, 12, 16, 0.78)
  );
}
.slide--hero .slide-bg {
  display: none;
}
.slide-inner {
  position: relative;
  z-index: 1;
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: clamp(8px, 1.4vh, 16px);
  padding: clamp(16px, 3vh, 32px) clamp(16px, 3vw, 40px);
  text-align: center;
  color: #fff;
  opacity: 0;
  transform: translateY(24px);
  transition:
    opacity 0.7s ease 0.15s,
    transform 0.7s ease 0.15s;
}
.slide.is-active .slide-inner {
  opacity: 1;
  transform: translateY(0);
}
.slide-title {
  margin: 0;
  font-size: clamp(26px, 4vw, 56px);
  font-weight: 900;
  letter-spacing: 0.04em;
}
.slide-text {
  margin: 0;
  max-width: 780px;
  font-size: clamp(14px, 1.5vw, 20px);
  opacity: 0.9;
}
.slide-btn {
  margin-top: 8px;
  padding: 12px 26px;
  border: 0;
  border-radius: 999px;
  background: var(--albion-accent, #e2231a);
  color: #fff;
  font-size: 13px;
  font-weight: 800;
  letter-spacing: 0.06em;
  text-decoration: none;
  cursor: pointer;
  transition: transform 0.15s ease;
}
.slide-btn:hover {
  transform: translateY(-2px);
}
.slide-inner--bleed {
  padding: 0;
  align-items: stretch;
}
.v-dots {
  position: absolute;
  top: 50%;
  left: 16px;
  right: auto;
  z-index: 4;
  transform: translateY(-50%);
  display: flex;
  flex-direction: column;
  gap: 10px;
}
/* Хит-зона 24×24, видимая точка 10px — цели касания не должны быть 10px. */
.v-dot {
  position: relative;
  width: 24px;
  height: 24px;
  padding: 0;
  border: 0;
  background: transparent;
  cursor: pointer;
}
.v-dot::after {
  content: '';
  position: absolute;
  top: 50%;
  left: 50%;
  width: 10px;
  height: 10px;
  transform: translate(-50%, -50%);
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.4);
  transition: background 0.15s ease;
}
.v-dot.is-active::after {
  background: #fff;
}
.to-top {
  position: absolute;
  right: clamp(14px, 2vw, 28px);
  bottom: clamp(14px, 2.5vh, 28px);
  z-index: 6;

  width: 46px;
  height: 46px;

  display: flex;
  align-items: center;
  justify-content: center;

  padding: 0;

  border: 1px solid rgba(255, 255, 255, 0.35);
  border-radius: 50%;

  background: rgba(20, 24, 28, 0.5);
  color: #fff;

  font-size: 22px;
  line-height: 1;

  cursor: pointer;

  backdrop-filter: blur(4px);

  transition:
    background 0.15s ease,
    transform 0.15s ease;
}
.to-top:hover {
  background: rgba(20, 24, 28, 0.78);
  transform: translateY(-2px);
}
/* Без плавных переходов слайдов/карусели. */
@media (prefers-reduced-motion: reduce) {
  .slides-track {
    transition: none;
  }
}
</style>
