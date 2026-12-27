<template>
  <header class="header">
    <!-- ЧАСЫ / ПРАЗДНИЧНАЯ АТРИБУТИКА -->
    <HolidayClock class="header-clock" />

    <!-- ЛОГОТИП -->
    <RouterLink to="/" class="brand" aria-label="Albion — главная страница">
      <span class="brand-logo">
        <img src="/logo.png" alt="Albion" class="logo" />
      </span>
    </RouterLink>

    <!-- НАВИГАЦИЯ (из CMS, фолбэк на дефолт) -->
    <nav class="header-nav">
      <template v-for="item in navItems" :key="item.key">
        <a v-if="isExternalCmsUrl(item.safeUrl)" :href="item.safeUrl">
          <span class="nav-label">{{ formatNavLabel(item.label) }}</span>
        </a>
        <RouterLink v-else :to="item.safeUrl">
          <span class="nav-label">{{ formatNavLabel(item.label) }}</span>
        </RouterLink>
      </template>

      <!-- ПОРТФЕЛЬ — после закладки «Контакты» -->
      <q-btn
        flat
        dense
        class="header-portfolio"
        :class="{ 'is-active': count > 0 }"
        aria-label="Портфель"
        :aria-expanded="portfolioOpen"
      >
        <span class="nav-portfolio-icon" aria-hidden="true">
          <svg
            viewBox="0 0 24 24"
            width="18"
            height="18"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
            stroke-linejoin="round"
          >
            <rect x="2" y="7" width="20" height="14" rx="2" />
            <path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
          </svg>
        </span>

        <span v-if="count" class="nav-portfolio-badge">{{ count }}</span>

        <q-tooltip anchor="bottom middle" self="top middle" :offset="[0, 8]">
          Портфель
        </q-tooltip>

        <q-menu
          v-model="portfolioOpen"
          class="portfolio-menu"
          anchor="bottom end"
          self="top end"
          :offset="[0, 12]"
        >
          <PortfolioPanel
            variant="dropdown"
            @navigate="portfolioOpen = false"
          />
        </q-menu>
      </q-btn>
    </nav>

    <!-- ПРАВАЯ ЧАСТЬ: телефон, почта; адрес — под ними -->
    <div class="header-side">
      <div class="header-side-top">
        <!-- ТЕЛЕФОН -->
        <a href="tel:+78633203020" class="phone">
          <span class="phone-icon">
            <svg
              viewBox="0 0 24 24"
              width="15"
              height="15"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <path
                d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.127.96.361 1.903.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.907.339 1.85.573 2.81.7A2 2 0 0 1 22 16.92z"
              />
            </svg>
          </span>

          <span> 8 (863) 320-30-20 </span>
        </a>

        <!-- ПОЧТА — после телефона -->
        <div class="emails header-emails">
          <a href="mailto:reclama@albion.su">reclama@albion.su</a>
          <a href="mailto:albion3@albion.su">albion3@albion.su</a>
        </div>

        <!--
      АВТОРИЗАЦИЯ. Пока личный кабинет скрыт (ACCOUNT_UI_ENABLED = false),
      значок пользователя не показываем — портфель доступен отдельной
      пиктограммой в шапке. При включении флага значок возвращается.
    -->
        <q-btn
          v-if="ACCOUNT_UI_ENABLED"
          flat
          round
          dense
          class="auth-button"
          aria-label="Авторизация"
        >
          <q-icon name="person_outline" size="22px" />

          <q-menu
            class="auth-menu"
            anchor="bottom right"
            self="top right"
            :offset="[4, 8]"
          >
            <q-list dense class="auth-list">
              <q-item
                v-if="ACCOUNT_UI_ENABLED && account"
                class="auth-item auth-item-user"
              >
                <q-item-section>
                  <div class="auth-user-name">{{ account.login }}</div>
                  <div class="auth-user-role">
                    {{ roleLabel }}
                  </div>
                </q-item-section>
              </q-item>

              <q-separator v-if="ACCOUNT_UI_ENABLED && account" />

              <!--
            Вход в админку убран с публичной части: администратор заходит
            напрямую на /administration.
            Личный кабинет скрыт флагом ACCOUNT_UI_ENABLED — портфель живёт
            в рамках сессии (см. config/features.js).
          -->

              <q-item
                v-if="ACCOUNT_UI_ENABLED && !account"
                clickable
                v-close-popup
                class="auth-item"
                to="/account"
              >
                <q-item-section>ВОЙТИ</q-item-section>
              </q-item>

              <q-item
                v-if="ACCOUNT_UI_ENABLED && !account"
                clickable
                v-close-popup
                class="auth-item"
                to="/account?tab=register"
              >
                <q-item-section>РЕГИСТРАЦИЯ</q-item-section>
              </q-item>

              <q-item
                clickable
                v-close-popup
                class="auth-item"
                :to="ACCOUNT_UI_ENABLED ? '/account' : '/portfolio'"
              >
                <q-item-section>ПОРТФЕЛЬ</q-item-section>
              </q-item>

              <q-item
                v-if="ACCOUNT_UI_ENABLED && account"
                clickable
                v-close-popup
                class="auth-item auth-item-exit"
                @click="handleLogout"
              >
                <q-item-section>ВЫХОД</q-item-section>
              </q-item>
            </q-list>
          </q-menu>
        </q-btn>
      </div>
    </div>

    <!-- БУРГЕР (только мобильная версия) -->
    <button
      type="button"
      class="burger"
      :class="{ 'is-open': mobileOpen }"
      aria-label="Меню"
      :aria-expanded="mobileOpen"
      @click="mobileOpen = !mobileOpen"
    >
      <span></span>
      <span></span>
      <span></span>
    </button>

    <!-- ВЫПАДАЮЩЕЕ МЕНЮ (мобильная версия) -->
    <Transition name="mobile-menu">
      <div v-if="mobileOpen" class="mobile-panel">
        <nav class="mobile-nav">
          <template v-for="item in navItems" :key="item.key">
            <a
              v-if="isExternalCmsUrl(item.safeUrl)"
              :href="item.safeUrl"
              class="mobile-nav-link"
              >{{ item.label }}</a
            >
            <RouterLink v-else :to="item.safeUrl" class="mobile-nav-link">
              {{ item.label }}
            </RouterLink>
          </template>

          <!-- ПОРТФЕЛЬ — последний пункт, раскрывает панель на месте -->
          <button
            type="button"
            class="mobile-nav-link mobile-portfolio-toggle"
            :class="{ 'is-open': mobilePortfolioOpen }"
            :aria-expanded="mobilePortfolioOpen"
            @click="mobilePortfolioOpen = !mobilePortfolioOpen"
          >
            <span>ПОРТФЕЛЬ</span>

            <span v-if="count" class="mobile-portfolio-badge">
              {{ count }}
            </span>
          </button>

          <div v-if="mobilePortfolioOpen" class="mobile-portfolio-panel">
            <PortfolioPanel variant="dropdown" @navigate="closeMobileMenu" />
          </div>
        </nav>

        <div class="mobile-contacts">
          <a href="tel:+78633203020" class="mobile-contact-link">
            8 (863) 320-30-20
          </a>

          <a href="mailto:reclama@albion.su" class="mobile-contact-link">
            reclama@albion.su
          </a>

          <a href="mailto:albion3@albion.su" class="mobile-contact-link">
            albion3@albion.su
          </a>
        </div>

        <!--
          Подвал на мобильном скрыт: его ссылки живу́т здесь, в бургере.
          Дубли навигации и ссылки-заглушки (#) не показываем.
        -->
        <nav
          v-if="mobileFooterItems.length"
          class="mobile-footer-links"
          aria-label="Дополнительно"
        >
          <template v-for="item in mobileFooterItems" :key="item.key">
            <a
              v-if="isExternalCmsUrl(item.href)"
              :href="item.href"
              class="mobile-footer-link"
              target="_blank"
              rel="noopener"
              >{{ item.label }}</a
            >
            <RouterLink
              v-else
              :to="item.href"
              class="mobile-footer-link"
              @click="item.key === 'feedback' && requestHomeSlide('form')"
            >
              {{ item.label }}
            </RouterLink>
          </template>

          <div class="mobile-footer-brand">{{ currentYear }} © АЛЬБИОН</div>
        </nav>
      </div>
    </Transition>
    <div
      v-if="portfolioToast"
      class="portfolio-toast"
      role="status"
      aria-live="polite"
      :style="{
        top: portfolioToastAnchor.top + 'px',
        left: portfolioToastAnchor.left + 'px'
      }"
    >
      {{ portfolioToast }}
    </div>
  </header>

  <!--
    Плавающая полупрозрачная пиктограмма чата в правом нижнем углу.
    Окно чата то же, что раньше открывалось из шапки (общие чаты с /chat).
  -->
  <q-btn
    round
    unelevated
    class="smart-chat chat-fab"
    aria-label="Чат"
    :aria-expanded="chatOpen"
  >
    <span class="chat-icon" aria-hidden="true">✦</span>
    <q-tooltip anchor="center left" self="center right" :offset="[10, 0]">
      Спроси помощника
    </q-tooltip>

    <q-menu
      v-model="chatOpen"
      class="smart-chat-menu"
      anchor="top end"
      self="bottom end"
      :offset="[0, 12]"
    >
      <div class="smart-chat-panel">
        <div class="smart-chat-head">
          <span class="smart-chat-avatar" aria-hidden="true">✦</span>

          <div class="smart-chat-id">
            <span class="smart-chat-head-title">Чат</span>
            <span class="smart-chat-status">
              <i aria-hidden="true"></i>
              Онлайн · подбор по каталогу
            </span>
          </div>

          <div class="smart-chat-head-actions">
            <ChatSaveButton compact class="smart-chat-save" />
            <q-btn
              flat
              dense
              no-caps
              class="smart-chat-open"
              label="Открыть на странице"
              to="/chat"
              @click="chatOpen = false"
            />
            <q-btn
              flat
              dense
              round
              class="smart-chat-close"
              icon="close"
              aria-label="Закрыть чат"
              @click="chatOpen = false"
            />
          </div>
        </div>

        <div class="smart-chat-body">
          <SmartChatPanel
            v-for="chat in chats"
            :key="chat.key"
            variant="compact"
            :chat-key="chat.key"
            :chat-number="chat.number"
            :initial-draft="chat.draft"
            :page-link="false"
            @close="chatOpen = false"
          />

          <!-- После очистки чатов список пуст — даём создать новый. -->
          <div v-if="!chats.length" class="smart-chat-empty">
            <span>Чаты очищены. История осталась в журнале.</span>
            <q-btn
              flat
              dense
              no-caps
              color="primary"
              label="Новый чат"
              @click="addChat()"
            />
          </div>
        </div>
      </div>
    </q-menu>
  </q-btn>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import PortfolioPanel from '../portfolio/PortfolioPanel.vue'
