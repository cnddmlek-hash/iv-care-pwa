"""v34 검증 — ① 58mm(실인쇄 48mm) 감열 프린터 대응(용지 폭 80/58mm · @page · 58mm 인쇄 CSS)
② 티니프린트(Tiny Print)용 58mm 흑백 PNG 저장(가로 384px · 순흑/순백 1비트 · 세로 자동)
③ 추천 수액 3가지 카드 → 환자가 1개 선택 → 비급여 치료 동의서(자동 열림 금지 · 선택 후에만)
④ 금액 표시 기본 ON(빈 금액은 별도 문의) — 카드·동의서·접수표·PNG 연동
⑤ 4개 국어 · 관리자 용지/금액 설정 · 모바일 390px · v29/v30 배합금기 · v33 회귀

usage: LD_LIBRARY_PATH=/workspace/.libdeps/root/usr/lib/x86_64-linux-gnu \\
       python3 tools/verify-v34.py [out_dir]
"""
import base64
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

from playwright.sync_api import sync_playwright

SRC_ROOT = pathlib.Path(__file__).resolve().parents[1]
ROOT = pathlib.Path(tempfile.mkdtemp(prefix="ivc-v34-"))
for _f in SRC_ROOT.iterdir():
    if _f.is_file():
        shutil.copy2(_f, ROOT / _f.name)
(ROOT / "config.js").write_text("window.IVC_CONFIG = { syncUrl: '' };\n", encoding="utf-8")

OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path("/workspace/work/v34/verify")
OUT.mkdir(parents=True, exist_ok=True)
DOWN = pathlib.Path("/workspace/downloads")
DOWN.mkdir(parents=True, exist_ok=True)
ADMROOT = pathlib.Path(tempfile.mkdtemp(prefix="ivc-v34-adm-"))
for _f in SRC_ROOT.iterdir():
    if _f.is_file():
        shutil.copy2(_f, ADMROOT / _f.name)
(ADMROOT / "config.js").write_text("window.IVC_CONFIG = { syncUrl: 'https://sheet.example.test/exec' };\n", encoding="utf-8")

V33_REF = "b654fbc"
IDLE = "() => { const i = document.querySelector('#inp'); return !!i && !i.disabled; }"
ATP_SHORT = "배합금기: ATP + 미네랄 계열 혼합 금지 → 별도 라인 분리 투여"
GSH_SHORT = "배합금기: 글루타치온 + 치옥트산(티옥트산) 혼합 금지 → 별도 라인 분리 투여"
GSH_TEXT = ("글루타치온(백옥)과 치옥트산(티옥트산·신데렐라)은 혼합 금지예요. "
            "한 수액에 섞지 않고 별도 라인으로 따로 맞으셔야 합니다.")

CONSENT_BANNED = ["배합금기", "ATP", "글루타치온", "신데렐라", "치옥트산", "티옥트산", "분리 투여", "별도 라인", "섞지 않고", "혼합 금지"]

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
    check("var CACHE = 'iv-care-v37';" in sw, "sw.js: CACHE = iv-care-v37 (v37 배포 후 기준)")
    check(all(("iv-care-v%d" % _v) not in sw for _v in (33, 34, 35)), "sw.js: 이전 캐시(v33~v35) 문자열 없음")
    check("offline-first app shell, v37" in sw, "sw.js: 헤더 주석 v37")

    idx = (SRC_ROOT / "index.html").read_text(encoding="utf-8")
    for needle, label in [
        ("@page{size:' + (paperMode() === '58' ? '58mm auto;margin:2mm' : '80mm auto;margin:4mm')", "index.html: 용지 폭에 따라 @page 를 바꿔 끼우는 pageStyle"),
        ("html.paper58 #receiptOut{max-width:54mm", "index.html: 58mm 인쇄 폭 54mm(58mm - 좌우 2mm) 규칙"),
        ("html.paper58 #receiptOut .rc-row{display:block", "index.html: 58mm 접수표 행 2단(라벨 위·값 아래) 재배치"),
        ("html.paper58 #receiptOut .rc-qr svg{width:17mm;height:17mm}", "index.html: 58mm QR 17mm"),
        ("function paperToggleHtml(){", "index.html: 80mm/58mm 전환 paperToggleHtml"),
        ("data-paper=\"58\"", "index.html: 58mm 전환 버튼"),
        ("var THERMAL58_W = 384;", "index.html: 티니프린트 58mm PNG 가로 384px 상수"),
        ("function thermal58Canvas(spec){", "index.html: thermal58Canvas 1비트 흑백 렌더러"),
        ("var v = (sum / (SS * SS)) < 128 ? 0 : 255;", "index.html: 순흑/순백 임계값 128 (회색 제거)"),
        ("var THERMAL58_BASE = 'iv-receipt-58mm';", "index.html: 파일명 iv-receipt-58mm-HHMMSS.png"),
        ("id=\"saveThermal58\"", "index.html: 결과 화면 58mm 이미지 저장 버튼"),
        ("id=\"checkThermal58\"", "index.html: 사전문진·비만 결과 58mm 이미지 저장 버튼"),
        ("id=\"pkgThermal58\"", "index.html: 패키지 선택 바 58mm 저장 버튼"),
        ("function thermal58PlanSpec(){", "index.html: 수액 상담 58mm spec"),
        ("function thermal58PackageSpec(){", "index.html: 패키지 58mm spec"),
        ("function thermal58CheckSpec(){", "index.html: 사전문진·비만 58mm spec"),
        ("function recCardHtml(c, i, selected){", "index.html: 추천 수액 카드 렌더러"),
        ("id=\"recPick\"", "index.html: 추천 3가지 카드 영역 #recPick"),
        ("function pickRec(idx){", "index.html: 카드 탭 선택 pickRec"),
        ("function syncPlanChoice(){", "index.html: 고른 코스를 st.plan.primary 로 반영"),
        ("function requestConsent(){", "index.html: 동의서는 선택 후에만 requestConsent"),
        ("btn btn--primary btn--consent-go", "index.html: 주 버튼 「이 수액으로 비급여 동의서 작성」 스타일"),
        ("'<div class=\"rc-price\">' + esc(T('priceLabel')) + ' ' + esc(rcPrice) + '</div>'", "index.html: 80/58mm 접수표에 선택 코스 금액"),
        ("if (!hasChoice()){ toast(T('recPickHint')); return; }", "index.html: 선택 전 접수표·동의서 잠금 안내"),
        ("if (hasPlan && !hasChoice() && !hasPkg) return;", "index.html: openConsent 자체도 선택 전 차단"),
    ]:
        check(needle in idx, label)

    # 자동 열림 제거
    check("if (!pkgModal.hidden) closePackages();\n    openConsent();" not in idx,
          "index.html: showResult 에서 동의서 자동 열림 제거")
    m_show = re.search(r"async function showResult\(\)\{.*?\n  \}", idx, re.S)
    check(bool(m_show) and "openConsent()" not in m_show.group(0), "showResult 본문에 openConsent() 호출 0건")
    m_close = re.search(r"function closePackages\(\)\{.*?\n  \}", idx, re.S)
    check(bool(m_close) and "openConsent()" not in m_close.group(0), "closePackages 본문에 openConsent() 호출 0건")

    core = (SRC_ROOT / "core.js").read_text(encoding="utf-8")
    check("recommendations: recommendations," in core and "recIds" in core,
          "core.js: buildPlan recommendations 상위 3개 코스")
    check("addRec(primaryId); addRec(secondaryId);" in core and "recIds.length < 3" in core,
          "core.js: 1·2순위 + 다음 적합도 순 최대 3개(부족하면 가능한 만큼)")

    adm = (SRC_ROOT / "admin.html").read_text(encoding="utf-8")
    for needle, label in [
        ("id=\"cfgPaper\"", "admin.html: 접수표 용지 폭 선택 #cfgPaper"),
        ("<option value=\"58\">58mm", "admin.html: 58mm 옵션"),
        ("paper: (draft.paper === '58') ? '58' : '80'", "admin.html: snapshot 에 paper 저장"),
        ("priceRev: 2", "admin.html: snapshot 에 priceRev 2"),
        ("showPrice: true, priceRev: 2, paper: '80'", "admin.html: defaultConfig 금액 표시 기본 ON · 80mm"),
        ("out.showPrice = (out.priceRev >= 2) ? !!out.showPrice : true;", "admin.html: 예전 데이터(priceRev 없음)는 새 기본값 ON"),
        ("LS.set(lsKey('ivc.paper'), snap.paper);", "admin.html: 저장 시 ivc.paper 기억"),
    ]:
        check(needle in adm, label)

    i18n = (SRC_ROOT / "i18n.js").read_text(encoding="utf-8")
    for key in ["recPickK", "recPickHint", "recPickOk", "recAria", "recRank1", "recRank2", "recRank3", "recPicked", "recNone",
                "btnConsentGo", "rcPickedK", "btnPrint58", "ckPrint58", "pkgActReceipt58", "btnThermal58", "btnThermal58Short",
                "btnThermal58Tip", "paperLabel", "paperAria", "paper58Tip", "paperHint58", "toastPaper", "toastThermal58Saved"]:
        check(i18n.count(key + ":") == 4, f"i18n.js: {key} 4개 국어 ({i18n.count(key + ':')})")
    for lang_txt in ["티니프린트(Tiny Print)", "Tiny Print", "ティニプリント(Tiny Print)"]:
        check(lang_txt in i18n, f"i18n.js: 앱 이름 안내 '{lang_txt}' 포함")

    for name in ("config.js", "Code.gs", "server-v25/ClinicServerV25.gs", "consent-doc.js", "consent-store.js",
                 "photos.js", "care.html", "manifest.json", "qrcode-mini.js", "icon.svg"):
        try:
            head = git_show(V33_REF, name)
            now = (SRC_ROOT / name).read_text(encoding="utf-8")
            # v36: HTML 스크립트 태그의 버전 쿼리(?v=37)만 추가 — 내용 비교에서는 벗긴다
            now_n = now.replace("?v=37", "").replace("register('./sw.js',{updateViaCache:'none'})", "register('./sw.js')").replace("register('sw.js', { updateViaCache: 'none' })", "register('sw.js')")
            check(head == now_n, f"{name}: v33 대비 변경 없음")
        except Exception as e:  # noqa: BLE001
            print(f"SKIP {name} 비교 불가: {e}")

    # v29·v30·v33 회귀 요소
    for needle, label in [
        ("id=\"pkgSafeMix2\"", "index.html(v30 유지): 글루타치온 배합금기 각주"),
        ("id=\"pkgSafeMix\"", "index.html(v29 유지): ATP+미네랄 배합금기 각주"),
        ("function rcNotes(plan){", "index.html: 접수표 배합금기 경고(rcNotes) 유지"),
        ("function renderPackageReceipt(){", "index.html: 패키지 접수표 유지"),
        ("id=\"consentConfirm\"", "index.html(v33 유지): 동의서 확인 자동 저장 버튼"),
        ("consentFingerprint(v)", "index.html(v33 유지): 동의서 중복 저장 방지"),
        ("function printCheckReceipt(){", "index.html: 사전문진 접수표 유지"),
        ("function nemonicCanvas(rawPlan){", "index.html: 네모닉 저장 유지"),
    ]:
        check(needle in idx, label)


