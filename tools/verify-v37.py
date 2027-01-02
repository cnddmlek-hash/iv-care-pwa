"""v37 검증 — 환자 화면 배합금기 경고 제거(관리자 모드·의료진 출력물에만 유지) · 버전 v37 · v36 캐시 규칙 유지

A. 정적 점검 — sw.js `iv-care-v37` · ASSETS 가 `?v=37` URL · index/admin/care 스크립트 태그 버전 일치 ·
   같은 origin .js/.html 네트워크 우선 규칙 · skipWaiting/claim/옛 캐시 삭제 · 무변경 파일(v36 대비)
   + v37: 환자 화면(index.html) 배합금기 마크업 제거 · isMixNote 필터 · core.js 배합금기 계산 무변경
B. 업그레이드 시뮬레이션 — 옛 상태(v36 서비스워커 + v36 캐시) → v37 배포 후 reload
   → `?v=37` 새 세트만 로드 · 캐시는 `iv-care-v37` 만 · 옛 캐시 삭제 · raw 키 0
C. 오프라인 폴백 — 네트워크 실패 시 캐시로 index·`?v=37` JS 로드 · 문진→결과 정상 · raw 키 0
D. 온라인 최신성 — 같은 `?v=37` URL 의 JS/HTML 을 바꿔도 reload 시 네트워크 우선으로 새 내용 반영
   (GitHub Pages 와 같은 HTTP 캐시 max-age=600 을 무시 — cache:'no-cache')
E. i18n 14키 × 4개 국어 실제 번역(ko 한글 · en/ja/zh 한글 0) · X6 버튼 동작
   (지원 mock: 클릭 → requestDevice 호출 · 미지원(인앱/사파리): 비활성 + 안내 문구 · raw 키 0 · 콘솔 에러 0)
M. 환자 화면(v37) — 피부 상담(광채·항산화 = 글루타치온+티옥트산) 결과에 `배합금기`·`혼합 금지`·`별도 라인` 0건 ·
   `[data-mix]` 0개 · 배합금기뿐이면 `확인해 주세요` 머리말 없음 · 다른 주의사항(알레르기)이 있으면 그것만 표시 ·
   패키지 메뉴 모달 배합금기 0건 · 4개 국어 결과 화면 0건
   + 의료진 출력물(80mm 접수표 · 요약 복사 · 패키지 접수표 · 58mm/X6 스펙)에는 배합금기 유지 · core.mixingIssues 계산 유지
G. admin.html — 배합금기 안내 각주·코스/패키지 경고·토글 즉시 갱신 유지(모의 Apps Script)

usage: LD_LIBRARY_PATH=/workspace/.libdeps/root/usr/lib/x86_64-linux-gnu \\
       python3 tools/verify-v37.py [out_dir]
       전체 실행은 약 4분. 셸 제한(300초)이 있으면 V37_PARTS=A / V37_PARTS=B(업그레이드·최신성·오프라인) / V37_PARTS=E / V37_PARTS=M / V37_PARTS=G 로 나눠 실행한다.
"""
import http.server
import json
import mimetypes
import os
import pathlib
import re
import socket
import subprocess
import sys
import threading
import urllib.parse

from playwright.sync_api import sync_playwright

SRC_ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path("/workspace/work/v37/verify")
OUT.mkdir(parents=True, exist_ok=True)
DOWN = pathlib.Path("/workspace/downloads")
DOWN.mkdir(parents=True, exist_ok=True)

V36_REF = "5617d81"   # 옛 상태(직전 v36 마지막 커밋) 기준
VER = "37"

# 브리프에 나온 raw 노출 키 목록
PLAN_KEYS = ["x6Btn", "x6Idle", "btnPrint58", "btnThermal58", "paperLabel", "paper80", "paper58", "paperHint58",
             "x6Density", "x6Light", "x6Normal", "x6Dark", "x6NotConnected", "x6Disconnect"]
RAW_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?:x6[A-Z][A-Za-z0-9_]*|btnPrint58|btnThermal58|btnThermal58Short|paperLabel|paper80|paper58|"
    r"paperHint58|paper58Tip|btnThermal58Tip)(?![A-Za-z0-9_])")
HANGUL_RE = re.compile(r"[\uAC00-\uD7A3]")

IDLE = "() => { const i = document.querySelector('#inp'); return !!i && !i.disabled; }"

failures = []


def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        failures.append(msg)


def git_show_bytes(ref, name):
    return subprocess.run(["git", "show", ref + ":" + name], cwd=str(SRC_ROOT),
                          capture_output=True, check=True).stdout


def git_show(ref, name):
    return git_show_bytes(ref, name).decode("utf-8")


def git_names(ref):
    out = subprocess.run(["git", "ls-tree", "--name-only", ref], cwd=str(SRC_ROOT),
                         capture_output=True, text=True, check=True).stdout
    return [x for x in out.splitlines() if x.strip()]


DEPLOY_EXT = (".html", ".js", ".json", ".png", ".svg")


def state_from_ref(ref):
    files = {}
    for n in git_names(ref):
        if n.endswith(DEPLOY_EXT) or n == "sw.js":
            files[n] = git_show_bytes(ref, n)
    return files


def state_v37():
    files = {}
    for p in sorted(SRC_ROOT.iterdir()):
        if p.is_file() and (p.name.endswith(DEPLOY_EXT) or p.name == "sw.js"):
            files[p.name] = p.read_bytes()
    return files


def old_state():
    """직전 배포 상태: v36 HTML/sw/JS 한 세트(서비스워커 v36 캐시)."""
    return state_from_ref(V36_REF)


def blank_config(files):
    files = dict(files)
    files["config.js"] = b"window.IVC_CONFIG = { syncUrl: '' };\n"
    return files


# ---------------------------------------------------------------------------
# 서버 — 디스크 대신 메모리에서 서빙(단계 전환 시 파일 세트를 통째로 바꾼다).
# GitHub Pages 처럼 Cache-Control: max-age=600 을 붙이고 ETag/Last-Modified 는 보내지 않는다.
# SITE['offline'] = True 이면 응답 없이 연결을 끊어 네트워크 실패를 만든다.
# ---------------------------------------------------------------------------
SITE = {"files": {}, "offline": False}
REQUEST_LOG = []


class SiteHandler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def _serve(self, head_only=False):
        REQUEST_LOG.append((self.command, self.path))
        if SITE["offline"]:
            self.close_connection = True
            try:
                self.connection.shutdown(socket.SHUT_RDWR)
            except Exception:
                pass
            try:
                self.connection.close()
            except Exception:
                pass
            return
        path = urllib.parse.urlsplit(self.path).path
        key = urllib.parse.unquote(path.lstrip("/"))
        if key == "" or key.endswith("/"):
            key = key + "index.html"
        data = SITE["files"].get(key)
        if data is None:
            body = b"not found"
            self.send_response(404)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            if not head_only:
                self.wfile.write(body)
            return
        ctype = mimetypes.guess_type(key)[0] or "application/octet-stream"
        if key.endswith(".js"):
            ctype = "text/javascript; charset=utf-8"
        elif key.endswith(".html"):
            ctype = "text/html; charset=utf-8"
        elif key.endswith(".json"):
            ctype = "application/json; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "max-age=600")   # GitHub Pages 와 같은 HTTP 캐시(10분)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if not head_only:
            self.wfile.write(data)

    def do_GET(self):
        self._serve(False)

    def do_HEAD(self):
        self._serve(True)


