<div align="center">

<img src="docs/icon-180.png" width="88" alt="Логотип расписания 9Г">

# 9Г · РАСПИСАНИЕ УРОКОВ

**Учебная неделя. План каждого дня.**

<sub>VERSION 1.0.0 &nbsp;·&nbsp; STABLE RELEASE</sub>

<br>

<a href="https://shoymean.github.io/school-timetable/"><img src="https://img.shields.io/badge/ОТКРЫТЬ_РАСПИСАНИЕ-9Г-a9bfd5?style=for-the-badge&labelColor=101722" alt="Открыть расписание"></a>
<a href="https://github.com/shoymean/school-timetable/actions/workflows/update-schedule.yml"><img src="https://img.shields.io/badge/AUTO_UPDATE-DAILY-26384b?style=for-the-badge&labelColor=101722" alt="Ежедневное обновление"></a>

<br><br>

<img src="docs/preview.svg" alt="Интерфейс расписания 9Г в тёмной графитовой и стальной цветовой гамме" width="100%">

<sub>FIG. 01 — ИНТЕРФЕЙС ПРИЛОЖЕНИЯ</sub>

</div>

---

## 01 / О проекте

**9Г · Расписание** — компактное веб-приложение для просмотра учебной недели. Предметы, время занятий и кабинеты собраны в одном интерфейсе, адаптированном для компьютеров и телефонов.

Данные загружаются из опубликованного школой PDF-документа. Серверный скрипт обрабатывает источник и публикует структурированный JSON, который использует сайт.

<div align="center">
  <img src="docs/hero.svg" alt="Графическая иллюстрация интерфейса и учебной недели" width="92%">
  <sub>FIG. 02 — ВИЗУАЛЬНАЯ СИСТЕМА ПРОЕКТА</sub>
</div>

## 02 / Возможности

| Функция | Описание |
|:--|:--|
| **Расписание по дням** | Выбор дня и просмотр списка уроков |
| **Календарь недели** | Навигация по опубликованным неделям |
| **Информация об уроках** | Предметы, время начала и окончания, кабинеты |
| **Текущий урок** | Автоматическое выделение занятия по времени |
| **Автообновление** | Ежедневная загрузка и обработка школьного PDF |
| **Ручной запуск** | Владелец может запустить обновление через GitHub Actions |
| **Адаптивный интерфейс** | Поддержка мобильных устройств и компьютеров |

## 03 / Как обновляются данные

<details>
<summary><strong>Схема обновления</strong></summary>

1. GitHub Actions запускает задачу по расписанию — ежедневно в **16:30 по Москве**.
2. Python-скрипт получает исходный PDF и извлекает данные.
3. Результат проверяется тестами и проверкой структуры.
4. Обновлённый `docs/schedule.json` публикуется в репозитории.
5. Сайт загружает актуальный JSON.

Владелец репозитория также может запустить workflow вручную:

<a href="https://github.com/shoymean/school-timetable/actions/workflows/update-schedule.yml">Открыть Update timetable в GitHub Actions ↗</a>

Для ручного запуска необходимы права на запуск Actions в репозитории.

</details>

## 04 / Установка на телефон

Добавьте сайт на главный экран — он будет открываться в отдельном окне, как приложение.

### Android · Google Chrome

1. Откройте [расписание](https://shoymean.github.io/school-timetable/) в Chrome.
2. Нажмите меню **⋮**.
3. Выберите **«Установить приложение»** или **«Добавить на главный экран»**.
4. Подтвердите действие.

### iPhone · Safari

1. Откройте [расписание](https://shoymean.github.io/school-timetable/) в Safari.
2. Нажмите **«Поделиться»**.
3. Выберите **«На экран Домой»**.
4. Нажмите **«Добавить»**.

## 05 / Структура проекта

```text
school-timetable/
├── .github/workflows/
│   └── update-schedule.yml   # Автоматическое обновление
├── backend/
│   └── app.py                # Загрузка и обработка PDF
├── docs/
│   ├── index.html            # Интерфейс сайта
│   ├── schedule.json         # Данные расписания
│   ├── sw.js                 # Service Worker
│   ├── manifest.webmanifest  # Настройки веб-приложения
│   ├── hero.svg              # Иллюстрация интерфейса
│   └── preview.svg           # Превью проекта
└── tests/                    # Проверки проекта
```

## 06 / Технологии

- **Frontend:** HTML, CSS, JavaScript.
- **Backend:** Python.
- **Автоматизация:** GitHub Actions.
- **Публикация:** GitHub Pages.
- **Источник данных:** школьное расписание в PDF.

---

<div align="center">

## ОБРАТНАЯ СВЯЗЬ

**Нашли ошибку или есть предложение?**

Напишите в Telegram: **[@ozafi](https://t.me/ozafi)**.

<br>

<a href="https://shoymean.github.io/school-timetable/"><strong>ОТКРЫТЬ РАСПИСАНИЕ ↗</strong></a>
&nbsp; · &nbsp;
<a href="https://github.com/shoymean/school-timetable">GITHUB ↗</a>

<br><br>

<sub>9Г · РАСПИСАНИЕ УРОКОВ</sub>

</div>
