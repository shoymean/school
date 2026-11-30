import io, json, os, re, sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
from urllib.parse import urljoin
import requests
import fitz
from bs4 import BeautifulSoup

OFFICIAL_PAGE = "https://xn--1274-63d3dhx2g.xn--p1ai/5-11-classes/the-timetable/"
SOURCE_DISPLAY = "https://12школа74.рф/5-11-classes/the-timetable/"
OUT = Path("docs/schedule.json")
MOSCOW = ZoneInfo("Europe/Moscow")
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; School12Schedule/1.0)"}

def find_pdf_url():
    r = requests.get(OFFICIAL_PAGE, headers=HEADERS, timeout=30)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    for frame in soup.find_all(["iframe", "embed"]):
        src = frame.get("src") or frame.get("data")
        if not src:
            continue
        src = urljoin(OFFICIAL_PAGE, src)
        m = re.search(r"/file/d/([A-Za-z0-9_-]+)", src) or re.search(r"[?&]id=([A-Za-z0-9_-]+)", src)
        if m and "drive.google.com" in src:
            return f"https://drive.google.com/uc?export=download&id={m.group(1)}"
    # Drive preview links may be embedded in page scripts/anchors.
    html = r.text
    m = re.search(r"drive\.google\.com/file/d/([A-Za-z0-9_-]+)", html)
    if m:
        return f"https://drive.google.com/uc?export=download&id={m.group(1)}"
    raise RuntimeError("На официальной странице не найден встроенный документ Google Drive.")

def download_pdf(url):
    r = requests.get(url, headers=HEADERS, timeout=60)
    r.raise_for_status()
    if not r.content.startswith(b"%PDF"):
        raise RuntimeError("Google Drive не вернул PDF-файл.")
    return r.content

def parse_schedule(pdf_bytes):
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    text = "\n".join(p.get_text("text") for p in doc)
    lines = [re.sub(r"\s+", " ", x).strip() for x in text.splitlines() if x.strip()]
    # Strict exact class marker; do not confuse 9В/9Д/etc.
    markers = [i for i, line in enumerate(lines) if re.search(r"(?<![А-Яа-яA-Za-z0-9])9\s*Г(?![А-Яа-яA-Za-z0-9])", line, re.I)]
    if not markers:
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
        m = row.match(line)
        if not m:
            continue
        day_in, num, t1, t2, subject, room = m.groups()
        day = week.get(day_in.lower()) if day_in else current
        if not day:
            continue
        days.setdefault(day, []).append({
            "number": int(num), "start": t1, "end": t2,
            "subject": subject.strip(), "room": room
        })
    result = []
    for day, lessons in days.items():
        lessons.sort(key=lambda x: x["number"])
        if lessons:
            result.append({"weekday": day, "lessons": lessons})
    if not result:
        raise RuntimeError("Заголовок 9Г найден, но табличные строки не распознаны. Парсер требует адаптации под фактическую верстку PDF.")
    return result

def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    old = json.loads(OUT.read_text("utf-8")) if OUT.exists() else None
    try:
        pdf_url = find_pdf_url()
        pdf = download_pdf(pdf_url)
        schedule = parse_schedule(pdf)
        now = datetime.now(MOSCOW)
        weekdays = ["Понедельник","Вторник","Среда","Четверг","Пятница","Суббота","Воскресенье"]
        by_day = {x["weekday"]: x["lessons"] for x in schedule}
        days = []
        # Next 14 calendar days, retaining empty weekdays only if explicitly represented as no-class
        for offset in range(1, 15):
            d = now.date() + timedelta(days=offset)
            name = weekdays[d.weekday()]
            if name in by_day:
                days.append({"date": d.isoformat(), "weekday": name, "isSchoolDay": bool(by_day[name]), "lessons": by_day[name]})
            if len(days) >= 7:
                break
        if not days:
            raise RuntimeError("Не удалось построить список ближайших учебных дней.")
        payload = {"class":"9Г","updatedAt":now.isoformat(),"source":SOURCE_DISPLAY,"days":days,"status":"ok","message":None}
        OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), "utf-8")
        print(f"OK: published 9Г; days={len(days)}; lessons={sum(len(x['lessons']) for x in days)}")
    except Exception as e:
        print(f"Update failed: {e}", file=sys.stderr)
        if old and old.get("status") == "ok":
            print("Keeping previous successful schedule.")
            return
        OUT.write_text(json.dumps({"class":"9Г","updatedAt":None,"source":SOURCE_DISPLAY,"days":[],"status":"unavailable","message":"Расписание временно недоступно или формат документа не распознан."}, ensure_ascii=False, indent=2), "utf-8")

if __name__ == "__main__":
    main()
