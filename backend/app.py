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


def parse_schedule(pdf_bytes):
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    text = "\n".join(page.get_text("text", sort=True) for page in doc)
    lines = [re.sub(r"\s+", " ", x).strip() for x in text.splitlines() if x.strip()]
    markers = [i for i, line in enumerate(lines) if re.search(r"(?<![А-Яа-яA-Za-z0-9])9\s*Г(?![А-Яа-яA-Za-z0-9])", line, re.I)]
    if not markers:
        print("DEBUG: PDF extracted text (first 20000 chars):\\n" + text[:20000], file=sys.stderr)
        print("DEBUG: PDF page count:", len(doc), file=sys.stderr)
        raise RuntimeError("В PDF не найден отдельный заголовок 9Г.")
    start = markers[0]
    end = len(lines)
    for i in range(start + 1, len(lines)):
        if re.search(r"(?<![А-Яа-яA-Za-z0-9])(?:9\s*[А-Я]|10\s*[А-Я]|11\s*[А-Я])(?![А-Яа-яA-Za-z0-9])", lines[i], re.I):
            if not re.search(r"(?<![А-Яа-яA-Za-z0-9])9\s*Г(?![А-Яа-яA-Za-z0-9])", lines[i], re.I):
                end = i
                break
    section = lines[start:end]
    week = {"понедельник":"Понедельник","вторник":"Вторник","среда":"Среда","четверг":"Четверг","пятница":"Пятница","суббота":"Суббота","воскресенье":"Воскресенье"}
    days, current = {}, None
    row = re.compile(r"^(?:(Понедельник|Вторник|Среда|Четверг|Пятница|Суббота|Воскресенье)\s+)?(\d{1,2})\s+(\d{1,2}:\d{2})\s*[-–—]\s*(\d{1,2}:\d{2})\s+(.+?)(?:\s+(\d{1,4}[А-ЯA-Z]?(?:/\d{1,4}[А-ЯA-Z]?)?))?$", re.I)
    for line in section:
        for k, v in week.items():
            if re.search(rf"\b{k}\b", line.lower()):
                current = v
        match = row.match(line)
        if not match:
            continue
        day_in, num, t1, t2, subject, room = match.groups()
        day = week.get(day_in.lower()) if day_in else current
        if day:
            days.setdefault(day, []).append({"number": int(num), "start": t1, "end": t2, "subject": subject.strip(), "room": room})
    result = []
    for day, lessons in days.items():
        lessons.sort(key=lambda item: item["number"])
        if lessons:
            result.append({"weekday": day, "lessons": lessons})
    if not result:
        print("DEBUG: coordinate-based PDF words by page:", file=sys.stderr)
        for page_no, page in enumerate(doc):
            words = page.get_text("words")
            grouped = {}
            for x0, y0, x1, y1, word, block, line_no, word_no in words:
                key = (block, line_no)
                grouped.setdefault(key, []).append((x0, word))
            print(f"PAGE {page_no + 1}:", file=sys.stderr)
            for items in grouped.values():
                items.sort(key=lambda item: item[0])
                line_text = " ".join(item[1] for item in items)
                if re.search(r"9А|9Б|9В|9Г|РАСПИСАНИЕ|Понедельник|Вторник|Среда|Четверг|Пятница", line_text, re.I):
                    print("  " + " | ".join(f"{x:.1f}:{w}" for x, w in items), file=sys.stderr)
        raise RuntimeError("Заголовок 9Г найден, но строки таблицы не распознаны.")


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    old = json.loads(OUT.read_text("utf-8")) if OUT.exists() else None
    try:
        pdf_url = find_pdf_url()
        print(f"Source PDF: {pdf_url}")
        pdf = download_pdf(pdf_url)
        schedule = parse_schedule(pdf)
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
