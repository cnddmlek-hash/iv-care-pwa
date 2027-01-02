"""v36 검증 — 캐시 꼬임(새 HTML + 옛 JS → i18n 키 raw 노출 · 버튼 무동작) 수정

A. 정적 점검 — sw.js `iv-care-v36` · ASSETS 가 `?v=36` URL · index/admin/care 스크립트 태그 버전 일치 ·
   같은 origin .js/.html 네트워크 우선 규칙 · skipWaiting/claim/옛 캐시 삭제 · 무변경 파일(v35 대비)
B. 업그레이드 시뮬레이션 — 옛 상태(v35 서비스워커 + v34 i18n.js/core.js 캐시)에서 raw 키 노출 재현
   → v36 배포 후 reload → `?v=36` 새 세트만 로드 · 캐시는 `iv-care-v36` 만 · 옛 캐시 삭제 · raw 키 0
C. 오프라인 폴백 — 네트워크 실패 시 캐시로 index·`?v=36` JS 로드 · 문진→결과 정상 · raw 키 0
D. 온라인 최신성 — 같은 `?v=36` URL 의 JS/HTML 을 바꿔도 reload 시 네트워크 우선으로 새 내용 반영
   (GitHub Pages 와 같은 HTTP 캐시 max-age=600 을 무시 — cache:'no-cache')
E. i18n 14키 × 4개 국어 실제 번역(ko 한글 · en/ja/zh 한글 0) · X6 버튼 동작
   (지원 mock: 클릭 → requestDevice 호출 · 미지원(인앱/사파리): 비활성 + 안내 문구 · raw 키 0 · 콘솔 에러 0)

usage: LD_LIBRARY_PATH=/workspace/.libdeps/root/usr/lib/x86_64-linux-gnu \\
       python3 tools/verify-v36.py [out_dir]
       전체 실행은 약 3분. 셸 제한(300초)이 있으면 V36_PARTS=A / V36_PARTS=B(업그레이드·최신성·오프라인) / V36_PARTS=E 로 나눠 실행한다.
"""
import http.server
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
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path("/workspace/work/v36/verify")
OUT.mkdir(parents=True, exist_ok=True)

V35_REF = "4f054cb"   # 옛 상태(직전 배포) 기준
V34_REF = "6268cab"   # 사용자 폰 캐시에 남아 있던 옛 JS 세트
VER = "36"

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


def state_v36():
    files = {}
    for p in sorted(SRC_ROOT.iterdir()):
        if p.is_file() and (p.name.endswith(DEPLOY_EXT) or p.name == "sw.js"):
            files[p.name] = p.read_bytes()
    return files


def old_mixed_state():
    """사용자 폰의 꼬인 상태: v35 HTML/sw + v34 i18n.js·core.js(옛 캐시)."""
    files = state_from_ref(V35_REF)
    files["i18n.js"] = git_show_bytes(V34_REF, "i18n.js")
    files["core.js"] = git_show_bytes(V34_REF, "core.js")
    return files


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


