/* 비급여 동의서 태블릿 보관함 — 이 브라우저(같은 기기)에만 저장. 외부 서버 전송 0건.
 * IndexedDB 우선, 불가(사생활 보호 모드 등) 시 localStorage fallback.
 * window.IVCONSENT_STORE = { save(entry), list(), remove(id), clear(), newId(), backend() }
 */
(function (root) {
  'use strict';

  var DB_NAME = 'iv-care-consent-db';
  var STORE = 'consents';
  var LS_KEY = 'ivc.consentArchive';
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

  function lsRead() {
    try {
      var v = JSON.parse(localStorage.getItem(LS_KEY) || '[]');
      return Array.isArray(v) ? v : [];
    } catch (e) { return []; }
  }
  function lsWrite(arr) {
    try { localStorage.setItem(LS_KEY, JSON.stringify(arr)); return true; } catch (e) { return false; }
  }

  function save(entry) {
    return idbCall('readwrite', function (os) { return os.put(entry); })
      .then(function () { return { ok: true, backend: 'indexeddb' }; })
      .catch(function () {
        var arr = lsRead();
        var idx = -1;
        for (var i = 0; i < arr.length; i++) if (arr[i] && arr[i].id === entry.id) { idx = i; break; }
        if (idx > -1) arr[idx] = entry; else arr.push(entry);
        return { ok: lsWrite(arr), backend: 'localstorage' };
      });
  }

  function list() {
    return idbCall('readonly', function (os) { return os.getAll(); })
      .then(function (rows) { return (rows || []).filter(Boolean); })
      .catch(function () { return lsRead(); })
      .then(function (rows) {
        return rows.sort(function (a, b) { return (b.createdAt || 0) - (a.createdAt || 0); });
      });
  }

  function remove(id) {
    return idbCall('readwrite', function (os) { return os.delete(id); })
      .catch(function () { lsWrite(lsRead().filter(function (x) { return x && x.id !== id; })); })
      .then(function () { return { ok: true }; });
  }

  function clear() {
    return idbCall('readwrite', function (os) { return os.clear(); })
      .catch(function () { lsWrite([]); })
      .then(function () { return { ok: true }; });
  }

  function newId() {
    return 'c' + Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
  }

  root.IVCONSENT_STORE = {
    save: save, list: list, remove: remove, clear: clear, newId: newId,
    backend: function () { return hasIDB() ? 'indexeddb' : 'localstorage'; }
  };
})(typeof window !== 'undefined' ? window : globalThis);
