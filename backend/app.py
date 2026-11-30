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
SOURCE_DISPLAY = "https://12школа74.рф/5-11-classes/the-timetable/"
OUT = Path("docs/schedule.json")
MOSCOW = ZoneInfo("Europe/Moscow")
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; School12Schedule/1.0)"}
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
    # The current school page links to a separate academic-year page containing the Drive iframe.
    root_urls, root_soup = drive_urls_from_page(OFFICIAL_PAGE)
    # Only inspect the academic-year page for grades 5-11. Other links containing
    # the word "расписание" may lead to extracurricular schedules.
    target_page = urljoin(
        OFFICIAL_PAGE,
        "https://xn--1274-63d3dhx2g.xn--p1ai/5-11-classes/the-schedule-for-the-2018-2019-academic-year/"
    )
    candidates = []
    urls, _ = drive_urls_from_page(target_page)
    candidates.extend(urls)
    if not candidates:
        raise RuntimeError("На официальном сайте не найдена ссылка на PDF расписания.")
    # Prefer a file preview URL, which gdown can resolve without a hard-coded file ID.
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



BELL_SCHEDULE_URL = "https://xn--1274-63d3dhx2g.xn--p1ai/5-11-classes/the-schedule-calls/"


def fetch_bell_times():
    """Read lesson times from the school's current official bell-schedule page."""
    response = SESSION.get(BELL_SCHEDULE_URL, timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    groups = {}
    pattern = re.compile(
        r"(?:([0-9]{1,2})\)\s*)?([0-9]{1,2})[.:]([0-9]{2})\s*[-–]\s*([0-9]{1,2})[.:]([0-9]{2})"
    )

    # The official table has separate adjacent cells: weekday group, then its bell times.
    for row in soup.find_all("tr"):
        cells = row.find_all(["td", "th"])
        for index in range(len(cells) - 1):
            label = cells[index].get_text(" ", strip=True).lower()
            value = cells[index + 1].get_text(" ", strip=True).lower()
            if "понедельник" in label and "вторник" in label and "четверг" in label:
                group = "mon_tue_thu"
            elif "среда" in label and "пятница" in label:
                group = "wed_fri"
            else:
                continue

            times = {}
            for match in pattern.finditer(value):
                number, sh, sm, eh, em = match.groups()
                start_minutes = int(sh) * 60 + int(sm)
                end_minutes = int(eh) * 60 + int(em)
                if number is None or end_minutes <= start_minutes:
                    continue
                times[int(number)] = (f"{int(sh):02d}:{sm}", f"{int(eh):02d}:{em}")
            if len(times) >= 6:
                groups[group] = times

    if not groups.get("mon_tue_thu") or not groups.get("wed_fri"):
        raise RuntimeError("Не удалось прочитать расписание звонков с официального сайта школы.")

    result = {}
    for day in ("Понедельник", "Вторник", "Четверг"):
        result[day] = dict(groups["mon_tue_thu"])
        result[day][0] = ("08:00", "08:30")
    for day in ("Среда", "Пятница"):
        result[day] = dict(groups["wed_fri"])
    return result


def add_lesson_times(schedule, bell_times):
    for day in schedule:
        times = bell_times.get(day["weekday"], {})
        for lesson in day["lessons"]:
            interval = times.get(lesson["number"])
            if interval:
                lesson["start"], lesson["end"] = interval


def parse_schedule(pdf_bytes):
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    weekday_names = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]
    result = []

    for page_no, page in enumerate(doc):
        words = sorted(page.get_text("words"), key=lambda item: (item[1], item[0]))
        header = next(
            (w for w in words if re.fullmatch(r"9Г", w[4], re.I)),
            None
        )
        if not header:
            continue

        header_y = header[1]
        page_text = page.get_text("text", sort=True)
        day = next((name for name in weekday_names if re.search(name, page_text, re.I)), None)
        if not day:
            day = weekday_names[page_no] if page_no < len(weekday_names) else None
        if not day:
            continue

        # The PDF is a timetable grid: each class occupies a fixed x-coordinate column.
        # The 9Г column starts near x=253 pt; lesson numbers are in the far-left column.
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

        # Merge text fragments sharing the same baseline (e.g. "Ф" + "из" -> "Физ").
        rows = []
        for word in lesson_words:
            y = word[1]
            if not rows or abs(rows[-1]["y"] - y) > 2.0:
                rows.append({"y": y, "words": []})
            rows[-1]["words"].append(word)

        lessons = []
        previous_number = -1
        for row in rows:
            row_words = sorted(row["words"], key=lambda w: w[0])
            subject_words, room = [], None
            for w in row_words:
                token = w[4].strip()
                if re.fullmatch(r"\d{3,4}[А-ЯA-Z]?", token):
                    room = token
                else:
                    subject_words.append(w)
            subject = ""
            previous_x1 = None
            for w in subject_words:
                token = w[4].strip()
                if subject and previous_x1 is not None and w[0] - previous_x1 > 4.0:
                    subject += " "
                subject += token
                previous_x1 = w[2]
            subject = re.sub(r"\s+", " ", subject).strip()
            if not subject or re.fullmatch(r"9Г", subject, re.I):
                continue

            nearest = min(number_words, key=lambda w: abs(w[1] - row["y"]), default=None)
            if nearest and abs(nearest[1] - row["y"]) <= 3.0:
                number = int(nearest[4])
            else:
                number = previous_number + 1
            previous_number = max(previous_number, number)

            lessons.append({
                "number": number,
                "start": None,
                "end": None,
                "subject": subject,
                "room": room
            })

        # Do not publish a partial/incorrect parse as a successful schedule.
        if len(lessons) < 2:
            raise RuntimeError(f"На странице {page_no + 1} не удалось извлечь уроки 9Г.")
        result.append({"weekday": day, "lessons": lessons})

    if len(result) < 5:
        raise RuntimeError(f"Из PDF извлечено только {len(result)} учебных дней вместо пяти.")
    return result


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    old = json.loads(OUT.read_text("utf-8")) if OUT.exists() else None
    try:
        pdf_url = find_pdf_url()
        print(f"Source PDF: {pdf_url}")
        pdf = download_pdf(pdf_url)
        schedule = parse_schedule(pdf)
        try:
            add_lesson_times(schedule, fetch_bell_times())
            print('Official bell times loaded from school website.')
        except Exception as bell_error:
            print(f'Bell times unavailable; publishing lesson subjects without times: {bell_error}', file=sys.stderr)
        now = datetime.now(MOSCOW)
        weekdays = ["Понедельник","Вторник","Среда","Четверг","Пятница","Суббота","Воскресенье"]
        by_day = {item["weekday"]: item["lessons"] for item in schedule}
        days = []
        for offset in range(1, 15):
            date = now.date() + timedelta(days=offset)
            name = weekdays[date.weekday()]
            if name in by_day:
                days.append({"date": date.isoformat(), "weekday": name, "isSchoolDay": bool(by_day[name]), "lessons": by_day[name]})
            if len(days) >= 7:
                break
        if not days:
            raise RuntimeError("Не удалось построить список ближайших учебных дней.")
        payload = {"class":"9Г","updatedAt":now.isoformat(),"source":SOURCE_DISPLAY,"days":days,"status":"ok","message":None}
        OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), "utf-8")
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
