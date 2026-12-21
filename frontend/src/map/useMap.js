import L from 'leaflet'
import 'leaflet.markercluster'

import { popupContent, popupLayout } from './popupContent'
import { escapeHtml } from '../utils/escapeHtml'
import { getAvailabilityState } from '../utils/availability'
import { MONTHS } from '../utils/constructionGroups'
import { mapDotColors, mapColorMode } from '../config/mapColors'
import { SEARCH_POINT_ICON, searchPointIconHref } from './searchPointIcon'
import { lazyPopups } from '../config/lazyPopups'
import { mapDebug } from './mapDebug'
import { normalizeCoordinates } from './coordinates'
import { createPmtilesLayer } from './pmtilesLayer'
import {
  CONSTRUCTION_ICONS_LAST_ZOOMS,
  constructionIcon
} from './constructionIcons'
import { showConstructionIcons } from '../config/mapConstructionIcons'
import {
  mapEngine,
  mapPmtilesUrl,
  setMapAutoOffline,
  setMapOfflineError
} from '../config/mapConfig'

const DEFAULT_CENTER = [47.2357, 39.7015]
const DEFAULT_ZOOM = 10

/* Базовый онлайн-слой OSM. */
const OSM_TILE_URL = 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png'
const OSM_ATTRIBUTION = '&copy; OpenStreetMap contributors'

/*
 * Проверка доступности OSM: один маленький тайл вне кэша.
 * Нужна потому, что navigator.onLine == true ещё не значит,
 * что тайлы OSM реально отвечают.
 */
const OSM_PROBE_URL = 'https://a.tile.openstreetmap.org/0/0/0.png'
const OSM_PROBE_TIMEOUT = 6000

/* Сколько подряд ошибок тайлов считаем признаком недоступности OSM. */
const OSM_ERROR_LIMIT = 4

/* Первая проверка после ухода в офлайн и максимальный интервал (backoff). */
const OSM_RETRY_MIN_DELAY = 15000
const OSM_RETRY_MAX_DELAY = 120000

const OSM_MAX_ZOOM = 19

/* Текущий базовый слой карты: 'osm' | 'pmtiles'. */
let baseLayer = null
let baseLayerKind = ''

/* Счётчик подряд идущих ошибок тайлов OSM (успешная загрузка сбрасывает). */
let osmTileErrors = 0

/* Идёт асинхронное переключение на PMTiles — не запускаем второе. */
let offlineSwitchInProgress = false

/* OSM уже подводил: продолжаем проверять его, даже если PMTiles не открылся. */
let osmLikelyDown = false

/* Таймер и номер попытки проверки восстановления OSM. */
let onlineProbeTimer = null
let onlineProbeAttempt = 0

/* Подписки на события браузера (снимаются в destroyMap). */
let browserOnlineHandler = null
let browserOfflineHandler = null

let map = null
let clusterGroup = null
let regionLayer = null
let maskLayer = null
let centerChangeHandler = null

/* Двойной клик по карте: обработчик получает координаты места клика. */
let dblClickHandler = null

// Точка поиска и визуальный радиус.
let searchPointMarker = null
let searchPointHoverHandler = null
let searchPointClickHandler = null
let searchRadiusCircle = null

let constructions = []
let selectedMonths = []

let renderTimer = null
/* Кадр троттлинга события центра карты (см. map.on('move')). */
let centerFrame = null

/* Контейнер карты: нужен, чтобы отличить скрытую карту (v-show). */
let mapElement = null

/*
 * Центр, который не удалось применить к скрытой карте.
 * Пока контейнер нулевого размера, Leaflet не знает pixel origin и
 * flyTo падает с «Invalid LatLng (NaN, NaN)».
 */
let pendingCenter = null
let resizeObserver = null

/* =========================================================
   HELPERS
   ========================================================= */

/*
 * Точка на карте = КООРДИНАТА (округление ~1 м).
 *
 * Подпись адреса и номер конструкции в ключ НЕ входят: у одной точки
 * они могут отличаться (варианты написания адреса, разные номера у
 * щита и экрана) — это всё равно одна общая точка.
 *
 * Без координат — откат на адрес, чтобы не слить разные объекты.
 */
function constructionKey(item) {
  const lat = Number(item?.lat)
  const lng = Number(item?.lng)

  if (Number.isFinite(lat) && Number.isFinite(lng)) {
    return `${lat.toFixed(5)}|${lng.toFixed(5)}`
  }

  const city = String(item?.city || '').trim()
  const address = String(item?.address || item?.name || '').trim()

  return `noc|${city}|${address}`.toLowerCase()
}

function normalizeItems(items) {
  return Array.isArray(items)
    ? items.filter(item => normalizeCoordinates(item?.lat, item?.lng) !== null)
    : []
}

/*
 * Группируем только уже отфильтрованные записи.
 *
 * Это принципиально:
 *
 * A прошла + B не прошла
 * → в группе будет только A
 *
 * A прошла + B прошла
 * → в группе A + B
 */
function groupConstructions(items) {
  const groups = new Map()

  for (const item of items) {
    const key = constructionKey(item)

    if (!groups.has(key)) {
      groups.set(key, {
        key,
        items: []
      })
    }

    groups.get(key).items.push(item)
  }

  return Array.from(groups.values())
}

function uniqueSides(items) {
  const result = []

  for (const item of items) {
    const side = String(item?.side || '')
      .trim()
      .toUpperCase()

    const type = String(item?.type || '')
      .trim()
      .toUpperCase()

    /*
     * Если сторона не указана — всё равно показываем запись.
     */
    if (!side) {
      result.push(item)
      continue
    }

    /*
     * Одинаковая буква стороны у РАЗНЫХ форматов (например, B
     * у щита и B у видеоэкрана) — это разные блоки, поэтому
     * ключ дедупликации включает ещё и формат.
     */
    const exists = result.some(existing => {
      const existingSide = String(existing?.side || '')
        .trim()
        .toUpperCase()

      const existingType = String(existing?.type || '')
        .trim()
        .toUpperCase()

      return existingSide === side && existingType === type
    })

    if (!exists) {
      result.push(item)
    }
  }

  return result
}

