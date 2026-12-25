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
  background: var(--albion-bg, #f3f5f6);
  color: var(--albion-text, #17212b);
}
</style>
