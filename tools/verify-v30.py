"""v30 검증 — 배합금기: 글루타치온(백옥) + 치옥트산·티옥트산(신데렐라) 혼합 금지 → 별도 라인 분리 투여.

A. 정적 점검 — sw.js CACHE iv-care-v30, config.js·Code.gs·server-v25 무수정,
   core.js 규칙/문구, index.html 각주·카드·접수표, i18n 4개 국어 키, consent-doc 4개 국어, admin 경고
B. core.js 로직 (브라우저에서 직접 호출)
   - 글루타치온+치옥트산 함께 → 감지 / 단독 → 오탐지 없음 / 별칭·4개 국어 표기·제품 id 매칭
   - 두 규칙(ATP+미네랄 · 글루타치온+치옥트산) 동시 감지
   - buildPlan: 기본 코스(피부=4번 글루타치온+티옥트산) 감지 · 숙취 코스(글루타치온만) 오탐지 없음
   - v29 ATP+미네랄 규칙 회귀 유지
C. 기본 데이터 KO 화면
   - 맞춤 수액 프로그램: 기존 치옥트산+비타민C · ATP+미네랄 각주 유지 + 새 글루타치온+치옥트산 각주 상시
   - 패키지 01(두 규칙 모두 해당) 카드·선택 바 경고 2종 / 02·03은 경고 없음
   - 피부 상담(기본 4번 코스) → 결과·접수표·동의서 경고 / 숙취 상담(글루타치온만) → 오탐지 0
D. 커스텀 데이터 KO (피로 코스 = 글루타치온[백옥] + 티옥트산[신데렐라] + 비타민 B군)
   - 결과 화면: 핵심 문구·배합금기 note·1순위 카드 pill·요약 패널 표시
   - 80mm 접수표: `배합금기: 글루타치온 + 치옥트산(티옥트산) 혼합 금지 → 별도 라인 분리 투여` + 필수 확인
   - 네모닉 80×80 캔버스: 실제 그린 글자에 배합금기 문구 포함
   - 요약 복사: 배합금기 줄 포함 / 동의서: 새 sec3d + 기존 sec3a·sec3c 유지 (HTML·PNG)
E. 커스텀 데이터 단독 성분(글루타치온만 / 치옥트산만) → 오탐지 0 · ATP+미네랄 회귀 · 두 규칙 동시(2건)
F. EN 결과 화면·접수표·동의서 다국어 문구
G. admin.html — 정적 안내 각주 + 패키지 01 경고 2종 + 코스 토글 즉시 갱신
H. 모바일 390px 가로 넘침 0 · 콘솔/페이지 에러 0

usage: LD_LIBRARY_PATH=/workspace/.libdeps/root/usr/lib/x86_64-linux-gnu \\
       python3 tools/verify-v30.py [out_dir]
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
ROOT = pathlib.Path(tempfile.mkdtemp(prefix="ivc-v30-"))
for _f in SRC_ROOT.iterdir():
    if _f.is_file():
        shutil.copy2(_f, ROOT / _f.name)
(ROOT / "config.js").write_text("window.IVC_CONFIG = { syncUrl: '' };\n", encoding="utf-8")
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path("/workspace/work/verify-v30")
OUT.mkdir(parents=True, exist_ok=True)

V29_REF = "ab4ba34"
IDLE = "() => { const i = document.querySelector('#inp'); return !!i && !i.disabled; }"

# --- v30: 글루타치온 + 치옥트산(티옥트산) ---
GSH_TEXT = ("글루타치온(백옥)과 치옥트산(티옥트산·신데렐라)은 혼합 금지예요. "
            "한 수액에 섞지 않고 별도 라인으로 따로 맞으셔야 합니다.")
GSH_SHORT = "배합금기: 글루타치온 + 치옥트산(티옥트산) 혼합 금지 → 별도 라인 분리 투여"
GSH_TITLE = "배합금기 — 글루타치온 + 치옥트산(티옥트산)"
GSH_CONSENT = "글루타치온(백옥)과 치옥트산(티옥트산·신데렐라)은 한 수액에 섞지 않고 별도 라인으로 분리하여 투여합니다."
EN_GSH_TEXT = "Glutathione (White Jade) and thioctic acid (Cinderella) must not be mixed."
EN_GSH_SHORT = "Mixing warning: no glutathione + thioctic acid combination → give on a separate line"
EN_GSH_CONSENT = "Glutathione (White Jade) and thioctic acid (Cinderella) are not mixed in the same IV"

# --- v29 회귀: ATP + 미네랄 계열 ---
KO_TEXT = ("ATP 성분과 미네랄 계열(마그네슘·미네랄5·미네랄9 등)은 혼합 금지예요. "
           "한 수액에 섞지 않고 별도 라인으로 따로 맞으셔야 합니다.")
KO_SHORT = "배합금기: ATP + 미네랄 계열 혼합 금지 → 별도 라인 분리 투여"
KO_TITLE = "배합금기 — ATP + 미네랄 계열"
KO_CONSENT = "ATP 성분과 미네랄 계열(마그네슘·미네랄5·미네랄9 등)은 한 수액에 섞지 않고 별도 라인으로 분리하여 투여합니다."
KO_CON_THIO = "신데렐라(치옥트산)와 비타민C는 한 수액에 섞지 않고 분리하여 단독으로 투여합니다."
KO_SAFE_THIO = "신데렐라(치옥트산)와 비타민C는 한 수액에 섞지 않고 분리해 단독으로 투여해요"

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
    check("var CACHE = 'iv-care-v30';" in sw, "sw.js: CACHE = iv-care-v30")
    check("iv-care-v29" not in sw, "sw.js: iv-care-v29 문자열 없음")
    for name in ("config.js", "Code.gs", "server-v25/ClinicServerV25.gs"):
        try:
            head = git_show(V29_REF, name)
            now = (SRC_ROOT / name).read_text(encoding="utf-8")
            check(head == now, f"{name}: v29 대비 변경 없음 — Apps Script 재배포 불필요")
        except Exception as e:  # noqa: BLE001
            print(f"SKIP {name} 비교 불가: {e}")

    core = (SRC_ROOT / "core.js").read_text(encoding="utf-8")
    idx = (SRC_ROOT / "index.html").read_text(encoding="utf-8")
    i18n = (SRC_ROOT / "i18n.js").read_text(encoding="utf-8")
    cons = (SRC_ROOT / "consent-doc.js").read_text(encoding="utf-8")
    adm = (SRC_ROOT / "admin.html").read_text(encoding="utf-8")

    for needle, label in [
        ("GLUTATHIONE_NAME_RE", "core.js: 글루타치온 성분명 매칭 정규식"),
        ("THIOCTIC_NAME_RE", "core.js: 치옥트산(티옥트산) 성분명 매칭 정규식"),
        ("glutathioneThioctic", "core.js: glutathioneThioctic 규칙 id"),
        ("isGlutathioneIngredient", "core.js: isGlutathioneIngredient()"),
        ("isThiocticIngredient", "core.js: isThiocticIngredient()"),
        ("function mixingIssues(items, products)", "core.js: mixingIssues() 감지 함수"),
        (GSH_TEXT, "core.js: 글루타치온 핵심 한국어 문구 그대로 내장"),
        (GSH_SHORT, "core.js: 글루타치온 접수표용 간결 문구 내장"),
        ("glutathione: gsh.slice(), thioctic: thioctic.slice()", "core.js: 감지 성분 목록 기록"),
        ("isGlutathioneIngredient: isGlutathioneIngredient", "core.js: IVCORE.isGlutathioneIngredient export"),
        ("isThiocticIngredient: isThiocticIngredient", "core.js: IVCORE.isThiocticIngredient export"),
        # v29 회귀
        ("ATP_NAME_RE", "core.js(v29 유지): ATP 성분명 매칭 정규식"),
        ("MINERAL_NAME_RE", "core.js(v29 유지): 미네랄 계열 매칭 정규식"),
        (KO_TEXT, "core.js(v29 유지): ATP+미네랄 문구"),
        (KO_SHORT, "core.js(v29 유지): ATP+미네랄 간결 문구"),
        ("mixing: mixingIssues(comps)", "core.js: adaptCourse 최종 구성 기준 감지"),
        ("mixNotes", "core.js: buildPlan 경고 note 생성"),
    ]:
        check(needle in core, label)
    check("아데노신" in core and "트리포스페이트" in core and "magnesium" in core,
          "core.js: ATP 별칭(아데노신·트리포스페이트) · 마그네슘 영문 매칭 포함")
    check("백옥" in core and "신데렐라" in core and "lipoic" in core and "알파리포산" in core,
          "core.js: 글루타치온/치옥트산 별칭(백옥·신데렐라·lipoic·알파리포산) 매칭 포함")

    for needle, label in [
        ("id=\"pkgSafeMix\"", "index.html: ATP+미네랄 상시 각주 요소(v29 유지)"),
        ("id=\"pkgSafeMix2\"", "index.html: 글루타치온+치옥트산 상시 각주 요소"),
        ("id=\"pkgMix2T\"", "index.html: 글루타치온 각주 텍스트 span"),
        (GSH_TEXT, "index.html: 각주 기본값에 글루타치온 핵심 문구"),
        ("T('pkgMixT2')", "index.html: 글루타치온 각주 다국어 키 사용"),
        ("function mixShort(rule)", "index.html: 규칙별 간결 문구 조회 helper"),
        ("function noteMixRule(n)", "index.html: note → 배합금기 규칙 id helper"),
        ("var mixHtml = mixList.map", "index.html: 패키지 카드 규칙별 경고 렌더"),
        ("var pickMixHtml = pickMix.map", "index.html: 선택 바 규칙별 경고 렌더"),
        ("p.mixing.map(function (m)", "index.html: 결과 1순위 카드 규칙별 pill"),
        ("s.mixing.map(function (m)", "index.html: 결과 보조 카드 규칙별 pill"),
        ("var mr = noteMixRule(n);", "index.html: 결과 note · 접수표 data-mix 규칙별 표식"),
        ("n.short || n.text", "index.html: 접수표·네모닉 간결 문구 사용"),
        ("CORE.mixingIssues(p.items)", "index.html: renderPackages 패키지 항목 감지"),
        ("CORE.mixingIssues(pick.items)", "index.html: 선택 바 감지"),
        (KO_SAFE_THIO, "index.html: 기존 치옥트산+비타민C 각주 유지"),
        (KO_TEXT, "index.html: ATP+미네랄 각주 유지"),
    ]:
        check(needle in idx, label)

    check(i18n.count("pkgMixT2:") == 4, f"i18n.js: pkgMixT2 4개 언어 ({i18n.count('pkgMixT2:')})")
    check(i18n.count("mixGlutathioneThioctic:") == 4,
          f"i18n.js: DATA note.mixGlutathioneThioctic 4개 언어 ({i18n.count('mixGlutathioneThioctic:')})")
    check(i18n.count("pkgMixT:") == 4, "i18n.js(v29 유지): pkgMixT 4개 언어")
    check(i18n.count("pkgMixShort:") == 4, "i18n.js(v29 유지): pkgMixShort 4개 언어")
    check(i18n.count("mixAtpMineral:") == 4, "i18n.js(v29 유지): note.mixAtpMineral 4개 언어")
    check(i18n.count("pkgSafeT:") == 4, "i18n.js: 기존 pkgSafeT(치옥트산+비타민C) 4개 언어 유지")

    check(cons.count("sec3d:") == 4, f"consent-doc.js: sec3d 4개 언어 ({cons.count('sec3d:')})")
    check(cons.count("sec3c:") == 4, "consent-doc.js(v29 유지): sec3c 4개 언어")
    check(cons.count("sec3a:") == 4, "consent-doc.js: 기존 sec3a(치옥트산+비타민C) 4개 언어 유지")
    check("esc(t.sec3d)" in cons and "bullet(t.sec3d)" in cons, "consent-doc.js: HTML·PNG 동의서에 sec3d 렌더")

    for needle, label in [
        ("id=\"cfgMixHint\"", "admin.html: 정적 배합금기 안내 각주"),
        ("function mixWarn(items)", "admin.html: 코스·패키지 카드 경고 렌더"),
        ("function refreshMixNear(el, items)", "admin.html: 체크박스 토글 시 경고 즉시 갱신"),
        ("CORE.mixingIssues(items, draft.products)", "admin.html: draft 제품 목록 기준 감지"),
        ("mixWarn(g.items)", "admin.html: 패키지 카드 경고 배치"),
        ("mixWarn(c.components)", "admin.html: 코스 카드 경고 배치"),
        ("list.map(function (m)", "admin.html: 규칙별 경고 전부 렌더"),
    ]:
        check(needle in adm, label)
    check("글루타치온" in adm and "치옥트산" in adm, "admin.html: 안내 각주에 글루타치온·치옥트산 문구")


def part_a_i18n_keys(browser):
    print("== A-2. 4개 국어 사전 키 ==")
    page = browser.new_page()
    page.goto("about:blank")
    page.add_script_tag(path=str(ROOT / "i18n.js"))
    for lang in ("ko", "en", "ja", "zh"):
        t2 = page.evaluate("""(lang) => window.IVI18N.t(lang, 'pkgMixT2')""", lang)
        check(bool(t2) and t2 != "pkgMixT2", f"UI[{lang}].pkgMixT2 존재")
        note = page.evaluate("""(lang) => window.IVI18N.DATA[lang].note.mixGlutathioneThioctic || null""", lang)
        check(bool(note and note.get("title") and note.get("text") and note.get("short")),
              f"DATA[{lang}].note.mixGlutathioneThioctic: title·text·short 존재")
        note29 = page.evaluate("""(lang) => window.IVI18N.DATA[lang].note.mixAtpMineral || null""", lang)
        check(bool(note29 and note29.get("title") and note29.get("text") and note29.get("short")),
              f"DATA[{lang}].note.mixAtpMineral(v29 유지): title·text·short 존재")
        t29 = page.evaluate("""(lang) => window.IVI18N.t(lang, 'pkgMixT')""", lang)
        check(bool(t29) and t29 != "pkgMixT", f"UI[{lang}].pkgMixT(v29 유지) 존재")
    ko = page.evaluate("""() => window.IVI18N.pick('ko', 'note', 'mixGlutathioneThioctic')""")
    check(ko["text"] == GSH_TEXT and ko["short"] == GSH_SHORT and ko["title"] == GSH_TITLE,
          "KO note.mixGlutathioneThioctic: 핵심 문구·간결 문구 그대로")
    check(page.evaluate("""() => window.IVI18N.t('ko', 'pkgMixT2')""") == GSH_TEXT,
          "KO UI.pkgMixT2: 핵심 문구 그대로")
    for lang in ("ja", "zh", "en"):
        t = page.evaluate("""(lang) => window.IVI18N.t(lang, 'pkgMixT2')""", lang)
        check(bool(t) and t != page.evaluate("""() => window.IVI18N.t('ko', 'pkgMixT2')"""),
              f"UI[{lang}].pkgMixT2 번역 존재")
        s = page.evaluate("""(lang) => window.IVI18N.pick(lang, 'note', 'mixGlutathioneThioctic').short""", lang)
        check(bool(s) and s != GSH_SHORT, f"DATA[{lang}].note.mixGlutathioneThioctic.short 번역 존재 ({s[:32]})")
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

    r = mix(["글루타치온 [백옥]", "티옥트산 [신데렐라]"])
    check(len(r) == 1 and r[0]["id"] == "glutathioneThioctic", "감지: 글루타치온[백옥] + 티옥트산[신데렐라] → glutathioneThioctic 1건")
    check(r and r[0]["title"] == GSH_TITLE and r[0]["text"] == GSH_TEXT and r[0]["short"] == GSH_SHORT,
          "감지: 제목·본문·간결 문구 정확")
    check(r and r[0]["glutathione"] == ["글루타치온 [백옥]"] and r[0]["thioctic"] == ["티옥트산 [신데렐라]"],
          "감지: glutathione·thioctic 목록 기록")
    check(r and r[0]["level"] == "strong" and r[0]["noteId"] == "mixGlutathioneThioctic",
          "감지: level=strong · noteId=mixGlutathioneThioctic")

    for items, label in [
        (["글루타치온", "치옥트산"], "글루타치온 + 치옥트산"),
        (["글루타치온", "티옥트산"], "글루타치온 + 티옥트산"),
        (["백옥", "신데렐라"], "백옥 + 신데렐라 별칭"),
        (["glutathione", "thioctic"], "영문 glutathione + thioctic"),
        (["Glutathione", "lipoic acid"], "영문 glutathione + lipoic"),
        (["알파리포산", "글루타치온"], "알파리포산 + 글루타치온"),
        (["치옥트산 주사", "글루타치온 주사"], "부분 표기 제품명"),
        (["p9", "p10"], "제품 id(p9 글루타치온[백옥] · p10 티옥트산[신데렐라])"),
        (["p6", "p10"], "제품 id(p6 글루타치온 · p10 티옥트산[신데렐라])"),
        (["グルタチオン［白玉］", "チオクト酸［シンデレラ］"], "일본어 표기"),
        (["谷胱甘肽［白玉］", "硫辛酸［灰姑娘］"], "중국어 표기"),
    ]:
        rr = mix(items)
        check(len(rr) == 1 and rr[0]["id"] == "glutathioneThioctic", f"감지: {label}")

    # 두 규칙 동시
    both = mix(["ATP", "미네랄5", "글루타치온 [백옥]", "티옥트산 [신데렐라]"])
    check([x["id"] for x in both] == ["atpMineral", "glutathioneThioctic"],
          f"감지: 두 규칙 동시 → atpMineral + glutathioneThioctic ({[x['id'] for x in both]})")

    # v29 회귀
    r29 = mix(["ATP", "미네랄5"])
    check(len(r29) == 1 and r29[0]["id"] == "atpMineral" and r29[0]["title"] == KO_TITLE
          and r29[0]["short"] == KO_SHORT and r29[0]["atp"] == ["ATP"] and r29[0]["minerals"] == ["미네랄5"],
          "v29 회귀: ATP + 미네랄5 → atpMineral 1건 (문구·목록 동일)")
    check(len(mix(["p17", "p14"])) == 1 and len(mix(["ATP", "마그네슘"])) == 1,
          "v29 회귀: 제품 id(p17 ATP · p14 미네랄5) · 마그네슘 매칭")

    # 오탐지 없음
    for only, label in [
        (["글루타치온"], "글루타치온만"), (["글루타치온 [백옥]"], "글루타치온[백옥]만"),
        (["티옥트산 [신데렐라]"], "티옥트산[신데렐라]만"), (["치옥트산"], "치옥트산만"),
        (["신데렐라"], "신데렐라만"), (["백옥"], "백옥만"), (["glutathione"], "glutathione만"),
        (["lipoic acid"], "lipoic acid만"), (["알파리포산"], "알파리포산만"),
        (["글루타치온", "비타민 C"], "글루타치온 + 비타민 C"),
        (["티옥트산", "비타민 C"], "티옥트산 + 비타민 C"),
        (["글루타치온", "마그네슘"], "글루타치온 + 마그네슘"),
        (["글루타치온", "미네랄9"], "글루타치온 + 미네랄9"),
        (["티옥트산", "ATP"], "티옥트산 + ATP"),
        (["티옥트산", "미네랄5"], "티옥트산 + 미네랄5"),
        (["글루타치온", "타우린", "수분·전해질"], "글루타치온 + 타우린 + 수분·전해질"),
        (["ATP", "비타민 B군"], "ATP + 비타민 B군 (v29 오탐지 없음)"),
        (["마그네슘", "비타민 B군"], "마그네슘 + 비타민 B군 (v29 오탐지 없음)"),
        (["미네랄5", "미네랄9"], "미네랄끼리 (v29 오탐지 없음)"),
    ]:
        check(mix(only) == [], f"오탐지 없음: {label}")

    # 기본 데이터 buildPlan
    bp = page.evaluate("""() => {
      const p = window.IVCORE.buildPlan({ conds:['fatigue'], patterns:[], flags:[], safetyUnknown:false }, {});
      return { pname:p.primary.name, comps:p.primary.components, pmix:p.primary.mixing, smix:p.secondary.mixing,
               noteIds:p.notes.map(n => n.id), mixing:p.mixing };
    }""")
    check("마그네슘" in bp["comps"], f"기본 피로 코스 구성: 마그네슘만 ({bp['comps']})")
    check(bp["pmix"] == [] and bp["smix"] == [] and bp["mixing"] == [],
          "기본 데이터 피로 buildPlan: 배합금기 note 0건 (ATP·글루타치온 모두 없음)")

    bskin = page.evaluate("""() => {
      const p = window.IVCORE.buildPlan({ conds:['skin'], patterns:['dry'], flags:[], safetyUnknown:false }, {});
      return { pname:p.primary.name, comps:p.primary.components, pmix:p.primary.mixing.map(m => m.id),
               note:p.notes.filter(n => n.id === 'mixGlutathioneThioctic'),
               noteIds:p.notes.map(n => n.id) };
    }""")
    check("광채·항산화" in bskin["pname"] and bskin["pmix"] == ["glutathioneThioctic"],
          f"기본 데이터 피부 코스(4번): 글루타치온+티옥트산 감지 ({bskin['pname']} · {bskin['comps']})")
    check(len(bskin["note"]) == 1 and bskin["note"][0]["title"] == GSH_TITLE
          and bskin["note"][0]["text"] == GSH_TEXT and bskin["note"][0]["short"] == GSH_SHORT
          and bskin["note"][0]["level"] == "strong",
          "기본 데이터 피부 코스: 강한 경고 note(mixGlutathioneThioctic) 1건 삽입")
    check(bskin["note"] and bskin["note"][0]["courses"] == [bskin["pname"]],
          "기본 데이터 피부 코스: note.courses 에 코스명 기록")

    bhang = page.evaluate("""() => {
      const p = window.IVCORE.buildPlan({ conds:['hangover'], patterns:['drink'], flags:[], safetyUnknown:false }, {});
      return { pname:p.primary.name, comps:p.primary.components, pmix:p.primary.mixing,
               noteIds:p.notes.map(n => n.id), mixing:p.mixing.map(m => m.id) };
    }""")
    check("숙취" in bhang["pname"] and "글루타치온" in bhang["comps"] and bhang["pmix"] == []
          and bhang["mixing"] == [] and bhang["noteIds"].count("mixGlutathioneThioctic") == 0,
          f"기본 데이터 숙취 코스(3번, 글루타치온만): 배합금기 0건 ({bhang['comps']})")

    # 커스텀 데이터: 코스 1 = 글루타치온[백옥] + 티옥트산[신데렐라] + 비타민 B군
    bp2 = page.evaluate("""() => {
      const C = window.IVCORE;
      const prod = JSON.parse(JSON.stringify(C.PRODUCTS));
      const courses = JSON.parse(JSON.stringify(C.COURSES));
      const idOf = n => prod.find(p => p.name === n).id;
      courses[0].components = [idOf('글루타치온 [백옥]'), idOf('티옥트산 [신데렐라]'), idOf('비타민 B군')];
      C.setData({ products: prod, courses });
      const p = C.buildPlan({ conds:['fatigue'], patterns:['sleep'], flags:[], safetyUnknown:false }, {});
      return { pname:p.primary.name, pmix:p.primary.mixing.map(m => m.id),
               note:p.notes.filter(n => n.id === 'mixGlutathioneThioctic'),
               noteIndex:p.notes.findIndex(n => n.id === 'mixGlutathioneThioctic'), comps:p.primary.components };
    }""")
    check(bp2["pmix"] == ["glutathioneThioctic"], f"커스텀 코스(글루타치온+티옥트산): primary.mixing 감지 ({bp2['comps']})")
    check(len(bp2["note"]) == 1 and bp2["note"][0]["title"] == GSH_TITLE and bp2["note"][0]["text"] == GSH_TEXT
          and bp2["note"][0]["short"] == GSH_SHORT and bp2["note"][0]["level"] == "strong" and bp2["noteIndex"] == 0,
          "커스텀 코스: 1순위 강한 경고 note(title·text·short) 1건 삽입")
    check(bp2["note"] and bp2["note"][0]["glutathione"] == ["글루타치온 [백옥]"]
          and bp2["note"][0]["thioctic"] == ["티옥트산 [신데렐라]"],
          "커스텀 코스: note에 감지 성분 목록 포함")

    for only_name, label in [("글루타치온 [백옥]", "글루타치온만"), ("티옥트산 [신데렐라]", "티옥트산만")]:
        res = page.evaluate("""(name) => {
          const C = window.IVCORE;
          const prod = JSON.parse(JSON.stringify(C.PRODUCTS));
          const courses = JSON.parse(JSON.stringify(C.COURSES));
          const idOf = n => prod.find(p => p.name === n).id;
          courses[0].components = [idOf(name), idOf('비타민 B군')];
          C.setData({ products: prod, courses });
          const p = C.buildPlan({ conds:['fatigue'], patterns:['sleep'], flags:[], safetyUnknown:false }, {});
          return { pmix:p.primary.mixing, noteIds:p.notes.map(n => n.id) };
        }""", only_name)
        check(res["pmix"] == [] and "mixGlutathioneThioctic" not in res["noteIds"]
              and "mixAtpMineral" not in res["noteIds"],
              f"커스텀 코스 {label}: 배합금기 note 0건 (오탐지 없음)")

    # v29 커스텀 (ATP+미네랄5) 회귀
    res29 = page.evaluate("""() => {
      const C = window.IVCORE;
      const prod = JSON.parse(JSON.stringify(C.PRODUCTS));
      const courses = JSON.parse(JSON.stringify(C.COURSES));
      const idOf = n => prod.find(p => p.name === n).id;
      courses[0].components = [idOf('ATP'), idOf('미네랄5'), idOf('비타민 B군')];
      C.setData({ products: prod, courses });
      const p = C.buildPlan({ conds:['fatigue'], patterns:['sleep'], flags:[], safetyUnknown:false }, {});
      return { pmix:p.primary.mixing.map(m => m.id), note:p.notes.filter(n => n.id === 'mixAtpMineral') };
    }""")
    check(res29["pmix"] == ["atpMineral"] and len(res29["note"]) == 1 and res29["note"][0]["short"] == KO_SHORT,
          "v29 회귀: 커스텀 코스 ATP+미네랄5 → mixAtpMineral note 유지")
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


def reload_iv(page, base, clinic=None, lang="ko"):
    url = base + "/index.html?lang=" + lang + "&mode=iv"
    if clinic:
        url += "&clinic=" + clinic
    page.goto(url)
    page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
    page.wait_for_function(IDLE, timeout=20000)
    page.wait_for_timeout(300)


def pick_chip_id(page, chip_id):
    c = page.locator(f'#chips .chip[data-chip="{chip_id}"]').first
    c.wait_for(state="visible", timeout=20000)
    page.wait_for_function(IDLE, timeout=30000)
    page.wait_for_timeout(150)
    c.click()


def wait_idle(page, extra=250):
    page.wait_for_function(IDLE, timeout=30000)
    page.wait_for_timeout(extra)


def run_flow(page, cond, pattern):
    pick_chip_id(page, cond)
    page.wait_for_selector("#bundleBtn:not([hidden])", timeout=5000)
    page.wait_for_timeout(120)
    page.click("#bundleBtn")
    page.wait_for_timeout(1800)
    wait_idle(page)
    pick_chip_id(page, "days")
    page.wait_for_timeout(1700)
    wait_idle(page)
    pick_chip_id(page, pattern)
    page.wait_for_timeout(1700)
    wait_idle(page)
    pick_chip_id(page, "none")
    page.wait_for_selector("#bundleBtn:not([hidden])", timeout=10000)
    wait_idle(page, 150)
    page.click("#bundleBtn")
    page.wait_for_selector("#resultView:not([hidden])", timeout=45000)
    page.wait_for_timeout(700)


def run_fatigue(page):
    run_flow(page, "fatigue", "sleep")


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
    check(KO_SAFE_THIO in modal_txt, "패키지 각주: 기존 치옥트산+비타민C 문구 유지")
    check(KO_TEXT in modal_txt, "패키지 각주: ATP+미네랄 핵심 문구 상시 표시 (v29 유지)")
    check(GSH_TEXT in modal_txt, "패키지 각주: 글루타치온+치옥트산 핵심 문구 상시 표시")
    check(modal_txt.count("배합금기 주의") >= 3, f"패키지 각주 제목 '배합금기 주의' 3개 ({modal_txt.count('배합금기 주의')})")

    card01 = page.locator('#pkgGrid .pkg-card[data-no="01"]')
    card02 = page.locator('#pkgGrid .pkg-card[data-no="02"]')
    card03 = page.locator('#pkgGrid .pkg-card[data-no="03"]')
    c01_txt = card01.inner_text()
    check(card01.locator('.pkg-card__mix[data-mix="atpMineral"]').count() == 1 and KO_SHORT in c01_txt,
          "01 내맘대로(미네랄5+ATP): ATP+미네랄 카드 경고 표시")
    check(card01.locator('.pkg-card__mix[data-mix="glutathioneThioctic"]').count() == 1 and GSH_SHORT in c01_txt,
          "01 내맘대로(글루타치온+티옥트산): 글루타치온 카드 경고 표시")
    check(card02.locator(".pkg-card__mix").count() == 0 and "미네랄9" in card02.inner_text(),
          "02 프리미엄(미네랄9만): 카드 경고 없음 (오탐지 없음)")
    check(card03.locator(".pkg-card__mix").count() == 0, "03 안 아파요: 카드 경고 없음")

    card01.click()
    page.wait_for_timeout(200)
    bar = page.locator("#pkgBar").inner_text()
    check(bar.count("⚠️") == 2 and KO_SHORT in bar and GSH_SHORT in bar, "01 선택 바: 배합금기 경고 2종 표시")
    card02.click()
    page.wait_for_timeout(200)
    bar2 = page.locator("#pkgBar").inner_text()
    check(KO_SHORT not in bar2 and GSH_SHORT not in bar2 and "⚠️" not in bar2, "02 선택 바: 경고 없음")
    card01.click()
    page.wait_for_timeout(200)
    page.screenshot(path=str(OUT / "packages-mix.png"))
    page.click("#pkgClose")
    page.wait_for_timeout(150)

    # 피부 상담 → 기본 4번 코스(글루타치온[백옥]+티옥트산[신데렐라]+비타민 C)
    run_flow(page, "skin", "dry")
    res = page.locator("#resultInner").inner_text()
    prim = page.locator("#resultInner .card--primary").inner_text()
    check("광채·항산화" in prim and "글루타치온" in prim and "티옥트산" in prim,
          "기본 피부 상담: 1순위 = 광채·항산화 케어 코스(글루타치온+티옥트산)")
    check(GSH_TEXT in res and GSH_TITLE in res, "기본 피부 상담 결과: 글루타치온 배합금기 문구·제목 노출")
    check(page.locator('#resultInner [data-mix="glutathioneThioctic"]').count() >= 2,
          f"기본 피부 상담 결과: data-mix 표식(pill+note) {page.locator('#resultInner [data-mix=\"glutathioneThioctic\"]').count()}곳")
    check(GSH_SHORT in prim, "기본 피부 상담: 1순위 카드 pill 표시")
    check(GSH_TITLE in page.locator("#resultInner .hv").inner_text(), "기본 피부 상담: hv 주의 사항에 배합금기 표시")
    strong_notes = page.locator("#resultInner .note--strong").all_inner_texts()
    check(any(GSH_TITLE in t and GSH_TEXT in t for t in strong_notes), "기본 피부 상담: '확인해 주세요' 강한 경고 box 표시")
    check(page.locator('#resultInner [data-mix="atpMineral"]').count() == 0 and KO_TEXT not in res,
          "기본 피부 상담: ATP+미네랄 경고 없음 (해당 코스 아님)")

    page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(200)
    cdoc = page.locator("#consentDoc").inner_text()
    check(GSH_CONSENT in cdoc, "기본 피부 상담 동의서: 글루타치온 sec3d 표시")
    check(KO_CON_THIO in cdoc and KO_CONSENT in cdoc, "기본 피부 상담 동의서: 기존 sec3a·sec3c 유지")
    page.click("#consentClose")
    page.wait_for_timeout(200)
    page.screenshot(path=str(OUT / "default-skin-result.png"))
    rc = receipt_text(page)
    check(GSH_SHORT in rc and GSH_TITLE in rc, "기본 피부 상담 80mm 접수표: 글루타치온 배합금기 표시")
    check(page.locator('#receiptOut [data-mix="glutathioneThioctic"]').count() == 1, "기본 접수표: data-mix=\"glutathioneThioctic\" 경고 블록")
    check(KO_SHORT not in rc, "기본 접수표: ATP+미네랄 경고 없음")

    # 숙취 상담 → 기본 3번 코스(글루타치온만) → 오탐지 0
    page.click("#resetTop")
    page.wait_for_timeout(250)
    reload_iv(page, base)
    run_flow(page, "hangover", "drink")
    res2 = page.locator("#resultInner").inner_text()
    prim2 = page.locator("#resultInner .card--primary").inner_text()
    check("숙취" in prim2 and "글루타치온" in prim2, "기본 숙취 상담: 1순위 = 숙취·간 기능 케어 코스(글루타치온)")
    check(page.locator("#resultInner [data-mix]").count() == 0 and GSH_TEXT not in res2 and KO_TEXT not in res2,
          "기본 숙취 상담 결과(글루타치온만): 배합금기 경고 0건 (오탐지 없음)")
    page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(200)
    page.click("#consentClose")
    page.wait_for_timeout(200)
    rc2 = receipt_text(page)
    check(GSH_SHORT not in rc2 and KO_SHORT not in rc2 and "배합금기 —" not in rc2,
          "기본 숙취 상담 접수표: 배합금기 경고 0건")
    check(errs == [], f"기본 데이터: 콘솔/페이지 에러 0건 ({errs[:3]})")
    ctx.close()


# ---------------------------------------------------------------------------
# D. 커스텀 데이터 KO — 글루타치온[백옥] + 티옥트산[신데렐라] + 비타민 B군
# ---------------------------------------------------------------------------
def part_d_custom_ko(browser, base):
    print("\n== D. 커스텀 KO — 피로 코스 = 글루타치온[백옥] + 티옥트산[신데렐라] + 비타민 B군 ==")
    ctx, page, errs = open_page(browser, base, "ko", {"width": 1280, "height": 900})
    seed_custom_data(page, "mixgsh", ["글루타치온 [백옥]", "티옥트산 [신데렐라]", "비타민 B군"])
    goto_clinic(page, base, "mixgsh", "ko")
    run_fatigue(page)

    res = page.locator("#resultInner").inner_text()
    check(GSH_TEXT in res, "결과 화면: 글루타치온 핵심 문구 노출")
    check(GSH_TITLE in res, "결과 화면: 배합금기 note 제목 노출")
    check(page.locator('#resultInner [data-mix="glutathioneThioctic"]').count() >= 2,
          f"결과 화면: data-mix 표식(1순위 카드 pill + 경고 note) {page.locator('#resultInner [data-mix=\"glutathioneThioctic\"]').count()}곳")
    check(page.locator('#resultInner .card--primary .pill--strong').count() >= 1
          and GSH_SHORT in page.locator('#resultInner .card--primary').inner_text(),
          "결과 화면 1순위 카드: 배합금기 pill 표시")
    check(GSH_TITLE in page.locator("#resultInner .hv").inner_text(),
          "접수처·원장님 확인용 요약(hv) 주의 사항에 배합금기 표시")
    strong_notes = page.locator("#resultInner .note--strong").all_inner_texts()
    check(any(GSH_TITLE in t and GSH_TEXT in t for t in strong_notes), "결과 화면 '확인해 주세요' 강한 경고 box 표시")
    check(page.locator('#resultInner [data-mix="atpMineral"]').count() == 0, "결과 화면: ATP+미네랄 경고 없음")

    # 동의서 모달 (결과 진입 시 자동 열림)
    page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(200)
    cdoc = page.locator("#consentDoc").inner_text()
    check(GSH_CONSENT in cdoc, "동의서: 글루타치온 별도 라인 분리 투여 문구(sec3d) 표시")
    check(KO_CON_THIO in cdoc and KO_CONSENT in cdoc, "동의서: 기존 sec3a(치옥트산+비타민C)·sec3c(ATP+미네랄) 유지")
    page.click("#consentClose")
    page.wait_for_timeout(200)
    page.screenshot(path=str(OUT / "custom-result-ko.png"))

    # 동의서 PNG(A4) 캔버스에도 새 sec3d 렌더
    cdraw = page.evaluate("""async () => {
      window.__cdrawn = [];
      const orig = CanvasRenderingContext2D.prototype.fillText;
      CanvasRenderingContext2D.prototype.fillText = function(t, x, y){
        try { window.__cdrawn.push(String(t)); } catch (e) {}
        return orig.apply(this, arguments);
      };
      try {
        const cv = await window.IVCONSENT.pngCanvas({ clinicName:'테스트', dateStr:'2026-12-30', patientName:'홍길동',
          courseName:'활력·피로 회복 코스', components:['글루타치온 [백옥]','티옥트산 [신데렐라]'], lang:'ko' });
        return { w: cv.width, h: cv.height, text: window.__cdrawn.join(''), err: '' };
      } catch (e) { return { w: 0, h: 0, text: window.__cdrawn.join(''), err: String(e) }; }
    }""")
    cflat = cdraw["text"].replace(" ", "")
    check(cdraw["w"] == 1240 and cdraw["h"] == 1754 and not cdraw["err"], "동의서 PNG(A4) 렌더 성공")
    check("글루타치온(백옥)과치옥트산" in cflat and "별도라인" in cflat, "동의서 PNG: 글루타치온 sec3d 렌더 포함")

    rc = receipt_text(page)
    check(GSH_SHORT in rc, "80mm 접수표: 간결 문구 '배합금기: 글루타치온 + 치옥트산(티옥트산) 혼합 금지 → 별도 라인 분리 투여'")
    check("■ 복용·조제 전 필수 확인" in rc and GSH_TITLE in rc, "80mm 접수표: 필수 확인 경고 + 제목")
    check(page.locator('#receiptOut [data-mix="glutathioneThioctic"]').count() == 1, "80mm 접수표: data-mix=\"glutathioneThioctic\" 경고 블록")
    check(KO_SHORT not in rc, "80mm 접수표: ATP+미네랄 문구 없음")

    # 네모닉 캔버스에 실제 그려진 글자 수집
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
    check("배합금기:" in drawn and "글루타치온" in drawn and "치옥트산" in drawn and "별도" in drawn,
          f"네모닉 80×80 캔버스: 간결 배합금기 문구 실제 렌더 ({drawn[-120:]})")
    check(page.evaluate("() => window.__nemoClicked === true"), "네모닉 저장: PNG 다운로드 트리거")
    check("80×80 이미지 저장 완료" in (page.locator("#toast").text_content() or ""), "네모닉 저장: 완료 토스트")

    stxt = open_summary_text(page)
    check(GSH_SHORT in stxt and stxt.count(GSH_SHORT) == 1, "요약 복사: 글루타치온 배합금기 줄 포함 (중복 없음)")

    # 모바일 390px
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(300)
    ov = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
    check(ov["sw"] <= ov["iw"] + 1, f"모바일 390px 결과: 가로 넘침 없음 ({ov['sw']}/{ov['iw']})")
    page.screenshot(path=str(OUT / "custom-result-mobile.png"))
    # 모바일 패키지 모달 (01 카드에 경고 2종)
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
# E. 단독 성분 · v29 회귀 · 두 규칙 동시
# ---------------------------------------------------------------------------
def part_e_single(browser, base):
    print("\n== E. 커스텀 단독 성분 — 오탐지 0 · v29 회귀 · 두 규칙 동시 ==")
    ctx, page, errs = open_page(browser, base, "ko", {"width": 1280, "height": 900})
    seed_custom_data(page, "mixgshonly", ["글루타치온 [백옥]", "비타민 B군"])
    seed_custom_data(page, "mixthioonly", ["티옥트산 [신데렐라]", "비타민 B군"])
    seed_custom_data(page, "mixatp", ["ATP", "미네랄5", "비타민 B군"])
    seed_custom_data(page, "mixboth", ["ATP", "미네랄5", "글루타치온 [백옥]", "티옥트산 [신데렐라]"])

    goto_clinic(page, base, "mixgshonly", "ko")
    run_fatigue(page)
    res = page.locator("#resultInner").inner_text()
    check("글루타치온" in page.locator("#resultInner .card--primary").inner_text(), "글루타치온만 코스: 1순위 구성에 글루타치온 표시")
    check(page.locator("#resultInner [data-mix]").count() == 0 and GSH_TEXT not in res and KO_TEXT not in res,
          "글루타치온만 코스 결과: 배합금기 경고 0건 (오탐지 없음)")
    page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(150)
    page.click("#consentClose")
    page.wait_for_timeout(150)
    rc = receipt_text(page)
    check(GSH_SHORT not in rc and KO_SHORT not in rc, "글루타치온만 코스 접수표: 배합금기 경고 0건")

    page.click("#resetTop")
    page.wait_for_timeout(200)
    goto_clinic(page, base, "mixthioonly", "ko")
    run_fatigue(page)
    res2 = page.locator("#resultInner").inner_text()
    check("티옥트산" in page.locator("#resultInner .card--primary").inner_text(), "치옥트산만 코스: 1순위 구성에 티옥트산 표시")
    check(page.locator("#resultInner [data-mix]").count() == 0 and GSH_TEXT not in res2 and KO_TEXT not in res2,
          "치옥트산만 코스 결과: 배합금기 경고 0건 (오탐지 없음)")
    page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(150)
    page.click("#consentClose")
    page.wait_for_timeout(150)
    rc2 = receipt_text(page)
    check(GSH_SHORT not in rc2 and KO_SHORT not in rc2, "치옥트산만 코스 접수표: 배합금기 경고 0건")

    # v29 회귀: ATP + 미네랄5
    page.click("#resetTop")
    page.wait_for_timeout(200)
    goto_clinic(page, base, "mixatp", "ko")
    run_fatigue(page)
    res29 = page.locator("#resultInner").inner_text()
    check(KO_TEXT in res29 and page.locator('#resultInner [data-mix="atpMineral"]').count() >= 2
          and KO_SHORT in page.locator("#resultInner .card--primary").inner_text(),
          "v29 회귀: ATP+미네랄5 코스 결과 경고 유지")
    check(page.locator('#resultInner [data-mix="glutathioneThioctic"]').count() == 0, "v29 회귀: ATP+미네랄 코스에 글루타치온 경고 없음")
    page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(150)
    page.click("#consentClose")
    page.wait_for_timeout(150)
    rc29 = receipt_text(page)
    check(KO_SHORT in rc29 and GSH_SHORT not in rc29, "v29 회귀: ATP+미네랄 접수표 간결 문구 유지")

    # 두 규칙 동시: ATP + 미네랄5 + 글루타치온 + 티옥트산
    page.click("#resetTop")
    page.wait_for_timeout(200)
    goto_clinic(page, base, "mixboth", "ko")
    run_fatigue(page)
    resb = page.locator("#resultInner").inner_text()
    check(KO_TEXT in resb and GSH_TEXT in resb and KO_TITLE in resb and GSH_TITLE in resb,
          "두 규칙 동시: 결과에 ATP+미네랄 · 글루타치온 문구·제목 모두 노출")
    check(page.locator('#resultInner [data-mix="atpMineral"]').count() >= 2
          and page.locator('#resultInner [data-mix="glutathioneThioctic"]').count() >= 2,
          "두 규칙 동시: data-mix 표식 각각 2곳 이상")
    prim = page.locator("#resultInner .card--primary").inner_text()
    check(KO_SHORT in prim and GSH_SHORT in prim, "두 규칙 동시: 1순위 카드 pill 2종 표시")
    page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(150)
    page.click("#consentClose")
    page.wait_for_timeout(150)
    rcb = receipt_text(page)
    check(KO_SHORT in rcb and GSH_SHORT in rcb
          and page.locator('#receiptOut [data-mix="atpMineral"]').count() == 1
          and page.locator('#receiptOut [data-mix="glutathioneThioctic"]').count() == 1,
          "두 규칙 동시: 80mm 접수표에 두 경고 블록 모두 표시")
    stxt = open_summary_text(page)
    check(KO_SHORT in stxt and GSH_SHORT in stxt and stxt.count(KO_SHORT) == 1 and stxt.count(GSH_SHORT) == 1,
          "두 규칙 동시: 요약 복사에 두 간결 문구 모두 1번씩 포함")
    check(errs == [], f"단독·회귀·동시: 콘솔/페이지 에러 0건 ({errs[:3]})")
    ctx.close()


# ---------------------------------------------------------------------------
# F. EN 다국어 결과·접수표·동의서
# ---------------------------------------------------------------------------
def part_f_en(browser, base):
    print("\n== F. EN 다국어 — 결과·접수표·동의서 ==")
    ctx, page, errs = open_page(browser, base, "en", {"width": 1280, "height": 900})
    seed_custom_data(page, "mixen", ["글루타치온 [백옥]", "티옥트산 [신데렐라]", "비타민 B군"])
    goto_clinic(page, base, "mixen", "en")
    run_fatigue(page)
    res = page.locator("#resultInner").inner_text()
    check(EN_GSH_TEXT in res, "EN 결과: 영문 글루타치온 배합금기 문구 노출")
    check(EN_GSH_SHORT in res, "EN 결과: 영문 간결 문구(카드 pill) 노출")
    check(KO_TEXT not in res and KO_SHORT not in res and GSH_TEXT not in res,
          "EN 결과: 한국어 배합금기 문구 섞임 없음")
    page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(200)
    cdoc = page.locator("#consentDoc").inner_text()
    check(EN_GSH_CONSENT in cdoc, "EN 동의서: 영문 sec3d 노출")
    check("Cinderella (thioctic acid) and vitamin C" in cdoc, "EN 동의서: 기존 치옥트산+비타민C 유지")
    check("ATP and mineral ingredients (magnesium" in cdoc, "EN 동의서: ATP+미네랄 sec3c 유지")
    page.click("#consentClose")
    page.wait_for_timeout(200)
    rc = receipt_text(page)
    check(EN_GSH_SHORT in rc, "EN 80mm 접수표: 영문 간결 문구 노출")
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
    ht = hint.inner_text() if hint.count() else ""
    check(hint.count() == 1 and "배합금기" in ht and "글루타치온" in ht and "치옥트산" in ht and "별도 라인 분리 투여" in ht,
          "admin: 정적 배합금기 안내 각주(두 규칙 모두) 표시")
    page.evaluate("() => document.querySelectorAll('#courseFields details').forEach(d => d.open = true)")
    page.wait_for_timeout(150)

    p0a = page.locator('#courseFields details[data-key="packages0"] .cfg-mix[data-mix="atpMineral"]')
    p0g = page.locator('#courseFields details[data-key="packages0"] .cfg-mix[data-mix="glutathioneThioctic"]')
    check(p0a.count() == 1 and KO_SHORT in p0a.inner_text(), "admin: 패키지 01(미네랄5+ATP) ATP+미네랄 경고")
    check(p0g.count() == 1 and GSH_SHORT in p0g.inner_text(), "admin: 패키지 01(글루타치온+티옥트산) 글루타치온 경고")
    check(page.locator('#courseFields details[data-key="packages0"] .cfg-mix').count() == 2,
          "admin: 패키지 01 경고 2개")
    p2 = page.locator('#courseFields details[data-key="packages1"] .cfg-mix').count()
    p3 = page.locator('#courseFields details[data-key="packages2"] .cfg-mix').count()
    check(p2 == 0 and p3 == 0, "admin: 패키지 02(미네랄9만)·03(없음) 경고 없음")
    c0 = page.locator('#courseFields details[data-key="courses0"] .cfg-mix').count()
    check(c0 == 0, "admin: 기본 코스 1(마그네슘만) 경고 없음")
    c3g = page.locator('#courseFields details[data-key="courses3"] .cfg-mix[data-mix="glutathioneThioctic"]')
    check(c3g.count() == 1 and GSH_SHORT in c3g.inner_text(),
          "admin: 기본 코스 4(광채·항산화 = 글루타치온+티옥트산) 글루타치온 경고 표시")
    check(page.locator('#courseFields details[data-key="courses3"] .cfg-mix').count() == 1,
          "admin: 기본 코스 4 경고 1개(ATP+미네랄 없음)")

    # 코스 1 에 ATP 체크 → 경고 표시 / 해제 → 제거 (v29 회귀)
    atp_chk = page.locator('#courseFields details[data-key="courses0"] input[data-c="courses.0.components"][value="p17"]')
    atp_chk.check()
    page.wait_for_timeout(200)
    c1 = page.locator('#courseFields details[data-key="courses0"] .cfg-mix')
    check(c1.count() == 1 and KO_SHORT in c1.inner_text(), "admin: 코스 1에 ATP 체크 → ATP+미네랄 경고 즉시 표시")
    atp_chk.uncheck()
    page.wait_for_timeout(200)
    check(page.locator('#courseFields details[data-key="courses0"] .cfg-mix').count() == 0,
          "admin: ATP 해제 → 경고 제거")

    # 코스 4 에서 티옥트산(p10) 해제 → 글루타치온 경고 제거 / 다시 체크 → 표시
    thio_chk = page.locator('#courseFields details[data-key="courses3"] input[data-c="courses.3.components"][value="p10"]')
    thio_chk.uncheck()
    page.wait_for_timeout(200)
    check(page.locator('#courseFields details[data-key="courses3"] .cfg-mix').count() == 0,
          "admin: 코스 4 티옥트산 해제 → 글루타치온 경고 제거")
    thio_chk.check()
    page.wait_for_timeout(200)
    c3g2 = page.locator('#courseFields details[data-key="courses3"] .cfg-mix[data-mix="glutathioneThioctic"]')
    check(c3g2.count() == 1 and GSH_SHORT in c3g2.inner_text(),
          "admin: 코스 4 티옥트산 다시 체크 → 글루타치온 경고 재표시")

    # 코스 1 에 글루타치온(p9) + 티옥트산(p10) 체크 → 글루타치온 경고 / ATP+미네랄(마그네슘만) 아님
    g9 = page.locator('#courseFields details[data-key="courses0"] input[data-c="courses.0.components"][value="p9"]')
    g10 = page.locator('#courseFields details[data-key="courses0"] input[data-c="courses.0.components"][value="p10"]')
    g9.check()
    page.wait_for_timeout(150)
    g10.check()
    page.wait_for_timeout(200)
    c1g = page.locator('#courseFields details[data-key="courses0"] .cfg-mix')
    check(c1g.count() == 1 and GSH_SHORT in c1g.inner_text(), "admin: 코스 1에 글루타치온+티옥트산 체크 → 글루타치온 경고 표시")
    g9.uncheck()
    page.wait_for_timeout(200)
    check(page.locator('#courseFields details[data-key="courses0"] .cfg-mix').count() == 0,
          "admin: 글루타치온 해제 → 경고 제거")
    g10.uncheck()
    page.wait_for_timeout(150)

    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(250)
    ow = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
    check(ow["sw"] <= ow["iw"] + 1, f"admin: 모바일 390px 가로 넘침 0 ({ow})")
    page.set_viewport_size({"width": 1280, "height": 900})
    page.locator('#courseFields details[data-key="packages0"]').scroll_into_view_if_needed()
    page.wait_for_timeout(200)
    page.locator('#courseFields details[data-key="packages0"]').screenshot(path=str(OUT / "admin-package-mix.png"))
    page.locator('#courseFields details[data-key="courses3"]').scroll_into_view_if_needed()
    page.wait_for_timeout(200)
    page.locator('#courseFields details[data-key="courses3"]').screenshot(path=str(OUT / "admin-course4-mix.png"))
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
        ADM = pathlib.Path(tempfile.mkdtemp(prefix="ivc-v30-admin-"))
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
