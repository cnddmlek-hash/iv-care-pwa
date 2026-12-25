"""v16 검증 — English (EN) 추가: KO · EN · JA · ZH 4개 국어.

A. 정적 점검: 금지어(한·영·일·중) 0건, sw.js iv-care-v16, config.js syncUrl 유지, i18n 키 누락 0 (ko·en·ja·zh), 동의서·care TEXT 4개 국어
B. 환자 화면 EN: ?lang=en 부팅, KO→EN→JA→ZH 토글(첫 화면·메뉴판·결과), EN 상담→결과, 접수표 80mm + QR(lang=en) 디코딩,
   네모닉 PNG + QR(lang=en) 디코딩, EN 동의서(+파일명 YYYY-MM-DD_Consent.png)·보관함·인쇄, logStat lang=en
C. care.html EN: 제목·카드 4개·즉시 호출 안내, KO→EN→JA→ZH 전환 시 ?c= 유지
D. 모바일 360px: index·care 모두 언어 토글 한 줄·가로 넘침 0px (4개 국어)
E. admin.html: 📊 상담 통계 언어별 비율에 ko/en/ja/zh 라벨, EN 동의서 보관함 라벨 'English (EN)'
콘솔 에러 0건

usage: LD_LIBRARY_PATH=/workspace/.local/browser-libs/usr/lib/x86_64-linux-gnu \\
       python3 tools/verify-v16.py [out_dir]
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
from PIL import Image
from playwright.sync_api import sync_playwright

try:
    import zxingcpp
except Exception:
    zxingcpp = None

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "work" / "v16" / "verify"
OUT.mkdir(parents=True, exist_ok=True)
SHOTS = pathlib.Path("/workspace/browser")
SHOTS.mkdir(parents=True, exist_ok=True)

IDLE = "() => { const i = document.querySelector('#inp'); return !!i && !i.disabled; }"
FORBIDDEN = ["실손", "보험", "보상", "insurance", "reimbursement", "indemnity",
             "保険", "補償", "実損", "保险", "补偿", "实损"]
PASSWORD = "test-pass-1234"
HANGUL = re.compile(r"[\uac00-\ud7a3]")
CLINIC = "수메디 클리닉 (샘플)"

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
        self.configs = {"default": self.default_cfg}
        self.stats_payloads = []
        self.logstat_payloads = []
        self.stats = {
            "clinic": "default", "days": 30, "total": 42, "flagsCount": 6,
            "bySymptom": [{"key": "fatigue", "count": 20}, {"key": "hangover", "count": 12}],
            "byCourse": [{"id": 1, "name": "활력·피로 회복 코스", "count": 22}],
            "byPackage": [{"key": "02", "count": 9}],
            "byLang": [{"key": "ko", "count": 20}, {"key": "en", "count": 9},
                       {"key": "ja", "count": 8}, {"key": "zh", "count": 5}],
            "byFlag": [{"key": "pregnant", "count": 4}],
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
        h = {"Access-Control-Allow-Origin": "*"}
        if req.method == "GET":
            action = (q.get("action") or [""])[0]
            if action == "getConfig":
                cl = (q.get("clinic") or ["default"])[0]
                data = self.configs.get(cl)
                route.fulfill(status=200, content_type="application/json", headers=h,
                              body=json.dumps({"ok": True, "clinic": cl, "data": data,
                                               "updatedAt": "2026-12-25 16:00:00" if data else "",
                                               "version": 1 if data else 0}, ensure_ascii=False))
                return
            if action == "listClinics":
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
        if action == "logStat":
            self.logstat_payloads.append(body)
            route.fulfill(status=200, content_type="application/json", headers=h, body=json.dumps({"ok": True}))
            return
        if action == "getStats":
            if str(body.get("password")) != PASSWORD:
                route.fulfill(status=200, content_type="application/json", headers=h,
                              body=json.dumps({"ok": False, "error": "INVALID_PASSWORD", "code": 401}))
                return
            self.stats_payloads.append(body)
            st = dict(self.stats)
            st["clinic"] = body.get("clinic") or "all"
            st["days"] = body.get("days")
            route.fulfill(status=200, content_type="application/json", headers=h,
                          body=json.dumps({"ok": True, "stats": st}, ensure_ascii=False))
            return
        route.fulfill(status=200, content_type="application/json", headers=h,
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


# ------------------------------------------------------------------ A. static
def static_checks():
    print("\n== A. 정적 점검 ==")
    files = ["index.html", "admin.html", "care.html", "core.js", "config.js", "Code.gs", "sw.js",
             "qrcode-mini.js", "i18n.js", "consent-doc.js", "consent-store.js"]
    texts = {name: (ROOT / name).read_text(encoding="utf-8") for name in files}
    for name, text in texts.items():
        low = text.lower()
        hits = [w for w in FORBIDDEN if w.lower() in low]
        check(not hits, f"{name}: 금지어(한·영·일·중) 0건 {hits if hits else ''}")
    sw = texts["sw.js"]
    check("var CACHE = 'iv-care-v16'" in sw, "sw.js: CACHE = iv-care-v16")
    for a in ["./care.html", "./qrcode-mini.js", "./i18n.js", "./consent-doc.js", "./consent-store.js", "./admin.html", "./core.js"]:
        check(a in sw, f"sw.js: ASSETS 에 {a} 포함")
    check("url.origin !== self.location.origin" in sw, "sw.js: 외부 도메인(script.google.com) 캐시 제외 유지")
    cfg = texts["config.js"]
    check("AKfycbx9Abxg-aam9eYDFyaXnuIA_zmHwh9d9CD3oZEqrlbE69-rIFTNyozv47MwIswuq4ngOw" in cfg,
          "config.js: 기존 syncUrl 그대로 유지")
    gs = texts["Code.gs"]
    check("getProperty('ADMIN_PASSWORD')" in gs, "Code.gs: ADMIN_PASSWORD 스크립트 속성 사용 (수정 없음)")
    check("1DsGhAHBgTzZwH35s5xHsLGHTic4anqPcfDMh3I6g1EM" in gs, "Code.gs: 시트 ID 유지")
    idx = texts["index.html"]
    for lang in ("ko", "en", "ja", "zh"):
        check(f'data-lang="{lang}"' in idx, f"index.html: 언어 토글에 data-lang={lang}")
    order = re.findall(r'data-lang="([a-z]+)"', idx)
    check(order[:4] == ["ko", "en", "ja", "zh"], f"index.html: 토글 순서 KO·EN·JA·ZH ({order})")
    i18n = texts["i18n.js"]
    check("'use strict'" in i18n and "root.IVI18N" in i18n, "i18n.js: 구조 유지")
    care = texts["care.html"]
    check("var LANGS = [['ko', 'KO', '한국어'], ['en', 'EN', 'English'], ['ja', 'JA', '日本語'], ['zh', 'ZH', '中文']];" in care,
          "care.html: 언어 링크 KO·EN·JA·ZH 4개")
    adm = texts["admin.html"]
    check("var LANG_NAME = { ko: '한국어', en: 'English (EN)', ja: '日本語', zh: '中文' };" in adm,
          "admin.html: LANG_NAME 에 English (EN) 포함")
    cd = texts["consent-doc.js"]
    check("var FILE_SUFFIX = { ko: '동의서', en: 'Consent', ja: '同意書', zh: '同意书' };" in cd,
          "consent-doc.js: EN 파일 접미사 Consent")


def runtime_dict_checks(ctx, base, mock, errors):
    print("\n== A2. i18n.js 키 누락 0건 (런타임 전수 비교) ==")
    ctx.route("**/script.google.com/**", mock.handle)
    page = new_page(ctx, errors)
    page.goto(base + "/index.html")
    page.wait_for_function("() => !!window.IVI18N && !!window.IVCORE && !!window.IVCONSENT", timeout=15000)
    res = page.evaluate("""() => {
        const I = window.IVI18N, C = window.IVCORE;
        const out = { uiMissing:[], uiExtra:[], dMissing:[], dExtra:[], prodMissing:[], empty:[] };
        const koKeys = Object.keys(I.UI.ko), enKeys = Object.keys(I.UI.en);
        koKeys.forEach(k => { if (!(k in I.UI.en)) out.uiMissing.push(k); if (!String(I.UI.en[k]).trim() && k !== 'sumUnused') out.empty.push('UI:'+k); });
        enKeys.forEach(k => { if (!(k in I.UI.ko)) out.uiExtra.push(k); });
        ['ja','zh'].forEach(l => koKeys.forEach(k => { if (!(k in I.UI[l]) && k !== 'sumUnused') out.uiMissing.push(l+':'+k); }));
        function flat(o, pre){ let r = {}; for (const k in o){ if (o[k] && typeof o[k] === 'object') Object.assign(r, flat(o[k], pre+k+'.')); else r[pre+k] = o[k]; } return r; }
        const fk = flat(I.DATA.ko, ''), fe = flat(I.DATA.en, ''), fz = flat(I.DATA.zh, '');
        Object.keys(fk).forEach(k => { if (!(k in fe)) out.dMissing.push(k); });
        Object.keys(fe).forEach(k => { if (!(k in fk) && !k.startsWith('product.')) out.dExtra.push(k); if (!String(fe[k]).trim()) out.empty.push('D:'+k); });
        Object.keys(fe).filter(k => k.startsWith('product.')).forEach(k => { if (!(k in fk)) out.prodMissing.push(k); });
        Object.keys(fz).forEach(k => { if (!(k in fe)) out.dMissing.push('zh→en:'+k); });
        Object.keys(fe).forEach(k => { if (!(k in fz)) out.dExtra.push('en→zh:'+k); });
        // 코어 데이터 id 가 4개 국어 모두에 있는지
        C.CONDITIONS.forEach(c => ['chip','label','tag'].forEach(k => { const d = I.pick('en','cond',c.id); if (!d || !d[k]) out.dMissing.push('cond:'+c.id+':'+k); }));
        C.PATTERNS.forEach(p => { const d = I.pick('en','pattern',p.id); if (!d || !d.label) out.dMissing.push('pattern:'+p.id); });
        C.FLAGS.forEach(f => { const d = I.pick('en','flag',f.id); if (!d || !d.label || !d.short) out.dMissing.push('flag:'+f.id); });
        C.DURATIONS.forEach(d => { const x = I.pick('en','duration',d.id); if (!x || !x.label || !x.short) out.dMissing.push('duration:'+d.id); });
        C.COURSES.forEach(c => { const x = I.course('en', c); if (!x || !x.name || !x.blurb) out.dMissing.push('course:'+c.id); });
        C.PRODUCTS.forEach(p => { if (!I.product('en', p.name)) out.dMissing.push('product:'+p.name); });
        C.PACKAGES.forEach(p => { const x = I.pkg('en', p); if (!x || !x.name || !x.desc) out.dMissing.push('pkg:'+p.name); });
        // helper
        out.label = [I.label('en','선택 10회'), I.label('en','30회')];
        out.price = [I.price('en','별도 문의'), I.price('en','30만원'), I.price('en','130만원')];
        out.time = I.time('en','약 40분');
        out.base = [I.base('en','생리식염수 0.9% 기반'), I.base('en','생리식염수 0.9% (티옥트산 단독 희석)')];
        out.norm = [I.norm('en'), I.norm('EN'), I.norm('en-US'), I.norm('english'), I.norm('ja'), I.norm('zh')];
        out.htmlLang = I.htmlLang('en');
        out.uiCount = koKeys.length; out.enCount = enKeys.length;
        return out;
    }""")
    print("   UI keys ko/en:", res["uiCount"], res["enCount"])
    check(not res["uiMissing"], f"UI 키 누락 0건 (누락 {res['uiMissing'][:5]})")
    check(not res["uiExtra"], f"UI 키 초과 없음 (초과 {res['uiExtra'][:5]})")
    check(not res["dMissing"], f"데이터 키 누락 0건 (누락 {res['dMissing'][:5]})")
    check(not res["dExtra"], f"데이터 키 초과 없음 (초과 {res['dExtra'][:5]})")
    check(len(res["prodMissing"]) == 24, f"EN 제품명 24종 모두 번역 ({len(res['prodMissing'])})")
    check(not res["empty"], f"빈 번역 0건 ({res['empty'][:5]})")
    check(res["label"] == ["10 sessions of your choice", "30 sessions"], f"label EN ({res['label']})")
    check(res["price"] == ["Ask at reception", "KRW 300,000", "KRW 1,300,000"], f"price EN ({res['price']})")
    check(res["time"] == "About 40 min", f"time EN ({res['time']})")
    check(res["base"] == ["0.9% normal saline base", "0.9% normal saline (thioctic acid diluted separately)"], f"base EN ({res['base']})")
    check(res["norm"] == ["en", "en", "en", "en", "ja", "zh"], f"norm() en 지원 ({res['norm']})")
    check(res["htmlLang"] == "en", f"htmlLang('en') = en ({res['htmlLang']})")
    # consent-doc TEXT · care TEXT 4개 국어 키 일치
    ct = page.evaluate("""() => {
        const T = window.IVCONSENT.TEXT;
        const ks = Object.keys(T.ko).filter(k => T.ko[k] !== undefined);
        const out = { langs: Object.keys(T), diff: [] };
        ks.forEach(k => ['en','ja','zh'].forEach(l => { if (!(k in T[l]) || !String(T[l][k]).trim()) out.diff.push(l+':'+k); }));
        ['en','ja','zh'].forEach(l => Object.keys(T[l]).forEach(k => { if (!(k in T.ko)) out.diff.push('extra '+l+':'+k); }));
        out.files = ['ko','en','ja','zh'].map(l => window.IVCONSENT.fileBase('2026-12-25', l));
        out.enTitle = T.en.title;
        return out;
    }""")
    check(ct["langs"] == ["ko", "ja", "zh", "en"], f"IVCONSENT.TEXT 4개 국어 ({ct['langs']})")
    check(not ct["diff"], f"IVCONSENT 키 누락/불일치 0건 ({ct['diff'][:5]})")
    check(ct["files"] == ["2026-12-25_동의서", "2026-12-25_Consent", "2026-12-25_同意書", "2026-12-25_同意书"],
          f"동의서 파일명 4개 국어 ({ct['files']})")
    check(ct["enTitle"] == "Self-Pay IV Therapy Consent Form", f"EN 동의서 제목 ({ct['enTitle']})")
    page.close()


# ------------------------------------------------------------------ B. patient EN
def patient_flow(browser, base, mock, errors):
    print("\n== B. 환자 화면 — English (EN) ==")
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True)
    ctx.add_init_script("window.__printCalls = 0; window.print = function(){ window.__printCalls = (window.__printCalls || 0) + 1; };")
    ctx.route("**/script.google.com/**", mock.handle)
    all_reqs = []
    ctx.on("request", lambda r: all_reqs.append((r.method, r.url, r.post_data)))

    page = new_page(ctx, errors)
    page.goto(base + "/index.html?lang=en")
    page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
    page.wait_for_function(IDLE, timeout=20000)
    page.wait_for_timeout(400)
    check(page.title() == "IV Therapy AI Pre-Consult", f"?lang=en: 제목 ({page.title()})")
    check(page.evaluate("document.documentElement.lang") == "en", "?lang=en: <html lang=en>")
    btns = page.locator("#langToggle button").all_inner_texts()
    check(btns == ["KO", "EN", "JA", "ZH"], f"언어 토글 4개 KO·EN·JA·ZH ({btns})")
    check(page.locator('#langToggle button[data-lang="en"]').get_attribute("aria-pressed") == "true", "EN 버튼 활성 표시")
    thread_txt = page.locator("#thread").inner_text()
    check("Hello :)" in thread_txt and "pre-consultation we prepare before the doctor" in thread_txt, "?lang=en: 부팅 인사·안내 EN")
    check("Where do you feel worst today" in thread_txt, "?lang=en: 첫 질문 EN")
    check("Fatigue·Low energy" in page.locator("#chips .chip").first.inner_text(), "?lang=en: 증상 선택지 EN")
    check(page.locator("#inp").get_attribute("placeholder") == "e.g. I drank a lot yesterday", "?lang=en: 입력 예시 EN")
    check("Your answers are not saved on this tablet" in page.locator("#privNote").inner_text(), "?lang=en: 하단 안내 EN")
    check(page.locator("#rail1").inner_text() == "Symptoms" and page.locator("#rail4").inner_text() == "Safety", "?lang=en: 진행바 라벨 EN")
    page.screenshot(path=str(SHOTS / "iv_care_v16_patient_en.png"))

    # EN → KO → EN → JA → ZH → EN (첫 화면)
    page.locator('#langToggle button[data-lang="ko"]').click()
    page.wait_for_timeout(250)
    check(page.title() == "수액 AI 사전 상담" and "피곤·무기력" in page.locator("#chips .chip").first.inner_text(), "KO 전환: 제목·선택지")
    page.locator('#langToggle button[data-lang="en"]').click()
    page.wait_for_timeout(250)
    check(page.title() == "IV Therapy AI Pre-Consult" and "Fatigue·Low energy" in page.locator("#chips .chip").first.inner_text(), "EN 복귀: 제목·선택지")
    page.locator('#langToggle button[data-lang="ja"]').click()
    page.wait_for_timeout(250)
    check(page.title() == "輸液 AI 事前カウンセリング" and "疲労・無気力" in page.locator("#chips .chip").first.inner_text(), "JA 전환: 제목·선택지")
    page.locator('#langToggle button[data-lang="zh"]').click()
    page.wait_for_timeout(250)
    check(page.title() == "输液 AI 预诊咨询" and "疲劳·乏力" in page.locator("#chips .chip").first.inner_text(), "ZH 전환: 제목·선택지")
    page.locator('#langToggle button[data-lang="en"]').click()
    page.wait_for_timeout(250)

    # 패키지 메뉴판 EN
    page.locator("#openPackages").click()
    page.wait_for_selector("#packagesModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(200)
    mtxt = page.locator("#packagesModal").inner_text()
    for w in ["Choose-Your-Own Package Menu", "Choose Your Own 10", "Premium Choose Your Own", "No-Pain 10",
              "Mixing caution", "Cinderella (thioctic acid) and vitamin C", "IM intramuscular · SC subcutaneous"]:
        check(w in mtxt, f"EN 메뉴판: '{w}'")
    check("KRW" not in mtxt and "만원" not in mtxt, "EN 메뉴판: 가격 기본 숨김")
    page.locator('.pkg-card[data-no="02"]').click()
    page.wait_for_timeout(120)
    page.locator('.pkg-card[data-no="02"] .pkg-plan').nth(1).click()
    page.wait_for_timeout(120)
    bar = page.locator("#pkgBar").inner_text()
    check("02" in bar and "Premium Choose Your Own" in bar and "30 sessions" in bar, f"EN 메뉴판: 02 · 30 sessions 선택 ({bar})")
    page.locator("#pkgDone").click()
    page.wait_for_timeout(150)

    # EN 상담 → 결과 (패키지 02 선택 상태 유지)
    pick(page, "Fatigue")
    page.wait_for_selector("#bundleBtn:not([hidden])", timeout=10000)
    check("Start consultation with 1 symptom(s)" in page.locator("#bundleBtn").inner_text(), "EN: 번들 버튼 문구")
    page.locator("#bundleBtn").click()
    pick(page, "2–3 days")
    page.wait_for_timeout(120)
    pick(page, "Lack of sleep")
    page.wait_for_timeout(120)
    pick(page, "None of the above")
    page.wait_for_selector("#bundleBtn:not([hidden])", timeout=15000)
    page.wait_for_function(IDLE, timeout=25000)
    page.wait_for_timeout(120)
    page.locator("#bundleBtn").click()
    page.wait_for_selector("#resultView:not([hidden]) #openConsent", timeout=45000)
    page.wait_for_timeout(500)

    res_raw = page.locator("#resultInner").inner_text()
    res_txt = res_raw.replace(CLINIC, "")
    for w in ["✓ Pre-consultation complete", "AI consultation note", "Top recommended course",
              "Vitality & Fatigue Recovery Course", "Myers Cocktail", "About 40 min", "0.9% normal saline base",
              "Reception · Doctor review summary", "This screen is not a diagnosis",
              "Final confirmation by the doctor is required", "✍️ Complete self-pay consent"]:
        check(w in res_txt, f"EN 결과: '{w}'")
    check("In short," in res_txt or "stands out most today" in res_txt, "EN 결과: 소견 문장 EN")
    check(not HANGUL.search(res_txt), f"EN 결과: 병원명 외 한글 0건 ({HANGUL.findall(res_txt)[:5]})")
    page.screenshot(path=str(OUT / "patient_en_result.png"), full_page=True)

    # 결과 화면 토글: EN → JA → ZH → KO → EN
    page.locator('#langToggle button[data-lang="ja"]').click()
    page.wait_for_timeout(250)
    check("✓ 事前カウンセリング完了" in page.locator("#resultInner").inner_text(), "결과 JA 전환")
    page.locator('#langToggle button[data-lang="zh"]').click()
    page.wait_for_timeout(250)
    check("✓ 预诊咨询完成" in page.locator("#resultInner").inner_text(), "결과 ZH 전환")
    page.locator('#langToggle button[data-lang="ko"]').click()
    page.wait_for_timeout(250)
    check("✓ 사전 상담 완료" in page.locator("#resultInner").inner_text(), "결과 KO 전환")
    page.locator('#langToggle button[data-lang="en"]').click()
    page.wait_for_timeout(250)
    check("✓ Pre-consultation complete" in page.locator("#resultInner").inner_text(), "결과 EN 복귀")

    # 익명 통계 logStat lang=en
    check(len(mock.logstat_payloads) >= 1, f"logStat 전송 ({len(mock.logstat_payloads)})")
    if mock.logstat_payloads:
        lp = mock.logstat_payloads[-1]
        check(set(lp.keys()) == {"action", "clinic", "lang", "symptoms", "courseId", "courseName", "packageId", "contraindications"},
              f"logStat 필드 화이트리스트 유지 ({sorted(lp.keys())})")
        check(lp.get("lang") == "en" and lp.get("clinic") == "default", f"logStat: lang=en · clinic=default ({lp.get('lang')}, {lp.get('clinic')})")
        check(lp.get("packageId") == "02" and lp.get("courseId") == 1 and lp.get("courseName") == "활력·피로 회복 코스",
              f"logStat: packageId=02 · courseId=1 · 기본 코스명 유지 ({lp.get('packageId')}, {lp.get('courseId')})")

    # 요약 복사 모달 EN
    page.locator("#copySummary").click()
    page.wait_for_selector("#summaryModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(150)
    sum_txt = page.locator("#sumText").input_value()
    for w in ["[Pre-Consultation Summary]", "Main symptoms: Chronic fatigue", "Duration: 2–3 days",
              "Lifestyle: Lack of sleep", "Top: Vitality & Fatigue Recovery Course", "Final confirmation by the doctor is required"]:
        check(w in sum_txt, f"EN 요약: '{w}'")
    page.locator("#sumDone").click()
    page.wait_for_timeout(120)

    # 접수표 80mm + QR (lang=en)
    page.locator("#printReceipt").click()
    page.wait_for_selector("#receiptOut .rc-title", state="attached", timeout=10000)
    rc_txt = page.locator("#receiptOut").inner_text()
    for w in ["IV Pre-Consultation Receipt", "Main symptoms", "None reported", "Top recommended course",
              "After-IV Care Guide", "Scan the QR code to view", "Final confirmation by the doctor is required"]:
        check(w in rc_txt.replace(CLINIC, ""), f"EN 접수표: '{w}'")
    check(not HANGUL.search(rc_txt.replace(CLINIC, "")), f"EN 접수표: 병원명 외 한글 0건 ({HANGUL.findall(rc_txt.replace(CLINIC, ''))[:5]})")
    check(page.locator("#receiptOut .rc-qr svg").count() == 1, "EN 접수표: QR SVG 삽입")
    qr_png = OUT / "receipt-qr-en.png"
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
    expect_url = page.evaluate("(c) => 'https://cnddmlek-hash.github.io/iv-care-pwa/care.html?lang=en&c=' + encodeURIComponent(c)", CLINIC)
    print("   receipt QR decoded:", dec)
    check(dec["zxing"] == expect_url or dec["cv2"] == expect_url, f"EN 접수표 QR = care.html?lang=en&c=… (zxing={dec['zxing'] == expect_url}, cv2={dec['cv2'] == expect_url})")
    check(page.evaluate("window.__printCalls") >= 1, "EN 접수표 인쇄(window.print) 호출")

    # 네모닉 PNG + 하단 QR (lang=en)
    nemo_path = OUT / "nemonic-v16-en.png"
    with page.expect_download(timeout=15000) as dl:
        page.locator("#saveNemonic").click()
    download = dl.value
    download.save_as(str(nemo_path))
    check(re.match(r"^iv-receipt-80x80-\d{6}\.png$", download.suggested_filename) is not None, f"EN 네모닉 파일명 ({download.suggested_filename})")
    im = Image.open(nemo_path).convert("L")
    check(im.size == (640, 640), "EN 네모닉 PNG 640×640")
    dec2 = decode_qr(nemo_path)
    print("   nemonic QR decoded:", dec2)
    check(dec2["zxing"] == expect_url or dec2["cv2"] == expect_url, f"EN 네모닉 QR = care.html?lang=en&c=… (zxing={dec2['zxing'] == expect_url}, cv2={dec2['cv2'] == expect_url})")

    # EN 동의서
    print("\n== B2. EN 비급여 동의서 (서명 · PNG · 보관함) ==")
    req_start = len(all_reqs)
    page.locator("#openConsent").click()
    page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(250)
    check(page.locator("#consentTitle").inner_text() == "Self-Pay IV Therapy Consent Form", "EN 동의서 모달 제목")
    doc0 = page.locator("#consentDoc").inner_text()
    for w in ["Self-Pay IV Therapy Consent Form", "Information and consent for self-pay IV therapy",
              "Patient name", "Selected course", "Included ingredients",
              "Vitality & Fatigue Recovery Course", "Myers Cocktail",
              "02 Premium Choose Your Own · 30 sessions",
              "1. About the treatment (self-pay)", "2. Main precautions and side effects",
              "3. Mixing caution and separate administration", "4. Consent",
              "Cinderella (thioctic acid) and vitamin C are not mixed in the same IV",
              "I consent to receiving this self-pay IV therapy.",
              "For clinic records, please print or save the completed consent form"]:
        check(w in doc0, f"EN 동의서: '{w}'")
    check("KRW" not in doc0 and "만원" not in doc0, "EN 동의서: 가격 숨김 설정 → 금액 미노출")
    btns = page.locator(".consent__acts button").all_inner_texts()
    check(btns == ["Print for clinic records (A4/80mm)", "Save to tablet archive", "Save as image (PNG)", "Close"],
          f"EN 동의서 버튼 ({btns})")
    check(page.locator("#consentName").get_attribute("placeholder") == "Enter the patient’s name", "EN 동의서 성명 placeholder")
    check("Your name and signature are not sent outside this tablet." in page.locator("#consentNameHint").inner_text(), "EN 동의서 프라이버시 안내")
    check(page.locator("#consentSignClear").inner_text() == "Clear signature" and page.locator("#sigHint").inner_text() == "Sign here", "EN 동의서 서명 UI 문구")
    page.screenshot(path=str(OUT / "patient_en_consent.png"), full_page=True)

    # 유효성 검사
    page.locator("#consentArchive").click()
    page.wait_for_timeout(150)
    check("required consent items" in page.locator("#toast").inner_text(), "EN 동의 체크 없으면 저장 차단")
    check(page.evaluate("window.IVCONSENT_STORE.list().then(l => l.length)") == 0, "차단 시 보관함 0건")

    page.locator("#consentName").fill("John Smith")
    page.locator("#consentAgree1").check()
    page.locator("#consentAgree2").check()
    page.wait_for_timeout(120)
    check("John Smith" in page.locator("#consentDoc").inner_text(), "EN 성명 입력 → 동의서 미리보기 반영")

    box = page.locator("#sigPad").bounding_box()
    page.mouse.move(box["x"] + 60, box["y"] + 90)
    page.mouse.down()
    for i in range(1, 9):
        page.mouse.move(box["x"] + 60 + i * 34, box["y"] + 90 + (28 if i % 2 else -22), steps=3)
    page.mouse.up()
    page.wait_for_timeout(200)
    check(page.locator("#consentDoc .csdoc__sigbox img").count() == 1, "EN 서명 → 미리보기 반영")

    # PNG 저장 파일명 YYYY-MM-DD_Consent.png
    today = page.evaluate("() => IVCONSENT.todayStr()")
    with page.expect_download(timeout=15000) as dlc:
        page.locator("#consentPng").click()
    dc = dlc.value
    png_path = OUT / "consent-export-en.png"
    dc.save_as(str(png_path))
    check(dc.suggested_filename == today + "_Consent.png", f"EN 동의서 PNG 파일명 = YYYY-MM-DD_Consent.png ({dc.suggested_filename})")
    pim = Image.open(png_path)
    check(pim.size == (1240, 1754), f"EN 동의서 PNG A4 규격 ({pim.size})")
    import numpy as np
    arr = np.array(pim.convert("L"))
    check((arr < 128).mean() > 0.01, "EN 동의서 PNG 내용이 비어 있지 않음")

    # 태블릿 보관함 저장 (lang=en)
    page.locator("#consentArchive").click()
    page.wait_for_timeout(500)
    check("Saved to the tablet archive" in page.locator("#toast").inner_text(), "EN 보관함 저장 토스트")
    stored = page.evaluate("() => window.IVCONSENT_STORE.list()")
    check(len(stored) == 1 and stored[0].get("lang") == "en" and stored[0].get("patientName") == "John Smith"
          and stored[0].get("courseName") == "Vitality & Fatigue Recovery Course", "EN 보관함 항목 lang=en · 코스 EN")

    # 인쇄
    before = page.evaluate("window.__printCalls")
    page.locator("#consentPrint").click()
    page.wait_for_timeout(200)
    check(page.evaluate("window.__printCalls") > before, "EN 동의서 인쇄 window.print 호출")
    pr = page.evaluate("() => (document.querySelector('#ivConsentPrint') || {}).innerHTML || ''")
    check("John Smith" in pr and "Self-Pay IV Therapy Consent Form" in pr and "data:image/png" in pr, "EN 동의서 인쇄용 DOM: 성명·서명·EN 제목")

    # 개인정보(성명·서명)가 어떤 요청에도 실리지 않음
    leak = [r for r in all_reqs[req_start:] if "John Smith" in (r[2] or "") or "data:image" in (r[2] or "")]
    check(len(leak) == 0, "동의서 성명·서명 외부 전송 0건")

    page.locator("#consentClose2").click()
    page.wait_for_timeout(150)

    # 다음 환자 → 새 상담 EN 부팅, 보관함은 유지
    page.locator("#resetTop").click()
    page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
    page.wait_for_function(IDLE, timeout=20000)
    page.wait_for_timeout(300)
    check("Hello :)" in page.locator("#thread").inner_text(), "다음 환자: EN 부팅")
    check(page.evaluate("window.IVCONSENT_STORE.list().then(l => l.length)") == 1, "다음 환자 후 보관함 유지")
    return ctx


# ------------------------------------------------------------------ C. care EN
def care_flow(browser, base, errors):
    print("\n== C. care.html (수액 후 주의사항 · EN 포함 4개 국어) ==")
    ctx = browser.new_context(viewport={"width": 430, "height": 900})
    page = new_page(ctx, errors)
    page.goto(base + "/care.html?lang=en&c=" + urllib.parse.quote("테스트 클리닉"))
    page.wait_for_timeout(300)
    check(page.title() == "After-IV Care Guide", f"care EN: 제목 ({page.title()})")
    check(page.evaluate("document.documentElement.lang") == "en", "care EN: <html lang=en>")
    check(page.locator("#clinicLabel").inner_text() == "테스트 클리닉", "care: ?c= 병원명 반영")
    txt = page.locator("body").inner_text()
    for w in ["Stay well hydrated", "Care for the injection site", "Contact us if you notice", "Back to daily life",
              "Please tell us right away if", "contact the clinic or come in right away", "doctor’s examination"]:
        check(w in txt, f"care EN: '{w}'")
    check(page.locator("#cards .card").count() == 4, "care: 안내 카드 4개")
    links = page.locator("#langNav a").all_inner_texts()
    check(links == ["KO", "EN", "JA", "ZH"], f"care: 언어 링크 KO·EN·JA·ZH ({links})")
    check(page.locator('#langNav a[aria-current="true"]').inner_text() == "EN", "care EN: 활성 언어 표시")
    page.screenshot(path=str(SHOTS / "iv_care_v16_care_en.png"), full_page=True)

    for code, title, word in [("ko", "수액 투여 후 주의사항", "충분한 수분 섭취"),
                              ("ja", "輸液投与後の注意事項", "十分な水分補給"),
                              ("zh", "输液后注意事项", "充分补水"),
                              ("en", "After-IV Care Guide", "Stay well hydrated")]:
        page.locator("#langNav a", has_text=code.upper()).click()
        page.wait_for_timeout(300)
        btxt = page.locator("body").inner_text()
        check(page.title() == title and word in btxt, f"care {code.upper()} 전환: 제목·본문")
        check(f"lang={code}" in page.url and "c=" in page.url, f"care {code.upper()}: 언어 링크가 ?c= 유지")
    for w in FORBIDDEN:
        check(w.lower() not in page.locator("body").inner_text().lower(), f"care EN: 금지어 '{w}' 없음")
    ctx.close()


# ------------------------------------------------------------------ D. mobile 360
def mobile_flow(browser, base, errors):
    print("\n== D. 모바일 360px — 토글 한 줄 · 가로 넘침 0px ==")
    for lang in ("ko", "en", "ja", "zh"):
        ctx = browser.new_context(viewport={"width": 360, "height": 780})
        ctx.route("**/script.google.com/**", lambda r: r.fulfill(status=200, content_type="application/json",
                                                                  body='{"ok":true,"data":null,"version":0}'))
        p = new_page(ctx, errors)
        p.goto(base + f"/index.html?lang={lang}")
        p.wait_for_selector("#chips .chip", state="visible", timeout=20000)
        p.wait_for_function(IDLE, timeout=20000)
        p.wait_for_timeout(400)
        info = p.evaluate("""() => {
            const lt = document.querySelector('#langToggle').getBoundingClientRect();
            const arr = [...document.querySelectorAll('#langToggle button')].map(b => {
              const r = b.getBoundingClientRect();
              return { t: b.textContent, left: Math.round(r.left), right: Math.round(r.right), top: Math.round(r.top) };
            });
            return { sw: document.documentElement.scrollWidth, iw: innerWidth,
                     lt: { left: Math.round(lt.left), right: Math.round(lt.right), width: Math.round(lt.width), height: Math.round(lt.height) }, arr };
        }""")
        tops = {b["top"] for b in info["arr"]}
        check(info["sw"] == 360 and info["iw"] == 360, f"index 360 {lang.upper()}: 가로 넘침 0px (scrollWidth={info['sw']})")
        check(len(tops) == 1, f"index 360 {lang.upper()}: 언어 토글 4개 한 줄 (top={sorted(tops)})")
        check(info["lt"]["left"] >= 0 and info["lt"]["right"] <= 360, f"index 360 {lang.upper()}: 토글이 화면 안 ({info['lt']['left']}~{info['lt']['right']})")
        check(info["arr"] and [b["t"] for b in info["arr"]] == ["KO", "EN", "JA", "ZH"], f"index 360 {lang.upper()}: 토글 라벨 순서")
        if lang == "en":
            p.screenshot(path=str(OUT / "index-360-en.png"))
        ctx.close()

        ctx = browser.new_context(viewport={"width": 360, "height": 900})
        p2 = new_page(ctx, errors)
        p2.goto(base + f"/care.html?lang={lang}&c=" + urllib.parse.quote("수메디 클리닉 (샘플)"))
        p2.wait_for_timeout(400)
        info2 = p2.evaluate("""() => {
            const links = [...document.querySelectorAll('#langNav a')].map(a => {
              const r = a.getBoundingClientRect();
              return { t: a.textContent, left: Math.round(r.left), right: Math.round(r.right), top: Math.round(r.top) };
            });
            const cardOver = [...document.querySelectorAll('.card, .hero, .emergency')].filter(c => c.getBoundingClientRect().right > innerWidth + 0.5).length;
            return { sw: document.documentElement.scrollWidth, iw: innerWidth, links, cardOver };
        }""")
        tops2 = {b["top"] for b in info2["links"]}
        check(info2["sw"] == 360 and info2["iw"] == 360, f"care 360 {lang.upper()}: 가로 넘침 0px (scrollWidth={info2['sw']})")
        check(len(tops2) == 1 and info2["cardOver"] == 0, f"care 360 {lang.upper()}: 언어 링크 한 줄 · 카드 넘침 0")
        check(all(b["right"] <= 360 for b in info2["links"]), f"care 360 {lang.upper()}: 링크가 화면 안")
        ctx.close()


# ------------------------------------------------------------------ E. admin
def admin_flow(browser, ctx, base, mock, errors):
    print("\n== E. admin.html — 언어별 비율 EN 라벨 · EN 동의서 보관함 ==")
    page = new_page(ctx, errors)
    page.goto(base + "/admin.html")
    page.wait_for_selector("#loginView:not([hidden])", timeout=15000)
    page.fill("#loginPassword", PASSWORD)
    page.click("#loginBtn")
    page.wait_for_selector("#editorView:not([hidden])", timeout=15000)
    page.wait_for_timeout(900)
    page.wait_for_selector("#statsBody .stat-tile", timeout=10000)
    st = page.locator("#statsBody").inner_text()
    for w in ["한국어", "English (EN)", "日本語", "中文"]:
        check(w in st, f"통계 언어별 비율: '{w}' 라벨")
    rows = page.locator('#statsBody .bar-row[data-key="en"]')
    check(rows.count() == 1 and "9" in rows.inner_text() and "21%" in rows.inner_text(), f"통계 EN 행: 9건 · 21% ({rows.inner_text() if rows.count() else '-'})")
    # EN 동의서 보관함 라벨
    page.wait_for_selector("#archiveList .arch-item", timeout=8000)
    arch_txt = page.locator("#archiveList").inner_text()
    check("John Smith" in arch_txt and "English (EN)" in arch_txt and "Vitality & Fatigue Recovery Course" in arch_txt,
          f"보관함: EN 동의서 항목 · English (EN) 라벨 ({arch_txt[:120]})")
    page.screenshot(path=str(OUT / "admin_lang_en.png"), full_page=True)
    # 보관함 보기 → EN 동의서 재렌더
    page.locator('#archiveList button[data-act="view"]').click()
    page.wait_for_selector("#archiveModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(200)
    adoc = page.locator("#archiveDoc").inner_text()
    check("Self-Pay IV Therapy Consent Form" in adoc and "John Smith" in adoc, "보관함 보기: EN 동의서 재렌더")
    with page.expect_download(timeout=15000) as d2:
        page.locator("#archiveModalPng").click()
    today = page.evaluate("() => IVCONSENT.todayStr()")
    check(d2.value.suggested_filename == today + "_Consent.png", f"보관함 EN PNG 저장 파일명 ({d2.value.suggested_filename})")
    page.locator("#archiveModalClose2").click()
    page.wait_for_timeout(150)
    page.close()


def main():
    static_checks()
    httpd, base = serve(ROOT)
    mock = ApiMock()
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1280, "height": 800})
        runtime_dict_checks(ctx, base, mock, errors)
        ctx.close()
        pctx = patient_flow(browser, base, mock, errors)
        care_flow(browser, base, errors)
        mobile_flow(browser, base, errors)
        admin_flow(browser, pctx, base, mock, errors)
        pctx.close()
        browser.close()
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