/* =========================================================
   MARKER COLOR
   ========================================================= */

/*
 * Цвет точки — комбинация статусов её сторон (по выбранным месяцам):
 *   всё свободно                  → mapDotColors.free;
 *   всё занято                    → mapDotColors.busy;
 *   иначе (есть резерв или смесь) → mapDotColors.mixed.
 * Сами цвета задаются в админ-настройках (см. config/mapColors.js).
 */
function markerColor(items) {
  const months =
    Array.isArray(selectedMonths) && selectedMonths.length
      ? selectedMonths
      : MONTHS.map(month => month.full)

  const sides = uniqueSides(items)

  if (!sides.length) {
    return mapDotColors.value.free
  }

  let freeCount = 0
  let reserveCount = 0
  let busyCount = 0

  for (const item of sides) {
    for (const month of months) {
      const state = getAvailabilityState(item, month)

      if (state === 'busy') {
        busyCount += 1
      } else if (state === 'reserve') {
        reserveCount += 1
      } else {
        freeCount += 1
      }
    }
  }

  /*
   * Двухцветная логика: зелёный, если есть хотя бы одна свободная
   * поверхность; иначе красный (всё занято/резерв/утверждение).
   * Оранжевый в этом режиме не используется.
   */
  if (mapColorMode.value === 'two') {
    return freeCount > 0 ? mapDotColors.value.free : mapDotColors.value.busy
  }

  // Всё свободно → «свободный» цвет.
  if (busyCount === 0 && reserveCount === 0) {
    return mapDotColors.value.free
  }

  // Всё занято → «занятый» цвет.
  if (freeCount === 0 && reserveCount === 0) {
    return mapDotColors.value.busy
  }

  // Есть резерв или смесь → «смешанный» цвет.
  return mapDotColors.value.mixed
}

/* На крупном зуме вместо точки — схематичная SVG-модель конструкции. */
let constructionIconsActive = false

/*
 * В одной точке могут стоять стороны разных форматов (например, щит и
 * призматрон). Такой значок «прокручиваем» вокруг вертикальной оси.
 */
function mixedFormatsOf(items) {
  const types = new Map()

  for (const item of items || []) {
    const raw = String(item?.type || '').trim()
    const key = raw.toLowerCase()

    if (raw && !types.has(key)) {
      types.set(key, raw)
    }
  }

  return [...types.values()]
}

function hasMixedFormats(items) {
  return mixedFormatsOf(items).length > 1
}

function markerIconFor(items, color, animate = false) {
  if (constructionIconsActive && showConstructionIcons.value) {
    return constructionIcon({
      type: items?.[0]?.type,
      types: mixedFormatsOf(items),
      color,
      animate,
      spin: hasMixedFormats(items)
    })
  }

  return L.divIcon({
    className: 'albion-dot-wrapper',

    html: `
      <div
        class="albion-dot"
        style="
          background:${escapeHtml(color)};
        "
      ></div>
    `,

    iconSize: [18, 18],
    iconAnchor: [9, 9],
    popupAnchor: [0, -9]
  })
}

/*
 * Максимальная длительность «сжатия» перед возвратом к точкам:
 * индивидуальная задержка (до 180 мс) + скорость (до 500 мс).
 */
const ICON_SHRINK_MS = 700

let iconShrinkTimer = null

function clearIconShrink() {
  if (iconShrinkTimer === null) {
    return
  }

  clearTimeout(iconShrinkTimer)
  iconShrinkTimer = null

  document
    .querySelectorAll('.albion-construction-icon.is-shrinking')
    .forEach(element => element.classList.remove('is-shrinking'))
}

/*
 * Переход через порог зума: точки ⇄ модели.
 * setIcon вызываем только при смене режима, а не на каждом zoomend.
 *
 * При приближении значки «вырастают» из точки, при отдалении — сначала
 * сжимаются обратно в точку и только потом заменяются точками.
 */
/* Порог значков — три последних уровня относительно maxZoom карты. */
function constructionIconsMinZoom() {
  const maxZoom = Number(map?.getMaxZoom?.()) || 19

  return Math.max(0, maxZoom - (CONSTRUCTION_ICONS_LAST_ZOOMS - 1))
}

function refreshMarkerIconsForZoom() {
  if (!map) {
    return
  }

  const active = map.getZoom() >= constructionIconsMinZoom()

  /* Вернулись на крупный зум, пока шло сжатие — отменяем его. */
  if (active) {
    clearIconShrink()

    if (constructionIconsActive) {
      return
    }

    constructionIconsActive = true

    for (const entry of markerByKey.values()) {
      entry.marker.setIcon(markerIconFor(entry.items, entry.color, true))
    }

    return
  }

  if (!constructionIconsActive || iconShrinkTimer !== null) {
    return
  }

  /*
   * Сразу переключаем режим: маркеры, которые появятся во время
   * анимации (например, при раскрытии кластеров), будут точками,
   * а не полноразмерными значками. Уже нарисованные значки остаются
   * в DOM и плавно сжимаются.
   */
  constructionIconsActive = false

  for (const entry of markerByKey.values()) {
    const element = entry.marker
      .getElement()
      ?.querySelector('.albion-construction-icon')

    if (!element) {
      /*
       * Маркер сейчас вне видимой области и появится при отдалении
       * (раскрытие кластеров). Сразу отдаём ему точку, чтобы он не
       * появился полноразмерным значком посреди анимации.
       */
      entry.marker.setIcon(markerIconFor(entry.items, entry.color))
      continue
    }

    element.classList.remove('is-growing')
    element.classList.add('is-shrinking')
  }

  iconShrinkTimer = setTimeout(() => {
    iconShrinkTimer = null

    if (!map || map.getZoom() >= constructionIconsMinZoom()) {
      return
    }

    for (const entry of markerByKey.values()) {
      entry.marker.setIcon(markerIconFor(entry.items, entry.color))
    }
  }, ICON_SHRINK_MS)
}

