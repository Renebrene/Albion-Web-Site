<template>
  <div
    class="holiday-clock"
    :class="{ 'holiday-clock--festive': showHoliday }"
    aria-label="Часы и дата"
  >
    <transition name="hc-fade" mode="out-in">
      <div
        v-if="showHoliday && activeLayer"
        :key="'holiday-' + activeLayer.preset"
        class="holiday-clock-art"
        :title="activeLayer.title || 'Праздник'"
      >
        <!-- Новогодняя ёлка (mid-poly) -->
        <svg
          v-if="activeLayer.preset === 'new_year'"
          viewBox="0 0 100 100"
          class="hc-svg"
          xmlns="http://www.w3.org/2000/svg"
          aria-hidden="true"
        >
          <defs>
            <linearGradient id="hc-star" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="#fff3a0" />
              <stop offset="100%" stop-color="#f2c200" />
            </linearGradient>
          </defs>
          <!-- звезда -->
          <polygon
            points="50,5 54,15 65,15 56,22 59,33 50,26 41,33 44,22 35,15 46,15"
            fill="url(#hc-star)"
          />
          <!-- ярусы ёлки -->
          <polygon points="50,18 68,42 32,42" fill="#1f8a4c" />
          <polygon points="50,18 68,42 50,42" fill="#2aa45f" opacity="0.95" />
          <polygon points="50,32 74,58 26,58" fill="#187a42" />
          <polygon points="50,32 74,58 50,58" fill="#249a57" opacity="0.95" />
          <polygon points="50,48 80,78 20,78" fill="#146c3a" />
          <polygon points="50,48 80,78 50,78" fill="#1f8f50" opacity="0.95" />
          <!-- ствол -->
          <rect x="44" y="78" width="12" height="12" rx="2" fill="#7a4a22" />
          <rect
            x="50"
            y="78"
            width="6"
            height="12"
            rx="1"
            fill="#8d5a2b"
            opacity="0.9"
          />
          <!-- игрушки -->
          <circle cx="44" cy="38" r="3.2" fill="#e12a1f" />
          <circle cx="58" cy="44" r="3" fill="#f2c200" />
          <circle cx="40" cy="56" r="3.4" fill="#4db6ff" />
          <circle cx="60" cy="60" r="3.2" fill="#e12a1f" />
          <circle cx="34" cy="72" r="3.5" fill="#f2c200" />
          <circle cx="52" cy="70" r="3.1" fill="#b388ff" />
          <circle cx="67" cy="73" r="3.4" fill="#4db6ff" />
          <!-- гирлянда -->
          <path
            d="M36 46 Q50 54 64 46"
            fill="none"
            stroke="#ffe07a"
            stroke-width="1.6"
            stroke-linecap="round"
          />
          <path
            d="M30 64 Q50 74 70 64"
            fill="none"
            stroke="#ffe07a"
            stroke-width="1.6"
            stroke-linecap="round"
          />
          <circle cx="42" cy="49" r="1.2" fill="#fff6b0" />
          <circle cx="50" cy="51" r="1.2" fill="#fff6b0" />
          <circle cx="58" cy="49" r="1.2" fill="#fff6b0" />
          <circle cx="38" cy="67" r="1.2" fill="#fff6b0" />
          <circle cx="50" cy="70" r="1.2" fill="#fff6b0" />
          <circle cx="62" cy="67" r="1.2" fill="#fff6b0" />
        </svg>

        <!-- 23 февраля -->
        <svg
          v-else-if="activeLayer.preset === 'feb23'"
          viewBox="0 0 100 100"
          class="hc-svg"
          xmlns="http://www.w3.org/2000/svg"
          aria-hidden="true"
        >
          <polygon
            points="50,10 58,34 84,34 63,50 71,74 50,58 29,74 37,50 16,34 42,34"
            fill="#d94a3a"
          />
          <polygon
            points="50,24 55,38 70,38 58,47 62,61 50,52 38,61 42,47 30,38 45,38"
            fill="#f2c200"
          />
        </svg>

        <!-- 8 марта -->
        <svg
          v-else-if="activeLayer.preset === 'mar8'"
          viewBox="0 0 100 100"
          class="hc-svg"
          xmlns="http://www.w3.org/2000/svg"
          aria-hidden="true"
        >
          <circle cx="50" cy="30" r="10" fill="#f06aa8" />
          <circle cx="32" cy="42" r="10" fill="#f28ab8" />
          <circle cx="68" cy="42" r="10" fill="#f28ab8" />
          <circle cx="38" cy="62" r="10" fill="#ec7fb0" />
          <circle cx="62" cy="62" r="10" fill="#ec7fb0" />
          <circle cx="50" cy="50" r="11" fill="#ffd166" />
          <rect x="47" y="60" width="6" height="28" rx="3" fill="#5aa46a" />
          <path
            d="M50 74 C40 68 34 72 30 80 C40 80 46 78 50 72"
            fill="#6bc07f"
          />
        </svg>

        <!-- 9 мая -->
        <svg
          v-else-if="activeLayer.preset === 'may9'"
          viewBox="0 0 100 100"
          class="hc-svg"
          xmlns="http://www.w3.org/2000/svg"
          aria-hidden="true"
        >
          <path
            d="M10 70 C30 80 40 45 60 55 C78 64 86 78 92 60"
            fill="none"
            stroke="#f08a24"
            stroke-width="10"
            stroke-linecap="round"
          />
          <path
            d="M10 70 C30 80 40 45 60 55 C78 64 86 78 92 60"
            fill="none"
            stroke="#2a2521"
            stroke-width="2.5"
            stroke-dasharray="2 5"
            stroke-linecap="round"
          />
          <polygon
            points="50,14 56,32 75,32 60,44 66,62 50,50 34,62 40,44 25,32 44,32"
            fill="#d52b1e"
          />
          <polygon
            points="50,28 53,36 62,36 55,42 57,50 50,45 43,50 45,42 38,36 47,36"
            fill="#f6c744"
          />
        </svg>

        <!-- fallback -->
        <div v-else class="hc-fallback">★</div>
      </div>

      <div v-else key="clock" class="holiday-clock-time">
        <div class="hc-time">{{ timeText }}</div>
        <div class="hc-date">{{ dateText }}</div>
      </div>
    </transition>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import {
  refreshHolidayDate,
  useHolidayDecor
} from '../../composables/useHolidayDecor'

