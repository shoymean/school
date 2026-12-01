"""Загрузка официального PDF с расписанием и разбор колонки 9Г."""
import json
import re
import sys
import tempfile
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from zoneinfo import ZoneInfo

import pymupdf as fitz
import gdown
import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

OFFICIAL_PAGE = "https://xn--1274-63d3dhx2g.xn--p1ai/5-11-classes/the-timetable/"
SOURCE_DISPLAY = OFFICIAL_PAGE
CLASS_NAME = "9Г"
OUT = Path(__file__).resolve().parent.parent / "docs" / "schedule.json"
MOSCOW = ZoneInfo("Europe/Moscow")
MAX_STALE_DAYS = 7
MAX_PDF_BYTES = 25 * 1024 * 1024
MAX_PDF_PAGES = 100
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; School12Schedule/1.0)"}
COL_LEFT_PAD = 3
COL_WIDTH = 58
NUMBER_X = (30, 60)
NUMBER_TOLERANCE = 8.0
MONTHS = {
    "января": 1, "февраля": 2, "марта": 3, "апреля": 4,
    "мая": 5, "июня": 6, "июля": 7, "августа": 8,
    "сентября": 9, "октября": 10, "ноября": 11, "декабря": 12,
}
WEEKDAYS = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]
WEEKDAY_INDEX = {name.lower(): index for index, name in enumerate(WEEKDAYS)}
BELL_TIMES = {
    "mon_tue_thu": {
        0: ("08:00", "08:30"), 1: ("08:40", "09:20"),
        2: ("09:35", "10:15"), 3: ("10:30", "11:10"),
        4: ("11:25", "12:05"), 5: ("12:15", "12:55"),
        6: ("13:00", "13:40"), 7: ("13:50", "14:30"),
        8: ("14:40", "15:20"),
    },
    "wed_fri": {
        1: ("08:00", "08:40"), 2: ("08:50", "09:30"),
        3: ("09:45", "10:25"), 4: ("10:35", "11:15"),
        5: ("11:30", "12:10"), 6: ("12:20", "13:00"),
        7: ("13:05", "13:45"), 8: ("13:55", "14:35"),
    },
}
DRIVE_ID_RE = re.compile(r"(?:/file/d/|[?&]id=)([A-Za-z0-9_-]+)")
SESSION = requests.Session()
SESSION.headers.update(HEADERS)
SESSION.mount("https://", HTTPAdapter(max_retries=Retry(
    total=3, backoff_factor=2, status_forcelist=(429, 500, 502, 503, 504))))


def is_drive_url(url):
    """Разрешаем только HTTPS-ссылки с точным доменом Google Drive."""
    parsed = urlsplit(url)
    return parsed.scheme == "https" and parsed.hostname == "drive.google.com"


def weekday_number(value):
    if isinstance(value, date):
        return value.weekday()
    if isinstance(value, int) and 0 <= value <= 6:
        return value
    if isinstance(value, str):
        return WEEKDAY_INDEX.get(value.lower())
    return None


def lesson_time(schedule_day, lesson_number):
    weekday = weekday_number(schedule_day)
    if weekday in (5, 6) or weekday is None:
        return None, None
    table = BELL_TIMES["mon_tue_thu"] if weekday in (0, 1, 3) else BELL_TIMES["wed_fri"]
    return table.get(lesson_number, (None, None))


