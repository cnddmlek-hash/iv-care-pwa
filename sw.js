/* 수액 AI 사전 상담 — Service Worker (offline-first app shell, v43)
 * v36~v43: HTML 은 스크립트를 ?v=43 버전 쿼리로 불러온다(ASSETS 도 같은 URL).
 *      같은 origin 의 .js / .html 은 네트워크 우선 + 실패 시 캐시 폴백 —
 *      온라인일 때는 항상 최신 HTML·JS 한 세트를 받고, 오프라인에서만 캐시를 쓴다. */
var CACHE = 'iv-care-v43';
var ASSETS = [
  './',
  './index.html',
  './admin.html',
  './care.html',
  './config.js?v=43',
  './core.js?v=43',
  './photos.js?v=43',
  './i18n.js?v=43',
  './qrcode-mini.js?v=43',
  './consent-doc.js?v=43',
  './consent-store.js?v=43',
  './x6-ble.js?v=43',
  './receipt58.js?v=43',
  './manifest.json',
  './icon.svg',
  './icon-192.png',
  './icon-512.png',
  './icon-maskable-512.png',
  './icon-180.png'
];

/* v36: 프리캐시는 HTTP 캐시를 건너뛰고(cache:'reload') 네트워크에서 새로 받는다.
 *   addAll 의 기본 캐시 모드는 GitHub Pages 의 Cache-Control: max-age=600 에 걸려
 *   방금 배포한 새 HTML 대신 옛 HTML 을 iv-care-v43 캐시에 넣을 수 있다(옛 HTML + 새 JS 캐시 불일치). */
self.addEventListener('install', function (e) {
  e.waitUntil(
    caches.open(CACHE).then(function (c) {
      return Promise.all(ASSETS.map(function (url) {
        return fetch(new Request(url, { cache: 'reload' })).then(function (res) {
          if (!res || !res.ok) throw new Error('precache failed: ' + url + ' (' + (res && res.status) + ')');
          return c.put(url, res);
        });
      }));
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

  /* 페이지 이동(navigate) — 네트워크 우선(HTTP 캐시 재검증 no-cache — 배포 즉시 새 HTML), 오프라인이면 캐시 */
  if (req.mode === 'navigate') {
    var key = url.origin + url.pathname;
    e.respondWith(
      fetch(req, { cache: 'no-cache' }).then(function (res) {
        if (res && res.ok) {
          var copy = res.clone();
          caches.open(CACHE).then(function (c) { c.put(key, copy); });
        }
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

  /* v36: 같은 origin 의 JS/HTML 은 네트워크 우선(+ HTTP 캐시 재검증 no-cache) —
   *   구버전 서비스워커가 ./i18n.js 등을 캐시 우선으로 내려주던 탓에
   *   새 index.html + 옛 i18n.js/core.js 가 섞여 번역 키가 raw 로 찍히고 버튼이 죽던 문제를 막는다.
   *   네트워크 실패(오프라인) 때만 캐시 폴백. config.js 도 여기 포함된다. */
  if (/\.(?:js|html)$/i.test(url.pathname)) {
    e.respondWith(
      fetch(req, { cache: 'no-cache' }).then(function (res) {
        if (res && res.ok) {
          var copy = res.clone();
          caches.open(CACHE).then(function (c) { c.put(req, copy); });
          return res;
        }
        return caches.match(req).then(function (hit) { return hit || res; });
      }).catch(function () {
        return caches.match(req).then(function (hit) {
          return hit || new Response('/* offline: not cached */', {
            status: 503,
            headers: { 'Content-Type': 'text/plain; charset=utf-8' }
          });
        });
      })
    );
    return;
  }

  /* 그 밖의 정적 자산(아이콘·manifest 등)은 캐시 우선 */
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
