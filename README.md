# Расписание 9Г

<p align="center">
  <img src="docs/icon.svg" width="88" alt="Иконка расписания">
</p>

<p align="center">
  <strong>Расписание уроков — в одном месте.</strong><br>
  Предметы, кабинеты и время занятий с автоматическим обновлением.
</p>

<p align="center">
  <a href="https://shoymean.github.io/school-timetable/"><strong>Открыть приложение →</strong></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/class-9Г-344d3c?style=flat-square" alt="Класс 9Г">
  <img src="https://img.shields.io/badge/platform-PWA-344d3c?style=flat-square" alt="PWA">
  <img src="https://img.shields.io/badge/language-Russian-344d3c?style=flat-square" alt="Русский язык">
</p>

---

## Возможности

| | Функция |
|:--:|---|
| 📅 | Расписание по дням недели |
| 🕒 | Время начала и окончания каждого урока |
| 📍 | Номера кабинетов |
| ↻ | Ручная проверка актуальной версии расписания |
| 🔄 | Автопроверка обновлений каждые 15 минут и при возвращении на страницу |
| ↗ | Поделиться ссылкой на приложение |
| 🌗 | Светлая и тёмная темы — по настройкам устройства |
| ◉ | PWA и офлайн-кэш последнего загруженного расписания |

## Как обновляются данные

1. GitHub Actions ежедневно в **18:00 по Москве** запускает обновление.
2. Python-парсер получает официальный PDF со страницы школы и извлекает расписание **9Г**.
3. Результат проходит проверку и сохраняется в `docs/schedule.json`.
4. GitHub Pages публикует обновлённые данные, приложение получает их автоматически.

Кнопка **«Обновить»** проверяет уже опубликованные данные. Она не запускает парсер. Ручной запуск процесса обновления доступен владельцу репозитория через [GitHub Actions](https://github.com/shoymean/school-timetable/actions/workflows/update-schedule.yml).

## Технологии

- **Frontend:** HTML, CSS, JavaScript
- **Backend:** Python, PyMuPDF, BeautifulSoup, Requests, gdown
- **Публикация:** GitHub Pages
- **Автоматизация:** GitHub Actions
- **Офлайн-режим:** Service Worker, Cache API

## Структура проекта

```text
.
├── .github/workflows/       # Автоматическое обновление
├── backend/
│   ├── app.py               # Загрузка PDF и разбор расписания
│   ├── requirements.txt     # Python-зависимости
│   └── test_app.py          # Тесты парсера
├── docs/
│   ├── index.html           # Веб-приложение
│   ├── schedule.json        # Опубликованные данные
│   ├── sw.js                # Кэш и офлайн-режим
│   ├── manifest.webmanifest # Настройки PWA
│   └── icon.svg             # Иконка
└── README.md
```

## Локальный запуск

Нужен Python 3.12 или новее.

```bash
pip install -r backend/requirements.txt
python -m unittest discover -s backend -p "test_*.py"
python backend/app.py
```

Скрипт получает исходный PDF из интернета и обновляет `docs/schedule.json`.

## Источник данных

Расписание берётся с [официальной страницы школы](https://xn--1274-63d3dhx2g.xn--p1ai/5-11-classes/the-timetable/). Если формат исходного PDF изменится, парсер может потребовать адаптации.

---

<p align="center">
  <sub>Расписание 9Г · Обновление данных — автоматически</sub>
</p>
