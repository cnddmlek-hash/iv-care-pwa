"""v28 검증 — admin.html '포함 제품' 영역에서 제품 직접 추가·삭제 (추천 코스 · 패키지 모두).

A. 정적 점검 — sw.js CACHE iv-care-v28, admin.html prodChecks/addProductTo/removeProduct,
   confirm 문구, config.js·Code.gs·server-v25 무수정, 기존 checks() 사용처 유지
B. admin.html (Playwright · 모의 Apps Script · 원격 저장 클릭 안 함)
   - 로그인 → 모든 details 펼침 → 코스 포함 제품에 새 제품명 입력 + "+ 제품 추가"
     → draft.products 추가 · 해당 코스 components 자동 체크 · 모든 코스/패키지 목록·수액 제품 섹션 반영
   - 패키지 포함 제품에서 같은 이름 입력 → 중복 생성 없이 기존 제품 자동 체크 + 토스트
     → 같은 목록에 또 입력 → '이미 포함' 토스트
   - 빈 이름 → 안내 토스트 · 추가 0
   - Enter 키로 추가
   - × 삭제: confirm 취소 → 유지 / 확인 → products·모든 courses.components·packages.items 에서 제거
   - 패키지 쪽 × 삭제도 동일 확인
   - × 클릭이 옆 체크박스 토글에 영향 없음 · 라벨 클릭 체크박스 토글 정상
   - 기존 위쪽 '수액 제품' 섹션 + 제품 추가 · 금기(exclude) · 삭제 / ↑ 위로 버튼 / cw 토글 유지
   - 모바일 390px 가로 넘침 0 · 콘솔/페이지 에러 0 · 모의 서버 saveConfig 호출 0

usage: LD_LIBRARY_PATH=/workspace/.libdeps/root/usr/lib/x86_64-linux-gnu \\
       python3 tools/verify-v28.py [out_dir]
"""
import functools
import http.server
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.parse

from playwright.sync_api import sync_playwright

SRC_ROOT = pathlib.Path(__file__).resolve().parents[1]
ROOT = pathlib.Path(tempfile.mkdtemp(prefix="ivc-v28-"))
for _f in SRC_ROOT.iterdir():
    if _f.is_file():
        shutil.copy2(_f, ROOT / _f.name)
(ROOT / "config.js").write_text("window.IVC_CONFIG = { syncUrl: '' };\n", encoding="utf-8")
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path("/workspace/work/verify-v28")
OUT.mkdir(parents=True, exist_ok=True)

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
    check("var CACHE = 'iv-care-v28';" in sw, "sw.js: CACHE = iv-care-v28")
    check("iv-care-v27" not in sw, "sw.js: iv-care-v27 문자열 없음")
    for name in ("config.js", "Code.gs", "server-v25/ClinicServerV25.gs"):
        try:
            head = git_show("HEAD", name)
            now = (SRC_ROOT / name).read_text(encoding="utf-8")
            check(head == now, f"{name}: 변경 없음 — Apps Script 재배포 불필요")
        except Exception as e:  # noqa: BLE001
            print(f"SKIP {name} 비교 불가: {e}")

    adm = (SRC_ROOT / "admin.html").read_text(encoding="utf-8")
    for needle, label in [
        ("function prodChecks(path, opts, on)", "admin.html: prodChecks() 포함 제품 전용 칩 렌더러"),
        ("function addProductTo(path, rawName)", "admin.html: addProductTo() 새 제품 추가/중복 처리"),
        ("function removeProduct(id)", "admin.html: removeProduct() 전체 목록 삭제"),
        ("data-prodadd=", "admin.html: '+ 제품 추가' 버튼 data-prodadd"),
        ("data-prodname=", "admin.html: 새 제품명 입력 data-prodname"),
        ("data-proddel=", "admin.html: 개별 × 삭제 버튼 data-proddel"),
        ("제품을 전체 목록에서 삭제할까요?", "admin.html: 삭제 confirm 문구"),
        ("이미 있는 제품", "admin.html: 중복 이름 자동 체크 토스트"),
        ("이미 포함되어 있어요", "admin.html: 이미 포함 안내 토스트"),
        ("추가할 제품명을 입력해 주세요", "admin.html: 빈 이름 안내 토스트"),
        ("aria-label=\"' + nm + ' 제품 삭제\"", "admin.html: × 버튼 aria-label"),
        ("title=\"' + nm + ' 제품 삭제\"", "admin.html: × 버튼 title"),
    ]:
        check(needle in adm, label)
    check("prodChecks(k+'items',prodOpts,g.items)" in adm, "admin.html: 패키지 포함 제품 → prodChecks(k+'items')")
    check("prodChecks(k + 'components', prodOpts, c.components)" in adm, "admin.html: 코스 포함 제품 → prodChecks(k+'components')")
    check("checks('products.' + i + '.exclude', FLAG_OPTS, p.exclude)" in adm, "admin.html: 기존 금기(exclude) 체크는 기존 checks() 유지")
    check("checks(k + 'cw', condOpts" in adm and "checks(k + 'pw', patOpts" in adm, "admin.html: 증상·생활 패턴 체크는 기존 checks() 유지")
    check("if (list === 'products') arr.push({ id:newId('p'), name:'새 제품', exclude:[] });" in adm,
          "admin.html: 위쪽 '수액 제품' 섹션 + 제품 추가 유지")
    check("if (list === 'products'){\n          draft.courses.forEach" in adm, "admin.html: 위쪽 삭제 시 코스·패키지 자동 제거 유지")
    check("addEventListener('keydown'" in adm and "e.key !== 'Enter'" in adm, "admin.html: Enter 추가 keydown 리스너")


