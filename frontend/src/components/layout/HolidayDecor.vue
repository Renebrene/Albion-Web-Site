<template>
  <span
    v-if="activePreset"
    class="holiday-decor"
    :class="`holiday-decor--${activePreset}`"
    aria-hidden="true"
  >
    <!-- Новый год: еловая ветка, гирлянда и лампы поверх логотипа -->
    <svg
      v-if="activePreset === 'new_year'"
      class="holiday-svg holiday-svg--new-year"
      viewBox="0 0 200 110"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
    >
      <g class="hd-branch">
        <path
          d="M26 88C56 79 86 64 112 48C132 36 152 24 178 15"
          stroke="#1e5636"
          stroke-width="4.5"
          stroke-linecap="round"
        />
        <path
          d="M52 80L47 94M61 76L59 94M70 71L72 89M79 66L85 83M88 61L96 77M97 56L107 70M106 51L118 63M116 45L130 55M126 39L141 46M136 33L152 37M147 27L163 29M158 21L174 20M166 17L176 8"
          stroke="#2f8a55"
          stroke-width="3.2"
          stroke-linecap="round"
        />
        <path
          d="M45 82L35 72M57 78L49 64M68 73L63 57M79 67L77 50M91 61L91 43M102 55L106 38M114 48L121 33M126 41L136 29M139 34L151 24M152 27L166 21M165 20L178 32"
          stroke="#45a36b"
          stroke-width="2.8"
          stroke-linecap="round"
        />
        <path
          d="M46 82C50 85 51 88 50 90M77 68C82 71 83 73 82 76M111 50C116 53 117 56 116 59M146 29C151 32 152 35 150 38"
          stroke="#237047"
          stroke-width="2.4"
          stroke-linecap="round"
        />
      </g>

      <g class="hd-garland">
        <path
          d="M14 56C34 18 65 8 86 34C104 56 122 58 138 34C150 16 164 13 186 31"
          stroke="#f3c64e"
          stroke-width="2.6"
          stroke-linecap="round"
        />
        <path
          d="M14 56C34 18 65 8 86 34C104 56 122 58 138 34C150 16 164 13 186 31"
          stroke="#fff3bd"
          stroke-width="1"
          stroke-linecap="round"
          stroke-dasharray="1 9"
        />
      </g>

      <!-- Лампы -->
      <g class="hd-lamps">
        <g class="hd-lamp hd-lamp--red">
          <circle cx="38" cy="35" r="7" fill="#e12a1f" />
          <circle cx="35.5" cy="32.5" r="2" fill="#fff" fill-opacity=".72" />
        </g>
        <g class="hd-lamp hd-lamp--gold">
          <circle cx="68" cy="21" r="7" fill="#f5b82e" />
          <circle cx="65.5" cy="18.5" r="2" fill="#fff" fill-opacity=".72" />
        </g>
        <g class="hd-lamp hd-lamp--blue">
          <circle cx="101" cy="43" r="7" fill="#2d7dd2" />
          <circle cx="98.5" cy="40.5" r="2" fill="#fff" fill-opacity=".72" />
        </g>
        <g class="hd-lamp hd-lamp--green">
          <circle cx="135" cy="43" r="7" fill="#2eaa61" />
          <circle cx="132.5" cy="40.5" r="2" fill="#fff" fill-opacity=".72" />
        </g>
        <g class="hd-lamp hd-lamp--red">
          <circle cx="169" cy="21" r="7" fill="#e12a1f" />
          <circle cx="166.5" cy="18.5" r="2" fill="#fff" fill-opacity=".72" />
        </g>
      </g>

      <!-- Звёздочки-искры -->
      <path
        d="M86 9L88 15L94 17L88 19L86 25L84 19L78 17L84 15L86 9Z"
        fill="#f7d96c"
      />
      <path
        d="M157 5L158.5 9.5L163 11L158.5 12.5L157 17L155.5 12.5L151 11L155.5 9.5L157 5Z"
        fill="#fff1b5"
      />
    </svg>

    <!-- 23 февраля: звезда и лента -->
    <svg
      v-else-if="activePreset === 'feb23'"
      class="holiday-svg"
      viewBox="0 0 160 90"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
    >
      <path
        d="M8 62C32 38 56 25 82 26C106 27 128 41 152 24"
        stroke="#1e4d8c"
        stroke-width="5"
        stroke-linecap="round"
      />
      <path
        d="M10 69C34 45 58 32 84 33C108 34 130 48 154 31"
        stroke="#d52b1e"
        stroke-width="3"
        stroke-linecap="round"
      />
      <path
        d="M96 10L102 23L116 25L106 35L108 49L96 42L84 49L86 35L76 25L90 23L96 10Z"
        fill="#d52b1e"
      />
      <path
        d="M96 22L98.5 28L105 28.7L100 33L101.5 39.5L96 36.2L90.5 39.5L92 33L87 28.7L93.5 28L96 22Z"
        fill="#f6c744"
      />
    </svg>

    <!-- 8 Марта: цветы -->
    <svg
      v-else-if="activePreset === 'mar8'"
      class="holiday-svg"
      viewBox="0 0 170 100"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
    >
      <path
        d="M52 96C58 78 62 66 66 50M86 98C86 78 84 64 82 48M118 96C112 78 106 64 98 52"
        stroke="#3c9a5f"
        stroke-width="4"
        stroke-linecap="round"
      />
      <path
        d="M62 76C50 72 46 65 46 58C54 59 61 65 62 76ZM92 80C104 74 108 67 107 60C99 62 93 68 92 80Z"
        fill="#4dae70"
      />
      <g>
        <ellipse cx="66" cy="40" rx="10" ry="16" fill="#e8477c" />
        <ellipse
          cx="54"
          cy="45"
          rx="10"
          ry="15"
          fill="#f06a95"
          transform="rotate(-30 54 45)"
        />
        <ellipse
          cx="78"
          cy="45"
          rx="10"
          ry="15"
          fill="#f06a95"
          transform="rotate(30 78 45)"
        />
        <ellipse cx="66" cy="40" rx="5" ry="9" fill="#ffd469" />
      </g>
      <g>
        <ellipse cx="84" cy="32" rx="9" ry="15" fill="#f5b82e" />
        <ellipse
          cx="74"
          cy="38"
          rx="9"
          ry="14"
          fill="#ffd469"
          transform="rotate(-28 74 38)"
        />
        <ellipse
          cx="94"
          cy="38"
          rx="9"
          ry="14"
          fill="#ffd469"
          transform="rotate(28 94 38)"
        />
        <ellipse cx="84" cy="32" rx="4" ry="8" fill="#e88a1c" />
      </g>
      <g>
        <ellipse cx="102" cy="42" rx="9" ry="15" fill="#8d6bd8" />
        <ellipse
          cx="92"
          cy="48"
          rx="9"
          ry="14"
          fill="#aa8ce8"
          transform="rotate(-28 92 48)"
        />
        <ellipse
          cx="112"
          cy="48"
          rx="9"
          ry="14"
          fill="#aa8ce8"
          transform="rotate(28 112 48)"
        />
        <ellipse cx="102" cy="42" rx="4" ry="8" fill="#f7d96c" />
      </g>
    </svg>

    <!-- 9 Мая: георгиевская лента и звезда -->
    <svg
      v-else-if="activePreset === 'may9'"
      class="holiday-svg"
      viewBox="0 0 170 94"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
    >
      <path
        d="M6 52C34 60 52 38 80 44C108 50 126 72 164 40"
        stroke="#f08a24"
        stroke-width="10"
        stroke-linecap="round"
      />
      <path
        d="M6 52C34 60 52 38 80 44C108 50 126 72 164 40"
        stroke="#2a2521"
        stroke-width="2.4"
        stroke-dasharray="2 5"
        stroke-linecap="round"
      />
      <path
        d="M6 52C34 60 52 38 80 44C108 50 126 72 164 40"
        stroke="#f7a84d"
        stroke-width="2"
        stroke-dasharray="1 9"
        stroke-linecap="round"
      />
      <path
        d="M120 12L126 25L140 27L130 37L132 51L120 44L108 51L110 37L100 27L114 25L120 12Z"
        fill="#d52b1e"
      />
      <path
        d="M120 24L122.5 30L129 30.7L124 35L125.5 41.5L120 38.2L114.5 41.5L116 35L111 30.7L117.5 30L120 24Z"
        fill="#f6c744"
      />
    </svg>
  </span>
