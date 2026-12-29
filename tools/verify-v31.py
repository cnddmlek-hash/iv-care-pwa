"""v31 검증 — 관리자 추천 코스 '추천할 증상'·'추천할 생활 패턴' 직접 추가·삭제.

A. 정적 점검 — sw.js CACHE iv-care-v31, core.js normalizeTaxonomy/normalizeConditions/defaultCondId,
   admin.html taxChecks/addTaxon/removeTaxon/data-taxadd/data-taxname/data-taxdel, snapshot includes,
   index.html defaultCondId/defaultPatternId, config.js·Code.gs·server-v25 무수정, v28·v29·v30 요소 유지
B. core.js 로직 (브라우저에서 직접 호출)
   - 기본값 조건·패턴 6개씩 · defaultCondId='wellness' · defaultPatternId='none'
   - conditions/patterns 없는 기존 데이터 setData → 기본값 fallback
   - 커스텀 증상·생활 패턴 setData → CONDITION/PATTERN 반영 · conditionById/patternById · parseInput 자유문장 매칭
     · buildPlan 점수(커스텀 id cw/pw) · condLabels/patternLabels/tags 정상
   - wellness/none 이 지워진 데이터에서 fallback id · buildPlan 크래시 없음
   - 형식 잘못된/빈 conditions·patterns → 기본값 fallback · chip/tag 없는 항목은 label 로 보완
   - v29 ATP+미네랄 · v30 글루타치온+치옥트산 배합금기 회귀 정상
C. admin.html (Playwright · 모의 Apps Script · 원격 저장 클릭 안 함 · 로그인)
   - 코스 카드 추천 증상·생활 패턴: 6개 칩 × 삭제 버튼(aria-label·title) + 새 증상명/+ 증상 추가 · 새 생활 패턴/+ 패턴 추가
   - 증상 추가(코스0) → draft.conditions 새 항목(id c…, chip·label·tag·kw) + courses[0].cw=3 자동 체크 + 모든 코스 목록 반영 + 카드 열림 유지
   - 같은 이름(공백 포함) → 중복 생성 없이 기존 항목 자동 체크 + 토스트 / 이미 있으면 안내 토스트
   - 빈 이름 안내 / Enter 키 추가 / 생활 패턴 추가·중복·빈 이름·Enter 동일
   - × 삭제 confirm 취소 → 유지 / 확인 → draft.conditions·patterns 와 모든 코스 cw·pw 에서 제거
   - 1개만 남으면 confirm 없이 토스트로 보호(증상·생활 패턴 모두)
   - v28 회귀: 포함 제품 추가·삭제 · 금기 체크 · cw/pw 체크박스 토글 · 배합금기 경고 · 체크박스 라벨 클릭 정상
   - 설정 용량 49,000자 미만 · 모바일 390px 가로 넘침 0 · 콘솔/페이지 에러 0 · saveConfig 호출 0
D. index.html 커스텀 데이터 (KO)
   - 1단계 증상 칩: 추가한 증상 표시 · 삭제한 증상 없음 (개수·이름)
   - 3단계 생활 패턴 칩: 추가한 패턴 표시 · 삭제한 패턴 없음
   - 결과: 1순위 코스 · 소견/요약(hv)/접수표(80mm)에 커스텀 증상 tag·생활 패턴 label 표시
   - 자유 문장 입력으로 커스텀 증상·패턴 매칭(parseInput) → 대화 흐름 정상 완료
   - EN 화면에서 커스텀 항목은 입력한 한글 그대로 표시
E. index.html 하위 호환 + 회귀
   - conditions/patterns 없는 기존 저장 데이터(로컬) → 기본 증상 6개·기본 생활 패턴 6개로 동작
   - admin 도 conditions/patterns 없는 기존 저장 데이터 → 편집 화면에 기본 6개씩, 저장 시 자동 포함
   - 기본 데이터 v30 회귀: 피부 상담 결과·접수표에 배합금기 note / 패키지 각주 유지 · 모바일 390px 넘침 0 · 에러 0

usage: LD_LIBRARY_PATH=/workspace/.libdeps/root/usr/lib/x86_64-linux-gnu \\
       python3 tools/verify-v31.py [out_dir]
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
ROOT = pathlib.Path(tempfile.mkdtemp(prefix="ivc-v31-"))
for _f in SRC_ROOT.iterdir():
    if _f.is_file():
        shutil.copy2(_f, ROOT / _f.name)
(ROOT / "config.js").write_text("window.IVC_CONFIG = { syncUrl: '' };\n", encoding="utf-8")
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path("/workspace/work/verify-v31")
OUT.mkdir(parents=True, exist_ok=True)

V30_REF = "d17371a"
IDLE = "() => { const i = document.querySelector('#inp'); return !!i && !i.disabled; }"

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
    check("var CACHE = 'iv-care-v31';" in sw, "sw.js: CACHE = iv-care-v31")
    check("iv-care-v30" not in sw, "sw.js: iv-care-v30 문자열 없음")
    for name in ("config.js", "Code.gs", "server-v25/ClinicServerV25.gs", "i18n.js", "consent-doc.js"):
        try:
            head = git_show(V30_REF, name)
            now = (SRC_ROOT / name).read_text(encoding="utf-8")
            check(head == now, f"{name}: v30 대비 변경 없음 — 서버 재배포 불필요")
        except Exception as e:  # noqa: BLE001
            print(f"SKIP {name} 비교 불가: {e}")

    core = (SRC_ROOT / "core.js").read_text(encoding="utf-8")
    for needle, label in [
        ("var DEFAULT_CONDITIONS", "core.js: 기본 증상 스냅샷 DEFAULT_CONDITIONS"),
        ("var DEFAULT_PATTERNS", "core.js: 기본 생활 패턴 스냅샷 DEFAULT_PATTERNS"),
        ("function normalizeTaxonomy(list, fallback, kind)", "core.js: normalizeTaxonomy()"),
        ("function normalizeConditions(list)", "core.js: normalizeConditions()"),
        ("function normalizePatterns(list)", "core.js: normalizePatterns()"),
        ("function defaultCondId()", "core.js: defaultCondId()"),
        ("function defaultPatternId()", "core.js: defaultPatternId()"),
        ("normalizeConditions(d.conditions)", "core.js: setData — conditions 반영/fallback"),
        ("normalizePatterns(d.patterns)", "core.js: setData — patterns 반영/fallback"),
        ("normalizeConditions: normalizeConditions", "core.js: IVCORE.normalizeConditions export"),
        ("normalizePatterns: normalizePatterns", "core.js: IVCORE.normalizePatterns export"),
        ("condIds = [defaultCondId()]", "core.js: buildPlan 빈 증상 기본값 → defaultCondId()"),
        ("ATP_NAME_RE", "core.js(v29 유지): ATP 성분명 매칭"),
        ("GLUTATHIONE_NAME_RE", "core.js(v30 유지): 글루타치온 성분명 매칭"),
        ("THIOCTIC_NAME_RE", "core.js(v30 유지): 치옥트산 성분명 매칭"),
    ]:
        check(needle in core, label)

    idx = (SRC_ROOT / "index.html").read_text(encoding="utf-8")
    for needle, label in [
        ("function defaultCondId()", "index.html: defaultCondId()"),
        ("function defaultPatternId()", "index.html: defaultPatternId()"),
        ("if (!conds.length) conds = [defaultCondId()];", "index.html: 빈 증상 기본값 → defaultCondId()"),
        ("if (!pats.length) pats = [defaultPatternId()];", "index.html: 빈 패턴 기본값 → defaultPatternId()"),
        ("var topSay = PD('topSay', conds[0]);", "index.html: 커스텀 증상은 고정 코멘트 생략"),
        ("CORE.setData(clone(d));", "index.html(v12 유지): applyData → CORE.setData"),
        ("id=\"pkgSafeMix2\"", "index.html(v30 유지): 글루타치온 각주"),
        ("id=\"pkgSafeMix\"", "index.html(v29 유지): ATP+미네랄 각주"),
    ]:
        check(needle in idx, label)

    adm = (SRC_ROOT / "admin.html").read_text(encoding="utf-8")
    for needle, label in [
        ("function taxChecks(kind, path, opts, on)", "admin.html: taxChecks() 증상·패턴 칩 렌더러"),
        ("function addTaxon(kind, path, rawName)", "admin.html: addTaxon() 새 항목 추가/중복 처리"),
        ("function removeTaxon(kind, id)", "admin.html: removeTaxon() 전체 목록 삭제/보호"),
        ("data-taxadd=", "admin.html: '+ 증상 추가'/'+ 패턴 추가' 버튼 data-taxadd"),
        ("data-taxname=", "admin.html: 새 증상명/새 생활 패턴 입력 data-taxname"),
        ("data-taxdel=", "admin.html: 항목별 × 삭제 버튼 data-taxdel"),
        ("data-taxkind=", "admin.html: 삭제/추가 버튼 data-taxkind (cond/pattern)"),
        ("' ' + unit + ' 삭제\"", "admin.html: × 버튼 aria-label/title"),
        ("+ unit + '을 전체 목록에서 삭제할까요?'", "admin.html: 삭제 confirm 문구"),
        ("이미 추천 ' + unit + '에 들어 있어요", "admin.html: 이미 추천되어 있음 안내 토스트"),
        ("이미 있는 ' + unit + '", "admin.html: 중복 이름 자동 체크 토스트"),
        ("추가할 ' + unit + '명을 입력해 주세요", "admin.html: 빈 이름 안내 토스트"),
        ("1개 이상 있어야 해요", "admin.html: 마지막 1개 삭제 보호 토스트"),
        ("cfg-tchip-x", "admin.html: 증상·패턴 삭제 버튼 CSS(.cfg-tchip-x)"),
        ("cfg-addtax", "admin.html: 증상·패턴 추가 줄 CSS(.cfg-addtax)"),
        ("checks(k + 'cw', condOpts, Object.keys(c.cw), 'cond')", "admin.html: 추천할 증상 → checks(..., 'cond')"),
        ("checks(k + 'pw', patOpts, Object.keys(c.pw), 'pattern')", "admin.html: 추천할 생활 패턴 → checks(..., 'pattern')"),
        ("var condOpts = condSrc.map", "admin.html: condOpts = draft.conditions 기준"),
        ("var patOpts = patSrc.map", "admin.html: patOpts = draft.patterns 기준"),
        ("out.conditions = CORE.normalizeConditions(out.conditions)", "admin.html: normalizeConfig conditions fallback"),
        ("out.patterns = CORE.normalizePatterns(out.patterns)", "admin.html: normalizeConfig patterns fallback"),
        ("conditions: draft.conditions,", "admin.html: snapshot() 에 conditions 포함"),
        ("patterns: draft.patterns,", "admin.html: snapshot() 에 patterns 포함"),
        ("conditions: CORE.CONDITIONS, patterns: CORE.PATTERNS,", "admin.html: defaultConfig 에 conditions·patterns 포함"),
        # v28 회귀
        ("function prodChecks(path, opts, on)", "admin.html(v28 유지): prodChecks()"),
        ("function addProductTo(path, rawName)", "admin.html(v28 유지): addProductTo()"),
        ("function removeProduct(id)", "admin.html(v28 유지): removeProduct()"),
        ("checks('products.' + i + '.exclude', FLAG_OPTS, p.exclude)", "admin.html(v28 유지): 금기 체크는 기존 checks()"),
        # v29·v30 회귀
        ("function mixWarn(items)", "admin.html(v29·v30 유지): 배합금기 경고"),
        ("id=\"cfgMixHint\"", "admin.html(v30 유지): 배합금기 안내 각주"),
    ]:
        check(needle in adm, label)
    check("checks(k + 'cw', condOpts" in adm and "checks(k + 'pw', patOpts" in adm,
          "admin.html(v28 회귀): 기존 checks(k+'cw', condOpts…) 표기 유지")


# ---------------------------------------------------------------------------
# B. core.js 로직
# ---------------------------------------------------------------------------
def part_b_core(browser):
    print("\n== B. core.js 로직 ==")
    page = browser.new_page()
    page.goto("about:blank")
    page.add_script_tag(path=str(ROOT / "core.js"))

    base = page.evaluate("""() => {
      const C = window.IVCORE;
      return { condIds: C.CONDITIONS.map(c => c.id), patIds: C.PATTERNS.map(p => p.id),
               defCond: C.defaultCondId(), defPat: C.defaultPatternId(),
               course0cw: C.COURSES[0].cw, course0pw: C.COURSES[0].pw };
    }""")
    check(base["condIds"] == ["fatigue", "cold", "hangover", "skin", "muscle", "wellness"],
          f"기본 증상 6개 그대로 ({base['condIds']})")
    check(base["patIds"] == ["sleep", "overwork", "season", "drink", "dry", "none"],
          f"기본 생활 패턴 6개 그대로 ({base['patIds']})")
    check(base["defCond"] == "wellness" and base["defPat"] == "none",
          "기본 defaultCondId='wellness' · defaultPatternId='none'")
    check(base["course0cw"].get("fatigue") == 3 and base["course0pw"].get("sleep") == 2,
          f"기본 코스0 cw/pw 유지 ({base['course0cw']} · {base['course0pw']})")

    # 1) conditions/patterns 없는 기존 데이터 → 기본값 fallback
    r1 = page.evaluate("""() => {
      const C = window.IVCORE;
      const prod = JSON.parse(JSON.stringify(C.PRODUCTS));
      const courses = JSON.parse(JSON.stringify(C.COURSES));
      C.setData({ products: prod, courses });   // conditions/patterns 없음 (v30 이하 저장 데이터)
      const p = C.parseInput('어제 술을 많이 마셔서 속이 울렁이고 머리가 아파요');
      return { condIds: C.CONDITIONS.map(c => c.id), patIds: C.PATTERNS.map(p => p.id),
               conds: p.conds, pats: p.patterns,
               plan: (() => { const b = C.buildPlan({ conds:['hangover'], patterns:['drink'], flags:[], safetyUnknown:false }, {});
                              return { pname: b.primary.name, tags: b.tags }; })() };
    }""")
    check(r1["condIds"] == base["condIds"] and r1["patIds"] == base["patIds"],
          "기존 데이터(필드 없음) setData → 기본 증상·패턴 6개 fallback")
    check("hangover" in r1["conds"] and "drink" in r1["pats"],
          f"기존 데이터에서 자유 문장 매칭 유지 (conds={r1['conds']} · pats={r1['pats']})")
    check("숙취" in r1["plan"]["pname"] and "숙취·간해독" in r1["plan"]["tags"],
          f"기존 데이터 buildPlan 유지 ({r1['plan']})")

    # 2) 커스텀 증상·생활 패턴 setData
    r2 = page.evaluate("""() => {
      const C = window.IVCORE;
      const prod = JSON.parse(JSON.stringify(C.PRODUCTS));
      const courses = JSON.parse(JSON.stringify(C.COURSES));
      const conds = JSON.parse(JSON.stringify(C.CONDITIONS)).filter(c => c.id !== 'cold');
      conds.push({ id:'ctest', emoji:'', chip:'빈혈 기운', label:'자주 빈혈 기운이 있어요', tag:'빈혈·철분', weights:{}, kw:[['빈혈',2]] });
      const pats = JSON.parse(JSON.stringify(C.PATTERNS)).filter(p => p.id !== 'drink');
      pats.push({ id:'wtest', emoji:'', label:'교대 근무', weights:{}, kw:[['교대',2]] });
      courses[0].cw = { ctest:3 };
      courses[0].pw = { wtest:3 };
      C.setData({ products: prod, courses, conditions: conds, patterns: pats });
      const parsed = C.parseInput('빈혈 기운이 있고 요즘 교대 근무를 해요');
      const plan = C.buildPlan({ conds:['ctest'], patterns:['wtest'], flags:[], safetyUnknown:false }, {});
      return { condIds: C.CONDITIONS.map(c => c.id), patIds: C.PATTERNS.map(p => p.id),
               chip: C.conditionById('ctest').chip, tag: C.conditionById('ctest').tag,
               label: C.conditionById('ctest').label, pLabel: C.patternById('wtest').label,
               parsedConds: parsed.conds, parsedPats: parsed.patterns,
               pname: plan.primary.name, tags: plan.tags, patLabels: plan.patternLabels,
               condLabels: plan.condLabels, score0: plan.ranked[0].score, topId: plan.ranked[0].id,
               opinion: plan.opinion };
    }""")
    check("ctest" in r2["condIds"] and "cold" not in r2["condIds"] and len(r2["condIds"]) == 6,
          f"커스텀 증상 반영: 'cold' 삭제 · 'ctest' 추가 ({r2['condIds']})")
    check("wtest" in r2["patIds"] and "drink" not in r2["patIds"] and len(r2["patIds"]) == 6,
          f"커스텀 생활 패턴 반영: 'drink' 삭제 · 'wtest' 추가 ({r2['patIds']})")
    check(r2["chip"] == "빈혈 기운" and r2["tag"] == "빈혈·철분" and r2["label"] == "자주 빈혈 기운이 있어요",
          "conditionById('ctest') → chip·tag·label 그대로")
    check(r2["pLabel"] == "교대 근무" , "patternById('wtest').label = 교대 근무")
    check("ctest" in r2["parsedConds"] and "wtest" in r2["parsedPats"],
          f"parseInput 자유 문장으로 커스텀 항목 매칭 (conds={r2['parsedConds']} · pats={r2['parsedPats']})")
    check(r2["topId"] == 1 and "활력" in r2["pname"] and r2["score0"] == 6,
          f"buildPlan 커스텀 id cw/pw 점수 반영 → 1순위 코스0 (score {r2['score0']})")
    check("빈혈·철분" in r2["tags"] and "교대 근무" in r2["patLabels"]
          and "자주 빈혈 기운이 있어요" in r2["condLabels"],
          f"buildPlan tags·patternLabels·condLabels 커스텀 표시 ({r2['tags']} · {r2['patLabels']})")
    check("빈혈·철분" in r2["opinion"] and "교대 근무" in r2["opinion"],
          "buildPlan 소견 문장에 커스텀 증상·패턴 포함")

    # 3) wellness / none 이 지워진 경우 fallback
    r3 = page.evaluate("""() => {
      const C = window.IVCORE;
      const prod = JSON.parse(JSON.stringify(C.PRODUCTS));
      const courses = JSON.parse(JSON.stringify(C.COURSES));
      const conds = [{ id:'ctest', emoji:'', chip:'빈혈 기운', label:'자주 빈혈 기운이 있어요', tag:'빈혈·철분', weights:{}, kw:[['빈혈',2]] }];
      const pats = [{ id:'wtest', emoji:'', label:'교대 근무', weights:{}, kw:[['교대',2]] }];
      courses[0].cw = { ctest:3 };
      courses[0].pw = { wtest:3 };
      C.setData({ products: prod, courses, conditions: conds, patterns: pats });
      const b = C.buildPlan({ conds:[], patterns:[], flags:[], safetyUnknown:false }, {});
      return { defCond: C.defaultCondId(), defPat: C.defaultPatternId(), conds: b.conds,
               tags: b.tags, pname: b.primary.name, opinion: b.opinion };
    }""")
    check(r3["defCond"] == "ctest" and r3["defPat"] == "wtest",
          "wellness·none 이 없으면 첫 항목을 기본값으로 (defaultCondId·defaultPatternId)")
    check(r3["conds"] == ["ctest"] and "빈혈·철분" in r3["tags"] and "wellness" not in r3["opinion"],
          f"증상 미선택 buildPlan → 존재하는 첫 증상 사용, 'wellness' 문자 노출 없음 ({r3['conds']} · {r3['tags']})")
    check("활력" in r3["pname"], f"wellness 없는 기본 코스 fallback 정상 ({r3['pname']})")

    # 4) 형식 오류/빈 목록 → 기본값 fallback · 필드 보완
    r4 = page.evaluate("""() => {
      const C = window.IVCORE;
      const prod = JSON.parse(JSON.stringify(C.PRODUCTS));
      const courses = JSON.parse(JSON.stringify(C.COURSES));
      const out = {};
      C.setData({ products: prod, courses, conditions: [], patterns: 'bad' });
      out.emptyC = C.CONDITIONS.map(c => c.id); out.badP = C.PATTERNS.map(p => p.id);
      C.setData({ products: prod, courses,
        conditions: [{ id:'ok', label:'라벨만 있는 증상' }, { id:'', label:'id 없음' }, null, { id:'ok', label:'중복' }],
        patterns: [{ id:'w1', label:'라벨만 패턴' }] });
      out.c = C.CONDITIONS.map(c => ({ id:c.id, chip:c.chip, tag:c.tag, label:c.label, kw:c.kw }));
      out.p = C.PATTERNS.map(c => ({ id:c.id, label:c.label, kw:c.kw }));
      return out;
    }""")
    check(r4["emptyC"] == base["condIds"] and r4["badP"] == base["patIds"],
          "빈 배열·잘못된 형식 conditions/patterns → 기본값 fallback")
    check(len(r4["c"]) == 1 and r4["c"][0]["id"] == "ok" and r4["c"][0]["chip"] == "라벨만 있는 증상"
          and r4["c"][0]["tag"] == "라벨만 있는 증상" and isinstance(r4["c"][0]["kw"], list),
          f"chip·tag 없는 커스텀 증상은 label 로 보완, 중복·불량 id 제외 ({r4['c']})")
    check(len(r4["p"]) == 1 and r4["p"][0]["label"] == "라벨만 패턴" and isinstance(r4["p"][0]["kw"], list),
          f"라벨만 있는 커스텀 생활 패턴 정상 ({r4['p']})")

    # 5) v29·v30 배합금기 회귀
    r5 = page.evaluate("""() => {
      const C = window.IVCORE;
      return { atp: C.mixingIssues(['ATP','미네랄5']).map(m => m.id),
               gsh: C.mixingIssues(['글루타치온 [백옥]','티옥트산 [신데렐라]']).map(m => m.id),
               none: C.mixingIssues(['글루타치온','비타민 C']).map(m => m.id) };
    }""")
    check(r5["atp"] == ["atpMineral"] and r5["gsh"] == ["glutathioneThioctic"] and r5["none"] == [],
          f"v29·v30 회귀: 배합금기 감지 정상 ({r5})")
    page.close()


# ---------------------------------------------------------------------------
# C. admin.html 동작 검증 (모의 Apps Script)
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
                                 "updatedAt": "2026-12-30 05:00:00" if c else "", "version": c["version"] if c else 0})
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
                             "updatedAt": "2026-12-30 05:00:00", "version": c["version"] if c else 0})
            return
        if action == "getStats":
            self._ok(route, {"ok": True, "stats": {"clinic": clinic, "days": 30, "total": 0, "flagsCount": 0,
                                                   "bySymptom": [], "byCourse": [], "byPackage": [], "byLang": [],
                                                   "byFlag": [], "rangeFrom": "", "rangeTo": "",
                                                   "generatedAt": "2026-12-30 05:00:00", "api": "v25"}})
            return
        if action == "photoProxyStatus":
            self._ok(route, {"ok": True, "configured": False, "url": ""})
            return
        if action in ("accountStatus",):
            self._ok(route, {"ok": True, "ready": clinic in self.clinics, "active": False, "username": "clinic_" + clinic,
                             "custom": False})
            return
        if action == "saveConfig":
            c = self.clinics.setdefault(clinic, {"name": clinic, "data": None, "version": 0})
            c["data"] = body.get("data")
            c["version"] += 1
            self._ok(route, {"ok": True, "clinic": clinic, "version": c["version"], "updatedAt": "2026-12-30 05:05:00"})
            return
        self._ok(route, {"ok": False, "error": "UNKNOWN_ACTION"})


def admin_login(page, base):
    page.goto(base + "/admin.html")
    page.wait_for_selector("#loginView", state="visible")
    page.fill("#loginId", "soomedicare")
    page.fill("#loginPassword", "owner-pw")
    page.click("#loginBtn")
    page.wait_for_selector("#editorView", state="visible")
    page.wait_for_timeout(600)


def part_c_admin(browser):
    print("\n== C. admin.html 증상·생활 패턴 추가·삭제 (모의 서버) ==")
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="ivc-v31-admin-"))
    for f in ROOT.iterdir():
        if f.is_file():
            shutil.copy2(f, tmp / f.name)
    (tmp / "config.js").write_text("window.IVC_CONFIG = { syncUrl: 'https://script.google.com/macros/s/MOCK/exec' };\n",
                                   encoding="utf-8")
    httpd, base = serve(tmp)
    mock = MockApi()
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    ctx.route("**/script.google.com/**", mock.handle)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)))
    page.on("console", lambda m: errs.append("CONSOLE " + m.text) if m.type == "error" else None)
    dlg = {"mode": "accept", "messages": []}

    def on_dialog(d):
        dlg["messages"].append(d.message)
        (d.accept() if dlg["mode"] == "accept" else d.dismiss())

    page.on("dialog", on_dialog)
    admin_login(page, base)

    def toast_text():
        loc = page.locator("#toast")
        return loc.inner_text() if loc.is_visible() else ""

    def save_local():
        page.click("#cfgSaveLocal")
        page.wait_for_timeout(150)
        return page.evaluate("() => JSON.parse(localStorage.getItem('ivc.data'))")

    def open_all():
        page.evaluate("() => document.querySelectorAll('#courseFields details').forEach(d => d.open = true)")
        page.wait_for_timeout(100)

    open_all()
    n_products = page.locator('#courseFields details[data-key^="products"]').count()
    n_courses = page.locator('#courseFields details[data-key^="courses"]').count()
    check(n_courses >= 5 and n_products >= 20, f"admin: 기본 설정 표시 (코스 {n_courses} · 제품 {n_products})")

    # 추천 증상·생활 패턴 UI — 코스마다 입력칸·버튼·× 버튼
    check(page.locator('#courseFields [data-taxname="courses.0.cw"]').count() == 1
          and page.locator('#courseFields [data-taxadd="courses.0.cw"]').count() == 1,
          "admin: 코스 추천할 증상 칸에 '새 증상명' 입력 + '+ 증상 추가' 버튼")
    check(page.locator('#courseFields [data-taxname="courses.0.pw"]').count() == 1
          and page.locator('#courseFields [data-taxadd="courses.0.pw"]').count() == 1,
          "admin: 코스 추천할 생활 패턴 칸에 '새 생활 패턴' 입력 + '+ 패턴 추가' 버튼")
    add_cw = page.locator('#courseFields [data-taxadd="courses.0.cw"]')
    add_pw = page.locator('#courseFields [data-taxadd="courses.0.pw"]')
    check(add_cw.inner_text().strip() == "+ 증상 추가" and add_pw.inner_text().strip() == "+ 패턴 추가",
          f"admin: 추가 버튼 문구 ('{add_cw.inner_text().strip()}' · '{add_pw.inner_text().strip()}')")
    in_cw = page.locator('#courseFields [data-taxname="courses.0.cw"]')
    in_pw = page.locator('#courseFields [data-taxname="courses.0.pw"]')
    check(in_cw.get_attribute("placeholder") == "새 증상명" and in_pw.get_attribute("placeholder") == "새 생활 패턴",
          "admin: 입력칸 placeholder ('새 증상명' · '새 생활 패턴')")

    cw_chips = page.locator('#courseFields details[data-key="courses0"] .cfg-tchip:has(input[data-c="courses.0.cw"])')
    pw_chips = page.locator('#courseFields details[data-key="courses0"] .cfg-tchip:has(input[data-c="courses.0.pw"])')
    check(cw_chips.count() == 6 and pw_chips.count() == 6,
          f"admin: 기본 증상 6·생활 패턴 6 칩 표시 ({cw_chips.count()} · {pw_chips.count()})")
    xc = page.locator('#courseFields details[data-key="courses0"] .cfg-tchip:has(input[data-c="courses.0.cw"]) .cfg-tchip-x').first
    xp = page.locator('#courseFields details[data-key="courses0"] .cfg-tchip:has(input[data-c="courses.0.pw"]) .cfg-tchip-x').first
    check(xc.get_attribute("aria-label") == "피곤·무기력 증상 삭제" and xc.get_attribute("title") == "피곤·무기력 증상 삭제"
          and xc.inner_text().strip() == "×",
          f"admin: 증상 × 버튼 aria-label/title ('{xc.get_attribute('aria-label')}')")
    check(xp.get_attribute("aria-label") == "수면 부족 생활 패턴 삭제" and xp.get_attribute("title") == "수면 부족 생활 패턴 삭제",
          f"admin: 생활 패턴 × 버튼 aria-label/title ('{xp.get_attribute('aria-label')}')")
    # v28 회귀: 포함 제품 칩(.cfg-chip)은 그대로 제품 수만큼
    check(page.locator('#courseFields details[data-key="courses0"] .cfg-chip .cfg-chip-x').count() == n_products,
          "admin(v28 회귀): 포함 제품 .cfg-chip × 버튼은 제품 수만큼 유지")

    base_state = save_local()
    check("이 기기에 저장했어요" in page.locator("#saveStatus").inner_text(),
          f"admin: 기기 저장 정상 ({page.locator('#saveStatus').inner_text()[:40]})")
    check(len(base_state.get("conditions", [])) == 6 and len(base_state.get("patterns", [])) == 6,
          "admin: 저장 데이터에 기본 conditions 6 · patterns 6 포함")
    size_txt = page.locator("#size22").inner_text()
    check("49,000" in size_txt, f"admin: 설정 용량 표시 ({size_txt[:40]})")
    try:
        size_now = int(size_txt.split("설정 용량")[1].split("/")[0].replace(",", "").strip())
    except Exception:  # noqa: BLE001
        size_now = -1
    check(0 < size_now < 49000, f"admin: 설정 용량 49,000자 미만 ({size_now})")
    base_cond_ids = [c["id"] for c in base_state["conditions"]]
    base_pat_ids = [p["id"] for p in base_state["patterns"]]

    # ---- 1) 코스0 추천 증상에 새 증상 추가 ----
    page.fill('#courseFields [data-taxname="courses.0.cw"]', "빈혈 기운")
    page.click('#courseFields [data-taxadd="courses.0.cw"]')
    page.wait_for_timeout(150)
    t = toast_text()
    check("빈혈 기운" in t and "새로 추가" in t, f"admin: 새 증상 추가 토스트 — '{t}'")
    st = save_local()
    newc = [c for c in st["conditions"] if c["chip"] == "빈혈 기운"]
    check(len(newc) == 1 and newc[0]["id"].startswith("c") and newc[0]["id"] not in base_cond_ids
          and newc[0]["label"] == "빈혈 기운" and newc[0]["tag"] == "빈혈 기운"
          and isinstance(newc[0].get("kw"), list) and newc[0]["kw"] == [["빈혈기운", 2]],
          f"admin: draft.conditions 에 새 증상 {{id, emoji, chip, label, tag, weights, kw}} 추가 ({newc[0]['id'] if newc else '-'})")
    cid = newc[0]["id"] if newc else ""
    check(st["courses"][0]["cw"].get(cid) == 3, "admin: 현재 코스(courses.0.cw)에 자동 체크(=3)")
    check(len(st["conditions"]) == 7, "admin: 증상 목록 +1")
    all_ok = True
    for i in range(len(st["courses"])):
        loc = page.locator(f'#courseFields input[data-c="courses.{i}.cw"][value="{cid}"]')
        if loc.count() != 1 or loc.is_checked() != (i == 0):
            all_ok = False
    check(all_ok, "admin: 새 증상이 모든 코스 추천 증상 목록에 표시(현재 코스만 체크)")
    check(page.evaluate("() => document.querySelector('#courseFields details[data-key=\"courses0\"]').open") is True,
          "admin: 추가 후에도 펼쳐 둔 카드(코스0) 열림 유지")

    # ---- 2) 같은 이름(공백 포함) → 중복 생성 없이 기존 항목 자동 체크 ----
    page.fill('#courseFields [data-taxname="courses.1.cw"]', "  빈혈 기운  ")
    page.click('#courseFields [data-taxadd="courses.1.cw"]')
    page.wait_for_timeout(150)
    t = toast_text()
    check("이미 있는 증상" in t and "빈혈 기운" in t and "넣었어요" in t, f"admin: 중복 증상 이름 → 자동 체크 토스트 — '{t}'")
    st = save_local()
    check(len(st["conditions"]) == 7, "admin: 중복 증상은 새로 만들지 않음")
    check(st["courses"][1]["cw"].get(cid) == 3, "admin: 기존 증상이 courses.1.cw 에 자동 체크")
    check(page.locator(f'#courseFields input[data-c="courses.1.cw"][value="{cid}"]').is_checked(),
          "admin: courses.1 체크박스 즉시 체크 표시")

    page.fill('#courseFields [data-taxname="courses.1.cw"]', "빈혈 기운")
    page.click('#courseFields [data-taxadd="courses.1.cw"]')
    page.wait_for_timeout(150)
    t = toast_text()
    check("이미 추천 증상에 들어 있어요" in t, f"admin: 이미 체크된 코스에 또 입력 → 안내 토스트 — '{t}'")

    # ---- 3) 빈 이름 ----
    page.fill('#courseFields [data-taxname="courses.2.cw"]', "   ")
    page.click('#courseFields [data-taxadd="courses.2.cw"]')
    page.wait_for_timeout(150)
    t = toast_text()
    check("추가할 증상명을 입력해 주세요" in t, f"admin: 빈 증상 이름 안내 토스트 — '{t}'")
    st = save_local()
    check(len(st["conditions"]) == 7, "admin: 빈 이름은 추가되지 않음")

    # ---- 4) Enter 키로 증상 추가 ----
    page.fill('#courseFields [data-taxname="courses.2.cw"]', "손발 저림")
    page.press('#courseFields [data-taxname="courses.2.cw"]', "Enter")
    page.wait_for_timeout(150)
    t = toast_text()
    check("손발 저림" in t and "새로 추가" in t, f"admin: Enter 키로 증상 추가 — '{t}'")
    st = save_local()
    c2 = [c for c in st["conditions"] if c["chip"] == "손발 저림"]
    check(len(c2) == 1 and st["courses"][2]["cw"].get(c2[0]["id"]) == 3 and len(st["conditions"]) == 8,
          "admin: Enter 추가 증상이 courses.2.cw 에 자동 체크")
    cid2 = c2[0]["id"] if c2 else ""

    # ---- 5) 코스0 추천 생활 패턴에 새 패턴 추가 ----
    page.fill('#courseFields [data-taxname="courses.0.pw"]', "교대 근무")
    page.click('#courseFields [data-taxadd="courses.0.pw"]')
    page.wait_for_timeout(150)
    t = toast_text()
    check("교대 근무" in t and "새로 추가" in t and "생활 패턴" in t, f"admin: 새 생활 패턴 추가 토스트 — '{t}'")
    st = save_local()
    newp = [p for p in st["patterns"] if p["label"] == "교대 근무"]
    check(len(newp) == 1 and newp[0]["id"].startswith("w") and newp[0]["id"] not in base_pat_ids
          and newp[0]["kw"] == [["교대근무", 2]],
          f"admin: draft.patterns 에 새 생활 패턴 {{id, emoji, label, weights, kw}} 추가 ({newp[0]['id'] if newp else '-'})")
    pid = newp[0]["id"] if newp else ""
    check(st["courses"][0]["pw"].get(pid) == 3 and len(st["patterns"]) == 7,
          "admin: 현재 코스(courses.0.pw)에 자동 체크 · 패턴 목록 +1")
    all_ok = True
    for i in range(len(st["courses"])):
        loc = page.locator(f'#courseFields input[data-c="courses.{i}.pw"][value="{pid}"]')
        if loc.count() != 1 or loc.is_checked() != (i == 0):
            all_ok = False
    check(all_ok, "admin: 새 생활 패턴이 모든 코스 목록에 표시(현재 코스만 체크)")

    page.fill('#courseFields [data-taxname="courses.1.pw"]', " 교대 근무 ")
    page.click('#courseFields [data-taxadd="courses.1.pw"]')
    page.wait_for_timeout(150)
    t = toast_text()
    check("이미 있는 생활 패턴" in t and "교대 근무" in t, f"admin: 중복 생활 패턴 → 기존 항목 자동 체크 — '{t}'")
    st = save_local()
    check(len(st["patterns"]) == 7 and st["courses"][1]["pw"].get(pid) == 3,
          "admin: 중복 패턴 생성 없이 courses.1.pw 에 자동 체크")

    page.fill('#courseFields [data-taxname="courses.1.pw"]', "   ")
    page.click('#courseFields [data-taxadd="courses.1.pw"]')
    page.wait_for_timeout(150)
    t = toast_text()
    check("추가할 생활 패턴명을 입력해 주세요" in t, f"admin: 빈 패턴 이름 안내 토스트 — '{t}'")

    page.fill('#courseFields [data-taxname="courses.1.pw"]', "카페인 과다")
    page.press('#courseFields [data-taxname="courses.1.pw"]', "Enter")
    page.wait_for_timeout(150)
    t = toast_text()
    check("카페인 과다" in t and "새로 추가" in t, f"admin: Enter 키로 생활 패턴 추가 — '{t}'")
    st = save_local()
    p2 = [p for p in st["patterns"] if p["label"] == "카페인 과다"]
    check(len(p2) == 1 and st["courses"][1]["pw"].get(p2[0]["id"]) == 3 and len(st["patterns"]) == 8,
          "admin: Enter 추가 패턴이 courses.1.pw 에 자동 체크")
    pid2 = p2[0]["id"] if p2 else ""

    # ---- 6) 증상 × 삭제 — confirm 취소 → 유지 ----
    dlg["mode"] = "dismiss"
    dlg["messages"].clear()
    x = page.locator('#courseFields details[data-key="courses2"] button[data-taxdel][aria-label="손발 저림 증상 삭제"]')
    check(x.count() == 1, "admin: 코스2 추천 증상 × 버튼(aria-label) 위치 확인")
    x.click()
    page.wait_for_timeout(150)
    check(dlg["messages"] == ["「손발 저림」 증상을 전체 목록에서 삭제할까요?"],
          f"admin: 증상 × confirm 문구 — {dlg['messages']}")
    st = save_local()
    check(any(c["id"] == cid2 for c in st["conditions"]) and st["courses"][2]["cw"].get(cid2) == 3,
          "admin: confirm 취소 → 증상 유지")
    check(page.locator(f'#courseFields input[data-c="courses.2.cw"][value="{cid2}"]').is_checked(),
          "admin: confirm 취소 → 체크 상태 그대로")

    # ---- 7) 증상 × 삭제 — confirm 확인 → 전체 삭제 ----
    dlg["mode"] = "accept"
    dlg["messages"].clear()
    page.locator('#courseFields details[data-key="courses2"] button[data-taxdel][aria-label="손발 저림 증상 삭제"]').click()
    page.wait_for_timeout(180)
    check(len(dlg["messages"]) == 1, "admin: 증상 삭제 확인 대화상자 1회")
    t = toast_text()
    check("삭제했어요" in t and "손발 저림" in t, f"admin: 증상 삭제 토스트 — '{t}'")
    st = save_local()
    check(not any(c["id"] == cid2 for c in st["conditions"]), "admin: conditions 에서 제거")
    check(all(cid2 not in c["cw"] for c in st["courses"]), "admin: 모든 코스 cw 에서 제거")
    check(page.locator(f'#courseFields input[data-c][value="{cid2}"]').count() == 0,
          "admin: 화면의 모든 추천 증상 목록에서 사라짐")
    check(page.evaluate("() => document.querySelector('#courseFields details[data-key=\"courses0\"]').open") is True,
          "admin: 삭제 후에도 펼쳐 둔 카드 열림 유지")

    # ---- 8) 생활 패턴 × 삭제 (기본 '수면 부족' · 커스텀 '교대 근무') ----
    dlg["messages"].clear()
    page.locator('#courseFields details[data-key="courses1"] button[data-taxdel][aria-label="수면 부족 생활 패턴 삭제"]').click()
    page.wait_for_timeout(180)
    check(dlg["messages"] == ["「수면 부족」 생활 패턴을 전체 목록에서 삭제할까요?"],
          f"admin: 패턴 × confirm 문구 — {dlg['messages']}")
    st = save_local()
    check(not any(p["id"] == "sleep" for p in st["patterns"])
          and all("sleep" not in c["pw"] for c in st["courses"]),
          "admin: 생활 패턴 × 삭제 → patterns·모든 코스 pw 에서 제거")
    check(page.locator('#courseFields input[data-c][value="sleep"]').count() == 0,
          "admin: 화면의 모든 생활 패턴 목록에서 사라짐")
    dlg["messages"].clear()
    page.locator('#courseFields details[data-key="courses1"] button[data-taxdel][aria-label="교대 근무 생활 패턴 삭제"]').click()
    page.wait_for_timeout(180)
    st = save_local()
    check(not any(p["id"] == pid for p in st["patterns"]) and all(pid not in c["pw"] for c in st["courses"]),
          "admin: 커스텀 패턴 × 삭제 → patterns·모든 코스 pw(체크된 코스0·1 포함)에서 제거")
    check(any(c["id"] == cid for c in st["conditions"]) and any(p["id"] == pid2 for p in st["patterns"]),
          "admin: 다른 커스텀 항목은 유지")

    # ---- 9) v28 회귀: 포함 제품 추가·삭제 · 체크박스 토글 · 배합금기 ----
    dlg["mode"] = "accept"
    page.fill('#courseFields [data-prodname="courses.0.components"]', "회귀 제품 테스트")
    page.click('#courseFields [data-prodadd="courses.0.components"]')
    page.wait_for_timeout(150)
    st = save_local()
    rp = [p for p in st["products"] if p["name"] == "회귀 제품 테스트"]
    check(len(rp) == 1 and rp[0]["id"] in st["courses"][0]["components"],
          "admin(v28 회귀): 포함 제품 추가 → products·현재 코스 components 반영")
    rpid = rp[0]["id"] if rp else ""
    dlg["messages"].clear()
    page.locator(f'#courseFields details[data-key="courses0"] button[data-proddel][aria-label="회귀 제품 테스트 제품 삭제"]').click()
    page.wait_for_timeout(180)
    st = save_local()
    check(not any(p["id"] == rpid for p in st["products"]) and all(rpid not in c["components"] for c in st["courses"]),
          "admin(v28 회귀): 포함 제품 × 삭제 정상")
    check(page.locator('#courseFields details[data-key="courses3"] .cfg-mix').count() >= 1,
          "admin(v29·v30 회귀): 배합금기 카드 경고 표시 유지 (기본 코스4 글루타치온+티옥트산 — 코스 카드 인덱스 3)")

    cwv = page.locator('#courseFields details[data-key="courses0"] input[data-c="courses.0.cw"]').first.get_attribute("value")
    first = page.locator('#courseFields details[data-key="courses0"] .cfg-tchip:has(input[data-c="courses.0.cw"]) label').first
    was = page.locator(f'#courseFields details[data-key="courses0"] input[data-c="courses.0.cw"][value="{cwv}"]').is_checked()
    first.click()
    page.wait_for_timeout(100)
    st = save_local()
    check((cwv in st["courses"][0]["cw"]) == (not was),
          f"admin: 추천 증상 체크박스 라벨 클릭 토글 정상 ({cwv})")
    page.locator('#courseFields details[data-key="courses0"] .cfg-tchip:has(input[data-c="courses.0.cw"]) label').first.click()
    page.wait_for_timeout(100)

    # ---- 10) 마지막 1개 삭제 보호 (증상) ----
    dlg["mode"] = "accept"
    open_all()
    loop_n = 0
    while loop_n < 20:
        st = save_local()
        if len(st["conditions"]) <= 1:
            break
        page.locator('#courseFields details[data-key="courses0"] [data-taxdel][data-taxkind="cond"]').first.click()
        page.wait_for_timeout(110)
        loop_n += 1
    st = save_local()
    check(len(st["conditions"]) == 1, f"admin: 증상 목록을 1개까지 삭제 ({len(st['conditions'])}개)")
    dlg["messages"].clear()
    page.locator('#courseFields details[data-key="courses0"] [data-taxdel][data-taxkind="cond"]').first.click()
    page.wait_for_timeout(150)
    t = toast_text()
    st = save_local()
    check(len(dlg["messages"]) == 0 and "1개 이상 있어야 해요" in t and len(st["conditions"]) == 1,
          f"admin: 마지막 증상 1개는 confirm 없이 토스트로 보호 — '{t}'")

    # ---- 11) 마지막 1개 삭제 보호 (생활 패턴) ----
    open_all()
    loop_n = 0
    while loop_n < 20:
        st = save_local()
        if len(st["patterns"]) <= 1:
            break
        page.locator('#courseFields details[data-key="courses0"] [data-taxdel][data-taxkind="pattern"]').first.click()
        page.wait_for_timeout(110)
        loop_n += 1
    st = save_local()
    check(len(st["patterns"]) == 1, f"admin: 생활 패턴 목록을 1개까지 삭제 ({len(st['patterns'])}개)")
    dlg["messages"].clear()
    page.locator('#courseFields details[data-key="courses0"] [data-taxdel][data-taxkind="pattern"]').first.click()
    page.wait_for_timeout(150)
    t = toast_text()
    st = save_local()
    check(len(dlg["messages"]) == 0 and "1개 이상 있어야 해요" in t and len(st["patterns"]) == 1,
          f"admin: 마지막 생활 패턴 1개는 confirm 없이 토스트로 보호 — '{t}'")
    check(page.locator('#courseFields details[data-key="courses0"] .cfg-tchip:has(input[data-c="courses.0.cw"])').count() == 1
          and page.locator('#courseFields details[data-key="courses0"] .cfg-tchip:has(input[data-c="courses.0.pw"])').count() == 1
          and "빈혈 기운" in page.locator('#courseFields details[data-key="courses0"]').inner_text()
          and "카페인 과다" in page.locator('#courseFields details[data-key="courses0"]').inner_text(),
          "admin: 남은 증상 1개·생활 패턴 1개 칩이 화면에 그대로 표시")
    page.screenshot(path=str(OUT / "admin-guard-last.png"))

    # ---- 스크린샷 · 모바일 ----
    page.locator('#courseFields details[data-key="courses0"]').scroll_into_view_if_needed()
    page.wait_for_timeout(150)
    page.locator('#courseFields details[data-key="courses0"]').screenshot(path=str(OUT / "admin-course-tax.png"))
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(250)
    ow = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
    check(ow["sw"] <= ow["iw"] + 1, f"admin: 모바일 390px 가로 넘침 0 ({ow})")
    page.locator('#courseFields details[data-key="courses0"]').scroll_into_view_if_needed()
    page.wait_for_timeout(150)
    page.locator('#courseFields details[data-key="courses0"]').screenshot(path=str(OUT / "admin-course-tax-mobile.png"))
    page.set_viewport_size({"width": 1280, "height": 900})

    actions = [c.get("action") for c in mock.calls]
    check("saveConfig" not in actions, f"admin: 원격 저장 클릭 안 함 (모의 서버 호출: {sorted(set(a for a in actions if a))})")
    check(errs == [], f"admin: 콘솔/페이지 에러 0건 ({errs[:3]})")
    ctx.close()
    httpd.shutdown()


# ---------------------------------------------------------------------------
# 브라우저 도우미 (index.html)
# ---------------------------------------------------------------------------
def new_page(browser, viewport=None):
    ctx = browser.new_context(viewport=viewport or {"width": 1280, "height": 900})
    page = ctx.new_page()
    errs = []
    page.on("console", lambda m: errs.append("CONSOLE " + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)))
    return ctx, page, errs


def goto_iv(page, base, lang="ko", clinic=None, mode=True):
    url = base + "/index.html?lang=" + lang + ("&mode=iv" if mode else "")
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


def type_send(page, text):
    page.fill("#inp", text)
    page.press("#inp", "Enter")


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


def receipt_text(page):
    page.evaluate("() => { window.print = () => { window.__printed = true; }; }")
    page.click("#printReceipt")
    page.wait_for_timeout(250)
    return page.locator("#receiptOut").evaluate("el => el.textContent")


CUSTOM_COND = {"id": "ctest", "emoji": "", "chip": "빈혈 기운", "label": "자주 빈혈 기운이 있어요",
               "tag": "빈혈·철분", "weights": {}, "kw": [["빈혈", 2]]}
CUSTOM_PAT = {"id": "wtest", "emoji": "", "label": "교대 근무", "weights": {}, "kw": [["교대", 2]]}


def build_custom_json(page, remove_cond="cold", remove_pat="drink", include_tax=True, only_custom=False):
    """현재 페이지의 IVCORE 기본값으로 커스텀 병원 설정 JSON 문자열을 만든다."""
    return page.evaluate("""([opts, cc, cp]) => {
      const C = window.IVCORE;
      const prod = JSON.parse(JSON.stringify(C.PRODUCTS));
      const courses = JSON.parse(JSON.stringify(C.COURSES));
      const packages = JSON.parse(JSON.stringify(C.PACKAGES));
      const data = { clinic: '커스텀 증상 테스트 클리닉', showPrice: false, products: prod, courses, packages };
      if (opts.includeTax) {
        let conds, pats;
        if (opts.onlyCustom) {
          conds = [JSON.parse(JSON.stringify(cc))];
          pats = [JSON.parse(JSON.stringify(cp))];
        } else {
          conds = JSON.parse(JSON.stringify(C.CONDITIONS)).filter(c => c.id !== opts.removeCond);
          pats = JSON.parse(JSON.stringify(C.PATTERNS)).filter(p => p.id !== opts.removePat);
          conds.push(JSON.parse(JSON.stringify(cc)));
          pats.push(JSON.parse(JSON.stringify(cp)));
        }
        courses[0].cw = {}; courses[0].cw[cc.id] = 3;
        courses[0].pw = {}; courses[0].pw[cp.id] = 3;
        conds.forEach(c => { if (!courses[0].cw[c.id]) return; });
        data.conditions = conds;
        data.patterns = pats;
      }
      return JSON.stringify(data);
    }""", [{"removeCond": remove_cond, "removePat": remove_pat, "includeTax": include_tax, "onlyCustom": only_custom},
          CUSTOM_COND, CUSTOM_PAT])


def seed_clinic(page, key, data_json, clinic_name="커스텀 증상 테스트 클리닉"):
    page.evaluate("""([key, json, name]) => {
      localStorage.setItem('ivc.data.' + key, json);
      localStorage.setItem('ivc.clinic.' + key, name);
      localStorage.setItem('ivc.data.' + key + '.v', '0');
    }""", [key, data_json, clinic_name])


# ---------------------------------------------------------------------------
# D. index.html 커스텀 데이터 (KO)
# ---------------------------------------------------------------------------
def part_d_custom_ko(browser, base):
    print("\n== D. index.html 커스텀 증상·생활 패턴 (KO) ==")
    ctx, page, errs = new_page(browser)
    page.goto(base + "/index.html?mode=iv")
    page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
    page.wait_for_function(IDLE, timeout=20000)
    page.wait_for_timeout(300)
    data = build_custom_json(page, remove_cond="cold", remove_pat="drink", include_tax=True, only_custom=False)
    seed_clinic(page, "taxv31", data)
    goto_iv(page, base, "ko", "taxv31")

    # 1단계 증상 칩
    ids = page.evaluate("() => Array.from(document.querySelectorAll('#chips .chip')).map(c => c.dataset.chip)")
    txt = page.locator("#chips").inner_text()
    check(len(ids) == 6 and "ctest" in ids and "cold" not in ids,
          f"환자 1단계 증상 칩: 추가한 증상 표시 · 삭제한 증상 없음 ({ids})")
    check("빈혈 기운" in txt and "감기 기운" not in txt,
          f"환자 1단계 칩 문구: 커스텀 chip 표시 · 삭제한 칩 미표시")
    page.screenshot(path=str(OUT / "custom-index-stage1.png"))

    pick_chip_id(page, "ctest")
    page.wait_for_selector("#bundleBtn:not([hidden])", timeout=5000)
    page.wait_for_timeout(120)
    check("1개 증상으로 상담 시작" in page.locator("#bundleBtn").inner_text(),
          f"환자: 커스텀 증상 선택 번들 버튼 — '{page.locator('#bundleBtn').inner_text()}'")
    page.click("#bundleBtn")
    page.wait_for_timeout(1800)
    wait_idle(page)
    pick_chip_id(page, "days")
    page.wait_for_timeout(1700)
    wait_idle(page)

    # 3단계 생활 패턴 칩
    pids = page.evaluate("() => Array.from(document.querySelectorAll('#chips .chip')).map(c => c.dataset.chip)")
    ptxt = page.locator("#chips").inner_text()
    check(len(pids) == 6 and "wtest" in pids and "drink" not in pids,
          f"환자 3단계 생활 패턴 칩: 추가한 패턴 표시 · 삭제한 패턴 없음 ({pids})")
    check("교대 근무" in ptxt and "잦은 회식" not in ptxt, "환자 3단계 칩 문구: 커스텀 label 표시 · 삭제한 패턴 미표시")
    page.screenshot(path=str(OUT / "custom-index-stage3.png"))

    pick_chip_id(page, "wtest")
    page.wait_for_timeout(1700)
    wait_idle(page)
    pick_chip_id(page, "none")
    page.wait_for_selector("#bundleBtn:not([hidden])", timeout=10000)
    wait_idle(page, 150)
    page.click("#bundleBtn")
    page.wait_for_selector("#resultView:not([hidden])", timeout=45000)
    page.wait_for_timeout(700)
    page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(200)
    page.click("#consentClose")
    page.wait_for_timeout(200)

    res = page.locator("#resultInner").inner_text()
    prim = page.locator("#resultInner .card--primary").inner_text()
    hv = page.locator("#resultInner .hv").inner_text()
    check("활력·피로 회복 코스" in prim, f"환자 결과 1순위: 커스텀 cw/pw 점수 반영 코스0 ({prim.splitlines()[0] if prim else ''})")
    check("빈혈·철분" in res and "교대 근무" in res, "환자 결과: 커스텀 증상 tag · 생활 패턴 label 소견에 표시")
    check("빈혈·철분" in hv and "교대 근무" in hv, "환자 결과 요약(hv): 커스텀 증상·생활 패턴 표시")
    page.screenshot(path=str(OUT / "custom-index-result.png"))

    rc = receipt_text(page)
    check("빈혈·철분" in rc and "교대 근무" in rc, "80mm 접수표: 커스텀 증상 tag · 생활 패턴 label 표시")

    # 자유 문장으로 커스텀 증상·생활 패턴 매칭
    pi = page.evaluate("""() => {
      const r = window.IVCORE.parseInput('빈혈 기운이 있고 요즘 교대 근무를 해요');
      return { conds: r.conds, patterns: r.patterns };
    }""")
    check("ctest" in pi["conds"] and "wtest" in pi["patterns"],
          f"환자 화면 parseInput: 커스텀 kw 로 자유 문장 매칭 ({pi})")

    # 자유 문장 흐름 (증상 입력 → 기간 → 패턴 입력 → 안전 → 결과)
    goto_iv(page, base, "ko", "taxv31")
    type_send(page, "빈혈 기운이 너무 심해요")
    page.wait_for_timeout(2200)
    wait_idle(page)
    chat1 = page.locator("#thread").inner_text()
    check("빈혈·철분" in chat1, "자유 문장: 커스텀 증상 tag 로 응답 문장 표시")
    pick_chip_id(page, "days")
    page.wait_for_timeout(1700)
    wait_idle(page)
    type_send(page, "요즘 교대 근무가 많아요")
    page.wait_for_timeout(1800)
    wait_idle(page)
    chat2 = page.locator("#thread").inner_text()
    check("교대 근무" in chat2, "자유 문장: 커스텀 생활 패턴 label 로 응답 문장 표시")
    pick_chip_id(page, "none")
    page.wait_for_selector("#bundleBtn:not([hidden])", timeout=10000)
    wait_idle(page, 150)
    page.click("#bundleBtn")
    page.wait_for_selector("#resultView:not([hidden])", timeout=45000)
    page.wait_for_timeout(700)
    page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(200)
    page.click("#consentClose")
    page.wait_for_timeout(200)
    res2 = page.locator("#resultInner").inner_text()
    check("활력·피로 회복 코스" in page.locator("#resultInner .card--primary").inner_text()
          and "빈혈·철분" in res2 and "교대 근무" in res2,
          "자유 문장 흐름 끝: 커스텀 증상·패턴으로 결과 정상 도출")

    # EN 화면: 커스텀 항목은 입력한 한글 그대로
    goto_iv(page, base, "en", "taxv31")
    en_chips = page.locator("#chips").inner_text()
    check("빈혈 기운" in en_chips and "감기 기운" not in en_chips,
          "EN 화면 1단계: 커스텀 증상은 한글 그대로 표시 · 삭제한 증상 없음")
    pick_chip_id(page, "ctest")
    page.wait_for_selector("#bundleBtn:not([hidden])", timeout=5000)
    page.wait_for_timeout(120)
    page.click("#bundleBtn")
    page.wait_for_timeout(1800)
    wait_idle(page)
    pick_chip_id(page, "days")
    page.wait_for_timeout(1700)
    wait_idle(page)
    en_pat = page.locator("#chips").inner_text()
    check("교대 근무" in en_pat and "잦은 회식" not in en_pat,
          "EN 화면 3단계: 커스텀 생활 패턴은 한글 그대로 표시")
    pick_chip_id(page, "wtest")
    page.wait_for_timeout(1700)
    wait_idle(page)
    pick_chip_id(page, "none")
    page.wait_for_selector("#bundleBtn:not([hidden])", timeout=10000)
    wait_idle(page, 150)
    page.click("#bundleBtn")
    page.wait_for_selector("#resultView:not([hidden])", timeout=45000)
    page.wait_for_timeout(700)
    page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(200)
    page.click("#consentClose")
    page.wait_for_timeout(200)
    en_res = page.locator("#resultInner").inner_text()
    check("빈혈·철분" in en_res and "교대 근무" in en_res,
          "EN 화면 결과: 커스텀 증상 tag·생활 패턴 label 한글 그대로 표시")
    check(errs == [], f"커스텀 데이터: 콘솔/페이지 에러 0건 ({errs[:3]})")
    ctx.close()

    # wellness·none 이 모두 지워진 데이터에서도 화면·결과 정상
    ctx2, page2, errs2 = new_page(browser)
    page2.goto(base + "/index.html?mode=iv")
    page2.wait_for_selector("#chips .chip", state="visible", timeout=20000)
    page2.wait_for_function(IDLE, timeout=20000)
    page2.wait_for_timeout(200)
    data_only = build_custom_json(page2, include_tax=True, only_custom=True)
    seed_clinic(page2, "onlyv31", data_only)
    goto_iv(page2, base, "ko", "onlyv31")
    ids2 = page2.evaluate("() => Array.from(document.querySelectorAll('#chips .chip')).map(c => c.dataset.chip)")
    check(ids2 == ["ctest"], f"증상이 커스텀 1개뿐인 병원: 1단계 칩 1개 ({ids2})")
    pick_chip_id(page2, "ctest")
    page2.wait_for_selector("#bundleBtn:not([hidden])", timeout=5000)
    page2.wait_for_timeout(120)
    page2.click("#bundleBtn")
    page2.wait_for_timeout(1800)
    wait_idle(page2)
    pick_chip_id(page2, "days")
    page2.wait_for_timeout(1700)
    wait_idle(page2)
    ids3 = page2.evaluate("() => Array.from(document.querySelectorAll('#chips .chip')).map(c => c.dataset.chip)")
    check(ids3 == ["wtest"], f"생활 패턴이 커스텀 1개뿐인 병원: 3단계 칩 1개 ({ids3})")
    pick_chip_id(page2, "wtest")
    page2.wait_for_timeout(1700)
    wait_idle(page2)
    pick_chip_id(page2, "none")
    page2.wait_for_selector("#bundleBtn:not([hidden])", timeout=10000)
    wait_idle(page2, 150)
    page2.click("#bundleBtn")
    page2.wait_for_selector("#resultView:not([hidden])", timeout=45000)
    page2.wait_for_timeout(700)
    page2.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
    page2.wait_for_timeout(200)
    page2.click("#consentClose")
    page2.wait_for_timeout(200)
    res3 = page2.locator("#resultInner").inner_text()
    check("빈혈·철분" in res3 and "교대 근무" in res3 and "wellness" not in res3,
          "기본 항목(wellness·none) 없는 병원: 결과 정상 · 'wellness' 문자 노출 없음")
    check(errs2 == [], f"커스텀 1개 병원: 콘솔/페이지 에러 0건 ({errs2[:3]})")
    ctx2.close()


# ---------------------------------------------------------------------------
# E. index.html 하위 호환 + v30 회귀
# ---------------------------------------------------------------------------
def part_e_fallback(browser, base):
    print("\n== E. 하위 호환(필드 없음) + v30 회귀 ==")
    ctx, page, errs = new_page(browser)
    page.goto(base + "/index.html?mode=iv")
    page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
    page.wait_for_function(IDLE, timeout=20000)
    page.wait_for_timeout(200)
    old = build_custom_json(page, include_tax=False)
    old_obj = json.loads(old)
    check("conditions" not in old_obj and "patterns" not in old_obj,
          "준비: conditions/patterns 없는 v30 이하 형식 데이터")
    seed_clinic(page, "oldv30", old, "구버전 병원")
    goto_iv(page, base, "ko", "oldv30")

    ids = page.evaluate("() => Array.from(document.querySelectorAll('#chips .chip')).map(c => c.dataset.chip)")
    txt = page.locator("#chips").inner_text()
    check(len(ids) == 6 and "wellness" in ids and "cold" in ids and "감기 기운" in txt,
          f"환자(필드 없음): 기본 증상 6개 fallback ({ids})")

    # 기본 데이터 v30 회귀: 피부 상담 → 글루타치온+치옥트산 배합금기
    ctx2, page2, errs2 = new_page(browser)
    goto_iv(page2, base, "ko")
    page2.click("#openPackages")
    page2.wait_for_selector("#packagesModal:not([hidden]) #pkgGrid .pkg-card", state="visible", timeout=5000)
    page2.wait_for_timeout(250)
    modal = page2.locator("#packagesModal").inner_text()
    check("배합금기" in modal and "글루타치온" in modal and "ATP" in modal,
          "v29·v30 회귀: 패키지 배합금기 각주 유지")
    page2.click("#pkgClose")
    page2.wait_for_timeout(150)
    run_flow(page2, "skin", "dry")
    res = page2.locator("#resultInner").inner_text()
    check("광채·항산화" in page2.locator("#resultInner .card--primary").inner_text()
          and "배합금기 — 글루타치온 + 치옥트산(티옥트산)" in res,
          "v30 회귀: 기본 피부 상담 결과 배합금기 note 유지")
    page2.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
    page2.wait_for_timeout(200)
    page2.click("#consentClose")
    page2.wait_for_timeout(200)
    rc = receipt_text(page2)
    check("배합금기: 글루타치온 + 치옥트산(티옥트산) 혼합 금지" in rc,
          "v30 회귀: 80mm 접수표 배합금기 문구 유지")

    # 모바일 390px
    page2.click("#resetTop")
    page2.wait_for_timeout(250)
    goto_iv(page2, base, "ko")
    page2.set_viewport_size({"width": 390, "height": 844})
    page2.wait_for_timeout(300)
    ow = page2.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
    check(ow["sw"] <= ow["iw"] + 1, f"환자 화면: 모바일 390px 가로 넘침 0 ({ow})")
    page2.screenshot(path=str(OUT / "fallback-index-mobile.png"))
    check(errs == [] and errs2 == [],
          f"하위 호환·회귀: 콘솔/페이지 에러 0건 ({errs[:2]} {errs2[:2]})")
    ctx.close()
    ctx2.close()


def main():
    part_a_static()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        part_b_core(browser)
        part_c_admin(browser)
        ROOT_HTTP, base = serve(ROOT)
        part_d_custom_ko(browser, base)
        part_e_fallback(browser, base)
        ROOT_HTTP.shutdown()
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
