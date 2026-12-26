<template>
  <footer class="site-footer">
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
      <div class="footer-brand">{{ currentYear }} © АЛЬБИОН</div>
    </div>
  </footer>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { safeCmsUrl } from '../../utils/safeCmsUrl'
import { requestHomeSlide } from '../../utils/homeSlideNavigation'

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
  /* Всегда виден: зафиксирован у нижнего края, контент прокручивается
     «мимо» него (высота компенсируется padding-bottom у q-page-container). */
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 40;

  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;

  padding: 14px 24px;

  background: #17212b;

  color: rgba(255, 255, 255, 0.7);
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
  flex-wrap: wrap;
  gap: 6px 22px;
}

.footer-link {
  color: rgba(255, 255, 255, 0.7);

  font-size: 12px;

  text-decoration: none;

  transition: color 0.15s ease;
}

.footer-link:hover {
  color: #fff;
}

.footer-right {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-left: auto;
}

.footer-socials {
  display: flex;
  align-items: center;
  gap: 8px;
}

.footer-social {
  display: grid;
  place-items: center;

  width: 30px;
  height: 30px;

  border-radius: 8px;

  background: rgba(255, 255, 255, 0.1);
  color: rgba(255, 255, 255, 0.85);

  text-decoration: none;

  transition:
    background 0.15s ease,
    color 0.15s ease,
    transform 0.15s ease;
}

.footer-social--vk {
  background: #0077ff;
  color: #fff;
}

.footer-social--ok {
  background: #ee8208;
  color: #fff;
}

.footer-social--max {
  background: linear-gradient(135deg, #6a5cff, #00a3ff);
  color: #fff;
}

.footer-social:hover {
  color: #fff;
  transform: translateY(-1px);
  filter: brightness(1.1);
}

.footer-social svg {
  display: block;
}

.footer-brand {
  color: rgba(255, 255, 255, 0.75);

  font-size: 12px;
  font-weight: 800;
  letter-spacing: 0.12em;
  white-space: nowrap;
}

@media (max-width: 640px) {
  .site-footer {
    flex-direction: column;
    align-items: flex-start;
  }
}

/*
 * На мобильном подвал скрыт: его ссылки переезжают в бургер
 * (см. mobile-footer-links в AppHeader), дубли не показываем.
 */
@media (max-width: 900px) {
  .site-footer {
    display: none;
  }
}
</style>