/* =========================================================
   BASE LAYER (OSM ⇄ PMTiles)
   ========================================================= */

/*
 * Меняет базовый слой, не трогая карту, маркеры и текущий вид.
 * Новый слой добавляем раньше, чем убираем старый: при переключении
 * не мигает пустое полотно.
 */
function replaceBaseLayer(layer, kind) {
  if (!map || !layer) {
    return
  }

  const previous = baseLayer

  baseLayer = layer
  baseLayerKind = kind

  layer.addTo(map)

  if (previous && previous !== layer) {
    map.removeLayer(previous)
  }
}

/* Снимает ограничения, которые ставил PMTiles-архив. */
function resetMapBounds() {
  if (!map) {
    return
  }

  map.setMaxBounds(null)
  map.setMaxZoom(OSM_MAX_ZOOM)
}

/*
 * Онлайн-слой OSM.
 *
 * Ошибки тайлов считаем подряд: одиночный сбой (прокси, отмена при
 * панорамировании) не должен переключать карту. Любая успешная
 * загрузка сбрасывает счётчик.
 */
function addOsmBaseLayer() {
  if (!map) {
    return
  }

  osmTileErrors = 0

  const layer = L.tileLayer(OSM_TILE_URL, {
    maxZoom: OSM_MAX_ZOOM,

    attribution: OSM_ATTRIBUTION,

    crossOrigin: true
  })

  layer.on('tileload', () => {
    if (baseLayer === layer) {
      osmTileErrors = 0
      osmLikelyDown = false
    }
  })

  layer.on('load', () => {
    osmTileErrors = 0
    osmLikelyDown = false
  })

  layer.on('tileerror', () => {
    /* Старый слой мог прислать событие уже после замены. */
    if (baseLayer !== layer || offlineSwitchInProgress) {
      return
    }

    osmTileErrors += 1

    if (osmTileErrors >= OSM_ERROR_LIMIT) {
      osmTileErrors = 0
      switchToOfflineMap('osm-tiles-unreachable')
    }
  })

  resetMapBounds()
  replaceBaseLayer(layer, 'osm')
}

/* Ограничиваем карту границами архива: за пределы области не уезжаем. */
function applyPmtilesBounds(layer) {
  if (!map) {
    return
  }

  const header = layer?.pmtilesHeader

  if (
    !header ||
    !(header.minLon < header.maxLon && header.minLat < header.maxLat)
  ) {
    return
  }

  map.setMaxBounds(
    L.latLngBounds(
      [header.minLat, header.minLon],
      [header.maxLat, header.maxLon]
    ).pad(0.03)
  )

  /* Не опускаем текущий зум ниже максимума архива (например,
     тестовый z3-архив при стартовом зуме 10). */
  if (header.maxZoom && header.maxZoom >= map.getZoom()) {
    map.setMaxZoom(header.maxZoom)
  }
}

/*
 * OSM не отвечает → переключаемся на локальный PMTiles.
 * Настройка mapEngine не меняется, поэтому возврат на OSM возможен.
 */
function switchToOfflineMap(reason) {
  if (
    !map ||
    offlineSwitchInProgress ||
    baseLayerKind === 'pmtiles' ||
    mapEngine.value === 'pmtiles'
  ) {
    return
  }

  offlineSwitchInProgress = true
  osmLikelyDown = true
  setMapOfflineError('')

  /* Карту могли пересоздать, пока читался PMTiles-архив. */
  const currentMap = map

  createPmtilesLayer(mapPmtilesUrl.value, {
    onError: error => {
      console.error('Albion map: ошибка тайлов PMTiles.', error)
      setMapOfflineError(
        'Не удалось загрузить тайлы офлайн-карты. Проверьте PMTiles-файл.'
      )
    }
  })
    .then(layer => {
      if (!map || map !== currentMap) {
        return
      }

      replaceBaseLayer(layer, 'pmtiles')
      applyPmtilesBounds(layer)
      setMapAutoOffline(true)

      console.warn(
        `Albion map: OpenStreetMap недоступен (${reason}), ` +
          'включена офлайн-карта PMTiles.'
      )

      scheduleOnlineProbe(OSM_RETRY_MIN_DELAY)
    })
    .catch(error => {
      console.error(
        'Albion map: не удалось переключиться на офлайн-карту.',
        error
      )

      setMapOfflineError(
        'Нет связи с OpenStreetMap, офлайн-карта тоже недоступна.'
      )

      /* PMTiles не открылся, но связь может вернуться — продолжаем ждать. */
      if (map === currentMap) {
        scheduleOnlineProbe(OSM_RETRY_MIN_DELAY)
      }
    })
    .finally(() => {
      offlineSwitchInProgress = false
    })
}

/* Один тайл вне кэша: navigator.onLine ещё не гарантирует доступность OSM. */
function probeOsmTile() {
  return new Promise(resolve => {
    if (
      typeof window === 'undefined' ||
      typeof Image === 'undefined' ||
      (typeof navigator !== 'undefined' && navigator.onLine === false)
    ) {
      resolve(false)
      return
    }

    const image = new Image()
    let timer = null
    let settled = false

    const finish = available => {
      if (settled) {
        return
      }

      settled = true
      clearTimeout(timer)
      image.onload = null
      image.onerror = null
      resolve(available)
    }

    timer = setTimeout(() => finish(false), OSM_PROBE_TIMEOUT)
    image.onload = () => finish(true)
    image.onerror = () => finish(false)
    image.src = `${OSM_PROBE_URL}?_=${Date.now()}`
  })
}

function clearOnlineProbe() {
  if (onlineProbeTimer !== null) {
    clearTimeout(onlineProbeTimer)
    onlineProbeTimer = null
  }
}

function scheduleOnlineProbe(delay) {
  clearOnlineProbe()

  if (!map || !osmLikelyDown || mapEngine.value === 'pmtiles') {
    return
  }

  onlineProbeTimer = setTimeout(runOnlineProbe, Math.max(0, delay))
}

