# Расписание 9Г

<p align="center">
  <img src="docs/icon.svg" width="76" alt="Расписание 9Г">
</p>

<h3 align="center">Всё расписание. Ничего лишнего.</h3>

<p align="center">
  Уроки, время и кабинеты — всегда под рукой.
</p>

<p align="center">
  <a href="https://shoymean.github.io/school-timetable/"><strong>Открыть приложение ↗</strong></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/PWA-ready-344d3c?style=flat-square" alt="PWA">
  <img src="https://img.shields.io/badge/updates-automatic-344d3c?style=flat-square" alt="Автообновление">
  <img src="https://img.shields.io/badge/class-9Г-344d3c?style=flat-square" alt="9Г">
</p>

---

## Возможности

- **Расписание по дням** — предметы, время и кабинеты.
- **Автообновление** — проверка новых данных каждые 15 минут.
- **Офлайн-доступ** — последнее загруженное расписание сохраняется.
- **PWA** — приложение можно установить на устройство.
- **Тёмная тема** — автоматически подстраивается под систему.
- **Поделиться** — быстрая отправка ссылки.

## Обновление расписания

Каждый день в **18:00 МСК** GitHub Actions загружает официальный PDF, Python-парсер извлекает данные 9Г и публикует их в приложении.

Кнопка «Обновить» проверяет опубликованные данные. Запустить сам парсер вручную можно через [GitHub Actions](https://github.com/shoymean/school-timetable/actions/workflows/update-schedule.yml).

## Стек

`HTML` · `CSS` · `JavaScript` · `Python` · `PyMuPDF` · `GitHub Pages` · `GitHub Actions`

## Запуск локально

```bash
pip install -r backend/requirements.txt
python -m unittest discover -s backend -p "test_*.py"
python backend/app.py
```

## Источник

[Официальное расписание школы](https://xn--1274-63d3dhx2g.xn--p1ai/5-11-classes/the-timetable/)

---

<p align="center"><sub>Сделано для 9Г · Обновляется автоматически</sub></p>