def drive_urls_from_page(url):
    """Ссылки на Google Drive: сначала из iframe/embed, потом из обычных ссылок."""
    response = SESSION.get(url, timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")

    def collect(tags):
        found = []
        for tag in tags:
            raw = tag.get("src") or tag.get("data") or tag.get("href")
            if not raw:
                continue
            candidate = urljoin(url, raw)
            if is_drive_url(candidate) and DRIVE_ID_RE.search(candidate):
                found.append(candidate)
        return found

    embedded = collect(soup.find_all(["iframe", "embed"]))
    links = collect(soup.find_all("a"))
    return list(dict.fromkeys(embedded + links))


def find_pdf_url():
    candidates = drive_urls_from_page(OFFICIAL_PAGE)
    if not candidates:
        raise RuntimeError("На странице расписания не найдена ссылка на PDF.")
    return candidates[0]


def download_pdf(url):
    if not is_drive_url(url):
        raise RuntimeError("Разрешены только HTTPS-ссылки с домена drive.google.com.")
    match = DRIVE_ID_RE.search(url)
    if not match:
        raise RuntimeError("Не удалось извлечь ID PDF из ссылки Google Drive.")
    file_id = match.group(1)
    with tempfile.TemporaryDirectory() as tmp:
        output = str(Path(tmp) / "timetable.pdf")
        attempts = (
            lambda: gdown.download(id=file_id, output=output, quiet=False),
            lambda: gdown.download(
                f"https://drive.google.com/uc?id={file_id}&export=download",
                output=output, quiet=False, fuzzy=True),
        )
        for attempt in attempts:
            Path(output).unlink(missing_ok=True)
            try:
                attempt()
            except Exception as exc:
                print(f"gdown: {exc}", file=sys.stderr)
                continue
            path = Path(output)
            if path.exists():
                if path.stat().st_size > MAX_PDF_BYTES:
                    raise RuntimeError(f"PDF превышает лимит {MAX_PDF_BYTES // (1024 * 1024)} МБ.")
                data = path.read_bytes()
                if data.startswith(b"%PDF"):
                    return data
    raise RuntimeError("Google Drive не отдал PDF-файл (получен не-PDF ответ).")


def parse_schedule(pdf_bytes):
    if len(pdf_bytes) > MAX_PDF_BYTES:
        raise RuntimeError(f"PDF превышает лимит {MAX_PDF_BYTES // (1024 * 1024)} МБ.")
    if not pdf_bytes.startswith(b"%PDF"):
        raise RuntimeError("Полученный файл не имеет сигнатуру PDF.")
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        if len(doc) > MAX_PDF_PAGES:
            raise RuntimeError(f"PDF содержит больше {MAX_PDF_PAGES} страниц.")
        for page in doc:
            words = sorted(page.get_text("words"), key=lambda item: (item[1], item[0]))
            header = next((w for w in words if re.fullmatch(CLASS_NAME, w[4], re.I)), None)
            if not header:
                continue

            page_text = page.get_text("text", sort=True)
            warnings = []
            date_match = re.search(
                r"на\s+(\d{1,2})\s+(" + "|".join(MONTHS) + r")\s+(\d{4})", page_text, re.I)
            schedule_date = None
            if date_match:
                day_number, month_name, year = date_match.groups()
                try:
                    schedule_date = date(int(year), MONTHS[month_name.lower()], int(day_number))
                except ValueError as exc:
                    raise RuntimeError("В PDF указана некорректная дата расписания.") from exc
            else:
                warnings.append("В PDF не указана дата расписания.")

            weekday = next((n for n in WEEKDAYS if re.search(n, page_text, re.I)), None)
            if weekday and schedule_date and schedule_date.weekday() != WEEKDAY_INDEX[weekday.lower()]:
                warnings.append("Дата и день недели в PDF не совпадают.")
            if not weekday and schedule_date:
                weekday = WEEKDAYS[schedule_date.weekday()]
                warnings.append("День недели определён по дате, указанной в PDF.")

            schedule_day = weekday if weekday else schedule_date
            header_y = header[1]
            col_x0 = header[0] - COL_LEFT_PAD
            col_x1 = header[0] + COL_WIDTH
            in_table = lambda w: header_y + 8 < w[1] < page.rect.height - 8
            lesson_words = [w for w in words if in_table(w) and col_x0 <= w[0] < col_x1]
            number_words = [
                w for w in words
                if in_table(w) and NUMBER_X[0] <= w[0] < NUMBER_X[1]
                and re.fullmatch(r"\d{1,2}", w[4])
            ]

            rows = []
            for word in lesson_words:
                if not rows or abs(rows[-1]["y"] - word[1]) > 2.0:
                    rows.append({"y": word[1], "words": []})
                rows[-1]["words"].append(word)

            by_number = {}
            for row in rows:
                row_words = sorted(row["words"], key=lambda w: w[0])
                subject_words, rooms = [], []
                for word in row_words:
                    token = word[4].strip()
                    if re.fullmatch(r"\d{2,4}[А-ЯA-Z]?", token):
                        rooms.append(token)
                    else:
                        subject_words.append(word)

                subject, previous_x1 = "", None
                for word in subject_words:
                    if subject and previous_x1 is not None and word[0] - previous_x1 > 4.0:
                        subject += " "
                    subject += word[4].strip()
                    previous_x1 = word[2]
                subject = re.sub(r"\s+", " ", subject).strip()
                if not subject:
                    continue

                nearest = min(number_words, key=lambda w: abs(w[1] - row["y"]), default=None)
                if not nearest or abs(nearest[1] - row["y"]) > NUMBER_TOLERANCE:
                    raise RuntimeError(f"Для урока «{subject}» не найден номер в таблице.")
                number = int(nearest[4])
                entry = by_number.setdefault(number, {"subjects": [], "rooms": []})
                entry["subjects"].append(subject)
                entry["rooms"].extend(rooms)

            if not by_number:
                raise RuntimeError(f"В ежедневном PDF не найдены уроки {CLASS_NAME}.")

            lessons = []
            for number, entry in by_number.items():
                subjects = list(dict.fromkeys(entry["subjects"]))
                rooms = list(dict.fromkeys(entry["rooms"]))
                start_time, end_time = lesson_time(schedule_day, number)
                lessons.append({
                    "number": number, "start": start_time, "end": end_time,
                    "subject": " / ".join(subjects), "room": "/".join(rooms) or None,
                })
            lessons.sort(key=lambda lesson: lesson["number"])
            weekday_index = weekday_number(weekday)
            result = [{
                "date": schedule_date.isoformat() if schedule_date else None,
                "weekday": weekday,
                "isSchoolDay": weekday_index not in (5, 6),
                "warnings": warnings,
                "lessons": lessons,
            }]
            return result

        raise RuntimeError(f"В PDF не найдена страница с расписанием {CLASS_NAME}.")

    finally:
        close = getattr(doc, "close", None)
        if callable(close):
            close()

def fetch_pdf(attempts=3, delay=20):
    """Поиск и скачивание PDF с повторами: Google Drive иногда отвечает сбоем."""
    last_error = None
    for number in range(1, attempts + 1):
        try:
            pdf_url = find_pdf_url()
            print(f"Source PDF: {pdf_url}")
            return download_pdf(pdf_url)
        except Exception as exc:
            last_error = exc
            print(f"Attempt {number}/{attempts} failed: {exc}", file=sys.stderr)
            if number < attempts:
                time.sleep(delay)
    raise last_error


def read_previous():
    try:
        payload = json.loads(OUT.read_text("utf-8")) if OUT.exists() else None
        if isinstance(payload, dict) and isinstance(payload.get("days"), list):
            return payload
    except (OSError, ValueError):
        pass
    return None


def write_json(payload):
    OUT.parent.mkdir(parents=True, exist_ok=True)
    temporary = OUT.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2), "utf-8")
    temporary.replace(OUT)


