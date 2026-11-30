import io, json, re, sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
from urllib.parse import urljoin
import requests
import fitz
import gdown
from bs4 import BeautifulSoup

OFFICIAL_PAGE = "https://xn--1274-63d3dhx2g.xn--p1ai/5-11-classes/the-timetable/"
SOURCE_DISPLAY = "https://xn--1274-63d3dhx2g.xn--p1ai/5-11-classes/the-timetable/"
OUT = Path("docs/schedule.json")
MOSCOW = ZoneInfo("Europe/Moscow")
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; School12Schedule/1.0)"}

# Bell times supplied by the user. Weekday index: Monday=0 ... Sunday=6.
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


def lesson_time(schedule_date, lesson_number):
    weekday = schedule_date.weekday()
    if weekday in (0, 1, 3):
        table = BELL_TIMES["mon_tue_thu"]
    elif weekday in (2, 4):
        table = BELL_TIMES["wed_fri"]
    else:
        return None, None
    return table.get(lesson_number, (None, None))


SESSION = requests.Session()
SESSION.headers.update(HEADERS)


def drive_urls_from_page(url):
    response = SESSION.get(url, timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    found = []
    for tag in soup.find_all(["iframe", "embed", "a"]):
        raw = tag.get("src") or tag.get("data") or tag.get("href")
        if not raw:
            continue
        candidate = urljoin(url, raw)
        if "drive.google.com" in candidate and re.search(r"(?:/file/d/|[?&]id=)([A-Za-z0-9_-]+)", candidate):
            found.append(candidate)
    return list(dict.fromkeys(found)), soup


def find_pdf_url():
    # The user-specified page is the sole source. Its iframe is replaced with
    # the current daily PDF for grades 5-11.
    candidates, _ = drive_urls_from_page(OFFICIAL_PAGE)
    if not candidates:
        raise RuntimeError("На ежедневной странице расписания не найдена ссылка на PDF.")
    return candidates[0]


def download_pdf(url):
    output = "/tmp/school12-timetable.pdf"
    match = re.search(r"(?:/file/d/|[?&]id=)([A-Za-z0-9_-]+)", url)
    if not match:
        raise RuntimeError("Не удалось извлечь ID PDF из ссылки Google Drive.")
    file_id = match.group(1)

    # Download by file ID rather than the /preview URL: Drive preview may return HTML.
    for attempt_url in (None, f"https://drive.google.com/uc?id={file_id}&export=download"):
        Path(output).unlink(missing_ok=True)
        if attempt_url is None:
            result = gdown.download(id=file_id, output=output, quiet=False)
        else:
            result = gdown.download(attempt_url, output=output, quiet=False, fuzzy=True)
        if result and Path(output).exists():
            data = Path(output).read_bytes()
            if data.startswith(b"%PDF"):
                return data

    raise RuntimeError("Google Drive не отдал PDF-файл (получен не-PDF ответ).")



def parse_schedule(pdf_bytes):
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    month_numbers = {
        "января": 1, "февраля": 2, "марта": 3, "апреля": 4,
        "мая": 5, "июня": 6, "июля": 7, "августа": 8,
        "сентября": 9, "октября": 10, "ноября": 11, "декабря": 12
    }
    result = []

    for page_no, page in enumerate(doc):
        words = sorted(page.get_text("words"), key=lambda item: (item[1], item[0]))
        header = next((w for w in words if re.fullmatch(r"9Г", w[4], re.I)), None)
        if not header:
            continue

        page_text = page.get_text("text", sort=True)
        date_match = re.search(
            r"на\s+(\d{1,2})\s+(января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря)\s+(\d{4})",
            page_text,
            re.I
        )
        if not date_match:
            raise RuntimeError("В ежедневном PDF не найдена дата расписания.")
        day_number, month_name, year = date_match.groups()
        schedule_date = datetime(int(year), month_numbers[month_name.lower()], int(day_number)).date()

        weekday_names = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]
        weekday = next((name for name in weekday_names if re.search(name, page_text, re.I)), None)
        if not weekday:
            raise RuntimeError("В ежедневном PDF не найден день недели.")
        if schedule_date.weekday() != weekday_names.index(weekday):
            raise RuntimeError("Дата и день недели в ежедневном PDF не совпадают.")

        header_y = header[1]
        # 9Г occupies its own fixed column in the daily PDF.
        lesson_words = [
            w for w in words
            if header_y + 8 < w[1] < page.rect.height - 8
            and 250 <= w[0] < 305
        ]
        number_words = [
            w for w in words
            if header_y + 8 < w[1] < page.rect.height - 8
            and 38 <= w[0] < 52
            and re.fullmatch(r"\d{1,2}", w[4])
        ]

        rows = []
        for word in lesson_words:
            y = word[1]
            if not rows or abs(rows[-1]["y"] - y) > 2.0:
                rows.append({"y": y, "words": []})
            rows[-1]["words"].append(word)

        lessons = []
        for row in rows:
            row_words = sorted(row["words"], key=lambda w: w[0])
            subject_words, room = [], None
            for word in row_words:
                token = word[4].strip()
                if re.fullmatch(r"\d{3,4}[А-ЯA-Z]?", token):
                    room = token
                else:
                    subject_words.append(word)

            subject = ""
            previous_x1 = None
            for word in subject_words:
                token = word[4].strip()
                if subject and previous_x1 is not None and word[0] - previous_x1 > 4.0:
                    subject += " "
                subject += token
                previous_x1 = word[2]
            subject = re.sub(r"\s+", " ", subject).strip()
            if not subject:
                continue

            nearest = min(number_words, key=lambda word: abs(word[1] - row["y"]), default=None)
            if not nearest or abs(nearest[1] - row["y"]) > 3.0:
                raise RuntimeError(f"Для урока «{subject}» не найден номер в таблице.")
            number = int(nearest[4])

            start_time, end_time = lesson_time(schedule_date, number)
            lessons.append({
                "number": number,
                "start": start_time,
                "end": end_time,
                "subject": subject,
                "room": room
            })

        if not lessons:
            raise RuntimeError("В ежедневном PDF не найдены уроки 9Г.")

        numbers = [lesson["number"] for lesson in lessons]
        if len(numbers) != len(set(numbers)):
            raise RuntimeError("В расписании 9Г обнаружены повторяющиеся номера уроков.")
        if any(number not in range(0, 9) for number in numbers):
            raise RuntimeError("В расписании 9Г найден недопустимый номер урока.")
        if any(not lesson["start"] or not lesson["end"] for lesson in lessons):
            raise RuntimeError("Для одного или нескольких уроков не найдено время звонков.")
        lessons.sort(key=lambda lesson: lesson["number"])

        result.append({
            "date": schedule_date.isoformat(),
            "weekday": weekday,
            "lessons": lessons
        })

    if len(result) != 1:
        raise RuntimeError(f"Ожидалась одна страница с расписанием 9Г, найдено: {len(result)}.")
    return result


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    old = json.loads(OUT.read_text("utf-8")) if OUT.exists() else None
    try:
        pdf_url = find_pdf_url()
        print(f"Source PDF: {pdf_url}")
        pdf = download_pdf(pdf_url)
        schedule = parse_schedule(pdf)
        now = datetime.now(MOSCOW)
        days = [{
            "date": item["date"],
            "weekday": item["weekday"],
            "isSchoolDay": True,
            "lessons": item["lessons"]
        } for item in schedule]
        if not days:
            raise RuntimeError("Ежедневный PDF не содержит расписание 9Г.")
        payload = {"class":"9Г","updatedAt":now.isoformat(),"source":SOURCE_DISPLAY,"days":days,"status":"ok","message":None}
        temporary = OUT.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2), "utf-8")
        temporary.replace(OUT)
        print(f"OK: published 9Г; days={len(days)}; lessons={sum(len(item['lessons']) for item in days)}")
    except Exception as exc:
        print(f"Update failed: {exc}", file=sys.stderr)
        if old and old.get("status") == "ok":
            print("Keeping previous successful schedule.", file=sys.stderr)
        else:
            OUT.write_text(json.dumps({"class":"9Г","updatedAt":None,"source":SOURCE_DISPLAY,"days":[],"status":"unavailable","message":"Расписание временно недоступно или формат документа не распознан."}, ensure_ascii=False, indent=2), "utf-8")
        raise


if __name__ == "__main__":
    main()
