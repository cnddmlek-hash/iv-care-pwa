/**
 * 수액 AI 사전 상담 — 구글 시트 원격 설정 + 익명 통계 백엔드 (Google Apps Script 웹앱용, v15)
 * ============================================================================
 * 파일 위치: projects/iv-care-pwa/Code.gs  (Apps Script 편집기에 그대로 붙여넣기)
 * 연결 시트: IV_Care_설정 (아래 SHEET_ID) · 탭 「설정」(병원별 다중 행) · 탭 「통계」(익명 상담 통계)
 *
 * [탭 구조]
 *  · 설정 : A1:D1 = [clinic_id, data_json, updated_at, version]  · 2행부터 병원(clinic)마다 한 행
 *           예전 v13/v14 단일 행(A1:C1 = [data_json, updated_at, version], A2:C2)이 남아 있으면
 *           첫 요청 때 2행을 ['default', data_json, updated_at, version] 로 자동 이관한다.
 *  · 통계 : A1:H1 = [ts, clinic, lang, symptoms, course_id, course_name, package_id, flags]
 *           환자 개인정보(이름·전화번호·생년월일·서명 등)는 절대 저장하지 않는다 — 무기명 이벤트만.
 *
 * [API]
 *  GET  ?action=getConfig&clinic=<slug>   → { ok:true, clinic, data:<객체|JSON 문자열|null>, updatedAt, version }  (공개 읽기 · clinic 생략 시 default)
 *  GET  ?action=listClinics               → { ok:true, clinics:['default', …] }                                   (공개 · ID만)
 *  GET  (없음)                            → { ok:true, configured:<ADMIN_PASSWORD 설정 여부>, api:'v15' }          (헬스체크)
 *  POST { action:'login', password }                        → { ok:true } | { ok:false, error, code }
 *  POST { action:'saveConfig', password, clinic, data }     → { ok:true, clinic, version, updatedAt } | { ok:false, error }
 *  POST { action:'logStat', clinic, lang, symptoms[], courseId, courseName, packageId, contraindications[] }
 *                                                            → { ok:true }   (비밀번호 없음 · 익명 필드만 기록)
 *  POST { action:'getStats', password, clinic, days }       → { ok:true, stats:{ total, flagsCount, bySymptom[], byCourse[], byPackage[], byLang[], byFlag[], … } }
 *     · clinic 생략/'all' 이면 전체 병원 합산 · days 생략 시 30일(0 이하면 전체 기간)
 *     · 요청 본문은 Content-Type: text/plain JSON (CORS preflight 회피) — e.postData.contents 로 읽음
 *     · 비밀번호는 PropertiesService 스크립트 속성 ADMIN_PASSWORD 에만 있음 (이 파일에 하드코딩 금지)
 * ============================================================================
 */

/** 원격 설정을 보관하는 스프레드시트 ID — 「IV_Care_설정」 */
var SHEET_ID = '1DsGhAHBgTzZwH35s5xHsLGHTic4anqPcfDMh3I6g1EM';
var CONFIG_SHEET = '설정';
var STATS_SHEET = '통계';
var CONFIG_HEADER = ['clinic_id', 'data_json', 'updated_at', 'version'];
var STATS_HEADER = ['ts', 'clinic', 'lang', 'symptoms', 'course_id', 'course_name', 'package_id', 'flags'];
var TIMEZONE = 'Asia/Seoul';
var API_VERSION = 'v15';

function nowKst_() {
  return Utilities.formatDate(new Date(), TIMEZONE, 'yyyy-MM-dd HH:mm:ss');
}

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}

function getAdminPassword_() {
  return PropertiesService.getScriptProperties().getProperty('ADMIN_PASSWORD');
}

/** clinic 슬러그 정규화 — 소문자·숫자·- _ , 최대 32자. 비면 default, 형식이 틀리면 null */
function normClinic_(value, allowNull) {
  var s = String(value == null ? '' : value).trim().toLowerCase();
  if (!s) return 'default';
  if (!/^[a-z0-9][a-z0-9_-]{0,31}$/.test(s)) return allowNull ? null : 'default';
  return s;
}

