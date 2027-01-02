"""v38 검증 — 접수표 58mm 고정 · 용지 토글 제거 · 네모닉 저장 제거 · 버전 v38

A. 정적 점검 — sw.js `iv-care-v38` · ASSETS `?v=38` · index/admin/care 스크립트 태그 `?v=38` ·
   같은 origin .js/.html 네트워크 우선 규칙 · 무변경 파일(v37 대비)
   + v38: paperMode() 고정 '58' · paperToggleHtml/data-paper/paper-seg/setPaper 제거 ·
     saveNemonic/nemonicCanvas/btnNemo/toastNemoSaved 제거(4개 국어) · 58mm 유지 버튼(저장·X6·큰 블루투스) ·
     admin `58mm 고정` 표시·#cfgMixHint 새 문구 · v37 기능(배합금기 환자 화면 0건) 유지
B. 업그레이드 시뮬레이션 — 옛 상태(v37 서비스워커 + v37 캐시 + localStorage ivc.paper='80') → v38 배포 후 reload
   → `?v=38` 새 세트만 로드 · 캐시는 `iv-care-v38` 만 · 옛 캐시 삭제 · 그래도 58mm 고정 · 네모닉 0 · raw 키 0
   → 오프라인 폴백에서도 58mm 고정·네모닉 0
M. 모바일 390×844 — ivc.paper='80' 을 심고 열어도 58mm 동작(@page 58mm·인쇄 폭 54mm) · 토글 없음 ·
   네모닉 버튼/문구 0건 · 58mm 이미지 저장(384px PNG) · X6 버튼 · 패키지 모달 · 사전문진 결과 ·
   환자 화면 배합금기 0건(v37 유지) · 콘솔 에러 0건 · downloads/iv_v38_58mm_clean_mobile.png
E. 4개 국어(ko/en/ja/zh) — 네모닉 문구 0건 · 58mm 고정 버튼/힌트 실제 번역 · raw 키 0 · 콘솔 에러 0
F. 동의서 완료 → 자동 저장 → 큰 출력 버튼 유지(미지원=58mm 이미지 저장 / 지원=블루투스 출력)
G. admin.html — `58mm 고정` 표시 · #cfgMixHint 새 문구 · 저장 설정 paper '58'

usage: LD_LIBRARY_PATH=/workspace/.libdeps/root/usr/lib/x86_64-linux-gnu \\
       python3 tools/verify-v38.py [out_dir]
       전체 실행은 약 4분. 셸 제한(300초)이 있으면 V38_PARTS=A / B / M / E / F / G 로 나눠 실행한다.
"""
import http.server
import json
import mimetypes
import os
import pathlib
import re
import socket
import struct
import subprocess
import sys
import threading
import urllib.parse

from playwright.sync_api import sync_playwright

SRC_ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path("/workspace/work/v38/verify")
OUT.mkdir(parents=True, exist_ok=True)
DOWN = pathlib.Path("/workspace/downloads")
DOWN.mkdir(parents=True, exist_ok=True)

V37_REF = "f6c0bc0"   # 옛 상태(직전 v37 마지막 커밋) 기준
VER = "38"

NEMONIC_RE = re.compile(r"네모닉|Nemonic|ネモニック", re.I)
RAW_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?:x6[A-Z][A-Za-z0-9_]*|btnPrint58|btnThermal58|btnThermal58Short|paperLabel|paper80|paper58|"
    r"paperHint58|paper58Tip|btnThermal58Tip|btnNemo|toastNemoSaved|paperAria|toastPaper|ckPrint58)(?![A-Za-z0-9_])")
HANGUL_RE = re.compile(r"[\uAC00-\uD7A3]")
MIX_WORDS = ["배합금기", "혼합 금지", "별도 라인", "섞지 않고"]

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


def state_now():
    files = {}
    for p in sorted(SRC_ROOT.iterdir()):
        if p.is_file() and (p.name.endswith(DEPLOY_EXT) or p.name == "sw.js"):
            files[p.name] = p.read_bytes()
    return files


def old_state():
    """직전 배포 상태: v37 HTML/sw/JS 한 세트(서비스워커 v37 캐시)."""
    return state_from_ref(V37_REF)


def blank_config(files):
    files = dict(files)
    files["config.js"] = b"window.IVC_CONFIG = { syncUrl: '' };\n"
    return files


# ---------------------------------------------------------------------------
# 서버 — 디스크 대신 메모리에서 서빙(단계 전환 시 파일 세트를 통째로 바꾼다).
# GitHub Pages 처럼 Cache-Control: max-age=600 을 붙인다.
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


def new_ctx(browser, init=None, viewport=None, accept_downloads=True):
    ctx = browser.new_context(viewport=viewport or {"width": 390, "height": 844}, accept_downloads=accept_downloads)
    if init:
        ctx.add_init_script(init)
    page = ctx.new_page()
    errs = []
    page.on("console", lambda m: errs.append("CONSOLE " + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)))
    return ctx, page, errs


def wait_idle(page, timeout=30000):
    page.wait_for_function(IDLE, timeout=timeout)
    page.wait_for_timeout(200)


def wait_chips(page):
    page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
    wait_idle(page, 20000)
    page.wait_for_timeout(150)


def click_chip(page, chip, bundle_wait=1700):
    page.locator('#chips .chip[data-chip="%s"]' % chip).first.click()
    page.wait_for_timeout(bundle_wait)
    wait_idle(page)


def run_flow_skin(page, flag="none"):
    """피부 상담 = 광채·항산화 코스(글루타치온+치옥트산 → 배합금기 note) 케이스."""
    wait_chips(page)
    click_chip(page, "skin")
    page.wait_for_selector("#bundleBtn:not([hidden])", timeout=5000)
    page.wait_for_timeout(150)
    page.click("#bundleBtn")
    page.wait_for_timeout(1800)
    wait_idle(page)
    click_chip(page, "days")
    click_chip(page, "dry")
    click_chip(page, flag)
    page.wait_for_selector("#bundleBtn:not([hidden])", timeout=10000)
    wait_idle(page)
    page.click("#bundleBtn")
    page.wait_for_selector("#resultView:not([hidden])", timeout=45000)
    page.wait_for_timeout(800)


def raw_hits(page):
    txt = page.locator("body").inner_text()
    return sorted(set(m.group(0) for m in RAW_RE.finditer(txt)))


def nemonic_hits(text):
    return sorted(set(m.group(0) for m in NEMONIC_RE.finditer(text)))


def mix_hits(text):
    return [w for w in MIX_WORDS if w in text]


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


def wait_sw_active(page, cache_name, timeout_s=40):
    last = None
    for _ in range(int(timeout_s * 2)):
        try:
            last = sw_snapshot(page)
        except Exception as e:  # noqa: BLE001
            last = {"err": str(e)}
        if (last.get("keys") == [cache_name] and not last.get("waiting") and
                not last.get("installing") and last.get("active") == "activated" and last.get("controller")):
            return last
        page.wait_for_timeout(500)
    return last


def cache_entries(page, cache_name):
    return page.evaluate("""async (name) => {
      const c = await caches.open(name);
      return (await c.keys()).map(r => { const u = new URL(r.url); return u.pathname + u.search; });
    }""", cache_name)