# ---------------------------------------------------------------------------
# B. admin.html 동작 검증 (모의 Apps Script)
# ---------------------------------------------------------------------------
class MockApi:
    def __init__(self):
        self.clinics = {"default": {"name": "수메디 클리닉 (샘플)", "data": None, "version": 0}}
        self.sessions = {}
        self.calls = []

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
                                 "updatedAt": "2026-12-30 03:00:00" if c else "", "version": c["version"] if c else 0})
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
                tok = "tok-" + str(len(self.calls))
                self.sessions[tok] = {"user": "soomedicare", "role": "owner", "clinic": None}
                self._ok(route, {"ok": True, "user": "soomedicare", "role": "owner", "clinic": None,
                                 "token": tok, "expires": 9999999999999})
            else:
                self._ok(route, {"error": "INVALID_PASSWORD"})
            return
        sess = self.sessions.get(body.get("token"))
        if not sess:
            self._ok(route, {"ok": False, "error": "SESSION"})
            return
        clinic = body.get("clinic") or "default"
        if action == "logout":
            self._ok(route, {"ok": True})
            return
        if action == "listClinics":
            self._ok(route, {"ok": True, "clinics": list(self.clinics.keys()),
                             "names": {k: v["name"] for k, v in self.clinics.items()}})
            return
        if action == "adminConfig":
            c = self.clinics.get(clinic)
            self._ok(route, {"ok": True, "clinic": clinic, "data": c["data"] if c else None,
                             "updatedAt": "2026-12-30 03:00:00", "version": c["version"] if c else 0})
            return
        if action == "getStats":
            self._ok(route, {"ok": True, "stats": {"clinic": clinic, "days": 30, "total": 0, "flagsCount": 0,
                                                   "bySymptom": [], "byCourse": [], "byPackage": [], "byLang": [],
                                                   "byFlag": [], "rangeFrom": "", "rangeTo": "",
                                                   "generatedAt": "2026-12-30 03:00:00", "api": "v25"}})
            return
        if action == "photoProxyStatus":
            self._ok(route, {"ok": True, "configured": False, "url": ""})
            return
        if action in ("accountStatus",):
            self._ok(route, {"ok": True, "ready": clinic in self.clinics, "active": False, "username": "clinic_" + clinic,
                             "custom": False})
            return
        if action == "saveConfig":
            c = self.clinics.setdefault(clinic, {"name": clinic, "data": None, "version": 0})
            c["data"] = body.get("data")
            c["version"] += 1
            self._ok(route, {"ok": True, "clinic": clinic, "version": c["version"], "updatedAt": "2026-12-30 03:05:00"})
            return
        self._ok(route, {"ok": False, "error": "UNKNOWN_ACTION"})


