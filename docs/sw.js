const CACHE = "timetable-9g-v31";
const GOOD_CACHE = "timetable-9g-last-good-v1";
const ASSETS = ["./", "./index.html", "./manifest.webmanifest", "./icon.svg", "./hero.svg", "./preview.svg"];
const SCHEDULE_URL = new URL("./schedule.json", self.registration.scope).href;
const MAX_AGE_MS = 7 * 24 * 60 * 60 * 1000;
const MAX_FUTURE_SKEW_MS = 5 * 60 * 1000;

function hasScheduleShape(data) {
  return !!data && typeof data === "object" && Array.isArray(data.days) &&
    data.days.length > 0 && data.days.every(day => day && Array.isArray(day.lessons) &&
      day.lessons.every(lesson => lesson && Number.isInteger(Number(lesson.number)) &&
        typeof lesson.subject === "string"));
}

function isFreshTimestamp(value) {
  const updated = Date.parse(value || "");
  const age = Date.now() - updated;
  return Number.isFinite(updated) && age >= -MAX_FUTURE_SKEW_MS && age <= MAX_AGE_MS;
}

self.addEventListener("install", event => {
  event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(ASSETS)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", event => {
  event.waitUntil((async () => {
    // Переносим ранее сохранённое успешное расписание из v10 до очистки старого кэша.
    try {
      const legacy = await caches.open("timetable-9g-v10");
      const saved = await legacy.match(SCHEDULE_URL);
      if (saved) {
        const data = await saved.clone().json();
        const updated = Date.parse(data.updatedAt || "");
        if (data.status === "ok" && hasScheduleShape(data) && isFreshTimestamp(data.updatedAt)) {
          const good = await caches.open(GOOD_CACHE);
          await good.put(SCHEDULE_URL, saved);
        }
      }
    } catch {}
    const keys = await caches.keys();
    await Promise.all(keys.filter(key => key.startsWith("timetable-9g-v") && key !== CACHE)
      .map(key => caches.delete(key)));
    await self.clients.claim();
  })());
});
function responseFromData(data, source) {
  return new Response(JSON.stringify(data), {status: 200, headers: {
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store",
    "X-Schedule-Source": source
  }});
}
async function lastGoodResponse(source, message) {
  const cache = await caches.open(GOOD_CACHE);
  const saved = await cache.match(SCHEDULE_URL);
  if (!saved) return null;
  try {
    const data = await saved.clone().json();
    if (data.status !== "ok" || !hasScheduleShape(data) || !isFreshTimestamp(data.updatedAt)) {
      await cache.delete(SCHEDULE_URL);
      return null;
    }
    data.status = "stale";
    data.message = message;
    data.warnings = [...(Array.isArray(data.warnings) ? data.warnings : []), message];
    return responseFromData(data, source);
  } catch {
    await cache.delete(SCHEDULE_URL);
    return null;
  }
}
self.addEventListener("fetch", event => {
  const request = event.request, url = new URL(request.url);
  if (request.method !== "GET" || url.origin !== self.location.origin) return;
  if (url.pathname.endsWith("/schedule.json")) {
    event.respondWith((async () => {
      const goodCache = await caches.open(GOOD_CACHE);
      try {
        const response = await fetch(request, {cache: "no-store"});
        if (response.ok) {
          let data;
          try { data = await response.clone().json(); } catch { data = null; }
          if (data && data.status === "ok" && hasScheduleShape(data) && isFreshTimestamp(data.updatedAt)) {
            await goodCache.put(SCHEDULE_URL, response.clone());
            return response;
          }
          if (data && data.status === "stale" && hasScheduleShape(data) && isFreshTimestamp(data.updatedAt)) return response;
          const fallback = await lastGoodResponse("last-good-cache", "Обновление не удалось. Показана последняя успешная копия.");
          return fallback || response;
        }
      } catch {}
      const fallback = await lastGoodResponse("offline-cache", "Нет подключения к интернету. Показаны сохранённые данные.");
      return fallback || responseFromData({
        class: "9Г", updatedAt: null, days: [], status: "unavailable",
        message: "Расписание недоступно: нет подключения и сохранённой копии за последние 7 дней."
      }, "unavailable");
    })());
    return;
  }
  event.respondWith((async () => {
    try {
      const response = await fetch(request, {cache: "no-store"});
      if (response.ok) {
        const cache = await caches.open(CACHE);
        await cache.put(request, response.clone());
      }
      return response;
    } catch {
      return (await caches.match(request)) ||
        (request.mode === "navigate" && await caches.match("./index.html")) ||
        Response.error();
    }
  })());
});
