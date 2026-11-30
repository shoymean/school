<div align="center">

# Расписание 9Г

**Школьное расписание — аккуратно, понятно и всегда под рукой.**

<p>
  <a href="https://shoymean.github.io/school-timetable/"><strong>ОТКРЫТЬ ПРИЛОЖЕНИЕ ↗</strong></a>
  &nbsp;·&nbsp;
  <a href="https://github.com/shoymean/school-timetable/actions">Статус автоматизации</a>
</p>

<img src="docs/preview.svg" alt="Превью приложения в тёмно-фиолетовом оформлении" width="100%">

</div>

## Что делает проект

Приложение показывает актуальное расписание класса 9Г: предметы, время уроков и кабинеты. Оно автоматически получает школьный PDF, извлекает данные и публикует их на сайте.

## Возможности

| Возможность | Как работает |
|---|---|
| Автообновление | GitHub Actions ежедневно загружает PDF и обновляет расписание |
| Расписание по урокам | Предметы, звонки и кабинеты отображаются в удобном виде |
| Офлайн-доступ | Последняя успешная версия сохраняется в браузере до 7 дней |
| Защита от ошибок | При сбое обновления показывается пометка об устаревших данных |
| Установка на телефон | Сайт поддерживает PWA и может быть добавлен на главный экран |
| Адаптивный интерфейс | Макет подстраивается под телефон, планшет и компьютер |

## Как устроено

\`\`\`text
Школьная страница
       │
       ▼
Google Drive · PDF
       │
       ▼
Python backend
  загрузка и парсинг
       │
       ▼
docs/schedule.json
       │
       ▼
GitHub Pages · сайт
       │
       ▼
Service Worker · offline-кэш
\`\`\`

- **Backend:** Python, Requests, BeautifulSoup, PyMuPDF, gdown.
- **Автоматизация:** GitHub Actions.
- **Frontend:** HTML, CSS и JavaScript без тяжёлых фреймворков.
- **Публикация:** GitHub Pages из каталога \`docs/\`.

## Обновление данных

Workflow запускается автоматически каждый день в 18:00 по московскому времени. Его также можно запустить вручную на GitHub:

[Открыть workflow обновления](https://github.com/shoymean/school-timetable/actions/workflows/update-schedule.yml).

## Разработка и тесты

Локальный запуск тестов:

\`\`\`bash
pip install -r backend/requirements.txt
python -m unittest discover -s backend -p "test_*.py" -v
node --test tests/*.test.js
\`\`\`

Проверка синтаксиса frontend и Service Worker:

\`\`\`bash
node --check docs/sw.js
\`\`\`

## Структура проекта

\`\`\`text
.
├── .github/workflows/   # CI и ежедневное обновление
├── backend/             # загрузка PDF и парсер
├── docs/                # сайт и публикуемые данные
│   ├── index.html
│   ├── hero.svg
│   ├── preview.svg
│   ├── schedule.json
│   └── sw.js
├── tests/               # тесты offline-кэша
└── README.md
\`\`\`

---

<div align="center">
  <sub>Расписание 9Г · Автоматизация школьной рутины</sub>
</div>