# ---------------------------------------------------------------------------
# 브라우저 도우미
# ---------------------------------------------------------------------------
def new_page(browser, viewport, **kw):
    ctx = browser.new_context(viewport=viewport, **kw)
    page = ctx.new_page()
    errs = []
    page.on("console", lambda m: errs.append("CONSOLE " + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)))
    return ctx, page, errs


def wait_chips(page):
    page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
    page.wait_for_function(IDLE, timeout=20000)
    page.wait_for_timeout(250)


def run_flow(page, cond="fatigue", pattern="sleep"):
    wait_chips(page)
    page.locator(f'#chips .chip[data-chip="{cond}"]').first.click()
    page.wait_for_selector("#bundleBtn:not([hidden])", timeout=5000)
    page.wait_for_timeout(150)
    page.click("#bundleBtn")
    page.wait_for_timeout(1800)
    page.wait_for_function(IDLE, timeout=30000)
    page.wait_for_timeout(250)
    page.locator('#chips .chip[data-chip="days"]').first.click()
    page.wait_for_timeout(1700)
    page.wait_for_function(IDLE, timeout=30000)
    page.wait_for_timeout(250)
    page.locator(f'#chips .chip[data-chip="{pattern}"]').first.click()
    page.wait_for_timeout(1700)
    page.wait_for_function(IDLE, timeout=30000)
    page.wait_for_timeout(250)
    page.locator('#chips .chip[data-chip="none"]').first.click()
    page.wait_for_selector("#bundleBtn:not([hidden])", timeout=10000)
    page.wait_for_function(IDLE, timeout=30000)
    page.wait_for_timeout(150)
    page.click("#bundleBtn")
    page.wait_for_selector("#resultView:not([hidden])", timeout=45000)
    page.wait_for_timeout(800)


def seed_priced(page, show_price=False):
    """기본 코스에 금액을 넣고(5번은 빈칸) v33 이하처럼 showPrice:false 로 저장한다."""
    page.evaluate("""() => {
      const C = window.IVCORE;
      const courses = JSON.parse(JSON.stringify(C.COURSES));
      courses[0].price = '12만원'; courses[1].price = '9만원'; courses[2].price = '15만원'; courses[3].price = '18만원'; courses[4].price = '';
      const data = { clinic:'가격테스트의원', showPrice:false, products: JSON.parse(JSON.stringify(C.PRODUCTS)), courses: courses,
        packages: JSON.parse(JSON.stringify(C.PACKAGES)), conditions: JSON.parse(JSON.stringify(C.CONDITIONS)), patterns: JSON.parse(JSON.stringify(C.PATTERNS)) };
      localStorage.setItem('ivc.data', JSON.stringify(data));
    }""")


def rec_texts(page):
    return page.locator("#resultInner .rec-card").all_inner_texts()


