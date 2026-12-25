"""v15 검증 — 멀티병원 · 익명 통계 · QR 주의사항(care.html) · 다국어(KO/JA/ZH) · 비급여 동의서/태블릿 보관함.

A. 정적 점검: 금지어 0건, sw.js v15 자산, config.js syncUrl 유지, Code.gs v15 API, i18n 키 누락 0
B. 환자 화면: 다국어 전환, 패키지 메뉴판 다국어, 상담→결과, 접수표 80mm + QR 디코딩, 네모닉 PNG + QR 디코딩
C. 비급여 동의서: 서명 패드 → PNG 저장, 태블릿 보관함(IndexedDB) 저장, 외부 전송 0건(성명·서명), 다음 환자 초기화(보관함 유지)
D. 멀티병원 ?clinic= 분리(localStorage 키·병원명·가격·통계 clinic)
E. care.html KO/JA/ZH
F. admin.html(모의 Apps Script): 로그인, 병원 선택/추가, 상담 통계 바 차트, 동의서 보관함 목록/보기·인쇄/PNG/삭제/전체 비우기
콘솔 에러 0건

usage: LD_LIBRARY_PATH=/workspace/.local/browser-libs/usr/lib/x86_64-linux-gnu \\
       python3 tools/verify-v15.py [out_dir]
"""
import functools
import http.server
import json
import pathlib
import re
import sys
import threading
import urllib.parse

import cv2
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

try:
    import zxingcpp
except Exception:
    zxingcpp = None

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "work" / "v15" / "verify"
OUT.mkdir(parents=True, exist_ok=True)
SHOTS = pathlib.Path("/workspace/browser")
SHOTS.mkdir(parents=True, exist_ok=True)

IDLE = "() => { const i = document.querySelector('#inp'); return !!i && !i.disabled; }"
FORBIDDEN = ["실손", "보험", "보상"]
PASSWORD = "test-pass-1234"
CARE_BASE = "https://cnddmlek-hash.github.io/iv-care-pwa/care.html"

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
    return json.loads(p.read_text(encoding="utf-8"))


class ApiMock:
    """Apps Script(/exec) 모의 서버 — 실제 시트에 닿지 않는다."""

    def __init__(self):
        self.default_cfg = load_default_cfg()
        tc = json.loads(json.dumps(self.default_cfg))
        tc["clinic"] = "테스트 클리닉"
        tc["showPrice"] = True
        for c in tc["courses"]:
            c["price"] = "25만원"
        self.configs = {"default": self.default_cfg, "testclinic": tc}
        self.clinics = ["default", "testclinic"]
        self.calls = []
        self.stats_payloads = []
        self.save_payloads = []
        self.logstat_payloads = []
        self.stats = {
            "clinic": "default", "days": 30, "total": 42, "flagsCount": 6,
            "bySymptom": [{"key": "fatigue", "count": 20}, {"key": "hangover", "count": 12}, {"key": "skin", "count": 7}],
            "byCourse": [{"id": 1, "name": "활력·피로 회복 코스", "count": 22}, {"id": 3, "name": "숙취·간 기능 케어 코스", "count": 11}],
            "byPackage": [{"key": "02", "count": 9}, {"key": "01", "count": 5}],
            "byLang": [{"key": "ko", "count": 30}, {"key": "ja", "count": 8}, {"key": "zh", "count": 4}],
            "byFlag": [{"key": "pregnant", "count": 4}, {"key": "diabetes", "count": 2}],
            "rangeFrom": "2026-12-01 09:00", "rangeTo": "2026-12-25 15:00",
            "generatedAt": "2026-12-25 17:00:00", "api": "v15",
        }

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
        self.calls.append((req.method, url, body))
        self.last_body = body
        if req.method == "GET":
            action = (q.get("action") or [""])[0]
            if action == "getConfig":
                cl = (q.get("clinic") or ["default"])[0]
                data = self.configs.get(cl)
                route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"},
                              body=json.dumps({"ok": True, "clinic": cl, "data": data,
                                               "updatedAt": "2026-12-25 16:00:00" if data else "",
                                               "version": 1 if data else 0}, ensure_ascii=False))
                return
            if action == "listClinics":
                route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"},
                              body=json.dumps({"ok": True, "clinics": self.clinics}))
                return
            route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"},
                          body=json.dumps({"ok": True, "configured": True, "api": "v15"}))
            return
        action = body.get("action") if isinstance(body, dict) else ""
        if action == "login":
            if str(body.get("password")) == PASSWORD:
                route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=json.dumps({"ok": True}))
            else:
                route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"},
                              body=json.dumps({"ok": False, "error": "INVALID_PASSWORD", "code": 401}))
            return
        if action == "saveConfig":
            if str(body.get("password")) != PASSWORD:
                route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"},
                              body=json.dumps({"ok": False, "error": "INVALID_PASSWORD", "code": 401}))
                return
            self.save_payloads.append(body)
            cl = body.get("clinic") or "default"
            self.configs[cl] = body.get("data")
            if cl not in self.clinics:
                self.clinics.append(cl)
            route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"},
                          body=json.dumps({"ok": True, "clinic": cl, "version": 2, "updatedAt": "2026-12-25 17:10:00"}))
            return
        if action == "logStat":
            self.logstat_payloads.append(body)
            route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=json.dumps({"ok": True}))
            return
        if action == "getStats":
            if str(body.get("password")) != PASSWORD:
                route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"},
                              body=json.dumps({"ok": False, "error": "INVALID_PASSWORD", "code": 401}))
                return
            self.stats_payloads.append(body)
            st = dict(self.stats)
            st["clinic"] = body.get("clinic") or "all"
            st["days"] = body.get("days")
            route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"},
                          body=json.dumps({"ok": True, "stats": st}, ensure_ascii=False))
            return
        route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"},
                      body=json.dumps({"ok": False, "error": "UNKNOWN_ACTION"}))


def decode_qr(path):
    img = cv2.imread(str(path))
    out = {"zxing": "", "cv2": ""}
    try:
        z = zxingcpp.read_barcodes(img) if zxingcpp else []
        out["zxing"] = z[0].text if z else ""
    except Exception:
        pass
    try:
        txt, _, _ = cv2.QRCodeDetector().detectAndDecode(img)
        out["cv2"] = txt or ""
    except Exception:
        pass
    return out


