"""v27 검증 — 첫 화면 3개 선택지 런처(사전문진 · 수액상담 · 비만·체중 문의) + 3~4문항 체크 → 접수표 요약.

A. 정적 점검 — sw.js iv-care-v27, config.js·Code.gs·server-v25 무수정(v26 기준), 4개 국어 키 완전성,
   금지 문구('처방' 신규 0 · '살이 빠진다'·'위고비'·'치료 보장' 0), saveConfig 추가 필드 허용 확인
B. KO 흐름 (Chromium · 로컬 모드)
   - 런처 데스크톱 1280px(3열) / 모바일 390px(1열) + 스크린샷 launcher-desktop.png · launcher-mobile.png
   - 🩺 사전문진: 4문항 전체 체크(다중/단일·없음 토글·자유 입력) → 요약·주의 배너·복사 텍스트·80mm 접수표
     → preexam-result.png / 처음으로·다음 환자 → 런처(입력 초기화)
   - ⚖️ 비만·체중 문의: 4문항 전체 체크 → 요약·주의 배너·복사 텍스트·80mm 접수표 → obesity-result.png
   - 💧 수액상담: v26 "친구랑 싸워서 귀가 이상해요" 회귀 PASS → 결과 → ← 처음 / 다음 환자 런처 복귀
   - ← 처음 (모드 상단) 중간 복귀, 모바일 390px 가로 넘침 0, 콘솔/페이지 에러 0
C. EN · JA · ZH — 런처 카드·사전문진/비만 체크 화면 전환, EN 사전문진 전체 결과·복사 텍스트
D. admin.html 첫 화면 선택지 3개 토글 — 모의 Apps Script 로 ON/OFF 원격 저장·재로그인 로드 반영·최소 1개 방어,
   환자 화면에서 꺼진 카드 제외(2개 가운데 정렬 / 1개 가운데) + ?mode=iv·?mode=preexam 직접 진입

usage: LD_LIBRARY_PATH=/workspace/tools/syslibs:/workspace/libs/usr/lib/x86_64-linux-gnu \
       python3 tools/verify-v27.py [out_dir]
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
import urllib.parse
import urllib.request

from playwright.sync_api import sync_playwright

SRC_ROOT = pathlib.Path(__file__).resolve().parents[1]
ROOT = pathlib.Path(tempfile.mkdtemp(prefix="ivc-v27-"))
for _f in SRC_ROOT.iterdir():
    if _f.is_file():
        shutil.copy2(_f, ROOT / _f.name)
(ROOT / "config.js").write_text("window.IVC_CONFIG = { syncUrl: '' };\n", encoding="utf-8")
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path("/workspace/work/verify-v27")
OUT.mkdir(parents=True, exist_ok=True)

IDLE = "() => { const i = document.querySelector('#inp'); return !!i && !i.disabled; }"
VIEW = "() => document.body.getAttribute('data-view')"

NEW_UI_KEYS = [
    "homeHi", "homeSub", "homeFine", "homeBack", "homeBackAria", "homeGo",
    "ckStep", "ckPrev", "ckNext", "ckSee", "ckFreeSym", "ckFreeSymPh", "ckMemo", "ckMemoPh",
    "ckFreeTag", "ckNoPick", "ckHome", "ckNextPatient", "ckPrint", "ckCopy",
    "prexTitle", "prexQ1", "prexQ1h", "prexQ2", "prexQ2h", "prexQ3", "prexQ3h", "prexQ4", "prexQ4h",
    "prexWarnK", "prexWarnT", "prexWarnD", "prexRowSym", "prexRowOnset", "prexRowWarn", "prexRowMed",
    "prexSummaryHead", "prexNote",
    "obesTitle", "obesQ1", "obesQ1h", "obesQ2", "obesQ2h", "obesQ3", "obesQ3h", "obesQ4", "obesQ4h",
    "obesWarnK", "obesWarnT", "obesWarnD", "obesRowGoal", "obesRowExp", "obesRowHealth", "obesRowWay",
    "obesSummaryHead", "obesNote",
]
NEW_DATA_GROUPS = {
    "home": ["preexam", "iv", "obesity"],
    "preexamQ1": ["ear", "nose", "throat", "cough", "dizzy", "feverish", "fatigue", "other"],
    "preexamQ2": ["today", "d23", "d47", "week"],
    "preexamQ3": ["fever", "pain", "injury", "dizzy", "none"],
    "preexamQ4": ["meds", "allergy", "pregnant", "none"],
    "obesityQ1": ["loss", "appetite", "shape", "numbers", "maintain"],
    "obesityQ2": ["first", "diet", "clinic", "ongoing"],
    "obesityQ3": ["chronic", "thyroid", "meds", "pregnant", "none"],
    "obesityQ4": ["doctor", "lifestyle", "program"],
}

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


def find_base():
    try:
        out = subprocess.run(["git", "log", "--format=%H", "--grep=V26:", "-1"], cwd=str(SRC_ROOT),
                             capture_output=True, text=True, check=True).stdout.strip()
        if out:
            return out
    except Exception:  # noqa: BLE001
        pass
    return "afeed03"


BASE = find_base()


# ---------------------------------------------------------------------------
# A. 정적 점검
# ---------------------------------------------------------------------------
def part_a_static():
    print("== A. 정적 점검 ==")
    sw = (SRC_ROOT / "sw.js").read_text(encoding="utf-8")
    check("var CACHE = 'iv-care-v27';" in sw, "sw.js: CACHE = iv-care-v27")
    check("iv-care-v26" not in sw, "sw.js: iv-care-v26 문자열 없음")
    for name in ("config.js", "Code.gs", "server-v25/ClinicServerV25.gs"):
        try:
            head = git_show(BASE, name)
            now = (SRC_ROOT / name).read_text(encoding="utf-8")
            check(head == now, f"{name}: v26({BASE[:7]}) 대비 무수정 — Apps Script 재배포 불필요")
        except Exception as e:  # noqa: BLE001
            print(f"SKIP {name} 비교 불가: {e}")

    idx = (SRC_ROOT / "index.html").read_text(encoding="utf-8")
    i18n = (SRC_ROOT / "i18n.js").read_text(encoding="utf-8")
    core = (SRC_ROOT / "core.js").read_text(encoding="utf-8")
    adm = (SRC_ROOT / "admin.html").read_text(encoding="utf-8")
    srv = (SRC_ROOT / "server-v25/ClinicServerV25.gs").read_text(encoding="utf-8")

    # 서버 saveConfig 가 추가 필드(homeModes)를 거부하지 않는지 — 허용 목록 없이 data 전체를 저장
    sc = srv[srv.find("if(b.action!=='saveConfig')"):]
    check("JSON.stringify(data).length>49000" in sc and "homeModes" not in srv and
          "setValues([[clinic,JSON.stringify(data),updatedAt,version]])" in sc,
          "server-v25 saveConfig: data JSON 전체 저장(허용 목록 없음) → homeModes 추가 필드 허용, 서버 무수정")

    # 금지 문구 — 신규 문구 0
    check("처방" not in i18n and "처방" not in core, "i18n.js·core.js: '처방' 0건")
    check(idx.count("처방") == 1 and "진단·처방·효과 보장 표현은 쓰지 말고" in idx,
          "index.html: '처방' 은 기존 Gemini 금지어 지시 1곳뿐 (환자 노출 문구 0건)")
    for w in ("살이 빠진다", "위고비", "치료 보장", "치료보장"):
        check(w not in i18n and w not in idx, f"i18n.js·index.html: '{w}' 0건")
    for w in ("prescribe", "prescription", "Ozempic", "Wegovy", "guarantee"):
        check(w.lower() not in i18n.lower(), f"i18n.js: 금지 의료 표현 '{w}' 0건")
    for w in ("処方", "위고비", "处方"):
        check(w not in i18n, f"i18n.js: 금지 의약 표현 '{w}' 0건")

    # 구현 확인
    check("id=\"launcherView\"" in idx and "id=\"checkView\"" in idx, "index.html: 런처(#launcherView) · 체크(#checkView) 뷰")
    check("id=\"modeBar\"" in idx and "id=\"homeBack\"" in idx, "index.html: 모드 상단 ← 처음(#homeBack) 바")
    check("function normHomeModes" in idx and "homeModes = normHomeModes(d.homeModes)" in idx,
          "index.html: homeModes 설정 정규화(기본 3개 ON · 최소 1개 보장)")
    check("HOME_KEYS = ['preexam', 'iv', 'obesity']" in idx, "index.html: 첫 화면 선택지 3개 키")
    for key in ("prexQ1", "prexQ4", "obesQ1", "obesQ4"):
        check(key in idx, f"index.html: {key} 체크 정의")
    check("'q1text'" in idx and "'q4text'" in idx, "index.html: 사전문진 자유 입력(한 줄 증상 · 간단 메모)")
    check("data-check-warn" in idx, "index.html: 체크 결과 주의 배너")
    check("function checkSummaryText" in idx and "function renderCheckReceipt" in idx,
          "index.html: 요약 복사 텍스트 · 80mm 접수표 렌더러")
    check("function normMode" in idx and "QS.get('mode')" in idx and "QS.get('c')" in idx,
          "index.html: ?mode=iv|preexam|obesity · ?c= 호환 파라미터")
    check("function showLauncher" in idx and "showLauncher();" in idx.split("/* ---------------- init ---------------- */")[-1],
          "index.html: 첫 진입은 런처(showLauncher)")
    check("function nextPatient(){\n    resetState();\n    showLauncher();\n  }" in idx,
          "index.html: 다음 환자 → 초기화 후 런처")

    # admin.html 토글
    for cid in ("cfgHomePreexam", "cfgHomeIv", "cfgHomeObesity"):
        check(f'id="{cid}"' in adm, f"admin.html: 첫 화면 선택지 체크박스 #{cid}")
    check("homeModes: normalizeHomeModes(draft.homeModes)" in adm and "out.homeModes = normalizeHomeModes(out.homeModes)" in adm,
          "admin.html: snapshot·normalizeConfig 에 homeModes 포함")
    check("첫 화면 선택지는 최소 1개는 켜져 있어야 해요" in adm, "admin.html: 최소 1개 ON 방어 토스트")
    check("cfgShowPrice" in adm and adm.count("homeModes") >= 8, f"admin.html: homeModes 처리 {adm.count('homeModes')}곳")


def part_a_i18n_keys(browser):
    print("== A-2. 4개 국어 사전 키 ==")
    page = browser.new_page()
    page.goto("about:blank")
    page.add_script_tag(path=str(ROOT / "i18n.js"))
    for lang in ("ko", "en", "ja", "zh"):
        missing = page.evaluate("""([lang, keys]) => keys.filter(k => !(k in window.IVI18N.UI[lang]) || !window.IVI18N.UI[lang][k])""",
                                [lang, NEW_UI_KEYS])
        check(missing == [], f"UI[{lang}]: v27 키 {len(NEW_UI_KEYS)}종 모두 존재 {missing if missing else ''}")
        for grp, ids in NEW_DATA_GROUPS.items():
            need = "name" if grp == "home" else "label"
            miss = page.evaluate("""([lang, grp, ids, need]) => ids.filter(id => !window.IVI18N.DATA[lang][grp] || !window.IVI18N.DATA[lang][grp][id] || !window.IVI18N.DATA[lang][grp][id][need])""",
                                 [lang, grp, ids, need])
            check(miss == [], f"DATA[{lang}].{grp}: {len(ids)}종 {need} 존재 {miss if miss else ''}")
        # ko 와 전체 키 패리티 (ko 값이 빈 문자열인 기존 placeholder sumUnused 는 제외)
        miss_all = page.evaluate("""(lang) => Object.keys(window.IVI18N.UI.ko).filter(k => window.IVI18N.UI.ko[k] !== '' && !(k in window.IVI18N.UI[lang]))""", lang)
        check(miss_all == [], f"UI[{lang}]: ko 와 전체 키 패리티 (누락 {miss_all[:5]})")
    # 카드 문구 확인 (brief 문구 그대로)
    k = page.evaluate("""() => { const D = window.IVI18N.DATA.ko.home; const U = window.IVI18N.UI.ko;
        return { pre: D.preexam, iv: D.iv, ob: D.obesity, hi: U.homeHi, back: U.homeBack, prexNote: U.prexNote, obesNote: U.obesNote }; }""")
    check(k["pre"]["name"] == "사전문진" and k["pre"]["desc"] == "진료 전 불편한 부위·기간·복용약을 간단히 정리해요",
          "KO 카드1 사전문진 문구 (brief 그대로)")
    check(k["iv"]["name"] == "수액상담" and k["iv"]["desc"] == "컨디션에 맞는 맞춤 수액 프로그램을 대화로 찾아요",
          "KO 카드2 수액상담 문구 (brief 그대로)")
    check(k["ob"]["name"] == "비만·체중 문의" and k["ob"]["desc"] == "목표·경험·관심 사항을 체크해 원장님 상담 전 정리해요",
          "KO 카드3 비만·체중 문의 문구 (brief 그대로)")
    check(k["hi"] == "어떤 상담이 필요하신가요?", "KO 런처 안내 문구")
    page.close()


# ---------------------------------------------------------------------------
# 브라우저 도우미
# ---------------------------------------------------------------------------
def open_page(browser, base, lang="ko", viewport=None, query=""):
    ctx = browser.new_context(viewport=viewport or {"width": 1280, "height": 900})
    page = ctx.new_page()
    errs = []
    page.on("console", lambda m: errs.append("CONSOLE " + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)))
    page.goto(base + "/index.html?lang=" + lang + query)
    page.wait_for_selector("#homeGrid .launcher-card", state="visible", timeout=20000)
    page.wait_for_timeout(250)
    return ctx, page, errs


def card_names(page):
    return [t.strip() for t in page.locator("#homeGrid .launcher-card .launcher-card__t").all_inner_texts()]


def click_card(page, mode):
    page.locator(f'#homeGrid .launcher-card[data-mode="{mode}"]').click()
    page.wait_for_timeout(200)


def q_title(page):
    return page.locator("#checkQ").inner_text().strip()


def q_opts(page):
    return [t.strip() for t in page.locator("#checkInner .qopt .qopt__t").all_inner_texts()]


def click_opt(page, opt_id):
    page.locator(f'#checkInner .qopt[data-opt="{opt_id}"]').click()
    page.wait_for_timeout(80)


def pressed(page):
    return page.evaluate("""() => Array.from(document.querySelectorAll('#checkInner .qopt')).filter(b => b.getAttribute('aria-pressed') === 'true').map(b => b.dataset.opt)""")


def next_btn(page):
    page.click("#checkNext")
    page.wait_for_timeout(150)


def bubbles(page):
    return page.locator("#thread .msg--ai .bubble").all_inner_texts()


def type_send(page, text):
    page.fill("#inp", text)
    page.press("#inp", "Enter")


def wait_idle(page, extra=250):
    page.wait_for_function(IDLE, timeout=30000)
    page.wait_for_timeout(extra)


def pick_chip(page, text):
    c = page.locator("#chips .chip", has_text=text).first
    c.wait_for(state="visible", timeout=20000)
    page.wait_for_function(IDLE, timeout=30000)
    page.wait_for_timeout(150)
    c.click()


def overflow(page):
    return page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")


# ---------------------------------------------------------------------------
# B. KO 흐름
# ---------------------------------------------------------------------------
def part_b_launcher(browser, base, shot_dir):
    print("\n== B-1. 런처 (데스크톱 1280 · 모바일 390) ==")
    ctx, page, errs = open_page(browser, base, "ko", {"width": 1280, "height": 900})
    check(page.evaluate(VIEW) == "launcher", "데스크톱 첫 화면: data-view=launcher")
    check(page.locator("#homeGrid .launcher-card").count() == 3, "런처 카드 3개 표시 (기본 모두 ON)")
    check(card_names(page) == ["사전문진", "수액상담", "비만·체중 문의"], f"런처 카드 이름 순서 {card_names(page)}")
    check("🩺" in page.locator('.launcher-card[data-mode="preexam"] .launcher-card__ico').inner_text(), "카드1 아이콘 🩺")
    check("💧" in page.locator('.launcher-card[data-mode="iv"] .launcher-card__ico').inner_text(), "카드2 아이콘 💧")
    check("⚖" in page.locator('.launcher-card[data-mode="obesity"] .launcher-card__ico').inner_text(), "카드3 아이콘 ⚖")
    check(page.locator("#homeHi").inner_text() == "어떤 상담이 필요하신가요?", "안내 문구 homeHi")
    check(page.locator("#homeSub").inner_text() == "원하시는 항목을 선택해 주세요.", "안내 문구 homeSub")
    check(page.locator("#composer").is_hidden() and page.locator(".rail").is_hidden() and page.locator("#chat").is_hidden(),
          "런처에서 채팅·입력창·단계 레일 숨김")
    check(page.locator("#modeBar").is_hidden(), "런처에서 모드 바 숨김")
    check(page.locator("#openPackages").is_visible(), "우측 상단 '맞춤 수액 프로그램' 버튼 유지")
    check(page.locator("#langToggle button").count() == 4, "언어 전환 KO/EN/JA/ZH 유지")
    check(page.locator("#clinicLabel").inner_text().strip() != "", "병원명 라벨 유지")
    # 데스크톱 3열: 세 카드의 top y 동일, x 증가
    boxes = page.evaluate("""() => Array.from(document.querySelectorAll('#homeGrid .launcher-card')).map(c => { const r = c.getBoundingClientRect(); return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width)}; })""")
    check(len(boxes) == 3 and boxes[0]["y"] == boxes[1]["y"] == boxes[2]["y"] and boxes[0]["x"] < boxes[1]["x"] < boxes[2]["x"],
          f"데스크톱: 카드 3열 가로 배치 {boxes}")
    page.screenshot(path=str(shot_dir / "launcher-desktop.png"))
    check(overflow(page)["sw"] <= 1280, "데스크톱 가로 넘침 없음")
    check(errs == [], f"데스크톱 런처 콘솔/페이지 에러 0건 ({errs[:3]})")
    ctx.close()

    # 모바일 390
    ctx, page, errs = open_page(browser, base, "ko", {"width": 390, "height": 844})
    boxes = page.evaluate("""() => Array.from(document.querySelectorAll('#homeGrid .launcher-card')).map(c => { const r = c.getBoundingClientRect(); return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)}; })""")
    check(len(boxes) == 3 and boxes[0]["x"] == boxes[1]["x"] == boxes[2]["x"] and boxes[0]["y"] < boxes[1]["y"] < boxes[2]["y"],
          f"모바일 390px: 카드 1열 세로 스택 {boxes}")
    check(all(b["h"] >= 64 for b in boxes), f"모바일: 카드 터치 높이 충분 ({[b['h'] for b in boxes]})")
    ov = overflow(page)
    check(ov["sw"] <= ov["iw"], f"모바일 런처 가로 넘침 0 ({ov['sw']}/{ov['iw']})")
    page.screenshot(path=str(shot_dir / "launcher-mobile.png"))
    check(errs == [], f"모바일 런처 콘솔/페이지 에러 0건 ({errs[:3]})")
    ctx.close()


def part_b_preexam(browser, base, shot_dir, mobile=False):
    tag = "모바일 390" if mobile else "데스크톱"
    print(f"\n== B-2. 🩺 사전문진 전체 체크 ({tag}) ==")
    vp = {"width": 390, "height": 844} if mobile else {"width": 1280, "height": 900}
    sfx = "-mobile" if mobile else ""
    ctx, page, errs = open_page(browser, base, "ko", vp)
    click_card(page, "preexam")
    check(page.evaluate(VIEW) == "check", f"{tag}: 사전문진 카드 → check 뷰")
    check(page.locator("#modeBar").is_visible() and page.locator("#homeBack").is_visible(),
          f"{tag}: 모드 상단 ← 처음 버튼 표시")
    check("←" in page.locator("#homeBack").inner_text() and "처음" in page.locator("#homeBack").inner_text(),
          f"{tag}: ← 처음 라벨")
    check(page.locator("#modeBarName").inner_text().strip().endswith("사전문진"), f"{tag}: 모드 바 이름 사전문진")
    check(page.locator("#modeBarStep").inner_text().strip() == "1 / 4", f"{tag}: 단계 표시 1 / 4")

    # Q1 — 다중 선택 칩 8개 + 자유 입력
    check(q_title(page) == "오늘 어디가 가장 불편하신가요?", f"{tag} Q1 질문 문구")
    opts1 = q_opts(page)
    for lab in ("귀·청력", "코·비염", "목·인후", "기침·감기", "어지럼·두통", "발열·몸살", "피로·컨디션", "기타"):
        check(lab in opts1, f"{tag} Q1 선택지 '{lab}'")
    check(page.locator("#checkFree").count() == 1, f"{tag} Q1 한 줄 직접 입력란 존재")
    check(page.locator("#checkNext").is_disabled(), f"{tag} Q1: 선택 전 '다음' 비활성")
    click_opt(page, "ear")
    click_opt(page, "dizzy")
    check(pressed(page) == ["ear", "dizzy"], f"{tag} Q1: 다중 선택(귀·청력 + 어지럼·두통) 유지")
    click_opt(page, "ear")
    check(pressed(page) == ["dizzy"], f"{tag} Q1: 선택 해제 토글")
    click_opt(page, "ear")
    page.fill("#checkFree", "오른쪽 귀가 먹먹해요")
    check(not page.locator("#checkNext").is_disabled(), f"{tag} Q1: 선택 후 '다음' 활성")
    if mobile and not (shot_dir / "preexam-q1-mobile.png").exists():
        page.screenshot(path=str(shot_dir / "preexam-q1-mobile.png"))
        ovq = overflow(page)
        check(ovq["sw"] <= ovq["iw"], f"{tag} Q1 가로 넘침 0 ({ovq['sw']}/{ovq['iw']})")
    next_btn(page)

    # Q2 — 단일 선택 4개
    check(q_title(page) == "언제부터 불편하셨나요?", f"{tag} Q2 질문 문구")
    opts2 = q_opts(page)
    check(opts2 == ["오늘", "2~3일", "4~7일", "1주일 이상"], f"{tag} Q2 선택지 {opts2}")
    check(page.locator("#checkNext").is_disabled(), f"{tag} Q2: 선택 전 비활성")
    click_opt(page, "today")
    click_opt(page, "d23")
    check(pressed(page) == ["d23"], f"{tag} Q2: 단일 선택(2~3일)만 유지")
    check(page.locator("#checkPrev").is_visible(), f"{tag} Q2: 이전 버튼 표시")
    next_btn(page)

    # Q3 — 다중 + '없음' 상호 배타
    check(q_title(page) == "발열·심한 통증·다침 같은 증상이 있으신가요?", f"{tag} Q3 질문 문구")
    opts3 = q_opts(page)
    check(opts3 == ["발열", "심한 통증", "다침·출혈", "어지러움", "없음"], f"{tag} Q3 선택지 {opts3}")
    click_opt(page, "none")
    check(pressed(page) == ["none"], f"{tag} Q3: '없음' 선택")
    click_opt(page, "fever")
    check(pressed(page) == ["fever"], f"{tag} Q3: 다른 항목 선택 시 '없음' 해제")
    click_opt(page, "injury")
    check(pressed(page) == ["fever", "injury"], f"{tag} Q3: 발열 + 다침·출혈 다중 선택")
    click_opt(page, "none")
    click_opt(page, "fever")
    click_opt(page, "injury")
    check(pressed(page) == ["fever", "injury"], f"{tag} Q3: '없음' 거친 뒤 다시 선택")
    next_btn(page)

    # Q4 — 다중 + 간단 메모
    check(q_title(page) == "복용약·알레르기·특이사항이 있으신가요?", f"{tag} Q4 질문 문구")
    opts4 = q_opts(page)
    check(opts4 == ["복용 중인 약 있음", "약 알레르기 있음", "임신·수유 가능성", "특이사항 없음"], f"{tag} Q4 선택지 {opts4}")
    click_opt(page, "meds")
    page.fill("#checkFree", "혈압약 아침 복용 중")
    check(page.locator("#checkNext").inner_text().strip() == "결과 보기", f"{tag} Q4: 마지막 단계 버튼 '결과 보기'")
    next_btn(page)

    # 결과
    check(page.evaluate(VIEW) == "checkResult", f"{tag}: 결과 → checkResult 뷰")
    res = page.locator("#checkInner .check-sum").inner_text()
    check("사전문진 접수 요약" in res, f"{tag} 결과: 제목 '사전문진 접수 요약'")
    check("귀·청력" in res and "어지럼·두통" in res and "2~3일" in res and "발열" in res and "다침·출혈" in res
          and "복용 중인 약 있음" in res,
          f"{tag} 결과: 선택 내용 정리(부위·기간·주의·복용약)")
    check("오른쪽 귀가 먹먹해요" in res and "혈압약 아침 복용 중" in res, f"{tag} 결과: 직접 입력·메모 반영")
    check("불편한 부위·증상" in res and "시작 시점" in res and "주의 표시" in res and "복용약·알레르기·특이사항" in res,
          f"{tag} 결과: 행 라벨 4개")
    bn = page.locator('#checkInner [data-check-warn="1"]')
    check(bn.count() == 1 and bn.is_visible(), f"{tag} 결과: 상단 주의 강조 배너 표시")
    btxt = bn.inner_text()
    check("진찰 시 꼭 알려 주세요" in btxt and "주의 표시가 있는 항목이 있어요" in btxt and "발열 · 다침·출혈" in btxt,
          f"{tag} 결과: 배너 문구 + 선택 항목(발열 · 다침·출혈)")
    check(page.locator("#checkNextPatient").is_visible() and page.locator("#checkHome").is_visible()
          and page.locator("#checkPrint").is_visible() and page.locator("#checkCopy").is_visible(),
          f"{tag} 결과: 다음 환자 · 80mm 접수표 인쇄 · 요약 복사 · 처음으로 버튼")

    # 요약 복사 텍스트
    page.click("#checkCopy")
    page.wait_for_selector("#summaryModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(150)
    stxt = page.locator("#sumText").input_value()
    check(stxt.startswith("[사전문진 접수 요약]"), f"{tag} 복사 텍스트: 머리말")
    check("불편한 부위·증상: 귀·청력 · 어지럼·두통 (직접 입력: 오른쪽 귀가 먹먹해요)" in stxt,
          f"{tag} 복사 텍스트: 불편 부위 + 직접 입력")
    check("시작 시점: 2~3일" in stxt, f"{tag} 복사 텍스트: 시작 시점")
    check("주의 표시: 발열 · 다침·출혈" in stxt, f"{tag} 복사 텍스트: 주의 표시")
    check("복용약·알레르기·특이사항: 복용 중인 약 있음 (직접 입력: 혈압약 아침 복용 중)" in stxt,
          f"{tag} 복사 텍스트: 복용약 + 메모")
    check("진찰 시 꼭 알려 주세요: 발열 · 다침·출혈" in stxt, f"{tag} 복사 텍스트: 주의 배너 줄")
    check("※ 진단이 아닌" in stxt, f"{tag} 복사 텍스트: 하단 안내")
    page.click("#sumDone")
    page.wait_for_timeout(120)

    # 80mm 접수표
    page.evaluate("() => { window.__printed = false; window.print = () => { window.__printed = true; }; }")
    page.click("#checkPrint")
    page.wait_for_timeout(200)
    rc = page.locator("#receiptOut").inner_text()
    check(page.evaluate("() => window.__printed === true"), f"{tag} 접수표: window.print 호출")
    check("사전문진 접수 요약" in rc and "귀·청력" in rc and "발열 · 다침·출혈" in rc and "진찰 시 꼭 알려 주세요" in rc,
          f"{tag} 접수표(#receiptOut): 제목·내용·주의 경고")
    check("수메디 클리닉 (샘플)" in rc and "※ 원장님 진찰 후" in rc, f"{tag} 접수표: 병원명·하단 문구")

    if not mobile:
        page.screenshot(path=str(shot_dir / "preexam-result.png"))
    else:
        page.screenshot(path=str(shot_dir / "preexam-result-mobile.png"))
        ov = overflow(page)
        check(ov["sw"] <= ov["iw"], f"{tag} 결과 가로 넘침 0 ({ov['sw']}/{ov['iw']})")
        bb = page.evaluate("""() => { const b = document.querySelector('#checkInner [data-check-warn]').getBoundingClientRect(); return {l: b.left, r: b.right, w: window.innerWidth}; }""")
        check(bb["l"] >= 0 and bb["r"] <= bb["w"], f"{tag} 결과: 주의 배너 화면 안 ({bb})")

    # 처음으로 → 런처 (입력 초기화)
    page.click("#checkHome")
    page.wait_for_timeout(150)
    check(page.evaluate(VIEW) == "launcher" and page.locator("#checkView").is_hidden(), f"{tag}: '처음으로' → 런처 복귀")
    click_card(page, "preexam")
    check(q_title(page) == "오늘 어디가 가장 불편하신가요?" and pressed(page) == [] and page.locator("#checkFree").input_value() == "",
          f"{tag}: '처음으로' 후 입력 초기화")
    check(page.locator("#modeBarStep").inner_text().strip() == "1 / 4", f"{tag}: 단계 1로 초기화")
    page.click("#homeBack")
    page.wait_for_timeout(120)
    check(page.evaluate(VIEW) == "launcher", f"{tag}: 모드 상단 '← 처음' → 런처 복귀")
    check(errs == [], f"{tag} 사전문진 콘솔/페이지 에러 0건 ({errs[:3]})")
    ctx.close()


def part_b_obesity(browser, base, shot_dir):
    print("\n== B-3. ⚖️ 비만·체중 문의 전체 체크 (데스크톱) ==")
    ctx, page, errs = open_page(browser, base, "ko", {"width": 1280, "height": 900})
    click_card(page, "obesity")
    check(page.evaluate(VIEW) == "check" and page.locator("#modeBarName").inner_text().strip().endswith("비만·체중 문의"),
          "비만 카드 → check 뷰 · 모드 바 이름")
    check(q_title(page) == "어떤 부분이 가장 궁금하신가요?", "비만 Q1 질문")
    opts1 = q_opts(page)
    check(opts1 == ["체중 감량", "식욕·식습관 관리", "체형·라인 관리", "건강검진 수치 개선", "유지·요요 관리"], f"비만 Q1 선택지 {opts1}")
    click_opt(page, "loss")
    click_opt(page, "appetite")
    next_btn(page)
    check(q_title(page) == "이전에 체중 관리를 해 보신 경험이 있으신가요?", "비만 Q2 질문")
    opts2 = q_opts(page)
    check(opts2 == ["처음 문의해요", "식이·운동만 해봤어요", "병원 상담·진료 경험 있어요", "다른 관리 중이에요"], f"비만 Q2 선택지 {opts2}")
    click_opt(page, "diet")
    next_btn(page)
    check(q_title(page) == "건강 상태나 복용 중인 약이 있으신가요?", "비만 Q3 질문")
    opts3 = q_opts(page)
    check(opts3 == ["고혈압·당뇨 등 기저질환", "갑상선·심혈관 질환", "복용 중인 약 있음", "임신·수유 가능성", "특이사항 없음"], f"비만 Q3 선택지 {opts3}")
    click_opt(page, "none")
    check(pressed(page) == ["none"], "비만 Q3: '특이사항 없음' 선택")
    click_opt(page, "chronic")
    click_opt(page, "pregnant")
    check(pressed(page) == ["chronic", "pregnant"], "비만 Q3: 기저질환 + 임신·수유 가능성 다중 선택")
    next_btn(page)
    check(q_title(page) == "원하시는 상담 방식은 무엇인가요?", "비만 Q4 질문")
    opts4 = q_opts(page)
    check(opts4 == ["원장님 진료 시 함께 상담", "식습관·생활 위주 안내", "관리 프로그램·비용 안내 희망"], f"비만 Q4 선택지 {opts4}")
    click_opt(page, "doctor")
    check(page.locator("#checkNext").inner_text().strip() == "결과 보기", "비만 Q4: '결과 보기' 버튼")
    next_btn(page)

    check(page.evaluate(VIEW) == "checkResult", "비만 결과 → checkResult 뷰")
    res = page.locator("#checkInner .check-sum").inner_text()
    check("비만·체중 문의 요약" in res, "비만 결과: 제목 '비만·체중 문의 요약'")
    check("체중 감량" in res and "식욕·식습관 관리" in res and "식이·운동만 해봤어요" in res
          and "고혈압·당뇨 등 기저질환" in res and "임신·수유 가능성" in res and "원장님 진료 시 함께 상담" in res,
          "비만 결과: 선택 내용 정리")
    check("관심 목표" in res and "이전 관리 경험" in res and "건강 상태·복용약" in res and "원하는 상담 방식" in res,
          "비만 결과: 행 라벨 4개")
    bn = page.locator('#checkInner [data-check-warn="1"]')
    check(bn.count() == 1 and bn.is_visible(), "비만 결과: 주의 배너 표시")
    btxt = bn.inner_text()
    check("원장님 확인이 필요한 항목" in btxt and "고혈압·당뇨 등 기저질환 · 임신·수유 가능성" in btxt,
          f"비만 결과: 배너 문구 + 선택 항목 ({btxt[:60]})")
    check(page.locator("#checkNextPatient").is_visible() and page.locator("#checkPrint").is_visible()
          and page.locator("#checkCopy").is_visible() and page.locator("#checkHome").is_visible(),
          "비만 결과: 버튼 4종")

    page.click("#checkCopy")
    page.wait_for_selector("#summaryModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(150)
    stxt = page.locator("#sumText").input_value()
    check(stxt.startswith("[비만·체중 문의 요약]"), "비만 복사 텍스트: 머리말")
    check("관심 목표: 체중 감량 · 식욕·식습관 관리" in stxt, "비만 복사 텍스트: 관심 목표")
    check("이전 관리 경험: 식이·운동만 해봤어요" in stxt, "비만 복사 텍스트: 이전 경험")
    check("건강 상태·복용약: 고혈압·당뇨 등 기저질환 · 임신·수유 가능성" in stxt, "비만 복사 텍스트: 건강 상태")
    check("원하는 상담 방식: 원장님 진료 시 함께 상담" in stxt, "비만 복사 텍스트: 상담 방식")
    check("원장님 확인이 필요한 항목: 고혈압·당뇨 등 기저질환 · 임신·수유 가능성" in stxt, "비만 복사 텍스트: 주의 배너 줄")
    check("※ 진단이 아닌" in stxt, "비만 복사 텍스트: 하단 안내")
    page.click("#sumDone")
    page.wait_for_timeout(120)

    page.evaluate("() => { window.__printed = false; window.print = () => { window.__printed = true; }; }")
    page.click("#checkPrint")
    page.wait_for_timeout(200)
    rc = page.locator("#receiptOut").inner_text()
    check("비만·체중 문의 요약" in rc and "고혈압·당뇨 등 기저질환" in rc and "원장님 확인이 필요한 항목" in rc,
          "비만 접수표(#receiptOut): 제목·내용·주의 경고")

    page.screenshot(path=str(shot_dir / "obesity-result.png"))

    # 다음 환자 → 런처 (초기화)
    page.click("#checkNextPatient")
    page.wait_for_timeout(150)
    check(page.evaluate(VIEW) == "launcher" and page.locator("#checkView").is_hidden(), "'다음 환자' → 런처 복귀")
    click_card(page, "obesity")
    check(pressed(page) == [] and q_title(page) == "어떤 부분이 가장 궁금하신가요?", "'다음 환자' 후 비만 문의 입력 초기화")
    page.click("#homeBack")
    page.wait_for_timeout(120)
    check(errs == [], f"비만 문의 콘솔/페이지 에러 0건 ({errs[:3]})")
    ctx.close()


def part_b_iv(browser, base, shot_dir):
    print("\n== B-4. 💧 수액상담 → v26 회귀 + 런처 복귀 ==")
    ctx, page, errs = open_page(browser, base, "ko", {"width": 1280, "height": 900})
    # 런처의 우측 상단 '맞춤 수액 프로그램'에서 패키지를 골라 둔 뒤 수액상담으로 이어가면 선택 유지
    page.click("#openPackages")
    page.wait_for_selector("#packagesModal:not([hidden]) #pkgGrid .pkg-card", state="visible", timeout=5000)
    pkg_name = page.locator("#pkgGrid .pkg-card .pkg-card__t").first.inner_text().strip()
    page.locator("#pkgGrid .pkg-card").first.click()
    page.wait_for_timeout(150)
    page.click("#pkgDone")
    page.wait_for_timeout(150)
    check(page.locator("#packagesModal").is_hidden(), "런처에서 맞춤 수액 프로그램 모달 열기·선택·닫기")
    click_card(page, "iv")
    check(page.evaluate(VIEW) == "chat", "수액상담 카드 → chat 뷰")
    page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
    page.wait_for_function(IDLE, timeout=20000)
    page.wait_for_timeout(250)
    page.click("#openPackages")
    page.wait_for_selector("#packagesModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(150)
    check(page.locator("#pkgGrid .pkg-card[aria-checked='true']").count() == 1
          and pkg_name in page.locator("#pkgBar .pkg-bar__pick").inner_text(),
          f"런처에서 고른 패키지가 수액상담 대화로 유지 ({pkg_name})")
    page.click("#pkgClose")
    page.wait_for_timeout(150)
    bs0 = bubbles(page)
    check("안녕하세요 :) 오늘 컨디션을 함께 살펴볼게요." in bs0[0] and "어떤 이야기든 편하게 해 주시면 돼요." in bs0[1],
          "수액상담 진입: v26 채팅 1단계 인사 그대로")
    check(page.locator("#modeBarName").inner_text().strip().endswith("수액상담"), "채팅 모드 바: 수액상담")
    check(page.locator("#homeBack").is_visible(), "채팅 상단 ← 처음 버튼")

    # v26 사용자 시나리오 회귀
    type_send(page, "친구랑 싸워서 귀가 이상해요")
    page.wait_for_timeout(2600)
    wait_idle(page)
    last = bubbles(page)[-1]
    msg = bubbles(page)[-2]
    full = "\n".join(bubbles(page))
    check("「친구랑 싸워서 귀가 이상해요」라고 하셨군요" in msg, "v26 회귀: 사용자 말 되받아치기")
    check("수액보다 먼저 원장님 진찰이 필요해요" in msg and "응급실·외상 진료" in msg,
          "v26 회귀: 외상·응급 → 원장님 진찰 먼저")
    check("충격·외상" in msg and "귀 증상" in msg, "v26 회귀: 싸움+귀 증상 문맥")
    check("딱 짚어" not in full, "v26 회귀: 옛 고정 멘트 0건")
    check("언제부터 그러셨는지" in last, "v26 회귀 Step2: 진찰 우선 기간 질문")
    type_send(page, "일주일 넘었어요")
    page.wait_for_timeout(2600)
    wait_idle(page)
    last = bubbles(page)[-1]
    prev = bubbles(page)[-2]
    check("「일주일 넘었어요」라고 하셨군요" in prev and "오래될수록 원인 확인이 먼저예요" in prev,
          "v26 회귀 Step2: 기간 답변")
    check("요즘 생활은 어떠세요? 진찰 전에" in last, "v26 회귀 Step3: 진찰 전 생활 질문")
    pick_chip(page, "딱히 없어요")
    page.wait_for_timeout(1600)
    wait_idle(page)
    pick_chip(page, "해당 사항 없음")
    page.wait_for_selector("#bundleBtn:not([hidden])", timeout=10000)
    wait_idle(page, 150)
    page.click("#bundleBtn")
    page.wait_for_selector("#resultView:not([hidden])", timeout=45000)
    page.wait_for_timeout(700)
    check(page.evaluate(VIEW) == "result", "v26 회귀: 결과 뷰(result)")
    page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
    page.click("#consentClose")
    page.wait_for_timeout(200)
    res = page.locator("#resultInner").inner_text()
    bn = page.locator("#resultInner .triage-banner")
    check(bn.count() == 1 and bn.get_attribute("data-triage") == "urgent", "v26 회귀 결과: urgent 진찰 우선 배너")
    check(page.locator("#resultInner .badge-1").inner_text().strip() == "진찰 후 참고 코스", "v26 회귀 결과: 배지 '진찰 후 참고 코스'")
    check("외상·충격" in res and "귀 증상" in res and "일주일 넘었어요" in res, "v26 회귀 결과: 주 증상·기간 반영")
    # 결과에서도 ← 처음 → 런처
    check(page.locator("#homeBack").is_visible(), "결과 화면에서도 ← 처음 표시")
    page.screenshot(path=str(shot_dir / "iv-v26-regression-result.png"))
    page.click("#homeBack")
    page.wait_for_timeout(200)
    check(page.evaluate(VIEW) == "launcher" and page.locator("#resultView").is_hidden() and page.locator("#thread").inner_html() == "",
          "결과에서 '← 처음' → 런처 복귀 + 대화 초기화")

    # 수액상담 재진입 → 대화 시작 상태 확인 후 '다음 환자' → 런처
    click_card(page, "iv")
    page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
    page.wait_for_function(IDLE, timeout=20000)
    type_send(page, "어제 술 많이 마셨어요")
    page.wait_for_timeout(1200)
    wait_idle(page)
    check(len(bubbles(page)) > 4, "수액상담 재진입: 새 대화 진행")
    page.click("#resetTop")
    page.wait_for_timeout(200)
    check(page.evaluate(VIEW) == "launcher" and page.locator("#thread").inner_html() == "" and page.locator("#composer").is_hidden(),
          "'다음 환자'(#resetTop) → 입력 초기화 후 런처 복귀")
    click_card(page, "iv")
    page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
    page.wait_for_function(IDLE, timeout=20000)
    bs1 = bubbles(page)
    check(bs1[0] == "안녕하세요 :) 오늘 컨디션을 함께 살펴볼게요." and len(bs1) == 4, "다음 환자 후 수액상담 재진입 시 1단계부터 새로 시작")
    check(errs == [], f"수액상담 콘솔/페이지 에러 0건 ({errs[:3]})")
    ctx.close()


# ---------------------------------------------------------------------------
# C. EN · JA · ZH
# ---------------------------------------------------------------------------
def part_c_langs(browser, base, shot_dir):
    print("\n== C. EN · JA · ZH ==")
    exp = {
        "en": {
            "hi": "What can we help you with today?", "cards": ["Pre-Exam Intake", "IV Consultation", "Weight & Body Inquiry"],
            "preQ1": "Where do you feel most uncomfortable today?", "preQ2": "How long have you felt this way?",
            "obQ1": "What would you like help with?", "obQ2": "Have you tried weight management before?",
            "htmlLang": "en",
        },
        "ja": {
            "hi": "どのようなご相談をご希望ですか？", "cards": ["事前問診", "点滴相談", "体重・ボディ相談"],
            "preQ1": "今日はどこが一番つらいですか？", "preQ2": "いつからつらいですか？",
            "obQ1": "どのようなことが一番気になりますか？", "obQ2": "これまで体重管理をされた経験はありますか？",
            "htmlLang": "ja",
        },
        "zh": {
            "hi": "您今天想咨询哪一项？", "cards": ["预诊登记", "输液咨询", "体重·体形咨询"],
            "preQ1": "今天哪里最不舒服？", "preQ2": "什么时候开始不舒服的？",
            "obQ1": "您最关心哪方面？", "obQ2": "之前有过体重管理经历吗？",
            "htmlLang": "zh-CN",
        },
    }
    for lang in ("en", "ja", "zh"):
        e = exp[lang]
        print(f"-- {lang.upper()} --")
        ctx, page, errs = open_page(browser, base, lang)
        check(page.locator("#homeHi").inner_text().strip() == e["hi"], f"{lang.upper()} 런처 안내 문구")
        check(card_names(page) == e["cards"], f"{lang.upper()} 런처 카드 이름 {card_names(page)}")
        check(page.evaluate("() => document.documentElement.lang") == e["htmlLang"], f"{lang.upper()} html lang={e['htmlLang']}")
        ovl = overflow(page)
        check(ovl["sw"] <= ovl["iw"], f"{lang.upper()} 런처 가로 넘침 0 ({ovl['sw']}/{ovl['iw']})")
        clip = page.evaluate("""() => Array.from(document.querySelectorAll('#homeGrid .launcher-card__t, #homeGrid .launcher-card__d')).filter(el => el.scrollWidth > el.clientWidth + 1).length""")
        check(clip == 0, f"{lang.upper()} 런처 카드 문구 카드 밖으로 넘침 0")
        page.screenshot(path=str(shot_dir / f"launcher-{lang}.png"))

        click_card(page, "preexam")
        check(q_title(page) == e["preQ1"], f"{lang.upper()} 사전문진 Q1 문구")
        check(len(q_opts(page)) == 8 and page.locator("#checkFree").count() == 1, f"{lang.upper()} 사전문진 Q1 선택지 8개 + 자유 입력")
        click_opt(page, "ear")
        next_btn(page)
        check(q_title(page) == e["preQ2"], f"{lang.upper()} 사전문진 Q2 전환")
        page.screenshot(path=str(shot_dir / f"preexam-q2-{lang}.png"))
        page.click("#homeBack")
        page.wait_for_timeout(120)
        check(page.evaluate(VIEW) == "launcher", f"{lang.upper()} 사전문진 ← 처음 → 런처 복귀")

        click_card(page, "obesity")
        check(q_title(page) == e["obQ1"], f"{lang.upper()} 비만 문의 Q1 문구")
        check(len(q_opts(page)) == 5, f"{lang.upper()} 비만 문의 Q1 선택지 5개")
        click_opt(page, "loss")
        next_btn(page)
        check(q_title(page) == e["obQ2"], f"{lang.upper()} 비만 문의 Q2 전환")
        page.screenshot(path=str(shot_dir / f"obesity-q2-{lang}.png"))
        page.click("#homeBack")
        page.wait_for_timeout(120)
        check(page.evaluate(VIEW) == "launcher", f"{lang.upper()} 비만 문의 ← 처음 → 런처 복귀")

        click_card(page, "iv")
        page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
        page.wait_for_function(IDLE, timeout=20000)
        first = bubbles(page)[0]
        check(page.evaluate(VIEW) == "chat" and ("Hello" in first or "こんにちは" in first or "您好" in first or "你好" in first),
              f"{lang.upper()} 수액상담 진입: {lang.upper()} 채팅 인사 ({first[:24]})")
        check(errs == [], f"{lang.upper()}: 콘솔/페이지 에러 0건 ({errs[:3]})")
        ctx.close()

    # EN 사전문진 전체 → 결과·배너·복사 텍스트
    print("-- EN full preexam result --")
    ctx, page, errs = open_page(browser, base, "en")
    click_card(page, "preexam")
    click_opt(page, "ear")
    click_opt(page, "dizzy")
    page.fill("#checkFree", "Right ear feels muffled")
    next_btn(page)
    click_opt(page, "d23")
    next_btn(page)
    click_opt(page, "fever")
    next_btn(page)
    click_opt(page, "meds")
    next_btn(page)
    check(page.evaluate(VIEW) == "checkResult", "EN 사전문진: checkResult 도달")
    res = page.locator("#checkInner .check-sum").inner_text()
    check("Pre-Exam Intake Summary" in res and "Ear · hearing" in res and "Dizziness · headache" in res
          and "2–3 days" in res and "Fever" in res and "Taking medication" in res
          and "Right ear feels muffled" in res,
          "EN 사전문진 결과: 영어 요약 정리")
    bn = page.locator('#checkInner [data-check-warn="1"]')
    check(bn.count() == 1 and "Please tell the doctor first" in bn.inner_text() and "Fever" in bn.inner_text(),
          "EN 사전문진 결과: 영어 주의 배너")
    page.click("#checkCopy")
    page.wait_for_selector("#summaryModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(120)
    stxt = page.locator("#sumText").input_value()
    check(stxt.startswith("[Pre-Exam Intake Summary]") and "Area · symptom: Ear · hearing · Dizziness · headache (Entered: Right ear feels muffled)" in stxt
          and "Attention signs: Fever" in stxt,
          f"EN 복사 텍스트 ({stxt.splitlines()[1] if len(stxt.splitlines()) > 1 else stxt})")
    page.click("#sumDone")
    page.screenshot(path=str(shot_dir / "preexam-result-en.png"))
    check(errs == [], f"EN full: 콘솔/페이지 에러 0건 ({errs[:3]})")
    ctx.close()


# ---------------------------------------------------------------------------
# D. admin.html 토글 + 모의 Apps Script + 환자 화면 반영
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
                                 "updatedAt": "2026-12-27 04:00:00" if c else "", "version": c["version"] if c else 0})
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
                             "updatedAt": "2026-12-27 04:00:00", "version": c["version"] if c else 0})
            return
        if action == "getStats":
            self._ok(route, {"ok": True, "stats": {"clinic": clinic, "days": 30, "total": 0, "flagsCount": 0,
                                                   "bySymptom": [], "byCourse": [], "byPackage": [], "byLang": [],
                                                   "byFlag": [], "rangeFrom": "", "rangeTo": "",
                                                   "generatedAt": "2026-12-27 04:00:00", "api": "v25"}})
            return
        if action == "saveConfig":
            data = body.get("data")
            c = self.clinics.setdefault(clinic, {"name": clinic, "data": None, "version": 0})
            c["data"] = data
            c["name"] = (data or {}).get("clinic", clinic)
            c["version"] += 1
            self._ok(route, {"ok": True, "clinic": clinic, "version": c["version"], "updatedAt": "2026-12-27 04:05:00"})
            return
        if action == "photoProxyStatus":
            self._ok(route, {"ok": True, "configured": False, "url": ""})
            return
        if action in ("accountStatus",):
            self._ok(route, {"ok": True, "ready": clinic in self.clinics, "active": False, "username": "clinic_" + clinic,
                             "custom": False})
            return
        self._ok(route, {"ok": False, "error": "UNKNOWN_ACTION"})


def part_d_admin(browser):
    print("\n== D. admin.html 첫 화면 선택지 ON/OFF + 환자 화면 반영 ==")
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="ivc-v27-admin-"))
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
    page.on("dialog", lambda d: d.accept())
    page.goto(base + "/admin.html")
    page.wait_for_selector("#loginView", state="visible")
    page.fill("#loginId", "soomedicare")
    page.fill("#loginPassword", "owner-pw")
    page.click("#loginBtn")
    page.wait_for_selector("#editorView", state="visible")
    page.wait_for_timeout(600)

    check(page.locator("#homeModesField").is_visible(), "admin: 병원 설정 탭에 첫 화면 선택지 영역 표시")
    check(page.locator("#cfgHomePreexam").is_checked() and page.locator("#cfgHomeIv").is_checked()
          and page.locator("#cfgHomeObesity").is_checked(), "admin: 첫 화면 선택지 기본값 모두 ON")
    page.locator("#homeModesField").scroll_into_view_if_needed()
    page.wait_for_timeout(200)
    page.screenshot(path=str(OUT / "admin-homemodes.png"))

    # 비만 OFF → 원격 저장
    page.uncheck("#cfgHomeObesity")
    page.wait_for_timeout(100)
    page.click("#cfgSaveRemote")
    page.wait_for_function("() => /원격 저장 완료/.test(document.querySelector('#saveStatus').textContent)", timeout=10000)
    page.wait_for_timeout(200)
    saved = mock.clinics["default"]["data"]
    check(isinstance(saved, dict) and saved.get("homeModes") == {"preexam": True, "iv": True, "obesity": False},
          f"admin: 원격 저장 payload homeModes = {saved.get('homeModes') if isinstance(saved, dict) else saved}")
    check(len(json.dumps(saved, ensure_ascii=False)) < 49000, "admin: 저장 용량 49,000자 이하")
    check("homeModes" in json.dumps(saved), "admin: saveConfig data JSON 에 homeModes 포함")

    # 새로고침 후 재로그인 → 원격에서 homeModes 로드 반영
    page.reload()
    page.wait_for_selector("#loginView", state="visible")
    page.fill("#loginId", "soomedicare")
    page.fill("#loginPassword", "owner-pw")
    page.click("#loginBtn")
    page.wait_for_selector("#editorView", state="visible")
    page.wait_for_timeout(700)
    check(page.locator("#cfgHomePreexam").is_checked() and page.locator("#cfgHomeIv").is_checked()
          and not page.locator("#cfgHomeObesity").is_checked(),
          "admin: 재로그인 후 원격 homeModes(비만 OFF) 체크박스 반영")

    # 모두 끄기 방어 — 최소 1개 유지
    page.uncheck("#cfgHomePreexam")
    page.wait_for_timeout(80)
    page.locator("#cfgHomeIv").click()   # 마지막 1개를 끄려 함
    page.wait_for_timeout(120)
    check(page.locator("#cfgHomeIv").is_checked(), "admin: 마지막 남은 선택지 OFF 시도 → 켜짐 유지(최소 1개 방어)")
    check("최소 1개" in page.locator("#toast").inner_text() or page.locator("#toast").is_visible(),
          "admin: 최소 1개 안내 토스트 표시")
    page.click("#cfgSaveRemote")
    page.wait_for_function("() => /원격 저장 완료/.test(document.querySelector('#saveStatus').textContent)", timeout=10000)
    page.wait_for_timeout(200)
    saved2 = mock.clinics["default"]["data"]
    check(saved2.get("homeModes") == {"preexam": False, "iv": True, "obesity": False},
          f"admin: 두 번째 저장 homeModes(수액상담만 ON) = {saved2.get('homeModes')}")
    check(errs == [], f"admin: 콘솔/페이지 에러 0건 ({errs[:3]})")

    # ---- 같은 브라우저 저장소로 환자 화면 확인 (admin persistLocal → ivc.data) ----
    p2 = ctx.new_page()
    p2.goto(base + "/index.html")
    p2.wait_for_selector("#homeGrid .launcher-card", state="visible", timeout=15000)
    p2.wait_for_timeout(300)
    names = card_names(p2)
    check(names == ["수액상담"] and p2.locator("#homeGrid").get_attribute("data-count") == "1",
          f"환자 화면: admin 에서 끈 카드 제외하고 남은 1개만 ({names})")
    g1 = p2.evaluate("""() => { const g = document.querySelector('#homeGrid'); const c = g.querySelector('.launcher-card').getBoundingClientRect(); const gr = g.getBoundingClientRect(); return {gw: gr.width, cw: c.width, cl: c.left - gr.left, cr: gr.right - c.right}; }""")
    check(abs(g1["cl"] - g1["cr"]) < 3 and g1["cw"] <= 370, f"환자 화면: 카드 1개 가운데 정렬 ({g1})")
    p2.screenshot(path=str(OUT / "launcher-single-card.png"))

    # 2개 ON (사전문진·수액상담) → 2열 가운데 정렬
    p2.evaluate("""() => { const raw = JSON.parse(localStorage.getItem('ivc.data')); raw.homeModes = { preexam: true, iv: true, obesity: false }; localStorage.setItem('ivc.data', JSON.stringify(raw)); }""")
    p2.reload()
    p2.wait_for_selector("#homeGrid .launcher-card", state="visible", timeout=15000)
    p2.wait_for_timeout(300)
    names2 = card_names(p2)
    g2 = p2.evaluate("""() => { const g = document.querySelector('#homeGrid'); const cs = Array.from(g.querySelectorAll('.launcher-card')).map(c => c.getBoundingClientRect()); return {count: g.dataset.count, cols: getComputedStyle(g).gridTemplateColumns.split(' ').length, sameRow: Math.round(cs[0].top) === Math.round(cs[1].top), left: Math.round(cs[0].left), right: Math.round(window.innerWidth - cs[1].right)}; }""")
    check(names2 == ["사전문진", "수액상담"] and g2["count"] == "2", f"환자 화면: 비만 OFF → 2개 카드 ({names2})")
    check(g2["cols"] == 2 and g2["sameRow"] and abs(g2["left"] - g2["right"]) < 90,
          f"환자 화면: 2개 카드 2열 가운데 정렬 ({g2})")
    p2.screenshot(path=str(OUT / "launcher-two-cards.png"))
    check(p2.evaluate(VIEW) == "launcher", "환자 화면: 2개 ON 상태에서도 런처")

    # 잘못된 설정(전부 false) → 최소 1개(수액상담) 방어
    p2.evaluate("""() => { const raw = JSON.parse(localStorage.getItem('ivc.data')); raw.homeModes = { preexam: false, iv: false, obesity: false }; localStorage.setItem('ivc.data', JSON.stringify(raw)); }""")
    p2.reload()
    p2.wait_for_selector("#homeGrid .launcher-card", state="visible", timeout=15000)
    p2.wait_for_timeout(250)
    check(card_names(p2) == ["수액상담"], f"환자 화면: 모두 OFF 설정도 최소 1개(수액상담) 표시 ({card_names(p2)})")

    # URL 파라미터 ?mode=iv / ?mode=preexam / ?clinic=default (새 저장소)
    c3 = browser.new_context(viewport={"width": 1280, "height": 900})
    p3 = c3.new_page()
    p3.goto(base + "/index.html?mode=iv")
    p3.wait_for_selector("#chips .chip", state="visible", timeout=20000)
    p3.wait_for_function(IDLE, timeout=20000)
    check(p3.evaluate(VIEW) == "chat", "URL ?mode=iv → 수액상담 채팅 바로 진입")
    p3.close()
    p4 = c3.new_page()
    p4.goto(base + "/index.html?mode=preexam")
    p4.wait_for_selector("#checkQ", state="visible", timeout=20000)
    check(p4.evaluate(VIEW) == "check" and q_title(p4) == "오늘 어디가 가장 불편하신가요?", "URL ?mode=preexam → 사전문진 바로 진입")
    p4.close()
    p5 = c3.new_page()
    p5.goto(base + "/index.html?c=default&lang=ko")
    p5.wait_for_selector("#homeGrid .launcher-card", state="visible", timeout=20000)
    check(p5.evaluate(VIEW) == "launcher" and p5.locator("#homeGrid .launcher-card").count() >= 1,
          "URL ?c=default&lang=ko → 런처 정상 (clinic·lang 파라미터 호환)")
    p5.close()
    c3.close()

    ctx.close()
    httpd.shutdown()


def main():
    part_a_static()
    httpd, base = serve(ROOT)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            part_a_i18n_keys(browser)
            part_b_launcher(browser, base, OUT)
            part_b_preexam(browser, base, OUT, mobile=False)
            part_b_preexam(browser, base, OUT, mobile=True)
            part_b_obesity(browser, base, OUT)
            part_b_iv(browser, base, OUT)
            part_c_langs(browser, base, OUT)
            part_d_admin(browser)
            browser.close()
    finally:
        httpd.shutdown()
    print()
    if failures:
        print(f"FAILED {len(failures)} 건:")
        for f in failures:
            print(" - " + f)
        sys.exit(1)
    print("ALL PASS · 스크린샷:", OUT)


if __name__ == "__main__":
    main()
