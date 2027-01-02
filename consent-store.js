/* 비급여 동의서 태블릿 보관함 — 이 브라우저(같은 기기)에만 저장. 외부 서버 전송 0건.
 * IndexedDB 우선, 불가(사생활 보호 모드 등) 시 localStorage fallback.
 * v41: save() 는 기록한 뒤 같은 저장소에서 그 항목을 다시 읽어(되읽기) 확인된 경우에만
 *      { ok: true, verified: true } 를 돌려준다. 되읽기 실패·예외·시간 초과·용량 초과면 ok:false.
 *      list() 는 IndexedDB 와 localStorage 에 남은 항목을 합쳐(중복 id 는 IndexedDB 우선) 돌려준다.
 * window.IVCONSENT_STORE = { save(entry), list(), remove(id), clear(), newId(), backend() }
 */
(function (root) {
  'use strict';

  var DB_NAME = 'iv-care-consent-db';
  var STORE = 'consents';
  var LS_KEY = 'ivc.consentArchive';
  var SAVE_TIMEOUT_MS = 4000;   /* IndexedDB 열기·쓰기가 응답 없이 멈춘 경우 대비 */
  var dbPromise = null;

  function hasIDB() {
    try { return typeof indexedDB !== 'undefined' && !!indexedDB; } catch (e) { return false; }
  }
  function openDb() {
    if (dbPromise) return dbPromise;
    dbPromise = new Promise(function (resolve, reject) {
      var req;
      try { req = indexedDB.open(DB_NAME, 1); } catch (e) { reject(e); return; }
      req.onupgradeneeded = function () {
        var db = req.result;
        if (!db.objectStoreNames.contains(STORE)) db.createObjectStore(STORE, { keyPath: 'id' });
      };
      req.onsuccess = function () { resolve(req.result); };
      req.onerror = function () { reject(req.error || new Error('idb_open_failed')); };
      req.onblocked = function () { reject(new Error('idb_blocked')); };
    }).catch(function (e) { dbPromise = null; throw e; });
    return dbPromise;
  }
  function idbCall(mode, fn) {
    return openDb().then(function (db) {
      return new Promise(function (resolve, reject) {
        var tx, os, req;
        try {
          tx = db.transaction(STORE, mode);
          os = tx.objectStore(STORE);
          req = fn(os);
        } catch (e) { reject(e); return; }
        tx.oncomplete = function () { resolve(req ? req.result : undefined); };
        tx.onerror = function () { reject(tx.error || new Error('tx_error')); };
        tx.onabort = function () { reject(tx.error || new Error('tx_abort')); };
        if (req) req.onerror = function () { reject(req.error || new Error('req_error')); };
      });
    });
  }
  function withTimeout(promise, ms, code) {
    return new Promise(function (resolve, reject) {
      var settled = false;
      var timer = setTimeout(function () {
        if (settled) return;
        settled = true;
        reject(new Error(code || 'timeout'));
      }, ms);
      promise.then(function (v) {
        if (settled) return;
        settled = true; clearTimeout(timer); resolve(v);
      }, function (e) {
        if (settled) return;
        settled = true; clearTimeout(timer); reject(e);
      });
    });
  }

  function lsRead() {
    try {
      var v = JSON.parse(localStorage.getItem(LS_KEY) || '[]');
      return Array.isArray(v) ? v : [];
    } catch (e) { return []; }
  }
  function lsWrite(arr) {
    try { localStorage.setItem(LS_KEY, JSON.stringify(arr)); return true; } catch (e) { return false; }
  }
  function sameRecord(got, entry) {
    /* 기록한 항목이 그대로 있는지 — id·생성시각·성명·서명 유무까지 확인 */
    return !!(got && got.id === entry.id && got.createdAt === entry.createdAt &&
      got.patientName === entry.patientName && (got.signatureDataUrl || '') === (entry.signatureDataUrl || ''));
  }
  function lsFind(id) {
    var arr = lsRead();
    for (var i = 0; i < arr.length; i++) if (arr[i] && arr[i].id === id) return arr[i];
    return null;
  }

  /* IndexedDB: put 완료(oncomplete) 뒤 새 읽기 트랜잭션으로 되읽어 확인 */
  function idbSaveVerified(entry) {
    return idbCall('readwrite', function (os) { return os.put(entry); })
      .then(function () { return idbCall('readonly', function (os) { return os.get(entry.id); }); })
      .then(function (got) { return sameRecord(got, entry); });
  }
  /* localStorage fallback: setItem 뒤 다시 읽어 확인 */
  function lsSaveVerified(entry) {
    var arr = lsRead();
    var idx = -1;
    for (var i = 0; i < arr.length; i++) if (arr[i] && arr[i].id === entry.id) { idx = i; break; }
    if (idx > -1) arr[idx] = entry; else arr.push(entry);
    if (!lsWrite(arr)) return false;
    return sameRecord(lsFind(entry.id), entry);
  }

  function save(entry) {
    if (!entry || !entry.id) return Promise.resolve({ ok: false, verified: false, backend: 'none' });
    return withTimeout(idbSaveVerified(entry), SAVE_TIMEOUT_MS, 'idb_timeout')
      .then(function (verified) {
        if (!verified) throw new Error('idb_unverified');
        return { ok: true, verified: true, backend: 'indexeddb' };
      })
      .catch(function () {
        var okLs = false;
        try { okLs = lsSaveVerified(entry); } catch (e) { okLs = false; }
        return { ok: okLs, verified: okLs, backend: 'localstorage' };
      });
  }

  function mergeRows(idbRows, lsRows) {
    var seen = {}, out = [];
    (idbRows || []).forEach(function (r) {
      if (r && r.id && !seen[r.id]) { seen[r.id] = 1; out.push(r); }
    });
    (lsRows || []).forEach(function (r) {
      if (r && r.id && !seen[r.id]) { seen[r.id] = 1; out.push(r); }
    });
    return out;
  }

  function list() {
    return idbCall('readonly', function (os) { return os.getAll(); })
      .then(function (rows) { return mergeRows((rows || []).filter(Boolean), lsRead()); })
      .catch(function () { return lsRead().filter(Boolean); })
      .then(function (rows) {
        return rows.sort(function (a, b) { return (b.createdAt || 0) - (a.createdAt || 0); });
      });
  }

  function remove(id) {
    return idbCall('readwrite', function (os) { return os.delete(id); })
      .catch(function () { return undefined; })
      .then(function () {
        /* 어느 저장소에 남아 있어도 지운다 */
        var arr = lsRead();
        if (arr.some(function (x) { return x && x.id === id; })) lsWrite(arr.filter(function (x) { return x && x.id !== id; }));
        return { ok: true };
      });
  }

  function clear() {
    return idbCall('readwrite', function (os) { return os.clear(); })
      .catch(function () { return undefined; })
      .then(function () { lsWrite([]); return { ok: true }; });
  }

  function newId() {
    return 'c' + Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
  }

  root.IVCONSENT_STORE = {
    save: save, list: list, remove: remove, clear: clear, newId: newId,
    backend: function () { return hasIDB() ? 'indexeddb' : 'localstorage'; }
  };
})(typeof window !== 'undefined' ? window : globalThis);
