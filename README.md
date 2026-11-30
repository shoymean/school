# Расписание 9Г

<p align="center">
  <img src="docs/preview.svg" alt="Предпросмотр приложения «Расписание 9Г»" width="100%">
</p>

<p align="center">
  <a href="https://shoymean.github.io/school-timetable/"><strong>Открыть приложение ↗</strong></a>
</p>

<p align="center">
  <sub>Уроки · Время · Кабинеты · Автообновление</sub>
</p>

---

### Возможности

- Расписание по дням недели с временем и кабинетами.
- Автоматическая проверка обновлений каждые 15 минут.
- Офлайн-доступ к последней загруженной версии.
- Установка как PWA на телефон или компьютер.
- Светлая и тёмная темы, кнопка «Поделиться».

### Обновление данных

Каждый день в **18:00 МСК** GitHub Actions загружает официальный PDF, извлекает расписание 9Г и публикует его в приложении.

[Источник расписания](https://xn--1274-63d3dhx2g.xn--p1ai/5-11-classes/the-timetable/) · [Запустить обновление вручную](https://github.com/shoymean/school-timetable/actions/workflows/update-schedule.yml)

### Технологии

`HTML` · `CSS` · `JavaScript` · `Python` · `PyMuPDF` · `GitHub Pages` · `GitHub Actions`

### Локальный запуск

```bash
pip install -r backend/requirements.txt
python -m unittest discover -s backend -p "test_*.py"
python backend/app.py
```

<p align="center"><sub>Сделано для 9Г</sub></p>