/*
 * Пока карта в офлайн-режиме, периодически проверяем OSM.
 * Интервал растёт (15 → 30 → 60 → 120 c), чтобы не долбить сеть.
 */
async function runOnlineProbe() {
  onlineProbeTimer = null

  if (!map || !osmLikelyDown || mapEngine.value === 'pmtiles') {
    return
  }

  const available = await probeOsmTile()

  if (available && map && osmLikelyDown) {
    restoreOnlineBaseLayer()
    return
  }

  const delay = Math.min(
    OSM_RETRY_MIN_DELAY * 2 ** onlineProbeAttempt,
    OSM_RETRY_MAX_DELAY
  )

  onlineProbeAttempt = Math.min(onlineProbeAttempt + 1, 4)
  scheduleOnlineProbe(delay)
}

/* OSM снова отвечает → возвращаем онлайн-слой. */
function restoreOnlineBaseLayer() {
  if (!map || mapEngine.value === 'pmtiles') {
    return
  }

  clearOnlineProbe()
  onlineProbeAttempt = 0
  osmLikelyDown = false

  /*
   * Если PMTiles так и не открылся, на карте остался слой OSM —
   * он сам подхватит тайлы, как только они пойдут. Иначе возвращаем OSM.
   */
  if (baseLayerKind === 'osm') {
    /* Слой остался на карте — просим перезагрузить упавшие тайлы. */
    baseLayer?.redraw?.()
  } else {
    addOsmBaseLayer()
  }

  setMapAutoOffline(false)
  setMapOfflineError('')

  console.info(
    'Albion map: OpenStreetMap снова доступен, включена онлайн-карта.'
  )
}

function setupConnectivityWatchers() {
  if (typeof window === 'undefined') {
    return
  }

  browserOnlineHandler = () => {
    if (
      (baseLayerKind === 'pmtiles' || osmLikelyDown) &&
      mapEngine.value !== 'pmtiles'
    ) {
      scheduleOnlineProbe(0)
    }
  }

  browserOfflineHandler = () => {
    if (baseLayerKind === 'osm') {
      switchToOfflineMap('browser-offline')
    }
  }

  window.addEventListener('online', browserOnlineHandler)
  window.addEventListener('offline', browserOfflineHandler)
}

/* =========================================================
   MAP
   ========================================================= */

function createMap(element) {
  if (!element) {
    throw new Error('Map element not found')
  }

  /* Ждём, пока контейнер получит размеры (защита от 0x0 при инициализации) */
  if (element.clientWidth === 0 || element.clientHeight === 0) {
    return new Promise(resolve => {
      const checkSize = () => {
        if (element.clientWidth > 0 && element.clientHeight > 0) {
          resolve(createMap(element))
        } else {
          requestAnimationFrame(checkSize)
        }
      }
      requestAnimationFrame(checkSize)
    })
  }

  /* Контейнер запоминаем: по его размеру понимаем, видима ли карта. */
  mapElement = element

  if (map) {
    return map
  }

  map = L.map(element, {
    center: DEFAULT_CENTER,
    zoom: DEFAULT_ZOOM,

    /* Нужен markercluster: без maxZoom он падает при добавлении маркеров,
       если тайловый слой (PMTiles) ещё не успел подключиться. */
    maxZoom: 19,

    zoomControl: true,

    preferCanvas: true,

    attributionControl: true,
    attributionControlOptions: {
      prefix: false
    }
  })

  // Убираем стандартный логотип и надпись Leaflet,
  // оставляя атрибуцию OpenStreetMap.
  map.attributionControl.setPrefix(false)

  /*
   * Достаточно крупный масштаб — точки раскрываются в SVG-модели
   * конструкций. Порог общий с подгрузкой значков, см. constructionIcons.
   */
  constructionIconsActive = map.getZoom() >= constructionIconsMinZoom()
  map.on('zoomend', refreshMarkerIconsForZoom)

  /*
   * Событие приходит на каждый кадр панорамирования. Страница на нём
   * делает getBoundingClientRect и реактивные записи, поэтому считаем
   * центр не чаще одного раза за кадр.
   */
  map.on('move', () => {
    if (!map || !centerChangeHandler || centerFrame !== null) {
      return
    }

    centerFrame = requestAnimationFrame(() => {
      centerFrame = null

      if (!map || !centerChangeHandler) {
        return
      }

      const center = map.getCenter()

      centerChangeHandler({
        lat: center.lat,
        lng: center.lng
      })
    })
  })

  /*
   * Двойной клик: страница решает, что делать (в режиме постановки точки
   * клик ставит метку в выбранное место). Масштабирование по двойному
   * клику в этом режиме отключается через setDoubleClickZoomEnabled.
   */
  map.on('dblclick', event => {
    if (!dblClickHandler) {
      return
    }

    dblClickHandler({
      lat: event.latlng.lat,
      lng: event.latlng.lng
    })
  })

  if (mapEngine.value === 'pmtiles') {
    setMapOfflineError('')
    setMapAutoOffline(false)

    createPmtilesLayer(mapPmtilesUrl.value, {
      onError: error => {
        console.error('Albion map: ошибка тайлов PMTiles.', error)
        setMapOfflineError(
          'Не удалось загрузить тайлы офлайн-карты. Проверьте PMTiles-файл.'
        )
      }
    })
      .then(layer => {
        if (!map) {
          return
        }

        replaceBaseLayer(layer, 'pmtiles')
        applyPmtilesBounds(layer)
      })
      .catch(error => {
        console.error('Albion map: не удалось открыть PMTiles.', error)
        setMapOfflineError(
          'Оффлайн-карта недоступна: не удалось открыть PMTiles-файл.'
        )
      })
  } else {
    /*
     * Онлайн-слой OSM с автопереключением: при недоступности тайлов
     * карта уйдёт на локальный PMTiles и вернётся на OSM, когда связь
     * восстановится (см. BASE LAYER выше).
     */
    addOsmBaseLayer()
    setupConnectivityWatchers()
  }

  clusterGroup = L.markerClusterGroup({
    chunkedLoading: true,

    chunkInterval: 100,

    chunkDelay: 20,

    removeOutsideVisibleBounds: true,

    maxClusterRadius: 60,

    disableClusteringAtZoom: 15,

    spiderfyOnMaxZoom: true,

    showCoverageOnHover: false,

    zoomToBoundsOnClick: true
  })

  map.addLayer(clusterGroup)

  resizeObserver = new ResizeObserver(() => {
    invalidateSize()
  })

  resizeObserver.observe(element)

  return map
}