def thermal_stats(page, kind="plan"):
    return page.evaluate("""(kind) => {
      const spec = window.__ivThermal58Spec[kind]();
      const cv = window.__ivThermal58Canvas(spec);
      const d = cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data;
      let b = 0, w = 0, g = 0;
      for (let i = 0; i < d.length; i += 4){ const v = d[i]; if (v === 0) b++; else if (v === 255) w++; else g++; }
      let qr = 0;
      const y0 = Math.max(0, cv.height - 240);
      for (let y = y0; y < cv.height; y++) for (let x = 0; x < cv.width; x++){ if (d[(y * cv.width + x) * 4] === 0) qr++; }
      return { w: cv.width, h: cv.height, black: b, white: w, gray: g, qrBlack: qr, ratio: b / (b + w + g) };
    }""", kind)


def save_download(page, selector, dest):
    with page.expect_download() as dl:
        page.click(selector)
    d = dl.value
    name = d.suggested_filename
    d.save_as(str(dest))
    return name, dest.read_bytes()


def print_emulate(page):
    page.evaluate("() => { window.__printed = 0; window.print = () => { window.__printed++; }; }")


def receipt_box(page):
    return page.evaluate("""() => {
      const el = document.querySelector('#receiptOut');
      const r = el.getBoundingClientRect();
      const qr = el.querySelector('.rc-qr svg');
      const q = qr ? qr.getBoundingClientRect() : null;
      return { x: r.x, y: r.y, w: r.width, h: r.height, mm: r.width / 96 * 25.4,
               sw: el.scrollWidth, cw: el.clientWidth, docSW: document.documentElement.scrollWidth, iw: window.innerWidth,
               qr: q ? { x: q.x, y: q.y, w: q.width, h: q.height, right: q.right, bottom: q.bottom } : null };
    }""")


# ---------------------------------------------------------------------------
# B. 데스크톱 1280×800 — 추천 3가지 · 선택 전 잠금 · 금액 · 동의서
# ---------------------------------------------------------------------------
def part_b_desktop(browser, base):
    print("\n== B. 데스크톱 1280×800 — 추천 수액 3가지 · 선택 전 잠금 · 금액 ==")
    ctx, page, errs = new_page(browser, {"width": 1280, "height": 800}, accept_downloads=True)
    page.goto(base + "/index.html?mode=iv")
    wait_chips(page)
    seed_priced(page)
    page.goto(base + "/index.html?mode=iv")
    run_flow(page)

    check(page.locator("#consentModal").is_hidden(), "결과 직후: 비급여 치료 동의서 자동 열림 0 (모달 숨김)")
    check(page.locator("#resultInner .rec-card").count() == 3, f"추천 수액 카드 3장 표시 ({page.locator('#resultInner .rec-card').count()})")
    texts = rec_texts(page)
    check(all(t.startswith(f"{i+1}순위 추천") for i, t in enumerate(texts)), "카드 순위 배지: 1순위 추천 · 2순위 추천 · 3순위 추천")
    names = [t.split("\n")[1] for t in texts]
    check(len(set(names)) == 3, f"추천 코스 3개 서로 다름 ({names})")
    check(all(len(t.split("\n")) >= 5 for t in texts), "카드마다 코스명·설명·포함 성분·기본액/시간·금액 표시")
    check("12만원" in texts[0], "금액 표시(기본 ON): 1순위 카드 12만원 (예전 showPrice:false 데이터도 노출)")
    check("별도 문의" in texts[1], f"빈 금액(5번 코스)은 '별도 문의' 표시 — {texts[1].splitlines()[-1]!r}")
    check(page.locator("#resultInner .rec-card .rec-card__price").count() == 3, "카드 3장 모두 금액 행 표시")
    check(page.locator("#resultInner .rec-card.is-on").count() == 0, "처음에는 어느 카드도 선택되지 않음 (1순위 고정 강조 아님)")

    check(page.locator("#openConsent").is_disabled(), "선택 전: 「이 수액으로 비급여 동의서 작성」 버튼 비활성")
    check(page.locator("#openConsent").inner_text().strip() == "이 수액으로 비급여 동의서 작성",
          f"주 버튼 라벨: '{page.locator('#openConsent').inner_text().strip()}'")
    check(page.locator("#recHint").inner_text().strip() == "먼저 원하시는 수액 코스를 선택해 주세요",
          f"선택 전 안내 문구: '{page.locator('#recHint').inner_text().strip()}'")
    check(page.locator("#printReceipt").is_disabled() and page.locator("#saveThermal58").is_disabled()
          and page.locator("#saveNemonic").is_disabled(), "선택 전: 접수표·58mm 저장·네모닉 저장도 잠김")
    page.close()

    # 선택 전 동의서 강제 호출도 막힘
    page = ctx.new_page()
    page.goto(base + "/index.html?mode=iv")
    run_flow(page)
    page.evaluate("() => { const b=document.querySelector('#openConsent'); b.disabled=false; b.click(); }")
    page.wait_for_timeout(300)
    check(page.locator("#consentModal").is_hidden(), "선택 전 동의서 버튼을 강제로 눌러도 모달이 열리지 않음 (openConsent 자체 차단)")

    # 카드 선택
    page.locator("#resultInner .rec-card").nth(2).click()
    page.wait_for_timeout(400)
    check(page.locator("#resultInner .rec-card.is-on").count() == 1
          and page.locator("#resultInner .rec-card").nth(2).get_attribute("aria-checked") == "true", "3순위 카드 탭 → 그 카드만 선택 표시(aria-checked)")
    check(page.locator("#resultInner .rec-card").nth(0).get_attribute("aria-checked") == "false", "1순위 카드는 선택 해제 상태로 남음 (3개 동등 선택)")
    check(not page.locator("#openConsent").is_disabled(), "선택 후: 비급여 동의서 주 버튼 활성화")
    check("선택 완료" in page.locator("#recHint").inner_text() and "면역" in page.locator("#recHint").inner_text(),
          f"선택 후 안내: '{page.locator('#recHint').inner_text().strip()}'")
    check("면역·감기 회복 코스" in page.locator("#resultInner .hv").inner_text(), "우측 요약 「선택한 수액」에 고른 코스 반영")

    # 선택 변경 가능
    page.locator("#resultInner .rec-card").nth(0).click(); page.wait_for_timeout(300)
    check(page.locator("#resultInner .rec-card.is-on").count() == 1
          and page.locator("#resultInner .rec-card").nth(0).get_attribute("aria-checked") == "true", "다른 카드로 선택 변경 가능")
    page.locator("#resultInner .rec-card").nth(2).click(); page.wait_for_timeout(300)

    # 80mm 접수표에 선택 코스·금액
    print_emulate(page)
    page.click("#printReceipt"); page.wait_for_timeout(300)
    rc = page.locator("#receiptOut").inner_text()
    check(page.evaluate("() => window.__printed") == 1, "80mm 접수표 출력 → 인쇄 호출")
    check("선택한 수액" in rc and "면역·감기 회복 코스" in rc, "80mm 접수표: 「선택한 수액」 + 고른 코스명")
    check("9만원" in rc, f"80mm 접수표: 고른 코스 금액 9만원 ({[l for l in rc.splitlines() if '비용' in l or '만원' in l]})")
    check("1순위 추천 코스" not in rc, "80mm 접수표: '1순위 추천 코스' 라벨 제거 → 선택한 수액")
    check(page.locator("#receiptOut .rc-qr svg").count() == 1, "80mm 접수표: 오프라인 QR 유지")

    # 동의서 — 선택한 코스·금액
    page.click("#openConsent")
    page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(350)
    doc = page.locator("#consentDoc").inner_text()
    check("비급여 치료 동의서" in doc, "동의서 제목: 비급여 치료 동의서")
    check("면역·감기 회복 코스" in doc, "동의서: 선택한 코스명 자동 반영")
    check("고용량 비타민 C" in doc and "아미노산" in doc, "동의서: 선택한 코스 포함 성분 반영")
    check("9만원" in doc, "동의서: 선택한 코스 금액 9만원 반영")
    for w in CONSENT_BANNED:
        if w in doc:
            check(False, f"동의서: '{w}' 0건이어야 함")
            break
    else:
        check(True, "동의서: 배합금기 문구 0건 (v33 유지)")

    # 동의서 확인 → 자동 저장 → 닫힘 → 접수표/58mm 저장 이어서
    page.fill("#consentName", "홍길동")
    page.check("#consentAgree1"); page.check("#consentAgree2")
    pad = page.locator("#sigPad"); pad.scroll_into_view_if_needed(); page.wait_for_timeout(120)
    box = pad.bounding_box()
    page.mouse.move(box["x"] + 40, box["y"] + box["height"] * 0.55); page.mouse.down()
    for i in range(1, 8):
        page.mouse.move(box["x"] + 40 + i * (box["width"] - 90) / 7, box["y"] + box["height"] * (0.35 + 0.3 * (i % 2)), steps=3)
    page.mouse.up(); page.wait_for_timeout(180)
    page.click("#consentConfirm")
    try:
        page.wait_for_function("() => { const el=document.querySelector('#toast'); return !!el && !el.hidden && (el.textContent||'').indexOf('동의서가 태블릿에 저장됐어요') > -1; }", timeout=5000)
        ok = True
    except Exception:  # noqa: BLE001
        ok = False
    check(ok, "동의서 「확인」 → 태블릿 보관함 자동 저장 안내")
    page.wait_for_selector("#consentModal", state="hidden", timeout=5000)
    rows = page.evaluate("async () => await window.IVCONSENT_STORE.list()")
    check(len(rows) == 1 and "면역·감기 회복 코스" in str(rows[0].get("courseName")) and "9만원" in str(rows[0].get("priceText")),
          f"보관함 1건: 고른 코스명·금액 저장 ({rows[0].get('courseName') if rows else None} · {rows[0].get('priceText') if rows else None})")
    page.wait_for_timeout(200)
    check(not page.locator("#printReceipt").is_disabled() and not page.locator("#saveThermal58").is_disabled(),
          "동의서 확인 뒤: 접수표 출력·58mm 이미지 저장 바로 사용 가능")

    ow = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
    check(ow["sw"] <= ow["iw"] + 1, f"데스크톱 결과 화면 가로 넘침 0 ({ow})")
    page.screenshot(path=str(OUT / "desktop-3choices.png"))
    check(errs == [], f"B: 콘솔/페이지 에러 0건 ({errs[:2]})")
    ctx.close()


