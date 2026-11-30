"""Загрузка официального PDF с расписанием и разбор колонки 9Г."""
import json
import re
import sys
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

import fitz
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
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; School12Schedule/1.0)"}

# Геометрия PDF (в pt). Колонка класса отсчитывается от его заголовка,
# шаг колонок в документе около 61 pt.
COL_LEFT_PAD = 3
COL_WIDTH = 58
NUMBER_X = (30, 60)  # колонка с номерами уроков у левого края
NUMBER_TOLERANCE = 8.0  # макс. отступ строки от номера урока (подгруппы идут в соседних строках)

MONTHS = {
    "января": 1, "февраля": 2, "марта": 3, "апреля": 4,
    "мая": 5, "июня": 6, "июля": 7, "августа": 8,
    "сентября": 9, "октября": 10, "ноября": 11, "декабря": 12,
}
WEEKDAYS = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]

# Расписание звонков. Понедельник=0 ... Воскресенье=6.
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


def lesson_time(schedule_date, lesson_number):
    weekday = schedule_date.weekday()
    if weekday in (0, 1, 3):
        table = BELL_TIMES["mon_tue_thu"]
    elif weekday in (2, 4):
        table = BELL_TIMES["wed_fri"]
    else:
        return None, None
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
            if "drive.google.com" in candidate and DRIVE_ID_RE.search(candidate):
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
            except Exception as exc:  # gdown бросает разные исключения
                print(f"gdown: {exc}", file=sys.stderr)
                continue
            path = Path(output)
            if path.exists():
                data = path.read_bytes()
                if data.startswith(b"%PDF"):
                    return data
    raise RuntimeError("Google Drive не отдал PDF-файл (получен не-PDF ответ).")


def parse_schedule(pdf_bytes):
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    result = []

    for page in doc:
        words = sorted(page.get_text("words"), key=lambda item: (item[1], item[0]))
        header = next((w for w in words if re.fullmatch(CLASS_NAME, w[4], re.I)), None)
        if not header:
            continue

        page_text = page.get_text("text", sort=True)
        date_match = re.search(
            r"на\s+(\d{1,2})\s+(" + "|".join(MONTHS) + r")\s+(\d{4})", page_text, re.I)
        if not date_match:
            raise RuntimeError("В ежедневном PDF не найдена дата расписания.")
        day_number, month_name, year = date_match.groups()
        schedule_date = datetime(int(year), MONTHS[month_name.lower()], int(day_number)).date()

        weekday = next((n for n in WEEKDAYS if re.search(n, page_text, re.I)), None)
        if not weekday:
            raise RuntimeError("В ежедневном PDF не найден день недели.")
        if schedule_date.weekday() != WEEKDAYS.index(weekday):
            raise RuntimeError("Дата и день недели в ежедневном PDF не совпадают.")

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
            entry = by_number.setdefault(int(nearest[4]), {"subjects": [], "rooms": []})
            entry["subjects"].append(subject)
            entry["rooms"].extend(rooms)

        lessons = []
        for number, entry in by_number.items():
            # Урок по подгруппам: несколько строк в одной ячейке -> один урок
            subjects = list(dict.fromkeys(entry["subjects"]))
            rooms = list(dict.fromkeys(entry["rooms"]))
            start_time, end_time = lesson_time(schedule_date, number)
            lessons.append({
                "number": number, "start": start_time, "end": end_time,
                "subject": " / ".join(subjects), "room": "/".join(rooms) or None,
            })

        if not lessons:
            raise RuntimeError(f"В ежедневном PDF не найдены уроки {CLASS_NAME}.")
        numbers = [lesson["number"] for lesson in lessons]
        if any(number not in range(0, 9) for number in numbers):
            raise RuntimeError(f"В расписании {CLASS_NAME} найден недопустимый номер урока.")
        lessons.sort(key=lambda lesson: lesson["number"])

        result.append({"date": schedule_date.isoformat(), "weekday": weekday, "lessons": lessons})

    if len(result) != 1:
        raise RuntimeError(f"Ожидалась одна страница с расписанием {CLASS_NAME}, найдено: {len(result)}.")
    return result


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
        return json.loads(OUT.read_text("utf-8")) if OUT.exists() else None
    except (OSError, ValueError):
        return None


def write_json(payload):
    OUT.parent.mkdir(parents=True, exist_ok=True)
    temporary = OUT.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2), "utf-8")
    temporary.replace(OUT)


def main():
    old = read_previous()
    try:
        schedule = parse_schedule(fetch_pdf())
        now = datetime.now(MOSCOW)
        for item in schedule:
            if datetime.fromisoformat(item["date"]).date() < now.date() - timedelta(days=1):
                print(f"WARNING: в PDF устаревшее расписание на {item['date']}", file=sys.stderr)
        days = [{"date": i["date"], "weekday": i["weekday"], "isSchoolDay": True,
                 "lessons": i["lessons"]} for i in schedule]
        write_json({"class": CLASS_NAME, "updatedAt": now.isoformat(), "source": SOURCE_DISPLAY,
                    "days": days, "status": "ok", "message": None})
        print(f"OK: published {CLASS_NAME}; days={len(days)}; "
              f"lessons={sum(len(d['lessons']) for d in days)}")
    except Exception as exc:
        print(f"Update failed: {exc}", file=sys.stderr)
        if old and old.get("status") == "ok":
            print("Keeping previous successful schedule.", file=sys.stderr)
        else:
            write_json({"class": CLASS_NAME, "updatedAt": None, "source": SOURCE_DISPLAY, "days": [],
                        "status": "unavailable",
                        "message": "Расписание временно недоступно или формат документа не распознан."})
        raise


if __name__ == "__main__":
    main()
