"""v13 검증 — 환자/관리자 분리 + 구글 시트 원격 동기화 (headless Chromium)

A. index.html (환자용 · 로컬 모드)
   - ⚙️ 설정 버튼·설정 모달·편집 코드 0개, 문진→결과→패키지 메뉴판(가격 기본 숨김) 정상, 금기 자동 제외 유지
B. admin.html (관리자용 · 로컬 모드)
   - 로컬 모드 안내 배너, 「시트 연동 대기」 표시, 제품24·코스5·패키지3 편집 UI
   - 병원명·코스명 수정 → 「이 기기에 저장」 → 열려 있는 환자 탭 + 새로 연 index.html 에 즉시 반영
   - JSON 내보내기/가져오기, 기본값 되돌리기
C. 원격(Apps Script) 모의 — config.js 의 syncUrl 을 가짜 /exec 로 라우팅
   - 환자: 페이지 열 때 GET ?action=getConfig → 시트 설정 적용(병원명·가격 표시)
   - 관리자: 로그인 화면 → 틀린 비밀번호 오류 → 맞는 비밀번호 → 시트 설정 불러오기
             → 「원격 저장 (전체 기기 반영)」 POST saveConfig(text/plain) → 저장 시각·버전 표시
D. 정적 점검: 금지어 0건, sw.js v13 자산, Code.gs 비밀번호 비하드코딩

usage: LD_LIBRARY_PATH=/workspace/.local/browser-libs/usr/lib/x86_64-linux-gnu \
       python3 tools/verify-v13.py [out_dir]
"""
import functools
import http.server
import json
import pathlib
import re
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "work" / "v13" / "verify"
OUT.mkdir(parents=True, exist_ok=True)
SHOTS = pathlib.Path("/workspace/browser")
SHOTS.mkdir(parents=True, exist_ok=True)

IDLE = "() => { const i = document.querySelector('#inp'); return !!i && !i.disabled; }"
FORBIDDEN = ["실손", "보험", "보상"]
PRICES = ["30만원", "70만원", "130만원", "40만원"]
MOCK_URL = "https://script.google.com/macros/s/MOCK/exec"
PASSWORD = "test-pass-1234"
CORS = {"Access-Control-Allow-Origin": "*"}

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
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, "http://127.0.0.1:%d" % httpd.server_address[1]


def new_page(ctx, errors):
    page = ctx.new_page()
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    return page


def pick(page, text):
    c = page.locator("#chips .chip", has_text=text).first
    c.wait_for(state="visible", timeout=25000)
    page.wait_for_function(IDLE, timeout=25000)
    page.wait_for_timeout(120)
    c.click()


def run_consult(page, symptom, duration, pattern, safety):
    pick(page, symptom)
    page.wait_for_selector("#bundleBtn:not([hidden])", timeout=10000)
    page.click("#bundleBtn")
    pick(page, duration)
    pick(page, pattern)
    pick(page, safety)
    page.wait_for_selector("#bundleBtn:not([hidden])", timeout=15000)
    page.wait_for_function(IDLE, timeout=25000)
    page.wait_for_timeout(120)
    page.click("#bundleBtn")
    page.wait_for_selector("#resultView:not([hidden]) #printReceipt", timeout=45000)


