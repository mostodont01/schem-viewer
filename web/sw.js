// Network first, the last seen copy when offline
const C = 'schematics-1';
self.addEventListener('install', e => e.waitUntil(caches.open(C).then(c => c.addAll(['./', 'app.js', 'style.css', 'vendor/three.module.js', 'vendor/three.core.js', 'vendor/OrbitControls.js', 'manifest.json'])).then(() => skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(clients.claim()));
self.addEventListener('fetch', e => { if (e.request.method !== 'GET') return; const key = e.request.url.split('?')[0];
  e.respondWith(fetch(e.request).then(r => { if (r.ok) { const copy = r.clone(); e.waitUntil(caches.open(C).then(c => c.put(key, copy))) } return r }).catch(() => caches.match(key).then(r => r || Response.error()))) });