const { activeLayer } = useHolidayDecor()

const now = ref(new Date())
const showHoliday = ref(false)

let clockTimer = null
let cycleTimer = null
let cycleOffTimer = null

const timeText = computed(() => {
  const d = now.value
  const hh = String(d.getHours()).padStart(2, '0')
  const mm = String(d.getMinutes()).padStart(2, '0')
  return `${hh}:${mm}`
})

const dateText = computed(() => {
  const d = now.value
  const dd = String(d.getDate()).padStart(2, '0')
  const mm = String(d.getMonth() + 1).padStart(2, '0')
  const yyyy = d.getFullYear()
  return `${dd}.${mm}.${yyyy}`
})

function clearCycle() {
  if (cycleTimer) {
    clearInterval(cycleTimer)
    cycleTimer = null
  }
  if (cycleOffTimer) {
    clearTimeout(cycleOffTimer)
    cycleOffTimer = null
  }
  showHoliday.value = false
}

function startCycle() {
  clearCycle()
  if (!activeLayer.value) return
  // каждые 20 секунд показываем атрибутику на 5 секунд
  cycleTimer = setInterval(() => {
    if (!activeLayer.value) {
      showHoliday.value = false
      return
    }
    showHoliday.value = true
    cycleOffTimer = setTimeout(() => {
      showHoliday.value = false
    }, 5000)
  }, 20000)
}

watch(activeLayer, val => {
  if (!val) {
    clearCycle()
  } else {
    startCycle()
  }
})

onMounted(() => {
  refreshHolidayDate()
  now.value = new Date()
  clockTimer = setInterval(() => {
    now.value = new Date()
  }, 1000)
  startCycle()
})

onBeforeUnmount(() => {
  if (clockTimer) clearInterval(clockTimer)
  clearCycle()
})
</script>

<style scoped>
.holiday-clock {
  flex: 0 0 auto;
  width: 74px;
  height: 74px;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 1px solid #e6e9ec;
  border-radius: 12px;
  background: #fbfcfd;
  overflow: hidden;
  user-select: none;
}

.holiday-clock-time {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4px;
  padding: 6px;
}

.hc-time {
  color: #3d4a55;
  font-size: 22px;
  font-weight: 800;
  line-height: 1;
  letter-spacing: 0.02em;
  font-variant-numeric: tabular-nums;
}

.hc-date {
  color: #8a949d;
  font-size: 10px;
  font-weight: 600;
  line-height: 1;
  letter-spacing: 0.01em;
  white-space: nowrap;
}

.holiday-clock-art {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 6px;
}

.hc-svg {
  width: 100%;
  height: 100%;
  display: block;
}

.hc-fallback {
  font-size: 34px;
  line-height: 1;
}

.hc-fade-enter-active,
.hc-fade-leave-active {
  transition:
    opacity 0.45s ease,
    transform 0.45s ease;
}

.hc-fade-enter-from,
.hc-fade-leave-to {
  opacity: 0;
  transform: scale(0.92);
}

@media (max-width: 768px) {
  .holiday-clock {
    width: 62px;
    height: 62px;
  }

  .hc-time {
    font-size: 18px;
  }

  .hc-date {
    font-size: 9px;
  }
}
</style>
