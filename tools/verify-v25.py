"""v25 검증 — 병원 관리자 아이디·비밀번호 직접 지정/변경 + 저장 바 라벨 + 사진 업로드 프록시.

A. 정적 점검: sw.js iv-care-v25, server-v25 핵심 규칙(soomedicare/owner 차단/pw.length>=1),
   admin.html 의 계정 UI·프록시 UI·저장 바 클래스
B. Apps Script 로직 테스트: ClinicServerV25.gs 를 Chromium 안에서 Apps Script 모의 객체
   (PropertiesService·CacheService·SpreadsheetApp·UrlFetchApp·Utilities …)로 실행해
   로그인/계정 지정·변경·중복·예약어·기존 clinic_ 비활성화·suspend·세션 무효화·사진 프록시 전 케이스
C. admin.html UI(Chromium · 모의 Apps Script): 총괄 로그인, 계정 패널 저장/발급/정지,
   프록시 상태 표시·프록시 업로드, 수동 입력 폴백, 저장 바 [병원명] 원격 저장 라벨·스타일, 스크린샷

usage: LD_LIBRARY_PATH=... python3 tools/verify-v25.py [out_dir]
"""
import functools
import http.server
import json
import pathlib
import re
import shutil
import sys
import tempfile
import threading
import urllib.parse

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path("/workspace/work/verify-v25")
OUT.mkdir(parents=True, exist_ok=True)

GS_PATH = ROOT / "server-v25" / "ClinicServerV25.gs"
PHOTO_URL = "https://script.google.com/macros/s/AKfycbTestPhotoDriveApp1234567890/exec"
PHOTO_KEY = "SECRET-UPLOAD-KEY-xyz-987654321"
PNG_B64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="

failures = []


def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        failures.append(msg)


def clinic_data(name):
    return {
        "clinic": name,
        "showPrice": False,
        "products": [{"id": "p1", "name": "비타민C", "exclude": []}],
        "courses": [{"id": 1, "name": "활력 코스", "components": ["p1"], "cw": {}, "pw": {}}],
        "packages": [{"no": "01", "items": ["p1"], "plans": [{"label": "1회", "price": "5만원"}]}],
    }


# ---------------------------------------------------------------------------
# A. 정적 점검
# ---------------------------------------------------------------------------
def part_a_static():
    print("== A. 정적 점검 ==")
    sw = (ROOT / "sw.js").read_text(encoding="utf-8")
    check("var CACHE = 'iv-care-v25'" in sw, "sw.js CACHE = iv-care-v25")
    check("iv-care-v24" not in sw, "sw.js 에 iv-care-v24 잔존 0건")
    cfg = (ROOT / "config.js").read_text(encoding="utf-8")
    check("script.google.com/macros/s/" in cfg and "AKfycbx9Abxg" in cfg, "config.js 기존 syncUrl 유지")

    gs = GS_PATH.read_text(encoding="utf-8")
    check("OWNER_USER25_='soomedicare'" in gs, "server: 총괄 아이디 soomedicare 상수")
    check("pw&&pw.length>=1" in gs, "server: 총괄 비밀번호 길이 >= 1 완화 유지")
    check("id==='owner'" not in gs, "server: 기존 owner 아이디 로그인 코드 제거")
    check("api:'v25',compat:'v24'" in gs, "server: doGet api v25 · compat v24")
    check("setProperty('V24_USER_'" in gs or "'V24_USER_'+uname" in gs, "server: V24_USER_<username> 매핑 저장")
    check("V24_CLINIC_USER_" in gs, "server: V24_CLINIC_USER_<clinic> 역참조")
    check("'setAccount'" in gs and "'photoProxyStatus'" in gs and "'photoProxyUpload'" in gs and "'photoProxyCheck'" in gs,
          "server: setAccount · photoProxyStatus/Check/Upload 액션")
    check("PHOTO_WEBAPP_URL" in gs and "PHOTO_UPLOAD_KEY" in gs and "UrlFetchApp.fetch" in gs, "server: 사진 프록시 스크립트 속성·UrlFetchApp")
    check("PHOTO_KEY" not in gs and "SECRET-UPLOAD" not in gs, "server: 비밀값 하드코딩 없음")
    # 응답에 key 가 실리지 않는지 (photoConfig25_ 반환값에서 key 제외)
    check("configured:!!(photo.url&&photo.key),url:photo.url" in gs, "server: photoProxyStatus 응답에 key 미포함")
    check("return {ok:true,connected:true}" in gs, "server: photoProxyCheck 응답에 key 미포함")

    adm = (ROOT / "admin.html").read_text(encoding="utf-8")
    check('id="accountUsername"' in adm and 'id="accountPassword"' in adm and 'id="saveAccount"' in adm,
          "admin: 아이디·비밀번호 입력칸 + 저장 버튼")
    check("$('#accountId').textContent=uname" in adm, "admin: #accountId 에 서버 username 반영")
    check("clinic_'+clinic" not in adm.replace("clinic_'+id", ""), "admin: clinic_+clinic 하드코딩 표시 제거")
    for code in ["INVALID_USERNAME", "RESERVED_USERNAME", "USERNAME_TAKEN", "PASSWORD_REQUIRED", "PASSWORD_TOO_LONG"]:
        check(code in adm, f"admin: 오류 코드 처리 {code}")
    check("총괄 관리자</b> 아이디는 <b>soomedicare" in adm, "admin: 총괄 로그인 안내 문구")
    check('id="driveProxyNote"' in adm and "서버에 사진 키가 안전하게 저장됨 (재입력 불필요)" in adm,
          "admin: 프록시 상태 문구 노출")
    check("'photoProxyStatus'" in adm and "'photoProxyCheck'" in adm and "'photoProxyUpload'" in adm,
          "admin: 프록시 API 호출")
    check("Photos.sendProxy(photoProxyUpload,src)" in adm, "admin: 프록시 업로드 연결")
    ph = (ROOT / "photos.js").read_text(encoding="utf-8")
    check("sendProxy" in ph and "window.Photos=" in ph, "photos.js: sendProxy 노출")
    check("localStorage" not in ph, "photos.js: 키 저장 없음(localStorage 미사용)")
    # 저장 바
    m_remote = re.search(r'<button class="([^"]+)" id="cfgSaveRemote"[^>]*>([^<]*)</button>', adm)
    m_local = re.search(r'<button class="([^"]+)" id="cfgSaveLocal"[^>]*>([^<]*)</button>', adm)
    check(bool(m_remote) and "btn--primary" in m_remote.group(1), "저장 바: 원격 저장 버튼 btn--primary")
    check(bool(m_local) and "btn--primary" not in m_local.group(1) and "btn--ghost" in m_local.group(1),
          "저장 바: 이 기기에 저장은 보조(ghost) 버튼")
    check("saveRemoteLabelText" in adm and "syncSaveRemoteLabel()" in adm, "저장 바: 동적 병원명 라벨 함수")
    check("syncSaveRemoteLabel();" in adm.split("$('#cfgClinic').addEventListener('input'")[1][:400],
          "저장 바: 병원명 입력 시 즉시 갱신")