/* =========================================================
   MARKERS
   ========================================================= */

/*
 * Ширины попапа по раскладке (`popupLayout` — число ВИДИМЫХ карточек, а не
 * сырое число сторон: иначе призматрон A(1)+A(2)+A(3) получал широкую обёртку
 * при узком контенте).
 *
 * Тройная раскладка (пиллар со сторонами A, B, C) размечается в 600 px
 * (`.popup-triple`), поэтому её обёртка шире двойной: при общей ширине 550 px
 * третья карточка обрезалась — у цены не влезали «₽» и «/ мес.», у месяца
 * срезался край кнопки. Класс `.albion-popup-double` у тройной остаётся:
 * на нём держатся общие правила широкого попапа и тройной сетки.
 */
const POPUP_LAYOUT = {
  single: {
    className: 'albion-popup albion-popup-single',
    maxWidth: 340,
    minWidth: 300,
    autoPanPadding: [30, 30]
  },
  double: {
    className: 'albion-popup albion-popup-double',
    maxWidth: 580,
    minWidth: 540,
    autoPanPadding: [40, 40]
  },
  triple: {
    className: 'albion-popup albion-popup-double albion-popup-triple',
    maxWidth: 630,
    minWidth: 600,
    autoPanPadding: [40, 40]
  }
}

function popupOptions(layout) {
  const sizes = POPUP_LAYOUT[layout] || POPUP_LAYOUT.single

  return {
    className: sizes.className,

    maxWidth: sizes.maxWidth,

    minWidth: sizes.minWidth,

    /*
     * Потолок по высоте. Обёртка попапа (`.leaflet-popup-content-wrapper`)
     * обрезает содержимое по overflow: hidden, а Leaflet включает прокрутку
     * только когда задан maxHeight — без него на низком экране нижняя часть
     * попапа (фото, месяцы) была недоступна.
     */
    maxHeight: popupMaxHeight(),

    closeButton: true,

    autoPan: true,

    autoPanPadding: sizes.autoPanPadding
  }
}

/*
 * Высота попапа ограничена высотой карты: чтобы попап влезал целиком вместе
 * с «хвостиком». Для скрытой карты (нулевой размер) берём запасное значение,
 * иначе попап открывался бы высотой в 0 из-за защитного минимума.
 */
function popupMaxHeight() {
  const size = map?.getSize()
  const height = size && size.y > 0 ? size.y : window.innerHeight

  return Math.max(240, Math.round(height - 80))
}

/*
 * Карта уже нарисованных маркеров: ключ точки → запись.
 *
 * Нужна, чтобы при смене фильтра переиспользовать существующие маркеры,
 * а не сносить и пересоздавать все (см. renderMarkers).
 */
const markerByKey = new Map()

/* Отложенный пересчёт размеров карты (см. invalidateSize). */
let invalidateTimer = null

/* Ленивый попап: разметка собирается при открытии и читает свежие items. */
function lazyPopupContent(entry) {
  entry.html = popupContent(entry.items)

  return entry.html
}

function bindLazyPopup(entry, layout) {
  entry.marker.bindPopup(() => lazyPopupContent(entry), popupOptions(layout))
}

/* Ключ состава метки: по нему видно, что данные точки сменились. */
function itemsKeyOf(items) {
  return items.map(item => String(item?.id ?? '')).join(',')
}

/*
 * Создаёт маркер для группы сторон. Возвращает запись для markerByKey
 * либо null, если координат нет.
 */
function buildMarker(items, layout, lazy) {
  /*
   * Координаты берём из первой прошедшей стороны.
   * Обычно A и B физически имеют одинаковые координаты.
   */
  const first = items[0]

  const lat = Number(first.lat)
  const lng = Number(first.lng)

  if (!Number.isFinite(lat) || !Number.isFinite(lng)) {
    return null
  }

  const color = markerColor(items)

  const marker = L.marker([lat, lng], {
    icon: markerIconFor(items, color, constructionIconsActive),

    keyboard: true,

    riseOnHover: true,

    title: first.address || first.name || 'Рекламная конструкция'
  })

  const entry = {
    marker,
    items,
    itemsKey: itemsKeyOf(items),
    html: '',
    layout,
    lazy,
    color,
    spin: hasMixedFormats(items),
    lat,
    lng
  }

  if (lazy) {
    bindLazyPopup(entry, layout)
  } else {
    entry.html = popupContent(items)
    marker.bindPopup(entry.html, popupOptions(layout))
  }

  return entry
}

/*
 * Дифф-обновление маркеров вместо полного пересоздания.
 *
 * Перебираем группы физических точек и для каждой:
 *   - новую точку добавляем;
 *   - существующую переиспользуем: меняем координаты/цвет/попап только если
 *     они реально изменились (сравнение с прошлым состоянием в markerByKey);
 *   - исчезнувшие точки удаляем.
 *
 * Это убирает «мигание» и лишнюю работу при каждом изменении фильтра.
 */
