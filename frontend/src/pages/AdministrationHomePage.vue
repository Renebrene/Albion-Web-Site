<template>
  <q-page class="administration-home">
    <div class="page-header">
      <div>
        <div class="eyebrow">АДМИНИСТРАЦИЯ</div>
        <h1>ГЛАВНАЯ СТРАНИЦА</h1>
        <p>Слайды, специальные предложения, города/районы и сообщения формы.</p>
      </div>

      <div class="header-actions">
        <q-btn
          color="primary"
          no-caps
          label="Обновить"
          :loading="loading"
          :disable="!dirty || loading"
          @click="load"
        />
        <q-btn
          flat
          no-caps
          icon="arrow_back"
          label="Назад"
          @click="router.push('/administration/dashboard')"
        />
      </div>
    </div>

    <p v-if="error" class="error-text">{{ error }}</p>
    <p v-if="success" class="success-text">{{ success }}</p>

    <q-tabs
      v-model="tab"
      dense
      no-caps
      align="left"
      class="home-tabs"
      active-color="primary"
      indicator-color="primary"
    >
      <q-tab name="slides" label="Слайды" />
      <q-tab name="promos" label="Специальные предложения" />
      <q-tab name="videos" label="Видео-заставки" />
      <q-tab name="geo" label="Города и сообщения" />
    </q-tabs>

    <div v-show="tab === 'slides'">
      <div class="toolbar">
        <q-btn
          color="primary"
          no-caps
          icon="add"
          label="Добавить слайд"
          @click="addSlide"
        />
        <span class="hint">
          Верхний слайд (★) листается горизонтальными карточками по стрелкам и
          автоматически раз в 8 сек.
        </span>
      </div>

      <div
        v-for="(slide, slideIndex) in slides"
        :key="slide.id"
        class="slide-card"
        :class="{ 'is-hero': slide.is_hero }"
      >
        <div class="slide-head">
          <span class="slide-order">#{{ slideIndex + 1 }}</span>
          <span v-if="slide.is_hero" class="badge badge-hero">★ верхний</span>
          <span
            class="badge"
            :class="slide.is_active ? 'badge-on' : 'badge-off'"
            >{{ slide.is_active ? 'активен' : 'скрыт' }}</span
          >

          <span class="slide-head-actions">
            <q-btn
              flat
              dense
              round
              icon="arrow_upward"
              title="Выше"
              :disable="slideIndex === 0"
              @click="moveSlide(slide, -1)"
            />
            <q-btn
              flat
              dense
              round
              icon="arrow_downward"
              title="Ниже"
              :disable="slideIndex === slides.length - 1"
              @click="moveSlide(slide, 1)"
            />
            <q-btn
              flat
              dense
              no-caps
              label="Сделать верхним"
              :disable="slide.is_hero"
              @click="setHero(slide)"
            />
            <q-btn
              flat
              dense
              no-caps
              :label="slide.is_active ? 'Скрыть' : 'Показать'"
              @click="toggleActive(slide)"
            />
            <q-btn
              color="negative"
              flat
              dense
              no-caps
              label="Удалить"
              @click="removeSlide(slide)"
            />
          </span>
        </div>

        <div class="grid">
          <label class="field">
            <span>Тип слайда</span>
            <q-select
              v-model="slide.kind"
              :options="KIND_OPTIONS"
              dense
              outlined
              emit-value
              map-options
            />
          </label>

          <label class="field">
            <span>Заголовок</span>
            <q-input v-model="slide.title" dense outlined />
          </label>

          <label class="field">
            <span>Текст</span>
            <q-input
              v-model="slide.text"
              dense
              outlined
              type="textarea"
              autogrow
            />
          </label>

          <label class="field">
            <span>Текст кнопки</span>
            <q-input
              v-model="slide.button_label"
              dense
              outlined
              placeholder="Оставить заявку"
            />
          </label>

          <label class="field">
            <span>Ссылка кнопки</span>
            <q-input
              v-model="slide.button_url"
              dense
              outlined
              placeholder="/vozmozhnosti"
            />
          </label>
        </div>

        <!-- Баннер-дорога: код и настройки — в отдельной закладке. -->
        <div v-if="slide.kind === 'road-banner'" class="banner-link">
          <div class="items-title">Баннер-дорога</div>
          <p class="hint">
            Код поведения, ракурс камеры и остальные настройки — в отдельной
            закладке «Баннер-дорога».
          </p>
          <q-btn
            color="primary"
            no-caps
            label="Открыть «Баннер-дорога»"
            @click="router.push('/administration/roadrunner?tab=banner')"
          />
        </div>

        <div class="photo-row">
          <div
            class="photo-preview"
            :style="
              slidePreviewImage(slide)
                ? { backgroundImage: `url('${slidePreviewImage(slide)}')` }
                : undefined
            "
          >
            <span v-if="!slidePreviewImage(slide)">нет фото</span>
          </div>

          <div class="photo-actions">
            <MediaSourceButtons
              dense
              section="Слайдеры"
              @pick="p => pickSlideImage(slide, p)"
              @notify="onMediaNotify"
            />
            <q-btn
              v-if="slidePreviewImage(slide)"
              flat
              dense
              no-caps
              label="Убрать фото"
              @click="clearSlidePhoto(slide)"
            />
          </div>
        </div>

        <div class="save-row">
          <q-btn
            color="primary"
            no-caps
            label="Сохранить слайд"
            :loading="savingKey === `slide-${slide.id}`"
            :disable="!dirty"
            @click="saveSlide(slide)"
          />
        </div>

        <!-- Кнопки слайда (у верхнего hero кнопки задаются у карточек) -->
        <div v-if="!slide.is_hero" class="buttons-block">
          <div class="items-title">
            Кнопки
            <q-btn
              flat
              dense
              no-caps
              icon="add"
              label="Добавить кнопку"
              @click="addSlideButton(slide)"
            />
          </div>

          <div v-for="btn in slide.buttons" :key="btn.id" class="button-row">
            <q-input
              v-model="btn.label"
              dense
              outlined
              placeholder="Текст кнопки"
              class="btn-label"
            />
            <q-input
              v-model="btn.url"
              dense
              outlined
              placeholder="/vozmozhnosti или #form"
              class="btn-url"
            />
            <q-select
              v-model="btn.variant"
              :options="BUTTON_VARIANTS"
              emit-value
              map-options
              dense
              outlined
              class="btn-variant"
            />
            <q-btn
              outline
              dense
              no-caps
              label="Сохранить"
              :loading="savingKey === `btn-${btn.id}`"
              :disable="!dirty"
              @click="saveButton(btn)"
            />
            <q-btn
              color="negative"
              flat
              dense
              no-caps
              label="Удалить"
              @click="removeButton(btn)"
            />
          </div>

          <div v-if="!(slide.buttons && slide.buttons.length)" class="hint">
            Кнопок нет — показывается стандартная кнопка слайда.
          </div>
        </div>

        <!-- Карточки верхнего слайда -->
        <div v-if="slide.is_hero" class="items-block">
          <div class="items-title">
            Горизонтальные карточки
            <q-btn
              flat
              dense
              no-caps
              icon="add"
              label="Добавить"
              @click="addItem(slide)"
            />
          </div>

          <div
            v-for="(item, itemIndex) in slide.items"
            :key="item.id"
            class="item-card"
          >
            <div class="slide-head">
              <span class="slide-order">карточка {{ itemIndex + 1 }}</span>
              <span class="slide-head-actions">
                <q-btn
                  flat
                  dense
                  round
                  icon="arrow_upward"
                  title="Выше"
                  :disable="itemIndex === 0"
                  @click="moveItem(slide, item, -1)"
                />
                <q-btn
                  flat
                  dense
                  round
                  icon="arrow_downward"
                  title="Ниже"
                  :disable="itemIndex === slide.items.length - 1"
                  @click="moveItem(slide, item, 1)"
                />
                <q-btn
                  color="negative"
                  flat
                  dense
                  no-caps
                  label="Удалить"
                  @click="removeItem(slide, item)"
                />
              </span>
            </div>

            <div class="grid">
              <label class="field">
                <span>Надзаголовок</span>
                <q-input
                  v-model="item.eyebrow"
                  dense
                  outlined
                  placeholder="Группа компаний"
                />
              </label>
              <label class="field">
                <span>Название/заголовок</span>
                <q-input
                  v-model="item.title"
                  dense
                  outlined
                  placeholder="АЛЬБИОН"
                />
              </label>
              <label class="field">
                <span>Слоган (крупно)</span>
                <q-input v-model="item.slogan" dense outlined />
              </label>
              <label class="field">
                <span>Описание</span>
                <q-input
                  v-model="item.text"
                  dense
                  outlined
                  type="textarea"
                  autogrow
                />
              </label>
              <label class="field">
                <span>Кнопка 1: текст</span>
                <q-input v-model="item.button_label" dense outlined />
              </label>
              <label class="field">
                <span>Кнопка 1: ссылка</span>
                <q-input
                  v-model="item.button_url"
                  dense
                  outlined
                  placeholder="/vozmozhnosti"
                />
              </label>
              <label class="field">
                <span>Кнопка 2: текст</span>
                <q-input v-model="item.button2_label" dense outlined />
              </label>
              <label class="field">
                <span>Кнопка 2: ссылка</span>
                <q-input
                  v-model="item.button2_url"
                  dense
                  outlined
                  placeholder="#form"
                />
              </label>
              <label class="field">
                <span>Доп. блок</span>
                <q-select
                  v-model="item.extra"
                  :options="EXTRA_OPTIONS"
                  emit-value
                  map-options
                  dense
                  outlined
                />
              </label>
            </div>

            <div class="photo-row">
              <div
                class="photo-preview"
                :style="
                  item.image
                    ? { backgroundImage: `url('${item.image}')` }
                    : undefined
                "
              >
                <span v-if="!item.image">нет фото</span>
              </div>

              <div class="photo-actions">
                <MediaSourceButtons
                  dense
                  section="Слайдеры"
                  @pick="
                    p => {
                      item.image = p.url
                      saveItem(item)
                    }
                  "
                  @notify="onMediaNotify"
                />
                <q-btn
                  v-if="item.image"
                  flat
                  dense
                  no-caps
                  label="Убрать фото"
                  @click="clearItemPhoto(item)"
                />
              </div>
            </div>

            <div class="save-row">
              <q-btn
                outline
                no-caps
                label="Сохранить карточку"
                :loading="savingKey === `item-${item.id}`"
                :disable="!dirty"
                @click="saveItem(item)"
              />
            </div>

            <!-- Кнопки карточки hero -->
            <div class="buttons-block">
              <div class="items-title">
                Кнопки карточки
                <q-btn
                  flat
                  dense
                  no-caps
                  icon="add"
                  label="Добавить кнопку"
                  @click="addItemButton(item)"
                />
              </div>

              <div v-for="btn in item.buttons" :key="btn.id" class="button-row">
                <q-input
                  v-model="btn.label"
                  dense
                  outlined
                  placeholder="Текст кнопки"
                  class="btn-label"
                />
                <q-input
                  v-model="btn.url"
                  dense
                  outlined
                  placeholder="/vozmozhnosti или #form"
                  class="btn-url"
                />
                <q-select
                  v-model="btn.variant"
                  :options="BUTTON_VARIANTS"
                  emit-value
                  map-options
                  dense
                  outlined
                  class="btn-variant"
                />
                <q-btn
                  outline
                  dense
                  no-caps
                  label="Сохранить"
                  :loading="savingKey === `btn-${btn.id}`"
                  :disable="!dirty"
                  @click="saveButton(btn)"
                />
                <q-btn
                  color="negative"
                  flat
                  dense
                  no-caps
                  label="Удалить"
                  @click="removeButton(btn)"
                />
              </div>

              <div v-if="!(item.buttons && item.buttons.length)" class="hint">
                Кнопок нет — показываются старые поля «Кнопка 1/2».
              </div>
            </div>
          </div>
        </div>
      </div>

      <div v-if="!slides.length && !loading" class="empty-text">
        Слайдов пока нет — добавьте первый.
      </div>
    </div>

    <div v-show="tab === 'promos'" class="section-card promo-admin">
      <div class="section-title">
        <div>
          <div>Специальные предложения</div>
          <div class="hint"
            >Два объявления под главным слайдом на первом экране. Картинка
            заполняет карточку, текст показывается поверх.</div
          >
        </div>
        <q-btn
          color="primary"
          no-caps
          icon="add"
          label="Добавить объявление"
          @click="addPromo"
        />
      </div>

      <div
        v-for="(promo, promoIndex) in promos"
        :key="promo.id"
        class="promo-card"
      >
        <div class="slide-head">
          <span class="slide-order">#{{ promoIndex + 1 }}</span>
          <span
            class="badge"
            :class="promo.is_active ? 'badge-on' : 'badge-off'"
            >{{ promo.is_active ? 'активно' : 'скрыто' }}</span
          >
          <span class="slide-head-actions">
            <q-btn
              flat
              dense
              round
              icon="arrow_upward"
              :disable="promoIndex === 0"
              @click="movePromo(promo, -1)"
            />
            <q-btn
              flat
              dense
              round
              icon="arrow_downward"
              :disable="promoIndex === promos.length - 1"
              @click="movePromo(promo, 1)"
            />
            <q-btn
              flat
              dense
              no-caps
              :label="promo.is_active ? 'Скрыть' : 'Показать'"
              @click="togglePromoActive(promo)"
            />
            <q-btn
              color="negative"
              flat
              dense
              no-caps
              label="Удалить"
              @click="removePromo(promo)"
            />
          </span>
        </div>

        <div class="grid">
          <label class="field field--full">
            <span>Заголовок (можно в несколько строк)</span>
            <q-input
              v-model="promo.title"
              dense
              outlined
              type="textarea"
              autogrow
            />
          </label>
          <label class="field">
            <span>Ссылка (необязательно)</span>
            <q-input
              v-model="promo.url"
              dense
              outlined
              placeholder="/novosti/... или https://..."
            />
          </label>
          <label class="field">
            <span>Размер шрифта (pt)</span>
            <q-input
              v-model="promo.font_size"
              dense
              outlined
              type="number"
              min="6"
              step="1"
              placeholder="14"
            />
          </label>
          <label class="field field--full">
            <span>Текст/описание (многострочно, поддерживается HTML)</span>
            <q-input
              v-model="promo.text"
              dense
              outlined
              type="textarea"
              autogrow
            />
          </label>
        </div>

        <div class="photo-row">
          <div
            class="photo-preview promo-preview"
            :style="
              promo.image
                ? { backgroundImage: `url('${promo.image}')` }
                : undefined
            "
          >
            <span v-if="!promo.image">нет фото</span>
            <span v-if="promo.title" class="promo-preview-title">{{
              promo.title
            }}</span>
          </div>
          <div class="photo-actions">
            <MediaSourceButtons
              dense
              section="Слайдеры"
              @pick="p => pickPromoImage(promo, p)"
              @notify="onMediaNotify"
            />
            <q-btn
              v-if="promo.image"
              flat
              dense
              no-caps
              label="Убрать фото"
              @click="clearPromoImage(promo)"
            />
          </div>
        </div>

        <div class="photo-row">
          <div class="photo-preview promo-preview video-preview">
            <video
              v-if="promo.video"
              :src="promo.video"
              muted
              playsinline
              preload="metadata"
              class="video-preview-el"
            ></video>
            <span v-else>нет видео</span>
          </div>
          <div class="photo-actions">
            <MediaSourceButtons
              dense
              section="Слайдеры"
              accept="video/*"
              @pick="p => pickPromoVideo(promo, p)"
              @notify="onMediaNotify"
            />
            <q-btn
              v-if="promo.video"
              flat
              dense
              no-caps
              label="Убрать видео"
              @click="clearPromoVideo(promo)"
            />
          </div>
        </div>

        <div class="save-row">
          <q-btn
            color="primary"
            no-caps
            label="Сохранить объявление"
            :loading="savingKey === `promo-${promo.id}`"
            :disable="!dirty"
            @click="savePromo(promo)"
          />
        </div>
      </div>

      <div v-if="!promos.length" class="empty-text"
        >Объявлений пока нет — добавьте первое.</div
      >
    </div>

    <div v-show="tab === 'videos'" class="section-card promo-admin">
      <div class="section-title">
        <div>
          <div>Видео-заставки</div>
          <div class="hint"
            >Плейлист для модуля на главной. Видео берутся из медиатеки (при
            загрузке конвертируются в MP4). В модуле играют по кругу.</div
          >
        </div>
        <q-btn
          color="primary"
          no-caps
          icon="add"
          label="Добавить видео"
          @click="addVideo"
        />
      </div>

      <div
        v-for="(video, videoIndex) in videos"
        :key="video.id"
        class="promo-card"
      >
        <div class="slide-head">
          <span class="slide-order">#{{ videoIndex + 1 }}</span>
          <span
            class="badge"
            :class="video.is_active ? 'badge-on' : 'badge-off'"
            >{{ video.is_active ? 'активно' : 'скрыто' }}</span
          >
          <span class="slide-head-actions">
            <q-btn
              flat
              dense
              round
              icon="arrow_upward"
              :disable="videoIndex === 0"
              @click="moveVideo(video, -1)"
            />
            <q-btn
              flat
              dense
              round
              icon="arrow_downward"
              :disable="videoIndex === videos.length - 1"
              @click="moveVideo(video, 1)"
            />
            <q-btn
              flat
              dense
              no-caps
              :label="video.is_active ? 'Скрыть' : 'Показать'"
              @click="toggleVideoActive(video)"
            />
            <q-btn
              color="negative"
              flat
              dense
              no-caps
              label="Удалить"
              @click="removeVideo(video)"
            />
          </span>
        </div>

        <div class="grid">
          <label class="field field--full">
            <span>Название (для админки)</span>
            <q-input v-model="video.title" dense outlined />
          </label>
          <label class="field field--full">
            <span>Видео URL / путь (MP4)</span>
            <q-input
              v-model="video.video"
              dense
              outlined
              placeholder="/storage/... или https://..."
            />
          </label>
        </div>

        <div class="photo-row">
          <div class="photo-preview promo-preview video-preview">
            <video
              v-if="video.video"
              :src="video.video"
              muted
              playsinline
              preload="metadata"
              class="video-preview-el"
            ></video>
            <span v-else>нет видео</span>
          </div>
          <div class="photo-actions">
            <MediaSourceButtons
              dense
              section="Слайдеры"
              accept="video/*"
              @pick="p => pickVideoMedia(video, p)"
              @notify="onMediaNotify"
            />
            <q-btn
              v-if="video.video"
              flat
              dense
              no-caps
              label="Убрать видео"
              @click="clearVideoMedia(video)"
            />
          </div>
        </div>

        <div class="save-row">
          <q-btn
            color="primary"
            no-caps
            label="Сохранить видео"
            :loading="savingKey === `video-${video.id}`"
            :disable="!dirty"
            @click="saveVideo(video)"
          />
        </div>
      </div>

      <div v-if="!videos.length" class="empty-text"
        >Видео-заставок пока нет — добавьте первую.</div
      >
    </div>
    <div v-show="tab === 'geo'">
      <!-- Geo-контент слайда «Возможности» -->
      <section class="section-card geo-admin">
        <div class="section-title">
          <div>Города, районы и достопримечательности</div>
          <q-btn
            flat
            dense
            no-caps
            label="Обновить"
            :disable="!dirty"
            @click="loadGeo"
          />
        </div>
        <div class="geo-settings-row">
          <q-toggle
            :model-value="geo.settings.map_links_enabled"
            label="Разрешить переходы городов и районов на карту"
            @update:model-value="saveGeoSettings"
          />
          <span class="hint"
            >Отключение оставляет список кликабельным без перехода.</span
          >
        </div>

        <div class="geo-settings-row">
          <q-select
            :model-value="geo.settings.deck_wheel_mode"
            :options="WHEEL_MODES"
            emit-value
            map-options
            dense
            outlined
            class="geo-wheel"
            label="Управление колодой карточек колесом мыши"
            @update:model-value="saveGeoWheelMode"
          />
          <span class="hint">
            Клик по карточке всегда раскрывает описание.
          </span>
        </div>

        <div class="geo-admin-columns">
          <div>
            <div class="items-title">
              Города и районы
              <q-btn
                flat
                dense
                no-caps
                icon="add"
                label="Добавить"
                @click="addGeoLocation"
              />
            </div>
            <div
              v-for="location in geo.locations"
              :key="location.id"
              class="geo-location-admin"
            >
              <div class="geo-admin-row">
                <q-select
                  v-model="location.kind"
                  :options="LOCATION_KINDS"
                  emit-value
                  map-options
                  dense
                  outlined
                  class="geo-kind"
                  @update:model-value="saveGeoLocation(location)"
                />
                <q-input
                  v-model="location.label"
                  dense
                  outlined
                  class="geo-label"
                />
                <q-input
                  v-model="location.map_value"
                  dense
                  outlined
                  class="geo-label"
                  placeholder="Значение для карты"
                />
                <q-toggle
                  v-model="location.is_active"
                  dense
                  @update:model-value="saveGeoLocation(location)"
                />
                <q-btn
                  flat
                  dense
                  color="negative"
                  icon="delete"
                  @click="removeGeoLocation(location)"
                />
              </div>
              <div class="geo-admin-sub">
                <q-input
                  v-model="location.description"
                  dense
                  outlined
                  type="textarea"
                  autogrow
                  class="geo-desc"
                  label="Описание (абзацы — показываются в модальном окне)"
                />
                <div class="geo-admin-sub-side">
                  <q-select
                    v-model="location.cover_attraction_id"
                    :options="attractionsFor(location)"
                    option-value="id"
                    option-label="title"
                    emit-value
                    map-options
                    clearable
                    dense
                    outlined
                    class="geo-cover"
                    label="Фото-обложка (достопримечательность)"
                  />
                  <q-btn
                    outline
                    dense
                    no-caps
                    label="Сохранить"
                    :disable="!dirty"
                    @click="saveGeoLocation(location)"
                  />
                </div>
              </div>
            </div>
          </div>

          <div>
            <div class="items-title">
              Достопримечательности
              <q-btn
                flat
                dense
                no-caps
                icon="add"
                label="Добавить"
                @click="addGeoAttraction"
              />
            </div>
            <div
              v-for="attraction in geo.attractions"
              :key="attraction.id"
              class="geo-attraction-admin"
            >
              <q-input
                v-model="attraction.title"
                dense
                outlined
                label="Название"
              />
              <q-select
                v-model="attraction.location_id"
                :options="geo.locations"
                option-value="id"
                option-label="label"
                emit-value
                map-options
                dense
                outlined
                label="Город/район"
              />
              <q-input
                v-model="attraction.description"
                dense
                outlined
                type="textarea"
                autogrow
                label="Описание"
              />
              <div class="geo-admin-actions">
                <q-btn
                  outline
                  dense
                  no-caps
                  label="Сохранить"
                  :disable="!dirty"
                  @click="saveGeoAttraction(attraction)"
                />
                <q-btn
                  flat
                  dense
                  color="negative"
                  label="Удалить"
                  @click="removeGeoAttraction(attraction)"
                />
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- Сообщения из формы обратной связи -->
      <div class="section-card">
        <div class="section-title">
          Сообщения с формы
          <q-btn
            flat
            dense
            no-caps
            icon="refresh"
            label="Обновить"
            :disable="!dirty"
            @click="loadFeedback"
          />
        </div>

        <div v-for="item in feedback" :key="item.id" class="feedback-card">
          <div class="feedback-head">
            <b>{{ item.name || 'Без имени' }}</b>
            <span v-if="item.phone">· {{ item.phone }}</span>
            <span class="feedback-date">{{
              formatDateTime(item.created_at)
            }}</span>
            <q-btn
              flat
              dense
              no-caps
              color="negative"
              label="Удалить"
              class="feedback-del"
              @click="removeFeedback(item)"
            />
          </div>
          <div class="feedback-msg">{{ item.message }}</div>
        </div>

        <div v-if="!feedback.length" class="empty-text">
          Сообщений пока нет.
        </div>
      </div>
    </div>

    <!-- Уход со страницы с несохранёнными правками. -->
    <q-dialog v-model="leaveDialog" persistent>
      <q-card class="leave-dialog">
        <q-card-section>
          <div class="leave-title">Есть несохранённые изменения</div>
          <div class="leave-text">
            Правки слайдов и гео-блока ещё не сохранены. Если уйти сейчас, они
            пропадут.
          </div>
        </q-card-section>

        <q-card-actions align="right">
          <q-btn
            flat
            no-caps
            color="primary"
            label="Сохранить"
            :disable="!dirty"
            @click="saveBeforeLeave"
          />
          <q-btn flat no-caps label="Остаться" @click="resolveLeave(false)" />
          <q-btn
            unelevated
            no-caps
            color="negative"
            label="Уйти без сохранения"
            @click="resolveLeave(true)"
          />
        </q-card-actions>
      </q-card>
    </q-dialog>
  </q-page>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { onBeforeRouteLeave, useRouter } from 'vue-router'