# ---------------------------------------------------------------------------
# B. Apps Script 모의 환경에서 실제 ClinicServerV25.gs 실행
# ---------------------------------------------------------------------------
MOCK_JS = r"""
(function(){
  var props = {}, cache = {}, sheets = {}, fetchCalls = [], fetchHandler = null;
  function Sheet(name){ this.name = name; this.rows = []; }
  Sheet.prototype.getLastRow = function(){ return this.rows.length; };
  Sheet.prototype.setFrozenRows = function(){};
  function colNum(s){ var n=0; for(var i=0;i<s.length;i++) n=n*26+(s.charCodeAt(i)-64); return n; }
  Sheet.prototype.getRange = function(r, c, nr, nc){
    var self=this;
    if(typeof r==='string'){
      var m=/^([A-Z]+)(\d+)(?::([A-Z]+)(\d+))?$/.exec(r);
      var c1=colNum(m[1]), r1=+m[2], c2=m[3]?colNum(m[3]):c1, r2=m[4]?+m[4]:r1;
      return this.getRange(r1,c1,r2-r1+1,c2-c1+1);
    }
    if(c==null)c=1; if(nr==null)nr=1; if(nc==null)nc=1;
    var out = {
      setValues: function(vals){
        for(var i=0;i<vals.length;i++){
          var ri=r-1+i; if(!self.rows[ri]) self.rows[ri]=[];
          for(var j=0;j<vals[i].length;j++) self.rows[ri][c-1+j]=vals[i][j];
        }
        return out;
      },
      getValues: function(){
        var res=[];
        for(var i=0;i<nr;i++){
          var row=self.rows[r-1+i]||[], line=[];
          for(var j=0;j<nc;j++){ var v=row[c-1+j]; line.push(v===undefined?'':v); }
          res.push(line);
        }
        return res;
      },
      getValue: function(){ return out.getValues()[0][0]; },
      setValue: function(v){ return out.setValues([[v]]); },
      setNumberFormat: function(){ return out; },
      setFontWeight: function(){ return out; }
    };
    return out;
  };
  window.__mock = { props: props, cache: cache, sheets: sheets, fetchCalls: fetchCalls,
    photoKey: null, photoMode: 'ok', photoUuid: '12345678-1234-1234-1234-123456789abc',
    clearFetchCalls: function(){ fetchCalls.length=0; } };
  fetchHandler = function(url, opts){
    var p = JSON.parse(opts.payload), mode = window.__mock.photoMode;
    if(p.key !== window.__mock.photoKey) return {error:'AUTH'};
    if(mode === 'auth') return {error:'AUTH'};
    if(mode === 'storage') return {error:'STORAGE'};
    if(p.action === 'check') return {ok:true};
    if(p.action === 'upload'){
      if(p.mime !== 'image/png' || mode === 'type') return {error:'TYPE'};
      if(mode === 'badname') return {ok:true, photo:'../evil.png'};
      return {ok:true, photo: window.__mock.photoUuid + '.png'};
    }
    return {error:'STORAGE'};
  };
  window.Utilities = {
    Charset:{UTF_8:'UTF_8'}, DigestAlgorithm:{SHA_256:'SHA_256'},
    formatDate: function(d){ function p(n){return (n<10?'0':'')+n;} return d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+p(d.getDate())+' '+p(d.getHours())+':'+p(d.getMinutes())+':'+p(d.getSeconds()); },
    getUuid: function(){ var hex='0123456789abcdef',s=''; for(var i=0;i<32;i++) s+=hex.charAt(Math.floor(Math.random()*16)); return s.slice(0,8)+'-'+s.slice(8,12)+'-'+s.slice(12,16)+'-'+s.slice(16,20)+'-'+s.slice(20); },
    computeDigest: function(algo, value){
      var s=String(value), bytes=[];
      for(var i=0;i<32;i++){ var h=(2166136261 ^ Math.imul(i+1,2654435761))>>>0; for(var j=0;j<s.length;j++){ h^=s.charCodeAt(j); h=Math.imul(h,16777619)>>>0; } bytes.push(h&255); }
      return bytes;
    },
    base64EncodeWebSafe: function(bytes){ var bin=''; for(var i=0;i<bytes.length;i++) bin+=String.fromCharCode(bytes[i]); return btoa(bin).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,''); }
  };
  window.PropertiesService = { getScriptProperties: function(){ return {
    getProperty: function(k){ return Object.prototype.hasOwnProperty.call(props,k)?props[k]:null; },
    setProperty: function(k,v){ props[k]=String(v); },
    deleteProperty: function(k){ delete props[k]; },
    getProperties: function(){ var o={}; for(var k in props) if(Object.prototype.hasOwnProperty.call(props,k)) o[k]=props[k]; return o; }
  }; } };
  window.CacheService = { getScriptCache: function(){ return {
    get: function(k){ var e=cache[k]; if(!e)return null; if(e.exp<Date.now()){ delete cache[k]; return null; } return e.v; },
    put: function(k,v,ttl){ cache[k]={v:String(v), exp:Date.now()+(Number(ttl)||600)*1000}; },
    remove: function(k){ delete cache[k]; }
  }; } };
  window.SpreadsheetApp = { flush: function(){}, openById: function(){ return {
    getId: function(){ return 'mock-sheet'; },
    getSheetByName: function(n){ return sheets[n]||null; },
    insertSheet: function(n){ sheets[n]=new Sheet(n); return sheets[n]; }
  }; } };
  window.ContentService = { MimeType:{JSON:'json'}, createTextOutput: function(text){ var o={ text:String(text), setMimeType: function(){ return o; } }; return o; } };
  window.LockService = { getScriptLock: function(){ return { tryLock: function(){ return true; }, releaseLock: function(){} }; } };
  window.UrlFetchApp = { fetch: function(url, opts){
    fetchCalls.push({url:url, opts:opts});
    var txt=''; try{ txt=JSON.stringify(fetchHandler?fetchHandler(url,opts):null); }catch(e){ txt=''; }
    return { getContentText: function(){ return txt; } };
  } };
  window.__api = function(method, payload){
    var out = method==='GET' ? doGet({parameter:payload}) : doPost({postData:{contents:JSON.stringify(payload)}});
    return JSON.parse(out.text);
  };
})();
"""


