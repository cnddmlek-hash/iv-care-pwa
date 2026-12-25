/**
 * 수액 AI 사전 상담 — 구글 시트 원격 설정 백엔드 (Google Apps Script 웹앱용)
 * ============================================================================
 * 파일 위치: projects/iv-care-pwa/Code.gs  (Apps Script 편집기에 그대로 붙여넣기)
 * 연결 시트: IV_Care_설정 (아래 SHEET_ID) · 탭 「설정」 A2:C2 = [data_json, updated_at, version]
 *
 * [처음 한 번만 — 딱 3단계]
 *  1) https://script.google.com → 새 프로젝트 → 편집기에서 기본 Code.gs 내용을 지우고
 *     이 파일 전체를 붙여넣고 저장(💾).
 *  2) 왼쪽 ⚙️ 프로젝트 설정 → 스크립트 속성 → 속성 추가
 *        속성 이름: ADMIN_PASSWORD
 *        값:        관리자 페이지(admin.html)에서 쓸 비밀번호 (여기·시트·깃허브에 적지 않음)
 *     ※ 속성이 없으면 서버가 403 NO_PASSWORD 를 돌려주고 아무것도 저장하지 않습니다.
 *  3) 오른쪽 위 [배포] → 새 배포 → 유형 ⚙ 웹앱
 *        실행 계정: 나
 *        액세스 권한: 모든 사용자
 *     → 배포 → 웹앱 URL(…/exec)을 복사해 projects/iv-care-pwa/config.js 의
 *        window.IVC_CONFIG = { syncUrl: '…/exec' }; 에 넣고 커밋·푸시.
 *     (코드를 고칠 때마다 [배포 관리] → 수정 → 버전: 새 버전 으로 다시 배포)
 *
 * [API]
 *  GET  ?action=getConfig  → { ok:true, data:<객체|JSON 문자열|null>, updatedAt, version }  (공개 읽기)
 *  GET  (없음)              → { ok:true, configured:<ADMIN_PASSWORD 설정 여부> }  (헬스체크)
 *  POST { action:'login', password }                → { ok:true } | { ok:false, error:'INVALID_PASSWORD' | 'NO_PASSWORD', code }
 *  POST { action:'saveConfig', password, data }     → { ok:true, version, updatedAt } | { ok:false, error }
 *     · 요청 본문은 Content-Type: text/plain JSON (CORS preflight 회피용) — e.postData.contents 로 읽음
 *     · data 는 JSON 문자열 또는 객체 모두 허용
 *     · 비밀번호는 PropertiesService 스크립트 속성에만 있음 (이 파일에 하드코딩 금지)
 * ============================================================================
 */

/** 원격 설정을 보관하는 스프레드시트 ID — 「IV_Care_설정」 */
var SHEET_ID = '1DsGhAHBgTzZwH35s5xHsLGHTic4anqPcfDMh3I6g1EM';
var SHEET_NAME = '설정';
var HEADER = ['data_json', 'updated_at', 'version'];
var TIMEZONE = 'Asia/Seoul';

/** 설정 탭을 가져오고, 없으면 만들고, 1행 헤더가 비어 있으면 자동 생성 */
function getSheet_() {
  var ss = SpreadsheetApp.openById(SHEET_ID);
  var sh = ss.getSheetByName(SHEET_NAME);
  if (!sh) sh = ss.insertSheet(SHEET_NAME);
  var head = sh.getRange('A1:C1').getValues()[0];
  if (String(head[0]).trim() !== HEADER[0] || String(head[1]).trim() !== HEADER[1] || String(head[2]).trim() !== HEADER[2]) {
    sh.getRange('A1:C1').setValues([HEADER]);
  }
  return sh;
}

function getAdminPassword_() {
  return PropertiesService.getScriptProperties().getProperty('ADMIN_PASSWORD');
}

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}

function nowKst_() {
  return Utilities.formatDate(new Date(), TIMEZONE, 'yyyy-MM-dd HH:mm:ss');
}

/** 공개 읽기 — 환자 화면(index.html)이 페이지 열 때 호출 */
function doGet(e) {
  var action = (e && e.parameter && e.parameter.action) || '';
  if (action === 'getConfig') {
    var sh = getSheet_();
    var row = sh.getRange('A2:C2').getValues()[0];
    var data = null;
    if (row[0] !== '' && row[0] != null) {
      var raw = String(row[0]);
      try { data = JSON.parse(raw); } catch (err) { data = raw; }
    }
    return json_({
      ok: true,
      data: data,
      updatedAt: row[1] ? String(row[1]) : '',
      version: Number(row[2]) || 0
    });
  }
  /* 기본 헬스체크 */
  return json_({ ok: true, configured: !!getAdminPassword_() });
}

/** 인증 + 저장 — 관리자 화면(admin.html)이 호출 */
function doPost(e) {
  var body = {};
  try {
    body = JSON.parse((e && e.postData && e.postData.contents) || '{}');
  } catch (err) {
    return json_({ ok: false, error: 'BAD_JSON' });
  }
  var action = body.action || '';
  var pw = getAdminPassword_();

  if (action === 'login') {
    if (!pw) return json_({ ok: false, error: 'NO_PASSWORD', code: 403 });
    if (String(body.password || '') === String(pw)) return json_({ ok: true });
    return json_({ ok: false, error: 'INVALID_PASSWORD', code: 401 });
  }

  if (action === 'saveConfig') {
    if (!pw) return json_({ ok: false, error: 'NO_PASSWORD', code: 403 });
    if (String(body.password || '') !== String(pw)) {
      return json_({ ok: false, error: 'INVALID_PASSWORD', code: 401 });
    }
    var data = body.data;
    if (typeof data === 'string') {
      try { data = JSON.parse(data); } catch (err) { return json_({ ok: false, error: 'BAD_DATA' }); }
    }
    if (!data || typeof data !== 'object') return json_({ ok: false, error: 'BAD_DATA' });

    var sh = getSheet_();
    var prevVer = Number(sh.getRange('C2').getValue()) || 0;
    var version = prevVer + 1;
    var updatedAt = nowKst_();
    /* JSON 문자열이 수식으로 해석되지 않도록 A 열을 문자열 서식으로 먼저 맞춘 뒤 기록 */
    sh.getRange('A2').setNumberFormat('@');
    sh.getRange('A2:C2').setValues([[JSON.stringify(data), updatedAt, version]]);
    return json_({ ok: true, version: version, updatedAt: updatedAt });
  }

  return json_({ ok: false, error: 'UNKNOWN_ACTION' });
}