import MediaSourceButtons from '../components/admin/MediaSourceButtons.vue'
import { adminRequest as request } from '../services/adminApi'

const router = useRouter()

const tab = ref('slides')
const slides = ref([])
const promos = ref([])
const videos = ref([])
const loading = ref(false)
const error = ref('')
const success = ref('')
const savingKey = ref(null)
let successTimer = null

function showSuccess(message) {
  success.value = message
  if (successTimer) clearTimeout(successTimer)
  successTimer = setTimeout(() => {
    success.value = ''
    successTimer = null
  }, 2500)
}

/*
 * Снимки редактируемого состояния по частям: слайды, настройки гео-блока,
 * локации и достопримечательности. Сохранение одной строки не должно
 * выдавать несохранённые правки в соседних строках за уже сохранённые.
 */
const savedSlides = ref(null)
const savedPromos = ref(null)
const savedVideos = ref(null)
const savedGeoSettings = ref(null)
const savedGeoLocations = ref(null)
const savedGeoAttractions = ref(null)

function slidesSnapshot() {
  const result = {}

  for (const slide of slides.value || []) {
    result[String(slide.id)] = JSON.stringify(slide)
  }

  return result
}

function promosSnapshot() {
  const result = {}
  for (const promo of promos.value || []) {
    result[String(promo.id)] = JSON.stringify(promo)
  }
  return result
}