function cleanStr_(v, maxLen) {
  var s = String(v == null ? '' : v).replace(/[\r\n\t]+/g, ' ').trim();
  return s.slice(0, maxLen || 80);
}

function cleanList_(v, maxItems, maxLen) {
  var out = [];
  var list = Array.isArray(v) ? v : String(v == null ? '' : v).split(',');
  for (var i = 0; i < list.length && out.length < (maxItems || 12); i++) {
    var s = cleanStr_(list[i], maxLen || 40);
    if (s && out.indexOf(s) === -1) out.push(s);
  }
  return out;
}

function parseKst_(s) {
  var str = String(s || '').trim();
  if (!str) return 0;
  var d = new Date(str.replace(' ', 'T') + '+09:00');
  var t = d.getTime();
  if (isNaN(t)) d = new Date(str);
  t = d.getTime();
  return isNaN(t) ? 0 : t;
}

/* ---------------- 「설정」 탭 (병원별 다중 행 + 기존 단일 행 자동 이관) ---------------- */
function getConfigSheet_() {
  var ss = SpreadsheetApp.openById(SHEET_ID);
  var sh = ss.getSheetByName(CONFIG_SHEET);
  if (!sh) {
    sh = ss.insertSheet(CONFIG_SHEET);
    sh.getRange('A1:D1').setValues([CONFIG_HEADER]).setFontWeight('bold');
    sh.getRange('A2:B2').setNumberFormat('@');
    return sh;
  }
  var head = sh.getRange('A1:D1').getValues()[0];
  if (String(head[0]).trim() !== CONFIG_HEADER[0]) {
    /* v13/v14 단일 행 구조(A1:C1 = data_json | updated_at | version) → default 행으로 이관 */
    var legacy = sh.getRange('A2:C2').getValues()[0];
    if (legacy[0] !== '' && legacy[0] != null) {
      sh.getRange('A2:B2').setNumberFormat('@');
      sh.getRange('A2:D2').setValues([[
        'default',
        String(legacy[0]),
        legacy[1] ? String(legacy[1]) : '',
        Number(legacy[2]) || 0
      ]]);
    }
    sh.getRange('A1:D1').setValues([CONFIG_HEADER]).setFontWeight('bold');
    sh.getRange('A2:B2').setNumberFormat('@');
  }
  return sh;
}

function findConfigRow_(sh, clinic) {
  var last = sh.getLastRow();
  if (last < 2) return 0;
  var ids = sh.getRange(2, 1, last - 1, 1).getValues();
  for (var i = 0; i < ids.length; i++) {
    if (String(ids[i][0]).trim().toLowerCase() === clinic) return i + 2;
  }
  return 0;
}

function readConfig_(clinicValue) {
  var clinic = normClinic_(clinicValue, false);
  var sh = getConfigSheet_();
  var row = findConfigRow_(sh, clinic);
  if (!row) return { ok: true, clinic: clinic, data: null, updatedAt: '', version: 0 };
  var vals = sh.getRange(row, 1, 1, 4).getValues()[0];
  var raw = vals[1];
  var data = null;
  if (raw !== '' && raw != null) {
    var str = String(raw);
    try { data = JSON.parse(str); } catch (err) { data = str; }
  }
  return {
    ok: true,
    clinic: clinic,
    data: data,
    updatedAt: vals[2] ? String(vals[2]) : '',
    version: Number(vals[3]) || 0
  };
}

function listClinics_() {
  var sh = getConfigSheet_();
  var last = sh.getLastRow();
  var out = ['default'];
  if (last >= 2) {
    var ids = sh.getRange(2, 1, last - 1, 1).getValues();
    for (var i = 0; i < ids.length; i++) {
      var id = String(ids[i][0]).trim().toLowerCase();
      if (id && out.indexOf(id) === -1) out.push(id);
    }
  }
  return out;
}