def cache_text(page, cache_name, rel):
    return page.evaluate("""async (args) => {
      const c = await caches.open(args[0]);
      const r = await c.match(args[1]);
      return r ? await r.text() : null;
    }""", [cache_name, rel])


def script_srcs(page):
    return page.evaluate("() => Array.from(document.scripts).map(s => s.getAttribute('src')).filter(Boolean)")


def print_stub(page):
    page.evaluate("() => { window.__printed = 0; window.print = () => { window.__printed++; }; }")


def receipt_box(page):
    return page.evaluate("""() => {
      const el = document.querySelector('#receiptOut');
      const r = el.getBoundingClientRect();
      return { x: r.x, y: r.y, w: r.width, h: r.height, mm: r.width / 96 * 25.4,
               sw: el.scrollWidth, cw: el.clientWidth };
    }""")


def png_width(path):
    data = pathlib.Path(path).read_bytes()[:32]
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return None, None
    w, h = struct.unpack(">II", data[16:24])
    return w, h


# ---------------------------------------------------------------------------
# A. 정적 점검
# ---------------------------------------------------------------------------
def part_a_static():
    print("== A. 정적 점검 — sw v38 · 스크립트 ?v=38 · 58mm 고정 · 네모닉 제거 · 무변경 파일")
    sw = (SRC_ROOT / "sw.js").read_text(encoding="utf-8")
    check("var CACHE = 'iv-care-v38';" in sw, "sw.js: CACHE = iv-care-v38")
    check(all(("iv-care-v%d" % v) not in sw for v in range(13, 38)), "sw.js: 옛 캐시 이름(iv-care-v13~v37) 문자열 없음")
    check("offline-first app shell, v38" in sw, "sw.js: 헤더 주석 v38")
    m = re.search(r"var ASSETS = \[(.*?)\];", sw, re.S)
    assets = m.group(1) if m else ""
    asset_list = re.findall(r"'([^']+)'", assets)
    js_assets = [a for a in asset_list if a.endswith(".js") or ".js?" in a]
    check(len(js_assets) == 8 and all(a == "./%s.js?v=38" % a[2:-8] for a in js_assets),
          "sw.js ASSETS: JS 8종 모두 ?v=38 URL — %s" % js_assets)
    for fixed in ["./", "./index.html", "./admin.html", "./care.html", "./manifest.json", "./icon.svg",
                  "./icon-192.png", "./icon-512.png", "./icon-maskable-512.png", "./icon-180.png"]:
        check(fixed in asset_list, "sw.js ASSETS: %s 유지" % fixed)
    check("self.skipWaiting()" in sw and "self.clients.claim()" in sw, "sw.js: install skipWaiting · activate clients.claim")
    check("cache: 'reload'" in sw and "c.addAll(" not in sw,
          "sw.js: 프리캐시 install 이 HTTP 캐시를 건너뛰고(cache:'reload') 새로 받음 — addAll 미사용")
    check("k.indexOf('iv-care-')===0 && k !== CACHE" in sw and "caches.delete(k)" in sw,
          "sw.js: activate 에서 옛 iv-care-* 캐시 삭제")
    check("if (req.mode === 'navigate')" in sw, "sw.js: navigate 분기 유지")
    check("/\\.(?:js|html)$/i.test(url.pathname)" in sw, "sw.js: 같은 origin .js/.html 네트워크 우선 분기")
    check(sw.count("cache: 'no-cache'") == 2, "sw.js: navigate·js/html 모두 HTTP 캐시 재검증(cache:'no-cache') (%d)" % sw.count("cache: 'no-cache'"))
    check("status: 503" in sw, "sw.js: 오프라인 캐시 미스 시 503 응답 유지")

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
        check(srcs == [w + "?v=38" for w in want], "%s: 로컬 스크립트 %d종 모두 ?v=38 — %s" % (name, len(want), srcs))
        check("updateViaCache:'none'" in html or "updateViaCache: 'none'" in html, "%s: sw 등록 updateViaCache none" % name)
        for w in want:
            check((w + "?v=38") in asset_list, "%s 의 %s?v=38 가 sw.js ASSETS 에 있음" % (name, w))

    # 무변경 파일 — v37 대비
    for name in ("config.js", "Code.gs", "server-v25/ClinicServerV25.gs", "core.js", "photos.js",
                 "qrcode-mini.js", "consent-doc.js", "consent-store.js", "x6-ble.js", "manifest.json",
                 "icon.svg", "icon-192.png", "icon-512.png", "icon-maskable-512.png", "icon-180.png"):
        try:
            if name.endswith(".png"):
                head = git_show_bytes(V37_REF, name)
                now = (SRC_ROOT / name).read_bytes()
                same = head == now
            else:
                same = git_show(V37_REF, name) == (SRC_ROOT / name).read_text(encoding="utf-8")
            check(same, "%s: v37 대비 내용 무변경" % name)
        except Exception as e:  # noqa: BLE001
            print("SKIP %s 비교 불가: %s" % (name, e))

    # care.html 은 ?v=38 승격뿐
    care_head = git_show(V37_REF, "care.html")
    care_now = (SRC_ROOT / "care.html").read_text(encoding="utf-8").replace("?v=38", "?v=37")
    check(care_head == care_now, "care.html: v37 대비 변경은 ?v=38 승격뿐")

    # ---- index.html: 58mm 고정 · 토글 제거 · 네모닉 제거 ----
    idx = (SRC_ROOT / "index.html").read_text(encoding="utf-8")
    check("function paperMode(){ return '58'; }" in idx, "index.html: paperMode() 가 항상 '58' 반환")
    check("=== '58' ? '58' : '80'" not in idx, "index.html: '58' 아니면 '80' 으로 되돌리는 분기 0건")
    check("paper: '58' }" in idx or "paper: '58'" in idx, "index.html: defaultCfg paper '58'")
    check("function paperToggleHtml(" not in idx, "index.html: paperToggleHtml 제거")
    check("data-paper" not in idx, "index.html: [data-paper] 토글 버튼·클릭 처리 제거")
    check("paper-seg" not in idx, "index.html: .paper-seg 세그먼트 CSS·마크업 제거")
    check("function setPaper(" not in idx and "toast(T('toastPaper'" not in idx, "index.html: setPaper·toastPaper 제거")
    check("document.documentElement.classList.add('paper58')" in idx, "index.html: applyPaperDom 이 늘 html.paper58 적용")
    check("'@media print{@page{size:58mm auto;margin:2mm}}'" in idx, "index.html: pageStyle 이 58mm @page 고정")
    check("@page{size:58mm auto;margin:2mm}" in idx and "@page{size:80mm" not in idx, "index.html: 인쇄 CSS @page 도 58mm(80mm 규칙 없음)")
    check("html.paper58 #receiptOut{max-width:54mm" in idx, "index.html: 58mm 인쇄 CSS(폭 54mm) 유지")
    check("T('btnPrint58')" in idx and "T('ckPrint58')" in idx and "T('pkgActReceipt58')" in idx,
          "index.html: 접수표·사전문진·패키지 버튼 라벨이 늘 58mm 라벨")
    check("id=\"paperHint\"" in idx and "T('paperHint58')" in idx, "index.html: 하단 힌트 paperHint58 유지")
    # 네모닉 — UI·코드 모두 제거
    for gone, label in [
        ('id="saveNemonic"', "index.html: #saveNemonic 버튼 제거"),
        ("function saveNemonic(", "index.html: saveNemonic() 제거"),
        ("function nemonicCanvas(", "index.html: nemonicCanvas() 제거"),
        ("function memoWrap(", "index.html: memoWrap() 제거"),
        ("window.__ivNemonicCanvas", "index.html: __ivNemonicCanvas 제거"),
        ("NEMO_BASE", "index.html: NEMO_BASE 제거"),
        ("nemoFileName", "index.html: nemoFileName 제거"),
        ("btnNemo", "index.html: btnNemo 참조 제거"),
        ("네모닉", "index.html: '네모닉' 문구 0건"),
        ("Nemonic", "index.html: 'Nemonic' 문구 0건"),
    ]:
        check(gone not in idx, label)
    check("id=\"saveThermal58\"" in idx and "id=\"checkThermal58\"" in idx and "id=\"pkgThermal58\"" in idx,
          "index.html: 58mm 이미지 저장 버튼(결과·사전문진·패키지) 유지")
    check("function wrapThermalText(" in idx and "THERMAL_FONT" in idx and "wrapThermalText(ctx" in idx,
          "index.html: 58mm 캔버스 글자 줄바꿈 헬퍼(wrapThermalText·THERMAL_FONT) 유지 — 네모닉 코드와 분리")
    check("id=\"printReceipt\"" in idx and "id=\"checkPrint\"" in idx, "index.html: 접수표 출력 버튼 유지")
    check("data-x6-print=\"plan\"" in idx or "x6ButtonHtml('plan'" in idx, "index.html: X6 버튼 유지")
    check("id=\"consentBigPrint\"" in idx and "id=\"consentBigPrintTxt\"" in idx, "index.html: 동의서 완료 큰 출력 버튼 유지")
    check(".cdone-print{display:flex" in idx and "min-height:88px" in idx and "font-size:25px;font-weight:900" in idx,
          "index.html: 큰 출력 버튼 CSS(88px·25px, 모바일 84px·24px) 유지")
    check("font-size:24px" in idx, "index.html: 모바일 큰 버튼 24px 규칙 유지")
    # v37 유지
    check("function isMixNote(n){ return !!noteMixRule(n); }" in idx, "index.html(v37): isMixNote 필터 유지")
    check("var uiNotes = plan.notes.filter(function (n){ return !isMixNote(n); });" in idx,
          "index.html(v37): 환자 화면 배합금기 note 제거 유지")
    check("function rcNotes(plan){" in idx and "rc-warn" in idx, "index.html(v37): 의료진 접수표 배합금기 유지")
    check("cfg.paper" not in idx, "index.html: cfg.paper 값에 따른 분기 없음")

    # ---- i18n.js ----
    i18n = (SRC_ROOT / "i18n.js").read_text(encoding="utf-8")
    for gone, label in [
        ("btnNemo", "i18n.js: btnNemo 4개 국어 제거"),
        ("toastNemoSaved", "i18n.js: toastNemoSaved 4개 국어 제거"),
        ("네모닉", "i18n.js: '네모닉' 문구 0건"),
        ("Nemonic", "i18n.js: 'Nemonic' 문구 0건"),
        ("ネモニック", "i18n.js: 'ネモニック' 문구 0건"),
        ("paperLabel", "i18n.js: paperLabel 제거"),
        ("paperAria", "i18n.js: paperAria 제거"),
        ("paper80", "i18n.js: paper80 제거"),
        ("paper58Tip", "i18n.js: paper58Tip 제거"),
        ("toastPaper", "i18n.js: toastPaper 제거"),
    ]:
        check(gone not in i18n, label)
    check(i18n.count("paperHint58:") == 4, "i18n.js: paperHint58 4개 국어 존재 (%d)" % i18n.count("paperHint58:"))
    check(i18n.count("btnPrint58:") == 4 and i18n.count("ckPrint58:") == 4 and i18n.count("pkgActReceipt58:") == 4,
          "i18n.js: 58mm 라벨 키 3종 4개 국어 유지")
    check(i18n.count("btnThermal58:") == 4 and i18n.count("btnThermal58Short:") == 4 and i18n.count("btnThermal58Tip:") == 4,
          "i18n.js: 58mm 이미지 저장 키 4개 국어 유지")
    check(i18n.count("x6Btn:") == 4, "i18n.js: X6 키 4개 국어 유지")
    check(i18n.count("csDonePrint:") == 4 and i18n.count("csDoneAlt58:") == 4, "i18n.js: 동의서 완료 큰 버튼 키 유지")
    for m_ in re.finditer(r"paperHint58: '([^']*)'", i18n):
        check("58mm" in m_.group(1), "i18n.js paperHint58 58mm 기준 문구 — %s" % m_.group(1)[:44])

    # ---- admin.html ----
    adm = (SRC_ROOT / "admin.html").read_text(encoding="utf-8")
    check('id="cfgPaper"' not in adm and "<select id=\"cfgPaper\">" not in adm, "admin.html: 접수표 용지 선택 드롭다운 제거")
    check('id="cfgPaperFixed"' in adm and "58mm 고정" in adm, "admin.html: '58mm 고정' 표시")
    check("out.paper = '58';" in adm and "paper: '58'," in adm, "admin.html: 설정 paper 늘 '58' 로 정규화·저장")
    check("LS.set(lsKey('ivc.paper'), '58')" in adm and "LS.set(lsKey('ivc.paper'), '80')" not in adm,
          "admin.html: localStorage ivc.paper 도 '58' 로만 저장")
    check("환자 화면에는 숨기고 관리자 모드·의료진 접수표에만 표시됩니다." in adm, "admin.html: #cfgMixHint 새 문구")
    check("환자 결과·접수표에" not in adm, "admin.html: 옛 #cfgMixHint 문구('환자 결과·접수표에') 제거")
    check("cfgMixHint" in adm and "배합금기 자동 안내" in adm, "admin.html: 배합금기 안내 각주 유지")

    # README v38
    rd = (SRC_ROOT / "README.md").read_text(encoding="utf-8")
    check("## v38 — 접수표 58mm 고정 · 네모닉 저장 제거" in rd, "README.md: v38 절 추가")