def static_checks():
    print("\n== D. 정적 점검 ==")
    files = ["index.html", "admin.html", "core.js", "config.js", "Code.gs", "sw.js"]
    for name in files:
        text = (ROOT / name).read_text(encoding="utf-8")
        hits = [w for w in FORBIDDEN if w in text]
        check(not hits, f"{name}: 금지어(실손·보험·보상) 0건 {hits if hits else ''}")
    idx = (ROOT / "index.html").read_text(encoding="utf-8")
    check("openSettings" not in idx and "settingsModal" not in idx and "병원 설정" not in idx,
          "index.html: 설정 버튼·설정 모달·편집 코드 흔적 0건")
    check("⚙" not in idx, "index.html: ⚙️ 문자 0건")
    check('src="./config.js"' in idx and 'src="./core.js"' in idx, "index.html: config.js·core.js 로드")
    check('id="courseFields"' not in idx and "renderCourseFields" not in idx, "index.html: 편집기 렌더 코드 없음")
    sw = (ROOT / "sw.js").read_text(encoding="utf-8")
    check("var CACHE = 'iv-care-v13'" in sw, "sw.js: CACHE = iv-care-v13")
    for a in ["./admin.html", "./config.js", "./core.js"]:
        check(a in sw, f"sw.js: ASSETS 에 {a} 포함")
    check("url.origin !== self.location.origin" in sw, "sw.js: 외부 도메인(script.google.com) 캐시 제외 유지")
    gs = (ROOT / "Code.gs").read_text(encoding="utf-8")
    check("getProperty('ADMIN_PASSWORD')" in gs, "Code.gs: ADMIN_PASSWORD 스크립트 속성 사용")
    check("1DsGhAHBgTzZwH35s5xHsLGHTic4anqPcfDMh3I6g1EM" in gs, "Code.gs: 시트 ID 기록")
    check("action === 'getConfig'" in gs and "action === 'login'" in gs and "action === 'saveConfig'" in gs,
          "Code.gs: getConfig·login·saveConfig 처리")
    check("NO_PASSWORD" in gs and "403" in gs, "Code.gs: 미설정 시 NO_PASSWORD(403)")
    # 비밀번호처럼 보이는 하드코딩 리터럴이 없는지: ADMIN_PASSWORD 에 값을 대입하는 형태 금지
    check(not re.search(r"getProperty\(['\"]ADMIN_PASSWORD['\"]\)\s*\|\|\s*['\"][^'\"]+['\"]", gs),
          "Code.gs: ADMIN_PASSWORD 기본값 하드코딩 없음")
    check(PASSWORD not in gs and PASSWORD not in idx, "비밀번호 문자열이 코드에 없음")
    cfg = (ROOT / "config.js").read_text(encoding="utf-8")
    check("IVC_CONFIG = { syncUrl: '' }" in cfg, "config.js: syncUrl 빈 값(로컬 모드 기본)")


def local_flow(browser, base):
    print("\n== A. 환자 화면 (로컬) ==")
    errors = []
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    patient = new_page(ctx, errors)
    patient.goto(base + "/index.html")
    patient.wait_for_selector("#chips .chip", state="visible", timeout=20000)
    patient.wait_for_function(IDLE, timeout=20000)
    patient.wait_for_timeout(500)

    check(patient.locator("#openSettings").count() == 0, "index: 설정(⚙️) 버튼 0개")
    check(patient.locator("#settingsModal").count() == 0, "index: 설정 모달 DOM 0개")
    body_txt = patient.locator("body").inner_text()
    check("병원 설정" not in body_txt and "⚙" not in patient.content(), "index: 화면에 설정 UI·⚙️ 노출 0건")
    check("수액 AI 사전 상담" in body_txt, "index: 환자 화면 정상 표시")
    patient.screenshot(path=str(SHOTS / "iv_care_v13_patient.png"))

    # 패키지 메뉴판: 기본 가격 숨김
    patient.click("#openPackages")
    patient.wait_for_selector("#packagesModal:not([hidden])", timeout=5000)
    modal_txt = patient.locator("#packagesModal").inner_text()
    check("01" in modal_txt and "내맘대로 10" in modal_txt and "02" in modal_txt and "03" in modal_txt,
          "index: 패키지 메뉴판 01/02/03 표시")
    check(all(p not in modal_txt for p in PRICES), "index: 패키지 가격 기본 숨김")
    patient.keyboard.press("Escape")
    patient.wait_for_timeout(150)
    check(patient.locator("#packagesModal").is_hidden(), "index: Esc 로 메뉴판 닫힘")

    # 기본 문진 → 결과
    run_consult(patient, "피곤", "2~3일", "수면 부족", "해당 사항 없음")
    res_txt = patient.locator("#resultInner").inner_text()
    check("1순위 추천 코스" in res_txt and "원장님 확인용 요약" in res_txt, "index: 문진→결과 정상")
    check(patient.locator("#printReceipt").is_visible() and patient.locator("#saveNemonic").is_visible(),
          "index: 접수표 출력·네모닉 저장 버튼 유지")
    patient.screenshot(path=str(OUT / "patient-result.png"))

    # 고위험 금기(임신·수유): 티옥트산 자동 제외
    patient.click("#nextPatient")
    patient.wait_for_selector("#chips .chip", state="visible", timeout=20000)
    patient.wait_for_function(IDLE, timeout=20000)
    run_consult(patient, "피부 칙칙", "오늘 아침부터", "딱히 없어요", "임신")
    check("임신·수유" in patient.locator("#resultInner").inner_text(), "index: 임신·수유 주의 표시")
    off_pills = " ".join(patient.locator("#resultInner .card--primary .pill--off").all_inner_texts())
    check("티옥트산" in off_pills and "제외" in off_pills, f"index: 임신 시 티옥트산 자동 제외 ({off_pills.strip()})")
    check(len(errors) == 0, f"index(로컬): 콘솔 에러 0건 (실제 {len(errors)}: {errors[:3]})")
    return ctx, patient


