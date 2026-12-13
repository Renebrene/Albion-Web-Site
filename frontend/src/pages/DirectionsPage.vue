<template>
  <q-page class="dir-page">
    <div v-if="loading" class="dir-state">
      <q-spinner-dots size="42px" />
    </div>

    <div v-else-if="error" class="dir-state">
      <div class="dir-error">
        Не удалось загрузить информацию о направлениях деятельности
      </div>
      <q-btn
        unelevated
        no-caps
        class="dir-retry"
        label="Повторить"
        @click="loadAbout"
      />
    </div>

    <div v-else class="dir-inner">
      <header class="dir-header">
        <div class="dir-kicker">{{ about.eyebrow || 'ALBION' }}</div>
        <h1>Направления деятельности</h1>
        <p v-if="about.intro" class="dir-intro">
          {{ about.intro }}
        </p>
        <div class="dir-actions">
          <q-btn
            unelevated
            no-caps
            class="dir-btn dir-btn--primary"
            to="/vozmozhnosti"
            label="Смотреть карту"
          />
          <q-btn
            outline
            no-caps
            class="dir-btn"
            to="/o-kompanii"
            label="О компании"
          />
        </div>
      </header>

      <section v-if="about.activities?.items?.length" class="dir-card">
        <h2>{{ about.activities.title || 'Направления деятельности' }}</h2>
        <div class="dir-activities">
          <div
            v-for="(item, index) in about.activities.items"
            :key="index"
            class="dir-activity"
          >
            <span>{{ String(index + 1).padStart(2, '0') }}</span>
            <strong>{{ item }}</strong>
          </div>
        </div>
      </section>

      <section v-if="about.production?.items?.length" class="dir-card">
        <h2>{{ about.production.title || 'Производство' }}</h2>
        <div class="dir-production">
          <div
            v-for="item in about.production.items"
            :key="item.title"
            class="dir-production-item"
          >
            <div class="dir-production-title">
              {{ item.title }}
            </div>
            <div class="dir-production-text">
              {{ item.text }}
            </div>
          </div>
        </div>
      </section>

      <section v-if="about.network?.cities?.length" class="dir-card">
        <h2>{{ about.network.title || 'Города присутствия' }}</h2>
        <div class="dir-chips">
          <router-link
            v-for="city in about.network.cities"
            :key="city"
            class="dir-chip"
            :to="{ path: '/vozmozhnosti', query: { city } }"
          >
            {{ city }}
          </router-link>
        </div>
        <ul v-if="about.network.highways?.length" class="dir-highways">
          <li v-for="highway in about.network.highways" :key="highway">
            {{ highway }}
          </li>
        </ul>
      </section>
    </div>
  </q-page>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { getAbout } from '../services/api'

const loading = ref(true)
const error = ref(false)

const about = ref({
  eyebrow: '',
  title: '',
  intro: '',
  network: { title: '', cities: [], highways: [] },
  activities: { title: '', items: [] },
  production: { title: '', items: [] }
})

async function loadAbout() {
  loading.value = true
  error.value = false

  try {
    const data = await getAbout()
    if (data && typeof data === 'object') {
      about.value = { ...about.value, ...data }
    }
  } catch (exc) {
    error.value = true
  } finally {
    loading.value = false
  }
}

onMounted(loadAbout)
</script>

<style scoped>
.dir-page {
  min-height: 100vh;
  background: #f3f5f6;
  color: #17212b;
}

.dir-state {
  min-height: 60vh;
  display: flex;
  flex-direction: column;
  gap: 16px;
  align-items: center;
  justify-content: center;
  padding: 48px 16px;
  text-align: center;
}

.dir-error {
  font-size: 16px;
  color: #52606a;
}

.dir-retry {
  background: #17212b;
  color: #fff;
  border-radius: 9px;
  padding: 8px 22px;
  font-weight: 800;
}

.dir-inner {
  max-width: 1100px;
  margin: 0 auto;
  padding: clamp(56px, 9vh, 96px) 5% 72px;
}

.dir-kicker {
  color: var(--albion-accent, #e12a1f);
  font-size: 11px;
  font-weight: 900;
  letter-spacing: 2px;
}

.dir-header h1 {
  margin: 10px 0 0;
  font-size: clamp(32px, 5vw, 46px);
  font-weight: 800;
  line-height: 1.12;
}

.dir-intro {
  margin: 16px 0 0;
  max-width: 760px;
  font-size: 16px;
  line-height: 1.6;
  color: #3d4a55;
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

.dir-card {
  margin-top: 28px;
  background: #fff;
  border-radius: 18px;
  padding: clamp(20px, 3.5vw, 32px);
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.045);
}

.dir-card h2 {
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
  padding: 16px;
  background: #f6f4f1;
  border-radius: 12px;
}

.dir-production-title {
  font-size: 15px;
  font-weight: 800;
  margin-bottom: 8px;
}

.dir-production-text {
  font-size: 13.5px;
  line-height: 1.55;
  color: #3d4a55;
}

.dir-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.dir-chip {
  padding: 8px 14px;
  border: 1px solid #dbe2e8;
  border-radius: 999px;
  font-size: 13px;
  font-weight: 700;
  color: #17212b;
  text-decoration: none;
  transition:
    border-color 0.15s ease,
    color 0.15s ease;
}

.dir-chip:hover {
  border-color: var(--albion-accent, #e12a1f);
  color: var(--albion-accent, #e12a1f);
}

.dir-highways {
  margin: 18px 0 0;
  padding-left: 18px;
  display: grid;
  gap: 6px;
  font-size: 14px;
  line-height: 1.5;
  color: #3d4a55;
}

@media (max-width: 860px) {
  .dir-activities {
    grid-template-columns: 1fr;
  }

  .dir-production {
    grid-template-columns: 1fr;
  }
}
</style>