function renderMarkers() {
  if (!map || !clusterGroup) {
    return
  }

  const normalized = normalizeItems(constructions)

  const groups = groupConstructions(normalized)

  const nextKeys = new Set()

  for (const group of groups) {
    const items = uniqueSides(group.items)

    if (!items.length) {
      continue
    }

    const first = items[0]

    const lat = Number(first.lat)
    const lng = Number(first.lng)

    if (!Number.isFinite(lat) || !Number.isFinite(lng)) {
      continue
    }

    const key = group.key

    nextKeys.add(key)

    const layout = popupLayout(items)

    const color = markerColor(items)

    const lazy = lazyPopups.value

    let entry = markerByKey.get(key)

    // Новая точка — создаём и добавляем.
    if (!entry) {
      entry = buildMarker(items, layout, lazy)

      if (!entry) {
        continue
      }

      clusterGroup.addLayer(entry.marker)

      markerByKey.set(key, entry)

      continue
    }

    /*
     * Состав метки сравниваем по id: массив пересобирается на каждой
     * отрисовке, поэтому проверка по ссылке была всегда истинной.
     */
    const itemsKey = itemsKeyOf(items)
    const itemsChanged = entry.itemsKey !== itemsKey

    entry.itemsKey = itemsKey
    entry.items = items

    // Точка уже на карте — правим только то, что изменилось.
    if (entry.lat !== lat || entry.lng !== lng) {
      entry.marker.setLatLng([lat, lng])
      entry.lat = lat
      entry.lng = lng
    }

    const spin = hasMixedFormats(items)

    if (entry.color !== color || entry.spin !== spin) {
      entry.marker.setIcon(markerIconFor(items, color))
      entry.color = color
      entry.spin = spin
    }

    if (entry.lazy !== lazy || entry.layout !== layout) {
      // Смена режима или компоновки — нужна повторная привязка попапа.
      entry.lazy = lazy
      entry.layout = layout

      if (lazy) {
        bindLazyPopup(entry, layout)
      } else {
        entry.html = popupContent(items)
        entry.marker.bindPopup(entry.html, popupOptions(layout))
      }
    } else if (lazy) {
      /*
       * Открытый попап обновляем через update(): контент — функция, она
       * заново собирает разметку из свежих items. Раньше сюда передавали
       * готовую строку, функция-билдер терялась, и следующее открытие метки
       * показывало разметку на момент прошлой смены фильтра.
       */
      if (itemsChanged && entry.marker.isPopupOpen()) {
        entry.marker.getPopup()?.update()
      }
    } else {
      const html = popupContent(items)

      if (entry.html !== html) {
        entry.marker.setPopupContent(html)
        entry.html = html
      }
    }
  }

  // Точки, которые больше не проходят фильтр, убираем с карты.
  for (const [key, entry] of markerByKey) {
    if (!nextKeys.has(key)) {
      clusterGroup.removeLayer(entry.marker)
      markerByKey.delete(key)
    }
  }

  mapDebug(
    `Albion map: ${normalized.length} visible / ${constructions.length} filtered`
  )

  mapDebug(
    `Albion map: ${groups.length} physical constructions / ${markerByKey.size} markers`
  )
}

function scheduleRender() {
  if (renderTimer) {
    clearTimeout(renderTimer)
  }

  renderTimer = setTimeout(() => {
    renderTimer = null
    renderMarkers()
  }, 0)
}

/* =========================================================
   PUBLIC DATA API
   ========================================================= */

function setConstructions(items, months = []) {
  /*
   * Фильтрация меняет только набор маркеров. Центр и масштаб не трогаем:
   * setView на каждое изменение отменял flyTo к городу и генерировал
   * лишние события move.
   */
  constructions = Array.isArray(items) ? items : []

  selectedMonths = Array.isArray(months) ? months : []

  scheduleRender()
}

function setCenterChangeHandler(handler) {
  centerChangeHandler = typeof handler === 'function' ? handler : null

  if (map && centerChangeHandler) {
    const center = map.getCenter()

    centerChangeHandler({
      lat: center.lat,
      lng: center.lng
    })
  }
}

function setDoubleClickHandler(handler) {
  dblClickHandler = typeof handler === 'function' ? handler : null
}

/*
 * Масштаб двойным кликом. В режиме постановки точки он выключается:
 * иначе двойной клик одновременно ставил бы метку и приближал карту.
 * Колесо и кнопки «+/-» при этом продолжают работать.
 */
function setDoubleClickZoomEnabled(enabled) {
  if (!map || !map.doubleClickZoom) {
    return
  }

  if (enabled) {
    map.doubleClickZoom.enable()
  } else {
    map.doubleClickZoom.disable()
  }
}

function getCoordinatesAtScreenPoint(clientX, clientY) {
  if (!map) {
    return null
  }

  const rect = map.getContainer().getBoundingClientRect()

  const x = clientX - rect.left
  const y = clientY - rect.top

  const point = map.containerPointToLatLng([x, y])

  return {
    lat: point.lat,
    lng: point.lng
  }
}

/*
 * Обратное к getCoordinatesAtScreenPoint: координаты → точка на экране
 * (в клиентских пикселях). Нужно, чтобы вернуть перетаскиваемую метку
 * на место зафиксированной точки после сдвига/зума карты.
 */
function getScreenPointAtCoordinates(lat, lng) {
  if (!map) {
    return null
  }

  const latitude = Number(lat)
  const longitude = Number(lng)

  if (!Number.isFinite(latitude) || !Number.isFinite(longitude)) {
    return null
  }

  const rect = map.getContainer().getBoundingClientRect()

  const point = map.latLngToContainerPoint([latitude, longitude])

  return {
    x: rect.left + point.x,
    y: rect.top + point.y
  }
}

function setMapDraggingEnabled(enabled) {
  if (!map) {
    return
  }

  if (enabled) {
    map.dragging.enable()
  } else {
    map.dragging.disable()
  }
}

