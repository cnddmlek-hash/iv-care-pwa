"""v17 검증 — 관리자 「＋ 새 병원 추가」 한글 병원명 바로 입력 → 영문 주소 ID 자동 생성.

A. 정적 점검: sw.js CACHE = iv-care-v17, Code.gs 미수정 확인(파일 해시는 git diff 로 별도),
   admin.html 에 새 prompt 문구 포함·옛 '새 병원 ID' prompt 제거
B. admin.html (Apps Script 모의 서버):
   1) 한글 '하우스 내과' 입력 → 두 번째 prompt 없이 즉시 생성 · #cfgClinic='하우스 내과'
      · #clinicUrl 에 ?clinic=h-xxxxxx (Code.gs 정규식 통과) · 드롭다운 '하우스 내과 (h-xxxxxx)'
      · 토스트에 병원명·주소 ID
   2) 원격 저장 payload clinic = 자동 슬러그 · data.clinic = '하우스 내과' (Code.gs 정규식 통과)
   3) default ↔ 새 병원 전환: 라벨 유지, 원격 getConfig 이름 반영
   4) 서버 listClinics 에만 있는 병원 → 처음엔 ID만, 선택 후 원격 이름 반영 '리모트 의원 (remote1)'
   5) 영문 이름 'house' → 슬러그 그대로 house
   6) 같은 이름 다시 추가 → 새로 만들지 않고 기존 병원으로 전환 (중복 0)
   7) 빈 입력 → 안내 토스트만, 생성 0 / 취소(null) → 변화 0
   콘솔 에러 0건

usage: LD_LIBRARY_PATH=/workspace/.local/browser-libs/usr/lib/x86_64-linux-gnu \\
       python3 tools/verify-v17.py [out_dir]
"""
import functools
import http.server
import json
import pathlib
import re
import sys
import threading
import urllib.parse

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "work" / "v17" / "verify"
OUT.mkdir(parents=True, exist_ok=True)

PASSWORD = "test-pass-1234"
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")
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


def load_default_cfg():
    p = ROOT / "work" / "v13" / "default_config.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["clinic"] = "수메디 클리닉 (샘플)"
    return d


class ApiMock:
    """Apps Script(/exec) 모의 서버 — 실제 시트에 닿지 않는다."""

    def __init__(self):
        self.default_cfg = load_default_cfg()
        self.configs = {"default": self.default_cfg}
        self.versions = {"default": 1}
        self.save_payloads = []
        self.list_calls = []

    def handle(self, route):
        req = route.request
        url = req.url
        q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        body = None
        if req.method == "POST":
            try:
                body = json.loads(req.post_data or "{}")
            except Exception:
                body = {}
        h = {"Access-Control-Allow-Origin": "*"}
        if req.method == "GET":
            action = (q.get("action") or [""])[0]
            if action == "getConfig":
                cl = (q.get("clinic") or ["default"])[0]
                data = self.configs.get(cl)
                route.fulfill(status=200, content_type="application/json", headers=h,
                              body=json.dumps({"ok": True, "clinic": cl, "data": data,
                                               "updatedAt": "2026-12-25 21:00:00" if data else "",
                                               "version": self.versions.get(cl, 1 if data else 0)},
                                              ensure_ascii=False))
                return
            if action == "listClinics":
                self.list_calls.append(1)
                route.fulfill(status=200, content_type="application/json", headers=h,
                              body=json.dumps({"ok": True, "clinics": list(self.configs.keys())}))
                return
            route.fulfill(status=200, content_type="application/json", headers=h,
                          body=json.dumps({"ok": True, "configured": True, "api": "v15"}))
            return
        action = body.get("action") if isinstance(body, dict) else ""
        if action == "login":
            if str(body.get("password")) == PASSWORD:
                route.fulfill(status=200, content_type="application/json", headers=h, body=json.dumps({"ok": True}))
            else:
                route.fulfill(status=200, content_type="application/json", headers=h,
                              body=json.dumps({"ok": False, "error": "INVALID_PASSWORD", "code": 401}))
            return
        if action == "saveConfig":
            if str(body.get("password")) != PASSWORD:
                route.fulfill(status=200, content_type="application/json", headers=h,
                              body=json.dumps({"ok": False, "error": "INVALID_PASSWORD", "code": 401}))
                return
            self.save_payloads.append(body)
            cl = str(body.get("clinic") or "")
            # Code.gs normClinic_ 과 동일한 규칙
            if not SLUG_RE.match(cl):
                route.fulfill(status=200, content_type="application/json", headers=h,
                              body=json.dumps({"ok": False, "error": "BAD_CLINIC"}))
                return
            self.configs[cl] = body.get("data")
            self.versions[cl] = self.versions.get(cl, 0) + 1
            route.fulfill(status=200, content_type="application/json", headers=h,
                          body=json.dumps({"ok": True, "clinic": cl, "version": self.versions[cl],
                                           "updatedAt": "2026-12-25 21:05:00"}, ensure_ascii=False))
            return
        route.fulfill(status=200, content_type="application/json", headers=h,
                      body=json.dumps({"ok": False, "error": "UNKNOWN_ACTION"}))


