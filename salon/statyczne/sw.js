const WERSJA = "__WERSJA__";
const PAMIEC = `salon-statyczne-${WERSJA}`;
const PLIKI = ["salon.css", "htmx.min.js", "aplikacja.js"].map((p) => `/statyczne/${p}?v=${WERSJA}`);

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(PAMIEC).then((c) => c.addAll(PLIKI)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((klucze) => Promise.all(klucze.filter((k) => k !== PAMIEC).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin || !url.pathname.startsWith("/statyczne/")) return;
  e.respondWith(
    caches.match(e.request).then((z) => z || fetch(e.request).then((odp) => {
      const kopia = odp.clone();
      caches.open(PAMIEC).then((c) => c.put(e.request, kopia));
      return odp;
    }))
  );
});