function setSearchPoint(lat, lng) {
  if (!map) {
    return
  }

  const latitude = Number(lat)
  const longitude = Number(lng)

  if (!Number.isFinite(latitude) || !Number.isFinite(longitude)) {
    return
  }

  const position = [latitude, longitude]

  if (!searchPointMarker) {
    searchPointMarker = L.marker(position, {
      /* Тот же пин-домик, что и перетаскиваемая метка: остриё в точке. */
      icon: L.icon({
        iconUrl: searchPointIconHref(),
        iconSize: [SEARCH_POINT_ICON.width, SEARCH_POINT_ICON.height],
        iconAnchor: [SEARCH_POINT_ICON.width / 2, SEARCH_POINT_ICON.height]
      }),

      /*
       * Метка только сообщает о наведении: чип «Убрать точку» рисует
       * страница — одинаково для обоих движков и без подсказок Leaflet,
       * которые закрываются, как только курсор уходит с метки. Клик по
       * метке ничего не делает.
       */
      interactive: true,
      keyboard: false,
      zIndexOffset: 1000
    }).addTo(map)

    searchPointMarker.on('mouseover', () => {
      if (typeof searchPointHoverHandler === 'function') {
        searchPointHoverHandler(true)
      }
    })

    searchPointMarker.on('mouseout', () => {
      if (typeof searchPointHoverHandler === 'function') {
        searchPointHoverHandler(false)
      }
    })

    searchPointMarker.on('click', () => {
      if (typeof searchPointClickHandler === 'function') {
        searchPointClickHandler()
      }
    })
  } else {
    searchPointMarker.setLatLng(position)
  }
}

/* Наведение на метку поиска: колбэк задаёт страница (чип «Убрать точку»). */
function setSearchPointHoverHandler(handler) {
  searchPointHoverHandler = typeof handler === 'function' ? handler : null
}

/*
 * Клик по метке поиска: страница переходит в закладку «Поиск по точке»
 * (там радиус, сброс и правка точки). Метку при этом не убираем.
 */
function setSearchPointClickHandler(handler) {
  searchPointClickHandler = typeof handler === 'function' ? handler : null
}

function clearSearchPoint() {
  if (!searchPointMarker) {
    return
  }

  searchPointMarker.remove()
  searchPointMarker = null
}

function setSearchRadius(lat, lng, radius) {
  if (!map) {
    return
  }

  const latitude = Number(lat)
  const longitude = Number(lng)
  const distance = Number(radius)

  if (
    !Number.isFinite(latitude) ||
    !Number.isFinite(longitude) ||
    !Number.isFinite(distance) ||
    distance <= 0
  ) {
    return
  }

  const position = [latitude, longitude]

  if (!searchRadiusCircle) {
    searchRadiusCircle = L.circle(position, {
      radius: distance,
      color: '#e12a1f',
      weight: 2,
      opacity: 0.85,
      fillColor: '#e12a1f',
      fillOpacity: 0.1,
      interactive: false
    }).addTo(map)

    if (searchRadiusCircle.bringToBack) {
      searchRadiusCircle.bringToBack()
    }
  } else {
    searchRadiusCircle.setLatLng(position)
    searchRadiusCircle.setRadius(distance)
  }
}

function clearSearchRadius() {
  if (!searchRadiusCircle) {
    return
  }

  searchRadiusCircle.remove()
  searchRadiusCircle = null
}

/* Карта получила размер (вкладка «Карта» видима)? */
function hasMapSize() {
  return Boolean(
    mapElement && mapElement.clientWidth > 0 && mapElement.clientHeight > 0
  )
}

/*
 * Применяет отложенный центр, когда карта стала видимой: страница может
 * попросить центрирование, пока открыт «Список» (карта скрыта v-show).
 */
function applyPendingCenter() {
  if (!pendingCenter || !map || !hasMapSize()) {
    return
  }

  const { lat, lng, zoom } = pendingCenter

  pendingCenter = null

  map.flyTo([lat, lng], zoom, {
    duration: 0.8
  })
}

function setMapCenter(lat, lng, zoom = 14) {
  if (!map) {
    return
  }

  const latitude = Number(lat)
  const longitude = Number(lng)

  if (!Number.isFinite(latitude) || !Number.isFinite(longitude)) {
    return
  }

  /* Скрытая карта: запоминаем цель и ждём появления размера. */
  if (!hasMapSize()) {
    pendingCenter = { lat: latitude, lng: longitude, zoom }
    invalidateSize()
    return
  }

  pendingCenter = null

  map.flyTo([latitude, longitude], zoom, {
    duration: 0.8
  })
}

function getVisibleConstructions() {
  if (!map) {
    return []
  }

  const bounds = map.getBounds()

  return constructions.filter(item => {
    const lat = Number(item?.lat)
    const lng = Number(item?.lng)

    if (!Number.isFinite(lat) || !Number.isFinite(lng)) {
      return false
    }

    return bounds.contains([lat, lng])
  })
}

/* =========================================================
   REGION
   ========================================================= */

/* Внешние кольца области из GeoJSON в формате Leaflet [lat, lng]. */
function geojsonOuterRings(geojson) {
  const features =
    geojson?.type === 'FeatureCollection'
      ? geojson.features || []
      : geojson?.type === 'Feature'
        ? [geojson]
        : geojson?.geometry
          ? [{ geometry: geojson.geometry }]
          : []

  const rings = []

  for (const feature of features) {
    const geometry = feature?.geometry

    if (!geometry) {
      continue
    }

    if (geometry.type === 'Polygon') {
      rings.push(geometry.coordinates[0])
    } else if (geometry.type === 'MultiPolygon') {
      for (const polygon of geometry.coordinates) {
        if (polygon[0]) {
          rings.push(polygon[0])
        }
      }
    }
  }

  return rings.map(ring => ring.map(([lng, lat]) => [lat, lng]))
}