def static_checks():
    print("\n== A. 정적 점검 ==")
    sw = (ROOT / "sw.js").read_text(encoding="utf-8")
    check("var CACHE = 'iv-care-v17';" in sw, "sw.js: CACHE = iv-care-v17")
    adm = (ROOT / "admin.html").read_text(encoding="utf-8")
    check("추가할 병원명을 입력해 주세요" in adm, "admin.html: 첫 prompt 가 병원명 입력")
    check("새 병원 ID (영문 소문자" not in adm, "admin.html: 옛 영문 ID prompt 제거")
    check("makeClinicSlug" in adm and "'h-'" in adm, "admin.html: 한글 → h-xxxxxx 슬러그 자동 생성")
    check("clinicOptionLabel" in adm, "admin.html: 드롭다운 병원명(slug) 라벨")
    gs = (ROOT / "Code.gs").read_text(encoding="utf-8")
    check("if (!/^[a-z0-9][a-z0-9_-]{0,31}$/.test(s)) return allowNull ? null : 'default';" in gs,
          "Code.gs: clinic 정규식 그대로")


def option_texts(page):
    return page.eval_on_selector_all("#clinicSelect option", "els => els.map(e => [e.value, e.textContent])")


def main():
    static_checks()
    httpd, base = serve(ROOT)
    mock = ApiMock()
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        ctx.route("**/script.google.com/**", mock.handle)
        page = ctx.new_page()
        page.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
        answers = []

        def on_dialog(d):
            if d.type == "prompt":
                val = answers.pop(0) if answers else None
                if val is None:
                    d.dismiss()
                else:
                    d.accept(val)
            else:
                d.accept()

        page.on("dialog", on_dialog)

        print("\n== B. admin.html — 한글 병원명으로 바로 추가 ==")
        page.goto(base + "/admin.html")
        page.wait_for_selector("#loginView:not([hidden])", timeout=15000)
        page.fill("#loginPassword", PASSWORD)
        page.click("#loginBtn")
        page.wait_for_selector("#editorView:not([hidden])", timeout=15000)
        page.wait_for_timeout(900)

        # 1) 한글 병원명 입력 → 즉시 생성
        answers.append("하우스 내과")
        page.click("#clinicAdd")
        page.wait_for_function("() => document.querySelector('#cfgClinic').value === '하우스 내과'", timeout=5000)
        page.wait_for_timeout(150)
        check(page.locator("#cfgClinic").input_value() == "하우스 내과", "#cfgClinic 값 = '하우스 내과'")
        opts = option_texts(page)
        new_slugs = [v for v, t in opts if v not in ("default", "house", "remote1")]
        check(len(new_slugs) == 1, f"새 병원 1개 추가 ({new_slugs})")
        slug = new_slugs[0] if new_slugs else ""
        check(bool(SLUG_RE.match(slug)) and slug.startswith("h-") and len(slug) == 8,
              f"자동 슬러그가 Code.gs 정규식 충족 · h- + 6자 ({slug})")
        check(page.locator("#clinicSelect").input_value() == slug, f"드롭다운 선택 = {slug}")
        label = dict(opts).get(slug, "")
        check(label == f"하우스 내과 ({slug})", f"드롭다운 라벨 '하우스 내과 ({slug})' ({label})")
        url_txt = page.locator("#clinicUrl").inner_text()
        check(url_txt.endswith("?clinic=" + slug), f"#clinicUrl 에 ?clinic={slug} ({url_txt})")
        qt = page.evaluate("() => new URLSearchParams(location.search).get('clinic')")
        check(True, f"페이지 URL 쿼리 (참고): {qt}")
        toast_txt = page.locator("#toast").inner_text()
        check("하우스 내과" in toast_txt and ("주소 ID: " + slug) in toast_txt and "원격 저장" in toast_txt,
              f"토스트: 병원명·주소 ID·원격 저장 안내 ({toast_txt})")
        check(page.locator("#remoteHint").inner_text() == f"연결됨 · {slug} · 아직 저장된 설정 없음",
              f"생성 직후 원격 상태 표시가 새 병원으로 바뀜 ({page.locator('#remoteHint').inner_text()})")
        page.screenshot(path=str(OUT / "admin_clinic_ko_created.png"), full_page=False)

        # 2) 원격 저장 payload
        page.click("#cfgSaveRemote")
        page.wait_for_function("() => document.querySelector('#saveStatus').textContent.indexOf('원격 저장 완료') >= 0", timeout=8000)
        check(len(mock.save_payloads) == 1, f"saveConfig 1회 전송 ({len(mock.save_payloads)})")
        p = mock.save_payloads[-1] if mock.save_payloads else {}
        check(p.get("clinic") == slug and bool(SLUG_RE.match(str(p.get("clinic")))),
              f"saveConfig.clinic = {p.get('clinic')} (정규식 통과)")
        check(p.get("data", {}).get("clinic") == "하우스 내과", f"saveConfig.data.clinic = {p.get('data', {}).get('clinic')}")
        check(page.locator("#remoteHint").inner_text().find(slug) >= 0, f"원격 저장 후 상태 표시 ({page.locator('#remoteHint').inner_text()})")
        page.wait_for_timeout(400)
        check(dict(option_texts(page)).get(slug) == f"하우스 내과 ({slug})", "원격 저장 후 드롭다운 라벨 유지")

        # 3) default 로 전환 후 다시 새 병원
        page.select_option("#clinicSelect", "default")
        page.wait_for_function("() => document.querySelector('#cfgClinic').value === '수메디 클리닉 (샘플)'", timeout=5000)
        page.wait_for_timeout(500)
        check(dict(option_texts(page)).get(slug) == f"하우스 내과 ({slug})", "default 로 전환해도 새 병원 라벨 유지")
        page.select_option("#clinicSelect", slug)
        page.wait_for_function("() => document.querySelector('#cfgClinic').value === '하우스 내과'", timeout=5000)
        page.wait_for_timeout(600)
        check(page.locator("#cfgClinic").input_value() == "하우스 내과", "새 병원으로 되돌아오면 병원명 유지")

        # 4) 서버에만 있는 병원 → 원격 getConfig 이름 반영
        mock.configs["remote1"] = dict(mock.default_cfg, clinic="리모트 의원")
        mock.versions["remote1"] = 3
        page.reload()
        page.wait_for_selector("#editorView:not([hidden])", timeout=15000)
        page.wait_for_timeout(900)
        opts2 = dict(option_texts(page))
        check(opts2.get("remote1") == "remote1", f"서버 목록에만 있는 병원은 처음엔 ID만 ({opts2.get('remote1')})")
        check(opts2.get(slug) == f"하우스 내과 ({slug})", f"새로고침 후에도 로컬 병원명 라벨 유지 ({opts2.get(slug)})")
        page.select_option("#clinicSelect", "remote1")
        page.wait_for_function("() => document.querySelector('#cfgClinic').value === '리모트 의원'", timeout=6000)
        page.wait_for_timeout(500)
        check(dict(option_texts(page)).get("remote1") == "리모트 의원 (remote1)",
              f"원격 getConfig 병원명이 드롭다운에 반영 ({dict(option_texts(page)).get('remote1')})")

        # 5) 영문 이름은 그대로 슬러그
        answers.append("house")
        page.click("#clinicAdd")
        page.wait_for_function("() => document.querySelector('#cfgClinic').value === 'house'", timeout=5000)
        page.wait_for_timeout(200)
        check(page.locator("#clinicSelect").input_value() == "house", "영문 이름 'house' → 슬러그 그대로 house")
        check(dict(option_texts(page)).get("house") == "house", "영문 이름 드롭다운 라벨 house")
        check(page.locator("#clinicUrl").inner_text().endswith("?clinic=house"), "주소 ?clinic=house")

        # 6) 같은 이름 다시 추가 → 기존 병원으로 전환
        before = len(option_texts(page))
        answers.append("하우스 내과")
        page.click("#clinicAdd")
        page.wait_for_function("() => document.querySelector('#cfgClinic').value === '하우스 내과'", timeout=5000)
        page.wait_for_timeout(250)
        opts3 = option_texts(page)
        check(len(opts3) == before and sum(1 for v, t in opts3 if t.startswith("하우스 내과")) == 1,
              f"같은 이름 재입력 → 중복 생성 없이 기존 병원 전환 ({len(opts3)}개)")
        check(page.locator("#clinicSelect").input_value() == slug, f"기존 슬러그 선택 ({page.locator('#clinicSelect').input_value()})")
        check("이미 있는 병원" in page.locator("#toast").inner_text(), f"이미 있는 병원 안내 ({page.locator('#toast').inner_text()})")

        # 7) 빈 입력·취소
        before = len(option_texts(page))
        answers.append("   ")
        page.click("#clinicAdd")
        page.wait_for_timeout(350)
        check(len(option_texts(page)) == before, "빈 입력 → 생성 0")
        check("병원명을 입력해 주세요" in page.locator("#toast").inner_text(), f"빈 입력 안내 ({page.locator('#toast').inner_text()})")
        answers.append(None)
        page.click("#clinicAdd")
        page.wait_for_timeout(350)
        check(len(option_texts(page)) == before, "취소(null) → 변화 0")

        page.screenshot(path=str(OUT / "admin_clinic_ko_final.png"), full_page=False)
        page.close()
        browser.close()
    httpd.shutdown()

    print("\n== 콘솔 에러 ==")
    check(len(errors) == 0, f"콘솔 에러 0건 ({errors[:5]})")
    print("\n==================================================")
    if failures:
        print(f"FAILED {len(failures)}건:")
        for f in failures:
            print(" -", f)
        sys.exit(1)
    print("ALL PASS")


if __name__ == "__main__":
    main()