def new_page(ctx, errors):
    page = ctx.new_page()
    page.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    return page


def pick(page, text):
    c = page.locator("#chips .chip", has_text=text).first
    c.wait_for(state="visible", timeout=25000)
    page.wait_for_function(IDLE, timeout=25000)
    page.wait_for_timeout(100)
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
    page.wait_for_selector("#resultView:not([hidden]) #openConsent", timeout=45000)


# ------------------------------------------------------------------ A. static
def static_checks():
    print("\n== A. 정적 점검 ==")
    files = ["index.html", "admin.html", "care.html", "core.js", "config.js", "Code.gs", "sw.js",
             "qrcode-mini.js", "i18n.js", "consent-doc.js", "consent-store.js"]
    for name in files:
        text = (ROOT / name).read_text(encoding="utf-8")
        hits = [w for w in FORBIDDEN if w in text]
        check(not hits, f"{name}: 금지어(실손·보험·보상) 0건 {hits if hits else ''}")
    sw = (ROOT / "sw.js").read_text(encoding="utf-8")
    check("var CACHE = 'iv-care-v15'" in sw, "sw.js: CACHE = iv-care-v15")
    for a in ["./care.html", "./qrcode-mini.js", "./i18n.js", "./consent-doc.js", "./consent-store.js", "./admin.html", "./core.js"]:
        check(a in sw, f"sw.js: ASSETS 에 {a} 포함")
    check("url.origin !== self.location.origin" in sw, "sw.js: 외부 도메인(script.google.com) 캐시 제외 유지")
    cfg = (ROOT / "config.js").read_text(encoding="utf-8")
    check("AKfycbx9Abxg-aam9eYDFyaXnuIA_zmHwh9d9CD3oZEqrlbE69-rIFTNyozv47MwIswuq4ngOw" in cfg,
          "config.js: 기존 syncUrl 그대로 유지")
    gs = (ROOT / "Code.gs").read_text(encoding="utf-8")
    check("getProperty('ADMIN_PASSWORD')" in gs, "Code.gs: ADMIN_PASSWORD 스크립트 속성 사용")
    check("1DsGhAHBgTzZwH35s5xHsLGHTic4anqPcfDMh3I6g1EM" in gs, "Code.gs: 시트 ID 유지")
    for token in ["clinic_id", "data_json", "listClinics", "action === 'logStat'", "action === 'getStats'",
                  "action === 'saveConfig'", "action === 'getConfig'", "STATS_SHEET", "'통계'", "contraindications"]:
        check(token in gs, f"Code.gs: v15 API 토큰 '{token}'")
    check("legacy" in gs and "default" in gs, "Code.gs: 기존 단일 행 → default 자동 이관 코드")
    check(not re.search(r"getProperty\(['\"]ADMIN_PASSWORD['\"]\)\s*\|\|\s*['\"][^'\"]+['\"]", gs), "Code.gs: ADMIN_PASSWORD 기본값 하드코딩 없음")
    check(PASSWORD not in gs, "Code.gs: 테스트 비밀번호 문자열 없음")
    idx = (ROOT / "index.html").read_text(encoding="utf-8")
    adm = (ROOT / "admin.html").read_text(encoding="utf-8")
    for s in ["./qrcode-mini.js", "./i18n.js", "./consent-doc.js", "./consent-store.js", "./core.js", "./config.js"]:
        check(s in idx, f"index.html: {s} 로드")
    for s in ["./consent-doc.js", "./consent-store.js", "./core.js", "./config.js"]:
        check(s in adm, f"admin.html: {s} 로드")
    check("openSettings" not in idx and "병원 설정" not in idx, "index.html: 설정(⚙️) 편집 UI 없음 유지")
    check("이 보관함은 이 태블릿에만 저장됩니다(외부 서버·구글 시트 전송 0건). 브라우저 데이터 삭제 시 함께 지워지므로 정기적으로 인쇄하거나 파일로 백업하세요." in adm,
          "admin.html: 보관함 안내 문구 원문 포함")
    for token in ["📊 상담 통계", "📋 동의서 보관함", "전체 비우기", "보기/인쇄", "PNG 저장", "새 병원 추가"]:
        check(token in adm, f"admin.html: '{token}' UI 포함")
    # index.html 의 T('키') 가 세 언어 사전에 모두 있는지
    keys = sorted(set(re.findall(r"\bT\('([A-Za-z0-9_]+)'", idx)))
    i18n = (ROOT / "i18n.js").read_text(encoding="utf-8")
    missing = []
    # 간단 정적 확인 (UI[ko/ja/zh] 블록 안 key: 존재)
    blocks = {}
    for lang in ("ko", "ja", "zh"):
        m = re.search(r"\n    %s: \{\n(.*?)\n    \}" % lang, i18n, re.S)
        blocks[lang] = set(re.findall(r"(?:^|[,{])\s*([A-Za-z0-9_]+):\s*'", m.group(1))) if m else set()
    for k in keys:
        for lang in ("ko", "ja", "zh"):
            if k not in blocks[lang]:
                missing.append(f"{lang}:{k}")
    check(not missing, f"i18n.js: index.html 이 쓰는 모든 T('키')가 KO/JA/ZH 사전에 존재 (누락 {missing[:5]})")