function placesSnapshot(list) {
  const result = {}

  for (const item of list || []) {
    result[String(item.id)] = JSON.stringify(item)
  }

  return result
}

function snapshotsDiffer(current, saved) {
  const keys = new Set([...Object.keys(current), ...Object.keys(saved)])

  for (const key of keys) {
    if (current[key] !== saved[key]) return true
  }

  return false
}

function updatePlaceSnapshot(saved, list, id) {
  if (saved === null) return saved

  const next = { ...saved }
  const key = String(id)
  const item = (list || []).find(entry => String(entry.id) === key)

  if (item) {
    next[key] = JSON.stringify(item)
  } else {
    delete next[key]
  }

  return next
}

function markSlidesSaved() {
  savedSlides.value = slidesSnapshot()
}

function markPromosSaved() {
  savedPromos.value = promosSnapshot()
}

function videosSnapshot() {
  const result = {}
  for (const item of videos.value || [])
    result[String(item.id)] = JSON.stringify(item)
  return result
}

function markVideosSaved() {
  savedVideos.value = videosSnapshot()
}

function markPromoSavedById(id) {
  if (savedPromos.value === null) savedPromos.value = {}
  const next = { ...savedPromos.value }
  const key = String(id)
  const item = (promos.value || []).find(entry => String(entry.id) === key)
  if (item) next[key] = JSON.stringify(item)
  else delete next[key]
  savedPromos.value = next
}