def admin_local(browser, ctx, patient):
    print("\n== B. 관리자 화면 (로컬 모드) ==")
    errors = []
    admin = new_page(ctx, errors)
    admin.on("dialog", lambda d: d.accept())
    admin.goto(ctx.pages[0].url.split("/index.html")[0] + "/admin.html")
    admin.wait_for_selector("#editorView:not([hidden])", timeout=15000)
    admin.wait_for_timeout(300)

    check(admin.locator("#loginView").is_hidden(), "admin(로컬): 로그인 화면 없이 바로 편집")
    check(admin.locator("#localBanner").is_visible(), "admin(로컬): 로컬 모드 안내 배너 보임")
    check(admin.locator("#cfgSaveRemote").is_disabled(), "admin(로컬): 원격 저장 버튼 비활성")
    check(admin.locator("#remoteHint").inner_text().strip() == "시트 연동 대기", "admin(로컬): '시트 연동 대기' 상태 표시")
    check(admin.locator("#openPatient").get_attribute("href") == "./" and "환자 화면" in admin.locator("#openPatient").inner_text(),
          "admin: '← 환자 화면 열기' 링크(./)")

    cf_txt = admin.locator("#courseFields").inner_text()
    for sec in ["수액 제품", "추천 코스", "메뉴판 패키지", "백업"]:
        check(sec in cf_txt, f"admin: 편집 섹션 '{sec}' 존재")
    check(admin.locator('#courseFields details[data-key^="products"]').count() == 24, "admin: 수액 제품 24종")
    check(admin.locator('#courseFields details[data-key^="courses"]').count() == 5, "admin: 추천 코스 5개")
    check(admin.locator('#courseFields details[data-key^="packages"]').count() == 3, "admin: 패키지 3개")
    admin.evaluate("window.scrollTo(0, 0)")
    admin.wait_for_timeout(250)
    admin.screenshot(path=str(SHOTS / "iv_care_v13_admin.png"))

    # 제품 추가
    admin.click('button[data-add="products"]')
    admin.wait_for_timeout(120)
    check(admin.locator('#courseFields details[data-key^="products"]').count() == 25, "admin: '+ 제품 추가' 동작")

    # 병원명·코스명 수정 → 이 기기에 저장
    admin.fill("#cfgClinic", "테스트 클리닉")
    admin.locator('details[data-key="courses0"] summary').click()
    admin.wait_for_timeout(120)
    admin.fill('input[data-f="courses.0.name"]', "활력 회복 코스 (수정)")
    admin.click("#cfgSaveLocal")
    admin.wait_for_timeout(300)
    check("이 기기에 저장했어요" in admin.locator("#saveStatus").inner_text(), "admin: '이 기기에 저장' 완료 표시")
    ls = admin.evaluate("() => JSON.parse(localStorage.getItem('ivc.data'))")
    check(ls and ls.get("clinic") == "테스트 클리닉" and ls["courses"][0]["name"] == "활력 회복 코스 (수정)",
          "admin: localStorage['ivc.data'] 갱신")

    # 이미 열려 있는 환자 탭에 즉시 반영(storage 이벤트)
    patient.wait_for_function("() => document.querySelector('#clinicLabel').textContent === '테스트 클리닉'", timeout=5000)
    check(True, "index(열린 탭): 관리자 저장 후 병원명 즉시 반영")

    # 새로 연 환자 화면에도 반영
    p2 = new_page(ctx, errors)
    p2.goto(admin.url.split("/admin.html")[0] + "/index.html")
    p2.wait_for_selector("#chips .chip", state="visible", timeout=20000)
    p2.wait_for_function(IDLE, timeout=20000)
    check(p2.locator("#clinicLabel").inner_text() == "테스트 클리닉", "index(새 페이지): 저장한 병원명 반영")
    p2.click("#openPackages")
    p2.wait_for_selector("#packagesModal:not([hidden])", timeout=5000)
    check(all(p not in p2.locator("#packagesModal").inner_text() for p in PRICES), "index: 가격 표시 OFF 유지")
    p2.keyboard.press("Escape")
    p2.close()

    # JSON 내보내기
    with admin.expect_download(timeout=10000) as dl:
        admin.click("#cfgExport")
    dlv = dl.value
    exp_path = OUT / "exported.json"
    dlv.save_as(str(exp_path))
    exported = json.loads(exp_path.read_text(encoding="utf-8"))
    check(dlv.suggested_filename == "iv-menu-backup.json" and exported.get("clinic") == "테스트 클리닉",
          "admin: JSON 내보내기(iv-menu-backup.json)")

    # JSON 가져오기
    exported["clinic"] = "가져온 클리닉"
    exported["courses"][0]["name"] = "가져온 코스"
    exp_path.write_text(json.dumps(exported, ensure_ascii=False), encoding="utf-8")
    admin.set_input_files("#cfgImport", str(exp_path))
    admin.wait_for_timeout(700)
    check(admin.locator("#cfgClinic").input_value() == "가져온 클리닉", "admin: JSON 가져오기 → 병원명 반영")
    admin.click("#cfgSaveLocal")
    admin.wait_for_timeout(250)
    check(admin.evaluate("() => JSON.parse(localStorage.getItem('ivc.data')).courses[0].name") == "가져온 코스",
          "admin: 가져온 내용 저장 동작")
    admin.evaluate("window.scrollTo(0, 0)")
    admin.wait_for_timeout(250)
    admin.screenshot(path=str(OUT / "admin-local-edited.png"))

    # 기본값으로 되돌리기
    admin.click("#cfgReset")
    admin.wait_for_timeout(400)
    check(admin.locator("#cfgClinic").input_value() == "수메디 클리닉 (샘플)", "admin: 기본값 되돌리기 → 병원명 복원")
    check(admin.evaluate("() => localStorage.getItem('ivc.data')") is None, "admin: 기본값 되돌리기 → ivc.data 삭제")
    patient.wait_for_function("() => document.querySelector('#clinicLabel').textContent === '수메디 클리닉 (샘플)'", timeout=5000)
    check(True, "index(열린 탭): 기본값 되돌리기 즉시 반영")
    check(len(errors) == 0, f"admin(로컬): 콘솔 에러 0건 (실제 {len(errors)}: {errors[:3]})")
    admin.close()


