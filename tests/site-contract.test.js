const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");

const root = path.join(__dirname, "..");
const read = file => fs.readFileSync(path.join(root, file), "utf8");
const exists = file => fs.existsSync(path.join(root, file));

test("site entry point references its required app assets", () => {
  const html = read("docs/index.html");
  for (const fragment of [
    'let payload=null,selected=0,weekIndex=0,loadSequence=0,activeLoadController=null;',
    'const requestId=++loadSequence;',
    'signal:controller.signal',
    'requestId!==loadSequence',
    'const esc=s=>String(s??"-").replace(/[&<>"\']/g',
    '<html lang="ru">',
    '<link rel="manifest" href="./manifest.webmanifest">',
    'const API="./schedule.json";',
    'navigator.serviceWorker.register("./sw.js"',
    'id="week-prev"',
    'id="week-next"',
    'id="days"',
    'id="schedule"',
    'id="status"',
    'setInterval(()=>{if(!document.hidden)load()},5*60*1000)'
  ]) {
    assert.ok(html.includes(fragment), `Missing site contract: ${fragment}`);
  }

  for (const asset of [
    "docs/manifest.webmanifest",
    "docs/sw.js",
    "docs/icon.svg",
    "docs/hero.svg",
    "docs/preview.svg",
    "docs/schedule.json"
  ]) {
    assert.ok(exists(asset), `Required asset is missing: ${asset}`);
  }
});

test("web app manifest has a valid local start path and existing icons", () => {
  const manifest = JSON.parse(read("docs/manifest.webmanifest"));
  assert.equal(manifest.start_url, "./");
  assert.equal(manifest.scope, "./");
  assert.ok(Array.isArray(manifest.icons) && manifest.icons.length > 0);

  for (const icon of manifest.icons) {
    assert.ok(icon.src && !/^https?:/i.test(icon.src));
    assert.ok(exists(path.join("docs", icon.src)), `Missing manifest icon: ${icon.src}`);
  }
});

test("published schedule follows the frontend data contract", () => {
  const data = JSON.parse(read("docs/schedule.json"));
  assert.equal(data.class, "9Г");
  assert.ok(["ok", "stale", "unavailable"].includes(data.status));
  assert.ok(Array.isArray(data.days));

  if (data.status === "ok" || data.status === "stale") {
    assert.ok(Number.isFinite(Date.parse(data.updatedAt)), "A usable schedule needs updatedAt");
    assert.ok(data.days.length > 0, "A usable schedule needs at least one day");
  }

  for (const day of data.days) {
    assert.ok(day && typeof day === "object");
    assert.ok(day.date === null || /^\d{4}-\d{2}-\d{2}$/.test(day.date));
    assert.ok(Array.isArray(day.lessons));
    for (const lesson of day.lessons) {
      assert.ok(Number.isInteger(lesson.number) && lesson.number > 0);
      assert.ok(typeof lesson.subject === "string" && lesson.subject.trim().length > 0);
      for (const key of ["start", "end"]) {
        assert.ok(
          lesson[key] === null || lesson[key] === undefined || /^\d{2}:\d{2}$/.test(lesson[key]),
          `Invalid lesson ${key}: ${lesson[key]}`
        );
      }
      assert.ok(lesson.room === null || lesson.room === undefined || typeof lesson.room === "string");
    }
  }
});