import ChatSaveButton from '../chat/ChatSaveButton.vue'
import HolidayClock from './HolidayClock.vue'
import SmartChatPanel from '../chat/SmartChatPanel.vue'
import { ACCOUNT_UI_ENABLED } from '../../config/features'
import { useAccount } from '../../composables/useAccount'
import { useChatWorkspace } from '../../composables/useChatWorkspace'
import { usePortfolio } from '../../composables/usePortfolio'
import { safeCmsUrl } from '../../utils/safeCmsUrl'
import { requestHomeSlide } from '../../utils/homeSlideNavigation'
import { usePortfolioToast } from '../../composables/usePortfolioToast'

const route = useRoute()
const router = useRouter()

/* Состояние личного кабинета: вход/выход прямо из шапки */
const { account, isAuthenticated, logout, loadMe } = useAccount()

/* Чаты общие с большим окном: в маленьком окне показываем тот же список. */
const { chats, addChat, openWorkspace } = useChatWorkspace()

/* Портфель: счётчик для бейджа и синхронизация с ЛК */
const { count, mergeFromAccount, clear: clearPortfolio } = usePortfolio()
const { portfolioToast, portfolioToastAnchor } = usePortfolioToast()

/* Подпись роли в меню аккаунта. */
const roleLabel = computed(() => {
  const role = account.value?.role

  if (role === 'admin') return 'Администратор'
  if (role === 'manager') return 'Менеджер'

  return 'Клиент'
})