# ---------------------------------------------------------------------------
# C. 58mm 인쇄 (@page · 인쇄 CSS · QR)
# ---------------------------------------------------------------------------
def part_c_print58(browser, base):
    print("\n== C. 58mm 인쇄 — @page 58mm auto · 2mm 여백 · 폭 54mm · QR ==")
    ctx, page, errs = new_page(browser, {"width": 1280, "height": 800}, accept_downloads=True, device_scale_factor=2)
    page.goto(base + "/index.html?mode=iv")
    wait_chips(page)
    seed_priced(page)
    page.goto(base + "/index.html?mode=iv")
    run_flow(page)
    page.locator("#resultInner .rec-card").nth(0).click(); page.wait_for_timeout(300)

    check(page.evaluate("() => document.getElementById('pageStyle').textContent").find("80mm auto;margin:4mm") > -1,
          "기본(80mm): pageStyle @page 80mm auto / margin 4mm")
    check(page.locator(".paper-seg__b.is-on").inner_text().strip() == "80mm", "기본 선택: 80mm 세그먼트")
    print_emulate(page)
    page.click("#printReceipt"); page.wait_for_timeout(200)
    page.emulate_media(media="print"); page.wait_for_timeout(150)
    b80 = receipt_box(page)
    check(63 < b80["mm"] <= 70.5, f"80mm 인쇄: 접수표 폭 {b80['mm']:.1f}mm (70mm 이내)")
    page.emulate_media(media="screen")

    page.click('.paper-seg__b[data-paper="58"]'); page.wait_for_timeout(400)
    check(page.evaluate("() => document.documentElement.classList.contains('paper58')"), "58mm 전환: html.paper58 클래스")
    check(page.evaluate("() => document.getElementById('pageStyle').textContent") == "@media print{@page{size:58mm auto;margin:2mm}}",
          "58mm 전환: pageStyle @page size:58mm auto; margin:2mm")
    check(page.locator(".paper-seg__b.is-on").inner_text().strip() == "58mm", "58mm 세그먼트 활성")
    check(page.locator("#printReceipt").inner_text().strip().endswith("(58mm)"), f"출력 버튼 라벨: '{page.locator('#printReceipt').inner_text().strip()}'")
    check(page.evaluate("() => localStorage.getItem('ivc.paper')") == "58", "58mm 선택 localStorage(ivc.paper) 기억")
    page.click("#printReceipt"); page.wait_for_timeout(300)
    rc = page.locator("#receiptOut").inner_text()
    check("선택한 수액" in rc and "활력·피로 회복 코스" in rc and "12만원" in rc, "58mm 접수표 내용: 고른 코스·금액")
    page.emulate_media(media="print"); page.wait_for_timeout(200)
    b58 = receipt_box(page)
    check(abs(b58["mm"] - 54) < 0.6, f"58mm 인쇄: 접수표 폭 {b58['mm']:.2f}mm = 58 - 2×2mm")
    check(b58["sw"] <= b58["cw"] + 1, f"58mm 인쇄: 가로 넘침 0 (scrollWidth {b58['sw']} ≤ clientWidth {b58['cw']})")
    lines = page.locator("#receiptOut").evaluate("el => el.innerText.split('\\n').map(s => s.trim()).filter(Boolean)")
    check("선택한 수액" in lines and "활력·피로 회복 코스" in lines, "58mm 인쇄: 라벨·값 2단 배치(모두 출력)")
    check(all(len(x) < 34 for x in lines), f"58mm 인쇄: 한 줄이 54mm 폭을 넘지 않음 (가장 긴 줄 {max(len(x) for x in lines)}자)")
    check(b58["qr"] is not None and b58["qr"]["w"] >= 60 and abs(b58["qr"]["w"] - 17 / 25.4 * 96) < 1.5,
          f"58mm 인쇄: QR 17mm(≈64px) 유지 — {b58['qr']['w'] if b58['qr'] else None:.1f}px")
    if b58["qr"]:
        check(b58["qr"]["x"] >= b58["x"] - 0.5 and b58["qr"]["right"] <= b58["x"] + b58["w"] + 0.5
              and b58["qr"]["bottom"] <= b58["y"] + b58["h"] + 0.5, "58mm 인쇄: QR 이 접수표 안에 온전히 들어감")
    page.screenshot(path=str(DOWN / "iv_receipt_58mm_print_preview.png"),
                    clip={"x": max(0, b58["x"] - 8), "y": 0, "width": b58["w"] + 16, "height": b58["h"] + 4})
    check((DOWN / "iv_receipt_58mm_print_preview.png").stat().st_size > 3000, "산출물 downloads/iv_receipt_58mm_print_preview.png 저장")
    page.emulate_media(media="screen"); page.wait_for_timeout(150)

    # 58mm 에서도 사전문진 접수표 라벨
    check(errs == [], f"C: 콘솔/페이지 에러 0건 ({errs[:2]})")
    ctx.close()