/* ---------------- 「통계」 탭 (익명 상담 이벤트) ---------------- */
function getStatsSheet_() {
  var ss = SpreadsheetApp.openById(SHEET_ID);
  var sh = ss.getSheetByName(STATS_SHEET);
  if (!sh) {
    sh = ss.insertSheet(STATS_SHEET);
    sh.getRange('A1:H1').setValues([STATS_HEADER]).setFontWeight('bold');
    sh.setFrozenRows(1);
    sh.getRange('A2:A2').setNumberFormat('@');
    return sh;
  }
  var head = sh.getRange('A1:H1').getValues()[0];
  if (String(head[0]).trim() !== STATS_HEADER[0]) {
    sh.getRange('A1:H1').setValues([STATS_HEADER]).setFontWeight('bold');
  }
  return sh;
}

/** 익명 이벤트 1건 적재 — 화이트리스트 필드만 기록한다(이름·전화·생년월일·서명 등은 받지도 저장하지도 않음) */
function logStat_(body) {
  var ts = nowKst_();
  var clinic = normClinic_(body.clinic, false);
  var lang = ['ko', 'ja', 'zh'].indexOf(String(body.lang || '')) > -1 ? String(body.lang) : 'ko';
  var symptoms = cleanList_(body.symptoms, 12, 40).join(',');
  var courseId = cleanStr_(body.courseId, 40);
  var courseName = cleanStr_(body.courseName, 120);
  var packageId = cleanStr_(body.packageId, 40);
  var flags = cleanList_(body.contraindications, 8, 40).join(',');

  var sh = getStatsSheet_();
  var row = sh.getLastRow() + 1;
  sh.getRange(row, 1).setNumberFormat('@');
  sh.getRange(row, 1, 1, 8).setValues([[ts, clinic, lang, symptoms, courseId, courseName, packageId, flags]]);
  return { ok: true };
}

function toSortedList_(map, labelKey) {
  var out = [];
  for (var k in map) {
    if (!Object.prototype.hasOwnProperty.call(map, k)) continue;
    var item = { key: k, count: map[k] };
    if (labelKey) item[labelKey] = k;
    out.push(item);
  }
  out.sort(function (a, b) { return b.count - a.count; });
  return out;
}

function getStats_(body) {
  var clinic = String(body.clinic == null ? '' : body.clinic).trim().toLowerCase();
  if (!clinic || clinic === 'all') clinic = 'all';
  else clinic = normClinic_(clinic, false);
  var days = Number(body.days);
  if (isNaN(days)) days = 30;
  var nowMs = new Date().getTime();
  var cutoff = days > 0 ? nowMs - days * 86400000 : 0;

  var sh = getStatsSheet_();
  var last = sh.getLastRow();
  var rows = last >= 2 ? sh.getRange(2, 1, last - 1, 8).getValues() : [];

  var total = 0, flagsCount = 0;
  var symMap = {}, courseMap = {}, pkgMap = {}, langMap = {}, flagMap = {};
  var oldest = 0, newest = 0;

  for (var i = 0; i < rows.length; i++) {
    var r = rows[i];
    var t = parseKst_(r[0]);
    if (cutoff && t && t < cutoff) continue;
    if (cutoff && !t) continue;
    var cl = String(r[1] || 'default').trim().toLowerCase() || 'default';
    if (clinic !== 'all' && cl !== clinic) continue;
    total++;
    if (t) { if (!oldest || t < oldest) oldest = t; if (t > newest) newest = t; }
    var lg = String(r[2] || 'ko').trim() || 'ko';
    langMap[lg] = (langMap[lg] || 0) + 1;
    var sy = cleanList_(r[3], 20, 40);
    for (var s = 0; s < sy.length; s++) symMap[sy[s]] = (symMap[sy[s]] || 0) + 1;
    var cid = String(r[4] == null ? '' : r[4]).trim();
    var cname = String(r[5] == null ? '' : r[5]).trim();
    if (cid || cname) {
      var ck = cid || cname;
      if (!courseMap[ck]) courseMap[ck] = { id: cid, name: cname, count: 0 };
      courseMap[ck].count++;
      if (cname) courseMap[ck].name = cname;
    }
    var pid = String(r[6] == null ? '' : r[6]).trim();
    if (pid) pkgMap[pid] = (pkgMap[pid] || 0) + 1;
    var fl = cleanList_(r[7], 8, 40);
    if (fl.length) {
      flagsCount++;
      for (var f = 0; f < fl.length; f++) flagMap[fl[f]] = (flagMap[fl[f]] || 0) + 1;
    }
  }

  var byCourse = [];
  for (var key in courseMap) {
    if (Object.prototype.hasOwnProperty.call(courseMap, key)) byCourse.push(courseMap[key]);
  }
  byCourse.sort(function (a, b) { return b.count - a.count; });

  return {
    ok: true,
    stats: {
      clinic: clinic,
      days: days,
      total: total,
      flagsCount: flagsCount,
      bySymptom: toSortedList_(symMap).slice(0, 20),
      byCourse: byCourse.slice(0, 20),
      byPackage: toSortedList_(pkgMap).slice(0, 20),
      byLang: toSortedList_(langMap),
      byFlag: toSortedList_(flagMap).slice(0, 20),
      rangeFrom: oldest ? Utilities.formatDate(new Date(oldest), TIMEZONE, 'yyyy-MM-dd HH:mm') : '',
      rangeTo: newest ? Utilities.formatDate(new Date(newest), TIMEZONE, 'yyyy-MM-dd HH:mm') : '',
      generatedAt: nowKst_(),
      api: API_VERSION
    }
  };
}

