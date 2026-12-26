<template>
  <span class="format-icon" aria-hidden="true" v-html="svg"></span>
</template>

<script setup>
import { computed } from 'vue'
import billbordSvg from '../../assets/construction-icons/billbord.svg?raw'
import digitalSvg from '../../assets/construction-icons/digital.svg?raw'
import pillarSvg from '../../assets/construction-icons/pillar.svg?raw'
import pilonSvg from '../../assets/construction-icons/pilon.svg?raw'
import prismatronSvg from '../../assets/construction-icons/prismatron.svg?raw'
import scrollerSvg from '../../assets/construction-icons/scroller.svg?raw'

const props = defineProps({
  type: { type: String, default: '' },
  color: { type: String, default: '#5b6873' }
})

const SOURCE_PANEL_COLOR = '#E31E24'

const MAP = {
  digital: digitalSvg,
  pillar: pillarSvg,
  pilon: pilonSvg,
  prismatron: prismatronSvg,
  scroller: scrollerSvg,
  billbord: billbordSvg
}

function iconKind(type) {
  const value = String(type || '')
    .trim()
    .toLowerCase()
  if (value.includes('видео') || value.includes('экран')) return 'digital'
  if (value.includes('пиллар')) return 'pillar'
  if (value.includes('пилон')) return 'pilon'
  if (value.includes('призма')) return 'prismatron'
  if (value.includes('скролл')) return 'scroller'
  if (value.includes('сити')) return 'pilon'
  return 'billbord'
}

const svg = computed(() => {
  const raw = MAP[iconKind(props.type)] || MAP.billbord
  return String(raw).replaceAll(SOURCE_PANEL_COLOR, props.color)
})
</script>

<style scoped>
.format-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  flex: 0 0 auto;
}
.format-icon :deep(svg) {
  width: 100%;
  height: 100%;
  display: block;
}
</style>