# ---------------------------------------------------------------------------
# B. 업그레이드 시뮬레이션 (v37 SW + v37 캐시 + ivc.paper='80' → v38)
# ---------------------------------------------------------------------------
def part_b_upgrade(browser):
    print("\n== B. 업그레이드 시뮬레이션 — 옛 상태(v37 SW·캐시·ivc.paper='80') → v38")
    SITE["offline"] = False
    SITE["files"] = blank_config(old_state())
    httpd, base = start_server()
    try:
        ctx, page, errs = new_ctx(browser, init=BT_CANCEL_JS)
        page.goto(base + "/index.html?mode=iv", wait_until="load")
        page.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=30000)
        page.wait_for_function("async () => (await caches.keys()).indexOf('iv-care-v37') >= 0", timeout=30000)
        snap = sw_snapshot(page)
        check(snap.get("keys") == ["iv-care-v37"], "옛 상태: 서비스워커 v37 캐시만 존재 %s" % snap)

        # 예전 용지 설정(ivc.paper='80')이 남아 있는 폰을 재현
        page.evaluate("() => localStorage.setItem('ivc.paper', '80')")
        page.reload(wait_until="load")
        wait_chips(page)
        check(page.evaluate("() => document.documentElement.classList.contains('paper58')") is False and
              "80mm auto;margin:4mm" in (page.evaluate("() => document.getElementById('pageStyle').textContent") or ""),
              "재현: v37 은 ivc.paper='80' 이면 80mm @page")
        run_flow_skin(page)
        check(page.locator("#resultInner .paper-seg").count() == 1 and page.locator("#resultInner #saveNemonic").count() == 1,
              "재현: v37 결과 화면에는 용지 토글(.paper-seg)·네모닉 저장(#saveNemonic) 이 있었다")
        page.screenshot(path=str(OUT / "b1-old-v37-mobile.png"))
        old_srcs = script_srcs(page)
        check(len(old_srcs) == 8 and all(s.endswith("?v=37") for s in old_srcs), "옛 상태 스크립트 ?v=37 8종")

        # v38 배포 → reload
        SITE["files"] = blank_config(state_now())
        REQUEST_LOG.clear()
        page.reload(wait_until="load")
        wait_chips(page)
        srcs = script_srcs(page)
        check(len(srcs) == 8 and all(s.endswith("?v=38") for s in srcs),
              "v38 배포 후 reload: index.html 이 ?v=38 스크립트 8종 로드 — %s" % srcs)
        req_js = sorted(set(u for (_, u) in REQUEST_LOG
                             if u.split("?")[0].endswith(".js") and not u.split("?")[0].endswith("/sw.js")))
        check(all("?v=38" in u for u in req_js) and len(req_js) >= 8,
              "v38 배포 후 reload: 실제 요청한 JS 모두 ?v=38 (%d개)" % len(req_js))
        snap = wait_sw_active(page, "iv-care-v38")
        check(snap.get("keys") == ["iv-care-v38"], "새 서비스워커 활성: 캐시는 iv-care-v38 만 남고 iv-care-v37 삭제 — %s" % snap)

        ents = cache_entries(page, "iv-care-v38")
        want_ents = ["/core.js?v=38", "/i18n.js?v=38", "/x6-ble.js?v=38", "/config.js?v=38", "/photos.js?v=38",
                     "/qrcode-mini.js?v=38", "/consent-doc.js?v=38", "/consent-store.js?v=38", "/index.html"]
        check(all(w in ents for w in want_ents), "iv-care-v38 캐시: ?v=38 JS 8종 + html 프리캐시 — %s" % sorted(ents))
        check(not any(e.endswith(".js") for e in ents), "iv-care-v38 캐시에 버전 없는 .js 항목 없음")
        for hn in ("./index.html", "./admin.html", "./care.html"):
            ht = cache_text(page, "iv-care-v38", hn) or ""
            check("?v=38" in ht, "iv-care-v38 캐시의 %s 가 새 버전(?v=38 스크립트)" % hn)
        hi = cache_text(page, "iv-care-v38", "./index.html") or ""
        check("function paperMode(){ return '58'; }" in hi and "saveNemonic" not in hi,
              "iv-care-v38 캐시 index.html 이 v38 내용(paperMode '58' · saveNemonic 없음)")
        ci = cache_text(page, "iv-care-v38", "./i18n.js?v=38") or ""
        check("paperHint58:" in ci and "btnNemo" not in ci and "네모닉" not in ci,
              "iv-care-v38 캐시 i18n.js 가 v38 내용(네모닉 없음 · paperHint58 있음)")
        check(cache_text(page, "iv-care-v38", "./x6-ble.js?v=38") is not None, "iv-care-v38 캐시에 x6-ble.js?v=38 적재")

        # 전환 후 — ivc.paper='80' 이 남아 있는데도 58mm 고정 · 네모닉 0 · raw 키 0
        check(page.evaluate("() => localStorage.getItem('ivc.paper')") == "80", "전환 후에도 옛 localStorage ivc.paper='80' 잔존(시나리오)")
        check(page.evaluate("() => document.documentElement.classList.contains('paper58')") is True,
              "ivc.paper='80' 인데도 html.paper58 클래스")
        check(page.evaluate("() => document.getElementById('pageStyle').textContent") == "@media print{@page{size:58mm auto;margin:2mm}}",
              "ivc.paper='80' 인데도 @page 58mm auto; margin 2mm")
        run_flow_skin(page)
        check(raw_hits(page) == [], "v38 전환 후 결과 화면 raw i18n 키 0건 (%s)" % raw_hits(page)[:6])
        check(not nemonic_hits(page.locator("body").inner_text()) and page.locator("#saveNemonic").count() == 0,
              "v38 전환 후: 네모닉 버튼/문구 0건")
        check(page.locator("#resultInner .paper-seg").count() == 0 and page.locator("#resultInner [data-paper]").count() == 0,
              "v38 전환 후: 용지 토글 0")
        pr = page.locator("#printReceipt")
        check(pr.count() == 1 and "58mm" in pr.inner_text(), "v38 전환 후: 출력 버튼 라벨 '%s'" % (pr.inner_text() if pr.count() else "없음"))
        check(page.locator("#saveThermal58").count() == 1 and page.locator("#resultInner .rec-card").count() == 3,
              "v38 전환 후: 58mm 이미지 저장 버튼 · 추천 카드 3개")
        br = page.locator('#resultInner [data-x6-print="plan"]')
        check(br.count() == 1 and "X6" in br.inner_text(), "v38 전환 후: X6 버튼 '%s'" % (br.inner_text().strip() if br.count() else "없음"))
        page.screenshot(path=str(OUT / "b2-v38-mobile.png"))
        check(errs == [], "v38 전환 후 콘솔/페이지 에러 0건 (%s)" % errs[:3])

        # 오프라인 폴백 — 캐시된 v38 세트로 부팅 · 그래도 58mm 고정
        print("-- 오프라인 폴백")
        SITE["offline"] = True
        page.reload(wait_until="load")
        wait_chips(page)
        srcs_off = script_srcs(page)
        check(len(srcs_off) == 8 and all(s.endswith("?v=38") for s in srcs_off),
              "오프라인 reload: 캐시된 index.html 로 부팅 · ?v=38 스크립트 8종")
        run_flow_skin(page)
        check(raw_hits(page) == [] and not nemonic_hits(page.locator("body").inner_text()),
              "오프라인: raw 키 0 · 네모닉 0")
        check(page.evaluate("() => document.documentElement.classList.contains('paper58')") is True and
              page.evaluate("() => document.getElementById('pageStyle').textContent") == "@media print{@page{size:58mm auto;margin:2mm}}",
              "오프라인: 58mm 고정 유지")
        off_fetch = page.evaluate("""async () => {
          const r = await fetch('./i18n.js?v=38');
          const t = await r.text();
          return { status: r.status, hasKey: t.indexOf('paperHint58:') >= 0 && t.indexOf('btnNemo') < 0 };
        }""")
        check(off_fetch.get("status") == 200 and off_fetch.get("hasKey"),
              "오프라인: fetch('./i18n.js?v=38') 캐시 폴백 200 · v38 내용 %s" % off_fetch)
        SITE["offline"] = False
        check(errs == [], "B 전체 콘솔/페이지 에러 0건 (%s)" % errs[:3])
        ctx.close()
    finally:
        httpd.shutdown()
        SITE["offline"] = False