function markSlideSavedById(id, slide) {
  if (savedSlides.value === null) savedSlides.value = {}
  const next = { ...savedSlides.value }
  const key = String(id)
  if (slide) next[key] = JSON.stringify(slide)
  else delete next[key]
  savedSlides.value = next
}

function markGeoSettingsSaved() {
  savedGeoSettings.value = JSON.stringify(geo.value.settings)
}

function markGeoLocationsSaved() {
  savedGeoLocations.value = placesSnapshot(geo.value.locations)
}

function markGeoAttractionsSaved() {
  savedGeoAttractions.value = placesSnapshot(geo.value.attractions)
}

function markGeoLocationSaved(id) {
  savedGeoLocations.value = updatePlaceSnapshot(
    savedGeoLocations.value,
    geo.value.locations,
    id
  )
}

function markGeoAttractionSaved(id) {
  savedGeoAttractions.value = updatePlaceSnapshot(
    savedGeoAttractions.value,
    geo.value.attractions,
    id
  )
}

function markGeoSaved() {
  markGeoSettingsSaved()
  markGeoLocationsSaved()
  markGeoAttractionsSaved()
}

function markSaved() {
  markSlidesSaved()
  markPromosSaved()
  markVideosSaved()
  markGeoSaved()
}

const dirty = computed(() => {
  if (
    savedSlides.value !== null &&
    snapshotsDiffer(slidesSnapshot(), savedSlides.value)
  ) {
    return true
  }

  if (
    savedPromos.value !== null &&
    snapshotsDiffer(promosSnapshot(), savedPromos.value)
  ) {
    return true
  }

  if (
    savedVideos.value !== null &&
    snapshotsDiffer(videosSnapshot(), savedVideos.value)
  ) {
    return true
  }

  if (
    savedGeoSettings.value !== null &&
    JSON.stringify(geo.value.settings) !== savedGeoSettings.value
  ) {
    return true
  }

  if (
    savedGeoLocations.value !== null &&
    snapshotsDiffer(
      placesSnapshot(geo.value.locations),
      savedGeoLocations.value
    )
  ) {
    return true
  }

  if (
    savedGeoAttractions.value !== null &&
    snapshotsDiffer(
      placesSnapshot(geo.value.attractions),
      savedGeoAttractions.value
    )
  ) {
    return true
  }

  return false
})

function isSlideDirtyById(id) {
  if (savedSlides.value === null) return false
  const local = (slides.value || []).find(
    item => String(item.id) === String(id)
  )
  if (!local) return false
  return savedSlides.value[String(id)] !== JSON.stringify(local)
}

/*
 * Обновить слайды ответом сервера.
 * - preserveDirty=false: полный сброс (загрузка/явное обновление).
 * - preserveDirty=true: сохранить несохранённые локальные правки в других
 *   слайдах; forceCleanIds — id слайдов, чью серверную версию принять
 *   (только что сохранённые).
 */
function setSlides(list, { preserveDirty = false, forceCleanIds = [] } = {}) {
  const server = list || []

  if (!preserveDirty || savedSlides.value === null) {
    slides.value = server
    markSlidesSaved()
    return
  }

  const force = new Set(forceCleanIds.map(String))
  const localById = new Map(
    (slides.value || []).map(item => [String(item.id), item])
  )
  const merged = server.map(srv => {
    const id = String(srv.id)
    if (force.has(id)) return srv
    const local = localById.get(id)
    if (!local) return srv
    return isSlideDirtyById(id) ? local : srv
  })

  slides.value = merged

  const next = {}
  for (const srv of server) {
    const id = String(srv.id)
    if (force.has(id) || !localById.has(id) || !isSlideDirtyById(id)) {
      const accepted = merged.find(item => String(item.id) === id) || srv
      next[id] = JSON.stringify(accepted)
    } else {
      next[id] = savedSlides.value[id]
    }
  }
  savedSlides.value = next
}

/*
 * Обёртка запросов к админке. Сохранённое состояние отмечают вызывающие
 * функции — уже после того, как ответ сервера применён к форме.
 */
function requestSaved(path, options = {}) {
  return request(path, options)
}

async function patchSaved(path, body) {
  return requestSaved(path, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body || {})
  })
}

function parseJsonObject(value) {
  try {
    return value ? JSON.parse(value) : null
  } catch {
    return null
  }
}

function addChanged(body, key, current, previous) {
  if (!previous || current !== previous[key]) {
    body[key] = current
  }
}

function savedSlidesById() {
  const result = {}
  for (const [id, raw] of Object.entries(savedSlides.value || {})) {
    result[id] = parseJsonObject(raw)
  }
  return result
}

function savedPlacesById(saved) {
  const result = {}
  for (const [id, raw] of Object.entries(saved || {})) {
    result[id] = parseJsonObject(raw)
  }
  return result
}

function buttonBodyIfChanged(btn, prev) {
  const body = {}
  addChanged(body, 'label', btn.label, prev)
  addChanged(body, 'url', btn.url, prev)
  addChanged(body, 'variant', btn.variant, prev)
  return body
}

/* Сохранить только изменившиеся поля, затем уйти. */
async function saveBeforeLeave() {
  error.value = ''

  try {
    const savedSlidesRaw = savedSlidesById()

    for (const slide of slides.value || []) {
      const prev = savedSlidesRaw[String(slide.id)] || null
      const slideBody = {}
      addChanged(slideBody, 'kind', slide.kind, prev)
      addChanged(slideBody, 'title', slide.title, prev)
      addChanged(slideBody, 'text', slide.text, prev)
      addChanged(slideBody, 'button_label', slide.button_label, prev)
      addChanged(slideBody, 'button_url', slide.button_url, prev)

      /* Фото отправляем только если оно менялось; сервер мог нормализовать URL. */
      if (!prev || slide.image !== prev.image) {
        slideBody.image_path = slide.image
      }

      if (Object.keys(slideBody).length) {
        await patchSaved(`/api/admin/home/slides/${slide.id}`, slideBody)
      }

      const prevItems = prev?.items || []
      const prevSlideButtons = prev?.buttons || []

      for (const item of slide.items || []) {
        const savedItem =
          prevItems.find(entry => String(entry.id) === String(item.id)) || null
        const itemBody = {}
        addChanged(itemBody, 'title', item.title, savedItem)
        addChanged(itemBody, 'text', item.text, savedItem)
        addChanged(itemBody, 'eyebrow', item.eyebrow, savedItem)
        addChanged(itemBody, 'slogan', item.slogan, savedItem)
        addChanged(itemBody, 'button_label', item.button_label, savedItem)
        addChanged(itemBody, 'button_url', item.button_url, savedItem)
        addChanged(itemBody, 'button2_label', item.button2_label, savedItem)
        addChanged(itemBody, 'button2_url', item.button2_url, savedItem)
        addChanged(itemBody, 'extra', item.extra, savedItem)

        if (!savedItem || item.image !== savedItem.image) {
          itemBody.image_path = item.image
        }

        if (Object.keys(itemBody).length) {
          await patchSaved(`/api/admin/home/items/${item.id}`, itemBody)
        }

        const prevItemButtons = savedItem?.buttons || []

        for (const btn of item.buttons || []) {
          const savedBtn =
            prevItemButtons.find(
              entry => String(entry.id) === String(btn.id)
            ) || null
          const body = buttonBodyIfChanged(btn, savedBtn)

          if (Object.keys(body).length) {
            await patchSaved(`/api/admin/home/buttons/${btn.id}`, body)
          }
        }
      }

      for (const btn of slide.buttons || []) {
        const savedBtn =
          prevSlideButtons.find(entry => String(entry.id) === String(btn.id)) ||
          null
        const body = buttonBodyIfChanged(btn, savedBtn)

        if (Object.keys(body).length) {
          await patchSaved(`/api/admin/home/buttons/${btn.id}`, body)
        }
      }
    }

    const savedSettings = parseJsonObject(savedGeoSettings.value) || {}
    const currentSettings = geo.value?.settings || {}
    const settingsBody = {}
    addChanged(
      settingsBody,
      'is_active',
      currentSettings.is_active,
      savedSettings
    )
    addChanged(
      settingsBody,
      'map_links_enabled',
      currentSettings.map_links_enabled,
      savedSettings
    )
    addChanged(
      settingsBody,
      'deck_wheel_mode',
      currentSettings.deck_wheel_mode,
      savedSettings
    )

    if (Object.keys(settingsBody).length) {
      await patchSaved('/api/admin/home/geo/settings', settingsBody)
    }

    const savedLocations = savedPlacesById(savedGeoLocations.value)

    for (const location of geo.value?.locations || []) {
      const savedLocation = savedLocations[String(location.id)] || null
      const body = {}
      addChanged(body, 'kind', location.kind, savedLocation)
      addChanged(body, 'label', location.label, savedLocation)
      addChanged(body, 'map_value', location.map_value, savedLocation)
      addChanged(body, 'is_active', location.is_active, savedLocation)
      addChanged(body, 'description', location.description || '', savedLocation)
      addChanged(
        body,
        'cover_attraction_id',
        location.cover_attraction_id || null,
        savedLocation
      )

      if (Object.keys(body).length) {
        await patchSaved(`/api/admin/home/geo/locations/${location.id}`, body)
      }
    }

    const savedAttractions = savedPlacesById(savedGeoAttractions.value)

    for (const attraction of geo.value?.attractions || []) {
      const savedAttraction = savedAttractions[String(attraction.id)] || null
      const body = {}
      addChanged(body, 'title', attraction.title, savedAttraction)
      addChanged(body, 'description', attraction.description, savedAttraction)
      addChanged(body, 'location_id', attraction.location_id, savedAttraction)
      addChanged(body, 'is_active', attraction.is_active, savedAttraction)

      if (Object.keys(body).length) {
        await patchSaved(
          `/api/admin/home/geo/attractions/${attraction.id}`,
          body
        )
      }
    }

    // Промо: сохраняем изменённые
    const savedPromosRaw = savedPlacesById(savedPromos.value)
    for (const promo of promos.value || []) {
      const prev = savedPromosRaw[String(promo.id)] || null
      const body = {}
      addChanged(body, 'title', promo.title, prev)
      addChanged(body, 'text', promo.text, prev)
      addChanged(body, 'url', promo.url, prev)
      addChanged(body, 'is_active', promo.is_active, prev)
      addChanged(body, 'media_id', promo.media_id, prev)
      addChanged(body, 'font_size', promo.font_size, prev)
      if (!prev || promo.image !== prev.image) body.image_path = promo.image
      if (!prev || promo.video !== prev.video) body.video_path = promo.video
      if (Object.keys(body).length) {
        await patchSaved(`/api/admin/home/promos/${promo.id}`, body)
      }
    }

    // Видео-заставки
    const savedVideosRaw = savedPlacesById(savedVideos.value)
    for (const video of videos.value || []) {
      const prev = savedVideosRaw[String(video.id)] || null
      const body = {}
      addChanged(body, 'title', video.title, prev)
      addChanged(body, 'is_active', video.is_active, prev)
      addChanged(body, 'media_id', video.media_id, prev)
      if (!prev || video.video !== prev.video) body.video_path = video.video
      if (Object.keys(body).length) {
        await patchSaved(`/api/admin/home/videos/${video.id}`, body)
      }
    }

    const data = await requestSaved('/api/admin/home/slides')
    setSlides(data.slides || [])
    await loadPromos()
    await loadVideos()
    await loadGeo()
    markSaved()
    resolveLeave(true)
  } catch (exc) {
    error.value = `Не удалось сохранить изменения: ${exc}`
    resolveLeave(false)
  }
}

