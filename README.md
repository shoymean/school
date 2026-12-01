<div align="center">

# РАСПИСАНИЕ / 9Г

**Учебная неделя — в одном месте.**

<p>
  <a href="https://shoymean.github.io/school-timetable/"><strong>ОТКРЫТЬ РАСПИСАНИЕ</strong></a>
  &nbsp;·&nbsp;
  <a href="https://github.com/shoymean/school-timetable/actions/workflows/update-schedule.yml">ОБНОВЛЕНИЕ ДАННЫХ</a>
  &nbsp;·&nbsp;
  <a href="https://github.com/shoymean/school-timetable/actions/workflows/test.yml">ПРОВЕРКИ ПРОЕКТА</a>
</p>

<img src="docs/preview.svg" alt="Тёмное оформление приложения расписания 9Г" width="100%">

</div>

---

## О проекте

Веб-приложение для просмотра расписания 9Г. На одной странице собраны предметы, время занятий и номера кабинетов. Данные автоматически загружаются из школьного PDF, а последняя успешная версия доступна без подключения к интернету.

## Возможности

- Расписание по дням недели.
- Автоматическое получение и обработка школьного PDF.
- Обновление данных по расписанию и вручную через GitHub Actions.
- Адаптация для мобильных устройств и компьютеров.
- Установка как PWA и офлайн-доступ.
- Автоматические проверки Python, JavaScript и Service Worker.

## Как работает проект

\`\`\`text
Школьный PDF
    |
    v
GitHub Actions
    |
    v
Python backend
    |
    v
docs/schedule.json
    |
    v
GitHub Pages
    |
    v
Веб-приложение
\`\`\`

## Технологии

| Компонент | Технологии |
|---|---|
| Интерфейс | HTML, CSS, JavaScript |
| Обработка PDF | Python, PyMuPDF |
| Данные | JSON |
| Публикация | GitHub Pages |
| Автоматизация | GitHub Actions |
| Установка и офлайн-режим | PWA, Service Worker |
| Тестирование | Python unittest, Node.js test runner |

## Структура репозитория

| Путь | Назначение |
|---|---|
| \`backend/app.py\` | Загрузка PDF и формирование расписания |
| \`backend/test_app.py\` | Тесты backend |
| \`docs/index.html\` | Страница приложения |
| \`docs/schedule.json\` | Актуальные данные расписания |
| \`docs/sw.js\` | Кэширование и офлайн-режим |
| \`docs/manifest.webmanifest\` | Настройки PWA |
| \`docs/icon.svg\` | Иконка приложения |
| \`docs/hero.svg\` | Иллюстрация главной страницы |
| \`docs/preview.svg\` | Обложка репозитория |

## Обновление и проверки

- Автоматическое обновление расписания — ежедневно в 18:00 по московскому времени.
- [Запустить обновление вручную](https://github.com/shoymean/school-timetable/actions/workflows/update-schedule.yml).
- Проверки запускаются при каждом push в \`main\`, Pull Request и вручную.

## Ссылки

- Приложение: https://shoymean.github.io/school-timetable/
- Исходный код: https://github.com/shoymean/school-timetable
- Обновление расписания: https://github.com/shoymean/school-timetable/actions/workflows/update-schedule.yml
- Проверки: https://github.com/shoymean/school-timetable/actions/workflows/test.yml

---

<div align="center">
  <sub>9Г · РАСПИСАНИЕ УРОКОВ</sub>
</div>