# ---------------------------------------------------------------------------
# M. 모바일 390×844 — 58mm 고정 · 토글 0 · 네모닉 0 · 출력물 유지
# ---------------------------------------------------------------------------
def part_m_mobile(browser):
    print("\n== M. 모바일 390×844 — 58mm 고정 · 토글 0 · 네모닉 0 · 58mm PNG · X6 · 패키지 · 사전문진")
    SITE["offline"] = False
    SITE["files"] = blank_config(state_now())
    httpd, base = start_server()
    try:
        ctx, page, errs = new_ctx(browser, init=BT_CANCEL_JS)
        page.goto(base + "/index.html?mode=iv", wait_until="load")
        wait_chips(page)
        page.evaluate("() => localStorage.setItem('ivc.paper', '80')")
        page.reload(wait_until="load")
        wait_chips(page)
        check(page.evaluate("() => localStorage.getItem('ivc.paper')") == "80", "시드: localStorage ivc.paper='80'")
        st0 = page.evaluate("""() => ({
          paper58: document.documentElement.classList.contains('paper58'),
          ps: (document.getElementById('pageStyle') || {}).textContent || '',
          seg: document.querySelectorAll('.paper-seg,[data-paper]').length,
          vw: window.innerWidth, sw: document.documentElement.scrollWidth
        })""")
        check(st0["paper58"] is True, "ivc.paper='80' 새김 · 로드: html.paper58 클래스")
        check(st0["ps"] == "@media print{@page{size:58mm auto;margin:2mm}}", "로드: pageStyle @page 58mm auto; margin 2mm — %s" % st0["ps"])
        check(st0["seg"] == 0, "로드: 용지 토글 세그먼트 0개")
        check(st0["sw"] <= st0["vw"] + 1, "로드: 가로 넘침 0 (%s)" % st0)

        run_flow_skin(page)
        res = page.locator("#resultInner")
        rtxt = res.inner_text()
        body_txt = page.locator("body").inner_text()
        check(raw_hits(page) == [], "결과 화면 raw i18n 키 0건 (%s)" % raw_hits(page)[:6])
        check(not nemonic_hits(body_txt) and page.locator("#saveNemonic").count() == 0 and page.locator("[id*=emonic]").count() == 0,
              "결과 화면: 네모닉 버튼/문구 0건 (%s)" % (nemonic_hits(body_txt) or "없음"))
        check(res.locator(".paper-seg").count() == 0 and res.locator("[data-paper]").count() == 0 and "접수표 용지" not in rtxt,
              "결과 화면: 접수표 용지 80mm/58mm 토글 없음")
        check("80mm" not in body_txt, "결과 화면: '80mm' 문구 0건")
        check(not mix_hits(rtxt) and res.locator("[data-mix]").count() == 0 and res.locator(".notes__k").count() == 0,
              "v37 유지: 환자 결과 화면 배합금기 0건 · 확인해 주세요 머리말 없음")
        check(res.locator(".rec-card").count() == 3, "추천 수액 3가지 카드 유지")

        # 버튼 — 58mm 출력 · 58mm 이미지 저장 · X6 · 동의서 · 토글 없음
        ids = page.evaluate("() => Array.from(document.querySelectorAll('#resultInner .ractions button')).map(b => b.id || b.getAttribute('data-x6-print') || '(no-id)')")
        check("saveNemonic" not in ids, "결과 버튼 목록에 saveNemonic 없음 — %s" % ids)
        check("saveThermal58" in ids and "printReceipt" in ids, "58mm 이미지 저장 · 접수표 출력 버튼 있음")
        pr = page.locator("#printReceipt")
        check(pr.count() == 1 and pr.inner_text().strip() == "접수표 출력 (58mm)", "출력 버튼 라벨 '접수표 출력 (58mm)' — '%s'" % (pr.inner_text().strip() if pr.count() else "없음"))
        th = page.locator("#saveThermal58")
        check(th.count() == 1 and th.inner_text().strip() == "58mm 이미지 저장", "58mm 저장 버튼 라벨 — '%s'" % (th.inner_text().strip() if th.count() else "없음"))
        x6 = page.locator('#resultInner [data-x6-print="plan"]')
        check(x6.count() == 1 and x6.inner_text().strip() == "⚡ X6 블루투스 바로 출력",
              "X6 버튼 '⚡ X6 블루투스 바로 출력' — '%s'" % (x6.inner_text().strip() if x6.count() else "없음"))
        check(x6.is_disabled() is True, "코스 선택 전: X6·접수표·58mm 저장 잠김(needChoice) — v34 동작 유지")
        hint = page.locator("#paperHint").inner_text()
        check(hint == "접수표는 58mm 감열지 고정 · 58mm 이미지 저장은 티니프린트(Tiny Print) 앱으로 불러와 출력해요",
              "하단 힌트 58mm 기준 문구 — '%s'" % hint)
        page.screenshot(path=str(OUT / "m1-result-mobile.png"))

        # 코스 선택 → 접수표(58mm @page · 폭 54mm) · 배합금기 유지(v37)
        res.locator(".rec-card").first.click()
        page.wait_for_timeout(350)
        check(x6.is_disabled() is False, "코스 선택 후: X6 버튼 활성")
        # 브리프 산출물 캡처 — 모바일 390×844: 코스 선택 후 58mm 출력 버튼·58mm 이미지 저장·X6 활성 상태
        shot = DOWN / "iv_v38_58mm_clean_mobile.png"
        page.locator("#printReceipt").scroll_into_view_if_needed()
        page.wait_for_timeout(350)
        page.screenshot(path=str(shot))
        check(shot.exists() and shot.stat().st_size > 20000, "산출물 downloads/iv_v38_58mm_clean_mobile.png 저장")
        print_stub(page)
        page.click("#printReceipt")
        page.wait_for_timeout(250)
        check(page.evaluate("() => window.__printed") == 1, "접수표 출력 클릭 → 인쇄 호출 1회")
        rc = page.locator("#receiptOut").inner_text()
        check("선택한 수액" in rc and "배합금기" in rc and "혼합 금지" in rc, "58mm 접수표: 선택한 수액 · 배합금기 경고 유지(의료진용)")
        page.emulate_media(media="print")
        page.wait_for_timeout(200)
        b58 = receipt_box(page)
        check(abs(b58["mm"] - 54) < 0.6, "인쇄 미리보기: 접수표 폭 %.2fmm = 58 - 2×2mm" % b58["mm"])
        check(b58["sw"] <= b58["cw"] + 1, "인쇄 미리보기: 가로 넘침 0 (%s ≤ %s)" % (b58["sw"], b58["cw"]))
        page.emulate_media(media="screen")
        page.wait_for_timeout(150)

        # 58mm 이미지 저장 — 티니프린트용 384px PNG
        with page.expect_download() as dl:
            page.click("#saveThermal58")
        d = dl.value
        pth = OUT / d.suggested_filename
        d.save_as(str(pth))
        w, h = png_width(pth)
        check(re.fullmatch(r"iv-receipt-58mm-\d{6}\.png", d.suggested_filename) is not None,
              "58mm 이미지 저장 다운로드 파일명 — %s" % d.suggested_filename)
        check(w == 384 and h and h > 100, "58mm PNG 가로 384px · 세로 %s px" % h)

        # X6 버튼 — 클릭 → requestDevice 호출(모의)
        x6.click()
        page.wait_for_timeout(700)
        rd = page.evaluate("() => window.__rdCalls || 0")
        xs = page.evaluate("() => window.X6BLE.getState()")
        check(rd == 1, "X6 버튼 클릭 → navigator.bluetooth.requestDevice 호출 1회")
        check(xs.get("busy") is False and xs.get("status") == "error" and xs.get("errorCode") == "cancelled",
              "X6 취소 → error/cancelled · busy 해제 %s" % {k: xs.get(k) for k in ("status", "errorCode", "busy")})

        # 패키지 모달 — 네모닉 0 · 상시 각주(배합금기) 0 · 58mm 라벨
        page.click("#openPackagesResult")
        page.wait_for_selector("#packagesModal:not([hidden])", timeout=5000)
        page.wait_for_timeout(450)
        pmtxt = page.locator("#packagesModal").inner_text()
        check(not nemonic_hits(pmtxt) and page.locator("#packagesModal #saveNemonic").count() == 0,
              "패키지 모달: 네모닉 0건 (%s)" % (nemonic_hits(pmtxt) or "없음"))
        check(not mix_hits(pmtxt) and page.locator("#packagesModal .pkg-safe").count() == 0 and
              page.locator("#packagesModal .pkg-card__mix").count() == 0,
              "패키지 모달(v37 유지): 환자 화면 배합금기 0건")
        check(page.locator("#packagesModal .paper-seg").count() == 0, "패키지 모달: 용지 토글 0개")
        page.locator("#packagesModal .pkg-card").first.click()
        page.wait_for_timeout(400)
        pk = page.locator("#pkgReceipt")
        check(pk.count() == 1 and pk.inner_text().strip() == "접수표 출력 (58mm)", "패키지 선택 바: '%s'" % (pk.inner_text().strip() if pk.count() else "없음"))
        check(page.locator("#pkgThermal58").count() == 1 and page.locator("#pkgThermal58").inner_text().strip() == "58mm 저장",
              "패키지 선택 바: 58mm 저장 버튼")
        check(page.locator("#pkgBar .pkg-bar__mix").count() == 0 and not mix_hits(page.locator("#pkgBar").inner_text()),
              "패키지 선택 바: 배합금기 경고 0건")
        page.locator("#pkgBar").scroll_into_view_if_needed()
        page.screenshot(path=str(OUT / "m2-package-bar-mobile.png"))
        print_stub(page)
        pk.click()
        page.wait_for_timeout(250)
        check(page.evaluate("() => window.__printed") == 1, "패키지 접수표 출력 → 인쇄 호출 1회")
        page.emulate_media(media="print")
        page.wait_for_timeout(200)
        pb = receipt_box(page)
        check(abs(pb["mm"] - 54) < 0.6, "패키지 접수표도 58mm 폭 %.2fmm" % pb["mm"])
        page.emulate_media(media="screen")
        page.click("#pkgClose")
        page.wait_for_timeout(300)

        # 사전문진 결과 — 58mm 라벨 · 토글 없음 · 네모닉 없음 · 58mm PNG
        page.goto(base + "/index.html", wait_until="load")
        page.wait_for_timeout(1300)
        page.locator("#homeGrid .launcher-card").first.click()
        page.wait_for_timeout(500)
        for _ in range(8):
            if page.locator("#checkView .check-sum").count() > 0:
                break
            opts = page.locator("#checkView .qopt")
            if opts.count() == 0:
                break
            opts.first.click()
            page.wait_for_timeout(150)
            nxt = page.locator("#checkNext")
            if nxt.count() == 0 or nxt.is_disabled():
                break
            nxt.click()
            page.wait_for_timeout(400)
        check(page.locator("#checkView .check-sum").count() > 0, "사전문진 결과 화면 표시")
        ct = page.locator("#checkView").inner_text()
        check(not nemonic_hits(ct), "사전문진 결과: 네모닉 0건 (%s)" % (nemonic_hits(ct) or "없음"))
        check(page.locator("#checkView .paper-seg").count() == 0 and page.locator("#checkView [data-paper]").count() == 0,
              "사전문진 결과: 용지 토글 0개")
        check(page.locator("#checkPrint").count() == 1 and page.locator("#checkPrint").inner_text().strip() == "58mm 접수표 인쇄",
              "사전문진: '58mm 접수표 인쇄' — '%s'" % (page.locator("#checkPrint").inner_text().strip() if page.locator("#checkPrint").count() else "없음"))
        check(page.locator("#checkThermal58").count() == 1 and page.locator("#checkThermal58").inner_text().strip() == "58mm 이미지 저장",
              "사전문진: 58mm 이미지 저장 버튼")
        with page.expect_download() as dl2:
            page.click("#checkThermal58")
        check(re.fullmatch(r"iv-receipt-58mm-\d{6}\.png", dl2.value.suggested_filename) is not None,
              "사전문진 58mm PNG 저장: %s" % dl2.value.suggested_filename)
        print_stub(page)
        page.click("#checkPrint")
        page.wait_for_timeout(200)
        check("사전문진 접수 요약" in page.locator("#receiptOut").inner_text(), "사전문진 접수표 인쇄 유지")
        page.emulate_media(media="print")
        page.wait_for_timeout(200)
        cb = receipt_box(page)
        check(abs(cb["mm"] - 54) < 0.6, "사전문진 접수표 58mm 폭 %.2fmm" % cb["mm"])
        page.emulate_media(media="screen")

        check(errs == [], "M 콘솔/페이지 에러 0건 (%s)" % errs[:3])
        ctx.close()

        # 미지원(아이패드·인앱) — X6 버튼 비활성 + 안내 · 58mm 저장은 그대로 동작
        ctx2, page2, errs2 = new_ctx(browser, init=NO_BT_JS)
        page2.goto(base + "/index.html?mode=iv", wait_until="load")
        run_flow_skin(page2)
        page2.locator("#resultInner .rec-card").first.click()
        page2.wait_for_timeout(300)
        x6d = page2.locator('#resultInner [data-x6-print="plan"]')
        check(x6d.count() == 1 and x6d.is_disabled(), "미지원: X6 버튼 비활성")
        note = page2.locator('[data-x6="note"]')
        check(note.count() == 1 and "Web Bluetooth" in note.inner_text() and "티니프린트" in note.inner_text(),
              "미지원: 버튼 자리 안내 문구 유지")
        check(not nemonic_hits(page2.locator("body").inner_text()), "미지원: 네모닉 0건")
        with page2.expect_download() as dl3:
            page2.click("#saveThermal58")
        check(re.fullmatch(r"iv-receipt-58mm-\d{6}\.png", dl3.value.suggested_filename) is not None,
              "미지원: 58mm 이미지 저장 정상 — %s" % dl3.value.suggested_filename)
        check(errs2 == [], "M 미지원 콘솔/페이지 에러 0건 (%s)" % errs2[:3])
        ctx2.close()
    finally:
        httpd.shutdown()