/* Уход со страницы с несохранёнными правками подтверждаем окном страницы
   (не нативным confirm). */
const leaveDialog = ref(false)
let leaveResolve = null

function resolveLeave(leave) {
  leaveDialog.value = false

  if (leaveResolve) {
    const resolve = leaveResolve

    leaveResolve = null
    resolve(leave)
  }
}

onBeforeRouteLeave(() => {
  if (!dirty.value) {
    return true
  }

  return new Promise(resolve => {
    leaveResolve = resolve
    leaveDialog.value = true
  })
})

/* Перезагрузка/закрытие вкладки: нативный диалог браузера. */
function onBeforeUnload(event) {
  if (!dirty.value) {
    return
  }

  event.preventDefault()
  event.returnValue = ''
}

/* Сообщения от полей выбора медиа. */
function onMediaNotify(message, type = 'success') {
  if (type === 'error') {
    error.value = message
    return
  }
  error.value = ''
  if (message) showSuccess(message)
}

const feedback = ref([])
const geo = ref({
  settings: { map_links_enabled: true },
  locations: [],
  attractions: []
})

const LOCATION_KINDS = [
  { label: 'Город', value: 'city' },
  { label: 'Район', value: 'district' }
]

const WHEEL_MODES = [
  { label: 'Выключено — колесо листает слайды', value: 'off' },
  {
    label: 'Вариант 1: вниз — по позиции курсора, вверх — раскрыть',
    value: 'v1'
  },
  {
    label: 'Вариант 2: вверх — вперёд, вниз — назад, клик — раскрыть',
    value: 'v2'
  },
  {
    label: 'Вариант 3: вниз — вперёд, вверх — назад (на краях — слайды)',
    value: 'v3'
  }
]

const EXTRA_OPTIONS = [
  { label: 'Нет', value: '' },
  {
    label: 'Статистика сети (конструкции/форматы/стороны)',
    value: 'network_stats'
  }
]

const KIND_OPTIONS = [
  { label: 'Верхний (карусель о компании)', value: 'hero' },
  { label: 'Города и районы → карта', value: 'geo' },
  {
    label: '3D-улица / код баннера (для вкладки «Информация»)',
    value: 'road-banner'
  },
  { label: 'Новости', value: 'news' },
  { label: 'Форма обратной связи', value: 'form' },
  { label: 'Обычный текст', value: 'text' }
]

function formatDateTime(value) {
  if (!value) return ''
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return ''
  const pad = n => String(n).padStart(2, '0')
  return (
    `${pad(d.getDate())}.${pad(d.getMonth() + 1)}.${d.getFullYear()} ` +
    `${pad(d.getHours())}:${pad(d.getMinutes())}`
  )
}

async function loadFeedback() {
  try {
    const data = await requestSaved('/api/admin/home/feedback')
    feedback.value = data.feedback || []
  } catch (exc) {
    error.value = String(exc)
  }
}

async function loadGeo() {
  try {
    const data = await requestSaved('/api/admin/home/geo')
    geo.value = {
      settings: data.settings || { map_links_enabled: true },
      locations: data.locations || [],
      attractions: data.attractions || []
    }
    markGeoSaved()
  } catch (exc) {
    error.value = String(exc)
  }
}

async function saveGeoSettings(value) {
  geo.value.settings.map_links_enabled = Boolean(value)
  try {
    const data = await requestSaved('/api/admin/home/geo/settings', {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ map_links_enabled: Boolean(value) })
    })
    geo.value.settings = data.settings
    markGeoSettingsSaved()
  } catch (exc) {
    error.value = String(exc)
  }
}

async function saveGeoWheelMode(value) {
  geo.value.settings.deck_wheel_mode = value
  try {
    const data = await requestSaved('/api/admin/home/geo/settings', {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ deck_wheel_mode: value })
    })
    geo.value.settings = data.settings
    markGeoSettingsSaved()
  } catch (exc) {
    error.value = String(exc)
  }
}

async function addGeoLocation() {
  try {
    const data = await requestSaved('/api/admin/home/geo/locations', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        kind: 'city',
        label: 'Новая локация',
        map_value: ''
      })
    })
    geo.value.locations = replaceGeoItem(geo.value.locations, data.location)
    markGeoLocationSaved(data.location?.id)
  } catch (exc) {
    error.value = String(exc)
  }
}

/* Достопримечательности выбранной локации — для выбора фото-обложки. */
function attractionsFor(location) {
  return (geo.value.attractions || []).filter(
    item => String(item.location_id) === String(location.id)
  )
}

function findGeoById(list, id) {
  return (list || []).find(item => String(item?.id) === String(id)) || null
}

/*
 * Сервер после каждой операции отдаёт полный список локаций и
 * достопримечательностей. Заменять им локальные массивы нельзя: в
 * соседних строках могут быть несохранённые правки, и любое сохранение
 * их молча стирало. Поэтому меняем только затронутую запись
 * (или добавляем новую).
 */
function replaceGeoItem(list, saved) {
  if (!saved) {
    return list
  }

  const key = String(saved.id)

  if (list.some(item => String(item.id) === key)) {
    return list.map(item => (String(item.id) === key ? saved : item))
  }

  return [...list, saved]
}

function removeGeoItem(list, id) {
  return list.filter(item => String(item.id) !== String(id))
}

async function saveGeoLocation(location) {
  try {
    const data = await requestSaved(
      `/api/admin/home/geo/locations/${location.id}`,
      {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          kind: location.kind,
          label: location.label,
          map_value: location.map_value,
          is_active: location.is_active,
          description: location.description || '',
          cover_attraction_id: location.cover_attraction_id || null
        })
      }
    )
    geo.value.locations = replaceGeoItem(
      geo.value.locations,
      findGeoById(data.locations, location.id)
    )
    markGeoLocationSaved(location.id)
  } catch (exc) {
    error.value = String(exc)
  }
}

async function removeGeoLocation(location) {
  if (!window.confirm('Удалить локацию?')) return
  try {
    await requestSaved(`/api/admin/home/geo/locations/${location.id}`, {
      method: 'DELETE'
    })

    const affectedAttractions = (geo.value.attractions || [])
      .filter(item => String(item.location_id) === String(location.id))
      .map(item => item.id)

    geo.value.locations = removeGeoItem(geo.value.locations, location.id)

    /*
     * FK home_geo_attractions.location_id — ON DELETE SET NULL: на
     * сервере достопримечательности остаются без локации. Повторяем
     * это локально, не трогая остальные их поля.
     */
    geo.value.attractions = (geo.value.attractions || []).map(item =>
      String(item.location_id) === String(location.id)
        ? { ...item, location_id: null }
        : item
    )

    markGeoLocationSaved(location.id)
    affectedAttractions.forEach(markGeoAttractionSaved)
  } catch (exc) {
    error.value = String(exc)
  }
}