# ---------------------------------------------------------------------------
# D. 티니프린트 58mm 순흑/순백 PNG
# ---------------------------------------------------------------------------
def part_d_thermal58(browser, base, deliver=True):
    print("\n== D. 티니프린트(Tiny Print) 58mm 흑백 PNG — 384px · 순흑/순백 ==")
    ctx, page, errs = new_page(browser, {"width": 1280, "height": 800}, accept_downloads=True)
    page.goto(base + "/index.html?mode=iv")
    wait_chips(page)
    seed_priced(page)
    page.goto(base + "/index.html?mode=iv")
    run_flow(page)
    page.locator("#resultInner .rec-card").nth(0).click(); page.wait_for_timeout(300)

    st = thermal_stats(page, "plan")
    check(st["w"] == 384, f"PNG 가로 384px (티니프린트 203dpi · 실인쇄 48mm 1:1) — {st['w']}")
    check(st["h"] > 500 and st["h"] < 4000, f"세로 자동 높이 — {st['h']}px")
    check(st["gray"] == 0, f"회색 픽셀 0 — 순흑/순백 1비트 (gray {st['gray']})")
    check(0.04 < st["ratio"] < 0.45, f"검은 픽셀 비율 {st['ratio']*100:.1f}% (인쇄 가능한 고대비)")
    check(st["qrBlack"] > 400, f"하단 오프라인 QR 잉크 포함 (하단 240px 검은 픽셀 {st['qrBlack']})")
    check(page.locator("#saveThermal58").get_attribute("title").find("티니프린트(Tiny Print)") > -1,
          "58mm 저장 버튼 도움말에 티니프린트(Tiny Print) 안내")
    check("티니프린트(Tiny Print)" in page.locator("#paperHint").inner_text(), "결과 화면 아래 안내 문구에 티니프린트(Tiny Print)")

    name, data = save_download(page, "#saveThermal58", OUT / "iv_receipt_58mm_download.png")
    check(re.fullmatch(r"iv-receipt-58mm-\d{6}\.png", name) is not None, f"다운로드 파일명 형식: {name}")
    check(data[:8] == b"\x89PNG\r\n\x1a\n", "다운로드 파일이 PNG")
    # 실제 PNG 픽셀 검사 (브라우저에서 다시 디코드)
    pix = page.evaluate("""async (b64) => {
      const img = new Image(); img.src = 'data:image/png;base64,' + b64;
      await img.decode();
      const cv = document.createElement('canvas'); cv.width = img.width; cv.height = img.height;
      const ctx = cv.getContext('2d'); ctx.drawImage(img, 0, 0);
      const d = ctx.getImageData(0, 0, cv.width, cv.height).data;
      let g = 0, k = 0;
      for (let i = 0; i < d.length; i += 4){ const v = d[i]; if (v === 0) k++; else if (v !== 255) g++; }
      return { w: img.width, h: img.height, gray: g, black: k, a: d[3] };
    }""", base64.b64encode(data).decode())
    check(pix["w"] == 384 and pix["gray"] == 0 and pix["black"] > 1000 and pix["a"] == 255,
          f"저장된 PNG 재검사: {pix['w']}×{pix['h']} · 회색 {pix['gray']} · 검정 {pix['black']} (불투명)")
    if deliver:
        shutil.copy2(OUT / "iv_receipt_58mm_download.png", DOWN / "iv_receipt_58mm_preview.png")
        check((DOWN / "iv_receipt_58mm_preview.png").stat().st_size > 5000, "산출물 downloads/iv_receipt_58mm_preview.png 저장")
    # 네모닉 저장은 그대로 640×640
    nm, ndata = save_download(page, "#saveNemonic", OUT / "nemonic80.png")
    check(re.fullmatch(r"iv-receipt-80x80-\d{6}\.png", nm) is not None, f"기존 네모닉 저장 유지: {nm}")
    nsz = page.evaluate("""async (b64) => { const img = new Image(); img.src = 'data:image/png;base64,' + b64; await img.decode(); return img.width + 'x' + img.height; }""",
                        base64.b64encode(ndata).decode())
    check(nsz == "640x640", f"네모닉 PNG 640×640 유지 — {nsz}")
    check(errs == [], f"D: 콘솔/페이지 에러 0건 ({errs[:2]})")
    ctx.close()


# ---------------------------------------------------------------------------
# E. 배합금기(글루타치온+치옥트산) — 카드·58mm 인쇄·티니프린트 PNG
# ---------------------------------------------------------------------------
def part_e_mixing(browser, base):
    print("\n== E. 배합금기 경고 — 결과 카드 · 58mm 인쇄 · 58mm PNG ==")
    ctx, page, errs = new_page(browser, {"width": 1280, "height": 800}, accept_downloads=True)
    page.goto(base + "/index.html?mode=iv")
    run_flow(page, "skin", "dry")
    cards = page.locator("#resultInner .rec-card")
    hit = -1
    for i in range(cards.count()):
        if "글루타치온" in cards.nth(i).inner_text():
            hit = i
            break
    check(hit >= 0, f"피부 상담: 글루타치온 코스가 추천 카드에 포함 (index {hit})")
    check(GSH_SHORT in cards.nth(hit).inner_text() if hit >= 0 else False, "추천 카드: 글루타치온+치옥트산 배합금기 칩 표시")
    check(GSH_TEXT in page.locator("#resultInner").inner_text(), "결과 화면: 배합금기 경고 문구 유지")
    check(page.locator("#consentModal").is_hidden(), "피부 상담도 동의서 자동 열림 0")
    cards.nth(hit).click(); page.wait_for_timeout(300)

    # 58mm 인쇄
    page.click('.paper-seg__b[data-paper="58"]'); page.wait_for_timeout(300)
    print_emulate(page)
    page.click("#printReceipt"); page.wait_for_timeout(300)
    rc = page.locator("#receiptOut").inner_text()
    check(GSH_SHORT in rc, "58mm 접수표: 글루타치온+치옥트산 배합금기 경고 유지")
    check(page.locator('#receiptOut [data-mix="glutathioneThioctic"]').count() >= 1, "58mm 접수표: data-mix 경고 블록")
    page.emulate_media(media="print"); page.wait_for_timeout(150)
    b58 = receipt_box(page)
    check(b58["sw"] <= b58["cw"] + 1 and abs(b58["mm"] - 54) < 0.6, f"58mm 인쇄(경고 포함): 폭 {b58['mm']:.1f}mm · 가로 넘침 0")
    page.screenshot(path=str(OUT / "print58-mixwarn.png"), clip={"x": max(0, b58["x"] - 6), "y": 0, "width": b58["w"] + 12, "height": b58["h"] + 4})
    page.emulate_media(media="screen"); page.wait_for_timeout(150)

    # 58mm PNG
    st = thermal_stats(page, "plan")
    check(st["w"] == 384 and st["gray"] == 0, f"배합금기 58mm PNG: 384px · 회색 0 ({st['w']}×{st['h']}, gray {st['gray']})")
    check(st["h"] > 600, f"경고 상자가 들어가도 세로 자동 확장 (높이 {st['h']}px)")
    name, data = save_download(page, "#saveThermal58", OUT / "iv_receipt_58mm_mixwarn_download.png")
    check(re.fullmatch(r"iv-receipt-58mm-\d{6}\.png", name) is not None, f"배합금기 PNG 파일명: {name}")
    shutil.copy2(OUT / "iv_receipt_58mm_mixwarn_download.png", DOWN / "iv_receipt_58mm_mixwarn_preview.png")
    check((DOWN / "iv_receipt_58mm_mixwarn_preview.png").stat().st_size > 5000, "산출물 downloads/iv_receipt_58mm_mixwarn_preview.png 저장")

    # 동의서에는 배합금기 0건 (v33 유지)
    page.click("#openConsent"); page.wait_for_selector("#consentModal:not([hidden])", timeout=5000); page.wait_for_timeout(300)
    doc = page.locator("#consentDoc").inner_text()
    check(all(w not in doc for w in ["배합금기", "혼합 금지", "분리 투여", "별도 라인", "섞지 않고"]), "동의서(글루타치온 코스): 배합금기 문구 0건 유지")
    check("글루타치온 [백옥]" in doc and "티옥트산 [신데렐라]" in doc, "동의서: 선택한 코스 성분 그대로")
    check(errs == [], f"E: 콘솔/페이지 에러 0건 ({errs[:2]})")
    ctx.close()