/* ---------------- 진입점 ---------------- */
function doGet(e) {
  var p = (e && e.parameter) || {};
  var action = p.action || '';
  if (action === 'getConfig') {
    var res = readConfig_(p.clinic || 'default');
    return json_(res);
  }
  if (action === 'listClinics') {
    return json_({ ok: true, clinics: listClinics_() });
  }
  /* 기본 헬스체크 */
  return json_({ ok: true, configured: !!getAdminPassword_(), api: API_VERSION });
}

function doPost(e) {
  var body = {};
  try {
    body = JSON.parse((e && e.postData && e.postData.contents) || '{}');
  } catch (err) {
    return json_({ ok: false, error: 'BAD_JSON' });
  }
  var action = body.action || '';
  var pw = getAdminPassword_();

  function checkPw_() {
    if (!pw) return { ok: false, error: 'NO_PASSWORD', code: 403 };
    if (String(body.password || '') !== String(pw)) return { ok: false, error: 'INVALID_PASSWORD', code: 401 };
    return null;
  }

  if (action === 'login') {
    var bad = checkPw_();
    return bad ? json_(bad) : json_({ ok: true });
  }

  if (action === 'saveConfig') {
    var bad2 = checkPw_();
    if (bad2) return json_(bad2);
    var clinic = normClinic_(body.clinic, true);
    if (!clinic) return json_({ ok: false, error: 'BAD_CLINIC' });
    var data = body.data;
    if (typeof data === 'string') {
      try { data = JSON.parse(data); } catch (err) { return json_({ ok: false, error: 'BAD_DATA' }); }
    }
    if (!data || typeof data !== 'object') return json_({ ok: false, error: 'BAD_DATA' });

    var sh = getConfigSheet_();
    var row = findConfigRow_(sh, clinic);
    var updatedAt = nowKst_();
    var version;
    if (row) {
      version = (Number(sh.getRange(row, 4).getValue()) || 0) + 1;
      sh.getRange(row, 2).setNumberFormat('@');
      sh.getRange(row, 1, 1, 4).setValues([[clinic, JSON.stringify(data), updatedAt, version]]);
    } else {
      row = sh.getLastRow() + 1;
      version = 1;
      sh.getRange(row, 1, 1, 2).setNumberFormat('@');
      sh.getRange(row, 1, 1, 4).setValues([[clinic, JSON.stringify(data), updatedAt, version]]);
    }
    return json_({ ok: true, clinic: clinic, version: version, updatedAt: updatedAt });
  }

  if (action === 'logStat') {
    /* 익명 통계 — 비밀번호 없이 기록하되 화이트리스트 필드만 저장한다 */
    return json_(logStat_(body));
  }

  if (action === 'getStats') {
    var bad3 = checkPw_();
    if (bad3) return json_(bad3);
    return json_(getStats_(body));
  }

  return json_({ ok: false, error: 'UNKNOWN_ACTION' });
}