# ---------------------------------------------------------------------------
# E. 4개 국어 — 네모닉 0건 · 58mm 고정 버튼/힌트 실제 번역 · raw 키 0
# ---------------------------------------------------------------------------
def part_e_i18n(browser):
    print("\n== E. 4개 국어 — 네모닉 0건 · 58mm 고정 버튼/힌트 · raw 키 0")
    SITE["offline"] = False
    SITE["files"] = blank_config(state_now())
    httpd, base = start_server()
    try:
        ctx, page, errs = new_ctx(browser, init=NO_BT_JS)
        page.goto(base + "/index.html?mode=iv", wait_until="load")
        wait_chips(page)
        keys = ["paperHint58", "btnPrint58", "btnThermal58", "btnThermal58Short", "btnThermal58Tip",
                "ckPrint58", "pkgActReceipt58", "x6Btn", "csDonePrint", "csDoneAlt58"]
        trans = page.evaluate("""(args) => {
          const out = {};
          for (const l of args.langs) { out[l] = {}; for (const k of args.keys) out[l][k] = String(window.IVI18N.t(l, k)); }
          return out;
        }""", {"langs": ["ko", "en", "ja", "zh"], "keys": keys})
        gone = page.evaluate("""() => {
          const out = {};
          for (const l of ['ko','en','ja','zh']) out[l] = ['btnNemo','toastNemoSaved','paperLabel','paper80','paper58','paper58Tip','toastPaper'].map(k => String(window.IVI18N.t(l, k)));
          return out;
        }""")
        bad_key, bad_ko, bad_foreign, bad_gone = [], [], [], []
        for lang in ("ko", "en", "ja", "zh"):
            for k in keys:
                v = trans[lang][k]
                if not v or v == k:
                    bad_key.append("%s:%s" % (lang, k))
                elif lang == "ko" and not HANGUL_RE.search(v):
                    bad_ko.append(k)
                elif lang != "ko" and HANGUL_RE.search(v):
                    bad_foreign.append("%s:%s" % (lang, k))
            for k, v in zip(["btnNemo", "toastNemoSaved", "paperLabel", "paper80", "paper58", "paper58Tip", "toastPaper"], gone[lang]):
                if v != k:   # 사전에서 지웠으면 t() 가 키 이름을 그대로 돌려준다
                    bad_gone.append("%s:%s=%s" % (lang, k, v))
        check(not bad_key, "i18n: 58mm·X6·동의서 키 10종 × 4개 국어 실제 문구 %s" % bad_key[:5])
        check(not bad_ko, "i18n: ko 키 모두 한글 문구 %s" % bad_ko[:5])
        check(not bad_foreign, "i18n: en/ja/zh 에 한글 혼입 0 %s" % bad_foreign[:5])
        check(not bad_gone, "i18n: 네모닉·용지 토글 옛 키 7종 4개 국어에서 제거됨 %s" % bad_gone[:5])
        for lang in ("ko", "en", "ja", "zh"):
            check("58mm" in trans[lang]["paperHint58"], "[%s] paperHint58 58mm 기준 문구 — %s" % (lang, trans[lang]["paperHint58"][:40]))
            check("58mm" in trans[lang]["btnPrint58"] and "58mm" in trans[lang]["pkgActReceipt58"],
                  "[%s] 접수표 라벨 58mm 표기" % lang)
        ctx.close()

        for lang in ("ko", "en", "ja", "zh"):
            ctxl, pagel, errsl = new_ctx(browser, init=BT_CANCEL_JS)
            pagel.goto(base + "/index.html?mode=iv&lang=" + lang, wait_until="load")
            run_flow_skin(pagel)
            body = pagel.locator("body").inner_text()
            check(not nemonic_hits(body), "[%s] 결과 화면 네모닉 문구 0건 (%s)" % (lang, nemonic_hits(body) or "없음"))
            check(pagel.locator("#saveNemonic").count() == 0 and pagel.locator("#resultInner .paper-seg").count() == 0,
                  "[%s] 네모닉 버튼 0 · 용지 토글 0" % lang)
            check(raw_hits(pagel) == [], "[%s] raw i18n 키 0건 (%s)" % (lang, raw_hits(pagel)[:5]))
            prt = pagel.locator("#printReceipt").inner_text().strip()
            check(prt == trans[lang]["btnPrint58"], "[%s] 출력 버튼 실제 번역 — '%s'" % (lang, prt))
            hnt = pagel.locator("#paperHint").inner_text().strip()
            check(hnt == trans[lang]["paperHint58"], "[%s] 하단 힌트 실제 번역" % lang)
            mixnote = pagel.evaluate("""(lang) => { const n = window.IVI18N.pick(lang,'note','mixGlutathioneThioctic') || {}; return { title:n.title||'', short:n.short||'' }; }""", lang)
            extra = [x for x in (mixnote["title"], mixnote["short"]) if x]
            check(not mix_hits(body) and not any(x in body for x in extra) and pagel.locator("#resultInner [data-mix]").count() == 0,
                  "[%s] v37 유지: 환자 화면 배합금기 0건" % lang)
            check(errsl == [], "[%s] 콘솔/페이지 에러 0건 (%s)" % (lang, errsl[:3]))
            ctxl.close()
    finally:
        httpd.shutdown()


