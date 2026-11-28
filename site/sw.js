/* Offline support: the dictionary keeps working without a connection after the first visit.
   Stale-while-revalidate: show what is cached at once, refresh it in the background. */
const PREFIX = "finbiodic:" + self.registration.scope + ":";   // one cache family per site (several sites can share an origin)
const CACHE = PREFIX + "__BUILD__";
const SHELL = ["./", "index.html", "app.js", "style.css", "logo.png", "favicon.png",
  "fonts/source-sans-3-latin-400.woff2", "fonts/source-sans-3-latin-600.woff2", "fonts/source-sans-3-latin-700.woff2",
  "downloads/dictionary.json"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k.startsWith(PREFIX) && k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET" || new URL(req.url).origin !== location.origin) return;
  e.respondWith(caches.open(CACHE).then(async cache => {
    const cached = await cache.match(req, { ignoreSearch: true });
    const network = fetch(req).then(res => { if (res.status === 200) cache.put(req, res.clone()); return res; }).catch(() => cached);
    e.waitUntil(network.catch(() => {}));      // let the background refresh finish
    return cached || network;
  }));
});
