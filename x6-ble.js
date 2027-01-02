/* 수액 AI 사전 상담 — X6 / X6h 미니 BLE 감열 프린터 직접 출력 (Web Bluetooth) · v35
 * v43: 앱을 새로 연 뒤에도 페어링 창 없이 다시 연결 — localStorage 에 기억한 마지막 X6 기기 id/이름 + navigator.bluetooth.getDevices()
 *      로 이전에 허용된 기기에 조용히 재연결(4초 타임아웃)을 먼저 시도하고, 실패·미지원이면 기존처럼 requestDevice() 창으로 폴백.
 *
 * 대상: X6 · X6h · AF30/AE30 계열 58mm(384도트) BLE 감열 프린터 (FCC 2A5WI-X6, Tiny Print 계열)
 * 방식: 안드로이드 크롬 · PC/맥 크롬의 navigator.bluetooth 로 GATT 직접 연결
 *   - 서비스: 0000ae30-…  →  없으면 0000af30-…
 *   - 쓰기:   0000ae01-…  (writeWithoutResponse 우선 · 없으면 writeValue)
 *   - 알림:   0000ae02-…  (구독 시도 · 없거나 실패해도 계속 진행)
 *   - 패킷:   51 78 <cmd> 00 <len_lo> <len_hi> <payload…> <crc8(payload)> FF   (CRC-8 poly 0x07 · init 0)
 *   - 시작:   0xA4 품질 0x35 → 0xAF 열 에너지(진하기) → 0xBD 공급 속도 0x19 → 0xBE 인쇄 모드 0x00(이미지)
 *             → 0xA6 lattice start (AA 55 17 38 44 5F 5F 5F 44 38 2C)
 *   - 이미지: 첫 줄은 전체 흰 줄(48×0x00) 1줄 → 384px 1비트 캔버스를 행마다 48바이트
 *             (LSB = 가장 왼쪽 도트 · 1 = 검정) 0xA2 raw single scanline 패킷으로 전송
 *   - 끝:     0xA1 종이 공급 100px → 0xA6 lattice end (AA 55 17 00 00 00 00 00 00 00 17 · 11바이트)
 *   - 흐름 제어: AE02 알림 51 78 AE 01 01 00 10 70 FF(버퍼 참) → 51 78 AE 01 01 00 00 00 FF(준비) 올 때까지 pause
 *
 * 근거(공개 역공학 자료 — 2026-12 기준):
 *   · theMsfx/ppX6Tool  printX6.py  : 같은 프레임·CRC · 0xA4 0x33 · --energy 1..10 → energy×4000(기본 3=12000)
 *                                     · 0xBD 0x20 · 0xBE 이미지 0x00/텍스트 0x01 · 0xA6 시작 상수(AA 55 17 38 44 5F 5F 5F 44 38 2C) · 0xA1 공급
 *   · bitbank2/Thermal_Printer.cpp  : 0xA6 lattice start(0x0B) · lattice end 0x0B = AA 55 17 00 00 00 00 00 00 00 17 + CRC 0x11
 *   · parzivail "Documenting the X6h Mini BLE Thermal Printer": 0xA4 0x35 = Quality 5(최고) ·
 *                                     0xBE 0x00 Image / 0x01 Text · 첫 줄은 전부 0x00 이어야 아티팩트 없음
 *   · cicloid/printable docs/PROTOCOL.md §11 (X6/X6h): 48바이트 스캔라인 LSB-first · 0xAE 0x10=버퍼 참 / 0x00=준비
 *                                     · 0xA2 는 행당 프레임 하나 · 0xAF 에너지 LE u16
 */
