const CACHE = "timetable-9g-v8";
const ASSETS = ["./", "./index.html", "./manifest.webmanifest", "./icon.svg", "./icon-180.png", "./icon-192.png", "./icon-512.png"];

self.addEventListener("install", event => {
  event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(ASSETS)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(
    keys.filter(key => key.startsWith("timetable-9g-") && key !== CACHE).map(key => caches.delete(key))
  )).then(() => self.clients.claim()));
});

self.addEventListener("fetch", event => {
  const request = event.request;
  const url = new URL(request.url);
  if (request.method !== "GET" || url.origin !== self.location.origin) return;

  // Расписание: сеть, при ошибке последняя сохранённая копия (ключ без ?v=...).
  if (url.pathname.endsWith("/schedule.json")) {
    event.respondWith((async () => {
      const cache = await caches.open(CACHE);
      const key = url.origin + url.pathname;
      try {
        const response = await fetch(request, { cache: "no-store" });
        if (response.ok) {
          await cache.put(key, response.clone());
          return response;
        }
      } catch {}
      return (await cache.match(key)) || new Response(
        JSON.stringify({ class: "9Г", status: "unavailable", days: [], message: "Нет подключения к интернету." }),
        { headers: { "Content-Type": "application/json; charset=utf-8" } }
      );
    })());
    return;
  }

  // Остальное: сеть, при ошибке кэш; для переходов по страницам запасной вариант index.html.
  event.respondWith((async () => {
    try {
      const response = await fetch(request);
      if (response.ok) {
        const cache = await caches.open(CACHE);
        await cache.put(request, response.clone());
      }
      return response;
    } catch {
      return (await caches.match(request))
        || (request.mode === "navigate" && await caches.match("./index.html"))
        || Response.error();
    }
  })());
});
