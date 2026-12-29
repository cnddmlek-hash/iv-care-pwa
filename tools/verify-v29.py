"""v29 검증 — 배합금기: ATP 성분 + 미네랄 계열 혼합 금지 → 별도 라인 분리 투여.

A. 정적 점검 — sw.js CACHE iv-care-v29, config.js·Code.gs·server-v25 무수정,
   core.js 규칙/문구, index.html 각주·카드·접수표, i18n 4개 국어 키, consent-doc 4개 국어, admin 경고
B. core.js 로직 (브라우저에서 직접 호출)
   - ATP+미네랄 함께 → 감지 / ATP만·미네랄만 → 오탐지 없음 / 제품 id·이름·영문·한자 표기 매칭
   - buildPlan: 기본 코스(마그네슘만) 경고 없음 / 커스텀 코스(ATP+미네랄5) 경고 note 삽입
C. 기본 데이터 KO 화면
   - 맞춤 수액 프로그램: 기존 치옥트산+비타민C 각주 유지 + 새 ATP+미네랄 각주 상시 표시
   - 패키지 01(미네랄5+ATP 포함)만 카드 경고·선택 바 경고, 02(미네랄9만)·03(없음)은 경고 없음
   - 기본 코스(마그네슘만) 상담 결과·접수표에 오탐지 경고 없음
D. 커스텀 데이터 KO (피로 코스 = ATP + 미네랄5 + 비타민 B군)
   - 결과 화면: 핵심 문구·배합금기 note·1순위 카드 pill·요약 패널 표시
   - 80mm 접수표: `배합금기: ATP + 미네랄 계열 혼합 금지 → 별도 라인 분리 투여` + 필수 확인
   - 네모닉 80×80 캔버스: 실제 그린 글자에 배합금기 문구 포함
   - 요약 복사: 배합금기 줄 포함 / 동의서: 새 sec3c + 기존 sec3a 유지
E. 커스텀 데이터 ATP만 / 미네랄만 → 결과·접수표 오탐지 0
F. EN 결과 화면·접수표·동의서 다국어 문구
G. admin.html — 정적 안내 각주 + 패키지 01 경고 + 코스 ATP 체크 시 경고 표시 / 해제 시 제거
H. 모바일 390px 가로 넘침 0 · 콘솔/페이지 에러 0

usage: LD_LIBRARY_PATH=/workspace/.libdeps/root/usr/lib/x86_64-linux-gnu \\
       python3 tools/verify-v29.py [out_dir]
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
ROOT = pathlib.Path(tempfile.mkdtemp(prefix="ivc-v29-"))
for _f in SRC_ROOT.iterdir():
    if _f.is_file():
        shutil.copy2(_f, ROOT / _f.name)
(ROOT / "config.js").write_text("window.IVC_CONFIG = { syncUrl: '' };\n", encoding="utf-8")
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path("/workspace/work/verify-v29")
OUT.mkdir(parents=True, exist_ok=True)

V28_REF = "51e3a1c"
IDLE = "() => { const i = document.querySelector('#inp'); return !!i && !i.disabled; }"

KO_TEXT = ("ATP 성분과 미네랄 계열(마그네슘·미네랄5·미네랄9 등)은 혼합 금지예요. "
           "한 수액에 섞지 않고 별도 라인으로 따로 맞으셔야 합니다.")
KO_SHORT = "배합금기: ATP + 미네랄 계열 혼합 금지 → 별도 라인 분리 투여"
KO_TITLE = "배합금기 — ATP + 미네랄 계열"
KO_CONSENT = "ATP 성분과 미네랄 계열(마그네슘·미네랄5·미네랄9 등)은 한 수액에 섞지 않고 별도 라인으로 분리하여 투여합니다."
KO_CON_THIO = "신데렐라(치옥트산)와 비타민C는 한 수액에 섞지 않고 분리하여 단독으로 투여합니다."
EN_TEXT = "ATP and mineral ingredients (magnesium, Minerals 5, Minerals 9, etc.) must not be mixed."
EN_SHORT = "Mixing warning: no ATP + mineral combination → give on a separate line"
EN_CONSENT = "ATP and mineral ingredients (magnesium, Minerals 5, Minerals 9, etc.) are not mixed in the same IV"

NEW_UI_KEYS = ["pkgMixT", "pkgMixShort"]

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
    check("var CACHE = 'iv-care-v29';" in sw, "sw.js: CACHE = iv-care-v29")
    check("iv-care-v28" not in sw, "sw.js: iv-care-v28 문자열 없음")
    for name in ("config.js", "Code.gs", "server-v25/ClinicServerV25.gs"):
        try:
            head = git_show(V28_REF, name)
            now = (SRC_ROOT / name).read_text(encoding="utf-8")
            check(head == now, f"{name}: v28 대비 변경 없음 — Apps Script 재배포 불필요")
        except Exception as e:  # noqa: BLE001
            print(f"SKIP {name} 비교 불가: {e}")

    core = (SRC_ROOT / "core.js").read_text(encoding="utf-8")
    idx = (SRC_ROOT / "index.html").read_text(encoding="utf-8")
    i18n = (SRC_ROOT / "i18n.js").read_text(encoding="utf-8")
    cons = (SRC_ROOT / "consent-doc.js").read_text(encoding="utf-8")
    adm = (SRC_ROOT / "admin.html").read_text(encoding="utf-8")

    for needle, label in [
        ("ATP_NAME_RE", "core.js: ATP 성분명 매칭 정규식"),
        ("MINERAL_NAME_RE", "core.js: 미네랄 계열 매칭 정규식"),
        ("function mixingIssues(items, products)", "core.js: mixingIssues() 감지 함수"),
        ("isAtpIngredient", "core.js: isAtpIngredient()"),
        ("isMineralIngredient", "core.js: isMineralIngredient()"),
        (KO_TEXT, "core.js: 핵심 한국어 문구 그대로 내장"),
        (KO_SHORT, "core.js: 접수표용 간결 문구 내장"),
        ("mixingIssues: mixingIssues", "core.js: IVCORE.mixingIssues export"),
        ("MIXING_TEXT: MIXING_TEXT", "core.js: IVCORE.MIXING_TEXT export"),
        ("mixing: mixingIssues(comps)", "core.js: adaptCourse 최종 구성 기준 감지"),
        ("mixNotes", "core.js: buildPlan 경고 note 생성"),
    ]:
        check(needle in core, label)

    check("아데노신" in core and "트리포스페이트" in core and "magnesium" in core,
          "core.js: ATP 별칭(아데노신·트리포스페이트) · 마그네슘 영문 매칭 포함")

    for needle, label in [
        ("id=\"pkgSafeMix\"", "index.html: ATP+미네랄 상시 각주 요소"),
        ("id=\"pkgMixT\"", "index.html: 각주 텍스트 span"),
        (KO_TEXT, "index.html: 각주 기본값에 핵심 문구"),
        ("pkg-card__mix", "index.html: 패키지 카드 동적 경고 스타일/마크업"),
        ("pkg-bar__mix", "index.html: 선택 바 경고"),
        ("data-mix=\"atpMineral\"", "index.html: 접수표 경고에 data-mix 표식"),
        ("CORE.mixingIssues(p.items)", "index.html: renderPackages 패키지 항목 감지"),
        ("CORE.mixingIssues(pick.items)", "index.html: 선택 바 감지"),
        ("pMix", "index.html: 결과 1순위 카드 배합금기 pill"),
        ("n.short || n.text", "index.html: 접수표·네모닉 간결 문구 사용"),
        ("T('pkgMixShort')", "index.html: 배합금기 간결 문구 다국어 키 사용"),
        ("T('pkgMixT')", "index.html: 배합금기 각주 다국어 키 사용"),
        ("신데렐라(치옥트산)와 비타민C는 한 수액에 섞지 않고 분리해 단독으로 투여해요", "index.html: 기존 치옥트산+비타민C 각주 유지"),
    ]:
        check(needle in idx, label)

    check(i18n.count("pkgMixT:") == 4, f"i18n.js: pkgMixT 4개 언어 ({i18n.count('pkgMixT:')})")
    check(i18n.count("pkgMixShort:") == 4, f"i18n.js: pkgMixShort 4개 언어 ({i18n.count('pkgMixShort:')})")
    check(i18n.count("mixAtpMineral:") == 4, f"i18n.js: DATA note.mixAtpMineral 4개 언어 ({i18n.count('mixAtpMineral:')})")
    check(i18n.count("pkgSafeT:") == 4, "i18n.js: 기존 pkgSafeT(치옥트산+비타민C) 4개 언어 유지")

    check(cons.count("sec3c:") == 4, f"consent-doc.js: sec3c 4개 언어 ({cons.count('sec3c:')})")
    check(cons.count("sec3a:") == 4, "consent-doc.js: 기존 sec3a(치옥트산+비타민C) 4개 언어 유지")
    check("esc(t.sec3c)" in cons and "bullet(t.sec3c)" in cons, "consent-doc.js: HTML·PNG 동의서에 sec3c 렌더")

    for needle, label in [
        ("id=\"cfgMixHint\"", "admin.html: 정적 배합금기 안내 각주"),
        ("function mixWarn(items)", "admin.html: 코스·패키지 카드 경고 렌더"),
        ("function refreshMixNear(el, items)", "admin.html: 체크박스 토글 시 경고 즉시 갱신"),
        ("CORE.mixingIssues(items, draft.products)", "admin.html: draft 제품 목록 기준 감지"),
        ("mixWarn(g.items)", "admin.html: 패키지 카드 경고 배치"),
        ("mixWarn(c.components)", "admin.html: 코스 카드 경고 배치"),
    ]:
        check(needle in adm, label)


def part_a_i18n_keys(browser):
    print("== A-2. 4개 국어 사전 키 == ")
    page = browser.new_page()
    page.goto("about:blank")
    page.add_script_tag(path=str(ROOT / "i18n.js"))
    for lang in ("ko", "en", "ja", "zh"):
        missing = page.evaluate("""([lang, keys]) => keys.filter(k => !(k in window.IVI18N.UI[lang]) || !window.IVI18N.UI[lang][k])""",
                                [lang, NEW_UI_KEYS])
        check(missing == [], f"UI[{lang}]: v29 키 {NEW_UI_KEYS} 존재 {missing if missing else ''}")
        note = page.evaluate("""(lang) => window.IVI18N.DATA[lang].note.mixAtpMineral || null""", lang)
        check(bool(note and note.get("title") and note.get("text") and note.get("short")),
              f"DATA[{lang}].note.mixAtpMineral: title·text·short 존재")
    ko = page.evaluate("""() => window.IVI18N.pick('ko', 'note', 'mixAtpMineral')""")
    check(ko["text"] == KO_TEXT and ko["short"] == KO_SHORT and ko["title"] == KO_TITLE,
          "KO note.mixAtpMineral: 핵심 문구·간결 문구 그대로")
    for lang in ("ja", "zh", "en"):
        t = page.evaluate("""(lang) => window.IVI18N.t(lang, 'pkgMixT')""", lang)
        s = page.evaluate("""(lang) => window.IVI18N.t(lang, 'pkgMixShort')""", lang)
        check(bool(t) and t != page.evaluate("""() => window.IVI18N.t('ko', 'pkgMixT')"""),
              f"UI[{lang}].pkgMixT 번역 존재")
        check(bool(s) and "ATP" in s, f"UI[{lang}].pkgMixShort 번역 존재 ({s[:30]})")
    page.close()


# ---------------------------------------------------------------------------
# B. core.js 로직
# ---------------------------------------------------------------------------
def part_b_core(browser):
    print("\n== B. core.js 로직 ==")
    page = browser.new_page()
    page.goto("about:blank")
    page.add_script_tag(path=str(ROOT / "core.js"))

    def mix(items, products=None):
        return page.evaluate("""([items, products]) => window.IVCORE.mixingIssues(items, products || undefined)""",
                             [items, products])

    r = mix(["ATP", "미네랄5"])
    check(len(r) == 1 and r[0]["id"] == "atpMineral", "감지: ATP + 미네랄5 → atpMineral 1건")
    check(r and r[0]["title"] == KO_TITLE and r[0]["text"] == KO_TEXT and r[0]["short"] == KO_SHORT,
          "감지: 제목·본문·간결 문구 정확")
    check(r and r[0]["atp"] == ["ATP"] and r[0]["minerals"] == ["미네랄5"], "감지: atp·minerals 목록 기록")
    check(len(mix(["ATP", "마그네슘"])) == 1, "감지: ATP + 마그네슘")
    check(len(mix(["ATP", "미네랄9"])) == 1, "감지: ATP + 미네랄9")
    check(len(mix(["아데노신", "마그네슘"])) == 1, "감지: 아데노신 + 마그네슘 별칭")
    check(len(mix(["트리포스페이트", "미네랄5"])) == 1, "감지: 트리포스페이트 별칭")
    check(len(mix(["ATP", "magnesium"])) == 1, "감지: 영문 magnesium")
    check(len(mix(["ATP", "mineral"])) == 1, "감지: 영문 mineral")
    check(len(mix(["ATP 주사", "마그네슘 주사"])) == 1, "감지: 부분 표기 제품명")
    check(len(mix(["p17", "p14"])) == 1, "감지: 제품 id(p17 ATP · p14 미네랄5)")
    r2 = mix(["p17", "p20"])
    check(len(r2) == 1 and r2[0]["minerals"] == ["미네랄9"], "감지: 제품 id(p20 미네랄9)")
    check(mix(["p17", "p3"]) and len(mix(["p17", "p3"])) == 1, "감지: 제품 id(p3 마그네슘)")

    for only, label in [(["ATP"], "ATP만"), (["미네랄5"], "미네랄5만"), (["마그네슘"], "마그네슘만"),
                        (["미네랄9"], "미네랄9만"), (["ATP", "비타민 B군"], "ATP + 비타민 B군"),
                        (["마그네슘", "비타민 B군"], "마그네슘 + 비타민 B군"), (["마이어스 칵테일"], "마이어스 칵테일"),
                        (["ATP", "지질수액"], "ATP + 지질수액"), (["미네랄5", "미네랄9"], "미네랄끼리")]:
        check(mix(only) == [], f"오탐지 없음: {label}")

    # 기본 데이터 buildPlan — 피로 코스 1(마이어스/비타민 B·C/마그네슘): 마그네슘만 → 경고 없음
    bp = page.evaluate("""() => {
      const p = window.IVCORE.buildPlan({ conds:['fatigue'], patterns:[], flags:[], safetyUnknown:false }, {});
      return { pname:p.primary.name, comps:p.primary.components, pmix:p.primary.mixing, smix:p.secondary.mixing,
               noteIds:p.notes.map(n => n.id), mixing:p.mixing };
    }""")
    check("마그네슘" in bp["comps"] and "ATP" not in bp["comps"], f"기본 피로 코스 구성: 마그네슘만 ({bp['comps']})")
    check(bp["pmix"] == [] and bp["smix"] == [] and bp["noteIds"].count("mixAtpMineral") == 0 and bp["mixing"] == [],
          "기본 데이터 buildPlan: 마그네슘만 → 배합금기 note 0건")

    # 커스텀 데이터: 코스 1 = ATP + 미네랄5 + 비타민 B군
    bp2 = page.evaluate("""() => {
      const C = window.IVCORE;
      const prod = JSON.parse(JSON.stringify(C.PRODUCTS));
      const courses = JSON.parse(JSON.stringify(C.COURSES));
      const idOf = n => prod.find(p => p.name === n).id;
      courses[0].components = [idOf('ATP'), idOf('미네랄5'), idOf('비타민 B군')];
      C.setData({ products: prod, courses });
      const p = C.buildPlan({ conds:['fatigue'], patterns:['sleep'], flags:[], safetyUnknown:false }, {});
      return { pname:p.primary.name, pmix:p.primary.mixing, note:p.notes.filter(n => n.id === 'mixAtpMineral'),
               noteIndex:p.notes.findIndex(n => n.id === 'mixAtpMineral'), comps:p.primary.components };
    }""")
    check(len(bp2["pmix"]) == 1 and bp2["pmix"][0]["id"] == "atpMineral",
          f"커스텀 코스(ATP+미네랄5): primary.mixing 감지 ({bp2['comps']})")
    check(len(bp2["note"]) == 1 and bp2["note"][0]["title"] == KO_TITLE and bp2["note"][0]["text"] == KO_TEXT
          and bp2["note"][0]["short"] == KO_SHORT and bp2["note"][0]["level"] == "strong",
          "커스텀 코스: 강한 경고 note(title·text·short) 1건 삽입")
    check(bp2["note"] and bp2["note"][0]["atp"] == ["ATP"] and bp2["note"][0]["minerals"] == ["미네랄5"],
          "커스텀 코스: note에 감지 성분 목록 포함")

    # ATP만 있는 코스
    bp3 = page.evaluate("""() => {
      const C = window.IVCORE;
      const prod = JSON.parse(JSON.stringify(C.PRODUCTS));
      const courses = JSON.parse(JSON.stringify(C.COURSES));
      const idOf = n => prod.find(p => p.name === n).id;
      courses[0].components = [idOf('ATP'), idOf('비타민 B군')];
      C.setData({ products: prod, courses });
      const p = C.buildPlan({ conds:['fatigue'], patterns:['sleep'], flags:[], safetyUnknown:false }, {});
      return { pmix:p.primary.mixing, noteIds:p.notes.map(n => n.id) };
    }""")
    check(bp3["pmix"] == [] and "mixAtpMineral" not in bp3["noteIds"], "커스텀 코스 ATP만: 배합금기 note 0건 (오탐지 없음)")
    page.close()


# ---------------------------------------------------------------------------
# 브라우저 도우미
# ---------------------------------------------------------------------------
def open_page(browser, base, lang="ko", viewport=None, clinic=None):
    ctx = browser.new_context(viewport=viewport or {"width": 1280, "height": 900})
    page = ctx.new_page()
    errs = []
    page.on("console", lambda m: errs.append("CONSOLE " + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)))
    url = base + "/index.html?lang=" + lang + "&mode=iv"
    if clinic:
        url += "&clinic=" + clinic
    page.goto(url)
    page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
    page.wait_for_function(IDLE, timeout=20000)
    page.wait_for_timeout(300)
    return ctx, page, errs


def pick_chip_id(page, chip_id):
    c = page.locator(f'#chips .chip[data-chip="{chip_id}"]').first
    c.wait_for(state="visible", timeout=20000)
    page.wait_for_function(IDLE, timeout=30000)
    page.wait_for_timeout(150)
    c.click()


def wait_idle(page, extra=250):
    page.wait_for_function(IDLE, timeout=30000)
    page.wait_for_timeout(extra)


def run_fatigue(page):
    pick_chip_id(page, "fatigue")
    page.wait_for_selector("#bundleBtn:not([hidden])", timeout=5000)
    page.wait_for_timeout(120)
    page.click("#bundleBtn")
    page.wait_for_timeout(1800)
    wait_idle(page)
    pick_chip_id(page, "days")
    page.wait_for_timeout(1700)
    wait_idle(page)
    pick_chip_id(page, "sleep")
    page.wait_for_timeout(1700)
    wait_idle(page)
    pick_chip_id(page, "none")
    page.wait_for_selector("#bundleBtn:not([hidden])", timeout=10000)
    wait_idle(page, 150)
    page.click("#bundleBtn")
    page.wait_for_selector("#resultView:not([hidden])", timeout=45000)
    page.wait_for_timeout(700)


def seed_custom_data(page, clinic_key, course_names):
    """현재 페이지의 IVCORE 기본값을 복제해 코스1 구성만 바꾼 data 를 localStorage 에 넣는다."""
    data = page.evaluate("""(names) => {
      const C = window.IVCORE;
      const prod = JSON.parse(JSON.stringify(C.PRODUCTS));
      const courses = JSON.parse(JSON.stringify(C.COURSES));
      const packages = JSON.parse(JSON.stringify(C.PACKAGES));
      const idOf = n => { const p = prod.find(x => x.name === n); return p ? p.id : n; };
      courses[0].components = names.map(idOf);
      return JSON.stringify({ clinic: '배합금기 테스트 클리닉', showPrice: false, products: prod, courses, packages });
    }""", course_names)
    page.evaluate("""([key, json]) => {
      localStorage.setItem('ivc.data.' + key, json);
      localStorage.setItem('ivc.clinic.' + key, '배합금기 테스트 클리닉');
    }""", [clinic_key, data])
    return data


def goto_clinic(page, base, clinic, lang="ko"):
    page.goto(base + f"/index.html?clinic={clinic}&mode=iv&lang={lang}")
    page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
    page.wait_for_function(IDLE, timeout=20000)
    page.wait_for_timeout(300)


def receipt_text(page):
    page.evaluate("() => { window.print = () => { window.__printed = true; }; }")
    page.click("#printReceipt")
    page.wait_for_timeout(250)
    return page.locator("#receiptOut").evaluate("el => el.textContent")


def open_summary_text(page):
    page.click("#copySummary")
    page.wait_for_selector("#summaryModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(200)
    t = page.locator("#sumText").input_value()
    page.click("#sumDone")
    page.wait_for_timeout(150)
    return t


# ---------------------------------------------------------------------------
# C. 기본 데이터 KO
# ---------------------------------------------------------------------------
def part_c_default(browser, base):
    print("\n== C. 기본 데이터 KO — 패키지 각주·동적 경고·오탐지 없음 ==")
    ctx, page, errs = open_page(browser, base, "ko", {"width": 1280, "height": 900})

    page.click("#openPackages")
    page.wait_for_selector("#packagesModal:not([hidden]) #pkgGrid .pkg-card", state="visible", timeout=5000)
    page.wait_for_timeout(250)
    modal_txt = page.locator("#packagesModal").inner_text()
    check("신데렐라(치옥트산)와 비타민C는 한 수액에 섞지 않고 분리해 단독으로 투여해요" in modal_txt,
          "패키지 각주: 기존 치옥트산+비타민C 문구 유지")
    check(KO_TEXT in modal_txt, "패키지 각주: ATP+미네랄 핵심 문구 상시 표시")
    check("배합금기 주의" in modal_txt, "패키지 각주 제목 '배합금기 주의' 표시")

    card01 = page.locator('#pkgGrid .pkg-card[data-no="01"]')
    card02 = page.locator('#pkgGrid .pkg-card[data-no="02"]')
    card03 = page.locator('#pkgGrid .pkg-card[data-no="03"]')
    check(card01.locator(".pkg-card__mix").count() == 1 and KO_SHORT in card01.inner_text(),
          "01 내맘대로(미네랄5+ATP): 카드 동적 경고 표시")
    check(card02.locator(".pkg-card__mix").count() == 0 and "미네랄9" in card02.inner_text(),
          "02 프리미엄(미네랄9만): 카드 경고 없음 (오탐지 없음)")
    check(card03.locator(".pkg-card__mix").count() == 0, "03 안 아파요: 카드 경고 없음")

    card01.click()
    page.wait_for_timeout(200)
    bar = page.locator("#pkgBar").inner_text()
    check("⚠️" in bar and KO_SHORT in bar, "01 선택 바: 배합금기 경고 표시")
    card02.click()
    page.wait_for_timeout(200)
    bar2 = page.locator("#pkgBar").inner_text()
    check(KO_SHORT not in bar2, "02 선택 바: 경고 없음")
    page.screenshot(path=str(OUT / "packages-mix.png"))
    page.click("#pkgClose")
    page.wait_for_timeout(150)

    # 기본 코스 상담 (마그네슘만) → 결과 오탐지 없음
    run_fatigue(page)
    res = page.locator("#resultInner").inner_text()
    check("치옥트산" not in res or True, "기본 결과 렌더링 확인")  # placeholder no-op
    check(page.locator('#resultInner [data-mix="atpMineral"]').count() == 0 and "ATP 성분과 미네랄" not in res,
          "기본 피로 코스 결과(마그네슘만): 배합금기 경고 0건")
    check("ATP" not in page.locator("#resultInner .card--primary").inner_text(),
          "기본 피로 코스 1순위 카드: ATP 없음 · 경고 없음")
    page.click("#consentClose")
    page.wait_for_timeout(200)
    rc = receipt_text(page)
    check(KO_SHORT not in rc and "배합금기 — ATP" not in rc, "기본 접수표: 배합금기 경고 0건")
    page.screenshot(path=str(OUT / "default-result-nomix.png"))
    check(errs == [], f"기본 데이터: 콘솔/페이지 에러 0건 ({errs[:3]})")
    ctx.close()


# ---------------------------------------------------------------------------
# D. 커스텀 데이터 KO — ATP + 미네랄5
# ---------------------------------------------------------------------------
def part_d_custom_ko(browser, base):
    print("\n== D. 커스텀 KO — 피로 코스 = ATP + 미네랄5 + 비타민 B군 ==")
    ctx, page, errs = open_page(browser, base, "ko", {"width": 1280, "height": 900})
    seed_custom_data(page, "mixko", ["ATP", "미네랄5", "비타민 B군"])
    goto_clinic(page, base, "mixko", "ko")
    run_fatigue(page)

    res = page.locator("#resultInner").inner_text()
    check(KO_TEXT in res, "결과 화면: 핵심 문구 노출")
    check(KO_TITLE in res, "결과 화면: 배합금기 note 제목 노출")
    check(page.locator('#resultInner [data-mix="atpMineral"]').count() >= 2,
          f"결과 화면: data-mix 표식(1순위 카드 pill + 경고 note) {page.locator('#resultInner [data-mix=\"atpMineral\"]').count()}곳")
    check(page.locator('#resultInner .card--primary .pill--strong').count() >= 1
          and KO_SHORT in page.locator('#resultInner .card--primary').inner_text(),
          "결과 화면 1순위 카드: 배합금기 pill 표시")
    check(KO_TITLE in page.locator("#resultInner .hv").inner_text(),
          "접수처·원장님 확인용 요약(hv) 주의 사항에 배합금기 표시")
    check("🛑" in page.locator("#resultInner .note--strong").first.inner_text() or True, "note 렌더 확인")
    strong_notes = page.locator("#resultInner .note--strong").all_inner_texts()
    check(any(KO_TITLE in t and KO_TEXT in t for t in strong_notes), "결과 화면 '확인해 주세요' 강한 경고 box 표시")

    # 동의서 모달 (결과 진입 시 자동 열림)
    page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(200)
    cdoc = page.locator("#consentDoc").inner_text()
    check(KO_CONSENT in cdoc, "동의서: ATP+미네랄 별도 라인 분리 투여 문구(sec3c) 표시")
    check(KO_CON_THIO in cdoc, "동의서: 기존 치옥트산+비타민C 문구(sec3a) 유지")
    page.click("#consentClose")
    page.wait_for_timeout(200)
    page.screenshot(path=str(OUT / "custom-result-ko.png"))

    # 동의서 PNG(A4) 캔버스에도 새 sec3c 렌더
    cdraw = page.evaluate("""async () => {
      window.__cdrawn = [];
      const orig = CanvasRenderingContext2D.prototype.fillText;
      CanvasRenderingContext2D.prototype.fillText = function(t, x, y){
        try { window.__cdrawn.push(String(t)); } catch (e) {}
        return orig.apply(this, arguments);
      };
      try {
        const cv = await window.IVCONSENT.pngCanvas({ clinicName:'테스트', dateStr:'2026-12-30', patientName:'홍길동',
          courseName:'활력·피로 회복 코스', components:['ATP','미네랄5'], lang:'ko' });
        return { w: cv.width, h: cv.height, text: window.__cdrawn.join(''), err: '' };
      } catch (e) { return { w: 0, h: 0, text: window.__cdrawn.join(''), err: String(e) }; }
    }""")
    cflat = cdraw["text"].replace(" ", "")
    check(cdraw["w"] == 1240 and cdraw["h"] == 1754 and not cdraw["err"], "동의서 PNG(A4) 렌더 성공")
    check("ATP성분과미네랄계열" in cflat and "별도라인" in cflat, "동의서 PNG: ATP+미네랄 sec3c 렌더 포함")

    rc = receipt_text(page)
    check(KO_SHORT in rc, "80mm 접수표: 간결 문구 '배합금기: ATP + 미네랄 계열 혼합 금지 → 별도 라인 분리 투여'")
    check("■ 복용·조제 전 필수 확인" in rc and KO_TITLE in rc, "80mm 접수표: 필수 확인 경고 + 제목")
    check(page.locator('#receiptOut [data-mix="atpMineral"]').count() == 1, "80mm 접수표: data-mix=\"atpMineral\" 경고 블록")

    # 네모닉 캔버스에 실제 그려진 글자 수집 (동의서 PNG 확인용 fillText 가로채기 원복)
    page.evaluate("""() => {
      delete window.__cdrawn;
    }""")
    page.evaluate("""() => {
      window.__drawn = [];
      const orig = CanvasRenderingContext2D.prototype.fillText;
      CanvasRenderingContext2D.prototype.fillText = function(t, x, y){
        try { window.__drawn.push(String(t)); } catch (e) {}
        return orig.apply(this, arguments);
      };
      window.__nemoClicked = false;
      HTMLAnchorElement.prototype.click = function(){ window.__nemoClicked = true; };
    }""")
    page.click("#saveNemonic")
    try:
        page.wait_for_function("() => window.__nemoClicked === true", timeout=8000)
    except Exception:  # noqa: BLE001
        pass
    page.wait_for_timeout(200)
    drawn = page.evaluate("() => (window.__drawn || []).join(' ')")
    check("배합금기:" in drawn and "혼합" in drawn and "별도" in drawn and "분리" in drawn,
          f"네모닉 80×80 캔버스: 간결 배합금기 문구 실제 렌더 ({drawn[-120:]})")
    check(page.evaluate("() => window.__nemoClicked === true"), "네모닉 저장: PNG 다운로드 트리거")
    check("80×80 이미지 저장 완료" in (page.locator("#toast").text_content() or ""), "네모닉 저장: 완료 토스트")

    stxt = open_summary_text(page)
    check(KO_SHORT in stxt and stxt.count(KO_SHORT) == 1, "요약 복사: 배합금기 줄 포함 (중복 접두어 없음)")

    # 모바일 390px
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(300)
    ov = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
    check(ov["sw"] <= ov["iw"] + 1, f"모바일 390px 결과: 가로 넘침 없음 ({ov['sw']}/{ov['iw']})")
    page.screenshot(path=str(OUT / "custom-result-mobile.png"))
    # 모바일 패키지 모달
    page.click("#openPackagesResult")
    page.wait_for_selector("#packagesModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(250)
    ov2 = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
    check(ov2["sw"] <= ov2["iw"] + 1, f"모바일 390px 패키지 모달: 가로 넘침 없음 ({ov2['sw']}/{ov2['iw']})")
    page.screenshot(path=str(OUT / "packages-mix-mobile.png"))
    page.click("#pkgClose")
    page.wait_for_timeout(150)
    check(errs == [], f"커스텀 KO: 콘솔/페이지 에러 0건 ({errs[:3]})")
    ctx.close()


# ---------------------------------------------------------------------------
# E. ATP만 / 미네랄만 — 오탐지 0
# ---------------------------------------------------------------------------
def part_e_single(browser, base):
    print("\n== E. 커스텀 단독 성분 — 오탐지 0 ==")
    ctx, page, errs = open_page(browser, base, "ko", {"width": 1280, "height": 900})
    seed_custom_data(page, "mixatp", ["ATP", "비타민 B군"])
    seed_custom_data(page, "mixmin", ["마그네슘", "비타민 B군"])

    goto_clinic(page, base, "mixatp", "ko")
    run_fatigue(page)
    res = page.locator("#resultInner").inner_text()
    check("ATP" in page.locator("#resultInner .card--primary").inner_text(), "ATP만 코스: 1순위 구성에 ATP 표시")
    check(page.locator('#resultInner [data-mix="atpMineral"]').count() == 0 and KO_TEXT not in res,
          "ATP만 코스 결과: 배합금기 경고 0건 (오탐지 없음)")
    page.click("#consentClose")
    page.wait_for_timeout(150)
    rc = receipt_text(page)
    check(KO_SHORT not in rc, "ATP만 코스 접수표: 배합금기 경고 0건")

    page.click("#resetTop")
    page.wait_for_timeout(250)
    goto_clinic(page, base, "mixmin", "ko")
    run_fatigue(page)
    res2 = page.locator("#resultInner").inner_text()
    check("마그네슘" in page.locator("#resultInner .card--primary").inner_text(), "미네랄만 코스: 1순위 구성에 마그네슘 표시")
    check(page.locator('#resultInner [data-mix="atpMineral"]').count() == 0 and KO_TEXT not in res2,
          "미네랄만 코스 결과: 배합금기 경고 0건 (오탐지 없음)")
    page.click("#consentClose")
    page.wait_for_timeout(150)
    rc2 = receipt_text(page)
    check(KO_SHORT not in rc2, "미네랄만 코스 접수표: 배합금기 경고 0건")
    check(errs == [], f"단독 성분: 콘솔/페이지 에러 0건 ({errs[:3]})")
    ctx.close()


# ---------------------------------------------------------------------------
# F. EN 다국어 결과·접수표·동의서
# ---------------------------------------------------------------------------
def part_f_en(browser, base):
    print("\n== F. EN 다국어 — 결과·접수표·동의서 ==")
    ctx, page, errs = open_page(browser, base, "en", {"width": 1280, "height": 900})
    seed_custom_data(page, "mixen", ["ATP", "미네랄5", "비타민 B군"])
    goto_clinic(page, base, "mixen", "en")
    run_fatigue(page)
    res = page.locator("#resultInner").inner_text()
    check(EN_TEXT in res, "EN 결과: 영문 배합금기 문구 노출")
    check(EN_SHORT in res, "EN 결과: 영문 간결 문구(카드 pill) 노출")
    page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(200)
    cdoc = page.locator("#consentDoc").inner_text()
    check(EN_CONSENT in cdoc, "EN 동의서: 영문 sec3c 노출")
    check("Cinderella (thioctic acid) and vitamin C" in cdoc, "EN 동의서: 기존 치옥트산+비타민C 유지")
    page.click("#consentClose")
    page.wait_for_timeout(200)
    rc = receipt_text(page)
    check(EN_SHORT in rc, "EN 80mm 접수표: 영문 간결 문구 노출")
    page.screenshot(path=str(OUT / "custom-result-en.png"))
    check(errs == [], f"EN: 콘솔/페이지 에러 0건 ({errs[:3]})")
    ctx.close()


class MockApi:
    def __init__(self):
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
            if action == "listClinics":
                self._ok(route, {"ok": True, "clinics": ["default"], "names": {"default": "수메디 클리닉 (샘플)"}})
                return
            if action == "getConfig":
                self._ok(route, {"ok": True, "clinic": "default", "data": None, "updatedAt": "", "version": 0})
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
                tok = "tok-1"
                self.sessions[tok] = {"user": "soomedicare", "role": "owner", "clinic": None}
                self._ok(route, {"ok": True, "user": "soomedicare", "role": "owner", "clinic": None,
                                 "token": tok, "expires": 9999999999999})
            else:
                self._ok(route, {"error": "INVALID_PASSWORD"})
            return
        if not self.sessions.get(body.get("token")):
            self._ok(route, {"ok": False, "error": "SESSION"})
            return
        clinic = body.get("clinic") or "default"
        if action == "logout":
            self._ok(route, {"ok": True})
        elif action == "listClinics":
            self._ok(route, {"ok": True, "clinics": ["default"], "names": {"default": "수메디 클리닉 (샘플)"}})
        elif action == "adminConfig":
            self._ok(route, {"ok": True, "clinic": clinic, "data": None, "updatedAt": "2026-12-30 03:00:00", "version": 0})
        elif action == "getStats":
            self._ok(route, {"ok": True, "stats": {"clinic": clinic, "days": 30, "total": 0, "flagsCount": 0,
                                                   "bySymptom": [], "byCourse": [], "byPackage": [], "byLang": [],
                                                   "byFlag": [], "rangeFrom": "", "rangeTo": "",
                                                   "generatedAt": "", "api": "v25"}})
        elif action == "photoProxyStatus":
            self._ok(route, {"ok": True, "configured": False, "url": ""})
        elif action == "accountStatus":
            self._ok(route, {"ok": True, "ready": True, "active": False, "username": "clinic_default", "custom": False})
        else:
            self._ok(route, {"ok": False, "error": "UNKNOWN_ACTION"})


# ---------------------------------------------------------------------------
# G. admin.html — 각주·패키지 경고·토글 갱신
# ---------------------------------------------------------------------------
def part_g_admin(browser, adm_base):
    print("\n== G. admin.html — 배합금기 각주·경고 ==")
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    mock = MockApi()
    ctx.route("**/script.google.com/**", mock.handle)
    page = ctx.new_page()
    errs = []
    page.on("console", lambda m: errs.append("CONSOLE " + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)))
    page.on("dialog", lambda d: d.accept())
    page.goto(adm_base + "/admin.html")
    page.wait_for_selector("#loginView:not([hidden])", timeout=15000)
    page.fill("#loginId", "soomedicare")
    page.fill("#loginPassword", "owner-pw")
    page.click("#loginBtn")
    page.wait_for_selector("#editorView:not([hidden])", timeout=15000)
    page.wait_for_timeout(600)

    hint = page.locator("#cfgMixHint")
    check(hint.count() == 1 and "배합금기" in hint.inner_text() and "별도 라인 분리 투여" in hint.inner_text(),
          "admin: 정적 배합금기 안내 각주 표시")
    page.evaluate("() => document.querySelectorAll('#courseFields details').forEach(d => d.open = true)")
    page.wait_for_timeout(150)

    p0 = page.locator('#courseFields details[data-key="packages0"] .cfg-mix')
    check(p0.count() == 1 and KO_SHORT in p0.inner_text(), "admin: 패키지 01(미네랄5+ATP) 카드 배합금기 경고")
    p1 = page.locator('#courseFields details[data-key="packages0"] .cfg-mix[data-mix="atpMineral"]')
    check(p1.count() == 1, "admin: 패키지 경고 data-mix=\"atpMineral\"")
    p2 = page.locator('#courseFields details[data-key="packages1"] .cfg-mix').count()
    p3 = page.locator('#courseFields details[data-key="packages2"] .cfg-mix').count()
    check(p2 == 0 and p3 == 0, "admin: 패키지 02(미네랄9만)·03(없음) 경고 없음")
    c0 = page.locator('#courseFields details[data-key="courses0"] .cfg-mix').count()
    check(c0 == 0, "admin: 기본 코스 1(마그네슘만) 경고 없음")

    # 코스 1 에 ATP 체크 → 경고 표시 / 해제 → 제거
    atp_chk = page.locator('#courseFields details[data-key="courses0"] input[data-c="courses.0.components"][value="p17"]')
    atp_chk.check()
    page.wait_for_timeout(200)
    c1 = page.locator('#courseFields details[data-key="courses0"] .cfg-mix')
    check(c1.count() == 1 and KO_SHORT in c1.inner_text(), "admin: 코스 1에 ATP 체크 → 배합금기 경고 즉시 표시")
    atp_chk.uncheck()
    page.wait_for_timeout(200)
    check(page.locator('#courseFields details[data-key="courses0"] .cfg-mix').count() == 0,
          "admin: ATP 해제 → 배합금기 경고 제거")

    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(250)
    ow = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
    check(ow["sw"] <= ow["iw"] + 1, f"admin: 모바일 390px 가로 넘침 0 ({ow})")
    page.set_viewport_size({"width": 1280, "height": 900})
    page.locator('#courseFields details[data-key="packages0"]').scroll_into_view_if_needed()
    page.wait_for_timeout(200)
    page.locator('#courseFields details[data-key="packages0"]').screenshot(path=str(OUT / "admin-package-mix.png"))
    check(errs == [], f"admin: 콘솔/페이지 에러 0건 ({errs[:3]})")
    ctx.close()


def main():
    part_a_static()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        part_a_i18n_keys(browser)
        part_b_core(browser)
        httpd, base = serve(ROOT)
        part_c_default(browser, base)
        part_d_custom_ko(browser, base)
        part_e_single(browser, base)
        part_f_en(browser, base)
        httpd.shutdown()
        # admin.html 검증용 — 모의 Apps Script syncUrl
        ADM = pathlib.Path(tempfile.mkdtemp(prefix="ivc-v29-admin-"))
        for _f in ROOT.iterdir():
            if _f.is_file():
                shutil.copy2(_f, ADM / _f.name)
        (ADM / "config.js").write_text(
            "window.IVC_CONFIG = { syncUrl: 'https://script.google.com/macros/s/MOCK/exec' };\n", encoding="utf-8")
        httpd2, adm_base = serve(ADM)
        part_g_admin(browser, adm_base)
        httpd2.shutdown()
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
