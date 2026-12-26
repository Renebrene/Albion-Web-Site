import { ref } from 'vue'

const layout = ref('old')

export function setCatalogLayout(value) {
  layout.value =
    String(value || '')
      .trim()
      .toLowerCase() === 'new'
      ? 'new'
      : 'old'
}

export function catalogLayout() {
  return layout.value
}

export function isNewCatalogLayout() {
  return layout.value === 'new'
}

export function useCatalogLayout() {
  return { catalogLayoutRef: layout, isNewCatalogLayout }
}