def successful_copy_is_fresh(payload, now):
    if not payload or payload.get("status") not in ("ok", "stale") or not payload.get("days"):
        return False
    try:
        updated = datetime.fromisoformat(payload["updatedAt"])
        if updated.tzinfo is None:
            updated = updated.replace(tzinfo=MOSCOW)
        age = now - updated.astimezone(MOSCOW)
        return timedelta(0) <= age <= timedelta(days=MAX_STALE_DAYS)
    except (KeyError, TypeError, ValueError):
        return False


def main():
    old = read_previous()
    now = datetime.now(MOSCOW)
    try:
        schedule = parse_schedule(fetch_pdf())
        warnings = []
        for item in schedule:
            warnings.extend(item.get("warnings", []))
            if item.get("date") and date.fromisoformat(item["date"]) < now.date():
                warnings.append(f"В PDF указана прошедшая дата: {item['date']}.")

        # Сохраняем опубликованные дни, чтобы календарь мог открывать предыдущие недели.
        history_start = now.date() - timedelta(days=35)
        history_end = now.date() + timedelta(days=35)
        days_by_date = {}
        if old:
            for previous_day in old.get("days", []):
                raw_date = previous_day.get("date") if isinstance(previous_day, dict) else None
                try:
                    previous_date = date.fromisoformat(raw_date)
                except (TypeError, ValueError):
                    continue
                if history_start <= previous_date <= history_end:
                    days_by_date[raw_date] = previous_day

        undated_days = []
        for item in schedule:
            raw_date = item.get("date")
            try:
                parsed_date = date.fromisoformat(raw_date)
            except (TypeError, ValueError):
                undated_days.append(item)
                continue
            days_by_date[raw_date] = item
        history = [days_by_date[key] for key in sorted(days_by_date)] + undated_days

        payload = {
            "class": CLASS_NAME, "updatedAt": now.isoformat(), "lastAttemptAt": now.isoformat(),
            "source": SOURCE_DISPLAY, "days": history, "status": "ok",
            "warnings": list(dict.fromkeys(warnings)), "message": None,
        }
    except Exception as exc:
        message = f"Не удалось обновить расписание: {exc}"
        print(message, file=sys.stderr)
        if successful_copy_is_fresh(old, now):
            payload = dict(old)
            payload["status"] = "stale"
            payload["lastAttemptAt"] = now.isoformat()
            payload["message"] = "Обновление не удалось. Показано последнее успешно полученное расписание."
            payload["warnings"] = list(dict.fromkeys(
                list(payload.get("warnings") or []) + [payload["message"]]
            ))
        else:
            payload = {
                "class": CLASS_NAME, "updatedAt": None, "lastAttemptAt": now.isoformat(),
                "source": SOURCE_DISPLAY, "days": [], "status": "unavailable",
                "warnings": [], "message": "Расписание недоступно: нет успешной копии за последние 7 дней.",
            }

    # Сбой записи не перехватывается: атомарная запись сохраняет предыдущий JSON.
    write_json(payload)
    if payload["status"] == "ok":
        print(f"OK: published {CLASS_NAME}; days={len(payload['days'])}; "
              f"lessons={sum(len(d['lessons']) for d in payload['days'])}")
    else:
        print(f"Published fallback state: {payload['status']}", file=sys.stderr)


if __name__ == "__main__":
    main()