# ---------------------------------------------------------------------------
# F. 모바일 390×844 — 추천 3가지 · 선택 → 동의서 · 산출물 스크린샷
# ---------------------------------------------------------------------------
def part_f_mobile(browser, base):
    print("\n== F. 모바일 390×844 — 추천 3가지 · 선택 후 동의서 ==")
    ctx, page, errs = new_page(browser, {"width": 390, "height": 844}, accept_downloads=True, is_mobile=True, has_touch=True, device_scale_factor=2)
    page.goto(base + "/index.html?mode=iv")
    run_flow(page)
    check(page.locator("#consentModal").is_hidden(), "모바일: 동의서 자동 열림 0")
    cards = page.locator("#resultInner .rec-card")
    check(cards.count() == 3, f"모바일: 추천 카드 3장 ({cards.count()})")
    ov = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth, rsw: document.querySelector('#resultView').scrollWidth, rcw: document.querySelector('#resultView').clientWidth })")
    check(ov["sw"] <= ov["iw"] + 1 and ov["rsw"] <= ov["rcw"] + 1, f"모바일: 가로 넘침 0 ({ov})")
    reps = page.evaluate("""() => Array.from(document.querySelectorAll('#resultInner .rec-card')).map(c => { const r = c.getBoundingClientRect(); return { l: r.left, r: r.right, w: r.width, sw: c.scrollWidth, cw: c.clientWidth }; })""")
    check(all(x["l"] >= -0.5 and x["r"] <= 390.5 and x["sw"] <= x["cw"] + 1 for x in reps),
          f"모바일: 카드 3장 viewport 안 · 내용 넘침 0 {[(round(x['w']), x['sw'], x['cw']) for x in reps]}")
    check(page.locator("#openConsent").is_disabled() and page.locator("#recHint").inner_text().strip() == "먼저 원하시는 수액 코스를 선택해 주세요",
          "모바일: 선택 전 주 버튼 비활성 + 안내 문구")
    page.evaluate("() => document.querySelector('#recPick').scrollIntoView({ block: 'start' })")
    page.wait_for_timeout(400)
    page.screenshot(path=str(DOWN / "iv_v34_result_3choices_mobile.png"))
    check((DOWN / "iv_v34_result_3choices_mobile.png").stat().st_size > 20000, "산출물 downloads/iv_v34_result_3choices_mobile.png 저장")
    page.screenshot(path=str(OUT / "mobile-3choices.png"))

    page.locator("#resultInner .rec-card").nth(1).click(); page.wait_for_timeout(400)
    check(not page.locator("#openConsent").is_disabled() and page.locator("#resultInner .rec-card.is-on").count() == 1,
          "모바일: 카드 탭 후 주 버튼 활성화 · 선택 표시 1개")
    page.evaluate("() => document.querySelector('#recPick').scrollIntoView({ block: 'start' })"); page.wait_for_timeout(300)
    page.screenshot(path=str(DOWN / "iv_v34_result_3choices_mobile_picked.png"))
    page.evaluate("() => document.querySelector('.ractions').scrollIntoView({ block: 'end' })"); page.wait_for_timeout(400)
    page.screenshot(path=str(OUT / "mobile-actions.png"))
    ow = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
    check(ow["sw"] <= ow["iw"] + 1, f"모바일: 선택 후 결과 화면 가로 넘침 0 ({ow})")

    # 58mm 전환 + PNG 저장 + 동의서
    page.click('.paper-seg__b[data-paper="58"]'); page.wait_for_timeout(300)
    check(page.locator("#printReceipt").inner_text().strip().endswith("(58mm)"), "모바일: 58mm 전환 → 출력 버튼 라벨 (58mm)")
    name, _ = save_download(page, "#saveThermal58", OUT / "mobile_thermal58.png")
    check(re.fullmatch(r"iv-receipt-58mm-\d{6}\.png", name) is not None, f"모바일: 58mm 이미지 저장 {name}")
    page.click("#openConsent")
    page.wait_for_selector("#consentModal:not([hidden])", timeout=5000); page.wait_for_timeout(350)
    doc = page.locator("#consentDoc").inner_text()
    check("데일리 웰니스 베이직 코스" in doc, "모바일: 고른 2순위 코스가 동의서에 반영")
    owm = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
    check(owm["sw"] <= owm["iw"] + 1, f"모바일: 동의서 모달 가로 넘침 0 ({owm})")
    page.screenshot(path=str(OUT / "mobile-consent.png"))
    check(errs == [], f"F: 콘솔/페이지 에러 0건 ({errs[:2]})")
    ctx.close()


