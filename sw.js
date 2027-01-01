/* 수액 AI 사전 상담 — Service Worker (offline-first app shell, v35) */
var CACHE = 'iv-care-v35';
var ASSETS = [
  './',
  './index.html',
  './admin.html',
  './care.html',
  './config.js',
  './core.js',
  './photos.js',
  './i18n.js',
  './qrcode-mini.js',
  './consent-doc.js',
  './consent-store.js',
  './x6-ble.js',
  './manifest.json',
  './icon.svg',
  './icon-192.png',
  './icon-512.png',
  './icon-maskable-512.png',
  './icon-180.png'
];

self.addEventListener('install', function (e) {
  e.waitUntil(
    caches.open(CACHE).then(function (c) {
      return c.addAll(ASSETS);
    }).then(function () {
      return self.skipWaiting();
    })
  );
});

self.addEventListener('activate', function (e) {
  e.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.map(function (k) {
        if (k.indexOf('iv-care-')===0 && k !== CACHE) return caches.delete(k);
        return null;
      }));
    }).then(function () {
      return self.clients.claim();
    })
  );
});

self.addEventListener('fetch', function (e) {
  var req = e.request;
  if (req.method !== 'GET') return;
  var url;
  try { url = new URL(req.url); } catch (err) { return; }
  /* 외부 도메인(script.google.com 등 Apps Script 동기화, Gemini API)은 캐시하지 않고 네트워크로 통과 */
  if (url.origin !== self.location.origin) return;

  if(url.pathname===new URL('manifest.json',self.registration.scope).pathname && url.searchParams.has('clinic')){
    var id=url.searchParams.get('clinic');
    if(!/^[a-z0-9][a-z0-9_-]{0,31}$/.test(id)||id==='all'){e.respondWith(new Response('',{status:400}));return;}
    e.respondWith(caches.open(CACHE).then(function(cache){return cache.match('./manifest.json');}).then(function(res){
      return res ? res.json() : fetch('./manifest.json').then(function(r){return r.json();});
    }).then(function(m){
      m.id=m.start_url='./?clinic='+id;
      if(id!=='default')m.name=m.short_name='수액상담 · '+id;
      return new Response(JSON.stringify(m),{headers:{'Content-Type':'application/manifest+json','Cache-Control':'no-store'}});
    }));
    return;
  }
  if (req.mode === 'navigate') {
    var key = url.origin + url.pathname;
    e.respondWith(
      fetch(req).then(function (res) {
        var copy = res.clone();
        caches.open(CACHE).then(function (c) { c.put(key, copy); });
        return res;
      }).catch(function () {
        return caches.match(key, { ignoreSearch: true }).then(function (hit) {
          if (hit) return hit;
          return caches.match('./index.html').then(function (h) {
            return h || caches.match('./');
          });
        });
      })
    );
    return;
  }

  /* config.js 는 syncUrl(Apps Script 주소)이 바뀔 수 있으니 네트워크 우선 — 오프라인이면 캐시 */
  if (/\/config\.js$/.test(url.pathname)) {
    e.respondWith(
      fetch(req).then(function (res) {
        if (res && res.status === 200) {
          var copy = res.clone();
          caches.open(CACHE).then(function (c) { c.put(req, copy); });
        }
        return res;
      }).catch(function () {
        return caches.match(req);
      })
    );
    return;
  }

  e.respondWith(
    caches.match(req).then(function (hit) {
      if (hit) return hit;
      return fetch(req).then(function (res) {
        if (res && res.status === 200 && res.type === 'basic') {
          var copy = res.clone();
          caches.open(CACHE).then(function (c) { c.put(req, copy); });
        }
        return res;
      });
    })
  );
});