def part_b_admin(browser):
    print("\n== B. admin.html 포함 제품 추가·삭제 ==")
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="ivc-v28-admin-"))
    for f in ROOT.iterdir():
        if f.is_file():
            shutil.copy2(f, tmp / f.name)
    (tmp / "config.js").write_text("window.IVC_CONFIG = { syncUrl: 'https://script.google.com/macros/s/MOCK/exec' };\n", encoding="utf-8")
    httpd, base = serve(tmp)
    mock = MockApi()
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    ctx.route("**/script.google.com/**", mock.handle)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)))
    page.on("console", lambda m: errs.append("CONSOLE " + m.text) if m.type == "error" else None)
    dlg = {"mode": "accept", "messages": []}

    def on_dialog(d):
        dlg["messages"].append(d.message)
        (d.accept() if dlg["mode"] == "accept" else d.dismiss())

    page.on("dialog", on_dialog)

    page.goto(base + "/admin.html")
    page.wait_for_selector("#loginView", state="visible")
    page.fill("#loginId", "soomedicare")
    page.fill("#loginPassword", "owner-pw")
    page.click("#loginBtn")
    page.wait_for_selector("#editorView", state="visible")
    page.wait_for_timeout(600)

    def toast_text():
        loc = page.locator("#toast")
        return loc.inner_text() if loc.is_visible() else ""

    def save_local():
        page.click("#cfgSaveLocal")
        page.wait_for_timeout(150)
        return page.evaluate("() => JSON.parse(localStorage.getItem('ivc.data'))")

    # 모든 details 펼침
    page.evaluate("() => document.querySelectorAll('#courseFields details').forEach(d => d.open = true)")
    page.wait_for_timeout(100)

    n_menus = page.locator('#courseFields details[data-key^="menus"]').count()
    n_courses = page.locator('#courseFields details[data-key^="courses"]').count()
    n_pkgs = page.locator('#courseFields details[data-key^="packages"]').count()
    n_prods_dom = page.locator('#courseFields details[data-key^="products"]').count()
    check(n_courses >= 2 and n_pkgs >= 1 and n_prods_dom >= 1,
          f"admin: 기본 설정 표시 (메뉴 {n_menus} · 코스 {n_courses} · 패키지 {n_pkgs} · 제품 {n_prods_dom})")

    # 포함 제품 UI — 코스·패키지마다 입력칸·버튼·× 버튼 존재
    check(page.locator('#courseFields [data-prodname="courses.0.components"]').count() == 1
          and page.locator('#courseFields [data-prodadd="courses.0.components"]').count() == 1,
          "admin: 코스 포함 제품 칸에 새 제품명 입력 + '+ 제품 추가' 버튼")
    check(page.locator('#courseFields [data-prodname="packages.0.items"]').count() == 1
          and page.locator('#courseFields [data-prodadd="packages.0.items"]').count() == 1,
          "admin: 패키지 포함 제품 칸에 새 제품명 입력 + '+ 제품 추가' 버튼")
    n_chips_course = page.locator('#courseFields details[data-key="courses0"] .cfg-chip .cfg-chip-x').count()
    n_chips_pkg = page.locator('#courseFields details[data-key="packages0"] .cfg-chip .cfg-chip-x').count()
    check(n_chips_course == n_prods_dom and n_chips_pkg == n_prods_dom,
          f"admin: 코스({n_chips_course})·패키지({n_chips_pkg}) 포함 제품 체크박스마다 × 삭제 버튼 ({n_prods_dom}종)")
    xa = page.locator('#courseFields details[data-key="courses0"] .cfg-chip .cfg-chip-x').first
    check(xa.get_attribute("aria-label").endswith(" 제품 삭제") and xa.get_attribute("title").endswith(" 제품 삭제")
          and xa.inner_text().strip() == "×", f"admin: × 버튼 aria-label/title (예: {xa.get_attribute('aria-label')})")

    base_state = save_local()
    check("이 기기에 저장했어요" in page.locator("#saveStatus").inner_text(),
          f"admin: 기기 저장 정상 ({page.locator('#saveStatus').inner_text()[:40]})")
    base_ids = [p["id"] for p in base_state["products"]]
    check(len(base_ids) >= 5, f"admin: 기준 제품 {len(base_ids)}종")

    # ---- 1) 코스 포함 제품에서 새 제품 추가 ----
    page.fill('#courseFields [data-prodname="courses.0.components"]', "영양수액 테스트")
    page.click('#courseFields [data-prodadd="courses.0.components"]')
    page.wait_for_timeout(150)
    t = toast_text()
    check("영양수액 테스트" in t and "새로 추가" in t, f"admin: 코스에서 새 제품 추가 토스트 — '{t}'")
    st = save_local()
    newp = [p for p in st["products"] if p["name"] == "영양수액 테스트"]
    check(len(newp) == 1 and newp[0]["exclude"] == [] and newp[0]["id"] not in base_ids,
          f"admin: draft.products 에 새 제품 {{id, name, exclude:[]}} 추가 ({newp[0]['id'] if newp else '-'})")
    nid = newp[0]["id"]
    check(nid in st["courses"][0]["components"], "admin: 현재 코스(courses.0.components)에 자동 체크")
    check(all(nid not in g["items"] for g in st["packages"]), "admin: 다른 패키지에는 아직 미체크")
    check(len(st["products"]) == len(base_ids) + 1, "admin: 제품 수 +1")

    # 모든 코스·패키지 목록과 위쪽 수액 제품 섹션에 즉시 반영
    all_lists_ok = True
    for i in range(len(st["courses"])):
        loc = page.locator(f'#courseFields input[data-c="courses.{i}.components"][value="{nid}"]')
        if loc.count() != 1 or loc.is_checked() != (i == 0):
            all_lists_ok = False
    check(all_lists_ok, "admin: 새 제품이 모든 코스 포함 제품 목록에 표시(현재 코스만 체크)")
    all_lists_ok = True
    for j in range(len(st["packages"])):
        loc = page.locator(f'#courseFields input[data-c="packages.{j}.items"][value="{nid}"]')
        if loc.count() != 1 or loc.is_checked():
            all_lists_ok = False
    check(all_lists_ok, "admin: 새 제품이 모든 패키지 포함 제품 목록에 표시(미체크)")
    top_card = page.locator(f'#courseFields details[data-key="products{len(st["products"]) - 1}"] summary')
    check(top_card.count() == 1 and top_card.inner_text().strip() == "영양수액 테스트",
          "admin: 위쪽 '수액 제품' 섹션에도 새 제품 카드 즉시 추가")
    check(page.evaluate("() => document.querySelector('#courseFields details[data-key=\"courses0\"]').open") is True,
          "admin: 추가 후에도 펼쳐 둔 카드(코스) 열림 유지")

    # ---- 2) 패키지에서 같은 이름 → 중복 추가 없이 기존 제품 자동 체크 ----
    page.fill('#courseFields [data-prodname="packages.0.items"]', "  영양수액 테스트  ")
    page.click('#courseFields [data-prodadd="packages.0.items"]')
    page.wait_for_timeout(150)
    t = toast_text()
    check("이미 있는 제품" in t and "포함했어요" in t, f"admin: 중복 이름 → 기존 제품 자동 체크 토스트 — '{t}'")
    st = save_local()
    check(len(st["products"]) == len(base_ids) + 1, "admin: 중복 제품은 새로 만들지 않음")
    check(nid in st["packages"][0]["items"], "admin: 기존 제품이 패키지(packages.0.items)에 자동 체크")
    check(page.locator(f'#courseFields input[data-c="packages.0.items"][value="{nid}"]').is_checked(),
          "admin: 패키지 체크박스 즉시 체크 표시")

    page.fill('#courseFields [data-prodname="packages.0.items"]', "영양수액 테스트")
    page.click('#courseFields [data-prodadd="packages.0.items"]')
    page.wait_for_timeout(150)
    t = toast_text()
    check("이미 포함되어 있어요" in t, f"admin: 이미 체크된 목록에 또 입력 → 안내 토스트 — '{t}'")
    st = save_local()
    check(st["packages"][0]["items"].count(nid) == 1, "admin: 같은 목록에 중복 id 없음")

    # ---- 3) 빈 이름 ----
    page.fill('#courseFields [data-prodname="courses.1.components"]', "   ")
    page.click('#courseFields [data-prodadd="courses.1.components"]')
    page.wait_for_timeout(150)
    t = toast_text()
    check("추가할 제품명을 입력해 주세요" in t, f"admin: 빈 이름 안내 토스트 — '{t}'")
    st = save_local()
    check(len(st["products"]) == len(base_ids) + 1, "admin: 빈 이름은 추가되지 않음")

    # ---- 4) Enter 키로 추가 ----
    page.fill('#courseFields [data-prodname="courses.1.components"]', "비타민C 테스트")
    page.press('#courseFields [data-prodname="courses.1.components"]', "Enter")
    page.wait_for_timeout(150)
    t = toast_text()
    check("비타민C 테스트" in t and "새로 추가" in t, f"admin: Enter 키로 제품 추가 — '{t}'")
    st = save_local()
    vit = [p for p in st["products"] if p["name"] == "비타민C 테스트"]
    check(len(vit) == 1 and vit[0]["id"] in st["courses"][1]["components"],
          "admin: Enter 추가 제품이 현재 코스(courses.1)에 자동 체크")
    vid = vit[0]["id"]

    # ---- 5) × 삭제 — confirm 취소 → 유지 ----
    dlg["mode"] = "dismiss"
    dlg["messages"].clear()
    x = page.locator('#courseFields details[data-key="courses1"] button[data-proddel][aria-label="비타민C 테스트 제품 삭제"]')
    check(x.count() == 1, "admin: 코스 포함 제품 × 버튼(aria-label) 위치 확인")
    x.click()
    page.wait_for_timeout(150)
    check(dlg["messages"] == ["「비타민C 테스트」 제품을 전체 목록에서 삭제할까요?"],
          f"admin: × 클릭 confirm 문구 — {dlg['messages']}")
    st = save_local()
    check(any(p["id"] == vid for p in st["products"]), "admin: confirm 취소 → 제품 유지")
    check(page.locator(f'#courseFields input[data-c="courses.1.components"][value="{vid}"]').is_checked(),
          "admin: confirm 취소 → 체크 상태 그대로")

    # ---- 6) × 삭제 — confirm 확인 → 전체 삭제 ----
    dlg["mode"] = "accept"
    dlg["messages"].clear()
    page.locator('#courseFields details[data-key="courses1"] button[data-proddel][aria-label="비타민C 테스트 제품 삭제"]').click()
    page.wait_for_timeout(180)
    check(len(dlg["messages"]) == 1, "admin: 삭제 확인 대화상자 1회")
    t = toast_text()
    check("삭제했어요" in t, f"admin: 삭제 토스트 — '{t}'")
    st = save_local()
    check(not any(p["id"] == vid for p in st["products"]), "admin: products 에서 제거")
    check(all(vid not in c["components"] for c in st["courses"]), "admin: 모든 코스 components 에서 제거")
    check(all(vid not in g["items"] for g in st["packages"]), "admin: 모든 패키지 items 에서 제거")
    check(page.locator(f'#courseFields input[data-c][value="{vid}"]').count() == 0,
          "admin: 화면의 모든 포함 제품 목록에서 사라짐")
    check(page.locator('#courseFields details[data-key^="products"] summary', has_text="비타민C 테스트").count() == 0,
          "admin: 위쪽 '수액 제품' 섹션 카드도 제거")
    check(page.evaluate("() => document.querySelector('#courseFields details[data-key=\"packages0\"]').open") is True,
          "admin: 삭제 후에도 펼쳐 둔 카드(패키지) 열림 유지")

    # ---- 7) 패키지 쪽 × 삭제 ----
    dlg["messages"].clear()
    xp = page.locator('#courseFields details[data-key="packages0"] button[data-proddel][aria-label="영양수액 테스트 제품 삭제"]')
    check(xp.count() == 1, "admin: 패키지 포함 제품 × 버튼 위치 확인")
    xp.click()
    page.wait_for_timeout(180)
    check(dlg["messages"] == ["「영양수액 테스트」 제품을 전체 목록에서 삭제할까요?"],
          f"admin: 패키지 × confirm 문구 — {dlg['messages']}")
    st = save_local()
    check(not any(p["id"] == nid for p in st["products"]), "admin: 패키지 × 삭제 → products 에서 제거")
    check(all(nid not in c["components"] for c in st["courses"]), "admin: 패키지 × 삭제 → 모든 코스 components 에서 제거")
    check(all(nid not in g["items"] for g in st["packages"]), "admin: 패키지 × 삭제 → 모든 패키지 items 에서 제거")
    check(st["products"] == base_state["products"], "admin: 제품 목록이 기준 상태와 동일(순서 포함)")
    check(st["courses"][0]["components"] == base_state["courses"][0]["components"]
          and st["packages"][0]["items"] == base_state["packages"][0]["items"],
          "admin: 코스 components · 패키지 items 도 기준 상태와 동일")

    # ---- 8) × 클릭이 옆 체크박스 토글에 영향 없음 · 라벨 클릭 토글 정상 ----
    chk0 = page.locator('#courseFields details[data-key="courses0"] .cfg-chip input[type="checkbox"]').first
    v0 = chk0.get_attribute("value")
    s0 = chk0.is_checked()
    chk1 = page.locator('#courseFields details[data-key="courses0"] .cfg-chip input[type="checkbox"]').nth(1)
    v1 = chk1.get_attribute("value")
    s1 = chk1.is_checked()
    dlg["mode"] = "dismiss"
    page.locator(f'#courseFields details[data-key="courses0"] .cfg-chip:has(input[value="{v1}"]) .cfg-chip-x').click()
    page.wait_for_timeout(120)
    check(chk0.is_checked() == s0 and chk1.is_checked() == s1,
          "admin: × 클릭(취소)이 다른 체크박스 상태를 바꾸지 않음")
    page.locator(f'#courseFields details[data-key="courses0"] .cfg-chip:has(input[value="{v0}"]) label').click()
    page.wait_for_timeout(100)
    check(chk0.is_checked() != s0, "admin: 라벨 클릭으로 체크박스 토글 정상")
    st = save_local()
    check((v0 in st["courses"][0]["components"]) == (not s0), "admin: 체크박스 토글 결과가 코스 components 에 반영")
    page.locator(f'#courseFields details[data-key="courses0"] .cfg-chip:has(input[value="{v0}"]) label').click()
    page.wait_for_timeout(100)
    check(chk0.is_checked() == s0, "admin: 체크박스 원상 복귀")

    # ---- 9) 기존 기능: 위쪽 수액 제품 섹션 추가·이름·금기·삭제 + ↑ 위로 + cw ----
    dlg["mode"] = "accept"
    page.click('#courseFields [data-add="products"]')
    page.wait_for_timeout(150)
    idx = len(base_ids)
    st = save_local()
    check(len(st["products"]) == idx + 1 and st["products"][idx]["name"] == "새 제품",
          "admin: 위쪽 '수액 제품' + 제품 추가 유지")
    check(page.evaluate("() => document.querySelector('#courseFields details[data-key=\"products" + str(idx) + "\"]').open") is True,
          "admin: 새 제품 카드 열림")
    page.fill(f'#courseFields [data-f="products.{idx}.name"]', "상단 추가 테스트")
    page.locator(f'#courseFields input[data-c="products.{idx}.exclude"]').first.click()
    page.wait_for_timeout(100)
    st = save_local()
    check(st["products"][idx]["name"] == "상단 추가 테스트" and len(st["products"][idx]["exclude"]) == 1,
          "admin: 위쪽 제품명 수정·금기(exclude) 체크 유지")
    dlg["messages"].clear()
    page.click(f'#courseFields details[data-key="products{idx}"] button[data-del="products"]')
    page.wait_for_timeout(150)
    check(dlg["messages"] == ["「상단 추가 테스트」 항목을 삭제할까요?"],
          f"admin: 위쪽 제품 삭제 confirm 문구 유지 — {dlg['messages']}")
    st = save_local()
    check(len(st["products"]) == idx, "admin: 위쪽 제품 삭제 → 제품 수 원복")
    check(page.locator('#courseFields button[data-up="products"]').count() >= 1
          and page.locator('#courseFields button[data-up="courses"]').count() >= 1,
          "admin: ↑ 위로 버튼 유지")

    # 위쪽 섹션 삭제는 기존대로 모든 카드를 닫으므로 다시 펼침
    page.evaluate("() => document.querySelectorAll('#courseFields details').forEach(d => d.open = true)")
    page.wait_for_timeout(100)

    cw = page.locator('#courseFields details[data-key="courses0"] input[data-c="courses.0.cw"]').first
    cwv = cw.get_attribute("value")
    cws = cw.is_checked()
    page.locator(f'#courseFields details[data-key="courses0"] label:has(input[data-c="courses.0.cw"][value="{cwv}"])').click()
    page.wait_for_timeout(100)
    st = save_local()
    check((cwv in st["courses"][0]["cw"]) == (not cws), "admin: 추천 증상(cw) 체크 토글 유지")
    page.locator(f'#courseFields details[data-key="courses0"] label:has(input[data-c="courses.0.cw"][value="{cwv}"])').click()
    page.wait_for_timeout(100)

    # ---- 스크린샷 (코스 · 패키지 포함 제품 영역) ----
    page.locator('#courseFields details[data-key="courses0"]').scroll_into_view_if_needed()
    page.wait_for_timeout(200)
    page.locator('#courseFields details[data-key="courses0"]').screenshot(path=str(OUT / "admin-course-components.png"))
    page.locator('#courseFields details[data-key="packages0"]').scroll_into_view_if_needed()
    page.wait_for_timeout(200)
    page.locator('#courseFields details[data-key="packages0"]').screenshot(path=str(OUT / "admin-package-items.png"))
    page.locator('#courseFields details[data-key="courses0"]').scroll_into_view_if_needed()
    page.wait_for_timeout(100)
    page.screenshot(path=str(OUT / "admin-desktop.png"))

    # ---- 모바일 390px ----
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(250)
    ow = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
    check(ow["sw"] <= ow["iw"] + 1, f"admin: 모바일 390px 가로 넘침 0 ({ow})")
    page.locator('#courseFields details[data-key="courses0"]').scroll_into_view_if_needed()
    page.wait_for_timeout(150)
    page.locator('#courseFields details[data-key="courses0"]').screenshot(path=str(OUT / "admin-course-mobile.png"))
    page.set_viewport_size({"width": 1280, "height": 900})

    # ---- 원격 저장 미호출 · 콘솔 에러 0 ----
    actions = [c.get("action") for c in mock.calls]
    check("saveConfig" not in actions, f"admin: 원격 저장 클릭 안 함 (모의 서버 호출: {sorted(set(a for a in actions if a))})")
    check(errs == [], f"admin: 콘솔/페이지 에러 0건 ({errs[:3]})")

    ctx.close()
    httpd.shutdown()


def main():
    part_a_static()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        part_b_admin(browser)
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