async function addGeoAttraction() {
  try {
    const data = await requestSaved('/api/admin/home/geo/attractions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        title: 'Новая достопримечательность',
        description: ''
      })
    })
    geo.value.attractions = replaceGeoItem(
      geo.value.attractions,
      data.attraction
    )
  } catch (exc) {
    error.value = String(exc)
  }
}

async function saveGeoAttraction(attraction) {
  try {
    const data = await requestSaved(
      `/api/admin/home/geo/attractions/${attraction.id}`,
      {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title: attraction.title,
          description: attraction.description,
          location_id: attraction.location_id,
          is_active: attraction.is_active
        })
      }
    )
    geo.value.attractions = replaceGeoItem(
      geo.value.attractions,
      findGeoById(data.attractions, attraction.id)
    )
  } catch (exc) {
    error.value = String(exc)
  }
}

async function removeGeoAttraction(attraction) {
  if (!window.confirm('Удалить достопримечательность?')) return
  try {
    await requestSaved(`/api/admin/home/geo/attractions/${attraction.id}`, {
      method: 'DELETE'
    })
    geo.value.attractions = removeGeoItem(geo.value.attractions, attraction.id)

    /* FK home_geo_locations.cover_attraction_id — ON DELETE SET NULL. */
    geo.value.locations = (geo.value.locations || []).map(item =>
      String(item.cover_attraction_id) === String(attraction.id)
        ? { ...item, cover_attraction_id: null }
        : item
    )
  } catch (exc) {
    error.value = String(exc)
  }
}

async function removeFeedback(item) {
  if (!window.confirm('Удалить сообщение?')) return

  try {
    const data = await requestSaved(`/api/admin/home/feedback/${item.id}`, {
      method: 'DELETE'
    })
    feedback.value = data.feedback || []
  } catch (exc) {
    error.value = String(exc)
  }
}

async function loadPromos() {
  try {
    const data = await requestSaved('/api/admin/home/promos')
    promos.value = data.promos || []
    markPromosSaved()
  } catch (exc) {
    error.value = String(exc)
  }
}

async function loadVideos() {
  try {
    const data = await requestSaved('/api/admin/home/videos')
    videos.value = data.videos || []
    markVideosSaved()
  } catch (exc) {
    error.value = String(exc)
  }
}

async function load() {
  loading.value = true
  error.value = ''

  try {
    const [slidesData] = await Promise.all([
      requestSaved('/api/admin/home/slides'),
      loadPromos(),
      loadVideos()
    ])
    setSlides(slidesData.slides)
  } catch (exc) {
    error.value = String(exc)
  } finally {
    loading.value = false
  }
}

async function addVideo() {
  error.value = ''
  try {
    const data = await requestSaved('/api/admin/home/videos', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title: 'Новая заставка', is_active: true })
    })
    videos.value = data.videos || []
    markVideosSaved()
  } catch (exc) {
    error.value = String(exc)
  }
}

async function saveVideo(video) {
  savingKey.value = `video-${video.id}`
  error.value = ''
  try {
    const data = await requestSaved(`/api/admin/home/videos/${video.id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        title: video.title,
        video_path: video.video,
        media_id: video.media_id || null,
        is_active: video.is_active
      })
    })
    videos.value = data.videos || videos.value
    markVideosSaved()
    showSuccess('Видео сохранено')
  } catch (exc) {
    error.value = String(exc)
  } finally {
    savingKey.value = null
  }
}

async function removeVideo(video) {
  if (!window.confirm('Удалить видео из плейлиста?')) return
  try {
    const data = await requestSaved(`/api/admin/home/videos/${video.id}`, {
      method: 'DELETE'
    })
    videos.value = data.videos || []
    markVideosSaved()
  } catch (exc) {
    error.value = String(exc)
  }
}

async function toggleVideoActive(video) {
  video.is_active = !video.is_active
  await saveVideo(video)
}

async function moveVideo(video, delta) {
  const from = videos.value.findIndex(v => v.id === video.id)
  const to = from + delta
  if (from < 0 || to < 0 || to >= videos.value.length) return
  const ids = videos.value.map(v => v.id)
  const tmp = ids[from]
  ids[from] = ids[to]
  ids[to] = tmp
  try {
    const data = await requestSaved('/api/admin/home/videos/reorder', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ids })
    })
    videos.value = data.videos || []
    markVideosSaved()
  } catch (exc) {
    error.value = String(exc)
  }
}

async function pickVideoMedia(video, picked) {
  if (!picked) return
  // picked from media picker: {id, url, ...} or url string
  const url = picked.url || picked.video || picked.src || ''
  const mediaId = picked.id || picked.media_id || null
  video.video = url
  if (mediaId) video.media_id = mediaId
  await saveVideo(video)
}

async function clearVideoMedia(video) {
  video.video = ''
  video.media_id = null
  await saveVideo(video)
}

async function addPromo() {
  error.value = ''
  try {
    const data = await requestSaved('/api/admin/home/promos', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        title: 'Новое специальное предложение',
        is_active: true
      })
    })
    promos.value = data.promos || []
    markPromosSaved()
  } catch (exc) {
    error.value = String(exc)
  }
}

async function savePromo(promo) {
  savingKey.value = `promo-${promo.id}`
  error.value = ''
  try {
    const data = await requestSaved(`/api/admin/home/promos/${promo.id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        title: promo.title,
        text: promo.text,
        url: promo.url,
        image_path: promo.image,
        video_path: promo.video || '',
        media_id: promo.media_id || null,
        font_size: promo.font_size || '14',
        is_active: promo.is_active
      })
    })
    promos.value = data.promos || promos.value
    markPromosSaved()
    showSuccess('Объявление сохранено')
  } catch (exc) {
    error.value = String(exc)
  } finally {
    savingKey.value = null
  }
}

async function removePromo(promo) {
  if (!window.confirm('Удалить объявление?')) return
  try {
    const data = await requestSaved(`/api/admin/home/promos/${promo.id}`, {
      method: 'DELETE'
    })
    promos.value = data.promos || []
    markPromosSaved()
  } catch (exc) {
    error.value = String(exc)
  }
}

async function togglePromoActive(promo) {
  promo.is_active = !promo.is_active
  await savePromo(promo)
}

async function movePromo(promo, delta) {
  const from = promos.value.findIndex(p => p.id === promo.id)
  const to = from + delta
  if (from < 0 || to < 0 || to >= promos.value.length) return
  const ids = promos.value.map(p => p.id)
  const tmp = ids[from]
  ids[from] = ids[to]
  ids[to] = tmp
  try {
    const data = await requestSaved('/api/admin/home/promos/reorder', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ids })
    })
    promos.value = data.promos || []
    markPromosSaved()
  } catch (exc) {
    error.value = String(exc)
  }
}

async function pickPromoImage(promo, picked) {
  promo.image = picked?.url || ''
  await savePromo(promo)
}

async function clearPromoImage(promo) {
  promo.image = ''
  await savePromo(promo)
}

async function pickPromoVideo(promo, picked) {
  if (!picked) return
  const url = picked.url || picked.video || picked.src || ''
  promo.video = url
  await savePromo(promo)
}

async function clearPromoVideo(promo) {
  promo.video = ''
  await savePromo(promo)
}

async function addSlide() {
  error.value = ''
  try {
    const data = await requestSaved('/api/admin/home/slides', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title: 'Новый слайд', text: '' })
    })
    setSlides(data.slides, { preserveDirty: true })
  } catch (exc) {
    error.value = String(exc)
  }
}

function findServerSlide(data, slideId) {
  return (
    (data?.slides || []).find(s => String(s.id) === String(slideId)) || null
  )
}

