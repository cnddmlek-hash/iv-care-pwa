"""v32 검증 — 관리자 자동 임시 초안(드래프트) · 세션 만료 보호 · 창 닫기 보호.

A. 정적 점검 — sw.js CACHE iv-care-v32, admin.html v32 요소(임시 초안 저장·복구 배너·만료 보호·beforeunload·로그아웃 확인),
   config.js·Code.gs·server-v25·core.js·index.html·i18n.js·consent-doc.js 무수정(v31 19aaee1 대비),
   v28~v31 회귀 요소 유지, server-v25 세션 만료 2시간(7200000ms) 확인
B. admin.html 동작 (Playwright · 모의 Apps Script · 실제 원격 저장 버튼 클릭 안 함)
   ① 입력·클릭 편집 후 디바운스 자동 임시 저장(ivc.draft) · 아직 저장본(ivc.data)에는 반영 안 됨
   ② beforeunload: dirty 일 때 새로고침 확인창 · 저장 완료 후에는 확인창 없음
   ① 재로그인 후 복구 배너 → 「초안 복구」 → 값 복원 → 「이 기기에 저장」 → 초안 삭제
   ③ 「버리기」 → 확인 후 초안 삭제 · 저장본 유지
   ② SESSION 오류(apiPost) 만료 → 초안 보존 · 로그인 화면 안내 · 재로그인 후 배너 → 복구
   ② 직접 로그아웃: dirty confirm(취소→유지 / 확인→임시 초안 보관) · 로그인 화면 안내
   멀티병원: 병원별 키(ivc.draft.<clinic>) · 병원 전환 시 초안 배너
   v28~v31 회귀: 포함 제품 추가(v28) · 배합금기 안내(v29·v30) · 증상 추가/삭제(v31) · 설정 저장에 conditions/patterns 포함
   모바일 390px 가로 넘침 0 · 콘솔/페이지 에러 0 · saveConfig 호출 0
C. expires 도달(setInterval 15초) 만료 → 초안 보존 → 재로그인 배너 → 버리기
D. 모바일 390px — 로그인 만료 안내 배너 · 초안 복구 배너 가로 넘침 0 · 복구·저장 · 에러 0
E. index.html 회귀 스모크 — 기본 설정으로 환자 화면 정상 로드 · 에러 0

usage: LD_LIBRARY_PATH=/workspace/.libdeps/root/usr/lib/x86_64-linux-gnu \\
       python3 tools/verify-v32.py [out_dir]
"""
import functools
import http.server
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse

from playwright.sync_api import sync_playwright

SRC_ROOT = pathlib.Path(__file__).resolve().parents[1]
ROOT = pathlib.Path(tempfile.mkdtemp(prefix="ivc-v32-"))
for _f in SRC_ROOT.iterdir():
    if _f.is_file():
        shutil.copy2(_f, ROOT / _f.name)
(ROOT / "config.js").write_text("window.IVC_CONFIG = { syncUrl: '' };\n", encoding="utf-8")
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path("/workspace/work/verify-v32")
OUT.mkdir(parents=True, exist_ok=True)

V31_REF = "19aaee1"
LOGOUT_CONFIRM = "저장되지 않은 변경 내용이 있어요. 로그아웃하면 임시 초안으로 보관돼요. 로그아웃할까요?"
BANNER_HEAD = "저장되지 않은 작성 중 초안이 있어요"
LOGIN_NOTE_EXPIRED = "세션이 만료돼 자동 로그아웃됐어요"

failures = []