async function loadRegion() {
  const current = map

  if (!current) {
    return
  }

  try {
    const response = await fetch('/rostov-region.geojson')

    if (!response.ok) {
      throw new Error(`GeoJSON error: ${response.status}`)
    }

    const geojson = await response.json()

    // Карту могли уничтожить, пока грузился GeoJSON — тогда map уже null,
    // и обращение к нему бросало бы TypeError.
    if (map !== current) {
      return
    }

    if (regionLayer) {
      current.removeLayer(regionLayer)
      regionLayer = null
    }

    if (maskLayer) {
      current.removeLayer(maskLayer)
      maskLayer = null
    }

    /*
     * Маска: всё ВНЕ Ростовской области затемняем серым.
     * Полигон мира с «дыркой» по области (fillRule: evenodd).
     */
    const rings = geojsonOuterRings(geojson)

    const worldRing = [
      [90, -180],
      [90, 180],
      [-90, 180],
      [-90, -180],
      [90, -180]
    ]

    maskLayer = L.polygon([worldRing, ...rings], {
      stroke: false,
      fill: true,
      fillColor: '#2f383f',
      fillOpacity: 0.82,
      fillRule: 'evenodd',
      interactive: false
    })

    maskLayer.addTo(current)

    if (maskLayer.bringToBack) {
      maskLayer.bringToBack()
    }

    /* Граница области — поверх маски. */
    regionLayer = L.geoJSON(geojson, {
      style: {
        color: '#5b6670',
        weight: 1.5,
        opacity: 0.9,

        fill: false,

        fillOpacity: 0
      },

      interactive: false
    })

    regionLayer.addTo(current)

    mapDebug('Albion Map: Ростовская область и маска загружены')
  } catch (error) {
    console.error('Albion Map: ошибка загрузки GeoJSON', error)
  }
}

/* =========================================================
   UTILS
   ========================================================= */

function invalidateSize() {
  const current = map

  if (!current) {
    return
  }

  /*
   * Таймер один: при перетаскивании окна ResizeObserver шлёт события пачкой,
   * и без отмены копились десятки пересчётов. id храним, чтобы снять его
   * в destroyMap.
   */
  if (invalidateTimer) {
    clearTimeout(invalidateTimer)
  }

  invalidateTimer = setTimeout(() => {
    invalidateTimer = null

    /*
     * За время ожидания карту могли уничтожить (уход со страницы) —
     * тогда map уже null, и обращение к нему бросало TypeError.
     */
    if (map === current) {
      current.invalidateSize()

      /* Размер появился — можно применить отложенный центр. */
      applyPendingCenter()
    }
  }, 100)
}

function destroyMap() {
  clearIconShrink()

  /* Автопереключение OSM ⇄ PMTiles: снимаем таймеры и подписки. */
  clearOnlineProbe()
  onlineProbeAttempt = 0
  offlineSwitchInProgress = false
  osmLikelyDown = false
  osmTileErrors = 0

  if (typeof window !== 'undefined') {
    if (browserOnlineHandler) {
      window.removeEventListener('online', browserOnlineHandler)
    }

    if (browserOfflineHandler) {
      window.removeEventListener('offline', browserOfflineHandler)
    }
  }

  browserOnlineHandler = null
  browserOfflineHandler = null

  baseLayer = null
  baseLayerKind = ''
  setMapAutoOffline(false)

  searchPointHoverHandler = null
  searchPointClickHandler = null

  clearSearchPoint()
  clearSearchRadius()

  mapElement = null
  pendingCenter = null

  if (invalidateTimer) {
    clearTimeout(invalidateTimer)
    invalidateTimer = null
  }

  if (renderTimer) {
    clearTimeout(renderTimer)
    renderTimer = null
  }

  if (centerFrame !== null) {
    cancelAnimationFrame(centerFrame)
    centerFrame = null
  }

  if (resizeObserver) {
    resizeObserver.disconnect()
    resizeObserver = null
  }

  if (regionLayer && map) {
    map.removeLayer(regionLayer)
  }

  regionLayer = null

  if (maskLayer && map) {
    map.removeLayer(maskLayer)
  }

  maskLayer = null

  if (clusterGroup) {
    clusterGroup.clearLayers()
  }

  clusterGroup = null

  markerByKey.clear()

  if (map) {
    map.remove()
  }

  map = null
  centerChangeHandler = null
  dblClickHandler = null
  constructionIconsActive = false
  constructions = []
  selectedMonths = []
}

function fitToConstructions(items = constructions) {
  if (!map) {
    return
  }

  const normalized = normalizeItems(items)

  if (!normalized.length) {
    return
  }

  const bounds = L.latLngBounds(
    normalized.map(item => [Number(item.lat), Number(item.lng)])
  )

  if (bounds.isValid()) {
    map.fitBounds(bounds, {
      padding: [30, 30],
      maxZoom: 13
    })
  }
}

function focusToItems(items, predicate) {
  if (!map) {
    return
  }

  const source = Array.isArray(items) ? items : []

  const matched = source.filter(item => {
    try {
      return typeof predicate === 'function' ? predicate(item) : true
    } catch {
      return false
    }
  })

  const normalized = normalizeItems(matched)

  if (!normalized.length) {
    return
  }

  const points = normalized.map(item => [Number(item.lat), Number(item.lng)])

  /*
   * Одна точка:
   * плавно переходим непосредственно к конструкции.
   */
  if (points.length === 1) {
    map.flyTo(points[0], 14, {
      duration: 0.8
    })
    return
  }

  /*
   * Несколько конструкций:
   * показываем весь город/район.
   */
  const bounds = L.latLngBounds(points)

  if (bounds.isValid()) {
    map.flyToBounds(bounds, {
      padding: [60, 60],
      maxZoom: 14,
      duration: 0.8
    })
  }
}

/* =========================================================
   EXPORT
   ========================================================= */

export function useMap() {
  return {
    createMap,

    setConstructions,

    getVisibleConstructions,

    loadRegion,

    invalidateSize,

    fitToConstructions,
    focusToItems,
    setCenterChangeHandler,
    setMapCenter,

    setDoubleClickHandler,
    setDoubleClickZoomEnabled,

    setSearchPoint,
    clearSearchPoint,
    setSearchPointHoverHandler,
    setSearchPointClickHandler,

    getCoordinatesAtScreenPoint,
    getScreenPointAtCoordinates,
    setMapDraggingEnabled,

    setSearchRadius,
    clearSearchRadius,

    destroyMap
  }
}