/* Пункт «Админка» показываем только администраторам. */
const isAdmin = computed(() => account.value?.role === 'admin')

async function handleLogout() {
  await logout()
  /* Не переносим портфель прошлого пользователя в следующий аккаунт. */
  clearPortfolio()
  router.push('/account')
}

const DEFAULT_MENU = [
  { key: 'home', label: 'ГЛАВНАЯ', url: '/' },
  { key: 'vozmozhnosti', label: 'КАРТА', url: '/vozmozhnosti' },
  { key: 'napravleniya', label: 'ДЕЯТЕЛЬНОСТЬ', url: '/napravleniya' },
  { key: 'novosti', label: 'НОВОСТИ', url: '/novosti' },
  { key: 'informaciya', label: 'ИНФОРМАЦИЯ', url: '/informaciya' },
  { key: 'kontakty', label: 'КОНТАКТЫ', url: '/kontakty' }
]

const menuItems = ref(DEFAULT_MENU)

/*
 * Пункт «Портфель» мы рисуем сами и всегда ставим последним, после
 * «Контактов». Любую ссылку из CMS, ведущую на /portfolio, отбрасываем,
 * чтобы не было дубля.
 */
function isPortfolioUrl(url) {
  return String(url || '').replace(/\/+$/, '') === '/portfolio'
}

/* Пункт «О компании» убран из верхнего меню; фильтруем и старые данные CMS. */
function isHiddenNavItem(item) {
  const key = String(item?.key || '')
    .trim()
    .toLowerCase()
  const url = String(item?.url || '')
    .trim()
    .replace(/\/+$/, '')

  return key === 'o-kompanii' || url === '/o-kompanii'
}

/*
 * Пункты меню в две строки: первое слово — на первой строке, остальные —
 * на второй («Интерактивная карта» → «Интерактивная» / «карта»).
 */
function formatNavLabel(label) {
  const text = String(label || '').trim()
  const parts = text.split(/\s+/)

  if (parts.length < 2) {
    return text
  }

  return `${parts[0]}\n${parts.slice(1).join(' ')}`
}

const navItems = computed(() =>
  menuItems.value
    .filter(item => !isHiddenNavItem(item))
    .map(item => ({ ...item, safeUrl: safeCmsUrl(item.url) }))
    .filter(item => item.safeUrl && !isPortfolioUrl(item.safeUrl))
)