def wait_v36_active(page, timeout_s=40):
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
      const c = await caches.open('iv-care-v36');
      return (await c.keys()).map(r => { const u = new URL(r.url); return u.pathname + u.search; });
    }""")


def cache_text(page, rel):
    return page.evaluate("""async (rel) => {
      const c = await caches.open('iv-care-v36');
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
    print("== A. 정적 점검 — sw v36 · 스크립트 ?v=36 · 네트워크 우선 규칙 · 무변경 파일")
    sw = (SRC_ROOT / "sw.js").read_text(encoding="utf-8")
    check("var CACHE = 'iv-care-v36';" in sw, "sw.js: CACHE = iv-care-v36")
    check(all(("iv-care-v%d" % v) not in sw for v in range(13, 36)), "sw.js: 옛 캐시 이름(iv-care-v13~v35) 문자열 없음")
    check("offline-first app shell, v36" in sw, "sw.js: 헤더 주석 v36")
    m = re.search(r"var ASSETS = \[(.*?)\];", sw, re.S)
    assets = m.group(1) if m else ""
    asset_list = re.findall(r"'([^']+)'", assets)
    js_assets = [a for a in asset_list if a.endswith(".js") or ".js?" in a]
    check(len(js_assets) == 8 and all(a == "./%s.js?v=36" % a[2:-8] for a in js_assets),
          "sw.js ASSETS: JS 8종 모두 ?v=36 URL — %s" % js_assets)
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
        check(srcs == [w + "?v=36" for w in want], "%s: 로컬 스크립트 %d종 모두 ?v=36 — %s" % (name, len(want), srcs))
        check(all("?v=" not in s or s.endswith("?v=36") for s in srcs), "%s: 다른 버전 쿼리 혼재 없음" % name)
        check("updateViaCache:'none'" in html or "updateViaCache: 'none'" in html, "%s: sw 등록 updateViaCache none" % name)
        for w in want:
            check((w + "?v=36") in asset_list, "%s 의 %s?v=36 가 sw.js ASSETS 에 있음" % (name, w))

    # i18n 키 14종 × 4개 국어 (정적 — 키 개수)
    i18n = (SRC_ROOT / "i18n.js").read_text(encoding="utf-8")
    missing = [k for k in PLAN_KEYS if i18n.count(k + ":") != 4]
    check(not missing, "i18n.js: 브리프 14키 모두 4개 국어에 존재 (부족: %s)" % missing)

    # 무변경 파일 — v35 대비 (Apps Script 재배포 불필요)
    for name in ("config.js", "Code.gs", "server-v25/ClinicServerV25.gs", "core.js", "i18n.js", "photos.js",
                 "qrcode-mini.js", "consent-doc.js", "consent-store.js", "x6-ble.js", "manifest.json",
                 "icon.svg", "icon-192.png", "icon-512.png"):
        try:
            head = git_show(V35_REF, name) if not name.endswith(".png") else None
            now = (SRC_ROOT / name).read_text(encoding="utf-8") if not name.endswith(".png") else None
            if name.endswith(".png"):
                head = git_show_bytes(V35_REF, name).hex()
                now = (SRC_ROOT / name).read_bytes().hex()
            check(head == now, "%s: v35 대비 내용 무변경" % name)
        except Exception as e:  # noqa: BLE001
            print("SKIP %s 비교 불가: %s" % (name, e))
    # admin.html · care.html 은 스크립트 태그의 ?v=36 추가만 있어야 한다
    for name in ("admin.html", "care.html"):
        head = git_show(V35_REF, name)
        now = (SRC_ROOT / name).read_text(encoding="utf-8")
        now_n = now.replace("?v=36", "").replace("', { updateViaCache: 'none' }", "', { updateViaCache: 'none' }")
        # updateViaCache 추가는 남으므로 그 두 곳만 원복해 비교
        now_n = now_n.replace("register('./sw.js',{updateViaCache:'none'})", "register('./sw.js')")
        now_n = now_n.replace("register('sw.js', { updateViaCache: 'none' })", "register('sw.js')")
        check(head == now_n, "%s: v35 대비 변경은 ?v=36 · updateViaCache 옵션뿐" % name)


# ---------------------------------------------------------------------------
# B. 업그레이드 시뮬레이션 (v35 SW + 옛 v34 JS 캐시 → v36)
# ---------------------------------------------------------------------------
def part_b_upgrade(browser):
    print("\n== B. 업그레이드 시뮬레이션 — 옛 상태(v35 SW + v34 i18n/core 캐시) → v36")
    SITE["offline"] = False
    SITE["files"] = blank_config(old_mixed_state())
    httpd, base = start_server()
    try:
        ctx, page, errs = new_ctx(browser)
        page.goto(base + "/index.html?mode=iv", wait_until="load")
        page.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=30000)
        page.wait_for_function("async () => (await caches.keys()).indexOf('iv-care-v35') >= 0", timeout=30000)
        snap = sw_snapshot(page)
        check(snap.get("keys") == ["iv-care-v35"], "옛 상태: 서비스워커 v35 캐시만 존재 %s" % snap)

        # 1) 꼬인 상태 재현: v35 HTML + v34 i18n/core → raw 키 노출
        run_flow(page)
        hits = raw_hits(page)
        check(len(hits) > 0 and any(h.startswith("x6") for h in hits),
              "재현: 옛 i18n 에 없는 새 키가 화면에 raw 로 찍힘 — %s" % hits[:6])
        old_btn = page.locator('#resultInner [data-x6-print="plan"]')
        check(old_btn.count() == 1, "옛 상태: X6 출력 버튼 요소는 존재")
        page.screenshot(path=str(OUT / "b1-old-mixed-raw-keys.png"))

        # 2) v36 배포 → reload
        SITE["files"] = blank_config(state_v36())
        REQUEST_LOG.clear()
        page.reload(wait_until="load")
        wait_chips(page)
        srcs = script_srcs(page)
        check(len(srcs) == 8 and all(s.endswith("?v=36") for s in srcs),
              "v36 배포 후 reload: index.html 이 ?v=36 스크립트 8종 로드 — %s" % srcs)
        req_js = sorted(set(u for (_, u) in REQUEST_LOG
                             if u.split("?")[0].endswith(".js") and not u.split("?")[0].endswith("/sw.js")))
        check(all("?v=36" in u for u in req_js) and len(req_js) >= 8,
              "v36 배포 후 reload: 실제 요청한 JS 모두 ?v=36 (%d개) %s" % (len(req_js), req_js[:9]))
        snap = wait_v36_active(page)
        check(snap.get("keys") == ["iv-care-v36"], "새 서비스워커 활성: 캐시는 iv-care-v36 만 남고 iv-care-v35 삭제 — %s" % snap)

        ents = cache_entries(page)
        want_ents = ["/core.js?v=36", "/i18n.js?v=36", "/x6-ble.js?v=36", "/config.js?v=36", "/photos.js?v=36",
                     "/qrcode-mini.js?v=36", "/consent-doc.js?v=36", "/consent-store.js?v=36", "/index.html"]
        check(all(w in ents for w in want_ents), "iv-care-v36 캐시: ?v=36 JS 8종 + index/admin/care html 프리캐시 — %s" % sorted(ents))
        check(not any(e.endswith(".js") for e in ents), "iv-care-v36 캐시에 버전 없는 .js 항목 없음")
        for hn in ("./index.html", "./admin.html", "./care.html"):
            ht = cache_text(page, hn) or ""
            check("?v=36" in ht, "iv-care-v36 캐시의 %s 가 새 버전(?v=36 스크립트) — HTTP 캐시의 옛 HTML 이 아님" % hn)
        ci = cache_text(page, "./i18n.js?v=36") or ""
        check("x6Btn:" in ci and "btnPrint58:" in ci, "iv-care-v36 캐시의 i18n.js 가 새 버전(x6Btn·btnPrint58 포함)")
        check(cache_text(page, "./x6-ble.js?v=36") is not None, "iv-care-v36 캐시에 x6-ble.js?v=36 적재")

        # 3) v36 세트로 화면 정상 · raw 키 0
        run_flow(page)
        result_raw_report(page, "v36 전환 후 결과 화면")
        btn = page.locator('#resultInner [data-x6-print="plan"]')
        check(btn.count() == 1 and btn.inner_text().strip() == "⚡ X6 블루투스 바로 출력",
              "v36 전환 후: X6 버튼 라벨 실제 문구 — '%s'" % (btn.inner_text().strip() if btn.count() else "없음"))
        # 접수표·용지 라벨도 실제 문구인지
        seg = page.locator("#resultInner .paper-seg__l").first
        check(seg.count() == 1 and "접수표 용지" in seg.inner_text(), "v36 전환 후: 용지 라벨 '접수표 용지' — '%s'" % (seg.inner_text() if seg.count() else "없음"))
        pr = page.locator("#printReceipt")
        check(pr.count() == 1 and "접수표 출력" in pr.inner_text(), "v36 전환 후: 출력 버튼 '접수표 출력…' — '%s'" % (pr.inner_text() if pr.count() else "없음"))
        page.screenshot(path=str(OUT / "b2-v36-fixed-mobile.png"))
        check(errs == [], "v36 전환 후 콘솔/페이지 에러 0건 (%s)" % errs[:3])

        # 4) 온라인 최신성 — 같은 ?v=36 URL 의 JS/HTML 을 바꿔도 reload 시 즉시 반영(HTTP 캐시 max-age=600 무시)
        print("-- C. 온라인 최신성 (같은 ?v=36 URL 내용 교체)")
        fresh = blank_config(state_v36())
        fresh["core.js"] = fresh["core.js"] + b"\nwindow.__iv36Fresh = 1; /* fresh-core-marker-36 */\n"
        fresh["index.html"] = fresh["index.html"].replace(b"</head>", b"<!--fresh-html-marker-36--></head>", 1)
        SITE["files"] = fresh
        REQUEST_LOG.clear()
        page.reload(wait_until="load")
        wait_chips(page)
        st = page.evaluate("() => ({ fresh: window.__iv36Fresh === 1, html: document.documentElement.outerHTML.indexOf('fresh-html-marker-36') >= 0 })")
        check(st.get("fresh") is True, "온라인 최신성: 같은 core.js?v=36 URL 내용 교체 → reload 즉시 반영(window.__iv36Fresh=1)")
        check(st.get("html") is True, "온라인 최신성: index.html 교체 → 네트워크 우선 navigate 로 새 HTML 반영")
        check(any(u.split("?")[0].endswith("/core.js") for (_, u) in REQUEST_LOG),
              "온라인 최신성: core.js?v=36 을 서버에서 다시 받음 (HTTP 캐시 max-age=600 에 막히지 않음)")
        f = page.evaluate("""async () => {
          const t = await (await fetch('./core.js?v=36')).text();
          return { text: t.indexOf('fresh-core-marker-36') >= 0 };
        }""")
        check(f.get("text") is True, "온라인 최신성: fetch('./core.js?v=36') 도 새 내용")
        ct = cache_text(page, "./core.js?v=36") or ""
        check("fresh-core-marker-36" in ct, "온라인 최신성: 네트워크 응답을 iv-care-v36 캐시에도 갱신 저장")
        snap = wait_v36_active(page)
        check(snap.get("keys") == ["iv-care-v36"], "최신성 테스트 후에도 캐시는 iv-care-v36 하나 %s" % snap)

        # 5) 오프라인 폴백 (같은 페이지·같은 SW — 네트워크만 끊는다. 캐시에는 4)의 최신본이 들어 있다)
        print("-- D. 오프라인 폴백")
        SITE["offline"] = True
        page.reload(wait_until="load")
        wait_chips(page)
        srcs_off = script_srcs(page)
        check(len(srcs_off) == 8 and all(s.endswith("?v=36") for s in srcs_off),
              "오프라인 reload: 캐시된 index.html 로 부팅 · ?v=36 스크립트 8종 — %s" % srcs_off)
        run_flow(page)
        result_raw_report(page, "오프라인 결과 화면")
        btn = page.locator('#resultInner [data-x6-print="plan"]')
        check(btn.count() == 1 and btn.inner_text().strip() == "⚡ X6 블루투스 바로 출력",
              "오프라인: X6 버튼 라벨 정상")
        off_fetch = page.evaluate("""async () => {
          const r = await fetch('./i18n.js?v=36');
          const t = await r.text();
          return { status: r.status, hasKey: t.indexOf('x6Btn:') >= 0 };
        }""")
        check(off_fetch.get("status") == 200 and off_fetch.get("hasKey"), "오프라인: fetch('./i18n.js?v=36') 캐시 폴백 200 · x6Btn 포함 %s" % off_fetch)
        off_raw = page.evaluate("""async () => { const t = await (await fetch('./core.js?v=36')).text(); return t.indexOf('fresh-core-marker-36') >= 0; }""")
        check(off_raw is True, "오프라인: 마지막으로 캐시에 저장된 최신본(fresh-core-marker-36)을 내려줌")
        page.screenshot(path=str(OUT / "c-offline-mobile.png"))

        # 6) 오프라인 → 온라인 복귀: 같은 ?v=36 세트로 정상 동작 (브라우저 캐시가 응답해도 버전은 일관)
        SITE["offline"] = False
        page.reload(wait_until="load")
        wait_chips(page)
        run_flow(page)
        result_raw_report(page, "오프라인→온라인 복귀 결과 화면")
        btn = page.locator('#resultInner [data-x6-print="plan"]')
        check(btn.count() == 1 and btn.inner_text().strip() == "⚡ X6 블루투스 바로 출력",
              "오프라인→온라인 복귀: X6 버튼 라벨 정상")
        check(script_srcs(page) == [s for s in script_srcs(page) if s.endswith("?v=36")] and len(script_srcs(page)) == 8,
              "오프라인→온라인 복귀: 스크립트 8종 모두 ?v=36 유지")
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
    SITE["files"] = blank_config(state_v36())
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


def main():
    only = set(x.strip().upper() for x in os.environ.get("V36_PARTS", "").split(",") if x.strip())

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
        browser.close()
    print("\n==================================================")
    print("%s · 산출물: %s" % ("ALL PASS" if not failures else str(len(failures)) + " FAIL", OUT))
    if failures:
        for f in failures:
            print("  -", f)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
