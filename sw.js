/* Sketch Pads offline cache. Only used when the app is served from a website (like GitHub Pages);
   a downloaded index.html opened as a file works offline without it.
   The page is fetched fresh when online, so updates show up, and comes from this cache when offline. */
const CACHE = 'sketch-pads-1.4.1';
const FILES = ['./', './index.html', './manifest.webmanifest', './icons/apple-touch-icon.png', './icons/icon-192.png',
  './icons/icon-512.png', './icons/icon-maskable-512.png', './examples/dirty-circle-reviewed.json'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const r = e.request, url = new URL(r.url);
  if (r.method !== 'GET' || url.origin !== location.origin) return;
  e.respondWith(
    fetch(r).then(res => {                                   // online: use the network and refresh the copy
      if (res.ok) { const copy = res.clone(); caches.open(CACHE).then(c => c.put(r, copy)); }
      return res;
    }).catch(() => caches.match(r, { ignoreSearch: true })   // offline: the saved copy
      .then(m => m || (r.mode === 'navigate' ? caches.match('./index.html') : Response.error())))
  );
});