def part_b_server(browser):
    print("== B. Apps Script 로직 테스트 (ClinicServerV25.gs · 모의 환경) ==")
    gs = GS_PATH.read_text(encoding="utf-8")
    page = browser.new_page()
    page.goto("about:blank")
    page.evaluate(MOCK_JS)
    page.add_script_tag(content=gs)

    def post(b):
        return page.evaluate("b => window.__api('POST', b)", b)

    def get(p):
        return page.evaluate("p => window.__api('GET', p)", p)

    def prop(k, v=None):
        if v is None:
            return page.evaluate("k => Object.prototype.hasOwnProperty.call(window.__mock.props,k)?window.__mock.props[k]:null", k)
        page.evaluate("([k,v]) => { window.__mock.props[k]=v; }", [k, v])

    def props():
        return page.evaluate("() => Object.assign({}, window.__mock.props)")

    def photo_mode(m):
        page.evaluate("m => { window.__mock.photoMode = m; }", m)

    # 1) doGet
    r = get({})
    check(r == {"ok": True, "api": "v25", "compat": "v24"}, f"doGet 버전 응답 v25·compat v24 ({r})")

    # 2) 총괄 로그인 (1자 비밀번호)
    prop("V24_OWNER_PASSWORD", "7")
    r = post({"action": "login", "username": "soomedicare", "password": "7"})
    check(r.get("ok") is True and r.get("role") == "owner" and r.get("clinic") is None, "soomedicare + 1자 비번 로그인 OK")
    owner_tok = r.get("token", "")
    check(len(owner_tok) == 64, "소유자 세션 토큰 발급(64hex)")
    r = post({"action": "login", "username": "owner", "password": "7"})
    check(r.get("error") == "INVALID_PASSWORD", "기존 owner 아이디 로그인 차단")
    r = post({"action": "login", "username": "soomedicare", "password": "wrong"})
    check(r.get("error") == "INVALID_PASSWORD", "soomedicare 잘못된 비번 거부")
    r = post({"action": "login", "username": "SOOMEDICARE", "password": "7"})
    check(r.get("ok") is True and r.get("role") == "owner", "soomedicare 대문자 입력도 소문자 정규화 로그인 OK")
    prop("V24_OWNER_PASSWORD", "")
    r = post({"action": "login", "username": "soomedicare", "password": ""})
    check(r.get("error") == "INVALID_PASSWORD", "총괄 비번이 빈 값이면 로그인 불가")
    prop("V24_OWNER_PASSWORD", "7")

    # 3) 병원 설정 저장 (owner)
    for slug, name in [("kwangan", "광안참이비인후과"), ("busan", "부산 내과")]:
        r = post({"action": "saveConfig", "token": owner_tok, "clinic": slug, "data": clinic_data(name)})
        check(r.get("ok") is True, f"owner saveConfig {slug} OK")
    r = post({"action": "listClinics", "token": owner_tok})
    check(r.get("ok") and "kwangan" in r.get("clinics", []) and r.get("names", {}).get("kwangan") == "광안참이비인후과",
          "listClinics 에 kwangan·병원명 포함")
    r = get({"action": "getConfig", "clinic": "kwangan"})
    check(r.get("ok") and r.get("data", {}).get("clinic") == "광안참이비인후과", "공개 getConfig ?clinic=kwangan 유지")

    # 4) 계정 상태 (미발급)
    r = post({"action": "accountStatus", "token": owner_tok, "clinic": "kwangan"})
    check(r == {"ok": True, "ready": True, "active": False, "username": "clinic_kwangan", "custom": False},
          f"accountStatus 미발급 → username clinic_kwangan ({r})")
    r = post({"action": "accountStatus", "token": owner_tok, "clinic": "nosuch"})
    check(r.get("ok") is True and r.get("ready") is False, "accountStatus 미저장 병원 ready=false")

    # 5) 기존 랜덤 발급 + 하위 호환 로그인
    r = post({"action": "issue", "token": owner_tok, "clinic": "kwangan"})
    legacy_pw = r.get("password", "")
    check(r.get("ok") and r.get("username") == "clinic_kwangan" and len(legacy_pw) == 32, "issue 기존 방식: clinic_kwangan + 32자 랜덤 비번")
    r = post({"action": "login", "username": "clinic_kwangan", "password": legacy_pw})
    check(r.get("ok") is True and r.get("role") == "clinic" and r.get("clinic") == "kwangan", "기존 clinic_kwangan 로그인 하위 호환 OK")
    legacy_tok = r.get("token", "")
    r = post({"action": "accountStatus", "token": owner_tok, "clinic": "kwangan"})
    check(r.get("active") is True and r.get("username") == "clinic_kwangan" and r.get("custom") is False, "accountStatus 발급 후 active")

    # 6) 커스텀 아이디 지정 (대소문자·공백 정규화)
    r = post({"action": "setAccount", "token": owner_tok, "clinic": "kwangan", "username": "  KwAnGan  ", "password": "pw1"})
    check(r == {"ok": True, "username": "kwangan", "changed": True, "passwordChanged": True}, f"setAccount → 소문자 kwangan ({r})")
    r = post({"action": "login", "username": "clinic_kwangan", "password": legacy_pw})
    check(r.get("error") == "INVALID_PASSWORD", "커스텀 아이디 지정 후 기존 clinic_kwangan 로그인 비활성화")
    r = post({"action": "adminConfig", "token": legacy_tok, "clinic": "kwangan"})
    check(r.get("error") == "SESSION", "커스텀 지정 후 기존 clinic_ 계정 세션 무효화")
    r = post({"action": "login", "username": "KWANGAN", "password": "pw1"})
    check(r.get("ok") is True and r.get("user") == "kwangan" and r.get("clinic") == "kwangan", "kwangan 대문자 입력 로그인 OK")
    ng_tok = r.get("token", "")
    r = post({"action": "login", "username": "kwangan", "password": "wrong"})
    check(r.get("error") == "INVALID_PASSWORD", "kwangan 잘못된 비번 거부")
    r = post({"action": "accountStatus", "token": owner_tok, "clinic": "kwangan"})
    check(r.get("username") == "kwangan" and r.get("custom") is True and r.get("active") is True, "accountStatus 커스텀 아이디 반영")
    check(prop("V24_CLINIC_USER_kwangan") == "kwangan" and "V24_ACCOUNT_kwangan" not in props()
          and json.loads(prop("V24_USER_kwangan")).get("clinic") == "kwangan"
          and "hash" in json.loads(prop("V24_USER_kwangan")) and "password" not in json.loads(prop("V24_USER_kwangan")),
          "속성: V24_USER_<id> JSON{clinic,hash} · V24_CLINIC_USER_<clinic> · V24_ACCOUNT_ 삭제, 평문 비번 미저장")

    # 7) 같은 아이디로 비밀번호 변경 / 변경 없음
    r = post({"action": "setAccount", "token": owner_tok, "clinic": "kwangan", "username": "kwangan", "password": "pw2"})
    check(r.get("ok") and r.get("changed") is False and r.get("passwordChanged") is True, "같은 아이디 + 새 비번 → changed=false")
    r = post({"action": "adminConfig", "token": ng_tok, "clinic": "kwangan"})
    check(r.get("error") == "SESSION", "비밀번호 변경 후 기존 세션 무효화(rev)")
    r = post({"action": "login", "username": "kwangan", "password": "pw1"})
    check(r.get("error") == "INVALID_PASSWORD", "이전 비번으로 로그인 불가")
    r = post({"action": "login", "username": "kwangan", "password": "pw2"})
    check(r.get("ok") is True, "변경한 비번으로 로그인 OK")
    ng_tok = r.get("token", "")
    r = post({"action": "setAccount", "token": owner_tok, "clinic": "kwangan", "username": "kwangan", "password": ""})
    check(r.get("error") == "NO_CHANGE", "같은 아이디 + 빈 비번 → NO_CHANGE")

    # 8) 비번 비워 두고 아이디만 변경
    r = post({"action": "setAccount", "token": owner_tok, "clinic": "kwangan", "username": "kwangan2", "password": ""})
    check(r == {"ok": True, "username": "kwangan2", "changed": True, "passwordChanged": False},
          f"빈 비번으로 아이디만 변경 → 기존 비번 유지 ({r})")
    r = post({"action": "login", "username": "kwangan2", "password": "pw2"})
    check(r.get("ok") is True and r.get("clinic") == "kwangan", "아이디만 변경: 새 아이디 + 기존 비번 로그인 OK")
    kw_tok = r.get("token", "")
    r = post({"action": "login", "username": "kwangan", "password": "pw2"})
    check(r.get("error") == "INVALID_PASSWORD", "아이디만 변경: 이전 아이디 로그인 불가")
    r = post({"action": "adminConfig", "token": ng_tok, "clinic": "kwangan"})
    check(r.get("error") == "SESSION", "아이디 변경 후 이전 아이디 세션 무효화")
    check(prop("V24_USER_kwangan") is None and prop("V24_CLINIC_USER_kwangan") == "kwangan2", "속성: 이전 V24_USER_kwangan 삭제·역참조 갱신")

    # 9) 중복 차단
    r = post({"action": "setAccount", "token": owner_tok, "clinic": "busan", "username": "kwangan2", "password": "x"})
    check(r.get("error") == "USERNAME_TAKEN", "다른 병원 사용 중 아이디 → USERNAME_TAKEN")
    check(prop("V24_USER_busan") is None, "중복 차단 시 busan 매핑 미생성")

    # 10) 예약어·형식 차단
    for u, code in [("soomedicare", "RESERVED_USERNAME"), ("owner", "RESERVED_USERNAME"), ("all", "RESERVED_USERNAME"),
                    ("admin", "RESERVED_USERNAME"), ("clinic", "RESERVED_USERNAME"),
                    ("ab", "INVALID_USERNAME"), ("a" * 33, "INVALID_USERNAME"), ("한글아이디", "INVALID_USERNAME"),
                    ("bad name", "INVALID_USERNAME"), ("-abc", "INVALID_USERNAME"), ("abc@", "INVALID_USERNAME"),
                    ("", "INVALID_USERNAME")]:
        r = post({"action": "setAccount", "token": owner_tok, "clinic": "busan", "username": u, "password": "x"})
        check(r.get("error") == code, f"setAccount '{u[:20]}' → {code} (got {r.get('error')})")
    r = post({"action": "setAccount", "token": owner_tok, "clinic": "kwangan", "username": "clinic_kwangan", "password": "x"})
    check(r.get("error") == "RESERVED_USERNAME", "clinic_ 접두사 아이디(다른 이름) → RESERVED_USERNAME")
    for u in ["abc", "a" * 32, "busan_2026", "busan-care", "0busan"]:
        r = post({"action": "setAccount", "token": owner_tok, "clinic": "busan", "username": u, "password": "x"})
        check(r.get("ok") is True and r.get("username") == u, f"setAccount 유효 형식 '{u[:20]}' OK")
    # busan 계정은 마지막 '0busan' + 비번 'x' → 정리(정지)
    r = post({"action": "suspend", "token": owner_tok, "clinic": "busan"})
    check(r == {"ok": True}, "suspend busan OK")
    check("V24_USER_0busan" not in props() and "V24_CLINIC_USER_busan" not in props(), "suspend: 커스텀 매핑 삭제")

    # 11) 비밀번호 규칙
    r = post({"action": "setAccount", "token": owner_tok, "clinic": "busan", "username": "busancare", "password": ""})
    check(r.get("error") == "PASSWORD_REQUIRED", "계정 없는 병원 + 빈 비번 → PASSWORD_REQUIRED")
    r = post({"action": "setAccount", "token": owner_tok, "clinic": "busan", "username": "busancare", "password": "p" * 257})
    check(r.get("error") == "PASSWORD_TOO_LONG", "257자 비번 → PASSWORD_TOO_LONG")
    r = post({"action": "setAccount", "token": owner_tok, "clinic": "busan", "username": "busancare", "password": "z"})
    check(r.get("ok") is True and r.get("passwordChanged") is True, "1자 비번 허용(총괄 지정)")
    r = post({"action": "login", "username": "busancare", "password": "z"})
    check(r.get("ok") is True and r.get("clinic") == "busan", "busancare 1자 비번 로그인 OK")
    busan_tok = r.get("token", "")

    # 12) 권한 — 병원 계정은 계정 관리·타 병원 차단
    for act in ["accountStatus", "setAccount", "issue", "suspend"]:
        r = post({"action": act, "token": busan_tok, "clinic": "busan", "username": "x1x", "password": "x"})
        check(r.get("error") == "FORBIDDEN", f"병원 계정 {act} → FORBIDDEN")
    r = post({"action": "adminConfig", "token": busan_tok, "clinic": "kwangan"})
    check(r.get("error") == "FORBIDDEN", "병원 계정 타 병원 adminConfig → FORBIDDEN")
    r = post({"action": "saveConfig", "token": busan_tok, "clinic": "kwangan", "data": clinic_data("x")})
    check(r.get("error") == "FORBIDDEN", "병원 계정 타 병원 saveConfig → FORBIDDEN")
    r = post({"action": "adminConfig", "token": busan_tok, "clinic": "busan"})
    check(r.get("ok") is True, "병원 계정 자기 병원 adminConfig OK")
    r = post({"action": "listClinics", "token": busan_tok})
    check(r.get("clinics") == ["busan"], "병원 계정 listClinics 자기 병원만")

    # 13) suspend → 로그인 불가·상태 초기화
    r = post({"action": "adminConfig", "token": busan_tok, "clinic": "busan"})
    check(r.get("ok") is True, "suspend 전 busan 세션 유효")
    r = post({"action": "suspend", "token": owner_tok, "clinic": "busan"})
    check(r.get("ok") is True, "busan suspend")
    r = post({"action": "login", "username": "busancare", "password": "z"})
    check(r.get("error") == "INVALID_PASSWORD", "suspend 후 로그인 불가")
    r = post({"action": "adminConfig", "token": busan_tok, "clinic": "busan"})
    check(r.get("error") == "SESSION", "suspend 후 기존 세션 무효화")
    r = post({"action": "accountStatus", "token": owner_tok, "clinic": "busan"})
    check(r == {"ok": True, "ready": True, "active": False, "username": "clinic_busan", "custom": False},
          "suspend 후 accountStatus 기본 아이디로 복귀")

    # 14) 기존 legacy 계정 비번만 변경 (clinic_ 아이디 유지)
    r = post({"action": "issue", "token": owner_tok, "clinic": "busan"})
    lp = r.get("password", "")
    r = post({"action": "setAccount", "token": owner_tok, "clinic": "busan", "username": "clinic_busan", "password": "newlegacy"})
    check(r == {"ok": True, "username": "clinic_busan", "changed": False, "passwordChanged": True},
          "legacy 아이디 그대로 비번만 변경 OK")
    check(post({"action": "login", "username": "clinic_busan", "password": "newlegacy"}).get("ok") is True, "legacy 비번 변경 후 로그인 OK")
    check(post({"action": "login", "username": "clinic_busan", "password": lp}).get("error") == "INVALID_PASSWORD", "legacy 이전 비번 불가")
    # legacy 활성 + 빈 비번으로 아이디만 변경
    r = post({"action": "setAccount", "token": owner_tok, "clinic": "busan", "username": "busancare", "password": ""})
    check(r.get("ok") and r.get("changed") is True and r.get("passwordChanged") is False, "legacy → 커스텀 아이디만 변경(비번 유지)")
    check(post({"action": "login", "username": "busancare", "password": "newlegacy"}).get("ok") is True, "아이디만 변경 후 기존 비번 로그인 OK")
    check(post({"action": "login", "username": "clinic_busan", "password": "newlegacy"}).get("error") == "INVALID_PASSWORD", "커스텀 지정 후 clinic_busan 비활성화")
    r = post({"action": "login", "username": "busancare", "password": "newlegacy"})
    bs_tok = r.get("token", "")

    # 15) 커스텀 아이디 유지한 랜덤 재발급
    r = post({"action": "issue", "token": owner_tok, "clinic": "busan"})
    check(r.get("ok") and r.get("username") == "busancare" and len(r.get("password", "")) == 32,
          "커스텀 아이디 있는 병원 issue → 아이디 유지 + 32자 랜덤 비번")
    newp = r.get("password")
    check(post({"action": "login", "username": "busancare", "password": "newlegacy"}).get("error") == "INVALID_PASSWORD", "재발급 후 이전 비번 불가")
    check(post({"action": "login", "username": "busancare", "password": newp}).get("ok") is True, "재발급 새 비번 로그인 OK")
    check(post({"action": "adminConfig", "token": bs_tok, "clinic": "busan"}).get("error") == "SESSION", "재발급 후 이전 세션 무효화")

    # 16) 저장 안 된 병원 setAccount → SAVE_FIRST
    r = post({"action": "setAccount", "token": owner_tok, "clinic": "nosuch", "username": "someone", "password": "x"})
    check(r.get("error") == "SAVE_FIRST", "미저장 병원 setAccount → SAVE_FIRST")

    # 17) 통계·익명 이벤트 하위 호환
    r = post({"action": "logStat", "clinic": "kwangan", "lang": "ko", "symptoms": ["fatigue"], "courseId": "1", "courseName": "활력 코스", "packageId": "01", "contraindications": []})
    check(r.get("ok") is True, "logStat 비로그인 익명 기록 유지")
    r = post({"action": "getStats", "token": owner_tok, "clinic": "kwangan", "days": 30})
    check(r.get("ok") and r.get("stats", {}).get("total") == 1 and r.get("stats", {}).get("api") == "v25", "getStats owner 조회 + api v25")

    # 18) 소유자 비밀번호 변경 → 기존 owner 세션 무효화
    prop("V24_OWNER_PASSWORD", "new-owner-pw")
    check(post({"action": "listClinics", "token": owner_tok}).get("error") == "SESSION", "총괄 비번 변경 시 이전 owner 세션 무효화")
    r = post({"action": "login", "username": "soomedicare", "password": "new-owner-pw"})
    check(r.get("ok") is True and r.get("role") == "owner", "새 총괄 비번 로그인 OK")
    owner_tok = r.get("token", "")

    # 19) 사진 프록시
    print("-- 사진 프록시 --")
    r = post({"action": "photoProxyStatus", "token": owner_tok, "clinic": "kwangan"})
    check(r == {"ok": True, "configured": False, "url": ""}, f"프록시 미설정 photoProxyStatus ({r})")
    r = post({"action": "photoProxyCheck", "token": owner_tok, "clinic": "kwangan"})
    check(r.get("error") == "PHOTO_NOT_CONFIGURED", "미설정 photoProxyCheck → PHOTO_NOT_CONFIGURED")
    r = post({"action": "photoProxyUpload", "token": owner_tok, "clinic": "kwangan", "mime": "image/png", "bytes": PNG_B64})
    check(r.get("error") == "PHOTO_NOT_CONFIGURED", "미설정 photoProxyUpload → PHOTO_NOT_CONFIGURED")

    prop("PHOTO_WEBAPP_URL", PHOTO_URL)
    prop("PHOTO_UPLOAD_KEY", PHOTO_KEY)
    page.evaluate("k => { window.__mock.photoKey = k; }", PHOTO_KEY)

    r = post({"action": "photoProxyStatus", "token": owner_tok, "clinic": "kwangan"})
    check(r == {"ok": True, "configured": True, "url": PHOTO_URL}, f"photoProxyStatus configured=true·url ({r})")
    check(PHOTO_KEY not in json.dumps(r), "photoProxyStatus 응답에 키 없음")

    r = post({"action": "photoProxyStatus", "token": kw_tok, "clinic": "kwangan"})
    check(r.get("ok") is True and r.get("configured") is True and PHOTO_KEY not in json.dumps(r), "병원 계정 photoProxyStatus 허용·키 미노출")
    r = post({"action": "photoProxyStatus", "clinic": "kwangan"})
    check(r.get("error") == "SESSION", "세션 없는 photoProxyStatus 차단")

    page.evaluate("() => window.__mock.clearFetchCalls()")
    r = post({"action": "photoProxyCheck", "token": owner_tok, "clinic": "kwangan"})
    check(r == {"ok": True, "connected": True}, f"photoProxyCheck OK ({r})")
    calls = page.evaluate("() => window.__mock.fetchCalls")
    check(len(calls) == 1 and calls[0]["url"] == PHOTO_URL, "photoProxyCheck → UrlFetchApp 이 PHOTO_WEBAPP_URL 호출")
    c0 = calls[0]["opts"]
    pl = json.loads(c0["payload"])
    check(c0.get("method") == "post" and c0.get("contentType") == "application/json" and c0.get("muteHttpExceptions") is True,
          "UrlFetchApp 옵션 method post · contentType application/json · muteHttpExceptions")
    check(pl == {"action": "check", "key": PHOTO_KEY}, "PhotoDrive check 요청: {action:'check', key}")

    page.evaluate("() => window.__mock.clearFetchCalls()")
    r = post({"action": "photoProxyUpload", "token": owner_tok, "clinic": "kwangan", "mime": "image/png", "bytes": PNG_B64})
    check(r == {"ok": True, "photo": "12345678-1234-1234-1234-123456789abc.png",
                "url": PHOTO_URL + "?photo=12345678-1234-1234-1234-123456789abc.png"}, f"photoProxyUpload owner OK ({r})")
    check(PHOTO_KEY not in json.dumps(r), "photoProxyUpload 응답에 키 미노출")
    calls = page.evaluate("() => window.__mock.fetchCalls")
    pl = json.loads(calls[0]["opts"]["payload"])
    check(calls[0]["url"] == PHOTO_URL and pl == {"action": "upload", "key": PHOTO_KEY, "mime": "image/png", "bytes": PNG_B64},
          "PhotoDrive upload 요청: {action:'upload', key, mime, bytes} 스펙 일치")
    check(calls[0]["opts"].get("contentType") == "application/json" and calls[0]["opts"].get("method") == "post", "upload 도 POST JSON")

    # 클라이언트는 data URL·mimeType/dataBase64 별칭도 허용
    page.evaluate("() => window.__mock.clearFetchCalls()")
    r = post({"action": "photoProxyUpload", "token": kw_tok, "clinic": "kwangan", "mimeType": "image/png",
              "dataBase64": "data:image/png;base64," + PNG_B64})
    check(r.get("ok") is True, "병원 계정 자기 병원 photoProxyUpload OK (mimeType·dataBase64 별칭)")
    pl = json.loads(page.evaluate("() => window.__mock.fetchCalls")[0]["opts"]["payload"])
    check(pl.get("bytes") == PNG_B64 and pl.get("key") == PHOTO_KEY, "data URL 접두 제거 후 bytes 전달·키 주입")
    check(PHOTO_KEY not in json.dumps(r), "병원 계정 photoProxyUpload 응답에도 키 없음")

    # 타 병원 차단 / 세션 없음
    page.evaluate("() => window.__mock.clearFetchCalls()")
    r = post({"action": "photoProxyUpload", "token": kw_tok, "clinic": "busan", "mime": "image/png", "bytes": PNG_B64})
    check(r.get("error") == "FORBIDDEN", "병원 계정 타 병원 photoProxyUpload → FORBIDDEN")
    r = post({"action": "photoProxyCheck", "token": kw_tok, "clinic": "busan"})
    check(r.get("error") == "FORBIDDEN", "병원 계정 타 병원 photoProxyCheck → FORBIDDEN")
    r = post({"action": "photoProxyUpload", "clinic": "kwangan", "mime": "image/png", "bytes": PNG_B64})
    check(r.get("error") == "SESSION", "세션 없는 photoProxyUpload → SESSION")
    check(len(page.evaluate("() => window.__mock.fetchCalls")) == 0, "차단된 요청은 UrlFetchApp 미호출")

    # 형식 오류
    r = post({"action": "photoProxyUpload", "token": owner_tok, "clinic": "kwangan", "mime": "image/gif", "bytes": PNG_B64})
    check(r.get("error") == "TYPE", "허용 외 mime → TYPE")
    r = post({"action": "photoProxyUpload", "token": owner_tok, "clinic": "kwangan", "mime": "image/png", "bytes": "not base64!!"})
    check(r.get("error") == "TYPE", "비정상 bytes → TYPE")

    # PhotoDrive 응답 오류 전달
    photo_mode('auth')
    r = post({"action": "photoProxyCheck", "token": owner_tok, "clinic": "kwangan"})
    check(r.get("error") == "PHOTO_AUTH", "PhotoDrive AUTH → PHOTO_AUTH")
    r = post({"action": "photoProxyUpload", "token": owner_tok, "clinic": "kwangan", "mime": "image/png", "bytes": PNG_B64})
    check(r.get("error") == "PHOTO_AUTH", "PhotoDrive AUTH upload → PHOTO_AUTH")
    photo_mode('storage')
    r = post({"action": "photoProxyUpload", "token": owner_tok, "clinic": "kwangan", "mime": "image/png", "bytes": PNG_B64})
    check(r.get("error") == "STORAGE", "PhotoDrive STORAGE → STORAGE")
    photo_mode('badname')
    r = post({"action": "photoProxyUpload", "token": owner_tok, "clinic": "kwangan", "mime": "image/png", "bytes": PNG_B64})
    check(r.get("error") == "PHOTO_FAIL", "PhotoDrive 비정상 photo 이름 → PHOTO_FAIL")
    photo_mode('ok')
    # 키 불일치(서버에 등록된 키와 PhotoDrive UPLOAD_KEY 가 다른 경우)
    page.evaluate("k => { window.__mock.photoKey = k + '-other'; }", PHOTO_KEY)
    r = post({"action": "photoProxyCheck", "token": owner_tok, "clinic": "kwangan"})
    check(r.get("error") == "PHOTO_AUTH", "키 불일치 → PHOTO_AUTH")
    page.evaluate("k => { window.__mock.photoKey = k; }", PHOTO_KEY)

    page.close()