async function patchSlide(slide, payload, key) {
  savingKey.value = key
  error.value = ''

  try {
    const data = await requestSaved(`/api/admin/home/slides/${slide.id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    })
    const serverSlide = findServerSlide(data, slide.id)
    if (serverSlide) {
      // Обновить только верхнеуровневые поля слайда из ответа сервера,
      // сохранив локальные несохранённые правки в карточках/кнопках.
      const local = (slides.value || []).find(
        s => String(s.id) === String(slide.id)
      )
      if (local) {
        for (const [k, v] of Object.entries(serverSlide)) {
          if (k === 'items' || k === 'buttons') continue
          local[k] = v
        }
      }
      // Обновить снимок сохранённого состояния для этого слайда:
      // берём серверный слайд как базу, но сохраняем снимки вложенных
      // items/buttons из предыдущего снимка, если локально они ещё dirty.
      const prevSaved =
        parseJsonObject(savedSlides.value?.[String(slide.id)]) || {}
      const nextSaved = {
        ...serverSlide,
        items: serverSlide.items || prevSaved.items || [],
        buttons: serverSlide.buttons || prevSaved.buttons || []
      }
      // если вложенные элементы локально dirty — оставляем их старый saved snapshot
      if (local) {
        nextSaved.items = (serverSlide.items || []).map(srvItem => {
          const localItem = (local.items || []).find(
            i => String(i.id) === String(srvItem.id)
          )
          const prevItem = (prevSaved.items || []).find(
            i => String(i.id) === String(srvItem.id)
          )
          if (
            localItem &&
            prevItem &&
            JSON.stringify(localItem) !== JSON.stringify(prevItem)
          ) {
            return prevItem // local dirty - keep old saved baseline
          }
          return srvItem
        })
        nextSaved.buttons = (serverSlide.buttons || []).map(srvBtn => {
          const localBtn = (local.buttons || []).find(
            b => String(b.id) === String(srvBtn.id)
          )
          const prevBtn = (prevSaved.buttons || []).find(
            b => String(b.id) === String(srvBtn.id)
          )
          if (
            localBtn &&
            prevBtn &&
            JSON.stringify(localBtn) !== JSON.stringify(prevBtn)
          ) {
            return prevBtn
          }
          return srvBtn
        })
        // Также принять серверные items/buttons в local для тех, что не dirty
        local.items = (serverSlide.items || []).map(srvItem => {
          const localItem = (local.items || []).find(
            i => String(i.id) === String(srvItem.id)
          )
          const prevItem = (prevSaved.items || []).find(
            i => String(i.id) === String(srvItem.id)
          )
          if (
            localItem &&
            prevItem &&
            JSON.stringify(localItem) !== JSON.stringify(prevItem)
          )
            return localItem
          return srvItem
        })
        local.buttons = (serverSlide.buttons || []).map(srvBtn => {
          const localBtn = (local.buttons || []).find(
            b => String(b.id) === String(srvBtn.id)
          )
          const prevBtn = (prevSaved.buttons || []).find(
            b => String(b.id) === String(srvBtn.id)
          )
          if (
            localBtn &&
            prevBtn &&
            JSON.stringify(localBtn) !== JSON.stringify(prevBtn)
          )
            return localBtn
          return srvBtn
        })
      }
      markSlideSavedById(slide.id, nextSaved)
    } else {
      setSlides(data.slides, { preserveDirty: true, forceCleanIds: [slide.id] })
    }
  } catch (exc) {
    error.value = String(exc)
  } finally {
    savingKey.value = null
  }
}

function savedSlideSnapshot(slide) {
  try {
    const raw = savedSlides.value?.[String(slide?.id)]

    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

function slideImageChanged(slide) {
  const saved = savedSlideSnapshot(slide)

  return !saved || saved.image !== slide.image
}

function saveSlide(slide) {
  const payload = {
    kind: slide.kind,
    title: slide.title,
    text: slide.text,
    button_label: slide.button_label,
    button_url: slide.button_url
  }

  /* Не возвращаем на сервер нормализованный image_path без замены фото. */
  if (slideImageChanged(slide)) {
    payload.image_path = slide.image
  }

  return patchSlide(slide, payload, `slide-${slide.id}`)
}

function isHeroSlide(slide) {
  return Boolean(slide?.is_hero || slide?.kind === 'hero')
}

function heroPrimaryItem(slide) {
  const items = (slide?.items || []).filter(item => item.is_active !== false)

  return items[0] || null
}

function slidePreviewImage(slide) {
  if (isHeroSlide(slide)) {
    const target = heroPrimaryItem(slide)

    if (target) return target.image || ''

    return slide?.image || ''
  }

  return slide?.image || ''
}

/* Выбор фото: для hero-слайда картинка меняется у первой активной карточки. */
async function pickSlideImage(slide, picked) {
  const url = picked?.url || ''

  if (isHeroSlide(slide)) {
    const target = heroPrimaryItem(slide)

    if (target) {
      target.image = url
      await saveItem(target)
      if (!error.value) showSuccess('Фото карточки сохранено')
      return
    }
  }

  slide.image = url
  await saveSlide(slide)
  if (!error.value) showSuccess('Фото слайда сохранено')
}

async function clearSlidePhoto(slide) {
  if (isHeroSlide(slide)) {
    const target = heroPrimaryItem(slide)

    if (target) {
      target.image = ''
      await saveItem(target)
      if (!error.value) showSuccess('Фото карточки удалено')
      return
    }
  }

  slide.image = ''
  await saveSlide(slide)
  if (!error.value) showSuccess('Фото слайда удалено')
}

function setHero(slide) {
  patchSlide(slide, { is_hero: true })
}

async function moveSlide(slide, delta) {
  const from = slides.value.findIndex(s => s.id === slide.id)
  const to = from + delta
  if (from < 0 || to < 0 || to >= slides.value.length) return

  const ids = slides.value.map(s => s.id)
  const tmp = ids[from]
  ids[from] = ids[to]
  ids[to] = tmp

  error.value = ''
  try {
    const data = await requestSaved('/api/admin/home/slides/reorder', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ids })
    })
    setSlides(data.slides, { preserveDirty: true })
  } catch (exc) {
    error.value = `Не удалось изменить порядок слайдов: ${exc}`
  }
}

async function moveItem(slide, item, delta) {
  const items = slide.items || []
  const from = items.findIndex(i => i.id === item.id)
  const to = from + delta
  if (from < 0 || to < 0 || to >= items.length) return

  const ids = items.map(i => i.id)
  const tmp = ids[from]
  ids[from] = ids[to]
  ids[to] = tmp

  error.value = ''
  try {
    const data = await requestSaved('/api/admin/home/items/reorder', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ slide_id: slide.id, ids })
    })
    setSlides(data.slides, { preserveDirty: true })
  } catch (exc) {
    error.value = `Не удалось изменить порядок карточек: ${exc}`
  }
}

function toggleActive(slide) {
  patchSlide(slide, { is_active: !slide.is_active })
}

async function removeSlide(slide) {
  if (!window.confirm(`Удалить слайд «${slide.title || slide.id}»?`)) return

  try {
    const data = await requestSaved(`/api/admin/home/slides/${slide.id}`, {
      method: 'DELETE'
    })
    setSlides(data.slides, { preserveDirty: true })
  } catch (exc) {
    error.value = String(exc)
  }
}

async function addItem(slide) {
  try {
    const data = await requestSaved(
      `/api/admin/home/slides/${slide.id}/items`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: 'Новая карточка', text: '' })
      }
    )
    setSlides(data.slides, { preserveDirty: true, forceCleanIds: [slide.id] })
  } catch (exc) {
    error.value = String(exc)
  }
}

function savedItemSnapshot(item) {
  try {
    const slidesRaw = savedSlides.value || {}

    for (const rawSlide of Object.values(slidesRaw)) {
      const slide = JSON.parse(rawSlide)
      const savedItem = (slide.items || []).find(
        entry => String(entry.id) === String(item?.id)
      )

      if (savedItem) return savedItem
    }

    return null
  } catch {
    return null
  }
}

function itemImageChanged(item) {
  const saved = savedItemSnapshot(item)

  return !saved || saved.image !== item.image
}

async function saveItem(item) {
  const key = `item-${item.id}`
  savingKey.value = key
  error.value = ''

  try {
    const payload = {
      title: item.title,
      text: item.text,
      eyebrow: item.eyebrow,
      slogan: item.slogan,
      button_label: item.button_label,
      button_url: item.button_url,
      button2_label: item.button2_label,
      button2_url: item.button2_url,
      extra: item.extra
    }

    /* Не перезаписываем исходный путь фото нормализованным URL. */
    if (itemImageChanged(item)) {
      payload.image_path = item.image
    }

    const data = await requestSaved(`/api/admin/home/items/${item.id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    })
    const serverSlide = findServerSlide(data, item.slide_id)
    const serverItem = (serverSlide?.items || []).find(
      i => String(i.id) === String(item.id)
    )
    const localSlide = (slides.value || []).find(
      sl => String(sl.id) === String(item.slide_id)
    )
    if (localSlide && serverItem) {
      const idx = (localSlide.items || []).findIndex(
        i => String(i.id) === String(item.id)
      )
      if (idx >= 0) localSlide.items[idx] = serverItem
      // Обновить snapshot только для этой карточки, сохранив dirty в других.
      const prevSaved =
        parseJsonObject(savedSlides.value?.[String(localSlide.id)]) ||
        JSON.parse(JSON.stringify(localSlide))
      const nextSaved = { ...prevSaved }
      nextSaved.items = (localSlide.items || []).map(it => {
        if (String(it.id) === String(item.id)) return serverItem
        const prev = (prevSaved.items || []).find(
          p => String(p.id) === String(it.id)
        )
        const localIt = it
        if (prev && JSON.stringify(localIt) !== JSON.stringify(prev))
          return prev // keep dirty baseline
        return prev || JSON.parse(JSON.stringify(it))
      })
      markSlideSavedById(localSlide.id, nextSaved)
    } else {
      setSlides(data.slides, {
        preserveDirty: true,
        forceCleanIds: [item.slide_id]
      })
    }
  } catch (exc) {
    error.value = String(exc)
  } finally {
    savingKey.value = null
  }
}

function clearItemPhoto(item) {
  item.image = ''
  saveItem(item)
}

async function removeItem(slide, item) {
  if (!window.confirm('Удалить карточку?')) return

  try {
    const data = await requestSaved(`/api/admin/home/items/${item.id}`, {
      method: 'DELETE'
    })
    setSlides(data.slides, { preserveDirty: true, forceCleanIds: [slide.id] })
  } catch (exc) {
    error.value = String(exc)
  }
}

// ---------------------------------------------------------------- кнопки

/* Варианты оформления кнопки. */
const BUTTON_VARIANTS = [
  { label: 'Основная (красная)', value: 'primary' },
  { label: 'Прозрачная', value: 'ghost' }
]

