<template>
  <q-page class="news-page">
    <div class="news-container">
      <h1 class="sr-only"> Новости </h1>
      <!-- Фильтры зафиксированы, лента новостей прокручивается под ними. -->
      <div class="news-sticky">
        <nav class="news-tabs" aria-label="Категории новостей">
          <button
            v-for="category in categories"
            :key="category"
            type="button"
            class="news-tab"
            :class="{ 'is-active': selectedCategory === category }"
            @click="selectedCategory = category"
          >
            {{ category }}
          </button>
        </nav>
      </div>

      <div v-if="newsSource === 'local'" class="news-source-note" role="status">
        Показаны локальные данные: свежие новости с сервера получить не удалось.
      </div>

      <div class="news-body">
        <div v-if="loading" class="news-loading">
          <q-spinner-dots size="42px" color="primary" />
        </div>

        <template v-else>
          <section ref="grid" class="news-grid">
            <NewsCard
              v-for="(item, index) in filteredNews"
              :key="item.id"
              :news="item"
              :size="cardSize(index)"
            />
          </section>

          <div v-if="!filteredNews.length" class="news-empty">
            <strong>Новостей пока нет</strong>
            <span>Попробуйте выбрать другую категорию.</span>
          </div>
        </template>
      </div>
    </div>
  </q-page>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import NewsCard from '../components/news/NewsCard.vue'
import NEWS from '../data/news'
import { getNews } from '@/services/api'
import { normalizeMedia } from '../components/news/NewsMediaCarousel.vue'

const selectedCategory = ref('Все')
const newsList = ref([])
const loading = ref(true)

/*
 * 'api' — данные с сервера, 'local' — показан зашитый демо-список
 * (сервер недоступен или публикаций нет). Нужно, чтобы посетитель видел,
 * что новости не «живые».
 */
const newsSource = ref('api')
/* Компонент могли закрыть, пока шёл запрос или nextTick. */
let isUnmounted = false

/*
 * Приводим новость к единому виду: API отдаёт category-объект и
 * published_at, локальные данные — строку категории и поле date.
 */
function normalizeNews(item) {
  const category =
    item.category && typeof item.category === 'object'
      ? item.category.name
      : item.category

  const date = String(item.date || item.published_at || '').slice(0, 10)

  return {
    id: item.id ?? item.slug,
    slug: item.slug,
    title: item.title || '',
    excerpt: item.excerpt || '',
    content: item.content || '',
    category: category || '',
    date,
    media: normalizeMedia(item.media || [])
  }
}

function localNews() {
  return NEWS.filter(item => item.status === 'published').map(normalizeNews)
}

onMounted(async () => {
  try {
    const data = await getNews()

    if (isUnmounted) {
      return
    }

    const list = Array.isArray(data) ? data : data?.data || data?.items || []

    const published = list.filter(item => item.is_published !== false)

    newsList.value = published.length
      ? published.map(normalizeNews)
      : localNews()
    newsSource.value = published.length ? 'api' : 'local'
  } catch (error) {
    if (isUnmounted) {
      return
    }

    // Если API недоступен — показываем локальные данные, как раньше.
    console.error('Не удалось загрузить новости:', error)
    newsList.value = localNews()
    newsSource.value = 'local'
  } finally {
    if (!isUnmounted) {
      loading.value = false
    }
  }
})

const categories = computed(() => {
  const values = [
    ...new Set(newsList.value.map(item => item.category).filter(Boolean))
  ]

  return ['Все', ...values]
})

const filteredNews = computed(() => {
  return newsList.value
    .filter(item => {
      if (selectedCategory.value === 'Все') {
        return true
      }

      return item.category === selectedCategory.value
    })
    .sort((a, b) => {
      return new Date(b.date) - new Date(a.date)
    })
})

/*
 * Высота карточки. Ширина у всех одинаковая — одна колонка сетки, а
 * высоту задаёт пропорция медиа: «large» — высокие, «horizontal» —
 * приземистые, «normal» — средние. Ритм повторяется по массиву, чтобы
 * лента выглядела несимметричной, но не «рваной».
 */
const CARD_SIZE_PATTERN = [
  'large',
  'normal',
  'horizontal',
  'normal',
  'large',
  'horizontal',
  'normal'
]

function cardSize(index) {
  return CARD_SIZE_PATTERN[index % CARD_SIZE_PATTERN.length]
}

/*
 * Плиточная укладка.
 *
 * Карточки не выравниваются по рядам: сетка растёт строкой-единицей
 * (8 px), а каждой карточке считаем, сколько таких строк она занимает
 * по своей высоте. Тогда короткая карточка не оставляет под собой
 * пустоту до следующего ряда, а подтягивается к соседям сверху.
 *
 * Высоты карточек стабильны: область медиа задана через aspect-ratio,
 * поэтому подгрузка картинок раскладку не сдвигает.
 */
const grid = ref(null)

/* Шаг строки 1 px — остаток от округления почти незаметен. */
const MASONRY_ROW = 1
const MASONRY_GAP = 4