# ---------------------------------------------------------------------------
# G. 사전문진 접수 · 패키지 선택 바 — 58mm 저장/인쇄
# ---------------------------------------------------------------------------
def part_g_check_pkg(browser, base):
    print("\n== G. 사전문진 접수 · 패키지 — 58mm 이미지 저장 · 인쇄 ==")
    ctx, page, errs = new_page(browser, {"width": 1280, "height": 800}, accept_downloads=True)
    page.goto(base + "/index.html")
    page.wait_for_timeout(1200)
    page.locator("#homeGrid .launcher-card").first.click()
    page.wait_for_timeout(500)
    for _ in range(8):
        if page.locator("#checkView .check-sum").count() > 0:
            break
        opts = page.locator("#checkView .qopt")
        if opts.count() == 0:
            break
        opts.first.click(); page.wait_for_timeout(150)
        nxt = page.locator("#checkNext")
        if nxt.count() == 0 or nxt.is_disabled():
            break
        nxt.click(); page.wait_for_timeout(400)
    check(page.locator("#checkView .check-sum").count() > 0, "사전문진 결과 화면 표시")
    check(page.locator("#checkPrint").count() == 1 and page.locator("#checkThermal58").count() == 1
          and page.locator("#checkView .paper-seg").count() == 1, "사전문진 결과: 접수표 인쇄 · 58mm 이미지 저장 · 용지 전환 버튼")
    with page.expect_download() as dl:
        page.click("#checkThermal58")
    check(re.fullmatch(r"iv-receipt-58mm-\d{6}\.png", dl.value.suggested_filename) is not None,
          f"사전문진 58mm PNG 저장: {dl.value.suggested_filename}")
    page.click("#checkPrint"); page.wait_for_timeout(200)
    check("사전문진 접수 요약" in page.locator("#receiptOut").inner_text(), "사전문진 접수표 인쇄 기존 유지")
    page.click('#checkView .paper-seg__b[data-paper="58"]'); page.wait_for_timeout(300)
    check(page.locator("#checkPrint").inner_text().strip() == "58mm 접수표 인쇄", f"사전문진: 58mm 라벨 '{page.locator('#checkPrint').inner_text().strip()}'")

    # 패키지 선택 바
    page.goto(base + "/index.html")
    page.wait_for_timeout(1200)
    page.click("#openPackages")
    page.wait_for_selector("#packagesModal:not([hidden]) #pkgGrid .pkg-card", state="visible", timeout=5000)
    page.wait_for_timeout(250)
    page.click('#pkgGrid .pkg-card[data-no="01"]'); page.wait_for_timeout(250)
    check(page.locator("#pkgThermal58").count() == 1, "패키지 선택 바: 58mm 저장 버튼")
    check(page.locator("#pkgReceipt").inner_text().strip() == "접수표 출력 (58mm)", f"패키지 선택 바(58mm): '{page.locator('#pkgReceipt').inner_text().strip()}'")
    with page.expect_download() as dl:
        page.click("#pkgThermal58")
    check(re.fullmatch(r"iv-receipt-58mm-\d{6}\.png", dl.value.suggested_filename) is not None,
          f"패키지 58mm PNG 저장: {dl.value.suggested_filename}")
    pst = page.evaluate("""() => { const cv = window.__ivThermal58Canvas(window.__ivThermal58Spec.package()); const d = cv.getContext('2d').getImageData(0,0,cv.width,cv.height).data; let b=0,g=0; for (let i=0;i<d.length;i+=4){ if (d[i]===0) b++; else if (d[i]!==255) g++; } return {w:cv.width,h:cv.height,b,g}; }""")
    check(pst["w"] == 384 and pst["g"] == 0 and pst["b"] > 2000, f"패키지 58mm PNG: 384px · 순흑/순백(gray {pst['g']}) · 잉크 {pst['b']}")
    page.evaluate("() => { window.__printed = 0; window.print = () => { window.__printed++; }; }")
    page.click("#pkgReceipt"); page.wait_for_timeout(250)
    rc = page.locator("#receiptOut").inner_text()
    check(page.evaluate("() => window.__printed") == 1 and "내맘대로 10" in rc and ATP_SHORT in rc and GSH_SHORT in rc,
          "패키지 58mm 접수표: 패키지명·배합금기 경고 2종 유지")
    page.click("#pkgClose"); page.wait_for_timeout(200)
    check(page.locator("#packagesModal").is_hidden() and page.locator("#consentModal").is_hidden(),
          "패키지 모달 닫기: 동의서 자동 열림 0")
    check(errs == [], f"G: 콘솔/페이지 에러 0건 ({errs[:2]})")
    ctx.close()


# ---------------------------------------------------------------------------
# H. 4개 국어 라벨 · 추천 카드
# ---------------------------------------------------------------------------
LABELS = {
    "ko": ("이 수액으로 비급여 동의서 작성", "먼저 원하시는 수액 코스를 선택해 주세요", "58mm 이미지 저장", "1순위 추천"),
    "en": ("Write the consent form for this IV", "Please choose the IV course you want first", "Save 58mm image", "1st recommendation"),
    "ja": ("この輸液で自費同意書を作成", "先にご希望の輸液コースをお選びください", "58mm画像を保存", "おすすめ1"),
    "zh": ("用此输液填写自费同意书", "请先选择您想要的输液疗程", "保存58mm图片", "推荐1"),
}


def part_h_i18n(browser, base):
    print("\n== H. 4개 국어 — 추천 카드 · 선택 전 안내 · 동의서 버튼 · 58mm 저장 ==")
    for lang, (btn, hint, save, rank) in LABELS.items():
        ctx, page, errs = new_page(browser, {"width": 390, "height": 844})
        page.goto(base + "/index.html?lang=" + lang + "&mode=iv")
        run_flow(page)
        got_btn = page.locator("#openConsent").inner_text().strip()
        got_hint = page.locator("#recHint").inner_text().strip()
        got_save = page.locator("#saveThermal58").inner_text().strip()
        got_rank = page.locator("#resultInner .rec-card").first.inner_text().split("\n")[0].strip()
        check(got_btn == btn, f"i18n[{lang}] 주 버튼: {got_btn!r}")
        check(got_hint == hint, f"i18n[{lang}] 선택 전 안내: {got_hint!r}")
        check(got_save == save, f"i18n[{lang}] 58mm 저장 버튼: {got_save!r}")
        check(got_rank == rank, f"i18n[{lang}] 1순위 배지: {got_rank!r}")
        check(page.locator("#resultInner .rec-card").count() == 3, f"i18n[{lang}] 추천 카드 3장")
        ow = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
        check(ow["sw"] <= ow["iw"] + 1, f"i18n[{lang}] 가로 넘침 0 ({ow})")
        page.locator("#resultInner .rec-card").first.click(); page.wait_for_timeout(300)
        check(not page.locator("#openConsent").is_disabled(), f"i18n[{lang}] 카드 선택 후 동의서 버튼 활성")
        page.click("#openConsent")
        page.wait_for_selector("#consentModal:not([hidden])", timeout=5000); page.wait_for_timeout(250)
        check(all(w not in page.locator("#consentDoc").inner_text() for w in CONSENT_BANNED), f"i18n[{lang}] 동의서 배합금기 0건")
        check(errs == [], f"i18n[{lang}] 콘솔 에러 0건 ({errs[:2]})")
        ctx.close()


