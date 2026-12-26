"""v26 검증 — 규칙 기반(무API·오프라인) 대화 흐름: 외상·응급 / 이비인후 국소 / 감정·무관 / 일상 피로.

A. 정적 점검 — sw.js iv-care-v26, 서버·설정 파일 무수정(config.js·Code.gs·server-v25·admin.html),
   외부 API 추가 없음(core.js fetch 0 · Gemini 호출 기존 1곳 유지), 금지 문구('딱 짚어' 0 · 처방 0)
B. KO 대화 흐름 (Chromium · 로컬 모드)
   - 사용자 실제 시나리오 "친구랑 싸워서 귀가 이상해요" → "일주일 넘었어요" (데스크톱 · 모바일 390px)
   - 외상·출혈 "어제 넘어져서 팔에서 피가 나요" / 응급 "숨이 차고 가슴이 아파요"
   - 이비인후 국소: "귀가 멍하고 이명이 들려요" · "목이 너무 부어서 침 삼키기 힘들어요" · "코가 꽉 막히고 두통이 있어요"
   - 감정·무관: "요즘 너무 우울하고 속상해요" · "그냥 심심해서 눌러봤어요" → 되묻기(같은 단계 유지, 칩 유지)
   - 회귀: 숙취 · 피곤+수면 부족 · 피부 탄력/건조 · "특별한 증상 없음" → 기존 코스 정상 추천
   - 결과 화면: 진찰 우선 배너·'진찰 후 참고 코스' 배지·접수표·요약 복사에 진찰 우선 반영
C. EN · JA · ZH — 외상·귀/목 분기 + 결과 화면 다국어 배너·배지·주 증상 태그
D. 모바일 390px — 배너 넘침 없음, 스크린샷 저장, 콘솔 에러 0

usage: LD_LIBRARY_PATH=/workspace/tools/syslibs:/workspace/libs/usr/lib/x86_64-linux-gnu \
       python3 tools/verify-v26.py [out_dir]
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

from playwright.sync_api import sync_playwright

SRC_ROOT = pathlib.Path(__file__).resolve().parents[1]
ROOT = pathlib.Path(tempfile.mkdtemp(prefix="ivc-v26-"))
for _f in SRC_ROOT.iterdir():
    if _f.is_file():
        shutil.copy2(_f, ROOT / _f.name)
(ROOT / "config.js").write_text("window.IVC_CONFIG = { syncUrl: '' };\n", encoding="utf-8")
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path("/workspace/work/verify-v26")
OUT.mkdir(parents=True, exist_ok=True)

IDLE = "() => { const i = document.querySelector('#inp'); return !!i && !i.disabled; }"
NEW_UI_KEYS = [
    "triageUrgent", "triageUrgentArea", "triageUrgentNow", "triageEnt", "triageEntGeneric", "triageEnt2",
    "triageMind", "triageMind2", "triageFallback", "triageFallback2",
    "q2Triage", "q3Triage", "durOkTriage", "durTriageToday", "durTriageDays", "durTriageWeek",
    "durTriageMonth", "durTriageUnknown", "patInMsgTriage", "patAckTriage", "patNoneTriage",
    "badgeTriageRef", "triageBannerK", "hvTriage",
]
NEW_TRIAGE_DATA = ["urgent", "ent", "area_trauma", "area_bleeding", "area_emergency", "area_ear", "area_nose",
                   "area_throat", "area_dizzy", "word_ear", "word_nose", "word_throat", "word_dizzy",
                   "say_ear", "say_nose", "say_throat", "say_dizzy"]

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


# ---------------------------------------------------------------------------
# A. 정적 점검
# ---------------------------------------------------------------------------
def part_a_static():
    print("== A. 정적 점검 ==")
    sw = (SRC_ROOT / "sw.js").read_text(encoding="utf-8")
    check("var CACHE = 'iv-care-v26';" in sw, "sw.js: CACHE = iv-care-v26")
    check("iv-care-v25" not in sw, "sw.js: iv-care-v25 문자열 없음")
    for name in ("config.js", "Code.gs", "admin.html", "server-v25/ClinicServerV25.gs"):
        try:
            head = subprocess.run(["git", "show", "HEAD:" + name], cwd=str(SRC_ROOT),
                                  capture_output=True, text=True, check=True).stdout
            now = (SRC_ROOT / name).read_text(encoding="utf-8")
            check(head == now, f"{name}: 변경 없음 (HEAD와 동일 — Apps Script 재배포 불필요)")
        except Exception as e:  # noqa: BLE001
            print(f"SKIP {name} 비교 불가: {e}")

    core = (SRC_ROOT / "core.js").read_text(encoding="utf-8")
    idx = (SRC_ROOT / "index.html").read_text(encoding="utf-8")
    i18n = (SRC_ROOT / "i18n.js").read_text(encoding="utf-8")
    check("fetch(" not in core and "XMLHttpRequest" not in core and "WebSocket" not in core,
          "core.js: 네트워크 호출(fetch/XHR/WebSocket) 0건 — 규칙 기반 100% 오프라인")
    check(idx.count("generativelanguage.googleapis.com") == 1 and "cfg.key" in idx,
          "index.html: 외부 API 는 기존 선택적 Gemini 1곳뿐 (새 API 호출 추가 없음)")
    check("TRIAGE_KW" in core and "classifyTriage" in core and "triage" in core,
          "core.js: v26 진찰 우선 분류 규칙 내장")
    for w in ("딱 짚어", "딱짚어"):
        check(w not in i18n and w not in core and w not in idx, f"화면 문구에 '{w}' 0건")
    check("처방" not in i18n and "처방" not in core, "i18n.js·core.js: '처방' 0건")
    check(idx.count("처방") == 1 and "진단·처방·효과 보장 표현은 쓰지 말고" in idx,
          "index.html: '처방' 은 기존 Gemini 금지어 지시 1곳뿐 (환자 노출 문구 0건)")
    check("triage-banner" in idx and "badgeTriageRef" in idx, "index.html: 진찰 우선 배너·배지 구현")
    check("isTriage()" in idx and "mergeTriage(" in idx, "index.html: 단계 이어가기(triage 상태) 연결")

    # 4개 국어 키 완전성 (i18n.js 를 브라우저에서 읽어 확인)
    return True


def part_a_i18n_keys(browser):
    print("== A-2. 4개 국어 사전 키 ==")
    page = browser.new_page()
    page.goto("about:blank")
    page.add_script_tag(path=str(ROOT / "i18n.js"))
    for lang in ("ko", "en", "ja", "zh"):
        missing = page.evaluate("""([lang, keys]) => keys.filter(k => !(k in window.IVI18N.UI[lang]) || !window.IVI18N.UI[lang][k])""",
                                [lang, NEW_UI_KEYS])
        check(missing == [], f"UI[{lang}]: v26 키 {len(NEW_UI_KEYS)}종 모두 존재 {missing if missing else ''}")
        miss_t = page.evaluate("""([lang, keys]) => keys.filter(k => !window.IVI18N.DATA[lang].triage || !window.IVI18N.DATA[lang].triage[k])""",
                               [lang, NEW_TRIAGE_DATA])
        check(miss_t == [], f"DATA[{lang}].triage: {len(NEW_TRIAGE_DATA)}종 모두 존재 {miss_t if miss_t else ''}")
        miss_n = page.evaluate("""(lang) => ['triageUrgent','triageEnt'].filter(k => !window.IVI18N.DATA[lang].note[k])""", lang)
        check(miss_n == [], f"DATA[{lang}].note: triageUrgent·triageEnt 존재 {miss_n if miss_n else ''}")
        # 기존 문장 틀의 {josa} 치환 확인 (KO)
        if lang == "ko":
            s = page.evaluate("""() => window.IVI18N.t('ko', 'durOk', { label: '일주일 넘었어요', say: 'x', josa: '라고' })""")
            check("「일주일 넘었어요」라고 하셨군요" in s, f"KO durOk: 받침 없는 라벨 → '라고' ({s})")
            s = page.evaluate("""() => window.IVI18N.t('ko', 'patAck', { label: '수면 부족', josa: '이라고' })""")
            check("「수면 부족」이라고 하셨군요" in s, f"KO patAck: 받침 있는 라벨 → '이라고' ({s})")
    page.close()


# ---------------------------------------------------------------------------
# 브라우저 도우미
# ---------------------------------------------------------------------------
def open_page(browser, base, lang="ko", viewport=None):
    ctx = browser.new_context(viewport=viewport or {"width": 1280, "height": 900})
    page = ctx.new_page()
    errs = []
    page.on("console", lambda m: errs.append("CONSOLE " + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)))
    page.goto(base + "/index.html?lang=" + lang)
    page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
    page.wait_for_function(IDLE, timeout=20000)
    page.wait_for_timeout(300)
    return ctx, page, errs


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


def finish_flow(page, picks):
    """picks: [기간, 생활, 안전] 등 칩 라벨 순서. 마지막 칩 클릭 후 번들 버튼으로 정리."""
    for label in picks:
        pick_chip(page, label)
    page.wait_for_selector("#bundleBtn:not([hidden])", timeout=15000)
    page.wait_for_function(IDLE, timeout=30000)
    page.wait_for_timeout(150)
    page.click("#bundleBtn")
    page.wait_for_selector("#resultView:not([hidden])", timeout=45000)
    page.wait_for_timeout(700)


def close_consent(page):
    page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
    page.click("#consentClose")
    page.wait_for_timeout(200)


def result_text(page):
    return page.locator("#resultInner").inner_text()


# ---------------------------------------------------------------------------
# B. KO 대화 흐름
# ---------------------------------------------------------------------------
def part_b_ko(browser, base, shot_dir, mobile=False):
    tag = "모바일 390" if mobile else "데스크톱"
    print(f"\n== B. KO 대화 흐름 ({tag}) ==")
    vp = {"width": 390, "height": 844} if mobile else {"width": 1280, "height": 900}
    ctx, page, errs = open_page(browser, base, "ko", vp)
    sfx = "-mobile" if mobile else ""

    # ---------- 1) 사용자 실제 시나리오 ----------
    type_send(page, "친구랑 싸워서 귀가 이상해요")
    page.wait_for_timeout(2600)
    wait_idle(page)
    last = bubbles(page)[-1]
    msg = bubbles(page)[-2]
    full = "\n".join(bubbles(page))
    check("「친구랑 싸워서 귀가 이상해요」라고 하셨군요" in msg, "시나리오1: 사용자 말 되받아치기")
    check("수액보다 먼저 원장님 진찰이 필요해요" in msg and "응급실·외상 진료" in msg,
          "시나리오1: 외상·응급 → 수액보다 원장님 진찰 먼저 (단호한 안내)")
    check("충격·외상" in msg and "귀 증상" in msg, "시나리오1: 싸움+귀 증상 문맥 반영")
    check("딱 짚어" not in full and "기본 컨디션을 차분히" not in full, "시나리오1: 동문서답 고정 멘트 0건")
    check("언제부터 그러셨는지" in last, "시나리오1 Step2: 진찰 우선에 맞는 기간 질문")
    page.screenshot(path=str(shot_dir / ("ko-ear-fight-step1" + sfx + ".png")))

    type_send(page, "일주일 넘었어요")
    page.wait_for_timeout(2600)
    wait_idle(page)
    last = bubbles(page)[-1]
    prev = bubbles(page)[-2]
    check("「일주일 넘었어요」라고 하셨군요" in prev and "오래될수록 원인 확인이 먼저예요" in prev,
          "시나리오1 Step2: '일주일 넘었어요' → 원인 확인 먼저 (수액 권유 멘트 아님)")
    check("짧은 휴식만으로는" not in prev and "수분·전해질을 든든히" not in prev,
          "시나리오1 Step2: 일반 기간 멘트('짧은 휴식…수분·전해질') 미사용")
    check("요즘 생활은 어떠세요? 진찰 전에" in last, "시나리오1 Step3: 진찰 전 생활 질문으로 자연 연결")
    if mobile:
        page.screenshot(path=str(shot_dir / "ko-ear-fight-chat.png"))
    else:
        page.screenshot(path=str(shot_dir / "ko-ear-fight-chat-desktop.png"))

    pick_chip(page, "딱히 없어요")
    page.wait_for_timeout(1600)
    wait_idle(page)
    bs = bubbles(page)
    check("생활 패턴에 특별한 무리는 없으시군요" in bs[-2] and "수면 부족" not in bs[-2],
          "시나리오1 Step3 답: 수액 조합 문구 없이 진찰용 정리")
    check("마지막으로 꼭 확인할 게" in bs[-1], "시나리오1 Step4: 안전 확인 질문")
    pick_chip(page, "해당 사항 없음")
    page.wait_for_selector("#bundleBtn:not([hidden])", timeout=10000)
    wait_idle(page, 150)
    page.click("#bundleBtn")
    page.wait_for_selector("#resultView:not([hidden])", timeout=45000)
    page.wait_for_timeout(700)
    close_consent(page)
    res = result_text(page)
    banner = page.locator("#resultInner .triage-banner")
    check(banner.count() == 1 and banner.is_visible(), "시나리오1 결과: 진찰 우선 안내 배너 표시")
    check(banner.get_attribute("data-triage") == "urgent", "시나리오1 결과: 배너 urgent(외상·응급)")
    btxt = banner.inner_text()
    check("진찰 우선 안내" in btxt and "진찰 우선 — 외상·응급 증상" in btxt and "수액보다 먼저 원장님 진찰" in btxt,
          "시나리오1 결과: 배너 문구")
    check(page.locator("#resultInner .badge-1").inner_text().strip() == "진찰 후 참고 코스",
          "시나리오1 결과: 배지 '진찰 후 참고 코스'")
    check("1순위 추천 코스" not in res, "시나리오1 결과: '1순위 추천 코스' 미노출")
    check("기본 웰니스" not in res and "외상·충격" in res and "귀 증상" in res,
          "시나리오1 결과: 주 증상 '외상·충격 · 귀 증상' (기본 웰니스 아님)")
    check("진찰 우선 — 외상·응급 증상" in res and "진찰 후 보조 수액 상담으로 참고할 수 있는 조합" in res,
          "시나리오1 결과: 소견·주의 사항에 진찰 우선 반영")
    check("일주일 넘었어요" in res, "시나리오1 결과: 기간 반영")
    if mobile:
        page.screenshot(path=str(shot_dir / "ko-ear-fight-result.png"))
        page.locator("#resultInner .triage-banner").screenshot(path=str(shot_dir / "ko-ear-fight-banner.png"))
    else:
        page.screenshot(path=str(shot_dir / "ko-ear-fight-result-desktop.png"))
        page.locator("#resultInner .triage-banner").screenshot(path=str(shot_dir / "ko-ear-fight-banner-desktop.png"))

    # 접수표(80mm) — window.print 대체 후 #receiptOut 확인
    page.evaluate("() => { window.print = () => { window.__printed = true; }; }")
    page.click("#printReceipt")
    page.wait_for_timeout(250)
    rc = page.locator("#receiptOut").evaluate("el => el.textContent")
    check("진찰 후 참고 코스" in rc and "진찰 우선 — 외상·응급 증상" in rc and "■ 복용·조제 전 필수 확인" in rc,
          "시나리오1 접수표: 진찰 우선 경고 + '진찰 후 참고 코스'")
    check("외상·충격" in rc and "귀 증상" in rc, "시나리오1 접수표: 주 증상 반영")

    # 요약 복사
    page.click("#copySummary")
    page.wait_for_selector("#summaryModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(200)
    stxt = page.locator("#sumText").input_value()
    check("진찰 우선: 진찰 우선 — 외상·응급 증상" in stxt, "시나리오1 요약 복사: 진찰 우선 줄 포함")
    page.click("#sumDone")
    page.wait_for_timeout(150)

    if mobile:
        ov = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
        check(ov["sw"] <= ov["iw"], f"모바일 결과: 가로 넘침 없음 ({ov['sw']}/{ov['iw']})")
        bb = page.evaluate("""() => { const b = document.querySelector('#resultInner .triage-banner').getBoundingClientRect();
            return {l: b.left, r: b.right, w: window.innerWidth}; }""")
        check(bb["l"] >= 0 and bb["r"] <= bb["w"], f"모바일 결과: 배너가 화면 안 ({bb})")

    # ---------- 2) 외상·출혈 ----------
    page.click("#resetTop")
    page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
    wait_idle(page)
    type_send(page, "어제 넘어져서 팔에서 피가 나요")
    page.wait_for_timeout(2600)
    wait_idle(page)
    last = bubbles(page)[-1]
    msg = bubbles(page)[-2]
    check("「어제 넘어져서 팔에서 피가 나요」라고 하셨군요" in msg and "수액보다 먼저 원장님 진찰이 필요해요" in msg,
          "외상·출혈: 즉시 진찰 우선 안내")
    check("피가 계속 나거나" in msg and "응급실·외상 진료" in msg, "외상·출혈: 출혈 시 응급·외상 진료 안내")
    check("언제부터 그러셨는지" in last, "외상·출혈: 기간 질문으로 이어짐")
    pick_chip(page, "오늘 아침부터")
    page.wait_for_timeout(1600)
    wait_idle(page)
    check("시작된 지 얼마 안 됐어도 원인을 먼저 확인하는 게 좋아요" in bubbles(page)[-2],
          "외상·출혈 Step2: 오늘부터여도 원인 확인 먼저")
    pick_chip(page, "딱히 없어요")
    page.wait_for_timeout(1600)
    wait_idle(page)
    pick_chip(page, "해당 사항 없음")
    page.wait_for_selector("#bundleBtn:not([hidden])", timeout=10000)
    wait_idle(page, 150)
    page.click("#bundleBtn")
    page.wait_for_selector("#resultView:not([hidden])", timeout=45000)
    page.wait_for_timeout(700)
    close_consent(page)
    res = result_text(page)
    check("진찰 우선 — 외상·응급 증상" in res and "외상·충격" in res and "출혈" in res,
          f"외상·출혈 결과: 배너·태그(외상·충격·출혈) ({tag})")
    page.screenshot(path=str(shot_dir / ("ko-bleeding-result" + sfx + ".png")))

    if not mobile:
        # ---------- 3) 응급 증상 (구두 확인용, 결과까지는 진행) ----------
        page.click("#resetTop")
        page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
        wait_idle(page)
        type_send(page, "갑자기 숨이 차고 가슴이 아파요")
        page.wait_for_timeout(2600)
        wait_idle(page)
        bs = bubbles(page)
        tailm = "\n".join(bs[-3:])
        check("수액보다 먼저 원장님 진찰이 필요해요" in tailm, "응급(숨참·가슴통증): 즉시 진찰 우선 안내")
        check("119 또는 응급실을 바로" in tailm, "응급(숨참·가슴통증): 119·응급실 안내 추가")

        # ---------- 4) 이비인후 국소 — 귀 ----------
        page.click("#resetTop")
        page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
        wait_idle(page)
        type_send(page, "귀가 멍하고 이명이 들려요")
        page.wait_for_timeout(2600)
        wait_idle(page)
        bs = bubbles(page)
        t2 = "\n".join(bs[-3:])
        check("「귀가 멍하고 이명이 들려요」라고 하셨군요" in t2, "이비인후(귀): 사용자 말 되받아치기")
        check("귀가 울리거나 먹먹하고 아픈 증상은 수액만으로 다룰 수 있는 국소 증상이 아니에요" in t2,
              "이비인후(귀): 수액만으로 다룰 수 없는 국소 증상임을 안내")
        check("먼저 원장님 진찰을 통해 원인을 확인하는 게 좋아요" in t2, "이비인후(귀): 원장님 진찰 먼저")
        check("보조 수액 상담으로 이어갈게요" in t2, "이비인후(귀): 진찰 후 보조 수액 상담 연결")
        check("딱 짚어" not in "\n".join(bs), "이비인후(귀): 동문서답 멘트 0건")
        check("언제부터 그러셨는지" in bs[-1], "이비인후(귀) Step2 연결 질문")
        page.screenshot(path=str(shot_dir / "ko-ent-ear-chat-desktop.png"))
        pick_chip(page, "2~3일 됐어요")
        page.wait_for_timeout(1600)
        wait_idle(page)
        check("며칠 이어지고 있다면 수액으로 덮기보다 원장님 진찰로 원인을 확인하는 게 순서예요" in bubbles(page)[-2],
              "이비인후(귀) Step2: 기간 답변 자연 연결")
        pick_chip(page, "딱히 없어요")
        page.wait_for_timeout(1600)
        wait_idle(page)
        pick_chip(page, "해당 사항 없음")
        page.wait_for_selector("#bundleBtn:not([hidden])", timeout=10000)
        wait_idle(page, 150)
        page.click("#bundleBtn")
        page.wait_for_selector("#resultView:not([hidden])", timeout=45000)
        page.wait_for_timeout(700)
        close_consent(page)
        res = result_text(page)
        bn = page.locator("#resultInner .triage-banner")
        check(bn.count() == 1 and bn.get_attribute("data-triage") == "ent", "이비인후(귀) 결과: ent 배너")
        check("진찰 우선 — 이비인후 국소 증상" in res and "귀 증상" in res and "기본 웰니스" not in res,
              "이비인후(귀) 결과: 진찰 우선 태그·주의 사항")
        check(page.locator("#resultInner .badge-1").inner_text().strip() == "진찰 후 참고 코스",
              "이비인후(귀) 결과: 배지 '진찰 후 참고 코스'")
        check("2~3일 됐어요" in res, "이비인후(귀) 결과: 기간 반영")
        page.screenshot(path=str(shot_dir / "ko-ent-ear-result.png"))

        # ---------- 5) 이비인후 국소 — 목 ----------
        page.click("#resetTop")
        page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
        wait_idle(page)
        type_send(page, "목이 너무 부어서 침 삼키기 힘들어요")
        page.wait_for_timeout(2600)
        wait_idle(page)
        bs = bubbles(page)
        t2 = "\n".join(bs[-3:])
        check("목이 붓거나 아프고 침 삼키기 힘든 증상은 수액만으로 다룰 수 있는 국소 증상이 아니에요" in t2,
              "이비인후(목): 국소 증상 안내")
        check("먼저 원장님 진찰을 통해 원인을 확인하는 게 좋아요" in t2, "이비인후(목): 원장님 진찰 먼저")
        check("딱 짚어" not in "\n".join(bs), "이비인후(목): 동문서답 멘트 0건")
        page.screenshot(path=str(shot_dir / "ko-ent-throat-chat.png"))

        # ---------- 6) 이비인후 국소 — 코 (두통이 있어도 숙취 코스로 새지 않는다) ----------
        page.click("#resetTop")
        page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
        wait_idle(page)
        type_send(page, "코가 꽉 막히고 두통이 있어요")
        page.wait_for_timeout(2600)
        wait_idle(page)
        bs = bubbles(page)
        t2 = "\n".join(bs[-3:])
        check("코가 막히거나 콧물·코피가 나는 증상은 수액만으로 다룰 수 있는 국소 증상이 아니에요" in t2,
              "이비인후(코): 국소 증상 안내")
        check("숙취" not in "\n".join(bs[-3:]) and "딱 짚어" not in "\n".join(bs), "이비인후(코): 숙취 조언으로 새지 않음")
        pick_chip(page, "오늘 아침부터")
        page.wait_for_timeout(1600)
        wait_idle(page)
        pick_chip(page, "딱히 없어요")
        page.wait_for_timeout(1600)
        wait_idle(page)
        pick_chip(page, "해당 사항 없음")
        page.wait_for_selector("#bundleBtn:not([hidden])", timeout=10000)
        wait_idle(page, 150)
        page.click("#bundleBtn")
        page.wait_for_selector("#resultView:not([hidden])", timeout=45000)
        page.wait_for_timeout(700)
        close_consent(page)
        res = result_text(page)
        check("진찰 우선 — 이비인후 국소 증상" in res and "코 증상" in res and "숙취·간해독" not in res
              and "숙취·간 기능 케어 코스" not in res, "이비인후(코) 결과: 코 증상·진찰 우선 (숙취 코스 미추천)")
        page.screenshot(path=str(shot_dir / "ko-ent-nose-result.png"))

        # ---------- 7) 감정·무관 — 되묻기 ----------
        page.click("#resetTop")
        page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
        wait_idle(page)
        type_send(page, "요즘 너무 우울하고 속상해요")
        page.wait_for_timeout(2600)
        wait_idle(page)
        bs = bubbles(page)
        t2 = "\n".join(bs[-2:])
        check("「요즘 너무 우울하고 속상해요」라고 하셨군요" in t2, "감정 입력: 사용자 말 되받아치기")
        check("말씀하신 내용만으로는 수액으로 돕기 어려울 수 있어요" in t2 and "수액보다 진찰이나 상담이 먼저일 수 있어요" in t2,
              "감정 입력: 수액보다 진찰·상담 안내")
        check("오늘 가장 불편한 몸 증상이 따로 있으실까요?" in t2, "감정 입력: 몸 증상 되묻기")
        check(page.locator("#chips .chip").count() > 0 and page.locator("#chips .chip").first.is_visible(),
              "감정 입력: 같은 단계 유지 (선택지 칩 그대로)")
        check("오늘 아침부터" not in " ".join(page.locator("#chips .chip").all_inner_texts()),
              "감정 입력: 기간 단계로 넘어가지 않음")
        page.screenshot(path=str(shot_dir / "ko-mind-askback.png"))

        page.click("#resetTop")
        page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
        wait_idle(page)
        type_send(page, "그냥 심심해서 눌러봤어요")
        page.wait_for_timeout(2600)
        wait_idle(page)
        bs = bubbles(page)
        t2 = "\n".join(bs[-2:])
        check("「그냥 심심해서 눌러봤어요」라고 하셨군요" in t2 and "말씀하신 내용만으로는 수액으로 돕기 어려울 수 있어요" in t2,
              "무관 입력: 되받아치기 + 수액 도움 어려움 안내")
        check("오늘 가장 불편한 몸 증상이 따로 있으실까요?" in t2 and "「특별한 증상 없음」" in t2,
              "무관 입력: 몸 증상 되묻기 + 특별한 증상 없음 안내")
        check(page.locator("#chips .chip").first.is_visible() and "피곤·무기력" in " ".join(page.locator("#chips .chip").all_inner_texts()),
              "무관 입력: 같은 단계 유지 (증상 칩 그대로)")
        page.screenshot(path=str(shot_dir / "ko-fallback-askback.png"))
        # 되묻기 뒤 실제 증상을 말하면 정상 흐름으로 복귀
        type_send(page, "머리가 아파요")
        page.wait_for_timeout(2600)
        wait_idle(page)
        bs = bubbles(page)
        check("숙취·간해독" in "\n".join(bs[-3:]) and "이게 언제부터 그러셨어요" in bs[-1],
              "무관 입력 후 복귀: 증상 말하면 정상적으로 기간 질문 진행")

        # ---------- 8) 회귀 — 일상 피로·숙취·미용 수액·특별한 증상 없음 ----------
        page.click("#resetTop")
        page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
        wait_idle(page)
        type_send(page, "어제 술 너무 마셔서 숙취로 힘들어요")
        page.wait_for_timeout(2600)
        wait_idle(page)
        bs = bubbles(page)
        check("숙취·간해독" in "\n".join(bs[-4:]) and "이게 언제부터 그러셨어요" in bs[-1],
              "회귀(숙취): 증상 인식 + 일반 기간 질문")
        pick_chip(page, "오늘 아침부터")
        page.wait_for_timeout(1600)
        wait_idle(page)
        pick_chip(page, "딱히 없어요")
        page.wait_for_timeout(1600)
        wait_idle(page)
        pick_chip(page, "해당 사항 없음")
        page.wait_for_selector("#bundleBtn:not([hidden])", timeout=10000)
        wait_idle(page, 150)
        page.click("#bundleBtn")
        page.wait_for_selector("#resultView:not([hidden])", timeout=45000)
        page.wait_for_timeout(700)
        close_consent(page)
        res = result_text(page)
        check("1순위 추천 코스" in res and "숙취·간 기능 케어 코스" in res, "회귀(숙취): 1순위 '숙취·간 기능 케어 코스'")
        check(page.locator("#resultInner .triage-banner").count() == 0, "회귀(숙취): 진찰 우선 배너 0건")
        check("진찰 후 참고 코스" not in res, "회귀(숙취): 배지 기존 '1순위 추천 코스' 유지")
        page.screenshot(path=str(shot_dir / "ko-hangover-regression-result.png"))

        page.click("#resetTop")
        page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
        wait_idle(page)
        type_send(page, "요즘 계속 피곤하고 잠이 부족해요")
        page.wait_for_timeout(2600)
        wait_idle(page)
        bs = bubbles(page)
        check("만성피로" in "\n".join(bs[-3:]) and "이게 언제부터 그러셨어요" in bs[-1] and "딱 짚어" not in "\n".join(bs),
              "회귀(피곤+잠 부족): 증상 인식 + 일반 기간 질문")
        pick_chip(page, "2~3일 됐어요")
        page.wait_for_timeout(1600)
        wait_idle(page)
        bs = bubbles(page)
        check("생활 패턴은 「수면 부족」" in "\n".join(bs[-2:]) and "마지막으로 꼭 확인할 게" in bs[-1],
              "회귀(피곤+잠 부족): 기간 답변 후 생활 패턴 반영 → 안전 확인")
        pick_chip(page, "해당 사항 없음")
        page.wait_for_selector("#bundleBtn:not([hidden])", timeout=10000)
        wait_idle(page, 150)
        page.click("#bundleBtn")
        page.wait_for_selector("#resultView:not([hidden])", timeout=45000)
        page.wait_for_timeout(700)
        close_consent(page)
        res = result_text(page)
        check("1순위 추천 코스" in res and "활력·피로 회복 코스" in res and "수면 부족" in res,
              "회귀(피곤+잠 부족): 1순위 '활력·피로 회복 코스'")
        check(page.locator("#resultInner .triage-banner").count() == 0, "회귀(피곤+잠 부족): 배너 0건")

        page.click("#resetTop")
        page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
        wait_idle(page)
        type_send(page, "피부 탄력이 떨어지고 건조해요")
        page.wait_for_timeout(2600)
        wait_idle(page)
        bs = bubbles(page)
        check("미백·항산화" in "\n".join(bs[-3:]) and "이게 언제부터 그러셨어요" in bs[-1] and "딱 짚어" not in "\n".join(bs),
              "회귀(피부): 미용 수액 증상 인식 + 일반 기간 질문")
        pick_chip(page, "2~3일 됐어요")
        page.wait_for_timeout(1600)
        wait_idle(page)
        pick_chip(page, "해당 사항 없음")
        page.wait_for_selector("#bundleBtn:not([hidden])", timeout=10000)
        wait_idle(page, 150)
        page.click("#bundleBtn")
        page.wait_for_selector("#resultView:not([hidden])", timeout=45000)
        page.wait_for_timeout(700)
        close_consent(page)
        res = result_text(page)
        check("1순위 추천 코스" in res and "광채·항산화 케어 코스" in res, "회귀(피부): 1순위 '광채·항산화 케어 코스'")
        check(page.locator("#resultInner .triage-banner").count() == 0, "회귀(피부): 배너 0건")

        page.click("#resetTop")
        page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
        wait_idle(page)
        type_send(page, "특별한 증상은 없지만 컨디션 관리를 받고 싶어요")
        page.wait_for_timeout(2600)
        wait_idle(page)
        bs = bubbles(page)
        check("특별히 아픈 데는 없으시고 컨디션 관리를 원하시는 거군요" in "\n".join(bs[-2:]) and "이게 언제부터 그러셨어요" in bs[-1],
              "회귀(특별한 증상 없음): 자연스러운 웰니스 접수 + 기간 질문")
        check("딱 짚어" not in "\n".join(bs), "회귀(웰니스): 옛 고정 멘트 0건")

        # 증상 칩 경로 회귀 — 감기 기운(칩) → 일반 흐름
        page.click("#resetTop")
        page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
        wait_idle(page)
        pick_chip(page, "감기 기운")
        page.wait_for_selector("#bundleBtn:not([hidden])", timeout=10000)
        wait_idle(page, 150)
        page.click("#bundleBtn")
        page.wait_for_timeout(1800)
        wait_idle(page)
        bs = bubbles(page)
        check("면역·회복" in "\n".join(bs[-3:]) and "이게 언제부터 그러셨어요" in bs[-1],
              "회귀(칩 '감기 기운'): 일반 감기 흐름 유지 (진찰 우선 아님)")

    check(errs == [], f"{tag}: 콘솔/페이지 에러 0건 ({errs[:3]})")
    ctx.close()


# ---------------------------------------------------------------------------
# C. EN · JA · ZH
# ---------------------------------------------------------------------------
def part_c_langs(browser, base, shot_dir):
    print("\n== C. EN · JA · ZH ==")
    cases = [
        ("en", "My ear is muffled and ringing", None,
         ["You said “My ear is muffled and ringing”.", "is a local symptom that an IV alone cannot address",
          "have the doctor examine you first", "supportive IV consultation"]),
        ("en", "I fell and my arm is bleeding", ("Since this morning", "Nothing in particular", "None of the above"),
         ["You said “I fell and my arm is bleeding”.", "Seeing the doctor comes before any IV", "emergency room or a trauma clinic"]),
        ("ja", "耳が詰まって聞こえにくい", None,
         ["「耳が詰まって聞こえにくい」とのことですね。", "耳が鳴る・詰まる・痛む症状は", "輸液だけで対応できる局所症状ではありません",
          "まず院長の診察で原因を確認しましょう"]),
        ("ja", "転んで血が出た", ("今朝から", "特にありません", "該当なし"),
         ["「転んで血が出た」とのこと、驚かれましたね。", "輸液より先に院長の診察が必要です"]),
        ("zh", "喉咙很痛，吞咽困难", None,
         ["您说「喉咙很痛，吞咽困难」，", "咽喉肿痛、吞咽困难", "不是单靠输液能处理的局部症状", "请先让医生诊查确认原因"]),
        ("zh", "我摔倒了流血了", ("从今天早上开始", "没什么特别的", "均无"),
         ["您说「我摔倒了流血了」，", "比起输液，更需要先让医生诊查"]),
    ]
    lang_errs = {}
    for i, (lang, text, picks, expects) in enumerate(cases):
        ctx, page, errs = open_page(browser, base, lang)
        type_send(page, text)
        page.wait_for_timeout(2600)
        wait_idle(page)
        bs = bubbles(page)
        tail = "\n".join(bs[-3:])
        check(all(e in tail for e in expects), f"{lang.upper()} '{text[:22]}': 진찰 우선 분기 문구")
        check("딱 짚어" not in tail and "はっきり言葉に" not in tail and "有时确实很难说清楚" not in tail,
              f"{lang.upper()} '{text[:22]}': 옛 고정 멘트 0건")
        page.screenshot(path=str(shot_dir / f"{lang}-triage-{i + 1}.png"))
        if picks:
            finish_flow(page, list(picks))
            close_consent(page)
            res = result_text(page)
            bn = page.locator("#resultInner .triage-banner")
            check(bn.count() == 1 and bn.is_visible(), f"{lang.upper()} '{text[:22]}' 결과: 진찰 우선 배너 표시")
            exp_title = {"en": ("DOCTOR FIRST", "Reference course after the exam"),
                         "ja": ("診察優先のご案内", "診察後の参考コース"),
                         "zh": ("诊查优先提示", "诊查后参考疗程")}[lang]
            check(exp_title[0] in bn.inner_text(), f"{lang.upper()} 결과: 배너 라벨 '{exp_title[0]}'")
            check(page.locator("#resultInner .badge-1").inner_text().strip() == exp_title[1],
                  f"{lang.upper()} 결과: 배지 '{exp_title[1]}'")
            exp_tag = {"en": "Trauma·Impact", "ja": "外傷・衝撃", "zh": "外伤·撞击"}[lang]
            check(exp_tag in res, f"{lang.upper()} 결과: 주 증상 태그 '{exp_tag}'")
            check("1순위 추천 코스" not in res and "Top recommended course" not in res and "1位 おすすめコース" not in res
                  and "首选推荐疗程" not in res, f"{lang.upper()} 결과: 기존 '1순위' 배지 미노출")
            page.screenshot(path=str(shot_dir / f"{lang}-triage-result-{i + 1}.png"))
        lang_errs.setdefault(lang, []).extend(errs)
        ctx.close()
    for lang, errs in lang_errs.items():
        check(errs == [], f"{lang.upper()}: 콘솔/페이지 에러 0건 ({errs[:3]})")


def main():
    part_a_static()
    httpd, base = serve(ROOT)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            part_a_i18n_keys(browser)
            part_b_ko(browser, base, OUT, mobile=False)
            part_b_ko(browser, base, OUT, mobile=True)
            part_c_langs(browser, base, OUT)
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
