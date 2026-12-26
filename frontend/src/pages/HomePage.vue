<template>
  <q-page class="home-page">
    <h1 class="sr-only">
      Наружная реклама в Ростове-на-Дону — рекламная сеть «Альбион»
    </h1>
    <HomeSlider />
  </q-page>
</template>

<script setup>
import HomeSlider from '@/components/home/HomeSlider.vue'
</script>

<style scoped>
.home-page {
  /* Главная — фиксированный слайдер на весь экран: без прокрутки страницы. */
  min-height: 0 !important;
  height: calc(
    100dvh - var(--albion-header-h, 78px) - var(--albion-footer-h, 46px)
  );
  overflow: hidden;
  background: var(--albion-bg, #f3f5f6);
  color: var(--albion-text, #17212b);
}
</style>