# ---------------------------------------------------------------------------
# C. admin.html UI — Python 모의 Apps Script 로 서빙
# ---------------------------------------------------------------------------
class V25MockApi:
    def __init__(self, proxy_configured=True):
        self.proxy = {"configured": proxy_configured, "url": PHOTO_URL if proxy_configured else "", "key": PHOTO_KEY}
        self.clinics = {
            "default": {"name": "수메디 클리닉 (샘플)", "data": clinic_data("수메디 클리닉 (샘플)"), "version": 1},
            "kwangan": {"name": "광안참이비인후과", "data": clinic_data("광안참이비인후과"), "version": 1},
            "busan": {"name": "부산 내과", "data": clinic_data("부산 내과"), "version": 1},
        }
        self.accounts = {"kwangan": {"custom": "kwangan", "password": "pw-start"}}
        self.old_server = False
        self.sessions = {}
        self.calls = []
        self.uploads = []
        self.stats = {"clinic": "kwangan", "days": 30, "total": 0, "flagsCount": 0, "bySymptom": [], "byCourse": [],
                      "byPackage": [], "byLang": [], "byFlag": [], "rangeFrom": "", "rangeTo": "",
                      "generatedAt": "2026-12-27 01:00:00", "api": "v25"}

    def _new_token(self):
        import secrets
        return secrets.token_hex(32)

    def _account_for(self, username):
        if username == "soomedicare":
            return {"user": "soomedicare", "role": "owner", "clinic": None, "pw": "owner-pw"}
        for slug, a in self.accounts.items():
            if not a:
                continue
            if a.get("custom"):
                if username == a["custom"]:
                    return {"user": username, "role": "clinic", "clinic": slug, "pw": a["password"]}
            elif username == "clinic_" + slug:
                return {"user": username, "role": "clinic", "clinic": slug, "pw": a["password"]}
        return None

    def _ok(self, route, obj):
        route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"},
                      body=json.dumps(obj, ensure_ascii=False))

    def handle(self, route):
        req = route.request
        url = req.url
        q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        if req.method == "GET":
            action = (q.get("action") or [""])[0]
            if action == "getConfig":
                cl = (q.get("clinic") or ["default"])[0]
                c = self.clinics.get(cl)
                self._ok(route, {"ok": True, "clinic": cl, "data": c["data"] if c else None,
                                 "updatedAt": "2026-12-27 01:00:00" if c else "", "version": c["version"] if c else 0})
                return
            if "photo=" in url:
                self._ok(route, {"ok": True, "bytes": PNG_B64})
                return
            self._ok(route, {"ok": True, "api": "v25", "compat": "v24"})
            return
        try:
            body = json.loads(req.post_data or "{}")
        except Exception:
            body = {}
        self.calls.append(body)
        action = body.get("action")
        if "token" not in body and action in ("check", "upload"):
            # 사진 전용 웹 앱(PhotoDrive.gs) 으로 가는 직접 요청(수동 입력 모드)
            if body.get("key") != PHOTO_KEY:
                self._ok(route, {"error": "AUTH"})
            elif action == "check":
                self._ok(route, {"ok": True})
            else:
                self._ok(route, {"ok": True, "photo": "11111111-2222-3333-4444-555555555555.png"})
            return
        if action == "login":
            acc = self._account_for(str(body.get("username", "")).strip().lower())
            if acc and acc["pw"] == body.get("password"):
                tok = self._new_token()
                self.sessions[tok] = acc
                self._ok(route, {"ok": True, "user": acc["user"], "role": acc["role"], "clinic": acc["clinic"],
                                 "token": tok, "expires": 9999999999999})
            else:
                self._ok(route, {"error": "INVALID_PASSWORD"})
            return
        sess = self.sessions.get(body.get("token"))
        if not sess:
            self._ok(route, {"ok": False, "error": "SESSION"})
            return
        owner = sess["role"] == "owner"
        clinic = body.get("clinic")
        if action == "logout":
            self._ok(route, {"ok": True})
            return
        if action == "listClinics":
            self._ok(route, {"ok": True, "clinics": list(self.clinics.keys()),
                             "names": {k: v["name"] for k, v in self.clinics.items()}})
            return
        if not owner and clinic != sess["clinic"]:
            self._ok(route, {"ok": False, "error": "FORBIDDEN"})
            return
        if action == "adminConfig":
            c = self.clinics.get(clinic)
            self._ok(route, {"ok": True, "clinic": clinic, "data": c["data"] if c else None,
                             "updatedAt": "2026-12-27 01:00:00", "version": c["version"] if c else 0})
            return
        if action == "getStats":
            self._ok(route, {"ok": True, "stats": self.stats})
            return
        if action == "saveConfig":
            c = self.clinics.setdefault(clinic, {"name": body.get("data", {}).get("clinic", clinic), "data": body.get("data"), "version": 0})
            c["data"] = body.get("data")
            c["name"] = c["data"].get("clinic", clinic)
            c["version"] += 1
            self._ok(route, {"ok": True, "clinic": clinic, "version": c["version"], "updatedAt": "2026-12-27 01:05:00"})
            return
        if action in ("accountStatus", "setAccount", "issue", "suspend"):
            if not owner or (self.old_server and action in ("setAccount", "photoProxyStatus", "photoProxyCheck", "photoProxyUpload")):
                self._ok(route, {"ok": False, "error": "FORBIDDEN"})
                return
            exists = clinic in self.clinics
            a = self.accounts.get(clinic)
            cur = (a.get("custom") if a and a.get("custom") else "clinic_" + clinic)
            if action == "accountStatus":
                self._ok(route, {"ok": True, "ready": exists, "active": bool(a), "username": cur,
                                 "custom": bool(a and a.get("custom"))})
                return
            if action == "suspend":
                self.accounts.pop(clinic, None)
                self._ok(route, {"ok": True})
                return
            if not exists:
                self._ok(route, {"ok": False, "error": "SAVE_FIRST"})
                return
            if action == "issue":
                import secrets
                pw = secrets.token_hex(16)
                custom = a.get("custom") if a else None
                self.accounts[clinic] = {"custom": custom, "password": pw}
                self._ok(route, {"ok": True, "username": custom or ("clinic_" + clinic), "password": pw})
                return
            # setAccount
            uname = str(body.get("username") or "").strip().lower()
            pw = body.get("password") or ""
            if not re.match(r"^[a-z0-9][a-z0-9_-]{2,31}$", uname):
                self._ok(route, {"ok": False, "error": "INVALID_USERNAME"})
                return
            if uname in ("soomedicare", "owner", "all", "admin", "clinic", "default") or uname.startswith("clinic_"):
                self._ok(route, {"ok": False, "error": "RESERVED_USERNAME"})
                return
            same = uname == cur
            if not same:
                for slug, other in self.accounts.items():
                    if slug != clinic and other and other.get("custom") == uname:
                        self._ok(route, {"ok": False, "error": "USERNAME_TAKEN"})
                        return
            if not pw and not a:
                self._ok(route, {"ok": False, "error": "PASSWORD_REQUIRED"})
                return
            if not pw and same:
                self._ok(route, {"ok": False, "error": "NO_CHANGE"})
                return
            newpw = pw or (a["password"] if a else "")
            self.accounts[clinic] = {"custom": uname, "password": newpw}
            self._ok(route, {"ok": True, "username": uname, "changed": not same, "passwordChanged": bool(pw)})
            return
        if action == "photoProxyStatus":
            self._ok(route, {"ok": True, "configured": self.proxy["configured"], "url": self.proxy["url"]})
            return
        if action == "photoProxyCheck":
            if not self.proxy["configured"]:
                self._ok(route, {"ok": False, "error": "PHOTO_NOT_CONFIGURED"})
            else:
                self._ok(route, {"ok": True, "connected": True})
            return
        if action == "photoProxyUpload":
            if not self.proxy["configured"]:
                self._ok(route, {"ok": False, "error": "PHOTO_NOT_CONFIGURED"})
                return
            self.uploads.append({"mime": body.get("mime"), "bytes": body.get("bytes")})
            name = "12345678-1234-1234-1234-%012x" % (len(self.uploads))
            self._ok(route, {"ok": True, "photo": name + ".png", "url": self.proxy["url"] + "?photo=" + name + ".png"})
            return
        self._ok(route, {"ok": False, "error": "UNKNOWN_ACTION"})


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve(directory):
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(QuietHandler, directory=str(directory)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, "http://127.0.0.1:%d" % httpd.server_address[1]


def part_c_ui(browser):
    print("== C. admin.html UI 검증 (Chromium · 모의 v25 서버) ==")
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="ivc-v25-"))
    for f in ROOT.iterdir():
        if f.is_file():
            shutil.copy2(f, tmp / f.name)
    tiny = OUT / "tiny-logo.png"
    Image.new("RGB", (64, 64), (232, 118, 106)).save(tiny)
    httpd, base = serve(tmp)

    def new_ctx(viewport, mock):
        ctx = browser.new_context(viewport=viewport)
        ctx.route("**/script.google.com/**", mock.handle)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)))
        page.on("console", lambda m: errs.append("CONSOLE " + m.text) if m.type == "error" else None)
        page.on("dialog", lambda d: d.accept())
        return ctx, page, errs

    # ---------- C1. 프록시 설정된 상태 ----------
    mock = V25MockApi(proxy_configured=True)
    ctx, page, errs = new_ctx({"width": 1280, "height": 900}, mock)
    page.goto(base + "/admin.html")
    page.wait_for_selector("#loginView", state="visible")
    login_txt = page.locator("#loginView").inner_text()
    check("soomedicare" in login_txt and "직접 지정" in login_txt, "로그인 화면: 총괄 아이디 soomedicare 안내 문구")
    page.screenshot(path=str(OUT / "01-login-owner-hint.png"))

    # 총괄 로그인
    page.fill("#loginId", "soomedicare")
    page.fill("#loginPassword", "owner-pw")
    page.click("#loginBtn")
    page.wait_for_selector("#editorView", state="visible")
    page.wait_for_timeout(600)
    check(page.locator("#accountPanel").is_visible(), "총괄 로그인 후 #accountPanel 표시")
    check(page.locator("#userLabel").inner_text() == "soomedicare", "로그인 사용자 soomedicare 표시")
    check("[수메디 클리닉 (샘플)] 원격 저장" == page.locator("#cfgSaveRemote").inner_text(),
          f"저장 바: default 병원명 라벨 ({page.locator('#cfgSaveRemote').inner_text()})")

    # 병원 전환 → kwangan
    page.select_option("#clinicSelect", "kwangan")
    page.wait_for_timeout(800)
    check(page.locator("#accountId").inner_text() == "kwangan", f"#accountId 서버 커스텀 아이디 반영 ({page.locator('#accountId').inner_text()})")
    check(page.locator("#accountUsername").input_value() == "kwangan", "#accountUsername 현재 아이디로 채워짐")
    check(page.locator("#accountStatus").inner_text() == "사용 중", "계정 상태 '사용 중'")
    check(page.locator("#issueAccount").inner_text() == "비밀번호 랜덤 발급", "issue 버튼 라벨 동적('비밀번호 랜덤 발급')")
    check(page.locator("#cfgSaveRemote").inner_text() == "[광안참이비인후과] 원격 저장",
          f"저장 바: 병원 전환 시 [광안참이비인후과] 원격 저장 ({page.locator('#cfgSaveRemote').inner_text()})")
    check("btn--primary" in page.locator("#cfgSaveRemote").get_attribute("class"), "저장 바: 원격 저장 btn--primary")
    check("btn--primary" not in page.locator("#cfgSaveLocal").get_attribute("class")
          and "btn--ghost" in page.locator("#cfgSaveLocal").get_attribute("class"), "저장 바: 이 기기에 저장 ghost 스타일")

    # 병원명 입력 변경 → 즉시 라벨 갱신
    page.fill("#cfgClinic", "광안 우리의원")
    page.wait_for_timeout(150)
    check(page.locator("#cfgSaveRemote").inner_text() == "[광안 우리의원] 원격 저장",
          f"저장 바: 병원명 입력 즉시 갱신 ({page.locator('#cfgSaveRemote').inner_text()})")
    # 긴 이름은 12자 제한 + 말줄임
    page.fill("#cfgClinic", "아주아주아주아주아주긴이름의원")
    page.wait_for_timeout(100)
    long_label = page.locator("#cfgSaveRemote").inner_text()
    check(long_label.startswith("[") and "…] 원격 저장" in long_label, f"저장 바: 긴 병원명 말줄임 ({long_label})")
    page.fill("#cfgClinic", "광안참이비인후과")
    page.wait_for_timeout(100)

    # 스크린샷: 계정 패널 (데스크톱)
    page.locator("#accountPanel").scroll_into_view_if_needed()
    page.wait_for_timeout(200)
    page.screenshot(path=str(OUT / "02-account-panel-desktop.png"))
    page.locator("#accountPanel").screenshot(path=str(OUT / "02b-account-panel-crop.png"))
    # 저장 바 스크린샷
    page.screenshot(path=str(OUT / "03-savebar-desktop.png"))

    # 비밀번호 보기/숨기기
    page.fill("#accountPassword", "secret123")
    check(page.locator("#accountPassword").get_attribute("type") == "password", "비밀번호 기본 숨김(type=password)")
    page.click("#toggleAccountPassword")
    check(page.locator("#accountPassword").get_attribute("type") == "text" and page.locator("#toggleAccountPassword").inner_text() == "숨기기",
          "보기 토글 → type=text · 버튼 숨기기")
    page.screenshot(path=str(OUT / "04-account-password-visible.png"))
    page.click("#toggleAccountPassword")
    check(page.locator("#accountPassword").get_attribute("type") == "password", "숨기기 토글 복귀")

    # 비번만 변경 (아이디 그대로)
    page.fill("#accountUsername", "kwangan")
    page.fill("#accountPassword", "new-pw-01")
    page.click("#saveAccount")
    page.wait_for_timeout(500)
    check(page.locator("#toast").inner_text() == "비밀번호를 변경했어요", f"비번만 변경 토스트 ({page.locator('#toast').inner_text()})")
    last = [c for c in mock.calls if c.get("action") == "setAccount"][-1]
    check(last.get("action") == "setAccount" and last.get("username") == "kwangan" and last.get("password") == "new-pw-01"
          and last.get("clinic") == "kwangan" and "token" in last, "setAccount 요청: 세션 토큰·clinic·username·password 전달")
    check(page.locator("#accountPassword").input_value() == "", "저장 후 비밀번호 입력칸 비움")
    check(mock.accounts["kwangan"]["password"] == "new-pw-01", "서버 계정 비번 갱신됨")

    # 아이디 + 비번 변경
    page.fill("#accountUsername", "KWANGAN_2026")
    page.fill("#accountPassword", "abc")
    page.click("#saveAccount")
    page.wait_for_timeout(500)
    check(page.locator("#toast").inner_text() == "아이디·비밀번호를 변경했어요", f"아이디·비번 변경 토스트 ({page.locator('#toast').inner_text()})")
    check(page.locator("#accountId").inner_text() == "kwangan_2026", f"#accountId 새 아이디 갱신 ({page.locator('#accountId').inner_text()})")
    check(page.locator("#accountUsername").input_value() == "kwangan_2026", "아이디 입력칸 새 아이디로 갱신")

    # 빈 비번 + 아이디 변경 → 아이디만 변경
    page.fill("#accountUsername", "kwangan2")
    page.fill("#accountPassword", "")
    page.click("#saveAccount")
    page.wait_for_timeout(500)
    check(page.locator("#toast").inner_text() == "아이디를 변경했어요 — 비밀번호는 그대로입니다",
          f"아이디만 변경 토스트 ({page.locator('#toast').inner_text()})")
    check(mock.accounts["kwangan"]["password"] == "abc" and mock.accounts["kwangan"]["custom"] == "kwangan2", "서버: 비번 유지 + 아이디만 변경")

    # 바꿀 내용 없음 (클라이언트 가드)
    page.fill("#accountPassword", "")
    page.click("#saveAccount")
    page.wait_for_timeout(250)
    check("바꿀 내용이 없어요" in page.locator("#toast").inner_text(), "아이디·비번 모두 그대로 → 클라이언트 안내")

    # 예약어 오류
    page.fill("#accountUsername", "soomedicare")
    page.fill("#accountPassword", "x")
    page.click("#saveAccount")
    page.wait_for_timeout(500)
    check("사용할 수 없는 아이디예요" in page.locator("#toast").inner_text(),
          f"RESERVED_USERNAME 한국어 안내 ({page.locator('#toast').inner_text()})")

    # 형식 오류
    page.fill("#accountUsername", "가나다")
    page.fill("#accountPassword", "x")
    page.click("#saveAccount")
    page.wait_for_timeout(500)
    check("영문 소문자·숫자·_ - 로 3~32자" in page.locator("#toast").inner_text(),
          f"INVALID_USERNAME 한국어 안내 ({page.locator('#toast').inner_text()})")

    # 중복 오류 → busan 에서 kwangan2 시도: 먼저 busan 으로 전환
    page.select_option("#clinicSelect", "busan")
    page.wait_for_timeout(800)
    check(page.locator("#accountId").inner_text() == "clinic_busan" and page.locator("#accountStatus").inner_text() == "미발급 또는 정지",
          f"busan(미발급) 상태 표시 ({page.locator('#accountId').inner_text()} / {page.locator('#accountStatus').inner_text()})")
    check(page.locator("#cfgSaveRemote").inner_text() == "[부산 내과] 원격 저장", f"저장 바: [부산 내과] 원격 저장 ({page.locator('#cfgSaveRemote').inner_text()})")
    page.fill("#accountUsername", "kwangan2")
    page.fill("#accountPassword", "x")
    page.click("#saveAccount")
    page.wait_for_timeout(500)
    check("다른 병원이 이미 쓰고 있는 아이디" in page.locator("#toast").inner_text(),
          f"USERNAME_TAKEN 한국어 안내 ({page.locator('#toast').inner_text()})")
    # 빈 비번으로 새 계정 → PASSWORD_REQUIRED
    page.fill("#accountUsername", "busan_care")
    page.fill("#accountPassword", "")
    page.click("#saveAccount")
    page.wait_for_timeout(500)
    check("새 비밀번호를 입력해 주세요" in page.locator("#toast").inner_text(),
          f"PASSWORD_REQUIRED 한국어 안내 ({page.locator('#toast').inner_text()})")
    # 정상 지정
    page.fill("#accountUsername", "busan_care")
    page.fill("#accountPassword", "b1")
    page.click("#saveAccount")
    page.wait_for_timeout(500)
    check(page.locator("#accountId").inner_text() == "busan_care" and page.locator("#accountStatus").inner_text() == "사용 중",
          "busan 커스텀 아이디 지정 성공")

    # 랜덤 발급 (커스텀 아이디 유지)
    page.click("#issueAccount")
    page.wait_for_timeout(500)
    issued = page.locator("#newPassword").input_value()
    check(page.locator("#issued").is_visible() and len(issued) == 32 and mock.accounts["busan"]["custom"] == "busan_care"
          and mock.accounts["busan"]["password"] == issued, "비밀번호 랜덤 발급: 32자 표시 · 커스텀 아이디 유지 · 서버 반영")
    hint = page.locator("#issuedHint").inner_text()
    check("busan_care" in hint, f"발급 결과 안내에 아이디 표시 ({hint})")
    page.screenshot(path=str(OUT / "05-account-issued.png"))
    # 정지
    page.click("#stopAccount")
    page.wait_for_timeout(500)
    check(page.locator("#accountId").inner_text() == "clinic_busan" and page.locator("#accountStatus").inner_text() == "미발급 또는 정지",
          "계정 정지 후 기본 아이디·미발급 상태로 복귀")
    check(page.locator("#toast").inner_text() == "계정을 정지했어요", f"정지 토스트 ({page.locator('#toast').inner_text()})")

    # ----- 사진 프록시 UI (configured=true) -----
    page.click("#photoStorage summary")
    page.wait_for_timeout(250)
    check(page.locator("#driveProxyNote").is_visible(), "프록시 상태 문구 표시")
    check(page.locator("#driveProxyNote").inner_text() == "서버에 사진 키가 안전하게 저장됨 (재입력 불필요)",
          f"프록시 문구 정확히 일치 ({page.locator('#driveProxyNote').inner_text()})")
    check(page.locator("#driveUrlField").is_hidden() and page.locator("#driveKeyField").is_hidden() and page.locator("#driveOff").is_hidden(),
          "프록시 모드: URL·키 입력칸·연결 해제 숨김")
    st = page.locator("#driveStatus").inner_text()
    check("연결됨" in st and "키 재입력 불필요" in st, f"프록시 연결 상태 문구 ({st})")
    page.locator("#photoStorage").scroll_into_view_if_needed()
    page.wait_for_timeout(150)
    page.screenshot(path=str(OUT / "06-photo-proxy-config.png"))
    page.locator("#photoStorage").screenshot(path=str(OUT / "06b-photo-proxy-crop.png"))
    # 연결 확인 버튼 → photoProxyCheck
    page.click("#driveCheck")
    page.wait_for_timeout(400)
    check(mock.calls[-1].get("action") == "photoProxyCheck" and mock.calls[-1].get("clinic") == "busan",
          "연결 확인 → photoProxyCheck(clinic=busan)")
    check("연결됨" in page.locator("#driveStatus").inner_text(), "photoProxyCheck 후 연결됨 표시")
    # 프록시 업로드 (로고 선택)
    page.set_input_files("#cfgLogo", str(tiny))
    page.wait_for_timeout(1200)
    up = [c for c in mock.calls if c.get("action") == "photoProxyUpload"]
    check(len(up) == 1 and up[0].get("clinic") == "busan" and up[0].get("mime") == "image/png" and len(up[0].get("bytes", "")) > 20,
          f"로고 선택 → photoProxyUpload 호출(clinic·mime·bytes) ({len(up)})")
    check(len(mock.uploads) == 1, "모의 서버가 프록시 업로드 1건 수신")
    logo_val = page.evaluate("() => { try { var d=JSON.parse(localStorage.getItem('ivc.data.busan')||'null'); return ''; } catch(e){ return ''; } }")
    # 초안(draft)에 원격 URL 반영됐는지 — 저장 전이므로 DOM 대신 토스트/상태 확인
    check("사진 업로드 완료" in page.locator("#toast").inner_text() or "원격 저장" in page.locator("#toast").inner_text(),
          f"프록시 업로드 완료 토스트 ({page.locator('#toast').inner_text()})")
    # 페이지 어디에도 PHOTO_KEY 문자열이 없어야 함
    html = page.content()
    check(PHOTO_KEY not in html, "브라우저 화면·DOM·요청 어디에도 사진 키 평문 없음")
    ls = page.evaluate("() => JSON.stringify(localStorage)")
    check(PHOTO_KEY not in ls, "localStorage 에 사진 키 없음")
    check(PHOTO_KEY not in json.dumps(mock.calls), "브라우저가 서버로 보낸 요청 본문에 사진 키 없음")

    # 모바일 레이아웃: 계정 패널·저장 바 겹침 확인
    ctx.close()
    mock_m = V25MockApi(proxy_configured=True)
    ctx2, page2, errs2 = new_ctx({"width": 390, "height": 844}, mock_m)
    page2.goto(base + "/admin.html")
    page2.wait_for_selector("#loginView", state="visible")
    page2.fill("#loginId", "soomedicare")
    page2.fill("#loginPassword", "owner-pw")
    page2.click("#loginBtn")
    page2.wait_for_selector("#editorView", state="visible")
    page2.wait_for_timeout(700)
    page2.select_option("#clinicSelect", "kwangan")
    page2.wait_for_timeout(900)
    page2.screenshot(path=str(OUT / "07-mobile-top.png"))
    page2.locator("#accountPanel").scroll_into_view_if_needed()
    page2.wait_for_timeout(250)
    page2.locator("#accountPanel").screenshot(path=str(OUT / "07b-mobile-account-panel.png"))
    page2.screenshot(path=str(OUT / "07c-mobile-account-panel-full.png"))
    # 저장 바 두 버튼 겹침 검사 (viewport 기준)
    boxes = page2.evaluate("""() => {
      const r = s => { const b = document.querySelector(s).getBoundingClientRect(); return {x:b.x,y:b.y,w:b.width,h:b.height,right:b.right,bottom:b.bottom}; };
      return {remote:r('#cfgSaveRemote'), local:r('#cfgSaveLocal'), bar:r('#savebar'), sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth};
    }""")
    overlap = not (boxes["remote"]["right"] <= boxes["local"]["x"] + 0.5 or boxes["local"]["right"] <= boxes["remote"]["x"] + 0.5
                   or boxes["remote"]["bottom"] <= boxes["local"]["y"] + 0.5 or boxes["local"]["bottom"] <= boxes["remote"]["y"] + 0.5)
    check(not overlap, f"모바일 저장 바 두 버튼 겹침 없음 ({boxes['remote']} / {boxes['local']})")
    check(boxes["remote"]["right"] <= boxes["bar"]["right"] + 0.5 and boxes["local"]["right"] <= boxes["bar"]["right"] + 0.5,
          "모바일 저장 바 버튼이 화면 밖으로 넘치지 않음")
    check(boxes["sw"] <= boxes["cw"] + 1, f"모바일 가로 스크롤 없음 (scrollWidth {boxes['sw']} ≤ clientWidth {boxes['cw']})")
    check(page2.locator("#cfgSaveRemote").inner_text() == "[광안참이비인후과] 원격 저장",
          f"모바일 저장 바 라벨 ({page2.locator('#cfgSaveRemote').inner_text()})")
    # 계정 패널 내부 요소 겹침/넘침 검사
    acc = page2.evaluate("""() => {
      const panel = document.querySelector('#accountPanel').getBoundingClientRect();
      const out = [];
      document.querySelectorAll('#accountPanel input, #accountPanel button').forEach(el => {
        if (el.hidden || el.closest('[hidden]')) return;
        const b = el.getBoundingClientRect();
        if (b.width === 0) return;
        if (b.right > panel.right + 1 || b.left < panel.left - 1) out.push(el.id || el.tagName);
      });
      return out;
    }""")
    check(acc == [], f"모바일 계정 패널 요소 패널 밖 넘침 없음 ({acc})")
    ctx2.close()

    # ---------- C2. 프록시 미설정(수동 입력 폴백) ----------
    mock2 = V25MockApi(proxy_configured=False)
    ctx3, page3, errs3 = new_ctx({"width": 1280, "height": 900}, mock2)
    page3.goto(base + "/admin.html")
    page3.wait_for_selector("#loginView", state="visible")
    page3.fill("#loginId", "soomedicare")
    page3.fill("#loginPassword", "owner-pw")
    page3.click("#loginBtn")
    page3.wait_for_selector("#editorView", state="visible")
    page3.wait_for_timeout(700)
    page3.select_option("#clinicSelect", "kwangan")
    page3.wait_for_timeout(800)
    page3.click("#photoStorage summary")
    page3.wait_for_timeout(250)
    check(page3.locator("#driveProxyNote").is_hidden(), "프록시 미설정: 서버 저장 문구 숨김")
    check(page3.locator("#driveUrlField").is_visible() and page3.locator("#driveKeyField").is_visible(),
          "프록시 미설정: 수동 URL·키 입력칸 그대로 사용 가능")
    check(page3.locator("#driveStatus").inner_text() == "현재 시트 압축 저장 방식입니다.", "프록시 미설정: 기본 상태 문구")
    page3.fill("#driveUrl", PHOTO_URL)
    page3.fill("#driveKey", PHOTO_KEY)
    page3.wait_for_timeout(100)
    check("원본 저장용 키를 입력하고 연결해 주세요" in page3.locator("#driveStatus").inner_text(), "수동 모드: 키 입력 안내 문구")
    page3.click("#driveCheck")
    page3.wait_for_timeout(600)
    check("연결됨" in page3.locator("#driveStatus").inner_text(), f"수동 모드 연결 확인 → 연결됨 ({page3.locator('#driveStatus').inner_text()})")
    page3.screenshot(path=str(OUT / "08-photo-manual-fallback.png"))
    # 구 V24 서버(버전 4)에 새 admin.html 이 붙었을 때: setAccount 가 FORBIDDEN → V25 배포 안내
    mock2.old_server = True
    page3.fill("#accountUsername", "kwangan_new")
    page3.fill("#accountPassword", "x1")
    page3.click("#saveAccount")
    page3.wait_for_timeout(500)
    check("V25 서버" in page3.locator("#toast").inner_text(), f"구 V24 서버에서 setAccount 거부 시 V25 배포 안내 ({page3.locator('#toast').inner_text()})")
    ctx3.close()

    check(errs == [], f"C1 콘솔/페이지 에러 0건 ({errs[:3]})")
    check(errs2 == [], f"C-모바일 콘솔/페이지 에러 0건 ({errs2[:3]})")
    check(errs3 == [], f"C2 콘솔/페이지 에러 0건 ({errs3[:3]})")
    httpd.shutdown()


def main():
    part_a_static()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        part_b_server(browser)
        part_c_ui(browser)
        browser.close()
    print()
    if failures:
        print(f"FAILED {len(failures)} 건:")
        for f in failures:
            print(" - " + f)
        sys.exit(1)
    print("ALL PASS · 스크린샷:", OUT)


if __name__ == "__main__":
    main()