</template>

<script setup>
import { onBeforeUnmount, onMounted } from 'vue'
import {
  refreshHolidayDate,
  useHolidayDecor
} from '../../composables/useHolidayDecor'

const { activePreset } = useHolidayDecor()

/* Дата может смениться, пока вкладка открыта: обновляем при возврате. */
let timer = null

function refresh() {
  refreshHolidayDate(new Date())
}

function onVisibility() {
  if (!document.hidden) {
    refresh()
  }
}

onMounted(() => {
  refresh()
  document.addEventListener('visibilitychange', onVisibility)
  timer = setInterval(refresh, 60 * 60 * 1000)
})

onBeforeUnmount(() => {
  document.removeEventListener('visibilitychange', onVisibility)

  if (timer) {
    clearInterval(timer)
    timer = null
  }
})
</script>

<style scoped>
.holiday-decor {
  position: absolute;
  top: -26px;
  right: -32px;
  z-index: 2;

  display: block;

  width: 120px;
  height: 66px;

  pointer-events: none;
  user-select: none;
}

.holiday-svg {
  display: block;
  width: 100%;
  height: 100%;
  overflow: visible;
}

.hd-lamp {
  transform-box: fill-box;
  transform-origin: center;
  animation: hd-twinkle 2.6s ease-in-out infinite;
}

.hd-lamp--gold {
  animation-delay: 0.4s;
}

.hd-lamp--blue {
  animation-delay: 0.8s;
}

.hd-lamp--green {
  animation-delay: 1.2s;
}

.hd-lamp--red {
  animation-delay: 1.6s;
}

@keyframes hd-twinkle {
  0%,
  100% {
    opacity: 1;
  }

  50% {
    opacity: 0.55;
  }
}

@media (max-width: 900px) {
  .holiday-decor {
    top: -19px;
    right: -24px;

    width: 92px;
    height: 50px;
  }
}

@media (prefers-reduced-motion: reduce) {
  .hd-lamp {
    animation: none;
  }
}
</style>
