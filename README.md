<!-- Dark-friendly README: GitHub renders this using the viewer's selected theme. -->

<div align="center">

# Расписание уроков 9Г

<p><strong>Школьное расписание — автоматически обновляется и всегда под рукой.</strong></p>

<a href="https://shoymean.github.io/school-timetable/">
  <img src="https://img.shields.io/badge/ОТКРЫТЬ-РАСПИСАНИЕ-7C3AED?style=for-the-badge&logo=googlecalendar&logoColor=white" alt="Открыть расписание">
</a>
<a href="https://github.com/shoymean/school-timetable/actions/workflows/update-schedule.yml">
  <img src="https://img.shields.io/badge/ACTIONS-АВТООБНОВЛЕНИЕ-20242D?style=for-the-badge&logo=githubactions&logoColor=white" alt="GitHub Actions">
</a>

<br>

<img src="https://img.shields.io/badge/CLASS-9Г-20242D?style=flat-square" alt="Класс 9Г">
<img src="https://img.shields.io/badge/DEPLOY-GITHUB%20PAGES-20242D?style=flat-square&logo=githubpages&logoColor=white" alt="GitHub Pages">
<img src="https://img.shields.io/badge/STATUS-AUTOMATED-20242D?style=flat-square&logo=dependabot&logoColor=white" alt="Автоматизация">

</div>

---

## О проекте

Сервис получает актуальный PDF с сайта школы, находит расписание **9Г**, извлекает предметы, кабинеты и время уроков и публикует данные на GitHub Pages.

| Возможность | Как работает |
|:--|:--|
| Автообновление | Каждый день в **18:00 МСК** |
| Обновление страницы | При открытии и каждые **15 минут** |
| Ручной запуск | Через GitHub Actions |
| Защита данных | При ошибке загрузки сохраняется последняя корректная версия |
| Офлайн-режим | Service Worker кэширует приложение |

## Источники

- [Открыть расписание 9Г](https://shoymean.github.io/school-timetable/)
- [Официальное расписание школы (PDF)](https://xn--1274-63d3dhx2g.xn--p1ai/5-11-classes/the-timetable/)

## Ручное обновление

1. Откройте [GitHub Actions](https://github.com/shoymean/school-timetable/actions/workflows/update-schedule.yml).
2. Выберите workflow **Update timetable**.
3. Нажмите **Run workflow** и подтвердите запуск.

> Кнопка ручного запуска на сайте открывает страницу Actions. Сам запуск нужно подтвердить на GitHub.

## Структура проекта

| Путь | Назначение |
|:--|:--|
| `backend/app.py` | Загрузка PDF и разбор расписания |
| `backend/test_app.py` | Автоматические тесты |
| `.github/workflows/update-schedule.yml` | Планировщик и публикация |
| `docs/index.html` | Веб-интерфейс |
| `docs/schedule.json` | Актуальные данные расписания |
| `docs/sw.js` | Кэширование и офлайн-режим |
| `docs/manifest.webmanifest` | Настройки установки веб-приложения |

## Публикация

Проект размещён на **GitHub Pages**: ветка `main`, каталог `/docs`.

---

<div align="center">
  <sub>school-timetable · Расписание уроков 9Г</sub>
</div>