/*
 * Ссылки подвала на мобильном переезжают в бургер. Дубли навигации и
 * ссылки-заглушки («#» — «раздел в разработке») в бургер не попадают.
 */
const DEFAULT_FOOTER = [
  { key: 'privacy', label: 'Политика конфиденциальности', url: '#' },
  { key: 'tech-requirements', label: 'Технические требования', url: '#' },
  { key: 'sitemap', label: 'Карта сайта', url: '#' },
  { key: 'legal', label: 'Юридическая информация', url: '#' }
]

const footerItems = ref(DEFAULT_FOOTER)

const currentYear = new Date().getFullYear()

function normalizeUrl(url) {
  return String(url || '').replace(/\/+$/, '')
}

const mobileFooterItems = computed(() => {
  const navUrls = new Set(
    navItems.value.map(item => normalizeUrl(item.safeUrl))
  )

  const items = footerItems.value
    .map(item => ({ ...item, href: safeCmsUrl(item.url) }))
    .filter(item => item.href && item.href !== '#')
    .filter(item => !navUrls.has(normalizeUrl(item.href)))

  if (!items.some(item => item.key === 'feedback')) {
    items.push({
      key: 'feedback',
      label: 'Форма обратной связи',
      href: '/?slide=form'
    })
  }

  return items
})

function isExternalCmsUrl(url) {
  return /^(https?:|mailto:|tel:)/i.test(String(url || ''))
}

/* Выпадающая панель портфеля в шапке (десктоп/планшет) */
const portfolioOpen = ref(false)

/* Окно «Умного чата» (выпадает вниз, как портфель). */
const chatOpen = ref(false)

/* При открытии окна поднимаем чаты и создаём первый, если их ещё нет. */
watch(chatOpen, open => {
  if (open) openWorkspace()
})

/* Мобильное выпадающее меню */
const mobileOpen = ref(false)

/* Секция портфеля внутри мобильного меню */
const mobilePortfolioOpen = ref(false)

/* Закрываем меню при переходе по ссылке */
watch(
  () => route.path,
  () => {
    mobileOpen.value = false
    mobilePortfolioOpen.value = false
  }
)

/*
 * Единственная точка синхронизации портфеля с ЛК: шапка смонтирована
 * всегда, поэтому именно здесь ловим появление авторизации и объединяем
 * локальный и серверный портфели.
 */
watch(
  isAuthenticated,
  value => {
    if (value) {
      mergeFromAccount()
    }
  },
  { immediate: true }
)

/* Закрыть мобильное меню (после действия в панели) */
function closeMobileMenu() {
  mobileOpen.value = false
  mobilePortfolioOpen.value = false
}

onMounted(async () => {
  try {
    const response = await fetch('/api/site-menu')
    const data = await response.json()

    if (data?.main?.length) {
      menuItems.value = data.main
    }

    if (data?.footer?.length) {
      footerItems.value = data.footer
    }
  } catch (exc) {
    /* остаёмся на значениях по умолчанию */
  }

  /*
   * Данные кабинета подтягиваем только когда интерфейс входа включён:
   * при ACCOUNT_UI_ENABLED = false это лишний запрос без сессии.
   */
  if (ACCOUNT_UI_ENABLED) {
    await loadMe()
  }
})
</script>

<style scoped>
.header {
  /* Высота минимальная, а не фиксированная: при нехватке ширины
     навигация переносится на следующую строку, а не наезжает на телефон. */
  min-height: 84px;
  height: auto;

  display: flex;
  align-items: center;

  gap: 18px;

  padding: 10px 24px;

  background: #fff;

  border-bottom: 1px solid #e5e9ec;

  /* Шапка не уходит при прокрутке страницы */
  position: sticky;
  top: 0;
  z-index: 1000;

  /* Переносим целые пункты, а не текст внутри них */
  white-space: normal;
}

/* Элементы, которые должны оставаться одной строкой */
.address,
.emails,
.phone,
.socials,
.smart-chat {
  white-space: nowrap;
}

/* ---------------------------------------------------------
   LOGO
--------------------------------------------------------- */

.brand {
  flex: 0 0 auto;

  display: flex;
  align-items: center;

  text-decoration: none;
}

.brand-logo {
  position: relative;

  display: inline-flex;
  align-items: center;
}

.logo {
  display: block;

  width: auto;
  height: 64px;

  max-width: 220px;

  object-fit: contain;
}

/* ---------------------------------------------------------
   CONTACT
--------------------------------------------------------- */

.header-contact {
  flex: 0 0 auto;

  display: flex;
  flex-direction: column;
  justify-content: center;

  gap: 0;

  min-width: 200px;
}

.address {
  color: #5b6873;

  font-size: 18px;
  font-weight: 700;

  line-height: 1.2;
  letter-spacing: 0.01em;
}

.emails {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 4px;

  font-size: 15px;
  line-height: 1.3;
}

.emails a {
  color: #5b6873;

  font-size: 15px;
  font-weight: 700;

  line-height: 1.3;
  text-decoration: none;
}

