import { ref } from 'vue'

const message = ref('')
const anchor = ref({ top: 0, left: 0 })
let timer = null

function showPortfolioToast(text) {
  message.value = text
  if (timer) clearTimeout(timer)
  timer = setTimeout(() => {
    message.value = ''
    timer = null
  }, 1800)

  if (typeof document !== 'undefined') {
    const el = document.querySelector('.header-portfolio')
    if (el) {
      const r = el.getBoundingClientRect()
      anchor.value = {
        top: Math.round(r.bottom + 10),
        left: Math.round(r.left + r.width / 2)
      }
      return
    }
  }
  anchor.value = {
    top: 90,
    left: window?.innerWidth ? window.innerWidth - 120 : 300
  }
}

export function usePortfolioToast() {
  return {
    portfolioToast: message,
    portfolioToastAnchor: anchor,
    showPortfolioToast
  }
}