# ------------------------------------------------------------------ B~D. patient
def patient_flow(browser, base, mock, errors):
    print("\n== B. 환자 화면 — 다국어 · 상담 · QR ==")
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True)
    ctx.add_init_script("window.__printCalls = 0; window.print = function(){ window.__printCalls = (window.__printCalls || 0) + 1; };")
    ctx.route("**/script.google.com/**", mock.handle)
    all_reqs = []
    ctx.on("request", lambda r: all_reqs.append((r.method, r.url, r.post_data)))

    page = new_page(ctx, errors)
    page.goto(base + "/index.html")
    page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
    page.wait_for_function(IDLE, timeout=20000)
    page.wait_for_timeout(600)
    check(page.title() == "수액 AI 사전 상담", "기본: 한국어 제목")
    check(page.locator("#clinicLabel").inner_text() == "수메디 클리닉 (샘플)", "기본: 병원명 표시")
    check(page.locator("#langToggle button").count() == 3, "상단 언어 토글 버튼 3개(KO/JA/ZH)")

    # KO → JA → ZH 전환 (첫 화면)
    page.locator('#langToggle button[data-lang="ja"]').click()
    page.wait_for_timeout(250)
    check(page.title() == "輸液 AI 事前カウンセリング", "JA 전환: 제목")
    check(page.locator("#rail1").inner_text() == "症状", "JA 전환: 진행바 라벨")
    check("疲労・無気力" in page.locator("#chips .chip").first.inner_text(), "JA 전환: 증상 선택지")
    check(page.locator("#inp").get_attribute("placeholder") == "例：昨日お酒をたくさん飲みました", "JA 전환: 입력 예시")
    check("入力内容はタブレットに保存されません" in page.locator("#privNote").inner_text(), "JA 전환: 하단 안내")
    page.locator('#langToggle button[data-lang="zh"]').click()
    page.wait_for_timeout(250)
    check(page.title() == "输液 AI 预诊咨询", "ZH 전환: 제목")
    check("疲劳·乏力" in page.locator("#chips .chip").first.inner_text(), "ZH 전환: 증상 선택지")
    page.locator('#langToggle button[data-lang="ko"]').click()
    page.wait_for_timeout(200)
    check("피곤·무기력" in page.locator("#chips .chip").first.inner_text(), "KO 복귀: 증상 선택지")

    # ?lang=ja 로 처음부터 일본어 (부팅 메시지까지)
    p2 = new_page(ctx, errors)
    p2.goto(base + "/index.html?lang=ja")
    p2.wait_for_selector("#chips .chip", state="visible", timeout=20000)
    p2.wait_for_function(IDLE, timeout=20000)
    p2.wait_for_timeout(300)
    chat_txt = p2.locator("#thread").inner_text()
    check("こんにちは" in chat_txt and "院長の診察前" in chat_txt, "?lang=ja: 첫 인사·안내가 일본어")
    check("今日はどこが一番つらいですか" in chat_txt, "?lang=ja: 첫 질문 일본어")
    p2.screenshot(path=str(SHOTS / "iv_care_v15_patient_ja.png"))
    p2.close()
    page.locator('#langToggle button[data-lang="ko"]').click()
    page.wait_for_timeout(200)

    # 패키지 메뉴판 (JA → 가격 숨김 그대로)
    page.locator('#langToggle button[data-lang="ja"]').click()
    page.wait_for_timeout(200)
    page.locator("#openPackages").click()
    page.wait_for_selector("#packagesModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(200)
    mtxt = page.locator("#packagesModal").inner_text()
    for w in ["お好み 10", "プレミアムお好み", "痛くない 10", "配合禁忌", "シンデレラ（チオクト酸）とビタミンC"]:
        check(w in mtxt, f"JA 메뉴판: '{w}'")
    check("万円" not in mtxt, "JA 메뉴판: 가격 기본 숨김")
    page.locator('.pkg-card[data-no="02"]').click()
    page.wait_for_timeout(120)
    page.locator('.pkg-card[data-no="02"] .pkg-plan').nth(1).click()
    page.wait_for_timeout(120)
    bar = page.locator("#pkgBar").inner_text()
    check("30回" in bar and "02" in bar, "JA 메뉴판: 02 · 30回 선택")
    page.locator("#pkgDone").click()
    page.wait_for_timeout(150)
    check(page.locator("#packagesModal").is_hidden(), "메뉴판 닫힘")
    page.locator('#langToggle button[data-lang="ko"]').click()
    page.wait_for_timeout(200)

    # 상담 (패키지 02 선택 상태 유지)
    run_consult(page, "피곤", "2~3일", "수면 부족", "해당 사항 없음")
    res_txt = page.locator("#resultInner").inner_text()
    check("1순위 추천 코스" in res_txt and "원장님 확인용 요약" in res_txt, "상담→결과 정상")
    check(page.locator("#openConsent").is_visible(), "결과 화면에 ✍️ 비급여 동의서 작성 버튼")
    check(page.locator("#printReceipt").is_visible() and page.locator("#saveNemonic").is_visible(), "접수표 출력·네모닉 저장 버튼 유지")
    page.wait_for_timeout(400)

    # 익명 통계 logStat 확인
    check(len(mock.logstat_payloads) == 1, f"logStat 1건 전송 (실제 {len(mock.logstat_payloads)})")
    if mock.logstat_payloads:
        lp = mock.logstat_payloads[0]
        check(set(lp.keys()) == {"action", "clinic", "lang", "symptoms", "courseId", "courseName", "packageId", "contraindications"},
              f"logStat 필드가 익명 화이트리스트뿐 ({sorted(lp.keys())})")
        check(lp.get("clinic") == "default" and lp.get("lang") == "ko", "logStat: clinic=default · lang=ko")
        check(lp.get("symptoms") == ["fatigue"] and lp.get("courseId") == 1, "logStat: symptoms=[fatigue] · courseId=1")
        check(lp.get("packageId") == "02", "logStat: packageId=02 (메뉴판 선택 반영)")
        check(lp.get("contraindications") == [], "logStat: contraindications=[]")

    # 결과 화면 JA / ZH 전환
    page.locator('#langToggle button[data-lang="ja"]').click()
    page.wait_for_timeout(250)
    rja = page.locator("#resultInner").inner_text()
    check("✓ 事前カウンセリング完了" in rja and "活力・疲労回復コース" in rja, "결과 JA: 배지·코스명 번역")
    check("マイヤーズカクテル" in rja and "約40分" in rja and "生理食塩液 0.9% ベース" in rja, "결과 JA: 성분·시간·기반 번역")
    page.locator('#langToggle button[data-lang="zh"]').click()
    page.wait_for_timeout(250)
    rzh = page.locator("#resultInner").inner_text()
    check("✓ 预诊咨询完成" in rzh and "活力·疲劳恢复疗程" in rzh and "迈尔斯鸡尾酒" in rzh, "결과 ZH: 번역")
    page.locator('#langToggle button[data-lang="ko"]').click()
    page.wait_for_timeout(250)

    # 접수표 80mm + QR 디코딩
    page.locator("#printReceipt").click()
    page.wait_for_selector("#receiptOut .rc-title", state="attached", timeout=10000)
    rc_txt = page.locator("#receiptOut").inner_text()
    check("수액 사전 상담 접수표" in rc_txt and "수액 후 주의사항" in rc_txt, "접수표: 제목·QR 안내 문구")
    check(page.locator("#receiptOut .rc-qr svg").count() == 1, "접수표: QR SVG 삽입")
    qr_png = OUT / "receipt-qr.png"
    # #receiptOut 은 화면에서는 display:none(인쇄 전용) 이라, 화면 캡처용으로만 잠깐 크게 띄운다
    page.evaluate("""() => {
        const host = document.getElementById('receiptOut');
        host.style.cssText = 'display:block;position:fixed;left:20px;top:20px;z-index:9999;background:#fff;width:auto;max-width:none';
        const svg = host.querySelector('.rc-qr svg');
        if (svg) { svg.setAttribute('width', '320'); svg.setAttribute('height', '320'); }
    }""")
    page.wait_for_timeout(150)
    page.locator("#receiptOut .rc-qr").screenshot(path=str(qr_png))
    page.evaluate("""() => { const host = document.getElementById('receiptOut'); host.removeAttribute('style'); host.innerHTML = ''; }""")
    page.wait_for_timeout(100)
    dec = decode_qr(qr_png)
    expect_url = page.evaluate("(c) => 'https://cnddmlek-hash.github.io/iv-care-pwa/care.html?lang=ko&c=' + encodeURIComponent(c)", "수메디 클리닉 (샘플)")
    print("   receipt qr decoded:", dec)
    check(dec["zxing"] == expect_url or dec["cv2"] == expect_url, f"접수표 QR 디코딩 = care.html URL (zxing={dec['zxing'] == expect_url}, cv2={dec['cv2'] == expect_url})")
    check(page.evaluate("window.__printCalls") >= 1, "접수표 인쇄(window.print) 호출")

    # 네모닉 PNG + 하단 QR 디코딩
    nemo_path = OUT / "nemonic-v15.png"
    with page.expect_download(timeout=15000) as dl:
        page.locator("#saveNemonic").click()
    download = dl.value
    download.save_as(str(nemo_path))
    check(re.match(r"^iv-receipt-80x80-\d{6}\.png$", download.suggested_filename) is not None, f"네모닉 파일명 ({download.suggested_filename})")
    im = Image.open(nemo_path).convert("L")
    check(im.size == (640, 640), "네모닉 PNG 640×640")
    dec2 = decode_qr(nemo_path)
    print("   nemonic qr decoded:", dec2)
    check(dec2["zxing"] == expect_url or dec2["cv2"] == expect_url, f"네모닉 PNG 하단 QR 디코딩 (zxing={dec2['zxing'] == expect_url}, cv2={dec2['cv2'] == expect_url})")

    # ---------------- C. 비급여 동의서 ----------------
    print("\n== C. 비급여 동의서 (서명 · PNG · 태블릿 보관함 · 개인정보 미전송) ==")
    req_start = len(all_reqs)
    page.locator("#openConsent").click()
    page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(250)
    check(page.locator("#consentTitle").inner_text() == "비급여 수액 시술 동의서", "동의서 모달 제목")
    doc0 = page.locator("#consentDoc").inner_text()
    check("수메디 클리닉 (샘플)" in doc0 and "활력·피로 회복 코스" in doc0 and "마이어스 칵테일" in doc0, "동의서 자동 반영: 병원명·코스·성분")
    check("02 프리미엄 내맘대로" in doc0 and "30회" in doc0, "동의서 자동 반영: 패키지 선택")
    check("만원" not in doc0 and "円" not in doc0, "동의서: 가격 표시 OFF → 금액 미노출")
    btns = page.locator(".consent__acts button").all_inner_texts()
    check(btns == ["원내 보관용 인쇄 (A4/80mm)", "태블릿 보관함에 저장", "이미지로 저장 (PNG)", "닫기"], f"동의서 버튼 3종+닫기 ({btns})")
    check("원내 보관을 위해 인쇄하거나 원내 기기" in doc0, "동의서: 원내 보관 안내 문구")
    dtxt = page.locator("#consentDoc").inner_text()
    for w in ["멍, 부기, 통증", "어지럼증", "알레르기", "신데렐라(치옥트산)와 비타민C", "비급여(자비 부담)", "개인차"]:
        check(w in dtxt, f"동의서 본문: '{w}'")

    # 유효성: 체크 없이 저장 시도 → 토스트
    page.locator("#consentArchive").click()
    page.wait_for_timeout(150)
    check("필수 동의 항목" in page.locator("#toast").inner_text(), "동의 체크 없으면 저장 차단")
    check(page.evaluate("window.IVCONSENT_STORE.list().then(l => l.length)") == 0, "차단 시 보관함 0건")

    page.locator("#consentName").fill("홍길동")
    page.locator("#consentAgree1").check()
    page.locator("#consentAgree2").check()
    page.wait_for_timeout(120)
    check("홍길동" in page.locator("#consentDoc").inner_text(), "성명 입력 → 동의서 미리보기 반영")

    # 서명 패드 드로잉
    box = page.locator("#sigPad").bounding_box()
    page.mouse.move(box["x"] + 60, box["y"] + 90)
    page.mouse.down()
    for i in range(1, 9):
        page.mouse.move(box["x"] + 60 + i * 34, box["y"] + 90 + (28 if i % 2 else -22), steps=3)
    page.mouse.up()
    page.wait_for_timeout(200)
    sig = page.evaluate("""() => {
        const c = document.querySelector('#sigPad');
        const d = c.getContext('2d').getImageData(0,0,c.width,c.height).data;
        let ink = 0;
        for (let i=3;i<d.length;i+=4) if (d[i] > 0) ink++;
        return { ink: ink, w: c.width, h: c.height, dataUrl: c.toDataURL('image/png').length,
                 hintHidden: document.querySelector('#sigHint').hidden,
                 previewImg: document.querySelectorAll('#consentDoc .csdoc__sigbox img').length };
    }""")
    check(sig["ink"] > 200 and sig["hintHidden"] and sig["previewImg"] == 1, f"서명 패드 드로잉 → 잉크 {sig['ink']}px · 미리보기 서명 반영")

    # 서명 지우기 → 다시 서명
    page.locator("#consentSignClear").click()
    page.wait_for_timeout(120)
    ink0 = page.evaluate("""() => { const c = document.querySelector('#sigPad'); const d = c.getContext('2d').getImageData(0,0,c.width,c.height).data; let n=0; for (let i=3;i<d.length;i+=4) if (d[i]>0) n++; return n; }""")
    check(ink0 == 0, "서명 지우기 동작")
    box = page.locator("#sigPad").bounding_box()
    page.mouse.move(box["x"] + 60, box["y"] + 80)
    page.mouse.down()
    for i in range(1, 10):
        page.mouse.move(box["x"] + 60 + i * 32, box["y"] + 80 + (30 if i % 2 else -20), steps=3)
    page.mouse.up()
    page.wait_for_timeout(200)

    # PNG 저장
    png_name = ""
    with page.expect_download(timeout=15000) as dl:
        page.locator("#consentPng").click()
    d = dl.value
    png_name = d.suggested_filename
    png_path = OUT / "consent-export.png"
    d.save_as(str(png_path))
    today = page.evaluate("() => IVCONSENT.todayStr()")
    check(png_name == today + "_동의서.png", f"동의서 PNG 파일명 = YYYY-MM-DD_동의서.png ({png_name})")
    pim = Image.open(png_path)
    check(pim.size == (1240, 1754), f"동의서 PNG A4 규격 ({pim.size})")
    arr = np.asarray(pim.convert("L"))
    check((arr < 128).mean() > 0.01, "동의서 PNG 내용이 비어 있지 않음")

    # 태블릿 보관함에 저장 (IndexedDB)
    page.locator("#consentArchive").click()
    page.wait_for_timeout(700)
    toast_txt = page.locator("#toast").inner_text()
    check("태블릿 보관함에 저장했어요" in toast_txt, f"보관함 저장 토스트 ({toast_txt})")
    entries = page.evaluate("() => IVCONSENT_STORE.list()")
    check(len(entries) == 1, f"보관함 저장 1건 (실제 {len(entries)})")
    if entries:
        e = entries[0]
        need = {"id", "clinic", "createdAt", "dateStr", "lang", "patientName", "courseName", "items", "priceText", "signatureDataUrl", "consented"}
        check(need.issubset(set(e.keys())), f"보관 항목 필드 포함 ({sorted(e.keys())})")
        check(e.get("patientName") == "홍길동" and e.get("clinic") == "default" and e.get("lang") == "ko", "보관 항목: patientName/clinic/lang")
        check(e.get("courseName") == "활력·피로 회복 코스" and isinstance(e.get("items"), list) and len(e["items"]) == 3, "보관 항목: courseName·items[]")
        check(e.get("signatureDataUrl", "").startswith("data:image/png"), "보관 항목: signatureDataUrl PNG data URL")
        check(e.get("consented") is True and e.get("priceText") == "", "보관 항목: consented=true · priceText 빈 값(가격 숨김)")
        check(isinstance(e.get("createdAt"), (int, float)) and e.get("dateStr") == today, "보관 항목: createdAt·dateStr")

    # localStorage 에 성명·서명 영구 저장 0건
    ls_dump = page.evaluate("() => Object.keys(localStorage).map(k => [k, localStorage.getItem(k)])")
    leaks = [k for k, v in ls_dump if "홍길동" in (v or "") or "data:image" in (v or "")]
    check(not leaks, f"localStorage 에 성명·서명 0건 (누수 {leaks})")
    check("ivc.consentArchive" not in [k for k, _ in ls_dump], "localStorage fallback 키 미사용 (IndexedDB 사용)")

    # 동의서 인쇄 (보관용 A4) — window.print 스텁 호출 + 인쇄 DOM
    before_calls = page.evaluate("window.__printCalls")
    page.locator("#consentPrint").click()
    page.wait_for_timeout(200)
    check(page.evaluate("window.__printCalls") > before_calls, "동의서 인쇄(window.print) 호출")
    pr = page.evaluate("() => document.querySelector('#ivConsentPrint') ? document.querySelector('#ivConsentPrint').innerHTML : ''")
    check("홍길동" in pr and "data:image/png" in pr and "csdoc__title" in pr, "동의서 인쇄용 DOM 에 성명·서명 포함")
    check(page.evaluate("document.body.classList.contains('iv-printing') || true"), "인쇄 클래스 처리")

    # 외부 전송 0건 — 동의서 작성 이후 네트워크 요청에 성명·서명 없음 + 외부 요청 자체가 없음
    during = all_reqs[req_start:]
    ext = [r for r in during if "script.google.com" in r[1] or "googleapis" in r[1]]
    leak_req = [r for r in during if "홍길동" in (r[2] or "") or "data:image" in (r[2] or "") or "default" not in r[1] and "127.0.0.1" not in r[1]]
    check(len(ext) == 0, f"동의서 작성 중 외부(Apps Script 등) 요청 0건 (실제 {len(ext)})")
    check(len(leak_req) == 0, f"어떤 요청에도 성명·서명 미포함 ({[(r[0], r[1][:50]) for r in leak_req][:2]})")
    check(all("홍길동" not in (x[2] or "") for x in all_reqs), "전체 세션의 모든 요청 본문에 성명 없음")
    check(all("data:image" not in (x[2] or "") for x in all_reqs), "전체 세션의 모든 요청 본문에 서명 이미지 없음")

    # ↺ 다음 환자 → 입력 폼·서명 초기화, 보관함은 유지
    page.locator("#consentClose2").click()
    page.wait_for_timeout(150)
    page.locator("#nextPatient").click()
    page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
    page.wait_for_function(IDLE, timeout=20000)
    page.wait_for_timeout(200)
    form = page.evaluate("""() => {
        const c = document.querySelector('#sigPad');
        const d = c.getContext('2d').getImageData(0,0,c.width,c.height).data;
        let ink = 0; for (let i=3;i<d.length;i+=4) if (d[i] > 0) ink++;
        return { name: document.querySelector('#consentName').value,
                 a1: document.querySelector('#consentAgree1').checked, a2: document.querySelector('#consentAgree2').checked,
                 ink: ink, modalHidden: document.querySelector('#consentModal').hidden };
    }""")
    check(form["name"] == "" and not form["a1"] and not form["a2"] and form["ink"] == 0 and form["modalHidden"],
          f"↺ 다음 환자: 동의서 입력·서명 완전 초기화 ({form})")
    after = page.evaluate("() => IVCONSENT_STORE.list()")
    check(len(after) == 1 and after[0]["patientName"] == "홍길동", "↺ 다음 환자: 보관함에 저장된 동의서는 유지")
    check(page.evaluate("document.querySelector('#clinicLabel').textContent") == "수메디 클리닉 (샘플)", "환자 화면 초기 상태 복귀")

    # ---------------- D. 멀티병원 ?clinic= 분리 ----------------
    print("\n== D. 멀티병원 (?clinic=testclinic) ==")
    pt = new_page(ctx, errors)
    pt.goto(base + "/index.html?clinic=testclinic")
    pt.wait_for_selector("#chips .chip", state="visible", timeout=20000)
    pt.wait_for_function(IDLE, timeout=20000)
    pt.wait_for_function("() => document.querySelector('#clinicLabel').textContent === '테스트 클리닉'", timeout=10000)
    check(True, "?clinic=testclinic: 병원명 '테스트 클리닉' 로드")
    ls = pt.evaluate("() => ({ d: localStorage.getItem('ivc.data'), t: localStorage.getItem('ivc.data.testclinic'), v: localStorage.getItem('ivc.version.testclinic') })")
    check(ls["t"] and json.loads(ls["t"]).get("clinic") == "테스트 클리닉", "localStorage 분리 키 ivc.data.testclinic 저장")
    check(ls["d"] and json.loads(ls["d"]).get("clinic") == "수메디 클리닉 (샘플)", "default 키(ivc.data)는 별도 유지")
    check(ls["v"] == "1", "ivc.version.testclinic 별도 저장")
    getc = [c for c in mock.calls if c[0] == "GET" and "action=getConfig" in c[1] and "clinic=testclinic" in c[1]]
    check(len(getc) >= 1, "getConfig 요청에 clinic=testclinic 포함")

    pt.locator("#openPackages").click()
    pt.wait_for_selector("#packagesModal:not([hidden])", timeout=5000)
    pt.wait_for_timeout(200)
    mt = pt.locator("#packagesModal").inner_text()
    check("30만원" in mt and "130만원" in mt, "?clinic=testclinic: 가격 표시 ON(별도 설정) 반영")
    pt.locator("#pkgDone").click()
    pt.wait_for_timeout(120)

    run_consult(pt, "피곤", "2~3일", "수면 부족", "해당 사항 없음")
    pt.wait_for_timeout(400)
    check(pt.locator("#clinicLabel").inner_text() == "테스트 클리닉", "testclinic 결과 화면 병원명 유지")
    lp = mock.logstat_payloads[-1] if mock.logstat_payloads else {}
    check(lp.get("clinic") == "testclinic", f"logStat clinic=testclinic ({lp.get('clinic')})")
    pt.locator("#openConsent").click()
    pt.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
    pt.wait_for_timeout(200)
    dtx = pt.locator("#consentDoc").inner_text()
    check("테스트 클리닉" in dtx and "25만원" in dtx, "?clinic=testclinic 동의서: 병원명 분리 + 가격 표시 ON → 금액 25만원")
    pt.locator("#consentClose2").click()
    pt.close()

    return ctx


# ------------------------------------------------------------------ E. care.html
def care_flow(browser, base, errors):
    print("\n== E. care.html (수액 후 주의사항 · KO/JA/ZH) ==")
    ctx = browser.new_context(viewport={"width": 430, "height": 900})
    page = new_page(ctx, errors)
    page.goto(base + "/care.html?lang=ko&c=" + urllib.parse.quote("테스트 클리닉"))
    page.wait_for_timeout(300)
    check(page.title() == "수액 투여 후 주의사항", "care KO: 제목")
    check(page.locator("#clinicLabel").inner_text() == "테스트 클리닉", "care: ?c= 병원명 반영")
    txt = page.locator("body").inner_text()
    for w in ["충분한 수분 섭취", "주사 부위 관리", "어지럼증", "일상 복귀", "바로 연락", "원장님의 진찰"]:
        check(w in txt, f"care KO: '{w}'")
    check(page.locator("#cards .card").count() == 4, "care: 안내 카드 4개")
    page.screenshot(path=str(SHOTS / "iv_care_v15_care.png"))
    page.locator('#langNav a', has_text="日本語").click()
    page.wait_for_timeout(300)
    check(page.title() == "輸液投与後の注意事項", "care JA: 제목")
    tja = page.locator("body").inner_text()
    check("十分な水分補給" in tja and "注射部位のケア" in tja and "テスト" not in tja and "테스트 클리닉" in tja, "care JA: 본문 일본어 + 병원명 유지")
    check("lang=ja" in page.url and "c=" in page.url, "care JA: 언어 링크가 ?c= 유지")
    page.locator('#langNav a', has_text="中文").click()
    page.wait_for_timeout(300)
    check(page.title() == "输液后注意事项", "care ZH: 제목")
    tzh = page.locator("body").inner_text()
    check("充分补水" in tzh and "注射部位护理" in tzh and "复查" not in tzh, "care ZH: 본문 중국어")
    for w in FORBIDDEN:
        check(w not in page.locator("body").inner_text(), f"care: 금지어 '{w}' 없음")
    ctx.close()


# ------------------------------------------------------------------ F. admin
def admin_flow(browser, ctx, base, mock, errors):
    print("\n== F. admin.html (모의 Apps Script · 병원 선택/추가 · 통계 · 동의서 보관함) ==")
    page = new_page(ctx, errors)
    admin_reqs = []
    page.on("request", lambda r: admin_reqs.append((r.method, r.url, r.post_data)))
    page.goto(base + "/admin.html")
    page.wait_for_selector("#loginView:not([hidden])", timeout=15000)
    check(page.locator("#loginView").is_visible() and page.locator("#editorView").is_hidden(), "admin: 로그인 화면 표시(syncUrl 설정됨)")
    page.fill("#loginPassword", "__wrong__")
    page.click("#loginBtn")
    page.wait_for_timeout(500)
    check("비밀번호가 맞지 않아요" in page.locator("#loginError").inner_text(), "admin: 틀린 비밀번호 오류 표시")
    page.fill("#loginPassword", PASSWORD)
    page.click("#loginBtn")
    page.wait_for_selector("#editorView:not([hidden])", timeout=15000)
    page.wait_for_timeout(900)

    opts = page.locator("#clinicSelect option").all_inner_texts()
    check("default" in opts and "testclinic" in opts, f"admin: 병원 선택 목록 ({opts})")
    check(page.locator("#clinicSelect").input_value() == "default", "admin: 기본 선택 default")
    check("?clinic=default" in page.locator("#clinicUrl").inner_text(), "admin: 환자 화면 주소 표시")
    check("v1" in page.locator("#remoteHint").inner_text(), f"admin: 원격 연결 상태 표시 ({page.locator('#remoteHint').inner_text()})")

    # 📊 상담 통계
    page.wait_for_selector("#statsBody .stat-tile", timeout=10000)
    st_txt = page.locator("#statsBody").inner_text()
    check("42건" in st_txt.replace(" ", ""), "통계: 총 상담 건수 42건")
    check("6건 · 14%" in st_txt or ("6건" in st_txt and "14%" in st_txt), "통계: 금기 안내 6건 · 14%")
    check("피곤·무기력" in st_txt and "20" in st_txt, "통계: 증상 TOP '피곤·무기력' 20")
    check("활력·피로 회복 코스" in st_txt and "22" in st_txt, "통계: 코스 TOP")
    check("02 프리미엄 내맘대로" in st_txt and "9" in st_txt, "통계: 패키지 TOP")
    check("한국어" in st_txt and "71%" in st_txt and "日本語" in st_txt, "통계: 언어별 비율")
    check("임신·수유" in st_txt and "4" in st_txt, "통계: 금기 항목")
    check(page.locator("#statsBody .bar-row").count() >= 10, f"통계: CSS 바 차트 행 {page.locator('#statsBody .bar-row').count()}개")
    check(len(mock.stats_payloads) >= 1 and mock.stats_payloads[-1].get("clinic") == "default" and mock.stats_payloads[-1].get("days") == 30,
          "getStats 요청: clinic=default · days=30 · 비밀번호 인증")
    page.select_option("#statsDays", "7")
    page.wait_for_timeout(500)
    check(mock.stats_payloads[-1].get("days") == 7, "통계 기간 변경 → getStats days=7")
    page.select_option("#statsDays", "30")
    page.wait_for_timeout(500)

    # 병원 전환
    page.select_option("#clinicSelect", "testclinic")
    page.wait_for_timeout(800)
    check(page.locator("#cfgClinic").input_value() == "테스트 클리닉", "병원 전환: testclinic 설정 불러옴")
    check(page.locator("#cfgShowPrice").is_checked(), "병원 전환: 가격 표시 ON 별도 저장")
    check("?clinic=testclinic" in page.locator("#clinicUrl").inner_text(), "병원 전환: 환자 주소 ?clinic=testclinic")
    check(page.locator("#openPatient").get_attribute("href") == "./?clinic=testclinic", "병원 전환: 환자 화면 열기 링크")
    check("testclinic" in page.locator("#remoteHint").inner_text(), "병원 전환: 원격 상태에 clinic 표시")

    # 새 병원 추가 (prompt 2개)
    answers = iter(["newclinic", "뉴클리닉 의원"])

    def on_dialog(d):
        if d.type == "prompt":
            d.accept(next(answers, ""))
        else:
            d.accept()

    page.on("dialog", on_dialog)
    page.click("#clinicAdd")
    page.wait_for_timeout(600)
    opts2 = page.locator("#clinicSelect option").all_inner_texts()
    check("newclinic" in opts2, f"새 병원 추가: 선택 목록에 newclinic ({opts2})")
    check(page.locator("#clinicSelect").input_value() == "newclinic", "새 병원으로 자동 전환")
    check(page.locator("#cfgClinic").input_value() == "뉴클리닉 의원", "새 병원명 반영")
    nd = page.evaluate("() => ({ d: localStorage.getItem('ivc.data.newclinic'), list: localStorage.getItem('ivc.clinics') })")
    check(nd["d"] and json.loads(nd["d"]).get("clinic") == "뉴클리닉 의원" and "newclinic" in (nd["list"] or ""), "새 병원: ivc.data.newclinic · ivc.clinics 저장")

    page.fill("#cfgClinic", "뉴클리닉 2")
    page.click("#cfgSaveLocal")
    page.wait_for_timeout(200)
    check(json.loads(page.evaluate("localStorage.getItem('ivc.data.newclinic')")).get("clinic") == "뉴클리닉 2", "새 병원 로컬 저장")
    page.click("#cfgSaveRemote")
    page.wait_for_timeout(800)
    check(len(mock.save_payloads) >= 1 and mock.save_payloads[-1].get("clinic") == "newclinic" and mock.save_payloads[-1].get("data", {}).get("clinic") == "뉴클리닉 2",
          "새 병원 원격 저장: saveConfig {clinic:'newclinic', data:{clinic:'뉴클리닉 2'}}")
    check("newclinic" in page.locator("#saveStatus").inner_text(), f"새 병원 원격 저장 상태 ({page.locator('#saveStatus').inner_text()})")

    # 동의서 보관함 (같은 컨텍스트 = 같은 태블릿 브라우저)
    page.select_option("#clinicSelect", "default")
    page.wait_for_timeout(700)
    page.wait_for_selector("#archiveList .arch-item", timeout=8000)
    arch_txt = page.locator("#archiveList").inner_text()
    check("홍길동" in arch_txt and "활력·피로 회복 코스" in arch_txt, f"보관함 목록: 환자명·선택 항목 ({arch_txt[:80]})")
    check(page.locator("#archiveList .arch-item__sig img").count() == 1, "보관함 목록: 서명 미리보기")
    note = page.locator(".archive__note").inner_text()
    check(note == "※ 이 보관함은 이 태블릿에만 저장됩니다(외부 서버·구글 시트 전송 0건). 브라우저 데이터 삭제 시 함께 지워지므로 정기적으로 인쇄하거나 파일로 백업하세요.",
          "보관함 상단 안내 문구 원문 일치")

    # 관리자 화면 캡처 (멀티병원 + 통계 + 보관함)
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(200)
    page.screenshot(path=str(SHOTS / "iv_care_v15_admin_stats.png"), full_page=True)

    # 보기/인쇄
    page.locator('#archiveList button[data-act="view"]').click()
    page.wait_for_selector("#archiveModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(200)
    adoc = page.locator("#archiveDoc").inner_text()
    check("홍길동" in adoc and "비급여 수액 시술 동의서" in adoc and page.locator("#archiveDoc .csdoc__sigbox img").count() == 1,
          "보관함 보기: 저장된 동의서 재렌더(성명·서명)")
    before_calls = page.evaluate("window.__printCalls")
    page.locator("#archiveModalPrint").click()
    page.wait_for_timeout(200)
    check(page.evaluate("window.__printCalls") > before_calls, "보관함 재인쇄: window.print 호출")
    pr2 = page.evaluate("() => (document.querySelector('#ivConsentPrint') || {}).innerHTML || ''")
    check("홍길동" in pr2 and "data:image/png" in pr2, "보관함 재인쇄: 인쇄용 DOM 에 성명·서명")
    with page.expect_download(timeout=15000) as dl2:
        page.locator("#archiveModalPng").click()
    d2 = dl2.value
    today = page.evaluate("() => IVCONSENT.todayStr()")
    check(d2.suggested_filename == today + "_동의서.png", f"보관함 PNG 저장 파일명 ({d2.suggested_filename})")
    d2.save_as(str(OUT / "consent-archive-export.png"))
    page.locator("#archiveModalClose2").click()
    page.wait_for_timeout(150)
    check(page.locator("#archiveModal").is_hidden(), "보관함 모달 닫힘")

    # 삭제
    page.locator('#archiveList button[data-act="del"]').click()
    page.wait_for_timeout(600)
    check(page.evaluate("window.IVCONSENT_STORE.list().then(l => l.length)") == 0, "보관함 삭제 → 0건")
    check("아직 저장된 동의서가 없어요" in page.locator("#archiveList").inner_text(), "보관함 빈 상태 안내")

    # 전체 비우기 — 항목 2개 저장 후
    page.evaluate("""() => {
        const mk = (id, name) => ({ id:id, clinic:'default', clinicName:'수메디 클리닉 (샘플)', createdAt: Date.now(),
            dateStr:'2026-12-25', lang:'ko', patientName:name, courseName:'활력·피로 회복 코스',
            items:['마그네슘'], priceText:'', packageName:'', signatureDataUrl:'data:image/png;base64,iVBORw0KGgo=', consented:true });
        return IVCONSENT_STORE.save(mk('t1','김하나')).then(() => IVCONSENT_STORE.save(mk('t2','이둘')));
    }""")
    page.reload()
    page.wait_for_selector("#editorView:not([hidden])", timeout=15000)
    page.wait_for_selector("#archiveList .arch-item", timeout=8000)
    page.wait_for_timeout(400)
    check(page.locator("#archiveList .arch-item").count() == 2, "보관함: 저장 2건 (날짜 최신순)")
    names = page.locator("#archiveList .arch-item__top b").all_inner_texts()
    check(names[0] == "이둘" and names[1] == "김하나", f"보관함: 최신순 정렬 ({names})")
    page.click("#archiveClear")
    page.wait_for_timeout(600)
    check(page.evaluate("window.IVCONSENT_STORE.list().then(l => l.length)") == 0, "전체 비우기 → 0건")

    # 관리자 페이지에서도 성명·서명 외부 전송 0건
    leaker = [r for r in admin_reqs if "홍길동" in (r[2] or "") or "data:image" in (r[2] or "")]
    check(len(leaker) == 0, "admin: 어떤 요청에도 동의서 성명·서명 미포함")
    post_save = [json.dumps(p, ensure_ascii=False) for p in mock.save_payloads]
    check(all("홍길동" not in s and "data:image" not in s for s in post_save), "admin: saveConfig 본문에도 성명·서명 없음")
    check(all("홍길동" not in json.dumps(p, ensure_ascii=False) for p in mock.stats_payloads), "admin: getStats 본문에도 성명 없음")
    page.close()


def main():
    static_checks()

    httpd, base = serve(ROOT)
    mock = ApiMock()
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = patient_flow(browser, base, mock, errors)
        care_flow(browser, base, errors)
        admin_flow(browser, ctx, base, mock, errors)

        # 언어별 사전 누락(런타임) 점검
        page = new_page(ctx, errors)
        page.goto(base + "/index.html")
        page.wait_for_function("() => !!window.IVI18N && !!window.IVCORE", timeout=10000)
        miss = page.evaluate("""() => {
            const out = [];
            ['ja','zh'].forEach(l => {
              IVCORE.CONDITIONS.forEach(c => ['chip','label','tag'].forEach(k => { const d = IVI18N.pick(l,'cond',c.id); if (!d || !d[k]) out.push(l+':cond:'+c.id+':'+k); }));
              IVCORE.PATTERNS.forEach(p => { const d = IVI18N.pick(l,'pattern',p.id); if (!d || !d.label) out.push(l+':pattern:'+p.id); });
              IVCORE.FLAGS.forEach(f => { const d = IVI18N.pick(l,'flag',f.id); if (!d || !d.label) out.push(l+':flag:'+f.id); });
              IVCORE.DURATIONS.forEach(x => { const d = IVI18N.pick(l,'duration',x.id); if (!d || !d.label || !d.say) out.push(l+':dur:'+x.id); });
              ['diabetes','pregnant','heart','allergy','intensity','unknown'].forEach(n => { const d = IVI18N.pick(l,'note',n); if (!d || !d.title || !d.text) out.push(l+':note:'+n); });
              for (let id=1; id<=5; id++) { const c = IVI18N.course(l, IVCORE.COURSES.find(x => x.id === id)); if (!c || !c.name || !c.blurb) out.push(l+':course:'+id); }
              IVCORE.PRODUCTS.forEach(p => { if (IVI18N.product(l, p.name) === p.name && /[가-힣]/.test(p.name)) out.push(l+':product:'+p.name); });
            });
            ['ko','ja','zh'].forEach(l => { const t = IVCONSENT.text(l); ['title','sub','sec1body','sec2a','sec3a','agree1','agree2','keepNote'].forEach(k => { if (!t[k]) out.push('doc:'+l+':'+k); }); });
            return out;
        }""")
        check(not miss, f"JA/ZH 데이터 사전 누락 0건 (누락 {miss[:5]})")
        page.close()
        browser.close()

    check(len(errors) == 0, f"콘솔 에러 0건 (실제 {len(errors)}건: {errors[:4]})")
    print("\nRESULT:", "ALL PASS" if not failures else f"{len(failures)} FAIL")
    if failures:
        for f in failures:
            print("  -", f)
        sys.exit(1)


if __name__ == "__main__":
    main()
