"""v33 검증 — ① 환자 화면 빠른 선택 칩 자동 줄바꿈 ② 비급여 치료 동의서(제목·배합금기 제거)
③ 동의서 「확인」 자동 태블릿 저장(중복 방지) ④ 패키지 모달 선택 바에서 바로 동의서/접수표.

A. 정적 점검 — sw.js CACHE iv-care-v33, index.html .chips flex-wrap:wrap · overflow-x:auto 제거 ·
   consentConfirm · consentFingerprint, consent-doc.js 4개 국어 제목·동의문·sec3/배합금기 0건,
   admin.html 동의서 제목·힌트, i18n 4개 국어 라벨, core.js·config.js·Code.gs·server-v25 무수정,
   v28~v32 회귀 요소 + 배합금기 경고 요소 유지
B. 데스크톱 1280×800 — 커스텀 증상 13개(기본 6 + 7)·생활 패턴 12개(기본 6 + 6) ·
   칩 전부 viewport 안(잘림 0) · 가로 넘침 0 · 2줄 이상 줄바꿈 · 입력창과 겹침 0 · 채팅 영역 유지 ·
   칩 클릭(첫·중간·마지막 줄) 토글·번들 버튼 개수 · 모든 칩 중심 elementFromPoint 적중 · 스크린샷 chips-desktop.png
C. 태블릿 1024×768 — 같은 조건 잘림 0 · 가로 넘침 0 · 줄바꿈 · 클릭 동작
D. 모바일 390×844 — 같은 조건 잘림 0 · 가로 넘침 0 · 선택 2개(번들 버튼 표시) 상태 포함 ·
   첫·가운데·마지막 칩 클릭 · 3단계 생활 패턴 12개 줄바꿈 · 스크린샷 chips-mobile.png ·
   전체 상담 흐름(1→4단계 → 결과) 회귀 · 결과 화면 가로 넘침 0 · 콘솔 에러 0
E. 영어(EN) 390×844 — 기본 6개 긴 라벨도 줄바꿈 · 잘림 0 · 클릭 · 콘솔 에러 0
F. 동의서 모달·A4 PNG — 비급여 치료 동의서 · 1. 치료 안내 / 2. 주요 주의사항 / 3. 확인 및 서명 ·
   배합금기·ATP·글루타치온·신데렐라 혼합금지 문구 0건 · A4 PNG fillText 검증 · consent-clean.png ·
   확인 클릭 → 태블릿 보관함 1건 자동 저장 · 성공 안내 문구 · 연타·재클릭 중복 저장 0 · 인쇄/PNG 보조 버튼 유지
G. 배합금기 경고 유지 — 패키지 모달 각주·80mm 접수표·결과 화면 경고 그대로
H. 패키지 모달 선택 바 — 동의서 작성 · 접수표 출력 버튼(4개 국어) · 01 선택 → 접수표에 패키지명·횟수·배합금기 경고 ·
   동의서 작성 → 비급여 치료 동의서에 패키지명·횟수·포함 성분 · 배합금기 문구 0건 · 확인 → 보관함 저장 ·
   packages-actions.png · 모바일 390px 버튼 줄바꿈·넘침 0

usage: LD_LIBRARY_PATH=/workspace/.libdeps/root/usr/lib/x86_64-linux-gnu \\
       python3 tools/verify-v33.py [out_dir]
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
ROOT = pathlib.Path(tempfile.mkdtemp(prefix="ivc-v33-"))
for _f in SRC_ROOT.iterdir():
    if _f.is_file():
        shutil.copy2(_f, ROOT / _f.name)
(ROOT / "config.js").write_text("window.IVC_CONFIG = { syncUrl: '' };\n", encoding="utf-8")
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path("/workspace/work/verify-v33")
OUT.mkdir(parents=True, exist_ok=True)

V32_REF = "2163446"
CLINIC = "chipsv33"
CLINIC_NAME = "칩 줄바꿈 테스트 클리닉"
IDLE = "() => { const i = document.querySelector('#inp'); return !!i && !i.disabled; }"

# v29·v30 배합금기 문구 (접수표·패키지 경고 유지 확인용)
ATP_TEXT = ("ATP 성분과 미네랄 계열(마그네슘·미네랄5·미네랄9 등)은 혼합 금지예요. "
            "한 수액에 섞지 않고 별도 라인으로 따로 맞으셔야 합니다.")
ATP_SHORT = "배합금기: ATP + 미네랄 계열 혼합 금지 → 별도 라인 분리 투여"
GSH_TEXT = ("글루타치온(백옥)과 치옥트산(티옥트산·신데렐라)은 혼합 금지예요. "
            "한 수액에 섞지 않고 별도 라인으로 따로 맞으셔야 합니다.")
GSH_SHORT = "배합금기: 글루타치온 + 치옥트산(티옥트산) 혼합 금지 → 별도 라인 분리 투여"

# 동의서에서 0건이어야 하는 문구
CONSENT_BANNED = ["비급여 수액 시술 동의서", "배합금기", "ATP", "글루타치온", "신데렐라",
                  "치옥트산", "티옥트산", "분리 투여", "별도 라인", "섞지 않고", "혼합 금지"]
PKG_CONSENT_BANNED = ["비급여 수액 시술 동의서", "배합금기", "혼합 금지", "별도 라인", "분리 투여", "섞지 않고"]

CONSENT_TITLES = {
    "ko": "비급여 치료 동의서",
    "en": "Non-covered Treatment Consent Form",
    "ja": "自費治療 同意書",
    "zh": "自费治疗同意书",
}
CONSENT_AGREE2 = {
    "ko": "본 비급여 치료를 받는 것에 동의합니다.",
    "en": "I consent to receiving this non-covered treatment.",
    "ja": "本日の自費治療を受けることに同意します。",
    "zh": "我同意接受本次自费治疗。",
}
PKG_ACTION_LABELS = {
    "ko": ("동의서 작성", "접수표 출력"),
    "en": ("Consent form", "Print receipt"),
    "ja": ("同意書を作成", "受付票を印刷"),
    "zh": ("填写同意书", "打印接诊单"),
}

EXTRA_CONDS = [
    {"id": "cthroat", "emoji": "😖", "chip": "목 아픔", "label": "목이 아프고 칼칼해요", "tag": "목·인후", "weights": {}, "kw": [["목아", 2]]},
    {"id": "cnose", "emoji": "🤧", "chip": "코 막힘", "label": "코가 막히고 답답해요", "tag": "코·비강", "weights": {}, "kw": [["코막", 2]]},
    {"id": "cdryskin", "emoji": "🧴", "chip": "피부 건조", "label": "피부가 건조하고 당겨요", "tag": "건조·보습", "weights": {}, "kw": [["건조", 2]]},
    {"id": "cdizzy", "emoji": "💫", "chip": "어지러움", "label": "어지럽고 핑 도는 느낌이 있어요", "tag": "어지럼·순환", "weights": {}, "kw": [["어지", 2]]},
    {"id": "cindig", "emoji": "🫃", "chip": "소화 불량", "label": "더부룩하고 소화가 잘 안 돼요", "tag": "소화·위장", "weights": {}, "kw": [["소화", 2]]},
    {"id": "cheadache", "emoji": "🤕", "chip": "두통", "label": "머리가 지끈지끈 아파요", "tag": "두통·진통", "weights": {}, "kw": [["두통", 2]]},
    {"id": "cinsomnia", "emoji": "🌙", "chip": "불면", "label": "잠들기 어렵고 자주 깨요", "tag": "수면·불면", "weights": {}, "kw": [["불면", 2]]},
]

EXTRA_PATS = [
    {"id": "pcoffee", "emoji": "☕", "label": "커피 하루 3잔 이상", "weights": {}, "kw": [["커피", 2]]},
    {"id": "plate", "emoji": "🍜", "label": "야식·늦은 저녁", "weights": {}, "kw": [["야식", 2]]},
    {"id": "psit", "emoji": "🪑", "label": "장시간 앉아 있어요", "weights": {}, "kw": [["앉아", 2]]},
    {"id": "pwater", "emoji": "💧", "label": "물을 잘 안 마셔요", "weights": {}, "kw": [["물을", 2]]},
    {"id": "pstress", "emoji": "😰", "label": "업무 스트레스가 많아요", "weights": {}, "kw": [["스트레스", 2]]},
    {"id": "pexercise", "emoji": "🏃", "label": "운동을 거의 안 해요", "weights": {}, "kw": [["운동", 2]]},
]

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
    check(all(("iv-care-v%d" % _v) not in sw for _v in (32, 33, 34, 35)), "sw.js: 이전 캐시(v32~v35) 문자열 없음")
    check("offline-first app shell, v37" in sw, "sw.js: 헤더 주석 v37")

    idx = (SRC_ROOT / "index.html").read_text(encoding="utf-8")
    check(".chips{display:flex;flex-wrap:wrap;gap:8px;padding:2px 2px 9px}" in idx,
          "index.html: .chips — flex-wrap:wrap · 자동 줄바꿈 · 가로 스크롤 제거")
    m_chips = re.search(r"\.chips\{[^}]*\}", idx)
    check(bool(m_chips) and "overflow-x" not in m_chips.group(0) and "nowrap" not in m_chips.group(0),
          "index.html: .chips 규칙에 overflow-x / nowrap 없음")
    check(".chips::-webkit-scrollbar" not in idx, "index.html: .chips 가로 스크롤바 숨김 규칙 제거")
    check("scrollbar-width:none" not in idx, "index.html: scrollbar-width:none 제거")
    check("flex:0 1 auto;min-width:0;max-width:100%;text-align:left" in idx,
          "index.html: .chip — max-width:100% (긴 이름도 화면 밖으로 안 넘침)")
    check("background:linear-gradient(to top,var(--bg) calc(100% - 10px),rgba(251,247,242,0))" in idx,
          "index.html: .composer 상단 페이드 고정 10px (여러 줄 칩이 페이드 위에 걸치지 않음)")

    # ---- 동의서 (v33 두 번째 요청) ----
    cdoc = (SRC_ROOT / "consent-doc.js").read_text(encoding="utf-8")
    for lang, title in CONSENT_TITLES.items():
        check("title: '" + title + "'" in cdoc, f"consent-doc.js[{lang}]: 제목 '{title}'")
        check("agree2: '" + CONSENT_AGREE2[lang] + "'" in cdoc, f"consent-doc.js[{lang}]: 동의문 '{CONSENT_AGREE2[lang]}'")
    for bad in ["sec3", "배합금기", "ATP", "글루타치온", "신데렐라", "치옥트산", "티옥트산", "수액 시술", "輸液", "IV Therapy"]:
        check(bad not in cdoc, f"consent-doc.js: '{bad}' 0건 (동의서 배합금기 섹션 완전 제거)")
    check("esc(t.sec4)" in cdoc and "t.sec3" not in cdoc, "consent-doc.js: HTML 빌더 sec3 섹션 제거 · sec4 유지")
    check("heading(t.sec4);" in cdoc and "t.sec3a" not in cdoc, "consent-doc.js: A4 PNG 빌더 sec3 불릿 제거 · sec4 유지")
    check("sec1: '1. 치료 안내 (비급여)'" in cdoc, "consent-doc.js[ko]: 1. 치료 안내 (비급여)")
    check("sec4: '3. 확인 및 서명'" in cdoc, "consent-doc.js[ko]: 3. 확인 및 서명 (번호 정리)")

    # ---- index.html 동의서 모달·확인 자동 저장·패키지 실행 버튼 ----
    check('id="consentTitle">비급여 치료 동의서<' in idx, "index.html: 동의서 모달 기본 제목 = 비급여 치료 동의서")
    check("비급여 수액 시술 동의서" not in idx, "index.html: '비급여 수액 시술 동의서' 문자열 0건")
    check('id="consentConfirm"' in idx and 'btn--consent-ok' in idx,
          "index.html: 환자용 메인(강조) 「확인」 버튼 #consentConfirm")
    check('id="consentArchive"' not in idx, "index.html: 수동 보관함 저장 버튼 제거(확인으로 자동 저장 통합)")
    check('$(\'#consentConfirm\').textContent = T(\'csBtnConfirm\')' in idx, "index.html: 확인 버튼 라벨 i18n 연결")
    check("function consentFingerprint(v)" in idx and "consentSavedFp === fp" in idx,
          "index.html: 같은 동의서 중복 저장 방지 지문(consentFingerprint)")
    check("if (consentSaving) return;" in idx, "index.html: 저장 중 연타 차단(consentSaving)")
    check("CSTORE.save(entry)" in idx, "index.html: 확인 → 기존 태블릿 보관함(CSTORE.save) 그대로 사용")
    check("toast(T('csSavedDone'))" in idx and "toast(T('csAlreadySaved'))" in idx,
          "index.html: 자동 저장 성공 안내 · 이미 저장됨 안내")
    check("function packageConsentVals()" in idx and "consentPkgOnly" in idx,
          "index.html: 상담 전 패키지 선택만으로 동의서 값 생성(packageConsentVals)")
    check("function renderPackageReceipt()" in idx and "function printPackageReceipt()" in idx,
          "index.html: 패키지 접수표 생성·출력(renderPackageReceipt / printPackageReceipt)")
    check('id="pkgConsent"' in idx and 'id="pkgReceipt"' in idx, "index.html: 선택 바 버튼 pkgConsent · pkgReceipt")
    check("pkg-bar__btn--go" in idx, "index.html: 선택 바 실행 버튼 스타일")
    check(".pkg-bar__act{display:flex;gap:6px;flex:0 1 auto;flex-wrap:wrap;justify-content:flex-end;margin-left:auto}" in idx,
          "index.html: 선택 바 버튼 줄 flex-wrap:wrap")

    # ---- i18n ----
    i18n = (SRC_ROOT / "i18n.js").read_text(encoding="utf-8")
    for lang, (consent_l, receipt_l) in PKG_ACTION_LABELS.items():
        check(("pkgActConsent: '" + consent_l + "'") in i18n and ("pkgActReceipt: '" + receipt_l + "'") in i18n,
              f"i18n.js[{lang}]: 패키지 실행 버튼 라벨 '{consent_l}' · '{receipt_l}'")
    for key in ["csBtnConfirm", "csSavedDone", "csAlreadySaved", "pkgReceiptName", "pkgReceiptCount", "pkgReceiptItems"]:
        check(i18n.count(key + ":") == 4, f"i18n.js: {key} 4개 국어 모두 존재 ({i18n.count(key + ':')})")

    # ---- admin.html: 동의서 제목·배합금기 힌트·보관함 안내만 변경 ----
    adm = (SRC_ROOT / "admin.html").read_text(encoding="utf-8")
    check('id="archiveModalTitle">비급여 치료 동의서<' in adm, "admin.html: 보관함 모달 제목 비급여 치료 동의서")
    check("비급여 수액 시술 동의서" not in adm, "admin.html: '비급여 수액 시술 동의서' 0건")
    check("환자 결과·접수표에 「배합금기: … 혼합 금지" in adm and "접수표·동의서에 「배합금기" not in adm,
          "admin.html: 배합금기 안내 문구는 결과·접수표만 (동의서 제외)")
    check("「✍️ 비급여 동의서 작성 → 확인」" in adm, "admin.html: 보관함 빈 안내 — 환자 확인 시 자동 저장 문구")

    # ---- 무변경 파일 (Apps Script 재배포 불필요) ----
    for name in ("config.js", "Code.gs", "server-v25/ClinicServerV25.gs",
                 "photos.js", "consent-store.js", "care.html", "manifest.json", "qrcode-mini.js"):
        try:
            head = git_show(V32_REF, name)
            now = (SRC_ROOT / name).read_text(encoding="utf-8")
            # v36: HTML 의 로컬 스크립트 태그에는 버전 쿼리(?v=37)만 추가된다 — 내용 비교에서는 벗긴다
            now_n = now.replace("?v=37", "").replace("register('./sw.js',{updateViaCache:'none'})", "register('./sw.js')").replace("register('sw.js', { updateViaCache: 'none' })", "register('sw.js')")
            check(head == now_n, f"{name}: v32 대비 변경 없음 — 서버 재배포 불필요")
        except Exception as e:  # noqa: BLE001
            print(f"SKIP {name} 비교 불가: {e}")

    # ---- v28~v32 회귀 요소 유지 + 배합금기 경고 요소 유지 ----
    for needle, label in [
        ("data-prodadd", "admin.html(v28 유지): 포함 제품 추가 버튼"),
        ("data-proddel", "admin.html(v28 유지): 포함 제품 삭제 버튼"),
        ("function saveDraftNow(force)", "admin.html(v32 유지): 자동 임시 초안 저장"),
        ("function restoreDraft()", "admin.html(v32 유지): 초안 복구"),
        ("function discardDraft()", "admin.html(v32 유지): 초안 버리기"),
        ("window.addEventListener('beforeunload', function (e){", "admin.html(v32 유지): 창 닫기 보호"),
        ("data-taxadd", "admin.html(v31 유지): 추천 증상 추가"),
        ("data-taxdel", "admin.html(v31 유지): 추천 증상 삭제"),
    ]:
        check(needle in adm, label)
    for needle, label in [
        ("id=\"pkgSafeMix2\"", "index.html(v30 유지): 글루타치온 배합금기 각주"),
        ("id=\"pkgSafeMix\"", "index.html(v29 유지): ATP+미네랄 배합금기 각주"),
        ("function defaultCondId()", "index.html(v31 유지): 커스텀 증상 기본값"),
        ("function defaultPatternId()", "index.html(v31 유지): 커스텀 생활 패턴 기본값"),
        ("chipsEl.addEventListener('click', function (e){", "index.html: 칩 클릭 핸들러 유지"),
        ("function qrSvg(size){", "index.html: 접수표 QR 헬퍼 유지"),
        ("function printReceipt(){", "index.html: 기존 80mm 접수표 출력 유지"),
        ("function rcNotes(plan){", "index.html: 접수표 배합금기 경고(rcNotes) 유지"),
    ]:
        check(needle in idx, label)
    core = (SRC_ROOT / "core.js").read_text(encoding="utf-8")
    check("function mixingIssues(" in core, "core.js(v29·v30 유지): mixingIssues 배합금기 감지")


# ---------------------------------------------------------------------------
# 브라우저 도우미
# ---------------------------------------------------------------------------
def new_page(browser, viewport):
    ctx = browser.new_context(viewport=viewport)
    page = ctx.new_page()
    errs = []
    page.on("console", lambda m: errs.append("CONSOLE " + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)))
    return ctx, page, errs


def layout_report(page):
    return page.evaluate("""() => {
      const vw = window.innerWidth, vh = window.innerHeight;
      const chipsEl = document.querySelector('#chips');
      const cs = getComputedStyle(chipsEl);
      const cr = chipsEl.getBoundingClientRect();
      const chips = Array.from(chipsEl.querySelectorAll('.chip')).map(b => {
        const r = b.getBoundingClientRect();
        const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
        let centerHit = false;
        try { const el = document.elementFromPoint(cx, cy); centerHit = !!el && (el === b || b.contains(el)); } catch (e) {}
        return { id: b.dataset.chip, text: (b.textContent || '').trim(),
                 left: r.left, right: r.right, top: r.top, bottom: r.bottom,
                 width: r.width, height: r.height, centerHit: centerHit };
      });
      const rowSet = {};
      chips.forEach(c => { const k = Math.round(c.top); rowSet[k] = (rowSet[k] || 0) + 1; });
      const ir = document.querySelector('.inputrow').getBoundingClientRect();
      const chat = document.querySelector('#chat').getBoundingClientRect();
      const comp = document.querySelector('#composer').getBoundingClientRect();
      const bundle = document.querySelector('#bundleBtn');
      const br = bundle && !bundle.hidden ? bundle.getBoundingClientRect() : null;
      return {
        vw: vw, vh: vh,
        flexWrap: cs.flexWrap, overflowX: cs.overflowX, overflowY: cs.overflowY,
        chipCount: chips.length, chips: chips,
        rows: Object.keys(rowSet).length, rowMap: rowSet,
        chipsLeft: cr.left, chipsRight: cr.right, chipsTop: cr.top, chipsBottom: cr.bottom,
        chipsScrollW: chipsEl.scrollWidth, chipsClientW: chipsEl.clientWidth,
        docScrollW: document.documentElement.scrollWidth, bodyScrollW: document.body.scrollWidth,
        inputTop: ir.top, inputBottom: ir.bottom,
        bundleTop: br ? br.top : null,
        chatH: chat.height, composerTop: comp.top, composerBottom: comp.bottom
      };
    }""")


def assert_layout(rep, label, expect_count=None, expect_rows=None, expect_bundle=False):
    check(rep["flexWrap"] == "wrap", f"{label}: .chips flex-wrap=wrap (실제 {rep['flexWrap']})")
    check(rep["overflowX"] in ("visible",), f"{label}: .chips overflow-x 가로 스크롤 아님 (실제 {rep['overflowX']})")
    if expect_count is not None:
        check(rep["chipCount"] == expect_count, f"{label}: 칩 개수 {expect_count} (실제 {rep['chipCount']})")
    if expect_rows is not None:
        check(rep["rows"] >= expect_rows, f"{label}: {expect_rows}줄 이상 자동 줄바꿈 (실제 {rep['rows']}줄)")
    vw, vh = rep["vw"], rep["vh"]
    clipped = [c for c in rep["chips"]
               if c["left"] < -0.5 or c["right"] > vw + 0.5 or c["top"] < -0.5 or c["bottom"] > vh + 0.5]
    check(not clipped, f"{label}: {vw}×{vh} 칩 전부 viewport 안 · 잘림 0건"
          + (f" (잘림: {[(c['text'], round(c['left']), round(c['right']), round(c['top']), round(c['bottom'])) for c in clipped]})" if clipped else ""))
    check(rep["chipsScrollW"] <= rep["chipsClientW"] + 1,
          f"{label}: .chips 가로 넘침 0 ({rep['chipsScrollW']} <= {rep['chipsClientW']})")
    check(rep["docScrollW"] <= vw + 1 and rep["bodyScrollW"] <= vw + 1,
          f"{label}: 문서 가로 넘침 0 (doc {rep['docScrollW']} · body {rep['bodyScrollW']} · vw {vw})")
    check(rep["chipsRight"] <= vw + 0.5 and rep["chipsLeft"] >= -0.5,
          f"{label}: 칩 컨테이너 좌우 viewport 안 ({rep['chipsLeft']:.1f}~{rep['chipsRight']:.1f} / {vw})")
    check(rep["chipsBottom"] <= rep["inputTop"] + 0.5,
          f"{label}: 칩 줄과 입력창 겹침 0 (칩 bottom {rep['chipsBottom']:.1f} <= 입력창 top {rep['inputTop']:.1f})")
    if expect_bundle:
        check(rep["bundleTop"] is not None and rep["chipsBottom"] <= rep["bundleTop"] + 0.5,
              f"{label}: 번들 버튼 표시 · 칩과 겹침 0 (칩 bottom {rep['chipsBottom']:.1f} <= 버튼 top {rep['bundleTop']})")
    check(rep["inputBottom"] <= vh + 0.5, f"{label}: 입력창 하단 viewport 안 ({rep['inputBottom']:.1f} <= {vh})")
    check(rep["composerBottom"] <= vh + 0.5, f"{label}: 하단 컴포저 잘림 0 ({rep['composerBottom']:.1f} <= {vh})")
    check(rep["chatH"] >= 80, f"{label}: 채팅 영역 유지 (높이 {rep['chatH']:.0f}px >= 80)")
    hit_bad = [c["text"] for c in rep["chips"] if not c["centerHit"]]
    check(not hit_bad, f"{label}: 모든 칩 중심이 클릭 가능(가려짐 0) " + (f"(가려짐: {hit_bad})" if hit_bad else ""))


def build_data(page):
    return page.evaluate("""([conds, pats, clinicName]) => {
      const C = window.IVCORE;
      const data = {
        clinic: clinicName, showPrice: false,
        products: JSON.parse(JSON.stringify(C.PRODUCTS)),
        courses: JSON.parse(JSON.stringify(C.COURSES)),
        packages: JSON.parse(JSON.stringify(C.PACKAGES)),
        conditions: JSON.parse(JSON.stringify(C.CONDITIONS)).concat(conds),
        patterns: JSON.parse(JSON.stringify(C.PATTERNS)).concat(pats)
      };
      return JSON.stringify(data);
    }""", [EXTRA_CONDS, EXTRA_PATS, CLINIC_NAME])


def seed_clinic(page, data_json):
    page.evaluate("""([key, json, name]) => {
      localStorage.setItem('ivc.data.' + key, json);
      localStorage.setItem('ivc.clinic.' + key, name);
      localStorage.setItem('ivc.data.' + key + '.v', '0');
    }""", [CLINIC, data_json, CLINIC_NAME])


def wait_chips(page):
    page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
    page.wait_for_function(IDLE, timeout=20000)
    page.wait_for_timeout(250)


def open_custom(browser, base, viewport, lang="ko"):
    ctx, page, errs = new_page(browser, viewport)
    page.goto(base + "/index.html?lang=" + lang + "&mode=iv")
    wait_chips(page)
    data_json = build_data(page)
    seed_clinic(page, data_json)
    page.goto(base + "/index.html?lang=" + lang + "&mode=iv&clinic=" + CLINIC)
    wait_chips(page)
    return ctx, page, errs


def chip_loc(page, cid):
    return page.locator(f'#chips .chip[data-chip="{cid}"]').first


def pressed(page, cid):
    return page.evaluate("(id) => { const b = document.querySelector('#chips .chip[data-chip=\"' + id + '\"]'); return b ? b.getAttribute('aria-pressed') : null; }", cid)


def chip_ids(page):
    return page.evaluate("() => Array.from(document.querySelectorAll('#chips .chip')).map(c => c.dataset.chip)")


def chip_texts(page):
    return page.evaluate("() => Array.from(document.querySelectorAll('#chips .chip')).map(c => c.textContent.trim())")


def run_default_flow(page, cond="fatigue", pattern="sleep"):
    chip_loc(page, cond).click()
    page.wait_for_selector("#bundleBtn:not([hidden])", timeout=5000)
    page.wait_for_timeout(120)
    page.click("#bundleBtn")
    page.wait_for_timeout(1800)
    page.wait_for_function(IDLE, timeout=30000)
    page.wait_for_timeout(250)
    chip_loc(page, "days").click()
    page.wait_for_timeout(1700)
    page.wait_for_function(IDLE, timeout=30000)
    page.wait_for_timeout(250)
    chip_loc(page, pattern).click()
    page.wait_for_timeout(1700)
    page.wait_for_function(IDLE, timeout=30000)
    page.wait_for_timeout(250)
    chip_loc(page, "none").click()
    page.wait_for_selector("#bundleBtn:not([hidden])", timeout=10000)
    page.wait_for_function(IDLE, timeout=30000)
    page.wait_for_timeout(150)
    page.click("#bundleBtn")
    page.wait_for_selector("#resultView:not([hidden])", timeout=45000)
    page.wait_for_timeout(700)


def choose_rec(page, idx=0):
    """v34: 결과 화면에서 추천 수액 3가지 중 하나를 골라 다음 단계(동의서·접수표) 활성화"""
    page.wait_for_selector("#resultInner .rec-card", timeout=8000)
    page.locator("#resultInner .rec-card").nth(idx).click()
    page.wait_for_timeout(350)


def open_consent_after_choice(page, idx=0):
    choose_rec(page, idx)
    page.click("#openConsent")


def sign_pad(page):
    pad = page.locator("#sigPad")
    pad.scroll_into_view_if_needed()
    page.wait_for_timeout(120)
    box = pad.bounding_box()
    x0, y0, w, h = box["x"], box["y"], box["width"], box["height"]
    page.mouse.move(x0 + 40, y0 + h * 0.55)
    page.mouse.down()
    for i in range(1, 8):
        page.mouse.move(x0 + 40 + i * (w - 90) / 7, y0 + h * (0.35 + 0.3 * (i % 2)), steps=3)
    page.mouse.up()
    page.wait_for_timeout(180)
    return page.evaluate("""() => { const c = document.querySelector('#sigPad'); const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > 0) n++; return n; }""")


def archive_list(page):
    return page.evaluate("async () => await window.IVCONSENT_STORE.list()")


def wait_toast(page, text, timeout=5000):
    try:
        page.wait_for_function("(t) => { const el = document.querySelector('#toast'); return !!el && !el.hidden && (el.textContent || '').indexOf(t) > -1; }", arg=text, timeout=timeout)
        return True
    except Exception:  # noqa: BLE001
        return False


def receipt_text(page):
    page.evaluate("() => { window.print = () => { window.__printed = (window.__printed || 0) + 1; }; }")
    page.click("#printReceipt")
    page.wait_for_timeout(250)
    return page.locator("#receiptOut").evaluate("el => el.textContent")


# ---------------------------------------------------------------------------
# B. 데스크톱 1280×800
# ---------------------------------------------------------------------------
def part_b_desktop(browser, base):
    print("\n== B. 데스크톱 1280×800 · 커스텀 증상 13개 ==")
    ctx, page, errs = open_custom(browser, base, {"width": 1280, "height": 800})
    ids = chip_ids(page)
    texts = chip_texts(page)
    check(len(ids) == 13, f"desktop: 1단계 증상 칩 13개 = 기본 6 + 커스텀 7 (실제 {len(ids)})")
    check(all(x in ids for x in ["cthroat", "cnose", "cdryskin", "cdizzy", "cindig", "cheadache", "cinsomnia"]),
          "desktop: 커스텀 증상 7개(목 아픔·코 막힘·피부 건조·어지러움·소화 불량·두통·불면) 표시")
    check(all(x in " ".join(texts) for x in ["목 아픔", "코 막힘", "피부 건조", "어지러움", "소화 불량", "두통", "불면"]),
          f"desktop: 커스텀 증상 문구 표시 — {' / '.join(texts)}")
    rep = layout_report(page)
    assert_layout(rep, "desktop", expect_count=13, expect_rows=2)
    print("   rows:", rep["rowMap"])
    page.screenshot(path=str(OUT / "chips-desktop.png"))

    chip_loc(page, "cthroat").click()
    page.wait_for_timeout(150)
    check(pressed(page, "cthroat") == "true", "desktop: 첫 커스텀 칩(목 아픔) 클릭 → 선택됨")
    check(page.locator("#bundleBtn").is_visible() and "1개 증상으로 상담 시작" in page.locator("#bundleBtn").inner_text(),
          f"desktop: 번들 버튼 표시 — '{page.locator('#bundleBtn').inner_text()}'")
    chip_loc(page, "cinsomnia").click()
    page.wait_for_timeout(150)
    check(pressed(page, "cinsomnia") == "true", "desktop: 마지막 커스텀 칩(불면) 클릭 → 선택됨")
    check("2개 증상으로 상담 시작" in page.locator("#bundleBtn").inner_text(),
          f"desktop: 번들 버튼 개수 갱신 — '{page.locator('#bundleBtn').inner_text()}'")
    rep2 = layout_report(page)
    assert_layout(rep2, "desktop(선택 2개·번들 표시)", expect_count=13, expect_rows=2, expect_bundle=True)
    page.screenshot(path=str(OUT / "chips-desktop-selected.png"))
    chip_loc(page, "cthroat").click()
    page.wait_for_timeout(150)
    check(pressed(page, "cthroat") == "false" and pressed(page, "cinsomnia") == "true",
          "desktop: 선택된 칩 다시 클릭 → 해제 · 다른 선택 유지")
    check("1개 증상으로 상담 시작" in page.locator("#bundleBtn").inner_text(),
          "desktop: 해제 후 번들 버튼 1개로 갱신")
    chip_loc(page, "cinsomnia").click()
    page.wait_for_timeout(150)
    check(page.locator("#bundleBtn").is_hidden(), "desktop: 모두 해제 → 번들 버튼 숨김")
    chip_loc(page, "fatigue").click()
    page.wait_for_timeout(150)
    check(pressed(page, "fatigue") == "true", "desktop: 기본 칩(피곤·무기력) 클릭 → 선택됨")
    chip_loc(page, "fatigue").click()
    page.wait_for_timeout(150)
    check(errs == [], f"desktop: 콘솔/페이지 에러 0건 ({errs[:2]})")
    ctx.close()


# ---------------------------------------------------------------------------
# C. 태블릿 1024×768
# ---------------------------------------------------------------------------
def part_c_tablet(browser, base):
    print("\n== C. 태블릿 1024×768 · 커스텀 증상 13개 ==")
    ctx, page, errs = open_custom(browser, base, {"width": 1024, "height": 768})
    rep = layout_report(page)
    assert_layout(rep, "tablet", expect_count=13, expect_rows=2)
    print("   rows:", rep["rowMap"])
    page.screenshot(path=str(OUT / "chips-tablet.png"))
    chip_loc(page, "cdizzy").click()
    page.wait_for_timeout(150)
    check(pressed(page, "cdizzy") == "true", "tablet: 가운데 커스텀 칩(어지러움) 클릭 → 선택됨")
    chip_loc(page, "cinsomnia").click()
    page.wait_for_timeout(150)
    check(pressed(page, "cinsomnia") == "true" and "2개 증상으로 상담 시작" in page.locator("#bundleBtn").inner_text(),
          "tablet: 마지막 칩 클릭 → 선택 · 번들 2개")
    rep2 = layout_report(page)
    assert_layout(rep2, "tablet(선택 2개·번들 표시)", expect_count=13, expect_rows=2, expect_bundle=True)
    check(errs == [], f"tablet: 콘솔/페이지 에러 0건 ({errs[:2]})")
    ctx.close()


# ---------------------------------------------------------------------------
# D. 모바일 390×844 — 1단계·3단계·흐름 전체
# ---------------------------------------------------------------------------
def part_d_mobile(browser, base):
    print("\n== D. 모바일 390×844 · 커스텀 증상 13개 · 생활 패턴 12개 ==")
    ctx, page, errs = open_custom(browser, base, {"width": 390, "height": 844})
    rep = layout_report(page)
    assert_layout(rep, "mobile", expect_count=13, expect_rows=3)
    print("   rows:", rep["rowMap"])
    page.screenshot(path=str(OUT / "chips-mobile.png"))

    chip_loc(page, "cthroat").click()
    page.wait_for_timeout(150)
    check(pressed(page, "cthroat") == "true", "mobile: 첫 커스텀 칩(목 아픔) 클릭 → 선택됨")
    chip_loc(page, "cindig").click()
    page.wait_for_timeout(150)
    check(pressed(page, "cindig") == "true", "mobile: 가운데 커스텀 칩(소화 불량) 클릭 → 선택됨")
    chip_loc(page, "cinsomnia").click()
    page.wait_for_timeout(150)
    check(pressed(page, "cinsomnia") == "true", "mobile: 마지막 커스텀 칩(불면) 클릭 → 선택됨")
    check("3개 증상으로 상담 시작" in page.locator("#bundleBtn").inner_text(),
          f"mobile: 번들 버튼 3개 — '{page.locator('#bundleBtn').inner_text()}'")
    rep2 = layout_report(page)
    assert_layout(rep2, "mobile(선택 3개·번들 표시)", expect_count=13, expect_rows=3, expect_bundle=True)
    page.screenshot(path=str(OUT / "chips-mobile-selected.png"))

    chip_loc(page, "cinsomnia").click()
    chip_loc(page, "cindig").click()
    chip_loc(page, "cthroat").click()
    page.wait_for_timeout(150)
    check(page.locator("#bundleBtn").is_hidden(), "mobile: 선택 모두 해제 → 번들 버튼 숨김")
    chip_loc(page, "fatigue").click()
    page.wait_for_selector("#bundleBtn:not([hidden])", timeout=5000)
    page.wait_for_timeout(120)
    page.click("#bundleBtn")
    page.wait_for_timeout(1800)
    page.wait_for_function(IDLE, timeout=30000)
    page.wait_for_timeout(250)
    rep3 = layout_report(page)
    check(rep3["chipCount"] == 5, f"mobile 2단계: 기간 칩 5개 (실제 {rep3['chipCount']})")
    assert_layout(rep3, "mobile 2단계 기간 칩")
    chip_loc(page, "days").click()
    page.wait_for_timeout(1700)
    page.wait_for_function(IDLE, timeout=30000)
    page.wait_for_timeout(250)
    pids = chip_ids(page)
    check(len(pids) == 12, f"mobile 3단계: 생활 패턴 칩 12개 = 기본 6 + 커스텀 6 (실제 {len(pids)})")
    rep4 = layout_report(page)
    assert_layout(rep4, "mobile 3단계 생활 패턴 12개", expect_count=12, expect_rows=3)
    print("   stage3 rows:", rep4["rowMap"])
    page.screenshot(path=str(OUT / "chips-mobile-stage3.png"))
    chip_loc(page, "pstress").click()
    page.wait_for_timeout(1700)
    page.wait_for_function(IDLE, timeout=30000)
    page.wait_for_timeout(250)
    rep5 = layout_report(page)
    check(rep5["chipCount"] == 5, f"mobile 4단계: 안전 확인 칩 5개 (실제 {rep5['chipCount']})")
    assert_layout(rep5, "mobile 4단계 안전 확인 칩")
    chip_loc(page, "none").click()
    page.wait_for_selector("#bundleBtn:not([hidden])", timeout=10000)
    page.wait_for_function(IDLE, timeout=30000)
    page.wait_for_timeout(150)
    page.click("#bundleBtn")
    page.wait_for_selector("#resultView:not([hidden])", timeout=45000)
    page.wait_for_timeout(700)
    try:
        page.wait_for_selector("#consentModal:not([hidden])", timeout=3000)
        page.click("#consentClose")
        page.wait_for_timeout(200)
    except Exception:  # noqa: BLE001
        pass
    res = page.locator("#resultInner").inner_text()
    check(len(res) > 40, "mobile: 상담 흐름 1→4단계 → 결과 화면 정상 표시 (v26~v32 회귀)")
    check(page.locator("#resultInner .rec-card").count() == 3, "mobile: 결과 화면 추천 수액 3가지 카드 표시 (v34)")
    ow = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
    check(ow["sw"] <= ow["iw"] + 1, f"mobile: 결과 화면 가로 넘침 0 ({ow})")
    page.screenshot(path=str(OUT / "chips-mobile-result.png"))
    check(errs == [], f"mobile: 콘솔/페이지 에러 0건 ({errs[:2]})")
    ctx.close()


# ---------------------------------------------------------------------------
# E. 영어 390×844 (기본 6개 긴 라벨)
# ---------------------------------------------------------------------------
def part_e_english(browser, base):
    print("\n== E. 영어(EN) 390×844 · 기본 6개 긴 라벨 ==")
    ctx, page, errs = new_page(browser, {"width": 390, "height": 844})
    page.goto(base + "/index.html?lang=en&mode=iv")
    wait_chips(page)
    ids = chip_ids(page)
    texts = chip_texts(page)
    check(len(ids) == 6 and "Fatigue·Low energy" in " ".join(texts),
          f"EN: 기본 증상 칩 6개 · 영어 라벨 표시 (실제 {len(texts)})")
    rep = layout_report(page)
    assert_layout(rep, "EN mobile", expect_count=6, expect_rows=2)
    print("   rows:", rep["rowMap"])
    page.screenshot(path=str(OUT / "chips-mobile-en.png"))
    chip_loc(page, "fatigue").click()
    page.wait_for_timeout(150)
    check(pressed(page, "fatigue") == "true"
          and "Start consultation with 1 symptom(s)" in page.locator("#bundleBtn").inner_text(),
          f"EN: 긴 라벨 칩 클릭 → 선택 · 번들 — '{page.locator('#bundleBtn').inner_text()}'")
    check(errs == [], f"EN: 콘솔/페이지 에러 0건 ({errs[:2]})")
    ctx.close()


# ---------------------------------------------------------------------------
# F. 동의서 모달·A4 PNG·확인 자동 저장·중복 방지
# ---------------------------------------------------------------------------
def part_f_consent(browser, base):
    print("\n== F. 동의서 모달·A4 PNG·확인 자동 저장·중복 방지 ==")
    ctx, page, errs = new_page(browser, {"width": 1280, "height": 800})
    page.goto(base + "/index.html?mode=iv")
    wait_chips(page)
    run_default_flow(page)
    open_consent_after_choice(page)
    page.wait_for_selector("#consentModal:not([hidden])", timeout=8000)
    page.wait_for_timeout(350)

    title = page.locator("#consentTitle").inner_text().strip()
    check(title == "비급여 치료 동의서", f"동의서 모달 제목: '{title}'")
    doc_txt = page.locator("#consentDoc").inner_text()
    modal_txt = page.locator("#consentModal").inner_text()
    for needle in ["비급여 치료 동의서", "1. 치료 안내 (비급여)", "2. 주요 주의사항 및 부작용",
                   "3. 확인 및 서명", "위 치료 안내와 주의사항을 안내받았으며 이해했습니다.",
                   "본 비급여 치료를 받는 것에 동의합니다."]:
        check(needle in doc_txt, f"동의서 모달 HTML: '{needle}' 표시")
    for w in CONSENT_BANNED:
        check(w not in doc_txt, f"동의서 모달 HTML: '{w}' 0건")
        check(w not in modal_txt, f"동의서 모달 전체: '{w}' 0건")

    check(page.locator("#consentConfirm").is_visible() and page.locator("#consentConfirm").inner_text().strip() == "확인",
          f"동의서 모달: 메인 버튼 「확인」 — '{page.locator('#consentConfirm').inner_text().strip()}'")
    check(page.locator("#consentConfirm").evaluate("el => getComputedStyle(el).backgroundImage").find("gradient") > -1,
          "동의서 모달: 「확인」 강조(primary) 스타일")
    check(page.locator("#consentArchive").count() == 0, "동의서 모달: 수동 보관함 저장 버튼 제거")
    check(page.locator("#consentPrint").is_visible() and page.locator("#consentPng").is_visible()
          and page.locator("#consentClose2").is_visible(),
          "동의서 모달: 인쇄·PNG·닫기 보조 버튼 유지")

    # 스크린샷 — 동의서 문서 펼쳐서 전체가 보이게
    page.evaluate("""() => { const d = document.querySelector('#consentDoc'); d.dataset.prevMh = d.style.maxHeight || ''; d.style.maxHeight = 'none'; const p = document.querySelector('#consentModal .modal__panel'); p.scrollTop = 0; }""")
    page.wait_for_timeout(200)
    page.screenshot(path=str(OUT / "consent-clean.png"))
    try:
        page.locator("#consentDoc .csdoc").screenshot(path=str(OUT / "consent-doc-full.png"), timeout=5000)
    except Exception as e:  # noqa: BLE001
        print("SKIP consent-doc-full:", e)
    page.evaluate("""() => { const d = document.querySelector('#consentDoc'); d.style.maxHeight = d.dataset.prevMh || ''; }""")
    page.wait_for_timeout(100)

    # A4 PNG — fillText 후킹으로 실제 그려진 글자를 검증
    page.evaluate("""() => {
      if (window.__ftHooked) return;
      window.__ftHooked = true; window.__ft = [];
      const proto = CanvasRenderingContext2D.prototype;
      const orig = proto.fillText;
      proto.fillText = function (t) { try { window.__ft.push(String(t)); } catch (e) {} return orig.apply(this, arguments); };
    }""")
    a4 = page.evaluate("""async () => {
      window.__ft = [];
      const v = { lang: 'ko', clinicName: '수메디 클리닉 (샘플)', dateStr: '2026-12-30', patientName: '홍길동',
        courseName: '활력·피로 회복 코스', components: ['마이어스 칵테일', '비타민 B·C', '마그네슘'],
        packageName: '', amount: '', signatureDataUrl: '', consented: true, agree1: true, agree2: true };
      const cv = await window.IVCONSENT.pngCanvas(v);
      const ctx = cv.getContext('2d');
      const d = ctx.getImageData(0, 0, cv.width, cv.height).data;
      let ink = 0; for (let i = 0; i < d.length; i += 4) { if (d[i] < 200 || d[i + 1] < 200 || d[i + 2] < 200) ink++; }
      return { w: cv.width, h: cv.height, ink: ink, dataUrl: cv.toDataURL('image/png'), texts: window.__ft.slice() };
    }""")
    check(a4["w"] == 1240 and a4["h"] == 1754, f"A4 PNG: 1240×1754 (실제 {a4['w']}×{a4['h']})")
    check(a4["ink"] > 5000, f"A4 PNG: 내용이 그려진 픽셀 존재 (ink={a4['ink']})")
    a4_join = "".join(a4["texts"])
    a4_line = "\n".join(a4["texts"])
    check("비급여 치료 동의서" in a4_join, "A4 PNG: 제목 '비급여 치료 동의서' 표시(fillText)")
    for needle in ["1. 치료 안내 (비급여)", "2. 주요 주의사항 및 부작용", "3. 확인 및 서명",
                   "본 비급여 치료를 받는 것에 동의합니다."]:
        check(needle.replace(" ", "") in a4_join.replace(" ", ""), f"A4 PNG: '{needle}' 표시(fillText)")
    for w in CONSENT_BANNED:
        check(w not in a4_join and w not in a4_line, f"A4 PNG: '{w}' 0건")
    b64 = a4["dataUrl"].split(",", 1)[1]
    (OUT / "consent-a4.png").write_bytes(base64.b64decode(b64))

    # ---- 확인 자동 저장 → 검증 ----
    check(len(archive_list(page)) == 0, "확인 전: 태블릿 보관함 0건")
    page.click("#consentConfirm")
    ok = wait_toast(page, "필수 동의 항목을 체크해 주세요")
    check(ok and len(archive_list(page)) == 0, "확인(미입력): '필수 동의 항목을 체크해 주세요' 안내 · 저장 0건")

    page.fill("#consentName", "홍길동")
    page.check("#consentAgree1")
    page.check("#consentAgree2")
    page.click("#consentConfirm")
    ok = wait_toast(page, "서명 패드에 서명해 주세요")
    check(ok and len(archive_list(page)) == 0, "확인(서명 전): '서명 패드에 서명해 주세요' 안내 · 저장 0건")
    ink = sign_pad(page)
    check(ink > 30, f"서명 패드: 서명 입력됨 (ink pixels={ink})")
    check("홍길동" in page.locator("#consentDoc").inner_text(), "동의서 미리보기: 입력한 환자 성명 표시")
    try:
        page.wait_for_selector("#toast", state="hidden", timeout=4000)
    except Exception:  # noqa: BLE001
        pass
    page.evaluate("() => { const p = document.querySelector('#consentModal .modal__panel'); p.scrollTop = p.scrollHeight; }")
    page.wait_for_timeout(150)
    page.screenshot(path=str(OUT / "consent-buttons.png"))

    # 보조 버튼 — 인쇄
    page.evaluate("() => { window.__printed = 0; window.print = () => { window.__printed++; }; }")
    page.click("#consentPrint")
    page.wait_for_timeout(250)
    check(page.evaluate("() => window.__printed") >= 1, "보조 버튼: '원내 보관용 인쇄' → 인쇄 창 호출")
    check(len(archive_list(page)) == 0, "보조 버튼: 인쇄는 보관함 저장을 만들지 않음")
    # 보조 버튼 — PNG
    page.click("#consentPng")
    ok = wait_toast(page, "보관용 동의서 이미지를 저장했어요")
    check(ok and len(archive_list(page)) == 0, "보조 버튼: '이미지로 저장 (PNG)' → 이미지 저장 안내 · 보관함 저장 아님")

    # 확인 연타 3회 → 정확히 1건
    page.evaluate("() => { const b = document.querySelector('#consentConfirm'); b.click(); b.click(); b.click(); }")
    ok = wait_toast(page, "동의서가 태블릿에 저장됐어요. 감사합니다.")
    check(ok, "확인 클릭: 성공 안내 '동의서가 태블릿에 저장됐어요. 감사합니다.' 표시")
    page.wait_for_selector("#consentModal", state="hidden", timeout=5000)
    page.wait_for_timeout(150)
    rows = archive_list(page)
    check(len(rows) == 1, f"확인 클릭(연타 3회) → 태블릿 보관함 정확히 1건 자동 저장 (실제 {len(rows)})")
    e0 = rows[0] if rows else {}
    check(e0.get("patientName") == "홍길동" and e0.get("consented") is True,
          f"보관함 저장 항목: 환자명·동의 여부 ({e0.get('patientName')} · {e0.get('consented')})")
    check("활력" in str(e0.get("courseName", "")) and len(e0.get("items") or []) >= 1,
          f"보관함 저장 항목: 코스·포함 성분 ({e0.get('courseName')} · {len(e0.get('items') or [])}개)")
    check(str(e0.get("signatureDataUrl", "")).startswith("data:image/png") and len(str(e0.get("signatureDataUrl", ""))) > 500,
          "보관함 저장 항목: 서명 이미지 포함")
    check(e0.get("clinic") == "default" and str(e0.get("dateStr", "")).count("-") == 2,
          f"보관함 저장 항목: 병원·날짜 ({e0.get('clinic')} · {e0.get('dateStr')})")

    # 다시 열어 같은 동의서 확인 → 중복 저장 방지
    page.click("#openConsent")
    page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(350)
    check(page.input_value("#consentName") == "홍길동", "동의서 재열기: 입력값 유지")
    page.click("#consentConfirm")
    ok = wait_toast(page, "이미 저장된 동의서예요")
    check(ok, "같은 동의서 다시 확인: '이미 저장된 동의서예요.' 안내")
    page.wait_for_selector("#consentModal", state="hidden", timeout=5000)
    page.wait_for_timeout(150)
    rows2 = archive_list(page)
    check(len(rows2) == 1, f"같은 동의서 다시 확인 → 중복 저장 0건 (보관함 {len(rows2)}건)")
    check(errs == [], f"동의서: 콘솔/페이지 에러 0건 ({errs[:2]})")
    ctx.close()


# ---------------------------------------------------------------------------
# G. 배합금기 경고 유지 (패키지 모달·결과·80mm 접수표)
# ---------------------------------------------------------------------------
def part_g_mixing(browser, base):
    print("\n== G. 배합금기 경고 유지 (패키지 모달·결과·80mm 접수표) ==")
    ctx, page, errs = new_page(browser, {"width": 1280, "height": 800})
    page.goto(base + "/index.html?mode=iv")
    wait_chips(page)
    page.click("#openPackages")
    page.wait_for_selector("#packagesModal:not([hidden]) #pkgGrid .pkg-card", state="visible", timeout=5000)
    page.wait_for_timeout(250)
    modal_txt = page.locator("#packagesModal").inner_text()
    check(ATP_TEXT in modal_txt, "패키지 모달: ATP+미네랄 배합금기 문구 유지 (v29)")
    check(GSH_TEXT in modal_txt, "패키지 모달: 글루타치온+치옥트산 배합금기 문구 유지 (v30)")
    check(modal_txt.count("배합금기 주의") >= 3,
          f"패키지 모달: '배합금기 주의' 각주 3개 이상 ({modal_txt.count('배합금기 주의')})")
    page.click("#pkgClose")
    page.wait_for_timeout(200)

    # 기본 피부 상담 → 글루타치온+티옥트산 코스
    run_default_flow(page, "skin", "dry")
    open_consent_after_choice(page)
    page.wait_for_selector("#consentModal:not([hidden])", timeout=8000)
    page.wait_for_timeout(300)
    cdoc_txt = page.locator("#consentDoc").inner_text()
    check("배합금기" not in cdoc_txt and "혼합 금지" not in cdoc_txt,
          "배합금기 코스라도 동의서 모달에는 배합금기 문구 0건")
    check("글루타치온" in cdoc_txt and "티옥트산" in cdoc_txt,
          "동의서 포함 성분에는 선택한 코스 성분 그대로 표시")
    page.click("#consentClose")
    page.wait_for_timeout(200)
    res = page.locator("#resultInner").inner_text()
    check(GSH_TEXT in res and page.locator('#resultInner [data-mix="glutathioneThioctic"]').count() >= 2,
          "결과 화면: 글루타치온+치옥트산 배합금기 경고 유지 (v30)")
    rc = receipt_text(page)
    check(GSH_SHORT in rc and page.locator('#receiptOut [data-mix="glutathioneThioctic"]').count() == 1,
          "80mm 접수표: 글루타치온+치옥트산 배합금기 경고 유지")
    check(errs == [], f"배합금기 회귀: 콘솔/페이지 에러 0건 ({errs[:2]})")
    ctx.close()


# ---------------------------------------------------------------------------
# H. 패키지 선택 바 — 동의서 작성 · 접수표 출력
# ---------------------------------------------------------------------------
def pkg_bar_report(page):
    return page.evaluate("""() => {
      const bar = document.querySelector('#pkgBar');
      const r = bar.getBoundingClientRect();
      const btns = Array.from(bar.querySelectorAll('button')).map(b => {
        const br = b.getBoundingClientRect();
        return { id: b.id, text: (b.textContent || '').trim(), left: br.left, right: br.right, top: br.top, bottom: br.bottom, w: br.width, h: br.height };
      });
      return { vw: window.innerWidth, vh: window.innerHeight, scrollW: bar.scrollWidth, clientW: bar.clientWidth,
               docScrollW: document.documentElement.scrollWidth, left: r.left, right: r.right, top: r.top, bottom: r.bottom, btns: btns };
    }""")


def part_h_packages(browser, base):
    print("\n== H. 패키지 선택 바 — 동의서 작성 · 접수표 출력 ==")
    ctx, page, errs = new_page(browser, {"width": 1280, "height": 800})
    page.goto(base + "/index.html?mode=iv")
    wait_chips(page)
    page.click("#openPackages")
    page.wait_for_selector("#packagesModal:not([hidden]) #pkgGrid .pkg-card", state="visible", timeout=5000)
    page.wait_for_timeout(250)
    check(page.locator("#pkgConsent").count() == 0 and page.locator("#pkgReceipt").count() == 0,
          "패키지 미선택: 실행 버튼 없음 (닫기만)")
    page.click('#pkgGrid .pkg-card[data-no="01"]')
    page.wait_for_timeout(250)
    bar_txt = page.locator("#pkgBar").inner_text()
    check(page.locator("#pkgConsent").is_visible() and page.locator("#pkgReceipt").is_visible(),
          "01 선택: 동의서 작성 · 접수표 출력 버튼 표시")
    check("동의서 작성" in bar_txt and "접수표 출력" in bar_txt,
          f"선택 바 라벨: 동의서 작성 · 접수표 출력 — '{bar_txt.splitlines()[-1][:70]}'")
    check(page.locator("#pkgClear").is_visible() and page.locator("#pkgDone").is_visible(),
          "선택 해제 · 닫기 버튼 유지")
    rep = pkg_bar_report(page)
    bad = [b["text"] for b in rep["btns"] if b["left"] < -0.5 or b["right"] > rep["vw"] + 0.5]
    check(rep["scrollW"] <= rep["clientW"] + 1 and not bad,
          f"desktop: 선택 바 가로 넘침 0 · 버튼 4개 viewport 안 (scrollW {rep['scrollW']} <= {rep['clientW']}, 넘침 {bad})")
    check(len(rep["btns"]) == 5, f"desktop: 선택 바 버튼 5개 (v34 58mm 저장 포함 · 실제 {len(rep['btns'])})")
    page.screenshot(path=str(OUT / "packages-actions.png"))

    # ---- 접수표 출력 ----
    page.evaluate("() => { window.__printed = 0; window.print = () => { window.__printed++; }; }")
    page.click("#pkgReceipt")
    page.wait_for_timeout(250)
    rc = page.locator("#receiptOut").evaluate("el => el.textContent")
    check(page.evaluate("() => window.__printed") == 1, "접수표 출력 클릭 → 인쇄 창 호출")
    check("내맘대로 10" in rc, "패키지 접수표: 패키지명 '내맘대로 10' 표시")
    check("선택 10회" in rc, "패키지 접수표: 횟수 '선택 10회' 표시")
    check("글루타치온" in rc and "ATP" in rc and "미네랄5" in rc, "패키지 접수표: 포함 성분 표시")
    check(ATP_SHORT in rc and GSH_SHORT in rc, "패키지 접수표: 원내 의료진용 배합금기 경고 2종 표시")
    check(page.locator('#receiptOut [data-mix="atpMineral"]').count() == 1
          and page.locator('#receiptOut [data-mix="glutathioneThioctic"]').count() == 1,
          "패키지 접수표: data-mix 경고 블록 2종")
    check(page.locator("#packagesModal").is_visible(), "접수표 출력 후 패키지 모달 유지(동의서 버튼 계속 사용 가능)")

    # ---- 동의서 작성 ----
    page.click("#pkgConsent")
    page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(350)
    check(page.locator("#packagesModal").is_hidden(), "동의서 작성 클릭 → 패키지 모달 닫힘")
    title = page.locator("#consentTitle").inner_text().strip()
    check(title == "비급여 치료 동의서", f"패키지 동의서 제목: '{title}'")
    doc = page.locator("#consentDoc").inner_text()
    check("내맘대로 10" in doc and "선택 10회" in doc, "패키지 동의서: 패키지명·횟수 표시")
    check("글루타치온" in doc and "ATP" in doc and "미네랄5" in doc, "패키지 동의서: 포함 성분 표시")
    check("1. 치료 안내 (비급여)" in doc and "2. 주요 주의사항 및 부작용" in doc and "3. 확인 및 서명" in doc,
          "패키지 동의서: 1. 치료 안내 · 2. 주요 주의사항 · 3. 확인 및 서명")
    for w in PKG_CONSENT_BANNED:
        check(w not in doc, f"패키지 동의서: '{w}' 0건")
    page.screenshot(path=str(OUT / "packages-consent.png"))

    check(len(archive_list(page)) == 0, "패키지 동의서: 확인 전 보관함 0건")
    page.fill("#consentName", "김패키지")
    page.check("#consentAgree1")
    page.check("#consentAgree2")
    sign_pad(page)
    page.click("#consentConfirm")
    ok = wait_toast(page, "동의서가 태블릿에 저장됐어요. 감사합니다.")
    check(ok, "패키지 동의서 확인: 저장 성공 안내")
    page.wait_for_selector("#consentModal", state="hidden", timeout=5000)
    page.wait_for_timeout(150)
    rows = archive_list(page)
    check(len(rows) == 1, f"패키지 동의서 확인 → 보관함 1건 자동 저장 (실제 {len(rows)})")
    e0 = rows[0] if rows else {}
    check("내맘대로 10" in str(e0.get("courseName", "")) and "선택 10회" in str(e0.get("courseName", "")),
          f"패키지 저장 항목: 패키지명·횟수 ({e0.get('courseName')})")
    check(len(e0.get("items") or []) >= 3, f"패키지 저장 항목: 포함 성분 {len(e0.get('items') or [])}개")
    check(str(e0.get("signatureDataUrl", "")).startswith("data:image/png"), "패키지 저장 항목: 서명 포함")
    check(errs == [], f"패키지 실행: 콘솔/페이지 에러 0건 ({errs[:2]})")
    ctx.close()

    # ---- 모바일 390px: 선택 바 버튼 줄바꿈 · 가로 넘침 0 ----
    print("\n== H-2. 모바일 390×844 패키지 선택 바 ==")
    ctxm, pagem, errsm = new_page(browser, {"width": 390, "height": 844})
    pagem.goto(base + "/index.html?mode=iv")
    wait_chips(pagem)
    pagem.click("#openPackages")
    pagem.wait_for_selector("#packagesModal:not([hidden]) #pkgGrid .pkg-card", state="visible", timeout=5000)
    pagem.wait_for_timeout(250)
    pagem.click('#pkgGrid .pkg-card[data-no="01"]')
    pagem.wait_for_timeout(250)
    repm = pkg_bar_report(pagem)
    badm = [b["text"] for b in repm["btns"] if b["left"] < -0.5 or b["right"] > repm["vw"] + 0.5]
    check(repm["scrollW"] <= repm["clientW"] + 1 and not badm,
          f"mobile: 선택 바 가로 넘침 0 (scrollW {repm['scrollW']} <= {repm['clientW']}, 넘침 {badm})")
    check(repm["docScrollW"] <= repm["vw"] + 1, f"mobile: 문서 가로 넘침 0 ({repm['docScrollW']} <= {repm['vw']})")
    check(len(repm["btns"]) == 5 and all(b["w"] > 24 and b["h"] > 24 for b in repm["btns"]),
          f"mobile: 선택 바 버튼 4개 모두 표시 ({[(b['text'], round(b['w']), round(b['h'])) for b in repm['btns']]})")
    check(all(b["bottom"] <= repm["vh"] + 0.5 for b in repm["btns"]),
          "mobile: 선택 바 버튼 하단 viewport 안")
    pagem.screenshot(path=str(OUT / "packages-actions-mobile.png"))
    pagem.evaluate("() => { window.__printed = 0; window.print = () => { window.__printed++; }; }")
    pagem.click("#pkgReceipt")
    pagem.wait_for_timeout(250)
    rcm = pagem.locator("#receiptOut").evaluate("el => el.textContent")
    check("내맘대로 10" in rcm and "선택 10회" in rcm and ATP_SHORT in rcm and GSH_SHORT in rcm,
          "mobile: 접수표 출력 → 패키지명·횟수·배합금기 경고")
    pagem.click("#pkgConsent")
    pagem.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
    pagem.wait_for_timeout(300)
    check("내맘대로 10" in pagem.locator("#consentDoc").inner_text()
          and "선택 10회" in pagem.locator("#consentDoc").inner_text(),
          "mobile: 동의서 작성 → 패키지명·횟수 표시")
    owm = pagem.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
    check(owm["sw"] <= owm["iw"] + 1, f"mobile: 동의서 모달 가로 넘침 0 ({owm})")
    check(errsm == [], f"mobile 패키지: 콘솔/페이지 에러 0건 ({errsm[:2]})")
    ctxm.close()

    # ---- 4개 국어 라벨 ----
    print("\n== H-3. 패키지 실행 버튼 라벨 4개 국어 ==")
    for lang in ("en", "ja", "zh"):
        ctxl, pagel, errsl = new_page(browser, {"width": 1280, "height": 800})
        pagel.goto(base + "/index.html?mode=iv&lang=" + lang)
        wait_chips(pagel)
        pagel.click("#openPackages")
        pagel.wait_for_selector("#packagesModal:not([hidden]) #pkgGrid .pkg-card", state="visible", timeout=5000)
        pagel.wait_for_timeout(200)
        pagel.click('#pkgGrid .pkg-card[data-no="01"]')
        pagel.wait_for_timeout(200)
        c_lbl, r_lbl = PKG_ACTION_LABELS[lang]
        got = (pagel.locator("#pkgConsent").inner_text().strip(), pagel.locator("#pkgReceipt").inner_text().strip())
        check(got == (c_lbl, r_lbl), f"i18n[{lang}]: 패키지 실행 버튼 라벨 {got}")
        check(errsl == [], f"i18n[{lang}]: 콘솔/페이지 에러 0건 ({errsl[:2]})")
        ctxl.close()


def main():
    part_a_static()
    httpd, base = serve(ROOT)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        part_b_desktop(browser, base)
        part_c_tablet(browser, base)
        part_d_mobile(browser, base)
        part_e_english(browser, base)
        part_f_consent(browser, base)
        part_g_mixing(browser, base)
        part_h_packages(browser, base)
        browser.close()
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