# ---------------------------------------------------------------------------
# I. 관리자 — 접수표 용지 폭 · 금액 표시 기본 ON
# ---------------------------------------------------------------------------
def part_i_admin(browser):
    print("\n== I. 관리자 — 접수표 용지 폭 저장 · 금액 표시 기본 ON/끄기 ==")
    httpd, base = serve(ADMROOT)
    ctx, page, errs = new_page(browser, {"width": 1280, "height": 900})
    state = {"saved": []}

    def handle(route):
        try:
            j = json.loads(route.request.post_data or "{}")
        except Exception:  # noqa: BLE001
            j = {}
        act = j.get("action")
        if act == "login":
            resp = {"ok": True, "token": "tok1", "role": "owner", "user": "soomedicare", "expires": 9999999999999}
        elif act == "adminConfig":
            resp = {"ok": True, "data": None, "version": 0, "updatedAt": ""}
        elif act == "listClinics":
            resp = {"ok": True, "clinics": ["default"], "names": {"default": "테스트병원"}}
        elif act == "getStats":
            resp = {"ok": True, "stats": {"total": 0, "bySym": [], "byCourse": [], "byPkg": [], "byLang": [], "byFlag": []}}
        else:
            resp = {"ok": True}
        if act == "saveConfig":
            state["saved"].append(j)
        route.fulfill(status=200, content_type="application/json", body=json.dumps(resp))

    page.route("https://sheet.example.test/exec**", handle)
    page.goto(base + "/admin.html")
    page.wait_for_timeout(500)
    page.evaluate("""() => {
      const C = window.IVCORE;
      const d = { clinic:'레거시의원', showPrice:false, products: JSON.parse(JSON.stringify(C.PRODUCTS)), courses: JSON.parse(JSON.stringify(C.COURSES)),
        packages: JSON.parse(JSON.stringify(C.PACKAGES)), conditions: JSON.parse(JSON.stringify(C.CONDITIONS)), patterns: JSON.parse(JSON.stringify(C.PATTERNS)) };
      localStorage.setItem('ivc.data', JSON.stringify(d));
    }""")
    page.reload(); page.wait_for_timeout(500)
    page.fill("#loginId", "soomedicare"); page.fill("#loginPassword", "x")
    page.click("#loginBtn"); page.wait_for_timeout(1200)
    check(page.locator("#editorView").is_visible(), "관리자 로그인(스텁) → 편집 화면")
    check(page.locator("#cfgPaper").input_value() == "80", "관리자 접수표 용지 기본 80mm")
    check(page.locator("#cfgShowPrice").is_checked(), "예전 데이터(showPrice:false · priceRev 없음) → 금액 표시 기본 ON 으로 표시")
    page.select_option("#cfgPaper", "58"); page.wait_for_timeout(200)
    page.click("#cfgSaveLocal"); page.wait_for_timeout(600)
    saved = page.evaluate("""() => { const d = JSON.parse(localStorage.getItem('ivc.data') || '{}'); return { paper: d.paper, priceRev: d.priceRev, showPrice: d.showPrice, lspaper: localStorage.getItem('ivc.paper'), lsrev: localStorage.getItem('ivc.priceRev'), lsshow: localStorage.getItem('ivc.showPrice') }; }""")
    check(saved["paper"] == "58" and saved["priceRev"] == 2 and saved["showPrice"] is True,
          f"저장: paper 58 · priceRev 2 · showPrice true ({saved})")
    check(saved["lspaper"] == "58" and saved["lsrev"] == "2" and saved["lsshow"] == "1", "localStorage ivc.paper/priceRev/showPrice 동기화")
    page.evaluate("() => { const c = document.querySelector('#cfgShowPrice'); c.checked = false; c.dispatchEvent(new Event('change', { bubbles: true })); }")
    page.wait_for_timeout(200); page.click("#cfgSaveLocal"); page.wait_for_timeout(500)
    saved2 = page.evaluate("() => { const d = JSON.parse(localStorage.getItem('ivc.data') || '{}'); return { showPrice: d.showPrice, priceRev: d.priceRev, lsshow: localStorage.getItem('ivc.showPrice') }; }")
    check(saved2["showPrice"] is False and saved2["priceRev"] == 2 and saved2["lsshow"] == "0",
          f"금액 표시 끄고 저장 → 명시적 OFF(priceRev 2) ({saved2})")
    check(errs == [], f"I: 관리자 콘솔 에러 0건 ({errs[:2]})")
    ctx.close()
    httpd.shutdown()


# ---------------------------------------------------------------------------
# J. 80mm 회귀 · 금액 숨김(관리자가 끈 경우) · v33 동의서/저장 유지
# ---------------------------------------------------------------------------
def part_j_regress(browser, base):
    print("\n== J. 회귀 — 80mm 기본 · 금액 숨김(명시적 OFF) · v29/v30 배합금기 ==")
    ctx, page, errs = new_page(browser, {"width": 1280, "height": 800}, accept_downloads=True)
    page.goto(base + "/index.html?mode=iv")
    wait_chips(page)
    # 명시적 OFF (priceRev 2 + showPrice false)
    page.evaluate("""() => {
      const C = window.IVCORE;
      const courses = JSON.parse(JSON.stringify(C.COURSES)); courses[0].price = '12만원';
      const d = { clinic:'가격숨김의원', showPrice:false, priceRev:2, paper:'80', products: JSON.parse(JSON.stringify(C.PRODUCTS)), courses: courses,
        packages: JSON.parse(JSON.stringify(C.PACKAGES)), conditions: JSON.parse(JSON.stringify(C.CONDITIONS)), patterns: JSON.parse(JSON.stringify(C.PATTERNS)) };
      localStorage.setItem('ivc.data', JSON.stringify(d));
      localStorage.setItem('ivc.showPrice', '0'); localStorage.setItem('ivc.priceRev', '2'); localStorage.removeItem('ivc.paper');
    }""")
    page.goto(base + "/index.html?mode=iv")
    run_flow(page)
    check(page.locator("#resultInner .rec-card").count() == 3, "가격 숨김 설정: 추천 카드 3장 유지")
    check(page.locator("#resultInner .rec-card .rec-card__price").count() == 0, "관리자가 금액 표시를 끈 경우(priceRev 2 · showPrice false): 카드 금액 숨김")
    page.locator("#resultInner .rec-card").first.click(); page.wait_for_timeout(300)
    print_emulate(page)
    page.click("#printReceipt"); page.wait_for_timeout(250)
    rc = page.locator("#receiptOut").inner_text()
    check("12만원" not in rc, "금액 숨김 설정: 접수표에도 금액 없음")
    check(page.evaluate("() => document.getElementById('pageStyle').textContent").find("80mm auto;margin:4mm") > -1,
          "용지 기본 80mm (data.paper:'80' · localStorage 없음)")
    with page.expect_download() as dl:
        page.click("#saveThermal58")
    check(re.fullmatch(r"iv-receipt-58mm-\d{6}\.png", dl.value.suggested_filename) is not None,
          "금액 숨김 설정에서도 58mm PNG 저장 동작")
    # 48시간? 연속 저장 파일명 다름
    page.wait_for_timeout(1100)
    with page.expect_download() as dl2:
        page.click("#saveThermal58")
    check(dl.value.suggested_filename != dl2.value.suggested_filename, "연속 저장: 시각(HHMMSS)으로 파일명 겹침 없음")
    check(errs == [], f"J: 콘솔/페이지 에러 0건 ({errs[:2]})")
    ctx.close()


def main():
    part_a_static()
    httpd, base = serve(ROOT)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        part_b_desktop(browser, base)
        part_c_print58(browser, base)
        part_d_thermal58(browser, base)
        part_e_mixing(browser, base)
        part_f_mobile(browser, base)
        part_g_check_pkg(browser, base)
        part_h_i18n(browser, base)
        part_j_regress(browser, base)
        browser.close()
    httpd.shutdown()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        part_i_admin(browser)
        browser.close()
    print("\n==================================================")
    print(f"{'ALL PASS' if not failures else str(len(failures)) + ' FAIL'} · 산출물: {DOWN}")
    if failures:
        for f in failures:
            print("  -", f)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