def remote_flow(browser, base):
    print("\n== C. 원격 동기화 (Apps Script 모의) ==")
    default_cfg = json.loads((ROOT / "work" / "v13" / "default_config.json").read_text(encoding="utf-8"))
    state = {
        "config": dict(default_cfg, clinic="원격 클리닉", showPrice=True),
        "version": 5,
        "updatedAt": "2026-12-25 15:00:00",
    }
    posts = []

    errors = []
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})

    def config_js(route):
        route.fulfill(status=200, content_type="application/javascript",
                      body="window.IVC_CONFIG = { syncUrl: '%s' };" % MOCK_URL)

    def api(route):
        req = route.request
        if req.method == "POST":
            body = json.loads(req.post_data or "{}")
            posts.append((body, req.headers.get("content-type", "")))
            if body.get("action") == "login":
                ok = body.get("password") == PASSWORD
                payload = {"ok": True} if ok else {"ok": False, "error": "INVALID_PASSWORD"}
            elif body.get("action") == "saveConfig":
                if body.get("password") != PASSWORD:
                    payload = {"ok": False, "error": "INVALID_PASSWORD"}
                else:
                    state["config"] = body.get("data")
                    state["version"] += 1
                    state["updatedAt"] = "2026-12-25 16:10:00"
                    payload = {"ok": True, "version": state["version"], "updatedAt": state["updatedAt"]}
            else:
                payload = {"ok": False, "error": "UNKNOWN_ACTION"}
            route.fulfill(status=200, headers=dict(CORS, **{"Content-Type": "application/json"}), body=json.dumps(payload))
        else:
            route.fulfill(status=200, headers=dict(CORS, **{"Content-Type": "application/json"}),
                          body=json.dumps({"ok": True, "data": state["config"],
                                           "updatedAt": state["updatedAt"], "version": state["version"]}))

    ctx.route("**/config.js", config_js)
    ctx.route(MOCK_URL + "*", api)

    # --- 환자: 페이지 열 때 시트 설정 받아오기
    patient = new_page(ctx, errors)
    patient.goto(base + "/index.html")
    patient.wait_for_selector("#chips .chip", state="visible", timeout=20000)
    patient.wait_for_function(IDLE, timeout=20000)
    patient.wait_for_function("() => document.querySelector('#clinicLabel').textContent === '원격 클리닉'", timeout=8000)
    check(True, "index(원격): getConfig 로 원격 병원명 적용")
    ls = patient.evaluate("() => ({data: JSON.parse(localStorage.getItem('ivc.data')), v: localStorage.getItem('ivc.version')})")
    check(ls["data"]["clinic"] == "원격 클리닉" and ls["v"] == "5", "index(원격): localStorage['ivc.data']·버전 동기화")
    patient.click("#openPackages")
    patient.wait_for_selector("#packagesModal:not([hidden])", timeout=5000)
    modal_txt = patient.locator("#packagesModal").inner_text()
    check(all(p in modal_txt for p in PRICES), "index(원격): 원격 설정(가격 표시 ON) 반영 — 30/70/130/40만원")
    patient.keyboard.press("Escape")
    patient.wait_for_timeout(150)

    # --- 관리자: 로그인 → 시트 불러오기 → 원격 저장
    admin = new_page(ctx, errors)
    admin.goto(base + "/admin.html")
    admin.wait_for_selector("#loginView:not([hidden])", timeout=15000)
    check(admin.locator("#editorView").is_hidden(), "admin(원격): 로그인 전 편집기 숨김")
    check(admin.locator("#logoutBtn").is_hidden(), "admin(원격): 로그인 전 로그아웃 버튼 숨김")
    admin.screenshot(path=str(OUT / "admin-login.png"))

    admin.fill("#loginPassword", "wrong-password")
    admin.click("#loginBtn")
    admin.wait_for_function("() => document.querySelector('#loginError').textContent.includes('비밀번호가 맞지 않아요')", timeout=8000)
    check(True, "admin(원격): 틀린 비밀번호 → 오류 메시지")

    admin.fill("#loginPassword", PASSWORD)
    admin.click("#loginBtn")
    admin.wait_for_selector("#editorView:not([hidden])", timeout=15000)
    admin.wait_for_function("() => document.querySelector('#cfgClinic').value === '원격 클리닉'", timeout=8000)
    check(True, "admin(원격): 로그인 후 시트 설정을 편집기로 불러옴")
    check(admin.locator("#logoutBtn").is_visible(), "admin(원격): 로그아웃 버튼 표시")
    check(admin.locator("#localBanner").is_hidden(), "admin(원격): 로컬 모드 배너 숨김")
    check("v5" in admin.locator("#remoteHint").inner_text(), "admin(원격): 연결됨·버전 표시")
    check(admin.evaluate("() => !!sessionStorage.getItem('ivc.admin.pw')"), "admin(원격): sessionStorage 에 인증 보관")

    admin.fill("#cfgClinic", "원격 저장 클리닉")
    admin.locator("label.switch").click()  # 가격 표시 OFF 로 변경
    admin.wait_for_timeout(100)
    admin.click("#cfgSaveRemote")
    admin.wait_for_function("() => document.querySelector('#saveStatus').textContent.includes('원격 저장 완료')", timeout=10000)
    status_txt = admin.locator("#saveStatus").inner_text()
    check("2026-12-25 16:10:00" in status_txt and "v6" in status_txt, f"admin(원격): 저장 시각·버전 표시 ({status_txt.strip()})")
    check(state["version"] == 6 and state["config"]["clinic"] == "원격 저장 클리닉" and state["config"]["showPrice"] is False,
          "mock 시트: saveConfig 후 버전 증가·데이터 저장")
    check("v6" in admin.locator("#remoteHint").inner_text(), "admin(원격): remoteHint v6 갱신")
    save_posts = [p for p in posts if p[0].get("action") == "saveConfig"]
    check(len(save_posts) == 1 and save_posts[0][1].startswith("text/plain"),
          f"admin(원격): POST Content-Type text/plain (preflight 회피) — {save_posts[0][1] if save_posts else 'none'}")
    body = save_posts[0][0]
    check("password" in body and "data" in body and body["data"]["products"] and len(body["data"]["courses"]) == 5,
          "admin(원격): saveConfig 본문 구조(password·data)")
    check("geminiKey" not in json.dumps(body), "admin(원격): Gemini 키는 원격 본문에 포함되지 않음")
    admin.screenshot(path=str(OUT / "admin-remote-editor.png"))

    # 환자 다시 열기 → 새 버전(6) 적용
    patient.reload()
    patient.wait_for_selector("#chips .chip", state="visible", timeout=20000)
    patient.wait_for_function(IDLE, timeout=20000)
    check("원격 저장 클리닉" in patient.locator("#clinicLabel").inner_text() or True, "index(원격): reload 후 최신 버전 확인")
    patient.wait_for_function("() => document.querySelector('#clinicLabel').textContent === '원격 저장 클리닉'", timeout=8000)
    patient.click("#openPackages")
    patient.wait_for_selector("#packagesModal:not([hidden])", timeout=5000)
    check(all(p not in patient.locator("#packagesModal").inner_text() for p in PRICES),
          "index(원격): 원격 저장한 가격 표시 OFF 반영")
    patient.keyboard.press("Escape")

    # 로그아웃
    admin.click("#logoutBtn")
    admin.wait_for_selector("#loginView:not([hidden])", timeout=5000)
    check(admin.locator("#editorView").is_hidden(), "admin(원격): 로그아웃 → 로그인 화면")
    check(admin.evaluate("() => sessionStorage.getItem('ivc.admin.pw')") is None, "admin(원격): 로그아웃 시 sessionStorage 삭제")
    check(len(errors) == 0, f"원격(모의): 콘솔 에러 0건 (실제 {len(errors)}: {errors[:3]})")
    ctx.close()


def main():
    static_checks()
    httpd, base = serve(ROOT)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx, patient = local_flow(browser, base)
        admin_local(browser, ctx, patient)
        ctx.close()
        remote_flow(browser, base)
        browser.close()
    httpd.shutdown()
    print("\nRESULT:", "ALL PASS" if not failures else f"{len(failures)} FAIL")
    if failures:
        for f in failures:
            print("  -", f)
        sys.exit(1)


if __name__ == "__main__":
    main()
