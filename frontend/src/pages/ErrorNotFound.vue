<template>
  <div class="not-found">
    <div class="not-found__inner">
      <router-link
        to="/"
        class="not-found__brand"
        aria-label="Альбион — на главную"
      >
        <img src="/logo.png" alt="Albion" class="not-found__logo" />
      </router-link>

      <div class="not-found__code"> 404 </div>

      <h1 class="not-found__title"> Страница не найдена </h1>
      <p class="not-found__text">
        Возможно, адрес устарел или страница была перемещена. Попробуйте один из
        разделов ниже:
      </p>

      <div class="not-found__actions">
        <q-btn
          unelevated
          no-caps
          class="not-found__btn not-found__btn--primary"
          to="/"
          label="На главную"
        />
        <q-btn
          outline
          no-caps
          class="not-found__btn"
          to="/vozmozhnosti"
          label="Смотреть карту"
        />
        <q-btn
          outline
          no-caps
          class="not-found__btn"
          to="/novosti"
          label="Новости"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted } from 'vue'

onMounted(() => {
  document.title = 'Страница не найдена — рекламная сеть «Альбион»'
})
</script>

<style scoped>
.not-found {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px 16px;
  background: var(--albion-bg, #f3f5f6);
  color: #17212b;
  text-align: center;
}

.not-found__inner {
  max-width: 560px;
}

.not-found__brand {
  display: inline-block;
  margin-bottom: 8px;
}

.not-found__logo {
  width: 150px;
  height: auto;
  object-fit: contain;
}

.not-found__code {
  font-size: clamp(96px, 22vw, 168px);
  font-weight: 900;
  line-height: 1;
  letter-spacing: -0.02em;
  color: var(--albion-accent, #e12a1f);
}

.not-found__title {
  margin: 8px 0 0;
  font-size: clamp(24px, 4vw, 34px);
  font-weight: 800;
  line-height: 1.2;
}

.not-found__text {
  margin: 14px auto 0;
  max-width: 440px;
  font-size: 15px;
  line-height: 1.55;
  color: #52606a;
}

.not-found__actions {
  margin-top: 28px;
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  justify-content: center;
}

.not-found__btn {
  min-height: 44px;
  padding: 0 22px;
  border-radius: 9px;
  font-size: 14px;
  font-weight: 800;
}

.not-found__btn--primary {
  background: #17212b;
  color: #fff;
}
</style>