async function addSlideButton(slide) {
  error.value = ''

  try {
    const data = await requestSaved(
      `/api/admin/home/slides/${slide.id}/buttons`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          label: 'Новая кнопка',
          url: '',
          variant: 'primary'
        })
      }
    )
    setSlides(data.slides, { preserveDirty: true, forceCleanIds: [slide.id] })
  } catch (exc) {
    error.value = String(exc)
  }
}

async function addItemButton(item) {
  error.value = ''

  try {
    const data = await requestSaved(
      `/api/admin/home/items/${item.id}/buttons`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          label: 'Новая кнопка',
          url: '',
          variant: 'primary'
        })
      }
    )
    setSlides(data.slides, {
      preserveDirty: true,
      forceCleanIds: [item.slide_id]
    })
  } catch (exc) {
    error.value = String(exc)
  }
}

async function saveButton(btn) {
  savingKey.value = `btn-${btn.id}`
  error.value = ''

  try {
    const data = await requestSaved(`/api/admin/home/buttons/${btn.id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        label: btn.label,
        url: btn.url,
        variant: btn.variant
      })
    })
    // Кнопка принадлежит либо слайду, либо карточке; кнопка несёт slide_id/item_id.
    const parentSlideId = btn.slide_id || null
    // Если кнопка карточки — найдём slide_id по карточке.
    let forceId = parentSlideId
    if (!forceId && btn.item_id) {
      const owner = (slides.value || []).find(sl =>
        (sl.items || []).some(it => String(it.id) === String(btn.item_id))
      )
      forceId = owner?.id || null
    }
    setSlides(data.slides, {
      preserveDirty: true,
      forceCleanIds: forceId ? [forceId] : []
    })
  } catch (exc) {
    error.value = String(exc)
  } finally {
    savingKey.value = null
  }
}

async function removeButton(btn) {
  if (!window.confirm('Удалить кнопку?')) return

  try {
    const data = await requestSaved(`/api/admin/home/buttons/${btn.id}`, {
      method: 'DELETE'
    })
    const parentSlideId = btn.slide_id || null
    let forceId = parentSlideId
    if (!forceId && btn.item_id) {
      const owner = (slides.value || []).find(sl =>
        (sl.items || []).some(it => String(it.id) === String(btn.item_id))
      )
      forceId = owner?.id || null
    }
    setSlides(data.slides, {
      preserveDirty: true,
      forceCleanIds: forceId ? [forceId] : []
    })
  } catch (exc) {
    error.value = String(exc)
  }
}

onMounted(async () => {
  await load()
  await loadFeedback()
  await loadGeo()

  /* Исходный снимок: с ним сравниваем правки формы. */
  markSaved()

  window.addEventListener('beforeunload', onBeforeUnload)
})

onBeforeUnmount(() => {
  window.removeEventListener('beforeunload', onBeforeUnload)
  if (successTimer) clearTimeout(successTimer)
})
</script>

<style scoped>
/* Окно «есть несохранённые изменения». */
.leave-dialog {
  width: min(440px, 92vw);
  border-radius: 14px;
}

.leave-title {
  margin-bottom: 6px;
  color: #17212b;
  font-size: 16px;
  font-weight: 800;
}

.leave-text {
  color: #52606a;
  font-size: 13px;
  line-height: 1.45;
}

.administration-home {
  max-width: 1100px;
  margin: 0 auto;
  padding: 32px;
}

.home-tabs {
  margin: 8px 0 18px;
  border-bottom: 1px solid #e2e8f0;
}

.promo-admin .section-title {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
}

.promo-card {
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 16px 18px;
  margin-bottom: 14px;
  background: #fafbfc;
}

.field--full {
  grid-column: 1 / -1;
}

.promo-preview {
  width: 220px;
  height: 120px;
  position: relative;
  overflow: hidden;
}

.promo-preview-title {
  position: absolute;
  left: 10px;
  right: 10px;
  bottom: 10px;
  color: #fff;
  font-size: 13px;
  font-weight: 800;
  line-height: 1.2;
  text-shadow: 0 1px 8px rgba(0, 0, 0, 0.6);
}

.video-preview {
  background: #111;
  display: flex;
  align-items: center;
  justify-content: center;
}

.video-preview-el {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.page-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 24px;
  margin-bottom: 20px;
}

.eyebrow {
  font-size: 12px;
  letter-spacing: 0.12em;
  color: #94a3b8;
  margin-bottom: 6px;
}

h1 {
  font-size: 26px;
  margin: 0 0 6px;
}
.page-header p {
  margin: 0;
  color: #64748b;
}

.header-actions {
  display: flex;
  gap: 8px;
}

.error-text {
  color: #b91c1c;
  background: #fee2e2;
  border-radius: 8px;
  padding: 10px 14px;
  margin-bottom: 16px;
}

.toolbar {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 18px;
}

.hint {
  color: #64748b;
  font-size: 13px;
}

.slide-card {
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 16px 18px;
  margin-bottom: 16px;
  background: #fff;
}

.slide-card.is-hero {
  border-color: #cbd5e1;
  box-shadow: 0 8px 22px rgba(15, 23, 42, 0.06);
}

.slide-head {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
}

.slide-order {
  font-weight: 700;
  color: #475569;
}

.badge {
  font-size: 12px;
  padding: 2px 8px;
  border-radius: 999px;
  background: #f1f5f9;
  color: #475569;
}

.badge-hero {
  background: #fef3c7;
  color: #92400e;
}
.badge-on {
  background: #dcfce7;
  color: #166534;
}
.badge-off {
  background: #e2e8f0;
  color: #64748b;
}

.slide-head-actions {
  margin-left: auto;
  display: flex;
  gap: 4px;
}

.grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px 16px;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.field > span {
  font-size: 12px;
  color: #64748b;
}

.banner-link {
  margin-top: 14px;
  padding: 14px;
  border: 1px dashed #cbd5e1;
  border-radius: 10px;
  background: #f8fafc;
}

.banner-link .items-title {
  margin-bottom: 4px;
}

.banner-link .hint {
  margin: 0 0 10px;
}

.photo-row {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-top: 14px;
}

.photo-preview {
  width: 160px;
  height: 90px;
  border-radius: 8px;
  border: 1px solid #e2e8f0;
  background: #f1f5f9 center/cover no-repeat;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #94a3b8;
  font-size: 12px;
}

.photo-actions {
  display: flex;
  gap: 8px;
}

.save-row {
  margin-top: 14px;
}

.items-block {
  margin-top: 18px;
  padding-top: 16px;
  border-top: 1px dashed #e2e8f0;
}

.items-title {
  display: flex;
  align-items: center;
  gap: 12px;
  font-weight: 600;
  margin-bottom: 12px;
}

/* Редактор дополнительных кнопок слайда/карточки. */
.buttons-block {
  margin-top: 16px;
  padding-top: 14px;
  border-top: 1px dashed #e2e8f0;
}

.button-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.button-row .btn-label {
  flex: 1 1 180px;
  min-width: 160px;
}
.button-row .btn-url {
  flex: 1 1 240px;
  min-width: 200px;
}
.button-row .btn-variant {
  flex: 0 0 190px;
}

.item-card {
  border: 1px solid #eef2f6;
  border-radius: 10px;
  padding: 12px 14px;
  margin-bottom: 12px;
  background: #fafbfc;
}

.empty-text {
  color: #94a3b8;
}

.section-card {
  margin-top: 24px;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 16px 18px;
  background: #fff;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 16px;
  font-weight: 600;
  margin-bottom: 12px;
}

.feedback-card {
  border: 1px solid #eef2f6;
  border-radius: 10px;
  padding: 10px 12px;
  margin-bottom: 10px;
  background: #fafbfc;
}

.feedback-head {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
}

.feedback-date {
  color: #94a3b8;
  font-size: 12px;
}
.feedback-del {
  margin-left: auto;
}
.feedback-msg {
  margin-top: 6px;
  color: #334155;
  white-space: pre-wrap;
}

.geo-settings-row {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 14px;
  flex-wrap: wrap;
}
.geo-wheel {
  flex: 1 1 420px;
  min-width: 0;
  max-width: 560px;
}
.geo-admin-columns {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 18px;
}
.geo-admin-row {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 6px;
}
.geo-kind {
  flex: 0 0 110px;
}
.geo-label {
  min-width: 0;
  flex: 1;
}
.geo-location-admin {
  padding: 10px;
  margin-bottom: 10px;
  border: 1px solid #eef2f6;
  border-radius: 8px;
  background: #fafbfc;
}
.geo-admin-sub {
  display: grid;
  gap: 8px;
  margin-top: 6px;
}
.geo-admin-sub-side {
  display: flex;
  align-items: center;
  gap: 8px;
}
.geo-cover {
  flex: 1;
  min-width: 0;
}
.geo-attraction-admin {
  padding: 10px;
  margin-bottom: 10px;
  border: 1px solid #eef2f6;
  border-radius: 8px;
  display: grid;
  gap: 8px;
}
.geo-admin-actions {
  display: flex;
  gap: 8px;
}

@media (max-width: 900px) {
  .geo-admin-columns {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 760px) {
  .administration-home {
    padding: 16px;
  }
  .grid {
    grid-template-columns: 1fr;
  }
}
</style>