# ---------------------------------------------------------------------------
# F. 동의서 완료 → 자동 저장 → 큰 출력 버튼 유지
# ---------------------------------------------------------------------------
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


def part_f_consent_done(browser):
    print("\n== F. 동의서 완료 → 자동 저장 → 큰 블루투스 출력 버튼 유지")
    SITE["offline"] = False
    SITE["files"] = blank_config(state_now())
    httpd, base = start_server()
    try:
        # F1. 미지원 — 큰 버튼이 58mm 이미지 저장(티니프린트)
        ctx, page, errs = new_ctx(browser, init=NO_BT_JS)
        page.goto(base + "/index.html?mode=iv", wait_until="load")
        run_flow_skin(page)
        page.locator("#resultInner .rec-card").first.click()
        page.wait_for_timeout(300)
        page.click("#openConsent")
        page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
        page.wait_for_timeout(300)
        fill_consent_form(page)
        page.click("#consentConfirm")
        page.wait_for_timeout(900)
        check(page.locator("#consentDone").is_visible(), "F1: 확인 → 완료 화면(#consentDone)")
        saved = page.evaluate("async () => await window.IVCONSENT_STORE.list()")
        check(len(saved) == 1, "F1: 동의서 자동 저장 1건")
        geo = page.evaluate("""() => { const b=document.querySelector('#consentBigPrint'); const r=b.getBoundingClientRect(); const cs=getComputedStyle(b);
          return { h:Math.round(r.height), w:Math.round(r.width), vw:window.innerWidth, fs:parseFloat(cs.fontSize), fw:parseInt(cs.fontWeight,10), txt:b.innerText, dis:b.disabled }; }""")
        check("58mm" in geo["txt"] and "티니프린트" in geo["txt"], "F1(미지원): 큰 버튼 = 58mm 이미지 저장 (티니프린트) — '%s'" % geo["txt"].replace("\n", " "))
        check(geo["h"] >= 78 and geo["w"] >= geo["vw"] * 0.9, "F1: 큰 버튼 풀폭·높이 %dpx(모바일 ≥84 목표) 너비 %d/%d" % (geo["h"], geo["w"], geo["vw"]))
        check(geo["fs"] >= 22 and geo["fw"] >= 700, "F1: 큰 버튼 글자 %.1fpx 굵기 %d" % (geo["fs"], geo["fw"]))
        check(geo["dis"] is False, "F1: 큰 버튼 눌러 저장 가능")
        dtext = page.locator("#consentModal").inner_text()
        check(not nemonic_hits(dtext), "F1: 동의서 완료 화면에 네모닉 0건")
        with page.expect_download() as dl:
            page.click("#consentBigPrint")
        check(re.fullmatch(r"iv-receipt-58mm-\d{6}\.png", dl.value.suggested_filename) is not None,
              "F1: 큰 버튼 클릭 → 58mm 이미지 저장 — %s" % dl.value.suggested_filename)
        page.screenshot(path=str(OUT / "f1-consent-done-unsupported.png"))
        check(errs == [], "F1: 콘솔/페이지 에러 0건 (%s)" % errs[:3])
        ctx.close()

        # F2. 지원 — 큰 '블루투스 출력' 버튼 → X6 출력
        ctx2, page2, errs2 = new_ctx(browser, init=BT_CANCEL_JS)
        page2.goto(base + "/index.html?mode=iv", wait_until="load")
        run_flow_skin(page2)
        page2.locator("#resultInner .rec-card").first.click()
        page2.wait_for_timeout(300)
        page2.click("#openConsent")
        page2.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
        page2.wait_for_timeout(300)
        fill_consent_form(page2)
        page2.click("#consentConfirm")
        page2.wait_for_timeout(900)
        check(page2.locator("#consentDone").is_visible(), "F2: 확인 → 완료 화면")
        b2 = page2.locator("#consentBigPrint")
        t2 = b2.inner_text().replace("\n", " ")
        check("블루투스 출력" in t2 and b2.get_attribute("data-x6-print") == "plan",
              "F2: 큰 버튼 '🖨️ 블루투스 출력' · data-x6-print=plan — '%s'" % t2)
        g2 = page2.evaluate("""() => { const b=document.querySelector('#consentBigPrint'); const r=b.getBoundingClientRect(); const cs=getComputedStyle(b);
          return { h:Math.round(r.height), w:Math.round(r.width), vw:window.innerWidth, fs:parseFloat(cs.fontSize), fw:parseInt(cs.fontWeight,10) }; }""")
        check(g2["h"] >= 78 and g2["w"] >= g2["vw"] * 0.9 and g2["fs"] >= 22 and g2["fw"] >= 700,
              "F2: 큰 버튼 풀폭 %d×%dpx · 글자 %.1fpx 굵기 %d" % (g2["w"], g2["h"], g2["fs"], g2["fw"]))
        b2.click()
        page2.wait_for_timeout(700)
        rd = page2.evaluate("() => window.__rdCalls || 0")
        check(rd == 1, "F2: 큰 버튼 클릭 → navigator.bluetooth.requestDevice 호출 1회 (X6 출력)")
        page2.screenshot(path=str(OUT / "f2-consent-done-supported.png"))
        check(errs2 == [], "F2: 콘솔/페이지 에러 0건 (%s)" % errs2[:3])
        ctx2.close()
    finally:
        httpd.shutdown()