.header-emails {
  flex: 0 0 auto;
  min-width: 0;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  text-align: right;
}

.header-emails a {
  display: block;
  color: #5b6873;
  font-size: 13px;
  font-weight: 700;
  line-height: 1.25;
  text-decoration: none;
  white-space: nowrap;
  text-align: right;
}

.header-emails a:hover {
  color: var(--albion-accent);
}

.emails a:hover {
  color: var(--albion-accent);
}

/* ---------------------------------------------------------
   NAVIGATION
--------------------------------------------------------- */

.header-nav {
  flex: 1 1 auto;

  display: flex;
  align-items: center;
  justify-content: center;
  flex-wrap: wrap;

  /* Нижний отступ ряда вмещает подчёркивание активного пункта */
  gap: 10px 18px;

  min-width: 0;
}

.header-nav a {
  position: relative;

  color: #17212b;

  font-size: 17px;
  font-weight: 800;

  letter-spacing: 0.2px;
  line-height: 1.16;

  text-decoration: none;

  transition:
    color 0.15s ease,
    transform 0.15s ease;
}

.nav-label {
  display: block;

  white-space: pre-line;
  line-height: 1.16;
  text-align: center;
}

.header-nav a:hover {
  color: var(--albion-accent);
  transform: translateY(-1px);
}

/* Подсветка — только при точном совпадении маршрута,
   чтобы «Главная страница» (корень /) не была выделена постоянно */
.header-nav a.router-link-exact-active {
  color: var(--albion-accent);
}

.header-nav a.router-link-exact-active::after {
  content: '';

  position: absolute;

  left: 0;
  right: 0;
  bottom: -10px;

  height: 3px;

  border-radius: 2px;

  background: var(--albion-accent);
}

/* ---------------------------------------------------------
   ПРАВАЯ ЧАСТЬ: телефон, соцсети, чат, портфель; адрес ниже
--------------------------------------------------------- */

.header-side {
  flex: 0 0 auto;

  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 5px;

  margin-left: auto;
}

.header-side-top {
  display: flex;
  align-items: center;
  gap: 12px;
  width: auto;
}

.header-side .address {
  text-align: right;
}

/* ---------------------------------------------------------
   ПОРТФЕЛЬ (пиктограмма с бейджем и выпадающей панелью)
--------------------------------------------------------- */

.header-portfolio {
  flex: 0 0 auto;

  width: 34px;
  height: 34px;
  min-height: 0;

  padding: 0;

  border-radius: 10px;

  background: #f1f3f4;
  color: #17212b;

  transition:
    background 0.15s ease,
    color 0.15s ease;
}

.header-portfolio:hover,
.header-portfolio.is-active {
  background: var(--albion-accent);
  color: #fff;
}

.header-portfolio .nav-portfolio-badge {
  position: absolute;
  top: -5px;
  right: -5px;
}

/* старые классы nav-portfolio оставлены для совместимости */
/* ---------------------------------------------------------
   СТАРЫЙ ПОРТФЕЛЬ В МЕНЮ
--------------------------------------------------------- */

/* Кнопка выглядит как обычная ссылка навигации */
.header-nav .nav-portfolio {
  min-height: 0;
  height: auto;

  padding: 0;

  color: #17212b;

  font-size: 12px;
  font-weight: 900;

  letter-spacing: 0.25px;
  line-height: 1.2;

  transition:
    color 0.15s ease,
    transform 0.15s ease;
}

.header-nav .nav-portfolio .q-btn__content {
  gap: 6px;
}

.header-nav .nav-portfolio:hover,
.header-nav .nav-portfolio.is-active {
  color: var(--albion-accent);
}

.header-nav .nav-portfolio:hover {
  transform: translateY(-1px);
}

.nav-portfolio-icon {
  display: grid;
  place-items: center;
}

.nav-portfolio-icon svg {
  display: block;
}

.nav-portfolio-badge {
  display: grid;
  place-items: center;

  min-width: 18px;
  height: 18px;

  padding: 0 5px;

  border-radius: 9px;

  background: var(--albion-accent);
  color: #fff;

  font-size: 10px;
  font-weight: 900;

  line-height: 1;
}

/* ---------------------------------------------------------
   PHONE — белый текст и пиктограмма на красной плашке
--------------------------------------------------------- */