function layoutMasonry() {
  const el = grid.value

  if (!el) {
    return
  }

  const cards = [...el.children]

  /* Сначала измеряем без наших спанов, затем расставляем. */
  cards.forEach(card => {
    card.style.gridRowEnd = 'auto'
  })

  const unit = MASONRY_ROW + MASONRY_GAP
  const heights = cards.map(card => card.getBoundingClientRect().height)

  cards.forEach((card, index) => {
    const span = Math.max(1, Math.ceil((heights[index] + MASONRY_GAP) / unit))

    card.style.gridRowEnd = `span ${span}`
  })
}

let masonryTimer = null

/* Пересчёт откладываем: раскладка идёт после отрисовки и при ресайзе. */
function scheduleMasonry() {
  if (masonryTimer) {
    clearTimeout(masonryTimer)
  }

  masonryTimer = setTimeout(() => {
    masonryTimer = null
    layoutMasonry()
  }, 60)
}

onMounted(() => {
  window.addEventListener('resize', scheduleMasonry)
})

onBeforeUnmount(() => {
  isUnmounted = true

  window.removeEventListener('resize', scheduleMasonry)

  if (masonryTimer) {
    clearTimeout(masonryTimer)
  }
})

watch([filteredNews, loading], async () => {
  await nextTick()

  if (!isUnmounted) {
    scheduleMasonry()
  }
})
</script>

<style scoped>
.news-page {
  min-height: calc(100dvh - var(--albion-header-h, 78px));
  /* Фон заметно темнее светлых карточек — сетка читается как сетка */
  background: #d3dbe0;
}

.news-container {
  max-width: 1500px;
  margin: 0 auto;
  /* Боковые и нижний отступы плавно растут вместе с окном (clamp) — без
     резких скачков на границах брейкпоинтов. Верхний отступ переехал в
     .news-sticky, чтобы фон зафиксированного блока накрывал ленту. */
  padding: 0 clamp(15px, 2.8vw, 42px) clamp(45px, 5vw, 70px);
}

/*
 * Название и фильтры «прилипают» под шапкой сайта: лента новостей
 * прокручивается под ними. Непрозрачный фон обязателен — иначе карточки
 * будут видны сквозь зафиксированный блок.
 */
.news-sticky {
  position: sticky;
  top: var(--albion-header-h, 78px);
  z-index: 20;
  padding-top: clamp(25px, 2.8vw, 42px);
  background: #d3dbe0;
}

/* Отступ от фильтров до первой карточки. */
.news-body {
  padding-top: clamp(16px, 1.5vw, 22px);
}

/* Плашка «показаны локальные данные» (API недоступен). */
.news-source-note {
  margin-top: 12px;
  padding: 9px 14px;

  border: 1px solid #e6c77a;
  border-radius: 10px;
  background: #fff8e6;

  color: #8a5a00;

  font-size: 13px;
  line-height: 1.4;
}

/* Визуал как у закладок страницы «Информация». */
.news-tabs {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: center;
  gap: 6px 26px;
  /* Без нижнего отступа: граница фильтров — низ зафиксированного блока,
     под ним лента уходит при прокрутке. Отступ до карточек даёт
     .news-body. */
  padding-bottom: 0;
  border-bottom: 1px solid #dfe4e7;
}

.news-tab {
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

.news-tab::after {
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

.news-tab:hover {
  color: #17212b;
}

.news-tab.is-active {
  color: var(--albion-accent, #e31e24);
}

.news-tab.is-active::after {
  transform: scaleX(1);
}

.news-grid {
  display: grid;
  /* Четыре карточки в ряд; на меньших ширинах число колонок уменьшается. */
  grid-template-columns: repeat(4, minmax(0, 1fr));

  /*
   * Строка-единица для плиточной укладки. Значения должны совпадать
   * с MASONRY_ROW / MASONRY_GAP в скрипте (layoutMasonry).
   */
  grid-auto-rows: 1px;

  /* Плотная сетка: карточки почти вплотную, разделяет их фон */
  gap: 4px;

  align-items: start;
}

.news-loading {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 300px;
}

.news-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 300px;
  color: #65727b;
}

.news-empty strong {
  color: #17212b;
  font-size: 20px;
}

.news-empty span {
  margin-top: 6px;
  font-size: 12px;
}

/*
 * Число карточек в ряду уменьшается вместе с окном, чтобы карточки не
 * становились слишком узкими. Размер самих карточек при этом не
 * масштабируется — меняется только количество колонок.
 */
@media (max-width: 1100px) {
  .news-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 820px) {
  .news-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 650px) {
  .news-tabs {
    overflow-x: auto;
    flex-wrap: nowrap;
    justify-content: flex-start;
  }

  .news-tab {
    flex: 0 0 auto;
  }
}

@media (max-width: 540px) {
  .news-grid {
    grid-template-columns: 1fr;
  }
}
</style>

<style>
/*
 * Пока открыта страница новостей, системный скроллбар окна прячем: лента
 * прокручивается под зафиксированными заголовком и фильтрами, а «поле
 * прокрутки» остаётся невидимым. Правила глобальные (вне scoped), потому
 * что прокручивается сам документ, а не внутренний контейнер.
 */
html:has(.news-page),
body:has(.news-page) {
  scrollbar-width: none; /* Firefox */
  -ms-overflow-style: none; /* старый Edge / IE */
}

html:has(.news-page)::-webkit-scrollbar,
body:has(.news-page)::-webkit-scrollbar {
  display: none; /* Chrome / Safari */
}
</style>