def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        failures.append(msg)


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve(directory):
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(QuietHandler, directory=str(directory)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, "http://127.0.0.1:%d" % httpd.server_address[1]


def git_show(ref, name):
    return subprocess.run(["git", "show", ref + ":" + name], cwd=str(SRC_ROOT),
                          capture_output=True, text=True, check=True).stdout


# ---------------------------------------------------------------------------
# A. 정적 점검
# ---------------------------------------------------------------------------
def part_a_static():
    print("== A. 정적 점검 ==")
    sw = (SRC_ROOT / "sw.js").read_text(encoding="utf-8")
    check("var CACHE = 'iv-care-v32';" in sw, "sw.js: CACHE = iv-care-v32")
    check("iv-care-v31" not in sw, "sw.js: iv-care-v31 문자열 없음")
    for name in ("config.js", "Code.gs", "server-v25/ClinicServerV25.gs", "core.js", "index.html",
                 "i18n.js", "consent-doc.js", "photos.js", "consent-store.js", "manifest.json"):
        try:
            head = git_show(V31_REF, name)
            now = (SRC_ROOT / name).read_text(encoding="utf-8")
            check(head == now, f"{name}: v31 대비 변경 없음 — 서버 재배포 불필요")
        except Exception as e:  # noqa: BLE001
            print(f"SKIP {name} 비교 불가: {e}")

    srv = (SRC_ROOT / "server-v25/ClinicServerV25.gs").read_text(encoding="utf-8")
    check("var token=secret24_(),expires=Date.now()+7200000;" in srv,
          "server-v25: 세션 만료 = 로그인 후 2시간(7200000ms) 고정 · 갱신 없음")
    check("cache.put('session.'+token" in srv and ",7200);" in srv,
          "server-v25: 세션 캐시 TTL 7200초(2시간)")

    adm = (SRC_ROOT / "admin.html").read_text(encoding="utf-8")
    for needle, label in [
        ("var DRAFT_DEBOUNCE = 400;", "admin.html: 디바운스 400ms 상수"),
        ("function draftKeyFor(slug)", "admin.html: 병원별 초안 키 draftKeyFor() (ivc.draft / ivc.draft.<clinic>)"),
        ("return slug === 'default' ? 'ivc.draft' : 'ivc.draft.' + slug;", "admin.html: 초안 키 — default=ivc.draft · 병원별=ivc.draft.<clinic>"),
        ("function saveDraftNow(force)", "admin.html: saveDraftNow() 임시 초안 저장"),
        ("function scheduleDraftSave()", "admin.html: scheduleDraftSave() 디바운스 예약"),
        ("function markDirty()", "admin.html: markDirty() 편집 표시"),
        ("function clearDraft()", "admin.html: clearDraft() 저장 성공 시 초안 삭제"),
        ("function showDraftBannerIfAny()", "admin.html: showDraftBannerIfAny() 복구 배너 판정"),
        ("function restoreDraft()", "admin.html: restoreDraft() 초안 복구"),
        ("function discardDraft()", "admin.html: discardDraft() 초안 버리기"),
        ("id=\"draftBanner\"", "admin.html: 편집 화면 상단 초안 배너 #draftBanner"),
        ("id=\"draftRestore\"", "admin.html: '초안 복구' 버튼 #draftRestore"),
        ("id=\"draftDiscard\"", "admin.html: '버리기' 버튼 #draftDiscard"),
        ("id=\"loginDraftNote\"", "admin.html: 로그인 화면 만료·초안 안내 #loginDraftNote"),
        ("'저장되지 않은 작성 중 초안이 있어요 (' + fullTimeLabel(new Date(d.savedAt || Date.now())) + ' 저장). 불러올까요?'",
         "admin.html: 배너 문구 — 저장되지 않은 작성 중 초안(저장 시각)이 있어요. 불러올까요?"),
        ("초안 복구", "admin.html: '초안 복구' 문구"),
        ("버리기", "admin.html: '버리기' 문구"),
        ("세션이 만료돼 자동 로그아웃됐어요", "admin.html: 만료 안내 — 세션이 만료돼 자동 로그아웃됐어요"),
        ("다시 로그인하면 그대로 복구할 수 있어요", "admin.html: 만료 안내 — 다시 로그인하면 그대로 복구할 수 있어요"),
        ("작성 중이던 내용은 이 기기에 임시 저장돼 있어요", "admin.html: 만료 안내 — 이 기기에 임시 저장돼 있어요"),
        ("SS.set('ivc.expired'", "admin.html: 만료 표시 sessionStorage ivc.expired"),
        ("if (expired){\n      /* 세션 만료: 편집 화면을 닫기 전에 현재 draft 를 이 기기 임시 초안에 무조건 보관 */\n      saveDraftNow(true);",
         "admin.html: lockScreen(만료) — 화면 닫기 전 saveDraftNow(true) 먼저"),
        ("if(response.error==='SESSION' && before && !logoutPending)lockScreen('expired');",
         "admin.html: apiPost SESSION → lockScreen('expired') (초안 저장 포함)"),
        ("if(identity && Date.now()>=identity.expires)lockScreen('expired');",
         "admin.html: setInterval expires 도달 → lockScreen('expired')"),
        ("window.addEventListener('pageshow',function(e){if(e.persisted)lockScreen('expired');});",
         "admin.html: pageshow(bfcache) → lockScreen('expired')"),
        (LOGOUT_CONFIRM, "admin.html: 로그아웃 dirty confirm 문구"),
        ("window.addEventListener('beforeunload', function (e){", "admin.html: beforeunload 보호"),
        ("if (!dirty || $('#editorView').hidden) return;\n    saveDraftNow();\n    e.preventDefault();\n    e.returnValue = '';",
         "admin.html: beforeunload — dirty 일 때 기본 확인창 + 임시 초안 플러시"),
        ("$('#draftRestore').addEventListener('click', restoreDraft);", "admin.html: 「초안 복구」 핸들러 연결"),
        ("$('#draftDiscard').addEventListener('click', discardDraft);", "admin.html: 「버리기」 핸들러 연결"),
        ("if (b.hasAttribute('data-color') || b.id === 'cfgLogoDel' || b.id === 'bgDelete' || b.hasAttribute('data-slide')",
         "admin.html: 클릭 편집(색상·로고삭제·배경삭제·광고삭제·이전설정-restore) → markDirty"),
        ("var MUTATE_BTNS = ['data-add','data-del','data-up','data-newpkg','data-plan','data-dup','data-drop','data-prodadd','data-proddel','data-taxadd','data-taxdel'];",
         "admin.html: 추가·삭제·이동·복사·횟수 버튼 → markDirty"),
        ("$('#editorView').addEventListener('input', function (e){ if (!isDraftIgnored(e.target)) markDirty(); });",
         "admin.html: editorView input → markDirty"),
        ("$('#editorView').addEventListener('change', function (e){ if (!isDraftIgnored(e.target)) markDirty(); });",
         "admin.html: editorView change → markDirty"),
        ("if (dirty && !confirm('저장되지 않은 변경 내용이 있어요. 로그아웃하면 임시 초안으로 보관돼요. 로그아웃할까요?')) return;",
         "admin.html: 로그아웃 버튼 dirty confirm(취소 시 유지)"),
        ("if (dirty) saveDraftNow(true);\n    dirty = false;\n    logoutPending = true;",
         "admin.html: 로그아웃 확인 시 임시 초안 보관"),
        ("saveDraftNow(); /* 떠나는 병원의 미저장 편집을 먼저 임시 초안으로 보관 */", "admin.html: switchClinic — 전환 전 초안 플러시"),
        ("if(identity){showDraftBannerIfAny();toast('로그인했어요');}", "admin.html: 로그인 후 showDraftBannerIfAny()"),
        ("pullRemoteIntoEditor(true).finally(function(){if(clinic===selected){$('#editorView').inert=false;$('#savebar').inert=false;showDraftBannerIfAny();}});",
         "admin.html: 병원 전환 후 showDraftBannerIfAny()"),
        ("    clearDraft();\n    setSaveStatus('이 기기에 저장했어요 (' + clinic + ') · ' + fullTimeLabel(), 'ok');",
         "admin.html: 기기 저장 성공 → clearDraft()"),
        ("        persistLocal();\n        saveGeminiKey();\n        clearDraft();\n        LS.set(lsKey('ivc.version'), String(res.version));",
         "admin.html: 원격 저장 성공 → clearDraft()"),
        ("draft = next;\n    dirty = false; if (draftTimer){ clearTimeout(draftTimer); draftTimer = null; }\n    persistLocal();",
         "admin.html: applyRemote — 원격 설정 적용 시 dirty 해제"),
        ("SS.del('ivc.expired');$('#loginDraftNote').hidden=true;", "admin.html: 로그인 성공 시 만료 표시 해제"),
        ("if (qs.get('locked')){", "admin.html: init — ?locked=1 이면 로그인 만료·초안 안내 표시"),
    ]:
        check(needle in adm, label)

    # v28~v31 회귀 요소 유지
    for needle, label in [
        ("function prodChecks(path, opts, on)", "admin.html(v28 유지): prodChecks()"),
        ("function addProductTo(path, rawName)", "admin.html(v28 유지): addProductTo()"),
        ("function removeProduct(id)", "admin.html(v28 유지): removeProduct()"),
        ("function taxChecks(kind, path, opts, on)", "admin.html(v31 유지): taxChecks()"),
        ("function addTaxon(kind, path, rawName)", "admin.html(v31 유지): addTaxon()"),
        ("function removeTaxon(kind, id)", "admin.html(v31 유지): removeTaxon()"),
        ("function mixWarn(items)", "admin.html(v29·v30 유지): mixWarn()"),
        ("id=\"cfgMixHint\"", "admin.html(v30 유지): 배합금기 안내 각주"),
        ("conditions: draft.conditions,", "admin.html(v31 유지): snapshot() conditions"),
        ("patterns: draft.patterns,", "admin.html(v31 유지): snapshot() patterns"),
        ("out.conditions = CORE.normalizeConditions(out.conditions)", "admin.html(v31 유지): normalizeConfig conditions"),
        ("out.patterns = CORE.normalizePatterns(out.patterns)", "admin.html(v31 유지): normalizeConfig patterns"),
        ("conditions: CORE.CONDITIONS, patterns: CORE.PATTERNS,", "admin.html(v31 유지): defaultConfig conditions·patterns"),
    ]:
        check(needle in adm, label)
    check(adm.count("markDirty();") >= 8, f"admin.html: markDirty() 호출 지점 다수 ({adm.count('markDirty();')}곳)")


# ---------------------------------------------------------------------------
# 모의 Apps Script
# ---------------------------------------------------------------------------
class MockApi:
    def __init__(self):
        self.clinics = {"default": {"name": "수메디 클리닉 (샘플)", "data": None, "version": 0}}
        self.sessions = {}
        self.calls = []
        self.login_expires = None  # 이번 로그인 응답의 expires (ms). None → 먼 미래

    def invalidate(self):
        self.sessions.clear()

    def save_calls(self):
        return [c for c in self.calls if c.get("action") == "saveConfig"]

    def _ok(self, route, obj):
        route.fulfill(status=200, content_type="application/json",
                      headers={"Access-Control-Allow-Origin": "*"}, body=json.dumps(obj, ensure_ascii=False))

    def handle(self, route):
        req = route.request
        q = urllib.parse.parse_qs(urllib.parse.urlparse(req.url).query)
        if req.method == "GET":
            action = (q.get("action") or [""])[0]
            if action == "getConfig":
                cl = (q.get("clinic") or ["default"])[0]
                c = self.clinics.get(cl)
                self._ok(route, {"ok": True, "clinic": cl, "data": c["data"] if c else None,
                                 "updatedAt": "2026-12-30 05:00:00" if c else "", "version": c["version"] if c else 0})
                return
            self._ok(route, {"ok": True, "api": "v25", "compat": "v24"})
            return
        try:
            body = json.loads(req.post_data or "{}")
        except Exception:  # noqa: BLE001
            body = {}
        self.calls.append(body)
        action = body.get("action")
        if action == "login":
            if body.get("username") == "soomedicare" and body.get("password") == "owner-pw":
                tok = "tok-%d" % len(self.calls)
                self.sessions[tok] = {"user": "soomedicare", "role": "owner", "clinic": None}
                exp = self.login_expires if self.login_expires is not None else 9999999999999
                self.login_expires = None
                self._ok(route, {"ok": True, "user": "soomedicare", "role": "owner", "clinic": None,
                                 "token": tok, "expires": exp})
            else:
                self._ok(route, {"error": "INVALID_PASSWORD"})
            return
        sess = self.sessions.get(body.get("token"))
        if not sess:
            self._ok(route, {"ok": False, "error": "SESSION"})
            return
        clinic = body.get("clinic") or "default"
        if action == "logout":
            self.sessions.pop(body.get("token"), None)
            self._ok(route, {"ok": True})
            return
        if action == "listClinics":
            self._ok(route, {"ok": True, "clinics": list(self.clinics.keys()),
                             "names": {k: v["name"] for k, v in self.clinics.items()}})
            return
        if action == "adminConfig":
            c = self.clinics.get(clinic)
            self._ok(route, {"ok": True, "clinic": clinic, "data": c["data"] if c else None,
                             "updatedAt": "2026-12-30 05:00:00", "version": c["version"] if c else 0})
            return
        if action == "getStats":
            self._ok(route, {"ok": True, "stats": {"clinic": clinic, "days": 30, "total": 0, "flagsCount": 0,
                                                   "bySymptom": [], "byCourse": [], "byPackage": [], "byLang": [],
                                                   "byFlag": [], "rangeFrom": "", "rangeTo": "",
                                                   "generatedAt": "2026-12-30 05:00:00", "api": "v25"}})
            return
        if action == "photoProxyStatus":
            self._ok(route, {"ok": True, "configured": False, "url": ""})
            return
        if action == "accountStatus":
            self._ok(route, {"ok": True, "ready": clinic in self.clinics, "active": False, "username": "clinic_" + clinic,
                             "custom": False})
            return
        if action == "saveConfig":
            c = self.clinics.setdefault(clinic, {"name": clinic, "data": None, "version": 0})
            c["data"] = body.get("data")
            c["version"] += 1
            self._ok(route, {"ok": True, "clinic": clinic, "version": c["version"], "updatedAt": "2026-12-30 05:05:00"})
            return
        self._ok(route, {"ok": False, "error": "UNKNOWN_ACTION"})


class Dialogs:
    def __init__(self):
        self.mode = "accept"
        self.prompt_text = ""
        self.messages = []
        self.types = []

    def handler(self, d):
        self.messages.append(d.message)
        self.types.append(d.type)
        if d.type == "prompt":
            (d.accept(self.prompt_text) if self.mode == "accept" else d.dismiss())
        else:
            (d.accept() if self.mode == "accept" else d.dismiss())

    def count_type(self, t):
        return sum(1 for x in self.types if x == t)

    def last(self):
        return self.messages[-1] if self.messages else ""


def make_admin_page(browser, viewport=(1280, 900)):
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="ivc-v32-admin-"))
    for f in ROOT.iterdir():
        if f.is_file():
            shutil.copy2(f, tmp / f.name)
    (tmp / "config.js").write_text("window.IVC_CONFIG = { syncUrl: 'https://script.google.com/macros/s/MOCK/exec' };\n",
                                   encoding="utf-8")
    httpd, base = serve(tmp)
    mock = MockApi()
    ctx = browser.new_context(viewport={"width": viewport[0], "height": viewport[1]})
    ctx.route("**/script.google.com/**", mock.handle)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)))
    page.on("console", lambda m: errs.append("CONSOLE " + m.text) if m.type == "error" else None)
    dlg = Dialogs()
    page.on("dialog", dlg.handler)
    return {"httpd": httpd, "base": base, "mock": mock, "ctx": ctx, "page": page, "errs": errs, "dlg": dlg}