.phone {
  flex: 0 0 auto;

  display: flex;
  align-items: center;
  justify-content: center;

  gap: 10px;

  padding: 10px 22px 10px 12px;

  border-radius: 999px;

  background: var(--albion-accent, #e12a1f);
  color: #fff;

  font-size: 22px;
  font-weight: 800;

  letter-spacing: 0.2px;

  text-decoration: none;

  box-shadow: 0 6px 14px rgba(225, 42, 31, 0.22);

  transition:
    background 0.15s ease,
    box-shadow 0.15s ease;
}

.phone:hover {
  background: #c51f16;
  color: #fff;
  box-shadow: 0 8px 18px rgba(225, 42, 31, 0.3);
}

.phone-icon {
  display: grid;
  place-items: center;

  width: 32px;
  height: 32px;

  border-radius: 50%;

  background: rgba(255, 255, 255, 0.18);

  color: #fff;
}

.phone-icon svg {
  display: block;
  width: 18px;
  height: 18px;
}

/* ---------------------------------------------------------
   SOCIAL
--------------------------------------------------------- */

/* ---------------------------------------------------------
   SMART CHAT
--------------------------------------------------------- */

.smart-chat {
  flex: 0 0 auto;

  display: flex;
  align-items: center;

  gap: 7px;

  padding: 9px 11px;

  border: 0;
  border-radius: 9px;

  background: #17212b;

  color: #fff;

  font-family: inherit;
  font-size: 9px;
  font-weight: 900;

  text-decoration: none;

  cursor: pointer;

  transition: 0.15s ease;
}

.smart-chat:hover {
  background: var(--albion-accent);
}

/* Плавающая полупрозрачная пиктограмма чата в правом нижнем углу. */
.chat-fab {
  position: fixed;
  right: clamp(14px, 2vw, 24px);
  bottom: calc(var(--albion-footer-h, 46px) + clamp(14px, 2vw, 24px));
  z-index: 900;

  width: 54px;
  height: 54px;
  min-height: 0;

  padding: 0;

  border-radius: 50%;

  background: rgba(226, 35, 26, 0.42);
  color: #fff;

  opacity: 1;

  backdrop-filter: blur(8px);
  box-shadow: 0 8px 24px rgba(226, 35, 26, 0.24);

  transition:
    opacity 0.15s ease,
    background 0.15s ease,
    transform 0.15s ease;
}

.chat-fab:hover {
  background: rgba(226, 35, 26, 0.72);
  transform: translateY(-2px);
}

.chat-fab .chat-icon {
  font-size: 22px;
  line-height: 1;
}

.chat-icon {
  font-size: 12px;
}

/* Окно «Умного чата» — компактная панель ассистента. */
.smart-chat-panel {
  display: flex;
  flex-direction: column;

  width: min(620px, 94vw);
  height: calc(
    100dvh - var(--albion-header-h, 84px) - var(--albion-footer-h, 46px) -
      clamp(14px, 2vw, 24px) - 78px
  );
  min-height: 0;

  overflow: hidden;

  padding: 0;

  background: #fff;
  color: #17212b;

  border-radius: 16px;
  box-shadow: 0 24px 60px rgba(20, 30, 40, 0.18);
}

.smart-chat-head {
  position: sticky;
  top: 0;
  z-index: 2;

  display: flex;
  align-items: center;
  gap: 11px;

  flex: 0 0 auto;

  padding: 14px 16px;

  border-bottom: 1px solid #e7ebee;
  background: #fff;
}

.smart-chat-avatar {
  display: grid;
  place-items: center;

  flex: 0 0 auto;

  width: 38px;
  height: 38px;

  border-radius: 12px;

  background: linear-gradient(145deg, #17212b, #33414e);
  color: #fff;

  font-size: 17px;

  box-shadow: 0 6px 14px rgba(23, 33, 43, 0.22);
}

.smart-chat-id {
  display: flex;
  flex-direction: column;
  gap: 2px;

  min-width: 0;
}

.smart-chat-head-title {
  color: #17212b;

  font-size: 13.5px;
  font-weight: 900;
  letter-spacing: 0.01em;
}

.smart-chat-status {
  display: flex;
  align-items: center;
  gap: 5px;

  color: #6f7a82;

  font-size: 10.5px;
  font-weight: 700;
}

.smart-chat-status i {
  width: 6px;
  height: 6px;

  border-radius: 50%;

  background: #3fb26d;
  box-shadow: 0 0 0 3px rgba(63, 178, 109, 0.14);
}

.smart-chat-head-actions {
  display: flex;
  align-items: center;
  gap: 2px;

  margin-left: auto;
}

.smart-chat-open {
  color: #3d4a55;

  font-size: 10.5px;
  font-weight: 800;
  letter-spacing: 0;

  text-transform: none;
}

.smart-chat-close {
  color: #75818a;
}

.smart-chat-body {
  display: flex;
  flex: 1 1 auto;

  min-height: 0;

  overflow-y: auto;

  color: #64748b;
  font-size: 14px;
}

@media (max-width: 620px) {
  .smart-chat-panel {
    width: calc(100vw - 20px);
    height: calc(
      100dvh - var(--albion-header-h, 64px) - var(--albion-footer-h, 0px) -
        clamp(14px, 2vw, 24px) - 78px
    );
  }

  .smart-chat-open {
    display: none;
  }
}

/* Пустое состояние маленького окна после очистки чатов. */
.smart-chat-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;

  padding: 32px 12px;

  color: #5f6c76;
  font-size: 13px;
  text-align: center;
}

/* ---------------------------------------------------------
   RESPONSIVE
--------------------------------------------------------- */

@media (max-width: 1450px) {
  .header {
    gap: 12px;
    padding: 8px 16px;
  }

  .logo {
    height: 54px;
  }

  .header-nav {
    gap: 8px 12px;
  }

  .header-nav a {
    font-size: 16px;
  }

  .header-side-top {
    gap: 8px;
  }

  .header-emails a {
    font-size: 11.5px;
  }

  .phone {
    padding: 6px 11px 6px 7px;
    font-size: 13px;
  }

  .phone-icon {
    width: 24px;
    height: 24px;
  }
}

@media (max-width: 1200px) {
  .header-clock {
    display: none;
  }
}

/* ---------------------------------------------------------
   ДВУХРЯДНАЯ ШАПКА (планшет: 901–1200px)
   Ряд 1: логотип, телефон, соцсети, «Умный чат», авторизация
   Ряд 2: навигация в две строки (4 + 4), по центру
--------------------------------------------------------- */

@media (max-width: 1200px) and (min-width: 901px) {
  .header {
    height: auto;

    display: grid;

    grid-template-columns: auto 1fr;

    grid-template-areas:
      'brand side'
      'nav nav';

    align-items: center;

    column-gap: 16px;
    row-gap: 8px;

    padding: 10px 18px;
  }

  .brand {
    grid-area: brand;
  }

  .header-side {
    grid-area: side;
  }

  .header-nav {
    grid-area: nav;

    display: flex;
    flex-wrap: wrap;
    justify-content: center;

    column-gap: 26px;
    row-gap: 8px;
  }

  .header-nav a.router-link-exact-active::after {
    bottom: -5px;
  }
}

/* ---------------------------------------------------------
   МОБИЛЬНАЯ ВЕРСИЯ (≤900px): бургер + выпадающее меню
--------------------------------------------------------- */

@media (max-width: 900px) {
  .header {
    min-height: 64px;
    height: auto;

    display: flex;

    gap: 8px;

    padding: 8px 14px;
  }

  .logo {
    height: 40px;
    max-width: 140px;
  }

  .header-emails {
    display: none;
  }

  /* Основная навигация уезжает в выпадающее меню */
  .header-nav {
    display: none;
  }

  .header-side {
    margin-left: auto;
  }

  .header-side .address {
    display: none;
  }

  .header-side-top {
    gap: 6px;
  }

  .phone {
    padding: 5px 10px 5px 6px;
    font-size: 12px;
  }

  .phone-icon {
    width: 24px;
    height: 24px;
  }

  .chat-fab {
    width: 50px;
    height: 50px;
    padding: 0;
  }

  .header-portfolio {
    width: 32px;
    height: 32px;
  }

  /* ------------- Бургер ------------- */
  .burger {
    flex: 0 0 auto;

    display: flex;
    flex-direction: column;
    justify-content: center;

    gap: 5px;

    width: 40px;
    height: 40px;

    padding: 0 9px;

    border: none;
    border-radius: 9px;

    background: #f1f3f4;

    cursor: pointer;

    transition: background 0.15s ease;
  }

  .burger:hover {
    background: var(--albion-accent);
  }

  .burger span {
    display: block;

    width: 100%;
    height: 2px;

    border-radius: 2px;

    background: #17212b;

    transition:
      transform 0.25s ease,
      opacity 0.2s ease,
      background 0.15s ease;
  }

  .burger:hover span {
    background: #fff;
  }

  /* Крестик в открытом состоянии */
  .burger.is-open span:nth-child(1) {
    transform: translateY(7px) rotate(45deg);
  }

  .burger.is-open span:nth-child(2) {
    opacity: 0;
  }

  .burger.is-open span:nth-child(3) {
    transform: translateY(-7px) rotate(-45deg);
  }

  /* ------------- Выпадающая панель ------------- */
  .mobile-panel {
    position: fixed;
    top: 64px;
    left: 0;
    right: 0;

    z-index: 900;

    display: flex;
    flex-direction: column;

    gap: 16px;

    max-height: calc(100vh - 64px);

    overflow-y: auto;

    padding: 14px 16px 22px;

    background: #fff;

    border-bottom: 1px solid #e5e9ec;

    box-shadow: 0 16px 30px rgba(25, 35, 45, 0.14);
  }

  .mobile-nav {
    display: flex;
    flex-direction: column;
  }

  .mobile-nav-link {
    padding: 14px 6px;

    border-bottom: 1px solid #eef1f3;

    color: #17212b;

    font-size: 14px;
    font-weight: 900;

    letter-spacing: 0.3px;

    text-decoration: none;

    transition: color 0.15s ease;
  }

  .mobile-nav-link:hover,
  .mobile-nav-link.router-link-exact-active {
    color: var(--albion-accent);
  }

  /* Кнопка «Портфель» в мобильном меню */
  .mobile-portfolio-toggle {
    display: flex;
    align-items: center;
    justify-content: space-between;

    width: 100%;

    border: none;
    background: none;

    font-family: inherit;
    text-align: left;

    cursor: pointer;
  }

  .mobile-portfolio-toggle.is-open {
    color: var(--albion-accent);
  }

  .mobile-portfolio-badge {
    display: grid;
    place-items: center;

    min-width: 22px;
    height: 22px;

    padding: 0 7px;

    border-radius: 11px;

    background: var(--albion-accent);
    color: #fff;

    font-size: 11px;
    font-weight: 900;

    line-height: 1;
  }

  /* Панель портфеля внутри мобильного меню */
  .mobile-portfolio-panel {
    padding: 8px 0 4px;
  }

  .mobile-portfolio-panel :deep(.portfolio-panel--dropdown) {
    width: 100%;
    max-height: none;

    padding: 12px;
  }

  /* Компактный блок контактов */
  .mobile-contacts {
    display: flex;
    flex-direction: column;

    gap: 6px;

    padding-top: 2px;
  }

  .mobile-address {
    color: #17212b;

    font-size: 12px;
    font-weight: 700;

    line-height: 1.3;
  }

  .mobile-contact-link {
    color: #5b6873;

    font-size: 13px;
    font-weight: 700;

    text-decoration: none;

    transition: color 0.15s ease;
  }

  .mobile-contact-link:hover {
    color: var(--albion-accent);
  }

  /* Ссылки подвала, переехавшие в бургер */
  .mobile-footer-links {
    display: flex;
    flex-wrap: wrap;

    gap: 10px 18px;

    padding-top: 14px;

    border-top: 1px solid #eef1f3;
  }

  .mobile-footer-link {
    color: #5b6873;

    font-size: 12px;
    font-weight: 700;

    text-decoration: none;

    transition: color 0.15s ease;
  }

  .mobile-footer-link:hover,
  .mobile-footer-link.router-link-exact-active {
    color: var(--albion-accent);
  }

  .mobile-footer-brand {
    flex-basis: 100%;

    color: #8b959e;

    font-size: 11px;
    font-weight: 800;

    letter-spacing: 0.12em;
  }
}

@media (max-width: 600px) {
  .phone span:last-child {
    display: none;
  }

  .phone {
    padding: 5px;
  }

  .smart-chat-label {
    display: none;
  }
}

/* Бургер и выпадающая панель скрыты только на десктопе.
   Не размещать эти правила после мобильного media query: тогда они
   переопределят display:flex у бургера на узком экране. */
@media (min-width: 901px) {
  .burger,
  .mobile-panel {
    display: none;
  }
}

/* Плавное появление выпадающего меню */
.mobile-menu-enter-active,
.mobile-menu-leave-active {
  transition:
    opacity 0.22s ease,
    transform 0.22s ease;
}

.mobile-menu-enter-from,
.mobile-menu-leave-to {
  opacity: 0;
  transform: translateY(-10px);
}

/* Кнопка авторизации (сам элемент в шапке) */
.auth-button {
  flex: 0 0 auto;
  color: #17212b;
}

.auth-button:hover {
  color: var(--albion-accent);
  background: #f1f3f4;
}
</style>

<style>
/* Меню авторизации рендерится в портале — нужны глобальные стили */
.auth-menu {
  border-radius: 12px;
  box-shadow: 0 10px 30px rgba(25, 35, 45, 0.15);
  overflow: hidden;
}

.auth-menu .auth-list {
  min-width: 170px;
}

.auth-menu .auth-item {
  font-size: 12px;
  font-weight: 800;
  letter-spacing: 0.06em;
  color: #17212b;
}

.auth-menu .auth-item:hover {
  background: #f5f6f7;
}

.auth-menu .auth-item-exit {
  color: #c62828;
}

.auth-menu .auth-item-user {
  cursor: default;
}

.auth-menu .auth-item-user:hover {
  background: transparent;
}

.auth-user-name {
  color: #17212b;
  font-size: 13px;
  font-weight: 900;
}

.auth-user-role {
  color: #5b6873;
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}

/* Меню чата: высотой управляет панель, иначе q-menu ограничивает её
   и прокручивает вместе с шапкой. */
.smart-chat-menu {
  max-height: none !important;
  overflow: visible !important;
  border-radius: 16px;
}

/* Меню портфеля рендерится в портале — нужны глобальные стили */
.portfolio-menu {
  border-radius: 14px;
  box-shadow: 0 18px 40px rgba(25, 35, 45, 0.18);
  overflow: hidden;

  /* Снимаем умолчательный max-height q-menu (65vh): высотой управляет
     сама панель портфеля, иначе её нижний блок с кнопками обрезался
     меню, хотя список внутри панели прокручивался. */
  max-height: none;
}

.portfolio-toast {
  position: fixed;
  transform: translateX(-50%);
  z-index: 1400;
  padding: 8px 14px;
  border-radius: 10px;
  background: rgba(23, 33, 43, 0.94);
  color: #fff;
  font-size: 12px;
  font-weight: 700;
  box-shadow: 0 10px 28px rgba(0, 0, 0, 0.22);
  pointer-events: none;
  white-space: nowrap;
}
</style>
