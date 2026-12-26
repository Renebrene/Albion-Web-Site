<template>
  <footer class="site-footer">
    <div class="footer-main">
      <nav class="footer-links" aria-label="Подвал сайта">
        <a
          v-for="item in footerItems"
          :key="item.key"
          :href="safeCmsUrl(item.url) || undefined"
          :aria-disabled="!safeCmsUrl(item.url)"
          :tabindex="safeCmsUrl(item.url) ? 0 : -1"
          class="footer-link"
        >
          {{ item.label }}
        </a>
        <RouterLink
          :to="{ path: '/', query: { slide: 'form' } }"
          class="footer-link"
          @click="requestHomeSlide('form')"
        >
          Форма обратной связи
        </RouterLink>
      </nav>

      <div class="footer-right">
        <div class="footer-address"
          >г. Ростов-на-Дону, ул. Социалистическая, д.73</div
        >

        <div class="footer-socials" aria-label="Социальные сети">
          <a
            href="https://vk.ru/albion_su"
            target="_blank"
            rel="noopener noreferrer"
            class="footer-social footer-social--vk"
            title="ВКонтакте"
            aria-label="VK — ВКонтакте"
          >
            <svg
              viewBox="0 0 24 24"
              width="18"
              height="18"
              fill="currentColor"
              aria-hidden="true"
            >
              <path
                d="M13.15 18.07c-5.36 0-8.42-3.68-8.55-9.8h2.69c.09 4.49 2.07 6.39 3.64 6.78V8.27h2.53v3.87c1.55-.17 3.18-1.93 3.73-3.87h2.53a7.75 7.75 0 0 1-3.56 4.66 8.05 8.05 0 0 1 4.16 5.14h-2.79c-.6-1.87-2.1-3.32-4.07-3.52v3.52h-.31Z"
              />
            </svg>
          </a>
          <a
            href="https://ok.ru/albionsu"
            target="_blank"
            rel="noopener noreferrer"
            class="footer-social footer-social--ok"
            title="Одноклассники"
            aria-label="OK — Одноклассники"
          >
            <svg
              viewBox="0 0 24 24"
              width="18"
              height="18"
              fill="currentColor"
              aria-hidden="true"
            >
              <path
                d="M12 2a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9Zm0 2.2a2.3 2.3 0 1 1 0 4.6 2.3 2.3 0 0 1 0-4.6Zm5.2 7.53a6.84 6.84 0 0 1-3.52 1.48l3.34 3.34a1.1 1.1 0 0 1-1.56 1.56L12 14.65l-3.46 3.46a1.1 1.1 0 1 1-1.56-1.56l3.34-3.34a6.84 6.84 0 0 1-3.52-1.48 1.1 1.1 0 1 1 1.2-1.84 4.73 4.73 0 0 0 5.99 0 1.1 1.1 0 0 1 1.21 1.84Z"
              />
            </svg>
          </a>
          <a
            href="https://web.max.ru/216596265"
            target="_blank"
            rel="noopener noreferrer"
            class="footer-social footer-social--max"
            title="MAX"
            aria-label="MAX"
          >
            <svg
              viewBox="0 0 24 24"
              width="20"
              height="20"
              fill="currentColor"
              aria-hidden="true"
            >
              <path
                d="M4 7.2c0-.66.54-1.2 1.2-1.2h1.1c.45 0 .86.25 1.07.65L12 15.2l4.63-8.55c.21-.4.62-.65 1.07-.65h1.1c.66 0 1.2.54 1.2 1.2v9.6c0 .66-.54 1.2-1.2 1.2h-.8a1.2 1.2 0 0 1-1.2-1.2v-5.1l-3.52 6.5a1.2 1.2 0 0 1-2.11 0L7.65 11.3v5.5c0 .66-.54 1.2-1.2 1.2h-.8A1.2 1.2 0 0 1 4.4 16.8V7.2H4Z"
              />
            </svg>
          </a>
        </div>

        <div class="footer-brand">
          <span>{{ currentYear }} © АЛЬБИОН</span>
          <div class="footer-a11y" aria-label="Настройки доступности">
            <button
              type="button"
              class="a11y-toggle"
              :aria-expanded="a11yOpen"
              aria-haspopup="dialog"
              aria-label="Версия для слабовидящих"
              title="Версия для слабовидящих"
              @click="a11yOpen = !a11yOpen"
            >
              <svg
                viewBox="0 0 24 24"
                width="20"
                height="20"
                fill="none"
                stroke="currentColor"
                stroke-width="1.8"
                stroke-linecap="round"
                stroke-linejoin="round"
                aria-hidden="true"
              >
                <circle cx="6.5" cy="12" r="3.25" />
                <circle cx="17.5" cy="12" r="3.25" />
                <path d="M2 12s2.5-5 10-5 10 5 10 5" />
                <path d="M9.75 12h4.5" />
              </svg>
            </button>

            <div
              v-if="a11yOpen"
              class="a11y-panel"
              role="dialog"
              aria-label="Настройки доступности"
            >
              <div class="a11y-panel-head">
                <span>Версия для слабовидящих</span>
                <button
                  type="button"
                  class="a11y-close"
                  aria-label="Закрыть"
                  @click="a11yOpen = false"
                  >×</button
                >
              </div>

              <div class="a11y-group">
                <span class="a11y-label">Тема</span>
                <button
                  type="button"
                  class="a11y-btn"
                  :class="{ 'is-active': a11y.theme === 'light' }"
                  @click="setA11y('theme', 'light')"
                  >Светлая</button
                >
                <button
                  type="button"
                  class="a11y-btn"
                  :class="{ 'is-active': a11y.theme === 'dark' }"
                  @click="setA11y('theme', 'dark')"
                  >Тёмная</button
                >
              </div>

              <div class="a11y-group">
                <span class="a11y-label">Размер шрифта</span>
                <button
                  type="button"
                  class="a11y-btn"
                  :class="{ 'is-active': a11y.fontSize === 'normal' }"
                  @click="setA11y('fontSize', 'normal')"
                  >A</button
                >
                <button
                  type="button"
                  class="a11y-btn a11y-btn--lg"
                  :class="{ 'is-active': a11y.fontSize === 'large' }"
                  @click="setA11y('fontSize', 'large')"
                  >A+</button
                >
                <button
                  type="button"
                  class="a11y-btn a11y-btn--xl"
                  :class="{ 'is-active': a11y.fontSize === 'xlarge' }"
                  @click="setA11y('fontSize', 'xlarge')"
                  >A++</button
                >
              </div>

              <div class="a11y-group">
                <span class="a11y-label">Контраст</span>
                <button
                  type="button"
                  class="a11y-btn"
                  :class="{ 'is-active': a11y.contrast === 'normal' }"
                  @click="setA11y('contrast', 'normal')"
                  >Обычный</button
                >
                <button
                  type="button"
                  class="a11y-btn"
                  :class="{ 'is-active': a11y.contrast === 'high' }"
                  @click="setA11y('contrast', 'high')"
                  >Высокий</button
                >
              </div>

              <div class="a11y-group a11y-group--stack">
                <button
                  type="button"
                  class="a11y-btn"
                  :class="{ 'is-active': a11y.underlineLinks }"
                  @click="toggleA11y('underlineLinks')"
                  >Подчёркивать ссылки</button
                >
                <button
                  type="button"
                  class="a11y-btn"
                  :class="{ 'is-active': a11y.reduceMotion }"
                  @click="toggleA11y('reduceMotion')"
                  >Без анимаций</button
                >
                <button
                  type="button"
                  class="a11y-btn"
                  :class="{ 'is-active': a11y.tts }"
                  @click="toggleA11y('tts')"
                  >Озвучивание при клике</button
                >
              </div>

              <button
                type="button"
                class="a11y-btn a11y-btn--reset"
                @click="resetA11y()"
                >Сбросить настройки</button
              >
            </div>
          </div>
        </div>
      </div>
    </div>
  </footer>

  <script setup>
    import { nextTick, onMounted, ref, watch } from 'vue'
    import { safeCmsUrl } from '../../utils/safeCmsUrl'
    import { requestHomeSlide } from '../../utils/homeSlideNavigation'
    import { useAccessibility } from '../../composables/useAccessibility'

    const { a11y, setA11y, toggleA11y, resetA11y } = useAccessibility()
    const a11yOpen = ref(false)

    watch(a11yOpen, async () => {
      await nextTick()
      window.dispatchEvent(new Event('resize'))
    })

    /* Текущий год — вместо жёстко прошитого значения. */
    const currentYear = new Date().getFullYear()

    const DEFAULT_FOOTER = [
      { key: 'privacy', label: 'Политика конфиденциальности', url: '#' },
      { key: 'sitemap', label: 'Карта сайта', url: '/sitemap.xml' },
      { key: 'legal', label: 'Юридическая информация', url: '#' }
    ]

    const footerItems = ref(DEFAULT_FOOTER)

    onMounted(async () => {
      try {
        const response = await fetch('/api/site-menu')
        const data = await response.json()

        if (data?.footer?.length) {
          footerItems.value = data.footer
        }
      } catch (exc) {
        /* остаёмся на значениях по умолчанию */
      }
    })
  </script>

  <style scoped>
    .site-footer {
      position: fixed;
      left: 0;
      right: 0;
      bottom: 0;
      z-index: 40;
      padding: 10px 24px;
      background: #17212b;
      color: rgba(255, 255, 255, 0.7);
    }

    .footer-main {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px 18px;
      min-width: 0;
    }

    .footer-address {
      color: rgba(255, 255, 255, 0.72);
      font-size: 12px;
      font-weight: 600;
      line-height: 1.3;
      white-space: nowrap;
    }

    .footer-links {
      display: flex;
      align-items: center;
      flex-wrap: wrap;
      gap: 6px 18px;
      min-width: 0;
    }

    .footer-link {
      color: rgba(255, 255, 255, 0.7);
      font-size: 12px;
      text-decoration: none;
      transition: color 0.15s ease;
      white-space: nowrap;
    }

    .footer-link:hover {
      color: #fff;
    }

    .footer-right {
      display: flex;
      align-items: center;
      gap: 14px;
      margin-left: auto;
      min-width: 0;
      flex-wrap: wrap;
      justify-content: flex-end;
    }

    .footer-brand {
      display: inline-flex;
      align-items: center;
      gap: 10px;
      white-space: nowrap;
      font-size: 12px;
    }

    .footer-a11y {
      position: relative;
      display: flex;
      align-items: center;
    }
    .a11y-toggle {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 38px;
      height: 32px;
      padding: 0;
      border: 1px solid rgba(255, 255, 255, 0.24);
      border-radius: 8px;
      background: transparent;
      color: rgba(255, 255, 255, 0.9);
      cursor: pointer;
    }
    .a11y-toggle:hover {
      background: rgba(255, 255, 255, 0.1);
      color: #fff;
    }
    .a11y-panel {
      position: absolute;
      right: 0;
      bottom: calc(100% + 10px);
      z-index: 60;
      width: min(420px, calc(100vw - 32px));
      padding: 14px;
      border: 1px solid rgba(255, 255, 255, 0.14);
      border-radius: 12px;
      background: #1d2933;
      color: #fff;
      box-shadow: 0 14px 36px rgba(0, 0, 0, 0.32);
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    .a11y-panel-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      font-size: 14px;
      font-weight: 800;
    }
    .a11y-close {
      width: 28px;
      height: 28px;
      border: 0;
      border-radius: 6px;
      background: rgba(255, 255, 255, 0.08);
      color: #fff;
      font-size: 20px;
      line-height: 1;
      cursor: pointer;
    }
    .a11y-group {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
    }
    .a11y-group--stack {
      align-items: flex-start;
    }
    .a11y-label {
      width: 100%;
      color: rgba(255, 255, 255, 0.65);
      font-size: 11px;
      font-weight: 700;
    }
    .a11y-btn {
      min-height: 32px;
      padding: 0 10px;
      border: 1px solid rgba(255, 255, 255, 0.22);
      border-radius: 6px;
      background: transparent;
      color: #fff;
      font-size: 12px;
      font-weight: 700;
      cursor: pointer;
    }
    .a11y-btn:hover {
      background: rgba(255, 255, 255, 0.1);
    }
    .a11y-btn.is-active {
      background: var(--albion-accent);
      border-color: var(--albion-accent);
      color: #fff;
    }
    .a11y-btn--lg {
      font-size: 15px;
    }
    .a11y-btn--xl {
      font-size: 18px;
    }
    .a11y-btn--reset {
      align-self: flex-start;
    }

    .footer-socials {
      display: flex;
      align-items: center;
      gap: 8px;
    }

    .footer-social {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 30px;
      height: 30px;
      color: #fff;
      text-decoration: none;
      transition:
        transform 0.15s ease,
        opacity 0.15s ease;
    }
    .footer-social:hover {
      transform: translateY(-1px);
      opacity: 0.9;
    }
    .footer-social--vk {
      color: #4c9dff;
    }
    .footer-social--ok {
      color: #ff9f3a;
    }
    .footer-social--max {
      color: #a89bff;
    }

    @media (max-width: 1100px) {
      .footer-main {
        flex-wrap: wrap;
      }
    }
  </style>
</template>