# ---------------------------------------------------------------------------
# G. admin.html — 58mm 고정 표시 · #cfgMixHint 새 문구 · 저장 paper '58'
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
    print("\n== G. admin.html — 58mm 고정 표시 · #cfgMixHint 새 문구 · 저장 paper '58'")
    httpd, adm_base = start_server()
    SITE_BACKUP = SITE["files"]
    try:
        files = state_now()
        files["config.js"] = b"window.IVC_CONFIG = { syncUrl: 'https://script.google.com/macros/s/MOCK/exec' };\n"
        SITE["files"] = files
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        mock = MockApi()
        ctx.route("**/script.google.com/**", mock.handle)
        page = ctx.new_page()
        errs = []
        page.on("console", lambda m: errs.append("CONSOLE " + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)))
        page.on("dialog", lambda d: d.accept())
        page.goto(adm_base + "/admin.html", wait_until="load")
        page.wait_for_selector("#loginView:not([hidden])", timeout=15000)
        page.fill("#loginId", "soomedicare")
        page.fill("#loginPassword", "owner-pw")
        page.click("#loginBtn")
        page.wait_for_selector("#editorView:not([hidden])", timeout=15000)
        page.wait_for_timeout(600)
        pf = page.locator("#cfgPaperField")
        pft = pf.inner_text() if pf.count() else ""
        check(pf.count() == 1 and "58mm 고정" in pft and "접수표 용지 폭" in pft, "admin: 접수표 용지 폭 '58mm 고정' 표시")
        check(page.locator("#cfgPaper").count() == 0, "admin: 80mm/58mm 선택 드롭다운(#cfgPaper) 없음")
        check("80mm" not in pft, "admin: 용지 설정에 80mm 선택지 없음")
        hint = page.locator("#cfgMixHint")
        ht = hint.inner_text() if hint.count() else ""
        check(hint.count() == 1 and "환자 화면에는 숨기고 관리자 모드·의료진 접수표에만 표시됩니다." in ht,
              "admin: #cfgMixHint 새 문구 — '…%s'" % ht[-48:])
        check("환자 결과·접수표에" not in ht and "배합금기" in ht and "글루타치온" in ht, "admin: #cfgMixHint 옛 문구 제거 · 규칙 설명 유지")
        # 저장 → 설정 JSON paper '58' (옛 ivc.paper='80' 이 있어도)
        page.evaluate("() => localStorage.setItem('ivc.paper', '80')")
        page.click("#cfgSaveLocal")
        page.wait_for_timeout(500)
        saved = page.evaluate("""() => { const d = JSON.parse(localStorage.getItem('ivc.data') || '{}');
          return { paper: d.paper, lspaper: localStorage.getItem('ivc.paper') }; }""")
        check(saved.get("paper") == "58" and saved.get("lspaper") == "58",
              "admin: 이 기기에 저장 → 설정 JSON paper '58' · localStorage ivc.paper '58' (%s)" % saved)
        pf.scroll_into_view_if_needed()
        page.wait_for_timeout(200)
        pf.screenshot(path=str(OUT / "g-admin-paper-fixed.png"))
        check(errs == [], "admin: 콘솔/페이지 에러 0건 (%s)" % errs[:3])
        ctx.close()
    finally:
        SITE["files"] = SITE_BACKUP
        httpd.shutdown()


def main():
    only = set(x.strip().upper() for x in os.environ.get("V38_PARTS", "").split(",") if x.strip())

    def want(k):
        return (not only) or (k in only)

    if want("A"):
        part_a_static()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        if want("B"):
            part_b_upgrade(browser)
        if want("M"):
            part_m_mobile(browser)
        if want("E"):
            part_e_i18n(browser)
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
