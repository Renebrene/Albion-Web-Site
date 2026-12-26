/*
 * Переход к нужному слайду главной страницы из других мест интерфейса
 * (например, «Форма обратной связи» в подвале).
 *
 * Если мы уже на главной, HomeSlider слушает событие и переключает слайд
 * без перезагрузки. Если нет — RouterLink ведёт на /?slide=<kind>, и
 * HomeSlider применяет параметр после загрузки слайдов.
 */
export const OPEN_HOME_SLIDE_EVENT = 'albion:open-home-slide'

export function requestHomeSlide(kind) {
  window.dispatchEvent(
    new CustomEvent(OPEN_HOME_SLIDE_EVENT, { detail: { kind } })
  )
}