def admin_login(page, base, wait=600):
    page.goto(base + "/admin.html")
    page.wait_for_selector("#loginView", state="visible")
    page.fill("#loginId", "soomedicare")
    page.fill("#loginPassword", "owner-pw")
    page.click("#loginBtn")
    page.wait_for_selector("#editorView", state="visible")
    page.wait_for_timeout(wait)


def ls_all(page):
    return page.evaluate("() => Object.keys(localStorage).reduce((o, k) => { o[k] = localStorage.getItem(k); return o; }, {})")


def ls_json(page, key):
    raw = page.evaluate("(k) => localStorage.getItem(k)", key)
    if raw is None:
        return None
    try:
        return json.loads(raw)
    except Exception:  # noqa: BLE001
        return raw


def overflow(page):
    return page.evaluate("""() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth,
        bw: document.body.scrollWidth })""")


def toast_text(page):
    loc = page.locator("#toast")
    return loc.inner_text() if loc.is_visible() else ""


# ---------------------------------------------------------------------------
# B. admin.html 동작 (모의 서버)
# ---------------------------------------------------------------------------
def part_b_admin(browser):
    print("\n== B. admin.html 자동 임시 초안 · 만료 보호 ==")
    env = make_admin_page(browser)
    page, base, mock, dlg, errs = env["page"], env["base"], env["mock"], env["dlg"], env["errs"]
    admin_login(page, base)

    check(page.locator("#draftBanner").is_hidden(), "admin: 로그인 직후 초안 없음 → 배너 숨김")
    check(page.evaluate("() => localStorage.getItem('ivc.draft')") is None, "admin: 로그인 직후 ivc.draft 없음")

    # ---- ① 입력 → 디바운스 자동 임시 저장 ----
    page.fill("#cfgClinic", "초안 테스트 병원")
    page.wait_for_timeout(120)
    check(page.evaluate("() => localStorage.getItem('ivc.draft')") is None,
          "admin: 입력 직후 120ms 에는 아직 저장 전 (디바운스)")
    page.wait_for_timeout(600)
    d = ls_json(page, "ivc.draft")
    now_ms = int(time.time() * 1000)
    check(isinstance(d, dict) and d.get("v") == 1 and d.get("clinic") == "default"
          and d.get("data", {}).get("clinic") == "초안 테스트 병원"
          and isinstance(d.get("savedAt"), int) and abs(now_ms - d["savedAt"]) < 5000,
          f"admin: 입력 후 자동 임시 저장 — ivc.draft.v1 · clinic=default · data.clinic='초안 테스트 병원' · savedAt 최근 ({d.get('savedAt') if isinstance(d, dict) else d})")
    check(page.evaluate("() => localStorage.getItem('ivc.data')") is None,
          "admin: 아직 저장하지 않았으므로 저장본 ivc.data 는 비어 있음")
    st_txt = page.locator("#saveStatus").inner_text()
    st_cls = page.locator("#saveStatus").get_attribute("class") or ""
    check("임시 초안 자동 저장" in st_txt and "is-draft" in st_cls,
          f"admin: 저장 상태 표시 — '{st_txt}' (class={st_cls})")
    check(page.locator("#draftBanner").is_hidden(), "admin: 편집 중에는 복구 배너가 뜨지 않음")

    # ---- ① 클릭 편집(제품 추가) → 디바운스 저장 ----
    n0 = len(d["data"]["products"])
    page.click('#courseFields [data-add="products"]')
    page.wait_for_timeout(150)
    d2 = ls_json(page, "ivc.draft")
    n_mid = len(d2["data"]["products"]) if d2 else -1
    page.wait_for_timeout(600)
    d3 = ls_json(page, "ivc.draft")
    check(n_mid == n0, f"admin: 클릭 직후 150ms 엔 아직 저장 전 ({n_mid})")
    check(len(d3["data"]["products"]) == n0 + 1 and d3["data"]["products"][-1]["name"] == "새 제품",
          f"admin: 제품 추가 클릭 후 디바운스 저장 (제품 {n0}→{len(d3['data']['products'])})")

    # ---- ② beforeunload: dirty 일 때 확인창 ----
    page.fill("#cfgClinic", "새로고침 전 편집")
    page.wait_for_timeout(600)
    bu_before = dlg.count_type("beforeunload")
    page.reload()
    page.wait_for_selector("#loginView", state="visible")
    check(dlg.count_type("beforeunload") == bu_before + 1,
          f"admin: dirty 상태에서 새로고침 → beforeunload 기본 확인창 ({bu_before}→{dlg.count_type('beforeunload')})")
    d5 = ls_json(page, "ivc.draft")
    check(isinstance(d5, dict) and d5["data"]["clinic"] == "새로고침 전 편집",
          "admin: 새로고침 후에도 임시 초안 보존")

    # ---- 재로그인 → 복구 배너 → 복구/저장/버리기 ----
    admin_login(page, base)
    check(page.locator("#draftBanner").is_visible(), "admin: 재로그인 후 복구 배너 표시")
    bt = page.locator("#draftBannerText").inner_text()
    check(BANNER_HEAD in bt and "저장). 불러올까요?" in bt
          and re.search(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", bt) is not None,
          f"admin: 배너 문구 — '{bt}'")
    check(page.locator("#draftRestore").inner_text().strip() == "초안 복구"
          and page.locator("#draftDiscard").inner_text().strip() == "버리기",
          "admin: 배너 버튼 — '초안 복구' · '버리기'")
    check(page.input_value("#cfgClinic") == "수메디 클리닉 (샘플)",
          f"admin: 배너 표시 중 편집 화면은 저장본 기준 ('{page.input_value('#cfgClinic')}')")

    # ③ 버리기
    dlg.prompt_text = ""
    page.click("#draftDiscard")
    page.wait_for_timeout(200)
    check("임시 초안을 버릴까요?" in dlg.last(), f"admin: 「버리기」 confirm — '{dlg.last()}'")
    check(page.evaluate("() => localStorage.getItem('ivc.draft')") is None, "admin: 「버리기」 후 ivc.draft 삭제")
    check(page.locator("#draftBanner").is_hidden(), "admin: 「버리기」 후 배너 숨김")
    check(page.input_value("#cfgClinic") == "수메디 클리닉 (샘플)", "admin: 「버리기」 후 저장본 값 유지")

    # ---- ② SESSION 오류 만료 → 초안 보존 → 로그인 안내 → 재로그인 → 복구 → 저장 → 초안 삭제 ----
    page.fill("#cfgClinic", "만료 전 편집")
    page.wait_for_timeout(600)
    check(ls_json(page, "ivc.draft")["data"]["clinic"] == "만료 전 편집", "admin: 만료 전 편집이 임시 초안에 저장됨")
    mock.invalidate()
    page.click("#statsRefresh")
    page.wait_for_url("**/admin.html?locked=1**", timeout=8000)
    page.wait_for_selector("#loginView", state="visible")
    d6 = ls_json(page, "ivc.draft")
    check(isinstance(d6, dict) and d6["data"]["clinic"] == "만료 전 편집",
          "admin: SESSION 만료로 자동 로그아웃돼도 초안 보존")
    check(page.locator("#loginDraftNote").is_visible(), "admin: 만료 후 로그인 화면에 안내 배너 표시")
    nt = page.locator("#loginDraftNoteText").inner_text()
    check(LOGIN_NOTE_EXPIRED in nt and "작성 중이던 내용은 이 기기에 임시 저장돼 있어요" in nt
          and "다시 로그인하면 그대로 복구할 수 있어요" in nt,
          f"admin: 로그인 화면 안내 문구 — '{nt}'")
    exp = page.evaluate("() => JSON.parse(sessionStorage.getItem('ivc.expired') || 'null')")
    check(isinstance(exp, dict) and exp.get("clinic") == "default" and exp.get("hadDraft") is True,
          f"admin: sessionStorage ivc.expired {{clinic, hadDraft}} ({exp})")
    page.screenshot(path=str(OUT / "b-expired-login.png"), full_page=True)

    admin_login(page, base)
    check(page.locator("#draftBanner").is_visible(), "admin: 재로그인 후 만료 전 초안 복구 배너 표시")
    check(page.locator("#loginDraftNote").is_hidden(), "admin: 로그인 성공 후 로그인 안내 숨김")
    page.click("#draftRestore")
    page.wait_for_timeout(300)
    check(page.input_value("#cfgClinic") == "만료 전 편집",
          f"admin: 「초안 복구」 → 편집 중이던 값 복원 ('{page.input_value('#cfgClinic')}')")
    check(page.locator("#draftBanner").is_hidden(), "admin: 복구 후 배너 숨김")
    ss_txt = page.locator("#saveStatus").inner_text()
    check("임시 초안을 불러왔어요" in ss_txt, f"admin: 복구 상태 표시 — '{ss_txt}'")
    check(ls_json(page, "ivc.draft") is not None, "admin: 복구 직후(저장 전)에는 초안 유지")
    page.screenshot(path=str(OUT / "b-restored.png"), full_page=True)

    # ④ 기기 저장 → 초안 삭제 · dirty 해제
    bu_before = dlg.count_type("beforeunload")
    page.click("#cfgSaveLocal")
    page.wait_for_timeout(250)
    saved = ls_json(page, "ivc.data")
    check(isinstance(saved, dict) and saved.get("clinic") == "만료 전 편집",
          "admin: 「이 기기에 저장」 → 저장본에 반영")
    check(page.evaluate("() => localStorage.getItem('ivc.draft')") is None,
          "admin: 저장 성공 → ivc.draft 삭제")
    check(page.locator("#draftBanner").is_hidden(), "admin: 저장 성공 → 배너 숨김")
    check("이 기기에 저장했어요" in page.locator("#saveStatus").inner_text(),
          f"admin: 저장 상태 표시 — '{page.locator('#saveStatus').inner_text()}'")

    # 저장 완료 후에는 beforeunload 확인창이 뜨지 않는다
    page.reload()
    page.wait_for_selector("#loginView", state="visible")
    check(dlg.count_type("beforeunload") == bu_before,
          f"admin: 저장 완료(dirty=false) 후 새로고침 → beforeunload 확인창 없음 ({bu_before}→{dlg.count_type('beforeunload')})")
    admin_login(page, base)
    check(page.locator("#draftBanner").is_hidden(), "admin: 저장 후 재로그인 → 복구 배너 없음")
    check(page.input_value("#cfgClinic") == "만료 전 편집", "admin: 저장본 '만료 전 편집' 유지")

    # 값 되돌리기 → 저장본과 같아지면 임시 초안 자동 삭제
    page.fill("#cfgClinic", "되돌리기 테스트")
    page.wait_for_timeout(600)
    check(isinstance(ls_json(page, "ivc.draft"), dict)
          and ls_json(page, "ivc.draft")["data"]["clinic"] == "되돌리기 테스트",
          "admin: 저장본과 다른 값 편집 → 임시 초안 저장")
    page.fill("#cfgClinic", "만료 전 편집")
    page.wait_for_timeout(700)
    check(page.evaluate("() => localStorage.getItem('ivc.draft')") is None,
          "admin: 편집을 되돌려 저장본과 같아지면 임시 초안 자동 삭제")

    # ---- 직접 로그아웃: dirty confirm (취소 → 유지, 확인 → 임시 초안 보관) ----
    page.fill("#cfgClinic", "로그아웃 전 편집")
    page.wait_for_timeout(600)
    dlg.mode = "dismiss"
    page.click("#logoutBtn")
    page.wait_for_timeout(300)
    check(dlg.last() == LOGOUT_CONFIRM, f"admin: 로그아웃 dirty confirm 문구 — '{dlg.last()}'")
    check(page.locator("#editorView").is_visible(), "admin: 로그아웃 confirm 취소 → 편집 화면 유지")
    dlg.mode = "accept"
    page.click("#logoutBtn")
    page.wait_for_url("**/admin.html?locked=1**", timeout=8000)
    page.wait_for_selector("#loginView", state="visible")
    d7 = ls_json(page, "ivc.draft")
    check(isinstance(d7, dict) and d7["data"]["clinic"] == "로그아웃 전 편집",
          "admin: 로그아웃해도 미저장 변경은 임시 초안으로 보관")
    nt2 = page.locator("#loginDraftNote").inner_text() if page.locator("#loginDraftNote").is_visible() else ""
    check("작성 중이던 내용은 이 기기에 임시 저장돼 있어요" in nt2 and LOGIN_NOTE_EXPIRED not in nt2,
          f"admin: 직접 로그아웃 후 로그인 화면 안내 — '{nt2[:60]}'")
    admin_login(page, base)
    check(page.locator("#draftBanner").is_visible(), "admin: 로그아웃 후 재로그인 → 초안 배너 표시")
    page.click("#draftDiscard")
    page.wait_for_timeout(200)
    check(page.evaluate("() => localStorage.getItem('ivc.draft')") is None and page.locator("#draftBanner").is_hidden(),
          "admin: 배너 「버리기」 → 초안 삭제 · 배너 숨김")

    # ---- 멀티병원: 병원별 키 ivc.draft.<clinic> ----
    dlg.prompt_text = "하우스 내과"
    page.click("#clinicAdd")
    page.wait_for_timeout(400)
    slug = page.evaluate("() => document.querySelector('#clinicSelect').value")
    check(slug != "default" and slug.startswith("h-"), f"admin: 새 병원 생성 → slug '{slug}'")
    page.fill("#cfgClinic", "하우스 내과 초안")
    page.wait_for_timeout(700)
    ds = ls_json(page, "ivc.draft." + slug)
    check(isinstance(ds, dict) and ds["data"]["clinic"] == "하우스 내과 초안",
          f"admin: 병원별 초안 키 ivc.draft.{slug} 에 저장")
    check(page.evaluate("() => localStorage.getItem('ivc.draft')") is None,
          "admin: default 병원 초안 키(ivc.draft)와 분리됨")
    page.select_option("#clinicSelect", "default")
    page.wait_for_timeout(800)
    check(page.evaluate("(k) => localStorage.getItem(k)", "ivc.draft." + slug) is not None,
          "admin: 병원 전환 시 떠나는 병원의 초안 유지")
    check(page.locator("#draftBanner").is_hidden(), "admin: default 병원에는 초안 없음 → 배너 숨김")
    check(page.input_value("#cfgClinic") == "만료 전 편집", "admin: default 병원 저장본 값 유지")
    page.select_option("#clinicSelect", slug)
    page.wait_for_timeout(900)
    check(page.locator("#draftBanner").is_visible()
          and BANNER_HEAD in page.locator("#draftBannerText").inner_text(),
          "admin: 병원 전환 후 그 병원의 임시 초안 배너 표시")
    page.click("#draftDiscard")
    page.wait_for_timeout(200)
    check(page.evaluate("(k) => localStorage.getItem(k)", "ivc.draft." + slug) is None,
          "admin: 병원별 초안 「버리기」 → 삭제")

    # ---- v28~v31 회귀 ----
    mix = page.evaluate("""() => {
      const C = window.IVCORE;
      return { atp: C.mixingIssues(['ATP','미네랄5']).map(m => m.id),
               gsh: C.mixingIssues(['글루타치온 [백옥]','티옥트산 [신데렐라]']).map(m => m.id) };
    }""")
    check(mix["atp"] == ["atpMineral"] and mix["gsh"] == ["glutathioneThioctic"],
          f"v29·v30 회귀: 배합금기 감지 ({mix})")
    check("배합금기 자동 안내" in page.locator("#cfgMixHint").inner_text(), "v30 회귀: 배합금기 안내 각주 표시")
    n_products = page.locator('#courseFields details[data-key^="products"]').count()
    check(n_products >= 20, f"v28 회귀: 제품 목록 렌더 ({n_products}종)")
    page.evaluate("() => document.querySelectorAll('#courseFields details').forEach(d => d.open = true)")
    page.wait_for_timeout(100)
    # v28: 포함 제품 추가
    page.fill('#courseFields [data-prodname="courses.0.components"]', "v32 검증 주사")
    page.click('#courseFields [data-prodadd="courses.0.components"]')
    page.wait_for_timeout(200)
    newprod = page.locator('#courseFields details[data-key="courses0"] input[data-c="courses.0.components"]')
    check(newprod.count() == n_products + 1, f"v28 회귀: 포함 제품 추가 ({newprod.count()}개)")
    # v31: 증상 추가·삭제
    cw_n0 = page.locator('#courseFields details[data-key="courses0"] .cfg-tchip:has(input[data-c="courses.0.cw"])').count()
    page.fill('#courseFields [data-taxname="courses.0.cw"]', "회복 기운")
    page.click('#courseFields [data-taxadd="courses.0.cw"]')
    page.wait_for_timeout(200)
    cw_n1 = page.locator('#courseFields details[data-key="courses0"] .cfg-tchip:has(input[data-c="courses.0.cw"])').count()
    check(cw_n1 == cw_n0 + 1, f"v31 회귀: 증상 추가 칩 ({cw_n0}→{cw_n1})")
    chip_x = page.locator('#courseFields details[data-key="courses0"] .cfg-tchip:has(input[data-c="courses.0.cw"])', has_text="회복 기운").locator(".cfg-tchip-x")
    dlg.mode = "accept"
    chip_x.click()
    page.wait_for_timeout(200)
    cw_n2 = page.locator('#courseFields details[data-key="courses0"] .cfg-tchip:has(input[data-c="courses.0.cw"])').count()
    check(cw_n2 == cw_n0, f"v31 회귀: 증상 × 삭제 ({cw_n1}→{cw_n2})")
    # 설정 저장 → conditions/patterns 포함 · 초안 삭제
    page.wait_for_timeout(600)
    page.click("#cfgSaveLocal")
    page.wait_for_timeout(250)
    saved_slug = ls_json(page, "ivc.data." + slug)
    check(isinstance(saved_slug, dict) and len(saved_slug.get("conditions", [])) == 6
          and len(saved_slug.get("patterns", [])) == 6,
          "v31 회귀: 저장 설정에 conditions 6 · patterns 6 포함")
    check(page.evaluate("(k) => localStorage.getItem(k)", "ivc.draft." + slug) is None,
          "admin: 병원별 저장 성공 시에도 초안 삭제")

    check(mock.save_calls() == [], f"admin: 원격 저장(saveConfig) 버튼 클릭 0건 ({len(mock.save_calls())})")
    check(errs == [], f"admin: 콘솔/페이지 에러 0건 ({errs[:2]})")
    env["ctx"].close()
    env["httpd"].shutdown()


# ---------------------------------------------------------------------------
# C. expires 도달(setInterval 15초) 만료
# ---------------------------------------------------------------------------
def part_c_timer(browser):
    print("\n== C. expires 도달(setInterval) 만료 보호 ==")
    env = make_admin_page(browser)
    page, base, mock, dlg, errs = env["page"], env["base"], env["mock"], env["dlg"], env["errs"]
    mock.login_expires = int(time.time() * 1000) + 800  # 0.8초 뒤 만료되는 토큰
    t0 = time.time()
    admin_login(page, base, wait=200)
    page.fill("#cfgClinic", "타이머 만료 편집")
    page.wait_for_timeout(600)
    check(ls_json(page, "ivc.draft")["data"]["clinic"] == "타이머 만료 편집",
          "timer: 만료 전 편집이 임시 초안에 저장됨")
    page.wait_for_url("**/admin.html?locked=1**", timeout=22000)
    took = time.time() - t0
    page.wait_for_selector("#loginView", state="visible")
    check(took < 21, f"timer: expires 도달 후 15초 주기 점검으로 자동 잠금 ({took:.1f}s)")
    d = ls_json(page, "ivc.draft")
    check(isinstance(d, dict) and d["data"]["clinic"] == "타이머 만료 편집",
          "timer: setInterval 만료 시에도 초안 보존")
    nt = page.locator("#loginDraftNote").inner_text() if page.locator("#loginDraftNote").is_visible() else ""
    check(LOGIN_NOTE_EXPIRED in nt and "작성 중이던 내용은 이 기기에 임시 저장돼 있어요" in nt,
          f"timer: 로그인 화면 만료·초안 안내 — '{nt[:50]}'")
    admin_login(page, base)
    check(page.locator("#draftBanner").is_visible(), "timer: 재로그인 후 초안 배너 표시")
    page.click("#draftDiscard")
    page.wait_for_timeout(200)
    check(page.evaluate("() => localStorage.getItem('ivc.draft')") is None
          and page.locator("#draftBanner").is_hidden()
          and page.input_value("#cfgClinic") == "수메디 클리닉 (샘플)",
          "timer: 배너 「버리기」 → 초안 삭제 · 저장본 값 유지")
    check(errs == [], f"timer: 콘솔/페이지 에러 0건 ({errs[:2]})")
    env["ctx"].close()
    env["httpd"].shutdown()


# ---------------------------------------------------------------------------
# D. 모바일 390px
# ---------------------------------------------------------------------------
def part_d_mobile(browser):
    print("\n== D. 모바일 390px 가로 넘침 · 배너 == ")
    env = make_admin_page(browser, viewport=(390, 844))
    page, base, mock, dlg, errs = env["page"], env["base"], env["mock"], env["dlg"], env["errs"]
    admin_login(page, base)
    page.fill("#cfgClinic", "모바일 초안 확인")
    page.wait_for_timeout(600)
    mock.invalidate()
    page.click("#statsRefresh")
    page.wait_for_url("**/admin.html?locked=1**", timeout=8000)
    page.wait_for_selector("#loginView", state="visible")
    ow = overflow(page)
    check(page.locator("#loginDraftNote").is_visible() and ow["sw"] <= ow["iw"] + 1,
          f"mobile: 만료 안내 배너 390px 가로 넘침 0 ({ow})")
    page.screenshot(path=str(OUT / "d-mobile-login-note.png"), full_page=True)
    admin_login(page, base)
    ow2 = overflow(page)
    check(page.locator("#draftBanner").is_visible() and ow2["sw"] <= ow2["iw"] + 1,
          f"mobile: 초안 복구 배너 390px 가로 넘침 0 ({ow2})")
    page.screenshot(path=str(OUT / "d-mobile-draft-banner.png"), full_page=True)
    page.click("#draftRestore")
    page.wait_for_timeout(300)
    check(page.input_value("#cfgClinic") == "모바일 초안 확인", "mobile: 초안 복구 값 정상")
    ow3 = overflow(page)
    check(ow3["sw"] <= ow3["iw"] + 1, f"mobile: 복구 후 390px 가로 넘침 0 ({ow3})")
    page.click("#cfgSaveLocal")
    page.wait_for_timeout(250)
    check(page.evaluate("() => localStorage.getItem('ivc.draft')") is None, "mobile: 저장 후 초안 삭제")
    check(errs == [], f"mobile: 콘솔/페이지 에러 0건 ({errs[:2]})")
    env["ctx"].close()
    env["httpd"].shutdown()


# ---------------------------------------------------------------------------
# E. index.html 회귀 스모크 (config.js syncUrl='' 루트)
# ---------------------------------------------------------------------------
def part_e_index(browser):
    print("\n== E. index.html 회귀 스모크 ==")
    httpd, base = serve(ROOT)
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)))
    page.on("console", lambda m: errs.append("CONSOLE " + m.text) if m.type == "error" else None)
    page.goto(base + "/index.html")
    page.wait_for_timeout(1200)
    idle = page.evaluate("() => { const i = document.querySelector('#inp'); return !!i && !i.disabled; }")
    check(idle, "index: 환자 화면 로드 · 입력칸 활성")
    ow = overflow(page)
    check(ow["sw"] <= ow["iw"] + 1, f"index: 모바일 390px 가로 넘침 0 ({ow})")
    check(errs == [], f"index: 콘솔/페이지 에러 0건 ({errs[:2]})")
    ctx.close()
    httpd.shutdown()


def main():
    part_a_static()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        part_b_admin(browser)
        part_c_timer(browser)
        part_d_mobile(browser)
        part_e_index(browser)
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