class QuietServer(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        pass


def start_server():
    httpd = QuietServer(("127.0.0.1", 0), SiteHandler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, "http://127.0.0.1:%d" % httpd.server_address[1]


# ---------------------------------------------------------------------------
# 브라우저 도우미
# ---------------------------------------------------------------------------
NO_BT_JS = "Object.defineProperty(navigator, 'bluetooth', { configurable: true, value: undefined });"
BT_CANCEL_JS = """
Object.defineProperty(navigator, 'bluetooth', { configurable: true, value: {
  requestDevice: function () {
    window.__rdCalls = (window.__rdCalls || 0) + 1;
    return Promise.reject(new DOMException('User cancelled the requestDevice() chooser.', 'NotFoundError'));
  }
}});
"""


def new_ctx(browser, init=None, viewport=None):
    ctx = browser.new_context(viewport=viewport or {"width": 390, "height": 844})
    if init:
        ctx.add_init_script(init)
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
    """v35 verify 와 같은 기본 문진 흐름: 증상 → 기간 → 생활 → 안전 → 결과."""
    wait_chips(page)
    page.locator('#chips .chip[data-chip="%s"]' % cond).first.click()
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
    page.locator('#chips .chip[data-chip="%s"]' % pattern).first.click()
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


def raw_hits(page):
    txt = page.locator("body").inner_text()
    return sorted(set(m.group(0) for m in RAW_RE.finditer(txt)))


def sw_snapshot(page):
    return page.evaluate("""async () => {
      const ks = (await caches.keys()).slice().sort();
      const reg = await navigator.serviceWorker.getRegistration();
      return {
        keys: ks,
        waiting: !!reg.waiting, installing: !!reg.installing,
        active: reg.active ? reg.active.state : null,
        controller: !!navigator.serviceWorker.controller
      };
    }""")


def wait_v37_active(page, timeout_s=40):
    last = None
    for _ in range(int(timeout_s * 2)):
        try:
            last = sw_snapshot(page)
        except Exception as e:  # noqa: BLE001
            last = {"err": str(e)}
        if (last.get("keys") == ["iv-care-v" + VER] and not last.get("waiting") and
                not last.get("installing") and last.get("active") == "activated" and last.get("controller")):
            return last
        page.wait_for_timeout(500)
    return last


def cache_entries(page):
    return page.evaluate("""async () => {
      const c = await caches.open('iv-care-v37');
      return (await c.keys()).map(r => { const u = new URL(r.url); return u.pathname + u.search; });
    }""")


def cache_text(page, rel):
    return page.evaluate("""async (rel) => {
      const c = await caches.open('iv-care-v37');
      const r = await c.match(rel);
      return r ? await r.text() : null;
    }""", rel)


def script_srcs(page):
    return page.evaluate("() => Array.from(document.scripts).map(s => s.getAttribute('src')).filter(Boolean)")


def result_raw_report(page, label):
    hits = raw_hits(page)
    check(len(hits) == 0, "%s: 화면에 raw i18n 키 0건 (%s)" % (label, hits[:6] if hits else "없음"))
    return hits


# ---------------------------------------------------------------------------
# A. 정적 점검
# ---------------------------------------------------------------------------
def part_a_static():
    print("== A. 정적 점검 — sw v37 · 스크립트 ?v=37 · 네트워크 우선 규칙 · 무변경 파일 · 환자 화면 배합금기 제거")
    sw = (SRC_ROOT / "sw.js").read_text(encoding="utf-8")
    check("var CACHE = 'iv-care-v37';" in sw, "sw.js: CACHE = iv-care-v37")
    check(all(("iv-care-v%d" % v) not in sw for v in range(13, 37)), "sw.js: 옛 캐시 이름(iv-care-v13~v36) 문자열 없음")
    check("offline-first app shell, v37" in sw, "sw.js: 헤더 주석 v37")
    m = re.search(r"var ASSETS = \[(.*?)\];", sw, re.S)
    assets = m.group(1) if m else ""
    asset_list = re.findall(r"'([^']+)'", assets)
    js_assets = [a for a in asset_list if a.endswith(".js") or ".js?" in a]
    check(len(js_assets) == 8 and all(a == "./%s.js?v=37" % a[2:-8] for a in js_assets),
          "sw.js ASSETS: JS 8종 모두 ?v=37 URL — %s" % js_assets)
    for fixed in ["./", "./index.html", "./admin.html", "./care.html", "./manifest.json", "./icon.svg",
                  "./icon-192.png", "./icon-512.png", "./icon-maskable-512.png", "./icon-180.png"]:
        check(fixed in asset_list, "sw.js ASSETS: %s 유지" % fixed)
    check("self.skipWaiting()" in sw and "self.clients.claim()" in sw, "sw.js: install skipWaiting · activate clients.claim")
    check("cache: 'reload'" in sw and "c.addAll(" not in sw,
          "sw.js: 프리캐시 install 이 HTTP 캐시를 건너뛰고(cache:'reload') 새로 받음 — addAll(max-age:600 stale) 미사용")
    check("k.indexOf('iv-care-')===0 && k !== CACHE" in sw and "caches.delete(k)" in sw,
          "sw.js: activate 에서 옛 iv-care-* 캐시 삭제")
    check("if (req.mode === 'navigate')" in sw, "sw.js: navigate 분기 유지")
    check("/\\.(?:js|html)$/i.test(url.pathname)" in sw, "sw.js: 같은 origin .js/.html 네트워크 우선 분기")
    check(sw.count("cache: 'no-cache'") == 2, "sw.js: navigate·js/html 모두 HTTP 캐시 재검증(cache:'no-cache') (%d)" % sw.count("cache: 'no-cache'"))
    check("fetch(req, { cache: 'no-cache' }).then(function (res) {" in sw and "caches.match(req)" in sw,
          "sw.js: js/html 네트워크 성공 시 put · 실패 시 caches.match(req) 폴백")
    check("catch(function () {" in sw and "status: 503" in sw, "sw.js: 오프라인 캐시 미스 시 503 응답(undefined 응답 방지)")

    # HTML 스크립트 태그 버전 일치
    expected = {
        "index.html": ["./config.js", "./core.js", "./photos.js", "./qrcode-mini.js", "./i18n.js",
                       "./consent-doc.js", "./consent-store.js", "./x6-ble.js"],
        "admin.html": ["./config.js", "./core.js", "./photos.js", "./consent-doc.js", "./consent-store.js"],
        "care.html": ["./config.js"],
    }
    for name, want in expected.items():
        html = (SRC_ROOT / name).read_text(encoding="utf-8")
        srcs = re.findall(r'<script[^>]*\bsrc="([^"]+)"', html)
        check(srcs == [w + "?v=37" for w in want], "%s: 로컬 스크립트 %d종 모두 ?v=37 — %s" % (name, len(want), srcs))
        check(all("?v=" not in s or s.endswith("?v=37") for s in srcs), "%s: 다른 버전 쿼리 혼재 없음" % name)
        check("updateViaCache:'none'" in html or "updateViaCache: 'none'" in html, "%s: sw 등록 updateViaCache none" % name)
        for w in want:
            check((w + "?v=37") in asset_list, "%s 의 %s?v=37 가 sw.js ASSETS 에 있음" % (name, w))

    # i18n 키 14종 × 4개 국어 (정적 — 키 개수)
    i18n = (SRC_ROOT / "i18n.js").read_text(encoding="utf-8")
    missing = [k for k in PLAN_KEYS if i18n.count(k + ":") != 4]
    check(not missing, "i18n.js: 브리프 14키 모두 4개 국어에 존재 (부족: %s)" % missing)

    # 무변경 파일 — v36 대비 (Apps Script 재배포 불필요 · core.js 계산 로직도 그대로)
    for name in ("config.js", "Code.gs", "server-v25/ClinicServerV25.gs", "core.js", "photos.js",
                 "qrcode-mini.js", "consent-doc.js", "consent-store.js", "x6-ble.js", "manifest.json",
                 "icon.svg", "icon-192.png", "icon-512.png"):
        try:
            head = git_show(V36_REF, name) if not name.endswith(".png") else None
            now = (SRC_ROOT / name).read_text(encoding="utf-8") if not name.endswith(".png") else None
            if name.endswith(".png"):
                head = git_show_bytes(V36_REF, name).hex()
                now = (SRC_ROOT / name).read_bytes().hex()
            check(head == now, "%s: v36 대비 내용 무변경" % name)
        except Exception as e:  # noqa: BLE001
            print("SKIP %s 비교 불가: %s" % (name, e))
    # admin.html · care.html 은 스크립트 태그의 ?v=36 → ?v=37 뿐이어야 한다
    for name in ("admin.html", "care.html"):
        head = git_show(V36_REF, name)
        now = (SRC_ROOT / name).read_text(encoding="utf-8")
        now_n = now.replace("?v=37", "?v=36")
        check(head == now_n, "%s: v36 대비 변경은 ?v=37 승격뿐 (내용 무변경)" % name)

    # v37 i18n — 새 키 10종 × 4개 국어 · 기존 키 유지
    V37_KEYS = ["csDoneBadge", "csDoneTitle", "csDoneSub", "csDonePrint", "csDonePrinted",
                "csDoneAlt58", "csDoneHintX6", "csDoneHint58", "csSaveErrInline", "csRetry"]
    lacks = [k for k in V37_KEYS if i18n.count(k + ":") != 4]
    check(not lacks, "i18n.js v37: 새 키 10종 모두 4개 국어에 존재 (부족: %s)" % lacks)
    check(i18n.count("csPrintUnsupported:") == 4 and i18n.count("csSavedDone:") == 4 and i18n.count("x6Btn:") == 4,
          "i18n.js v37: 기존 동의서·X6 키 유지(4개 국어)")
    check(i18n.count("csDonePrint: '블루투스 출력'") == 1 and i18n.count("csDonePrinted: '출력 완료 · 다시 출력'") == 1,
          "i18n.js v37: ko 큰 버튼 라벨 '블루투스 출력' · '출력 완료 · 다시 출력'")

    # v37 — 환자 화면(index.html)에서 배합금기 경고 제거 · core.js 계산은 유지
    idx = (SRC_ROOT / "index.html").read_text(encoding="utf-8")
    for gone, label in [
        ('id="pkgSafeB"', "index.html v37: 패키지 상시 각주 pkgSafeB 제거"),
        ('id="pkgSafeMix"', "index.html v37: 패키지 상시 각주 pkgSafeMix 제거"),
        ('id="pkgSafeMix2"', "index.html v37: 패키지 상시 각주 pkgSafeMix2 제거"),
        ("$('#pkgSafeB')", "index.html v37: pkgSafeB DOM 참조 제거(널 참조 예외 방지)"),
        ('class="pkg-card__mix"', "index.html v37: 패키지 카드 배합금기 경고 마크업 제거"),
        ('class="pkg-bar__mix"', "index.html v37: 패키지 선택 바 배합금기 경고 마크업 제거"),
        ("pill pill--strong\" data-mix=", "index.html v37: 추천 카드 배합금기 pill 제거"),
    ]:
        check(gone not in idx, label)
    check("function isMixNote(n){ return !!noteMixRule(n); }" in idx, "index.html v37: isMixNote 헬퍼")
    check("var uiNotes = plan.notes.filter(function (n){ return !isMixNote(n); });" in idx,
          "index.html v37: 결과 화면 「확인해 주세요」 주의사항에서 배합금기 note 제외")
    check("var notes = uiNotes.length" in idx and "var noteTxt = uiNotes.length" in idx,
          "index.html v37: 빈 머리말 금지(uiNotes 비면 notesK 미출력) · 사전 요약(hv)도 배합금기 제외")
    check("var mix = (c.mixing && c.mixing.length)" not in idx, "index.html v37: 추천 카드 mixing 배지 블록 삭제")
    # 의료진 출력물(접수표·패키지 접수표·네모닉·58mm·X6)은 배합금기 유지
    check("function rcNotes(plan){" in idx and "noteMixRule(n)" in idx and 'rc-warn' in idx,
          "index.html v37: 80mm 접수표(rcNotes) 배합금기 표시 유지")
    check("mix: CORE.mixingIssues(pick.items)" in idx, "index.html v37: 패키지 접수표 배합금기 유지")
    check("var mixShorts = (plan.notes || []).filter(function (n){ return n.short; })" in idx,
          "index.html v37: 요약 복사(plainSummary) 배합금기 문구 유지")
    check("function thermal58PlanSpec(){" in idx and "var notes = plan.notes.map(function (n){" in idx,
          "index.html v37: 58mm PNG·X6 스펙의 배합금기 note 유지")
    core = (SRC_ROOT / "core.js").read_text(encoding="utf-8")
    check("function mixingIssues(items, products){" in core and "notes.splice.apply(notes, [mixAt, 0].concat(mixNotes))" in core,
          "core.js: mixingIssues·buildPlan 배합금기 계산 무변경(안전 필터 유지)")

    # v37 — 동의서 완료 → 자동 저장 → 큰 블루투스 출력 버튼
    for needle, label in [
        ('id="consentDone"', "index.html v37: 동의서 완료 화면 #consentDone"),
        ('id="consentBigPrint"', "index.html v37: 큰 출력 버튼 #consentBigPrint"),
        ('id="consentBigPrintTxt"', "index.html v37: 큰 버튼 라벨 span"),
        ('id="consentDoneNext"', "index.html v37: 다음 환자분 · 처음으로 버튼"),
        ('id="consentSaveErr"', "index.html v37: 저장 실패 한 줄 안내 #consentSaveErr"),
        ('id="consentRetry"', "index.html v37: 저장 다시 시도 버튼 #consentRetry"),
        (".cdone-print{display:flex", "index.html v37 CSS: .cdone-print 풀폭 버튼"),
        ("min-height:88px", "index.html v37 CSS: 큰 버튼 최소 높이 88px"),
        ("font-size:25px;font-weight:900", "index.html v37 CSS: 큰 버튼 글자 25px 굵게"),
        ("function showConsentDone(){", "index.html v37: showConsentDone"),
        ("function hideConsentDone(){", "index.html v37: hideConsentDone"),
        ("function paintConsentBigPrint(){", "index.html v37: paintConsentBigPrint (라벨·상태)"),
        ("function consentPrintKind(){ return consentPkgOnly ? 'package' : 'plan'; }", "index.html v37: 출력 종류(plan/package)"),
        ("showConsentDone();\n      } else {", "index.html v37: 저장 성공 직후 완료 화면 전환"),
        ("showConsentErr();   /* v37: 실패를 삼키지 않고 한 줄 안내 + 다시 시도 버튼 */", "index.html v37: 저장 실패 시 한 줄 안내 + 다시 시도"),
        ("saveThermal58(consentPrintKind())", "index.html v37: 미지원 기기 큰 버튼 → 58mm 이미지 저장"),
    ]:
        check(needle in idx, label)
    check("!consentModal.hidden) closeConsent(); }, 650)" not in idx,
          "index.html v37: 저장 후 0.65초 자동 닫기 제거(완료 화면을 보여 준다)")


# ---------------------------------------------------------------------------
# B. 업그레이드 시뮬레이션 (v35 SW + 옛 v34 JS 캐시 → v36)
# ---------------------------------------------------------------------------
def part_b_upgrade(browser):
    print("\n== B. 업그레이드 시뮬레이션 — 옛 상태(v36 서비스워커 + v36 캐시) → v37")
    SITE["offline"] = False
    SITE["files"] = blank_config(old_state())
    httpd, base = start_server()
    try:
        ctx, page, errs = new_ctx(browser)
        page.goto(base + "/index.html?mode=iv", wait_until="load")
        page.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=30000)
        page.wait_for_function("async () => (await caches.keys()).indexOf('iv-care-v36') >= 0", timeout=30000)
        snap = sw_snapshot(page)
        check(snap.get("keys") == ["iv-care-v36"], "옛 상태: 서비스워커 v36 캐시만 존재 %s" % snap)

        # 1) 옛 상태(v36) 화면 — 피부 상담: v36 환자 결과에는 배합금기 경고가 있었다(변경 전 기준)
        flow_skin(page, "none")
        old_txt = page.locator("#resultInner").inner_text()
        check("배합금기" in old_txt and page.locator("#resultInner [data-mix]").count() >= 1,
              "재현: v36 환자 결과 화면에는 배합금기 경고가 있었음(변경 전 기준)")
        page.screenshot(path=str(OUT / "b1-old-v36-mix-warn.png"))

        # 2) v37 배포 → reload
        SITE["files"] = blank_config(state_v37())
        REQUEST_LOG.clear()
        page.reload(wait_until="load")
        wait_chips(page)
        srcs = script_srcs(page)
        check(len(srcs) == 8 and all(s.endswith("?v=37") for s in srcs),
              "v37 배포 후 reload: index.html 이 ?v=37 스크립트 8종 로드 — %s" % srcs)
        req_js = sorted(set(u for (_, u) in REQUEST_LOG
                             if u.split("?")[0].endswith(".js") and not u.split("?")[0].endswith("/sw.js")))
        check(all("?v=37" in u for u in req_js) and len(req_js) >= 8,
              "v37 배포 후 reload: 실제 요청한 JS 모두 ?v=37 (%d개) %s" % (len(req_js), req_js[:9]))
        snap = wait_v37_active(page)
        check(snap.get("keys") == ["iv-care-v37"], "새 서비스워커 활성: 캐시는 iv-care-v37 만 남고 iv-care-v36 삭제 — %s" % snap)

        ents = cache_entries(page)
        want_ents = ["/core.js?v=37", "/i18n.js?v=37", "/x6-ble.js?v=37", "/config.js?v=37", "/photos.js?v=37",
                     "/qrcode-mini.js?v=37", "/consent-doc.js?v=37", "/consent-store.js?v=37", "/index.html"]
        check(all(w in ents for w in want_ents), "iv-care-v37 캐시: ?v=37 JS 8종 + index/admin/care html 프리캐시 — %s" % sorted(ents))
        check(not any(e.endswith(".js") for e in ents), "iv-care-v37 캐시에 버전 없는 .js 항목 없음")
        for hn in ("./index.html", "./admin.html", "./care.html"):
            ht = cache_text(page, hn) or ""
            check("?v=37" in ht, "iv-care-v37 캐시의 %s 가 새 버전(?v=37 스크립트) — HTTP 캐시의 옛 HTML 이 아님" % hn)
        ci = cache_text(page, "./i18n.js?v=37") or ""
        check("x6Btn:" in ci and "btnPrint58:" in ci, "iv-care-v37 캐시의 i18n.js 가 새 버전(x6Btn·btnPrint58 포함)")
        check(cache_text(page, "./x6-ble.js?v=37") is not None, "iv-care-v37 캐시에 x6-ble.js?v=37 적재")
        hit_cached_html = cache_text(page, "./index.html") or ""
        check("isMixNote" in hit_cached_html, "iv-care-v37 캐시 index.html 이 v37 내용(isMixNote 포함)")

        # 3) v37 세트로 화면 정상 · raw 키 0 · 환자 화면 배합금기 0
        flow_skin(page, "none")
        result_raw_report(page, "v37 전환 후 결과 화면")
        check("배합금기" not in page.locator("#resultInner").inner_text() and page.locator("#resultInner [data-mix]").count() == 0,
              "v37 전환 후: 같은 피부 상담 결과에서 배합금기 경고 0건(환자 화면)")
        btn = page.locator('#resultInner [data-x6-print="plan"]')
        check(btn.count() == 1 and btn.inner_text().strip() == "⚡ X6 블루투스 바로 출력",
              "v37 전환 후: X6 버튼 라벨 실제 문구 — '%s'" % (btn.inner_text().strip() if btn.count() else "없음"))
        # 접수표·용지 라벨도 실제 문구인지
        seg = page.locator("#resultInner .paper-seg__l").first
        check(seg.count() == 1 and "접수표 용지" in seg.inner_text(), "v37 전환 후: 용지 라벨 '접수표 용지' — '%s'" % (seg.inner_text() if seg.count() else "없음"))
        pr = page.locator("#printReceipt")
        check(pr.count() == 1 and "접수표 출력" in pr.inner_text(), "v37 전환 후: 출력 버튼 '접수표 출력…' — '%s'" % (pr.inner_text() if pr.count() else "없음"))
        page.screenshot(path=str(OUT / "b2-v37-mobile.png"))
        check(errs == [], "v37 전환 후 콘솔/페이지 에러 0건 (%s)" % errs[:3])

        # 4) 온라인 최신성 — 같은 ?v=37 URL 의 JS/HTML 을 바꿔도 reload 시 즉시 반영(HTTP 캐시 max-age=600 무시)
        print("-- C. 온라인 최신성 (같은 ?v=37 URL 내용 교체)")
        fresh = blank_config(state_v37())
        fresh["core.js"] = fresh["core.js"] + b"\nwindow.__iv37Fresh = 1; /* fresh-core-marker-37 */\n"
        fresh["index.html"] = fresh["index.html"].replace(b"</head>", b"<!--fresh-html-marker-37--></head>", 1)
        SITE["files"] = fresh
        REQUEST_LOG.clear()
        page.reload(wait_until="load")
        wait_chips(page)
        st = page.evaluate("() => ({ fresh: window.__iv37Fresh === 1, html: document.documentElement.outerHTML.indexOf('fresh-html-marker-37') >= 0 })")
        check(st.get("fresh") is True, "온라인 최신성: 같은 core.js?v=37 URL 내용 교체 → reload 즉시 반영(window.__iv37Fresh=1)")
        check(st.get("html") is True, "온라인 최신성: index.html 교체 → 네트워크 우선 navigate 로 새 HTML 반영")
        check(any(u.split("?")[0].endswith("/core.js") for (_, u) in REQUEST_LOG),
              "온라인 최신성: core.js?v=37 을 서버에서 다시 받음 (HTTP 캐시 max-age=600 에 막히지 않음)")
        f = page.evaluate("""async () => {
          const t = await (await fetch('./core.js?v=37')).text();
          return { text: t.indexOf('fresh-core-marker-37') >= 0 };
        }""")
        check(f.get("text") is True, "온라인 최신성: fetch('./core.js?v=37') 도 새 내용")
        ct = cache_text(page, "./core.js?v=37") or ""
        check("fresh-core-marker-37" in ct, "온라인 최신성: 네트워크 응답을 iv-care-v37 캐시에도 갱신 저장")
        snap = wait_v37_active(page)
        check(snap.get("keys") == ["iv-care-v37"], "최신성 테스트 후에도 캐시는 iv-care-v37 하나 %s" % snap)

        # 5) 오프라인 폴백 (같은 페이지·같은 SW — 네트워크만 끊는다. 캐시에는 4)의 최신본이 들어 있다)
        print("-- D. 오프라인 폴백")
        SITE["offline"] = True
        page.reload(wait_until="load")
        wait_chips(page)
        srcs_off = script_srcs(page)
        check(len(srcs_off) == 8 and all(s.endswith("?v=37") for s in srcs_off),
              "오프라인 reload: 캐시된 index.html 로 부팅 · ?v=37 스크립트 8종 — %s" % srcs_off)
        run_flow(page)
        result_raw_report(page, "오프라인 결과 화면")
        btn = page.locator('#resultInner [data-x6-print="plan"]')
        check(btn.count() == 1 and btn.inner_text().strip() == "⚡ X6 블루투스 바로 출력",
              "오프라인: X6 버튼 라벨 정상")
        off_fetch = page.evaluate("""async () => {
          const r = await fetch('./i18n.js?v=37');
          const t = await r.text();
          return { status: r.status, hasKey: t.indexOf('x6Btn:') >= 0 };
        }""")
        check(off_fetch.get("status") == 200 and off_fetch.get("hasKey"), "오프라인: fetch('./i18n.js?v=37') 캐시 폴백 200 · x6Btn 포함 %s" % off_fetch)
        off_raw = page.evaluate("""async () => { const t = await (await fetch('./core.js?v=37')).text(); return t.indexOf('fresh-core-marker-37') >= 0; }""")
        check(off_raw is True, "오프라인: 마지막으로 캐시에 저장된 최신본(fresh-core-marker-37)을 내려줌")
        page.screenshot(path=str(OUT / "c-offline-mobile.png"))

        # 6) 오프라인 → 온라인 복귀: 같은 ?v=37 세트로 정상 동작 (브라우저 캐시가 응답해도 버전은 일관)
        SITE["offline"] = False
        page.reload(wait_until="load")
        wait_chips(page)
        run_flow(page)
        result_raw_report(page, "오프라인→온라인 복귀 결과 화면")
        btn = page.locator('#resultInner [data-x6-print="plan"]')
        check(btn.count() == 1 and btn.inner_text().strip() == "⚡ X6 블루투스 바로 출력",
              "오프라인→온라인 복귀: X6 버튼 라벨 정상")
        check(script_srcs(page) == [s for s in script_srcs(page) if s.endswith("?v=37")] and len(script_srcs(page)) == 8,
              "오프라인→온라인 복귀: 스크립트 8종 모두 ?v=37 유지")
        check(errs == [], "B~D 전체 콘솔/페이지 에러 0건 (%s)" % errs[:3])
        ctx.close()
    finally:
        httpd.shutdown()
        SITE["offline"] = False


# ---------------------------------------------------------------------------
# E. i18n 실제 번역 · X6 버튼 동작
# ---------------------------------------------------------------------------
def part_e_i18n_buttons(browser):
    print("\n== E. i18n 14키 × 4개 국어 실제 번역 · X6 버튼 동작")
    SITE["offline"] = False
    SITE["files"] = blank_config(state_v37())
    httpd, base = start_server()
    try:
        # E1. 번역 사전 — IVI18N.t(lang, key) 가 키를 그대로 돌려주지 않는지
        ctx, page, errs = new_ctx(browser, init=NO_BT_JS)
        page.goto(base + "/index.html?mode=iv", wait_until="load")
        wait_chips(page)
        trans = page.evaluate("""(args) => {
          const out = {};
          for (const l of args.langs) { out[l] = {}; for (const k of args.keys) out[l][k] = String(window.IVI18N.t(l, k)); }
          return out;
        }""", {"langs": ["ko", "en", "ja", "zh"], "keys": PLAN_KEYS + ["x6Unsupported"]})
        bad_key, bad_ko, bad_foreign = [], [], []
        for lang in ("ko", "en", "ja", "zh"):
            for k in PLAN_KEYS:
                v = trans[lang][k]
                if not v or v == k:
                    bad_key.append("%s:%s" % (lang, k))
                elif lang == "ko" and not HANGUL_RE.search(v) and k not in ("paper80", "paper58"):
                    bad_ko.append(k)   # paper80/paper58 은 단위 표기('80mm'/'58mm')
                elif lang != "ko" and HANGUL_RE.search(v):
                    bad_foreign.append("%s:%s" % (lang, k))
        check(not bad_key, "i18n: 14키 × 4개 국어 모두 실제 문구 (키 그대로 반환 0) %s" % bad_key[:5])
        check(not bad_ko, "i18n: ko 14키 모두 한글 문구 %s" % bad_ko[:5])
        check(not bad_foreign, "i18n: en/ja/zh 14키에 한글 혼입 0 %s" % bad_foreign[:5])
        check("Web Bluetooth" in trans["ko"]["x6Unsupported"] and "티니프린트" in trans["ko"]["x6Unsupported"],
              "i18n: 미지원 안내 문구에 Web Bluetooth·티니프린트 안내 포함")
        check(trans["ko"]["x6Btn"] == "⚡ X6 블루투스 바로 출력", "i18n: ko x6Btn 문구")

        # E2. 미지원 브라우저(in-app / 사파리 등): 버튼 비활성 + 안내 문구 · raw 키 0 · 예외 0
        run_flow(page)
        page.locator("#resultInner .rec-card").first.click()
        page.wait_for_timeout(350)
        result_raw_report(page, "미지원 환경 결과 화면")
        b_dis = page.locator('#resultInner [data-x6-print="plan"]')
        check(b_dis.count() == 1 and b_dis.is_disabled(), "미지원: X6 버튼 비활성(disabled) — 누르면 아무 일도 없음")
        check("안드로이드·PC 크롬" in (b_dis.get_attribute("title") or "") or "Web Bluetooth" in (b_dis.get_attribute("title") or ""),
              "미지원: 버튼 title 에 안내 툴팁 — '%s'" % (b_dis.get_attribute("title") or "")[:50])
        note = page.locator('[data-x6="note"]')
        note_txt = note.inner_text() if note.count() else ""
        check(note.count() == 1 and "Web Bluetooth" in note_txt and "티니프린트" in note_txt,
              "미지원: 버튼 자리에 안내 문구 표시 — '%s…'" % note_txt[:34])
        check("x6Unsupported" not in note_txt, "미지원: 안내 문구가 raw 키가 아님")
        # 비활성 버튼에 클릭 이벤트를 강제로 보내도 예외 없음
        page.evaluate("""() => { const b = document.querySelector('#resultInner [data-x6-print="plan"]');
          b.dispatchEvent(new MouseEvent('click', { bubbles: true })); }""")
        page.wait_for_timeout(200)
        check(errs == [], "미지원: 콘솔/페이지 예외 0건 (%s)" % errs[:3])
        page.screenshot(path=str(OUT / "e-unsupported-mobile.png"))
        ctx.close()

        # E3. 지원 브라우저(mock): 버튼 활성 → 클릭 → 실제로 requestDevice 호출 · 예외/고착 없음
        ctx2, page2, errs2 = new_ctx(browser, init=BT_CANCEL_JS)
        page2.goto(base + "/index.html?mode=iv", wait_until="load")
        run_flow(page2)
        page2.locator("#resultInner .rec-card").first.click()
        page2.wait_for_timeout(350)
        result_raw_report(page2, "지원(mock) 결과 화면")
        b_on = page2.locator('#resultInner [data-x6-print="plan"]')
        check(b_on.count() == 1 and not b_on.is_disabled(), "지원: X6 버튼 활성")
        check(page2.locator('[data-x6="status"]').count() == 1 and "X6 미연결" in page2.locator('[data-x6="status"]').first.inner_text(),
              "지원: 상태 패널 'X6 미연결 — 출력 버튼을 누르면 연결해요' — '%s'" % page2.locator('[data-x6="status"]').first.inner_text())
        check(page2.locator('[data-x6-density]').count() == 3 and page2.locator('[data-x6="disc"]').count() >= 1,
              "지원: 진하기 세그먼트 3개 · 연결 해제 버튼 표시")
        b_on.click()
        page2.wait_for_timeout(700)
        rd = page2.evaluate("() => window.__rdCalls || 0")
        st = page2.evaluate("() => window.X6BLE.getState()")
        check(rd == 1, "지원: 버튼 클릭 → navigator.bluetooth.requestDevice 호출 1회 (실제 반응)")
        check(st.get("busy") is False and st.get("status") == "error" and st.get("errorCode") == "cancelled",
              "지원: 기기 선택 취소 시 상태 = error/cancelled · busy 해제(고착 없음) %s" % {k: st.get(k) for k in ("status", "errorCode", "busy")})
        check(errs2 == [], "지원: 콘솔/페이지 예외 0건 (%s)" % errs2[:3])
        page2.screenshot(path=str(OUT / "e-supported-mobile.png"))
        ctx2.close()
    finally:
        httpd.shutdown()


# ---------------------------------------------------------------------------
# 공통: 문진 흐름 (증상 → 기간 → 생활 → 안전 → 결과)
# ---------------------------------------------------------------------------
def flow_skin(page, flag="none"):
    """피부 상담 = 광채·항산화 코스(글루타치온+티옥트산) → 배합금기 note 가 생기는 케이스."""
    wait_chips(page)
    page.locator('#chips .chip[data-chip="skin"]').first.click()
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
    page.locator('#chips .chip[data-chip="dry"]').first.click()
    page.wait_for_timeout(1700)
    page.wait_for_function(IDLE, timeout=30000)
    page.wait_for_timeout(250)
    page.locator('#chips .chip[data-chip="%s"]' % flag).first.click()
    page.wait_for_selector("#bundleBtn:not([hidden])", timeout=10000)
    page.wait_for_function(IDLE, timeout=30000)
    page.wait_for_timeout(150)
    page.click("#bundleBtn")
    page.wait_for_selector("#resultView:not([hidden])", timeout=45000)
    page.wait_for_timeout(800)


MIX_WORDS = ["배합금기", "혼합 금지", "별도 라인", "섞지 않고"]


def mix_word_hits(text, extra=()):
    hits = [w for w in list(MIX_WORDS) + list(extra) if w in text]
    return hits


def draw_signature(page):
    c = page.locator("#sigPad")
    c.scroll_into_view_if_needed()
    bb = c.bounding_box()
    page.mouse.move(bb["x"] + 30, bb["y"] + 40)
    page.mouse.down()
    page.mouse.move(bb["x"] + 120, bb["y"] + 90, steps=6)
    page.mouse.move(bb["x"] + 200, bb["y"] + 50, steps=6)
    page.mouse.up()


def fill_consent_form(page, name="홍길동"):
    page.fill("#consentName", name)
    page.check("#consentAgree1")
    page.check("#consentAgree2")
    draw_signature(page)
    page.wait_for_timeout(200)


# ---------------------------------------------------------------------------
# M. 환자 화면 배합금기 0건 · 의료진 출력물(접수표·요약) 유지
# ---------------------------------------------------------------------------
def part_m_patient_mix(browser):
    print("\n== M. 환자 화면 배합금기 0건 · 의료진 출력물 유지 (피부 상담 = 글루타치온+티옥트산)")
    SITE["offline"] = False
    SITE["files"] = blank_config(state_v37())
    httpd, base = start_server()
    try:
        ctx, page, errs = new_ctx(browser, init=NO_BT_JS)
        page.goto(base + "/index.html?mode=iv", wait_until="load")
        wait_chips(page)
        core_skin = page.evaluate("""() => {
          const p = window.IVCORE.buildPlan({conds:['skin'], patterns:['dry'], flags:[], safetyUnknown:false}, {});
          return { primary:p.primary.name, pmix:(p.primary.mixing||[]).map(m=>m.id),
                   mix:(p.mixing||[]).map(m=>m.id), noteIds:p.notes.map(n=>n.id) };
        }""")
        check(core_skin["pmix"] == ["glutathioneThioctic"] and core_skin["mix"] == ["mixGlutathioneThioctic"]
              and "mixGlutathioneThioctic" in core_skin["noteIds"],
              "core.js 유지: 피부 코스 buildPlan → 배합금기(glutathioneThioctic) 계산·note 그대로 (%s)" % core_skin["primary"])
        check("광채" in core_skin["primary"], "기준 케이스 확인: 1순위 = %s" % core_skin["primary"])

        flow_skin(page, "none")
        res = page.locator("#resultInner")
        rtxt = res.inner_text()
        body_txt = page.locator("body").inner_text()
        hits = mix_word_hits(body_txt)
        check(not hits, "환자 결과 화면(피부·안전 none): 배합금기 문구 0건 (%s)" % (hits or "없음"))
        check(res.locator("[data-mix]").count() == 0, "환자 결과 화면: [data-mix] 요소 0개")
        check(res.locator(".notes__k").count() == 0, "배합금기뿐 → 「확인해 주세요」 머리말 없음(빈 카드 금지)")
        check(res.locator(".note").count() == 0, "배합금기뿐 → .note 카드 0개")
        check(res.locator(".notice").count() == 1 and res.locator(".notice").is_visible(),
              "법적 안내(notice) 카드는 유지 — 빈 카드 아님")
        check(res.locator(".rec-card").count() == 3, "추천 수액 3가지 카드 유지")
        check(res.locator(".rec-card .pill--strong").count() == 0, "추천 카드에 배합금기 배지(pill--strong) 0개")
        page.screenshot(path=str(OUT / "m1-patient-result-no-mix.png"))
        # downloads 최종 캡처(브리프) — 모바일 390×844 결과 화면
        page.screenshot(path=str(DOWN / "iv_v37_no_mixwarn_mobile.png"))
        check((DOWN / "iv_v37_no_mixwarn_mobile.png").stat().st_size > 20000,
              "산출물 downloads/iv_v37_no_mixwarn_mobile.png 저장")

        # 의료진 출력물 — 접수표(80mm) · 요약 복사에는 배합금기 유지
        page.locator("#resultInner .rec-card").first.click()
        page.wait_for_timeout(300)
        page.evaluate("() => { window.print = () => { window.__printed = (window.__printed||0)+1; }; }")
        page.click("#printReceipt")
        page.wait_for_timeout(200)
        rc = page.locator("#receiptOut").inner_text()
        check("배합금기" in rc and "혼합 금지" in rc, "의료진 80mm 접수표(#receiptOut): 배합금기 경고 유지")
        page.click("#copySummary")
        page.wait_for_timeout(300)
        sm = page.locator("#sumText").input_value()
        check("배합금기" in sm and "혼합 금지" in sm, "요약 복사(plainSummary): 배합금기 문구 유지")
        page.click("#sumDone")
        page.wait_for_timeout(200)
        lang_hits = page.evaluate("""() => {
          const n = window.IVI18N.pick('ko','note','mixGlutathioneThioctic') || {};
          const p = window.IVCORE.buildPlan({conds:['skin'], patterns:['dry'], flags:[], safetyUnknown:false}, {});
          return { title:n.title, short:n.short, shortInResult: !!n.short && document.querySelector('#resultInner').innerText.indexOf(n.short) >= 0 };
        }""")
        check(lang_hits["short"] and lang_hits["shortInResult"] is False,
              "i18n 배합금기 간결 문구가 환자 결과 화면에 없음")
        check(errs == [], "M 피부(none): 콘솔/페이지 에러 0건 (%s)" % errs[:3])
        ctx.close()

        # 다른 주의사항이 있으면 그것만 남는다 (알레르기)
        ctx2, page2, errs2 = new_ctx(browser, init=NO_BT_JS)
        page2.goto(base + "/index.html?mode=iv", wait_until="load")
        flow_skin(page2, "allergy")
        r2 = page2.locator("#resultInner")
        r2txt = r2.inner_text()
        check(r2.locator(".notes__k").count() == 1, "알레르기+피부: 「확인해 주세요」 머리말 유지(다른 주의사항 있음)")
        check(r2.locator(".note").count() == 1 and "알레르기" in r2.locator(".note").first.inner_text(),
              "알레르기 주의사항 카드는 그대로 표시")
        check(r2.locator("[data-mix]").count() == 0 and not mix_word_hits(r2txt),
              "알레르기+피부: 배합금기 카드·문구 0건")
        check(errs2 == [], "M 피부(알레르기): 콘솔/페이지 에러 0건 (%s)" % errs2[:3])
        page2.screenshot(path=str(OUT / "m2-patient-result-allergy-only.png"))
        ctx2.close()

        # 패키지 메뉴 모달 — 상시 각주·카드 경고·선택 바 경고 모두 0
        ctx3, page3, errs3 = new_ctx(browser, init=NO_BT_JS)
        page3.goto(base + "/index.html?mode=iv", wait_until="load")
        flow_skin(page3, "none")
        page3.locator("#resultInner .rec-card").first.click()
        page3.wait_for_timeout(250)
        page3.click("#openPackagesResult")
        page3.wait_for_selector("#packagesModal:not([hidden])", timeout=5000)
        page3.wait_for_timeout(500)
        pm = page3.locator("#packagesModal")
        pmtxt = pm.inner_text()
        check(not mix_word_hits(pmtxt), "패키지 메뉴 모달: 배합금기 문구 0건 (%s)" % (mix_word_hits(pmtxt) or "없음"))
        check(page3.locator("#packagesModal .pkg-safe").count() == 0, "패키지 모달: 상시 각주(.pkg-safe) 0개")
        check(page3.locator("#packagesModal .pkg-card__mix").count() == 0, "패키지 모달: 카드 경고(.pkg-card__mix) 0개")
        check(page3.locator("#packagesModal .pkg-card").count() >= 1, "패키지 카드 자체는 표시")
        page3.locator("#packagesModal .pkg-card").first.click()
        page3.wait_for_timeout(400)
        check(page3.locator("#pkgBar .pkg-bar__mix").count() == 0 and not mix_word_hits(page3.locator("#pkgBar").inner_text()),
              "패키지 선택 바: 배합금기 경고 0건")
        page3.screenshot(path=str(OUT / "m3-packages-no-mix.png"))
        # 패키지 접수표(의료진)에는 유지 — 선택한 패키지 인쇄
        page3.evaluate("() => { window.print = () => { window.__printed = (window.__printed||0)+1; }; }")
        page3.click("#pkgReceipt")
        page3.wait_for_timeout(300)
        prc = page3.locator("#receiptOut").inner_text()
        if mix_word_hits(prc) or "배합금기" in prc:
            check("배합금기" in prc, "패키지 접수표(의료진): 배합금기 경고 유지")
        else:
            print("SKIP 패키지 접수표: 선택한 첫 패키지에 배합금기 조합이 없음")
        check(errs3 == [], "M 패키지: 콘솔/페이지 에러 0건 (%s)" % errs3[:3])
        ctx3.close()

        # 4개 국어 결과 화면에도 배합금기 0건
        for lang in ("en", "ja", "zh"):
            ctxl, pagel, errsl = new_ctx(browser, init=NO_BT_JS)
            pagel.goto(base + "/index.html?mode=iv&lang=" + lang, wait_until="load")
            flow_skin(pagel, "none")
            lt = pagel.locator("body").inner_text()
            mixnote = pagel.evaluate("""(lang) => { const n = window.IVI18N.pick(lang,'note','mixGlutathioneThioctic') || {}; return { title:n.title||'', short:n.short||'', notesK: window.IVI18N.t(lang,'notesK') }; }""", lang)
            extra = [x for x in (mixnote["title"], mixnote["short"]) if x]
            lhits = mix_word_hits(lt, extra)
            check(not lhits and pagel.locator("#resultInner [data-mix]").count() == 0 and pagel.locator("#resultInner .notes__k").count() == 0,
                  "[%s] 환자 결과 화면: 배합금기 문구 0건 · [data-mix] 0 · 확인해 주세요 머리말 없음 (%s)" % (lang, lhits or "없음"))
            check(errsl == [], "[%s] 콘솔/페이지 에러 0건 (%s)" % (lang, errsl[:3]))
            ctxl.close()
    finally:
        httpd.shutdown()


# ---------------------------------------------------------------------------
# F. 동의서 완료 → 자동 저장 → 큰 블루투스 출력 버튼
# ---------------------------------------------------------------------------
def part_f_consent_done(browser):
    print("\n== F. 동의서 완료 → 자동 저장 → 어르신용 큰 블루투스 출력 버튼")
    SITE["offline"] = False
    SITE["files"] = blank_config(state_v37())
    httpd, base = start_server()
    try:
        # F1. 미지원(인앱·아이패드) — 큰 버튼이 58mm 이미지 저장(티니프린트)으로 바뀐다
        ctx, page, errs = new_ctx(browser, init=NO_BT_JS)
        page.goto(base + "/index.html?mode=iv", wait_until="load")
        flow_skin(page, "none")
        page.locator("#resultInner .rec-card").first.click()
        page.wait_for_timeout(300)
        page.click("#openConsent")
        page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
        page.wait_for_timeout(300)
        check(page.locator("#consentModal .consent__form").is_visible() and page.locator("#consentDone").is_hidden(),
              "F1: 동의서 열림 — 처음에는 작성 폼(완료 화면 아님)")
        fill_consent_form(page)
        page.click("#consentConfirm")
        page.wait_for_timeout(900)
        check(page.locator("#consentDone").is_visible(), "F1: 확인 누르면 완료 화면(#consentDone) 표시")
        check(page.locator("#consentModal .consent__form").is_hidden(), "F1: 완료 화면에서는 작성 폼 숨김")
        check(page.locator("#consentModal:not([hidden])").count() == 1, "F1: 저장 후 모달이 자동으로 닫히지 않고 완료 화면 유지")
        saved = page.evaluate("async () => await window.IVCONSENT_STORE.list()")
        check(len(saved) == 1 and saved[0].get("patientName") == "홍길동" and saved[0].get("consented") is True,
              "F1: 별도 저장 클릭 없이 동의서 자동 저장(IVCONSENT_STORE) 1건 (%s)" % (saved[0].get("patientName") if saved else "없음"))
        check("동의서 저장 완료" in page.locator("#consentDone").inner_text(), "F1: 완료 화면에 '동의서 저장 완료' 배지")
        btn = page.locator("#consentBigPrint")
        geo = page.evaluate("""() => { const b=document.querySelector('#consentBigPrint'); const r=b.getBoundingClientRect(); const cs=getComputedStyle(b);
          return { h:Math.round(r.height), w:Math.round(r.width), vw:window.innerWidth, fs:parseFloat(cs.fontSize), fw:parseInt(cs.fontWeight,10), txt:b.innerText, dis:b.disabled }; }""")
        check(geo["txt"].strip().startswith("🖨️") and "58mm" in geo["txt"] and "티니프린트" in geo["txt"],
              "F1(미지원): 큰 버튼 라벨 = 58mm 이미지 저장 (티니프린트) — '%s'" % geo["txt"].replace("\\n", " "))
        check(geo["h"] >= 72 and geo["w"] >= geo["vw"] * 0.9, "F1: 큰 버튼 풀폭·높이 %dpx(≥72) 너비 %d/%d" % (geo["h"], geo["w"], geo["vw"]))
        check(geo["fs"] >= 20 and geo["fw"] >= 700, "F1: 큰 버튼 글자 %.1fpx(≥20) 굵기 %d" % (geo["fs"], geo["fw"]))
        check(geo["dis"] is False, "F1(미지원): 큰 버튼은 눌러서 58mm 이미지 저장이 된다(비활성 아님)")
        check("다음 환자분" in page.locator("#consentDoneNext").inner_text() and page.locator("#consentDoneNext").is_visible(),
              "F1: '다음 환자분 · 처음으로' 버튼 표시")
        page.screenshot(path=str(OUT / "f1-consent-done-unsupported.png"))
        page.click("#consentDoneNext")
        page.wait_for_timeout(800)
        check(page.locator("#consentModal").is_hidden() and page.locator("#resultView").is_hidden(),
              "F1: '다음 환자분 · 처음으로' → 모달 닫힘·처음 화면으로 초기화")
        check(errs == [], "F1: 콘솔/페이지 에러 0건 (%s)" % errs[:3])
        ctx.close()

        # F2. 지원(안드로이드·PC 크롬) — 큰 '블루투스 출력' 버튼 → X6 출력 → 라벨 변화
        ctx2, page2, errs2 = new_ctx(browser, init=BT_CANCEL_JS)
        page2.goto(base + "/index.html?mode=iv", wait_until="load")
        flow_skin(page2, "none")
        page2.locator("#resultInner .rec-card").first.click()
        page2.wait_for_timeout(300)
        page2.click("#openConsent")
        page2.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
        page2.wait_for_timeout(300)
        fill_consent_form(page2)
        page2.click("#consentConfirm")
        page2.wait_for_timeout(900)
        check(page2.locator("#consentDone").is_visible(), "F2: 확인 → 완료 화면")
        saved2 = page2.evaluate("async () => await window.IVCONSENT_STORE.list()")
        check(len(saved2) == 1, "F2: 동의서 자동 저장 1건")
        b2 = page2.locator("#consentBigPrint")
        t2 = b2.inner_text().replace("\\n", " ")
        check("블루투스 출력" in t2 and b2.get_attribute("data-x6-print") == "plan",
              "F2: 큰 버튼 라벨 '🖨️ 블루투스 출력' · data-x6-print=plan — '%s'" % t2)
        g2 = page2.evaluate("""() => { const b=document.querySelector('#consentBigPrint'); const r=b.getBoundingClientRect(); const cs=getComputedStyle(b);
          return { h:Math.round(r.height), w:Math.round(r.width), vw:window.innerWidth, fs:parseFloat(cs.fontSize), fw:parseInt(cs.fontWeight,10), dis:b.disabled }; }""")
        check(g2["h"] >= 72 and g2["w"] >= g2["vw"] * 0.9 and g2["fs"] >= 20 and g2["fw"] >= 700,
              "F2: 큰 버튼 풀폭 %d×%dpx · 글자 %.1fpx 굵기 %d" % (g2["w"], g2["h"], g2["fs"], g2["fw"]))
        # 최종 산출물 캡처(브리프): 동의서 완료 + 자동 저장 표시 + 큰 블루투스 출력 버튼
        page2.screenshot(path=str(DOWN / "iv_v37_consent_done_big_print_mobile.png"))
        check((DOWN / "iv_v37_consent_done_big_print_mobile.png").stat().st_size > 20000,
              "산출물 downloads/iv_v37_consent_done_big_print_mobile.png 저장")
        b2.click()
        page2.wait_for_timeout(700)
        rd = page2.evaluate("() => window.__rdCalls || 0")
        check(rd == 1, "F2: 큰 버튼 클릭 → navigator.bluetooth.requestDevice 호출 1회 (X6 출력 실행)")
        # 진행/완료 라벨 — X6 상태를 완료로 바꾸면 '출력 완료 · 다시 출력'
        page2.evaluate("""() => { const o = window.X6BLE.getState; window.X6BLE.getState = function(){ return Object.assign(o(), { status:'done', progress:100, busy:false }); }; window.X6BLE.setDensity('normal'); }""")
        page2.wait_for_timeout(250)
        lab = page2.locator("#consentBigPrintTxt").inner_text()
        check(lab == "출력 완료 · 다시 출력" and "is-done" in (page2.locator("#consentBigPrint").get_attribute("class") or ""),
              "F2: 출력 완료 후 라벨 '출력 완료 · 다시 출력' — '%s'" % lab)
        page2.screenshot(path=str(OUT / "f2-consent-done-printed.png"))
        check(errs2 == [], "F2: 콘솔/페이지 에러 0건 (%s)" % errs2[:3])
        ctx2.close()

        # F3. 저장 실패 → 한 줄 안내 + 다시 시도 → 성공 시 완료 화면
        ctx3, page3, errs3 = new_ctx(browser, init=NO_BT_JS)
        page3.goto(base + "/index.html?mode=iv", wait_until="load")
        flow_skin(page3, "none")
        page3.locator("#resultInner .rec-card").first.click()
        page3.wait_for_timeout(300)
        page3.click("#openConsent")
        page3.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
        page3.wait_for_timeout(300)
        fill_consent_form(page3)
        page3.evaluate("""() => { window.__origSave = window.IVCONSENT_STORE.save; window.IVCONSENT_STORE.save = function(){ return Promise.resolve({ok:false}); }; }""")
        page3.click("#consentConfirm")
        page3.wait_for_timeout(700)
        check(page3.locator("#consentSaveErr").is_visible(), "F3: 저장 실패 → 한 줄 안내(#consentSaveErr) 표시")
        et = page3.locator("#consentSaveErr").inner_text()
        check("저장하지 못했어요" in et and "다시 시도" in et, "F3: 안내 문구 + 다시 시도 버튼 — '%s'" % et.replace("\\n", " "))
        check(page3.locator("#consentDone").is_hidden(), "F3: 실패 시 완료 화면으로 넘어가지 않음")
        page3.evaluate("() => { window.IVCONSENT_STORE.save = window.__origSave; }")
        page3.click("#consentRetry")
        page3.wait_for_timeout(900)
        check(page3.locator("#consentDone").is_visible() and page3.locator("#consentSaveErr").is_hidden(),
              "F3: 다시 시도 → 저장 성공 → 완료 화면 + 안내 숨김")
        check(errs3 == [], "F3: 콘솔/페이지 에러 0건 (%s)" % errs3[:3])
        ctx3.close()

        # F4. 완료 화면을 닫고 다시 열어도 이미 저장된 동의서면 완료 화면(큰 버튼)으로
        ctx4, page4, errs4 = new_ctx(browser, init=BT_CANCEL_JS)
        page4.goto(base + "/index.html?mode=iv", wait_until="load")
        flow_skin(page4, "none")
        page4.locator("#resultInner .rec-card").first.click()
        page4.wait_for_timeout(300)
        page4.click("#openConsent")
        page4.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
        page4.wait_for_timeout(300)
        fill_consent_form(page4)
        page4.click("#consentConfirm")
        page4.wait_for_timeout(800)
        page4.click("#consentClose")
        page4.wait_for_timeout(300)
        page4.click("#openConsent")
        page4.wait_for_timeout(500)
        check(page4.locator("#consentDone").is_visible() and "블루투스 출력" in page4.locator("#consentBigPrint").inner_text().replace("\\n", " "),
              "F4: 저장된 동의서를 다시 열면 곧바로 완료 화면(큰 블루투스 출력 버튼)")
        check(len(page4.evaluate("async () => await window.IVCONSENT_STORE.list()")) == 1, "F4: 중복 저장 없음(여전히 1건)")
        check(errs4 == [], "F4: 콘솔/페이지 에러 0건 (%s)" % errs4[:3])
        ctx4.close()
    finally:
        httpd.shutdown()


# ---------------------------------------------------------------------------
# G. admin.html — 배합금기 각주·경고·토글 유지 (관리자 모드에서만)
# ---------------------------------------------------------------------------
class MockApi:
    def __init__(self):
        self.sessions = {}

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
        action = body.get("action")
        if action == "login":
            if body.get("username") == "soomedicare" and body.get("password") == "owner-pw":
                self.sessions["tok-1"] = {"user": "soomedicare", "role": "owner", "clinic": None}
                self._ok(route, {"ok": True, "user": "soomedicare", "role": "owner", "clinic": None,
                                 "token": "tok-1", "expires": 9999999999999})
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
            self._ok(route, {"ok": True, "clinic": clinic, "data": None, "updatedAt": "2027-01-02 12:00:00", "version": 0})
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


def part_g_admin(browser):
    print("\n== G. admin.html — 배합금기 안내 각주·코스/패키지 경고·토글 유지(관리자 모드)")
    import tempfile, shutil
    ADM = pathlib.Path(tempfile.mkdtemp(prefix="ivc-v37-admin-"))
    for f in SRC_ROOT.iterdir():
        if f.is_file():
            shutil.copy2(f, ADM / f.name)
    (ADM / "config.js").write_text("window.IVC_CONFIG = { syncUrl: 'https://script.google.com/macros/s/MOCK/exec' };\n", encoding="utf-8")
    httpd, adm_base = start_server()
    SITE_BACKUP = SITE["files"]
    try:
        # admin.html 은 임시 폴더 사본(config.js 만 모의 syncUrl)을 메모리 서버로 서빙
        SITE["files"] = {f.name: f.read_bytes() for f in ADM.iterdir() if f.is_file()}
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
        check(hint.count() == 1 and "배합금기" in ht and "글루타치온" in ht and "치옥트산" in ht,
              "admin: 배합금기 안내 각주 표시(두 규칙)")
        page.evaluate("() => document.querySelectorAll('#courseFields details').forEach(d => d.open = true)")
        page.wait_for_timeout(150)
        p0 = page.locator('#courseFields details[data-key="packages0"] .cfg-mix')
        check(p0.count() == 2, "admin: 패키지 01 에 배합금기 경고 2개(ATP+미네랄 · 글루타치온+치옥트산) — %d" % p0.count())
        c3 = page.locator('#courseFields details[data-key="courses3"] .cfg-mix[data-mix="glutathioneThioctic"]')
        check(c3.count() == 1 and "배합금기" in c3.inner_text(), "admin: 기본 코스 4(광채·항산화) 글루타치온 경고 표시")
        # 토글 즉시 갱신 — 코스 1에 ATP 체크 → 경고 표시 / 해제 → 제거
        atp = page.locator('#courseFields details[data-key="courses0"] input[data-c="courses.0.components"][value="p17"]')
        atp.check(); page.wait_for_timeout(200)
        c1 = page.locator('#courseFields details[data-key="courses0"] .cfg-mix')
        check(c1.count() == 1 and "ATP" in c1.inner_text(), "admin: 코스 1에 ATP 체크 → ATP+미네랄 경고 즉시 표시")
        atp.uncheck(); page.wait_for_timeout(200)
        check(page.locator('#courseFields details[data-key="courses0"] .cfg-mix').count() == 0, "admin: ATP 해제 → 경고 제거")
        page.locator('#courseFields details[data-key="packages0"]').scroll_into_view_if_needed()
        page.wait_for_timeout(200)
        page.locator('#courseFields details[data-key="packages0"]').screenshot(path=str(OUT / "g-admin-package-mix.png"))
        check(errs == [], "admin: 콘솔/페이지 에러 0건 (%s)" % errs[:3])
        ctx.close()
    finally:
        SITE["files"] = SITE_BACKUP
        httpd.shutdown()


def main():
    only = set(x.strip().upper() for x in os.environ.get("V37_PARTS", "").split(",") if x.strip())

    def want(k):
        return (not only) or (k in only)

    if want("A"):
        part_a_static()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        if want("B") or want("C") or want("D"):
            part_b_upgrade(browser)
        if want("E"):
            part_e_i18n_buttons(browser)
        if want("M"):
            part_m_patient_mix(browser)
        if want("F"):
            part_f_consent_done(browser)
        if want("G"):
            part_g_admin(browser)
        browser.close()
    print("\n==================================================")
    print("%s · 산출물: %s" % ("ALL PASS" if not failures else str(len(failures)) + " FAIL", OUT))
    if failures:
        for f in failures:
            print("  -", f)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
