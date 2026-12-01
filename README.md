<div align="center">

# 9Г / SCHOOL TIMETABLE

**Твоё расписание. Без лишнего.**

<p>
  <a href="https://shoymean.github.io/school-timetable/"><strong>ОТКРЫТЬ ПРИЛОЖЕНИЕ ↗</strong></a>
  &nbsp;·&nbsp;
  <a href="https://github.com/shoymean/school-timetable/actions">АВТОМАТИЗАЦИЯ ↗</a>
  &nbsp;·&nbsp;
  <a href="https://github.com/shoymean/school-timetable/actions/workflows/test.yml">CI / TESTS ↗</a>
</p>

<img src="docs/preview.svg" alt="9Г — расписание в новом графитовом и лаймовом оформлении" width="100%">

</div>

---

## О проекте

Минималистичное веб-приложение для просмотра расписания 9Г. Показывает предметы, время и кабинеты, автоматически получает обновления из школьного PDF и сохраняет последнюю успешную версию для офлайн-доступа.

## Возможности

- Расписание по дням недели.
- Автоматическая загрузка и обработка школьного PDF.
- Обновление данных через GitHub Actions.
- Адаптивный интерфейс для телефона и компьютера.
- PWA и офлайн-режим через Service Worker.
- Проверка backend, JavaScript и Service Worker в CI.

## Как устроено

\`\`\`text
Школьный PDF
    ↓
GitHub Actions
    ↓
Python backend / PyMuPDF
    ↓
docs/schedule.json
    ↓
GitHub Pages
    ↓
Веб-приложение / PWA
\`\`\`

## Технологии

| Часть | Технологии |
|---|---|
| Интерфейс | HTML, CSS, JavaScript |
| Обработка расписания | Python, PyMuPDF |
| Данные | JSON |
| Публикация | GitHub Pages |
| Автоматизация | GitHub Actions |
| Offline / PWA | Service Worker, Web App Manifest |
| Тесты | Python unittest, Node.js test runner |

## Структура

| Путь | Назначение |
|---|---|
| \`backend/app.py\` | Получение PDF и формирование JSON |
| \`backend/test_app.py\` | Тесты backend |
| \`docs/index.html\` | Интерфейс приложения |
| \`docs/schedule.json\` | Опубликованные данные расписания |
| \`docs/sw.js\` | Кэширование и offline fallback |
| \`docs/manifest.webmanifest\` | Настройки PWA |
| \`docs/icon.svg\` | Основная иконка приложения |
| \`docs/preview.svg\` | Превью проекта |
| \`tests/\` | Тесты frontend-инфраструктуры |
| \`.github/workflows/\` | Автоматизация и CI |

## Автоматизация

- Обновление расписания запускается ежедневно в 18:00 по Москве.
- Ручной запуск: [Update timetable](https://github.com/shoymean/school-timetable/actions/workflows/update-schedule.yml).
- CI запускается при каждом push в \`main\`, Pull Request и вручную.

## Ссылки

- **Приложение:** https://shoymean.github.io/school-timetable/
- **Репозиторий:** https://github.com/shoymean/school-timetable
- **Обновление расписания:** https://github.com/shoymean/school-timetable/actions/workflows/update-schedule.yml
- **Проверки CI:** https://github.com/shoymean/school-timetable/actions/workflows/test.yml

---

<div align="center">
  <sub>9Г / SCHOOL TIMETABLE · AUTOMATED SCHOOL ROUTINE</sub>
</div>