(function (root) {
  'use strict';

  var SVC_AE30 = '0000ae30-0000-1000-8000-00805f9b34fb';
  var SVC_AF30 = '0000af30-0000-1000-8000-00805f9b34fb';
  var SVC_FF00 = '0000ff00-0000-1000-8000-00805f9b34fb';
  var CH_WRITE = '0000ae01-0000-1000-8000-00805f9b34fb';
  var CH_NOTIFY = '0000ae02-0000-1000-8000-00805f9b34fb';

  var WIDTH = 384;                 /* 58mm 감열지 실인쇄폭 48mm × 203dpi ≈ 384도트 */
  var ROW_BYTES = WIDTH / 8;       /* 48바이트 */

  var CMD_FEED = 0xA1, CMD_RASTER = 0xA2, CMD_QUALITY = 0xA4, CMD_LATTICE = 0xA6,
      CMD_STATUS = 0xAE, CMD_ENERGY = 0xAF, CMD_SPEED = 0xBD, CMD_MODE = 0xBE;

  var QUALITY_BEST = 0x35;   /* 0xA4 — parzivail: 0x35 = Quality 5 (best) */
  var SPEED = 0x19;          /* 0xBD — 공급 속도(작을수록 빠름) */
  var MODE_IMAGE = 0x00;     /* 0xBE — 0x00 이미지 · 0x01 텍스트 */
  var FEED_PIXELS = 100;     /* 0xA1 — 출력 뒤 찢기 편한 여백(픽셀) */
  var ROW_DELAY_MS = 6;      /* 행 간 미세 대기 — 프린터 버퍼가 넘치면 AE02 흐름 제어가 먼저 멈춘다 */
  var FLOW_TIMEOUT_MS = 5000;
  var SETTLE_MS = 450;      /* 종료 프레임 뒤 버퍼 배출 잠깐 대기 (연결은 유지) */

  function bytesFrom(arr){ return new Uint8Array(arr); }
  var LATTICE_START = bytesFrom([0xAA, 0x55, 0x17, 0x38, 0x44, 0x5F, 0x5F, 0x5F, 0x44, 0x38, 0x2C]);
  /* lattice end — bitbank2/Thermal_Printer.cpp 상수와 같은 11바이트(0x0B) · CRC 0x11 */
  var LATTICE_END = bytesFrom([0xAA, 0x55, 0x17, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x17]);

  /* 진하기 3단계 — 0xAF 열 에너지(LE u16)
   * ppX6Tool: --energy 1..10 → energy×4000, 기본 3 = 12000 (0x2EE0)  ← X6 실사용 기본값
   *   연하게 = 2(8000) · 보통 = 3(12000 · 브리프의 0xC0 0x30≈0x30C0 과 같은 대역) · 진하게 = 5(20000)
   * cicloid/printable(kitty-printer) 프리셋 12000 / 24000 / 48000 도 같은 축의 값이다. */
  var DENSITY = {
    light:  { energy: 8000,  key: 'x6Light' },
    normal: { energy: 12000, key: 'x6Normal' },
    dark:   { energy: 20000, key: 'x6Dark' }
  };
  var DENSITY_ORDER = ['light', 'normal', 'dark'];

  /* ---------------- 작은 도우미 ---------------- */
  function sleep(ms){ return new Promise(function (res){ setTimeout(res, ms); }); }
  function pad2(n){ return (n < 10 ? '0' : '') + n; }
  function nowHms(){
    var d = new Date();
    return pad2(d.getHours()) + ':' + pad2(d.getMinutes()) + ':' + pad2(d.getSeconds());
  }
  function toHex(u8){
    var s = [];
    for (var i = 0; i < u8.length; i++) s.push(('0' + (u8[i] & 0xFF).toString(16)).slice(-2));
    return s.join(' ');
  }
  function errName(e){ return (e && e.name) ? e.name : 'Error'; }
  function errDetail(e){
    if (!e) return '';
    var m = e.message ? String(e.message) : '';
    return errName(e) + (m ? ': ' + m : '');
  }
  function xerr(code, detail){
    var e = new Error(detail || code || 'x6 error');
    e.code = code || 'unknown';
    e.detail = detail || '';
    return e;
  }
  function lsGet(k){ try { return root.localStorage.getItem(k); } catch (e) { return null; } }
  function lsSet(k, v){ try { root.localStorage.setItem(k, v); } catch (e) {} }

  /* ---------------- 프로토콜: CRC-8 · 프레임 · 1비트 행 인코딩 ---------------- */

  /* CRC-8 (poly 0x07 · init 0 · 반사 없음 · XOR out 없음) — payload 바이트에만 계산 */
  function crc8(bytes){
    var c = 0;
    for (var i = 0; i < bytes.length; i++){
      c ^= (bytes[i] & 0xFF);
      for (var k = 0; k < 8; k++){
        c = (c & 0x80) ? (((c << 1) ^ 0x07) & 0xFF) : ((c << 1) & 0xFF);
      }
    }
    return c & 0xFF;
  }

  /* 51 78 <cmd> 00 <len_lo> <len_hi> <payload…> <crc8(payload)> FF */
  function frame(cmd, payload){
    var data = payload || [];
    var n = data.length;
    var out = new Uint8Array(6 + n + 2);
    out[0] = 0x51; out[1] = 0x78; out[2] = cmd & 0xFF; out[3] = 0x00;
    out[4] = n & 0xFF; out[5] = (n >> 8) & 0xFF;
    for (var i = 0; i < n; i++) out[6 + i] = data[i] & 0xFF;
    out[6 + n] = crc8(data);
    out[7 + n] = 0xFF;
    return out;
  }

  /* 384px 흑백 캔버스 → 행마다 48바이트. LSB = 가장 왼쪽 도트 · 1 = 검은색 (X6 0xA2 스캔라인)
   * 입력은 thermal58Canvas() 가 만든 순흑(0)/순백(255) 캔버스. 회색이 와도 휘도 128 기준으로 깎는다. */
  function encodeCanvas(cv){
    var w = cv.width, h = cv.height;
    var cols = Math.min(w, WIDTH);
    var data = cv.getContext('2d').getImageData(0, 0, w, h).data;
    var rows = new Array(h);
    for (var y = 0; y < h; y++){
      var row = new Uint8Array(ROW_BYTES);
      var base = y * w * 4;
      for (var x = 0; x < cols; x++){
        var i = base + x * 4;
        var lum = data[i] * 0.299 + data[i + 1] * 0.587 + data[i + 2] * 0.114;
        if (data[i + 3] >= 128 && lum < 128) row[x >> 3] |= (1 << (x & 7));
      }
      rows[y] = row;
    }
    return rows;
  }

  /* ---------------- 상태 ---------------- */
  var state = {
    status: 'idle',      /* idle · connecting · printing · done · error · disconnected */
    progress: 0,
    errorCode: '',
    errorDetail: '',
    deviceName: '',
    connected: false,
    busy: false,
    density: 'normal',
    log: []
  };
  var LOG_CAP = 90;
  var listeners = [];

  (function initPrefs(){
    var d = lsGet('ivc.x6.density');
    state.density = DENSITY[d] ? d : 'normal';
  })();

  function getState(){
    return {
      supported: supported(),
      status: state.status, progress: state.progress,
      errorCode: state.errorCode, errorDetail: state.errorDetail,
      deviceName: state.deviceName, connected: state.connected, busy: state.busy,
      density: state.density, log: state.log.slice()
    };
  }
  function onChange(fn){
    if (typeof fn !== 'function') return function () {};
    listeners.push(fn);
    return function (){ var i = listeners.indexOf(fn); if (i >= 0) listeners.splice(i, 1); };
  }
  function emit(){
    for (var i = 0; i < listeners.length; i++){ try { listeners[i](getState()); } catch (e) {} }
  }
  function log(msg){
    state.log.push(nowHms() + ' ' + msg);
    if (state.log.length > LOG_CAP) state.log.splice(0, state.log.length - LOG_CAP);
  }
  var loggedOnce = {};
  function logOnce(key, msg){ if (loggedOnce[key]) return; loggedOnce[key] = true; log(msg); }

  function supported(){
    return (typeof navigator !== 'undefined') && !!navigator.bluetooth &&
      (typeof navigator.bluetooth.requestDevice === 'function');
  }

  function mapErr(e){
    var n = errName(e);
    if (n === 'NotFoundError') return 'cancelled';           /* 기기 선택 창을 닫음 */
    if (n === 'InvalidStateError') return 'bluetooth_off';   /* 어댑터 꺼짐 */
    if (n === 'NotAllowedError') return 'permission';
    if (n === 'SecurityError'){
      var act = (typeof navigator !== 'undefined' && navigator.userActivation) ? navigator.userActivation.isActive : true;
      return act === false ? 'gesture' : 'permission';
    }
    if (n === 'NotSupportedError') return 'unsupported';
    if (n === 'NetworkError') return 'connect_failed';
    return 'unknown';
  }

  /* ---------------- GATT 연결 ---------------- */
  var conn = {
    device: null, svc: null, svcUuid: '',
    writeChar: null, writeUuid: '', notifyChar: null, subscribed: false, noResp: false,
    manualAt: 0
  };
  /* BLE 한 번에 보내는 최대 바이트 — 100 기본, 실패 시 20 폴백(기억) */
  var chunkSize = (function (){ var c = parseInt(lsGet('ivc.x6.chunk'), 10); return (c === 20) ? 20 : 100; })();
  var flow = { paused: false, waiters: [], timeouts: 0, pauses: 0 };

  function gattLinked(){ return !!(conn.device && conn.device.gatt && conn.device.gatt.connected); }

  async function writeBytes(bytes){
    var off = 0;
    while (off < bytes.length){
      var n = Math.min(chunkSize, bytes.length - off);
      var part = bytes.subarray(off, off + n);
      try {
        if (conn.noResp) await conn.writeChar.writeValueWithoutResponse(part);
        else await conn.writeChar.writeValue(part);
      } catch (e){
        var name = errName(e);
        /* 링크가 실제로 끊긴 경우하고, 링크는 살아있는데 write 만 거부된 경우(MTU 등)를 구분한다 */
        if (name === 'NetworkError' && !gattLinked()) throw xerr('disconnected', errDetail(e));
        if (chunkSize > 20){
          chunkSize = 20;
          lsSet('ivc.x6.chunk', '20');
          off = 0;
          log('쓰기 실패(' + name + ') → 전송 청크 20B 로 낮춰 다시 시도');
          await sleep(40);
          continue;
        }
        if (name === 'NetworkError') throw xerr('disconnected', errDetail(e));
        throw xerr('write_failed', errDetail(e));
      }
      off += n;
      if (off < bytes.length) await sleep(chunkSize <= 20 ? 6 : 2);
    }
  }

  /* AE02 알림: 51 78 AE 01 01 00 <p> <crc> FF — 0x10 버퍼 참(멈춤) · 0x00 준비(계속) */
  function onNotify(ev){
    try {
      var tgt = ev && ev.target;
      var dv = tgt && tgt.value;
      if (!dv) return;
      var b = new Uint8Array(dv.buffer, dv.byteOffset, dv.byteLength);
      var matched = false;
      for (var i = 0; i + 8 < b.length; i++){
        if (b[i] === 0x51 && b[i + 1] === 0x78 && b[i + 2] === CMD_STATUS && b[i + 3] === 0x01 &&
            b[i + 4] === 0x01 && b[i + 5] === 0x00){
          matched = true;
          var p = b[i + 6];
          if (p === 0x10){
            flow.pauses++;
            flow.paused = true;
            logOnce('flow-full', '프린터 버퍼 참 알림(0x10) — 준비(0x00)가 올 때까지 잠시 멈춤');
          } else if (p === 0x00){
            flow.paused = false;
            var w = flow.waiters; flow.waiters = [];
            for (var k = 0; k < w.length; k++) w[k](true);
            logOnce('flow-ready', '프린터 준비 알림(0x00) — 계속 전송');
          }
          i += 8;
        }
      }
      /* 현장 진단용: 상태 알림이 아닌 다른 알림은 처음 한 번만 기록해 둔다 */
      if (!matched && b.length) logOnce('ntf-' + b[0] + '-' + b[2], '알림 수신: ' + toHex(b.subarray(0, Math.min(b.length, 16))));
    } catch (e) {}
  }

  async function waitFlow(){
    if (!flow.paused) return;
    if (flow.timeouts >= 2){ flow.paused = false; return; }
    var res = await Promise.race([
      new Promise(function (resolve){ flow.waiters.push(resolve); }),
      sleep(FLOW_TIMEOUT_MS).then(function (){ return 'timeout'; })
    ]);
    if (res === 'timeout' && flow.paused){
      flow.timeouts++;
      flow.paused = false;
      flow.waiters = [];
      log('흐름 제어 응답 없음(' + FLOW_TIMEOUT_MS + 'ms) — 계속 전송합니다 (' + flow.timeouts + '/2)');
    }
  }

  function onDisconnected(){
    log('GATT 연결이 끊겼어요');
    state.connected = false;
    conn.writeChar = null; conn.notifyChar = null; conn.subscribed = false;
    if (!state.busy && state.status !== 'error'){
      state.status = (Date.now() - conn.manualAt < 2500) ? 'idle' : 'disconnected';
      state.progress = 0;
    }
    emit();
  }

  async function setupChars(server){
    var svc = null, svcUuid = '';
    var order = [SVC_AE30, SVC_AF30];
    for (var i = 0; i < order.length; i++){
      try { svc = await server.getPrimaryService(order[i]); svcUuid = order[i]; break; }
      catch (e){ log('서비스 없음: ' + order[i] + ' (' + errName(e) + ')'); svc = null; }
    }
    if (!svc) throw xerr('no_service', 'AE30/AF30 서비스 없음');

    var wch = null, wUuid = '';
    try { wch = await svc.getCharacteristic(CH_WRITE); wUuid = CH_WRITE; }
    catch (e){ log('쓰기 특성 AE01 없음: ' + errName(e)); wch = null; }
    if (!wch && typeof svc.getCharacteristics === 'function'){
      try {
        var chars = await svc.getCharacteristics();
        for (var j = 0; j < chars.length; j++){
          var c = chars[j];
          if (c && c.properties && (c.properties.writeWithoutResponse || c.properties.write)){
            wch = c; wUuid = c.uuid; break;
          }
        }
      } catch (e){ log('특성 목록 조회 실패: ' + errName(e)); }
    }
    if (!wch) throw xerr('no_write', 'AE01 쓰기 특성 없음');

    var nch = null, subscribed = false;
    try {
      nch = await svc.getCharacteristic(CH_NOTIFY);
      if (nch && typeof nch.startNotifications === 'function'){
        await nch.startNotifications();
        nch.addEventListener('characteristicvaluechanged', onNotify);
        subscribed = true;
      }
    } catch (e){
      log('알림 AE02 구독 실패(흐름 제어 없이 계속): ' + errName(e));
      nch = null; subscribed = false;
    }

    conn.svc = svc; conn.svcUuid = svcUuid;
    conn.writeChar = wch; conn.writeUuid = wUuid;
    conn.notifyChar = subscribed ? nch : null; conn.subscribed = subscribed;
    conn.noResp = !!(wch.properties && wch.properties.writeWithoutResponse &&
                     typeof wch.writeValueWithoutResponse === 'function');

    state.connected = true;
    state.deviceName = (conn.device && conn.device.name) ? conn.device.name : 'X6';

    log('서비스: ' + svcUuid);
    log('쓰기 특성: ' + wUuid + ' (' + (conn.noResp ? 'writeWithoutResponse' : 'writeValue') +
        ' · 청크 ' + chunkSize + 'B · ' + (chunkSize <= 20 ? '20B 폴백' : '기본 100B') + ')');
    log('알림 특성: ' + (subscribed ? CH_NOTIFY + ' (구독됨)' : '없음/구독 실패 — 흐름 제어 생략'));
  }

  /* ---------------- v43: 마지막 기기 기억 · 조용한 자동 재연결 ---------------- */
  var LS_LAST_ID = 'ivc.x6.lastDeviceId';
  var LS_LAST_NAME = 'ivc.x6.lastDeviceName';
  var SILENT_TIMEOUT_MS = 4000;     /* getDevices() 로 조용히 재연결을 시도하는 최대 시간 */

  function rememberDevice(dev){
    if (!dev) return;
    try {
      if (dev.id) lsSet(LS_LAST_ID, String(dev.id));
      if (dev.name) lsSet(LS_LAST_NAME, String(dev.name));
    } catch (e) {}
  }
  function lastDevicePrefs(){
    return { id: lsGet(LS_LAST_ID) || '', name: lsGet(LS_LAST_NAME) || '' };
  }
  function isX6Name(name){
    var n = String(name || '');
    return /^x6/i.test(n) || /^sc/i.test(n);   /* requestDevice 필터(X6… · SC…)와 같은 기준 */
  }
  function afterMs(ms, value){
    return new Promise(function (resolve){ setTimeout(function (){ resolve(value); }, ms); });
  }
  function hasGetDevices(){
    return (typeof navigator !== 'undefined') && !!navigator.bluetooth &&
      (typeof navigator.bluetooth.getDevices === 'function');
  }
  /* 이미 허용한 기기 중 마지막 X6(id·이름 일치 또는 X6/SC 이름)에 조용히 gatt.connect() — 4초 안에 되면 성공.
   * 아무것도 못 하면 null 을 돌려주고 호출부가 requestDevice() 페어링 창으로 안전하게 폴백한다. */
  async function silentReconnect(){
    if (!hasGetDevices()){ log('getDevices() 미지원 — 기기 선택 창으로'); return null; }
    var list = null;
    try {
      list = await Promise.race([navigator.bluetooth.getDevices(), afterMs(SILENT_TIMEOUT_MS, null)]);
    } catch (e){
      log('허용된 기기 목록 조회 실패(' + errDetail(e) + ') → 기기 선택 창으로');
      return null;
    }
    if (!list || !list.length){ log('허용된 기기 없음 → 기기 선택 창을 엽니다'); return null; }
    var prefs = lastDevicePrefs();
    function score(d){
      if (prefs.id && d.id === prefs.id) return 0;
      if (prefs.name && d.name === prefs.name) return 1;
      if (isX6Name(d.name)) return 2;
      return 9;
    }
    var cands = [];
    for (var i = 0; i < list.length; i++){
      var d = list[i];
      if (!d || !d.gatt) continue;
      var s = score(d);
      if (s < 9) cands.push({ d: d, s: s });
    }
    cands.sort(function (a, b){ return a.s - b.s; });
    for (var k = 0; k < cands.length; k++){
      var cand = cands[k].d;
      try {
        log('자동 재연결 시도: ' + (cand.name || '(이름 없음)'));
        var ok = await Promise.race([
          cand.gatt.connect().then(function (){ return true; }),
          afterMs(SILENT_TIMEOUT_MS, false)
        ]);
        if (!ok){
          log('자동 재연결 ' + (SILENT_TIMEOUT_MS / 1000) + '초 초과 — 다음 후보 또는 기기 선택');
          try { cand.gatt.disconnect(); } catch (e2) {}
          continue;
        }
        log('자동 재연결 성공 — 기기 선택 창 없이 바로 연결');
        return cand;
      } catch (e){
        log('자동 재연결 실패(' + errDetail(e) + ')');
      }
    }
    return null;
  }

  /* 이미 연결돼 있으면 그대로, 아니면 연결. 기기 선택(requestDevice)은 첫 연결 때 한 번만. */
  async function ensureConnected(){
    if (conn.writeChar && conn.device && conn.device.gatt && conn.device.gatt.connected) return;

    state.status = 'connecting'; state.errorCode = ''; state.errorDetail = ''; emit();

    var device = null;
    if (conn.device){
      try {
        log('저장된 프린터로 재연결 시도: ' + (conn.device.name || '(이름 없음)'));
        await conn.device.gatt.connect();
        device = conn.device;
        log('재연결 성공 — 기기 선택 창 없이 바로 연결');
      } catch (e){
        log('재연결 실패(' + errDetail(e) + ') → 기기 선택을 다시 엽니다');
        conn.device = null;
        device = null;
      }
    }
    /* v43: 앱을 새로 연 뒤(conn.device 없음) — 이전에 허용한 기기(getDevices)로 조용히 재연결 먼저 시도 */
    if (!device && !conn.device){
      var auto = await silentReconnect();
      if (auto){
        device = auto;
        try { device.addEventListener('gattserverdisconnected', onDisconnected); } catch (e) {}
      }
    }
    if (!device){
      var dev = null;
      try {
        dev = await navigator.bluetooth.requestDevice({
          filters: [
            { services: [SVC_AE30] },
            { services: [SVC_AF30] },
            { namePrefix: 'X6' },
            { namePrefix: 'x6' },
            { namePrefix: 'SC' }
          ],
          optionalServices: [SVC_AE30, SVC_AF30, SVC_FF00]
        });
      } catch (e){
        throw xerr(mapErr(e), errDetail(e));
      }
      if (!dev || !dev.gatt) throw xerr('connect_failed', '기기 정보 없음');
      device = dev;
      log('기기 선택: ' + (device.name || '(이름 없음)') +
          (device.id ? ' · id ' + String(device.id).slice(0, 10) + '…' : ''));
      try { device.addEventListener('gattserverdisconnected', onDisconnected); } catch (e) {}
      try { await device.gatt.connect(); }
      catch (e){ throw xerr('connect_failed', errDetail(e)); }
    }
    conn.device = device;
    var server = device.gatt;
    await setupChars(server);
    rememberDevice(device);   /* v43: 다음에 앱을 새로 열 때 자동 재연결할 기기로 기억 */
  }

  async function disconnect(){
    conn.manualAt = Date.now();
    try { if (conn.notifyChar && conn.subscribed && typeof conn.notifyChar.stopNotifications === 'function') await conn.notifyChar.stopNotifications(); } catch (e) {}
    try { if (conn.device && conn.device.gatt && conn.device.gatt.connected) conn.device.gatt.disconnect(); } catch (e) {}
    state.connected = false;
    conn.writeChar = null; conn.notifyChar = null; conn.subscribed = false;
    state.status = 'idle'; state.progress = 0; state.errorCode = ''; state.errorDetail = '';
    log('연결 해제 — 다음 출력 때 같은 프린터로 자동 재연결해요');
    emit();
  }

  function setDensity(k){
    if (!DENSITY[k]) return;
    state.density = k;
    lsSet('ivc.x6.density', k);
    log('진하기: ' + k + ' (0xAF 열 에너지 ' + DENSITY[k].energy + ')');
    emit();
  }

  /* 다음 환자로 넘어갈 때 — 연결은 그대로 두고 화면 문구만 초기화(연결됨 → 바로 출력 가능) */
  function resetStatus(){
    if (state.busy) return;
    if (state.status === 'idle') return;
    state.status = 'idle'; state.progress = 0; state.errorCode = ''; state.errorDetail = '';
    emit();
  }

  /* ---------------- 출력 ---------------- */
  async function printJob(canvas){
    var rows = encodeCanvas(canvas);
    var total = rows.length;
    var densKey = DENSITY[state.density] ? state.density : 'normal';
    var energy = DENSITY[densKey].energy;

    state.status = 'printing'; state.progress = 0; emit();

    /* 초기화 시퀀스: 품질 → 열 에너지 → 공급 속도 → 인쇄 모드(이미지) → lattice start */
    await writeBytes(frame(CMD_QUALITY, [QUALITY_BEST]));
    await writeBytes(frame(CMD_ENERGY, [energy & 0xFF, (energy >> 8) & 0xFF]));
    await writeBytes(frame(CMD_SPEED, [SPEED]));
    await writeBytes(frame(CMD_MODE, [MODE_IMAGE]));
    await writeBytes(frame(CMD_LATTICE, LATTICE_START));

    /* 첫 줄은 전체 흰 줄(0x00×48) — 첫 줄에 잉크가 있으면 X6/X6h 에서 아티팩트가 생긴다 */
    await writeBytes(frame(CMD_RASTER, new Uint8Array(ROW_BYTES)));

    flow.paused = false; flow.waiters = []; flow.timeouts = 0; flow.pauses = 0;
    var t0 = Date.now();
    for (var y = 0; y < total; y++){
      await waitFlow();
      await writeBytes(frame(CMD_RASTER, rows[y]));
      await sleep(ROW_DELAY_MS);
      var pct = Math.round(((y + 1) * 100) / total);
      if (pct !== state.progress){ state.progress = pct; emit(); }
    }

    /* 종료: 종이 공급(찢기 여백) → lattice end → 버퍼 배출 잠깐 대기 (연결 유지) */
    await writeBytes(frame(CMD_FEED, [FEED_PIXELS & 0xFF, (FEED_PIXELS >> 8) & 0xFF]));
    await writeBytes(frame(CMD_LATTICE, LATTICE_END));
    await sleep(SETTLE_MS);

    var secs = ((Date.now() - t0) / 1000).toFixed(1);
    log('출력 완료: ' + total + '행 · ' + secs + '초 · 진하기 ' + densKey + '(에너지 ' + energy + ') · 청크 ' + chunkSize + 'B');
  }

  async function printCanvas(canvas){
    if (!supported()) throw xerr('unsupported');
    if (state.busy) throw xerr('busy');
    if (!canvas || !canvas.width || !canvas.height) throw xerr('empty');
    state.busy = true;
    state.errorCode = ''; state.errorDetail = ''; state.progress = 0;
    try {
      await ensureConnected();
      await printJob(canvas);
      state.busy = false;
      state.status = 'done';
      state.progress = 100;
      emit();
      return true;
    } catch (e){
      state.busy = false;
      state.status = 'error';
      state.errorCode = (e && e.code) || mapErr(e);
      state.errorDetail = (e && e.detail) || errDetail(e);
      if (conn.device && (!conn.device.gatt || !conn.device.gatt.connected)) state.connected = false;
      conn.writeChar = (conn.device && conn.device.gatt && conn.device.gatt.connected) ? conn.writeChar : null;
      log('실패: ' + state.errorCode + (state.errorDetail ? ' — ' + state.errorDetail : ''));
      emit();
      throw e;
    }
  }

  root.X6BLE = {
    supported: supported,
    getState: getState,
    onChange: onChange,
    printCanvas: printCanvas,
    disconnect: disconnect,
    setDensity: setDensity,
    resetStatus: resetStatus,
    crc8: crc8,
    frame: frame,
    encodeCanvas: encodeCanvas,
    DENSITY: DENSITY,
    DENSITY_ORDER: DENSITY_ORDER,
    PROTOCOL: {
      SVC_AE30: SVC_AE30, SVC_AF30: SVC_AF30, SVC_FF00: SVC_FF00,
      CH_WRITE: CH_WRITE, CH_NOTIFY: CH_NOTIFY,
      WIDTH: WIDTH, ROW_BYTES: ROW_BYTES,
      QUALITY: QUALITY_BEST, SPEED: SPEED, MODE_IMAGE: MODE_IMAGE, FEED_PIXELS: FEED_PIXELS,
      CMD_FEED: CMD_FEED, CMD_RASTER: CMD_RASTER, CMD_QUALITY: CMD_QUALITY, CMD_LATTICE: CMD_LATTICE,
      CMD_STATUS: CMD_STATUS, CMD_ENERGY: CMD_ENERGY, CMD_SPEED: CMD_SPEED, CMD_MODE: CMD_MODE,
      LATTICE_START: LATTICE_START, LATTICE_END: LATTICE_END,
      ROW_DELAY_MS: ROW_DELAY_MS, FLOW_TIMEOUT_MS: FLOW_TIMEOUT_MS
    }
  };
})(typeof window !== 'undefined' ? window : globalThis);
