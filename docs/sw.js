const CACHE = "school12-9g-v4";
const ASSETS = ["./", "./index.html", "./manifest.webmanifest", "./icon.svg", "./schedule.json"];
const SCHEDULE_URL = new URL("./schedule.json", self.registration.scope).href;

self.addEventListener("install", event => {
  event.waitUntil(
    caches.open(CACHE)
      .then(cache => cache.addAll(ASSETS))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(
        keys.filter(key => key.startsWith("school12-9g-") && key !== CACHE)
          .map(key => caches.delete(key))
      ))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", event => {
  const request = event.request;
  const url = new URL(request.url);
  if (request.method !== "GET" || url.origin !== self.location.origin) return;

  if (url.pathname.endsWith("/schedule.json")) {
    event.respondWith((async () => {
      try {
        const response = await fetch(request, { cache: "no-store" });
        if (response.ok) {
          const cache = await caches.open(CACHE);
          await cache.put(SCHEDULE_URL, response.clone());
        }
        return response;
      } catch {
        const cached = await caches.match(SCHEDULE_URL);
        return cached || new Response(
          JSON.stringify({ class: "9Г", status: "unavailable", days: [], message: "Нет подключения к интернету." }),
          { headers: { "Content-Type": "application/json; charset=utf-8" } }
        );
      }
    })());
    return;
  }

  event.respondWith((async () => {
    try {
      const response = await fetch(request);
      if (response.ok) {
        const cache = await caches.open(CACHE);
        await cache.put(request, response.clone());
      }
      return response;
    } catch {
      const cached = await caches.match(request);
      if (cached) return cached;
      if (request.mode === "navigate") {
        return (await caches.match(new URL("./index.html", self.registration.scope).href))
          || Response.error();
      }
      return Response.error();
    }
  })());
});
