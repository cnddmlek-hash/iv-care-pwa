"""v40 검증 — 환자 화면 출력 버튼 단일화(🖨️ 접수표 출력 1개 · X6 블루투스 직출력 전용)
   · 하단 X6 상태/진하기/안내 박스 제거(진하기 보통 고정) · 아이패드/티니프린트/58mm 이미지 저장 제거
   · admin.html 키오스크 가이드에서 아이패드 절 제거(안드로이드 앱 고정만) · v39/v38/v37 회귀 없음

A. 정적 점검 — sw.js `iv-care-v40` · ASSETS/스크립트 `?v=40` · 무변경 파일(v39 대비)
   + v40: 결과 화면 출력 버튼 1개(#resultPrint · data-x6-print="plan") · 패키지/문진도 1개씩 ·
     #printReceipt/#saveThermal58/#paperHint/x6PanelHtml 호출 0 · 진하기 normal 고정 ·
     아이패드·티니프린트·Tiny Print·사용법 유도·58mm 이미지 저장 0건(index/admin/care/sw/i18n) ·
     admin #kioskGuide 안드로이드만 · v39 키오스크 잠금 코드 유지
B. 업그레이드 시뮬레이션 — 옛 상태(v39 SW·iv-care-v39) → v40 배포 후 reload → ?v=40 세트 ·
   iv-care-v40 만 남음 · 캐시된 index/admin/i18n 이 v40 · 결과 화면 단일 출력 버튼 · 오프라인 폴백
K. 모바일 390×844 환자 화면 — kiosk39 · 뒤로가기 가드 · 우클릭 예외([data-x6=log] 포함) ·
   결과 화면 출력 버튼 정확히 1개 · 진하기/상태박스/안내문 0건 · Web Bluetooth 지원 환경 클릭 → X6 직출력 호출
   · 실패 시에만 인라인 안내 · 패키지 화면도 출력 1개 · 동의서 자동 저장 + 큰 단일 출력 버튼 → X6 호출
   · 산출물 downloads/iv_v40_clean_result_mobile.png, downloads/iv_v40_consent_done_mobile.png
U. Web Bluetooth 미지원 환경(아이패드 등) — 같은 단일 버튼 클릭 시 다운로드 0 · "안드로이드 Chrome에서 열어 주세요"
   짧은 안내만(인라인+토스트) · 동의서 완료 큰 버튼도 동일 · 티니프린트/58mm 이미지 저장 폴백 0건
T. 태블릿 800×1280 — v39 회귀: ⛶ 전체화면 토글 · 병원명/로고 5탭 숨은 관리자 진입(4탭/느린 5탭 무시)
E. 4개 국어 — fsEnter/fsExit/x6PrintReceipt/x6UnsupportedTip/csDone* 실제 번역 · 금지 문구 0 · raw 키 0
G. admin.html — #kioskGuide 안드로이드 절만(아이패드 절 0) · v38 회귀(58mm 고정 · #cfgMixHint) · 콘솔 에러 0

usage: LD_LIBRARY_PATH=/workspace/.libdeps/root/usr/lib/x86_64-linux-gnu \\
       python3 tools/verify-v40.py [out_dir]
       전체 실행은 약 2~3분. 셸 제한(300초)이 있으면 V40_PARTS=A / B / K / U / T / E / G 로 나눠 실행한다.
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
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path("/workspace/work/v40/verify")
OUT.mkdir(parents=True, exist_ok=True)
DOWN = pathlib.Path("/workspace/downloads")
DOWN.mkdir(parents=True, exist_ok=True)

V39_REF = "2eda259"   # 옛 상태(직전 v39 마지막 커밋) 기준
VER = "40"

NEMONIC_RE = re.compile(r"네모닉|Nemonic|ネモニック", re.I)
RAW_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?:x6[A-Z][A-Za-z0-9_]*|btnPrint58|btnThermal58|btnThermal58Short|paperLabel|paper80|paper58|"
    r"paperHint58|paper58Tip|btnThermal58Tip|btnNemo|toastNemoSaved|paperAria|toastPaper|ckPrint58|fsEnter|fsExit|"
    r"x6PrintReceipt)(?![A-Za-z0-9_])")
HANGUL_RE = re.compile(r"[\uAC00-\uD7A3]")
MIX_WORDS = ["배합금기", "혼합 금지", "별도 라인", "섞지 않고"]
FORBIDDEN = ["티니프린트", "Tiny Print", "TinyPrint", "아이패드", "iPad", "사용법 유도", "58mm 이미지 저장",
             "58mm 이미지로 저장", "이미지 저장"]
RESULT_FORBIDDEN = FORBIDDEN + ["진하기", "진하게", "연하게", "X6 미연결", "연결 해제", "프린터 미연결"]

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
    """직전 배포 상태: v39 HTML/sw/JS 한 세트(서비스워커 v39 캐시)."""
    return state_from_ref(V39_REF)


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
try { localStorage.setItem('ivc.x6.density', 'dark'); } catch (e) {}
"""
NO_FS_JS = """
try { Object.defineProperty(Element.prototype, 'requestFullscreen', { configurable: true, value: undefined }); } catch (e) {}
try { Object.defineProperty(Element.prototype, 'webkitRequestFullscreen', { configurable: true, value: undefined }); } catch (e) {}
try { Object.defineProperty(document.documentElement, 'requestFullscreen', { configurable: true, value: undefined }); } catch (e) {}
try { Object.defineProperty(document.documentElement, 'webkitRequestFullscreen', { configurable: true, value: undefined }); } catch (e) {}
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


def forbidden_hits(text):
    return [w for w in FORBIDDEN if w in text]


def forbidden_hits_result(text):
    return [w for w in RESULT_FORBIDDEN if w in text]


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


def png_size(path):
    data = pathlib.Path(path).read_bytes()[:32]
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return None, None
    w, h = struct.unpack(">II", data[16:24])
    return w, h


def cm_probe(page, selector):
    """selector 요소에 contextmenu 이벤트를 보내 defaultPrevented 여부 반환(True = 기본 메뉴 허용)."""
    return page.evaluate("""(sel) => {
      const el = document.querySelector(sel);
      if (!el) return null;
      const e = new MouseEvent('contextmenu', { bubbles: true, cancelable: true });
      const notPrevented = el.dispatchEvent(e);
      return { notPrevented: notPrevented, prevented: e.defaultPrevented };
    }""", selector)


def patient_link_audit(page):
    return page.evaluate("""() => {
      const anchors = Array.from(document.querySelectorAll('a[href]')).map(a => (a.getAttribute('href') || '') + ' | ' + (a.innerText || '').trim().slice(0, 24));
      const blank = document.querySelectorAll('[target="_blank"]').length;
      const nav = Array.from(document.querySelectorAll('a[href], area[href], iframe[src], form[action], [href^="http"]'));
      const ext = nav.map(e => e.getAttribute('href') || e.getAttribute('src') || e.getAttribute('action') || '')
        .filter(u => /^https?:/i.test(u || ''))
        .filter(u => { try { return new URL(u, location.href).origin !== location.origin; } catch (e) { return true; } });
      const adminish = Array.from(document.querySelectorAll('a[href*="admin"], [data-href*="admin"], [onclick*="admin.html"]')).length;
      const txt = document.body.innerText || '';
      return { anchors: anchors, blank: blank, ext: ext, adminish: adminish,
               adminWord: txt.indexOf('관리자') >= 0 };
    }""")


def print_buttons_in(page, scope):
    return page.evaluate("""(scope) => {
      const root = document.querySelector(scope);
      if (!root) return [];
      return Array.from(root.querySelectorAll('button')).filter(b => {
        const idc = (b.id || '') + ' ' + (b.className || '') + ' ' + (b.getAttribute('data-x6-print') || '');
        const t = (b.innerText || '').trim();
        return b.hasAttribute('data-x6-print') || /print|thermal|58mm|x6|프린트|출력|저장/i.test(idc + ' ' + t);
      }).map(b => ({ id: b.id || '', x6: b.getAttribute('data-x6-print'), txt: (b.innerText || '').replace(/\\s+/g, ' ').trim(), dis: b.disabled }));
    }""", scope)


# ---------------------------------------------------------------------------
# A. 정적 점검
# ---------------------------------------------------------------------------
def part_a_static():
    print("\n== A. 정적 점검 — sw v40 · ?v=40 · 단일 출력 버튼 · 금지 문구 0 · 키오스크 잠금 유지")
    sw = (SRC_ROOT / "sw.js").read_text(encoding="utf-8")
    check("var CACHE = 'iv-care-v40';" in sw, "sw.js: CACHE = iv-care-v40")
    check(all(("iv-care-v%d" % v) not in sw for v in range(13, 40)), "sw.js: 옛 캐시 이름(iv-care-v13~v39) 문자열 없음")
    check("offline-first app shell, v40" in sw, "sw.js: 헤더 주석 v40")
    m = re.search(r"var ASSETS = \[(.*?)\];", sw, re.S)
    assets = m.group(1) if m else ""
    asset_list = re.findall(r"'([^']+)'", assets)
    js_assets = [a for a in asset_list if a.endswith(".js") or ".js?" in a]
    check(len(js_assets) == 8 and all(a == "./%s.js?v=40" % a[2:-8] for a in js_assets),
          "sw.js ASSETS: JS 8종 모두 ?v=40 URL — %s" % js_assets)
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
        check(srcs == [w + "?v=40" for w in want], "%s: 로컬 스크립트 %d종 모두 ?v=40 — %s" % (name, len(want), srcs))
        check("updateViaCache:'none'" in html or "updateViaCache: 'none'" in html, "%s: sw 등록 updateViaCache none" % name)
        for w in want:
            check((w + "?v=40") in asset_list, "%s 의 %s?v=40 가 sw.js ASSETS 에 있음" % (name, w))

    # 무변경 파일 — v39 대비
    for name in ("config.js", "Code.gs", "server-v25/ClinicServerV25.gs", "core.js", "photos.js",
                 "qrcode-mini.js", "consent-doc.js", "consent-store.js", "x6-ble.js", "manifest.json",
                 "icon.svg", "icon-192.png", "icon-512.png", "icon-maskable-512.png", "icon-180.png"):
        try:
            if name.endswith(".png"):
                same = git_show_bytes(V39_REF, name) == (SRC_ROOT / name).read_bytes()
            else:
                same = git_show(V39_REF, name) == (SRC_ROOT / name).read_text(encoding="utf-8")
            check(same, "%s: v39 대비 내용 무변경" % name)
        except Exception as e:  # noqa: BLE001
            print("SKIP %s 비교 불가: %s" % (name, e))

    # care.html 은 ?v=40 승격뿐
    care_head = git_show(V39_REF, "care.html")
    care_now = (SRC_ROOT / "care.html").read_text(encoding="utf-8").replace("?v=40", "?v=39")
    check(care_head == care_now, "care.html: v39 대비 변경은 ?v=40 승격뿐")

    # ---- index.html — v39 키오스크 잠금 유지 ----
    idx = (SRC_ROOT / "index.html").read_text(encoding="utf-8")
    check("html,body{overscroll-behavior-y:contain;overscroll-behavior-x:contain}" in idx,
          "index.html: overscroll-behavior-y/x: contain 유지")
    check("html.kiosk39 body{-webkit-user-select:none;user-select:none}" in idx,
          "index.html: kiosk39 본문 텍스트 선택·롱프레스 콜아웃 최소화 유지")
    check('html.kiosk39 input,html.kiosk39 textarea,html.kiosk39 select,html.kiosk39 #sigPad,html.kiosk39 .sigpad,html.kiosk39 [data-x6="log"]' in idx,
          "index.html: 입력·서명 캔버스·진단 로그 선택 예외 유지")
    check("function initKiosk39()" in idx and "initKiosk39();" in idx, "index.html: initKiosk39 정의·호출")
    check("root.classList.add('kiosk39')" in idx, "index.html: html.kiosk39 클래스 적용")
    check("var KIOSK39 = { ADMIN_TAPS: 5, TAP_WINDOW_MS: 2000, GUARD: 39 };" in idx,
          "index.html: KIOSK39 = 5번 연속 탭 · 2초(2000ms) 창 · history 가드 표식 39")
    check("function kioskAdminUrl39()" in idx and "'admin.html'" in idx and "admin.html?clinic=" in idx,
          "index.html: 숨은 관리자 진입 대상 admin.html + ?clinic=<현재 병원>")
    check("brand.addEventListener('click', kioskAdminTaps39(brand))" in idx and 'data-kiosk-admin="1"' in idx,
          "index.html: 상단 병원명/로고(.brand) 가 5탭 숨은 진입 트리거")
    check("function kioskCtxAllow39(t)" in idx and
          "t.closest('input, textarea, select, [contenteditable=\"true\"], .sigpad, #sigPad, [data-x6=\"log\"], .ctx-allow')" in idx,
          "index.html: contextmenu 예외 = input·textarea·select·contenteditable·서명(.sigpad/#sigPad)·진단 로그([data-x6=\"log\"])")
    check("document.addEventListener('contextmenu', function (e){" in idx and "e.preventDefault();" in idx,
          "index.html: contextmenu 캡처 차단 유지")
    check("function armBackGuard39()" in idx and "history.pushState({ ivcKiosk: KIOSK39.GUARD }, '', location.href)" in idx and
          "window.addEventListener('popstate', function (){ armBackGuard39(); });" in idx,
          "index.html: history 가드(pushState + popstate 재장전) 유지")
    check('id="btnFullscreen"' in idx and 'ghost-btn--fs' in idx, "index.html: 전체화면 보조 토글 #btnFullscreen(작은 ⛶)")
    check("root.requestFullscreen || root.webkitRequestFullscreen" in idx and "document.exitFullscreen || document.webkitExitFullscreen" in idx,
          "index.html: requestFullscreen / exitFullscreen(webkit 포함) 사용")
    check("fsBtn.hidden = !supported;" in idx, "index.html: 전체화면 미지원 브라우저는 버튼 숨김")
    check(re.search(r"<a\b[^>]*admin\.html", idx) is None, "index.html: <a href=admin.html> 직접 링크 0건")
    check(re.search(r"<a\b[^>]*href=\"https?:", idx) is None, "index.html: <a href=http(s)://…> 바깥 링크 0건")
    check('target="_blank"' not in idx, "index.html: target=\"_blank\" 0건")
    check(idx.count("admin.html") == 4 and "var base = 'admin.html';" in idx,
          "index.html: 'admin.html' 문자열은 숨은 진입 코드·주석 4곳뿐")

    # ---- index.html — v40 단일 출력 버튼/패널 제거 ----
    check('id="resultPrint" data-x6-print="plan"' in idx, "index.html: 결과 화면 단일 출력 버튼 #resultPrint (data-x6-print=plan)")
    check('id="pkgPrint" type="button" data-x6-print="package"' in idx, "index.html: 패키지 바 단일 출력 버튼 #pkgPrint (data-x6-print=package)")
    check('id="checkResultPrint" data-x6-print="check"' in idx, "index.html: 문진 결과 단일 출력 버튼 #checkResultPrint (data-x6-print=check)")
    check("x6ButtonHtml('" not in idx and idx.count("x6PanelHtml") == 1 and idx.count("x6ButtonHtml") == 1,
          "index.html: x6ButtonHtml·x6PanelHtml 호출 0건(정의만 남음 — 구 버튼/하단 상태 패널 렌더 없음)")
    for gone in ['id="printReceipt"', 'id="saveThermal58"', 'id="paperHint"', 'class="paper-hint"',
                 'id="pkgReceipt"', 'id="pkgThermal58"', 'id="checkThermal58"', 'id="x6PkgHost"']:
        check(gone not in idx, "index.html: 삭제된 요소 %s 없음" % gone)
    check("T('btnPrint58')" not in idx and "T('btnThermal58')" not in idx and "T('btnThermal58Tip')" not in idx and
          "T('btnThermal58Short')" not in idx and "T('paperHint58')" not in idx and "T('ckPrint58')" not in idx and
          "T('pkgActReceipt58')" not in idx and "T('csDoneAlt58')" not in idx and "T('csDoneHint58')" not in idx,
          "index.html: 58mm 이미지 저장/티니프린트 폴백 i18n 키 참조 0건")
    check("saveThermal58('" not in idx and "saveThermal58(\"plan\")" not in idx, "index.html: saveThermal58 호출 0건(58mm PNG 저장 경로 비활성)")
    check("X6BLE.setDensity('normal')" in idx and idx.count("X6BLE.setDensity('normal')") >= 2,
          "index.html: X6 진하기 보통(normal) 고정 — 부팅 + 출력 직전 강제")
    check("[data-x6-density]" in idx and "data-x6=\"density\"" not in idx,
          "index.html: 진하기 선택기 버튼 렌더 없음(잔여 선택기 조회 코드만)")
    check("btn.setAttribute('data-x6-print', consentPrintKind())" in idx and "data-consent-58', '1'" not in idx,
          "index.html: 동의서 완료 큰 버튼은 항상 X6 직출력(data-consent-58 폴백 없음)")
    check("btn.setAttribute('data-x6-print', consentPrintKind())" in idx and "removeAttribute('data-consent-58')" in idx,
          "index.html: 동의서 완료 버튼 data-consent-58 제거 유지")
    check("x6ClearErr()" in idx and "x6ShowErr(" in idx and 'id="resultPrintErr"' in idx and 'id="consentPrintErr"' in idx,
          "index.html: 오류일 때만 보이는 인라인 안내 요소(resultPrintErr·consentPrintErr)")
    check("'x6PrintReceipt'" in idx and "data-x6-print-txt" in idx and "x6-idle" in idx,
          "index.html: 단일 버튼 라벨 x6PrintReceipt · 연결 중…/출력 중… 라벨 교체")
    for name in ("index.html", "admin.html", "care.html", "sw.js", "i18n.js"):
        txt = (SRC_ROOT / name).read_text(encoding="utf-8")
        hit = [w for w in FORBIDDEN if w in txt]
        check(hit == [], "%s: 티니프린트/아이패드/58mm 이미지 저장/사용법 유도 문구 0건 %s" % (name, hit))

    # ---- admin.html — 직원용 키오스크 가이드(안드로이드만) ----
    adm = (SRC_ROOT / "admin.html").read_text(encoding="utf-8")
    check('id="kioskGuide"' in adm, "admin.html: #kioskGuide 키오스크 잠금 가이드 카드 유지")
    check('id="kioskAndroid"' in adm, "admin.html: #kioskAndroid 안드로이드 절 유지")
    check('id="kioskIpad"' not in adm and "아이패드" not in adm and "iPad" not in adm and "사용법 유도" not in adm and "손쉬운 사용" not in adm,
          "admin.html: 아이패드 절·사용법 유도·손쉬운 사용 안내 0건")
    for term in ["앱 고정", "보안 및 개인정보 보호", "기타 보안 설정", "최근 앱", "이 앱 고정", "PIN"]:
        check(term in adm, "admin.html 키오스크 가이드(안드로이드): '%s' 포함" % term)
    for term in ["2초 안에 5번 연속 탭", "병원명·로고", "전체 화면", "홈 화면에 추가", "뒤로 가기"]:
        check(term in adm, "admin.html 키오스크 가이드: '%s' 문구" % term)
    pos_arch = adm.find('id="archiveSection"')
    pos_guide = adm.find('id="kioskGuide"')
    pos_sec_end = adm.find("</section>", pos_arch)
    check(pos_arch > 0 and pos_arch < pos_guide < pos_sec_end, "admin.html: #kioskGuide 는 #archiveSection 뒤·#editorView 안(로그인 후 직원만)")
    check('id="cfgPaperFixed"' in adm and "58mm 고정" in adm and 'id="cfgPaper"' not in adm, "admin.html: v38 유지 — 접수표 용지 '58mm 고정' 고정 표시")
    check('id="cfgMixHint"' in adm and "환자 화면에는 숨기고 관리자 모드·의료진 접수표에만 표시됩니다." in adm, "admin.html: v38 유지 — #cfgMixHint 문구")

    # ---- i18n ----
    i18n = (SRC_ROOT / "i18n.js").read_text(encoding="utf-8")
    check(i18n.count("fsEnter:") == 4 and i18n.count("fsExit:") == 4,
          "i18n.js: fsEnter·fsExit 4개 국어(ko/en/ja/zh) 모두 존재")
    check(i18n.count("x6PrintReceipt:") == 4, "i18n.js: x6PrintReceipt 4개 국어 모두 존재")
    check(i18n.count("x6UnsupportedTip:") == 4, "i18n.js: x6UnsupportedTip 4개 국어 모두 존재")
    check("안드로이드 Chrome에서 열어 주세요" in i18n, "i18n.js: 미지원 안내 '안드로이드 Chrome에서 열어 주세요' 포함")

    # ---- manifest ----
    man = json.loads((SRC_ROOT / "manifest.json").read_text(encoding="utf-8"))
    check(man.get("display") == "standalone", "manifest.json: display = standalone 유지")
    check("fullscreen" in (man.get("display_override") or []) and man.get("start_url") == "./" and man.get("scope") == "./",
          "manifest.json: display_override fullscreen · start_url/scope ./ 유지")


# ---------------------------------------------------------------------------
# B. 업그레이드 시뮬레이션 v39 → v40
# ---------------------------------------------------------------------------
def part_b_upgrade(browser):
    print("\n== B. 업그레이드 시뮬레이션 — 옛 상태(v39 SW·iv-care-v39 캐시) → v40")
    SITE["offline"] = False
    SITE["files"] = blank_config(old_state())
    httpd, base = start_server()
    try:
        ctx, page, errs = new_ctx(browser, init=BT_CANCEL_JS)
        page.goto(base + "/index.html?mode=iv", wait_until="load")
        page.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=30000)
        page.wait_for_function("async () => (await caches.keys()).indexOf('iv-care-v39') >= 0", timeout=30000)
        snap = sw_snapshot(page)
        check(snap.get("keys") == ["iv-care-v39"], "옛 상태: 서비스워커 v39 캐시만 존재 %s" % snap)
        old_srcs = script_srcs(page)
        check(len(old_srcs) == 8 and all(s.endswith("?v=39") for s in old_srcs), "옛 상태 스크립트 ?v=39 8종")

        # v40 배포 → reload
        SITE["files"] = blank_config(state_now())
        REQUEST_LOG.clear()
        page.reload(wait_until="load")
        wait_chips(page)
        srcs = script_srcs(page)
        check(len(srcs) == 8 and all(s.endswith("?v=40") for s in srcs),
              "v40 배포 후 reload: index.html 이 ?v=40 스크립트 8종 로드 — %s" % srcs)
        req_js = sorted(set(u for (_, u) in REQUEST_LOG
                             if u.split("?")[0].endswith(".js") and not u.split("?")[0].endswith("/sw.js")))
        check(all("?v=40" in u for u in req_js) and len(req_js) >= 8,
              "v40 배포 후 reload: 실제 요청한 JS 모두 ?v=40 (%d개)" % len(req_js))
        snap = wait_sw_active(page, "iv-care-v40")
        check(snap.get("keys") == ["iv-care-v40"], "새 서비스워커 활성: 캐시는 iv-care-v40 만 남고 iv-care-v39 삭제 — %s" % snap)

        ents = cache_entries(page, "iv-care-v40")
        want_ents = ["/core.js?v=40", "/i18n.js?v=40", "/x6-ble.js?v=40", "/config.js?v=40", "/photos.js?v=40",
                     "/qrcode-mini.js?v=40", "/consent-doc.js?v=40", "/consent-store.js?v=40", "/index.html"]
        check(all(w in ents for w in want_ents), "iv-care-v40 캐시: ?v=40 JS 8종 + html 프리캐시 — %s" % sorted(ents))
        check(not any(e.endswith(".js") for e in ents), "iv-care-v40 캐시에 버전 없는 .js 항목 없음")
        for hn in ("./index.html", "./admin.html", "./care.html"):
            ht = cache_text(page, "iv-care-v40", hn) or ""
            check("?v=40" in ht, "iv-care-v40 캐시의 %s 가 새 버전(?v=40 스크립트)" % hn)
        hi = cache_text(page, "iv-care-v40", "./index.html") or ""
        check('id="resultPrint"' in hi and 'id="saveThermal58"' not in hi and "function initKiosk39()" in hi,
              "iv-care-v40 캐시 index.html 에 v40 단일 출력 버튼 + v39 키오스크 코드")
        ci = cache_text(page, "iv-care-v40", "./i18n.js?v=40") or ""
        check("x6PrintReceipt:" in ci and "fsEnter:" in ci, "iv-care-v40 캐시 i18n.js 가 v40 내용(x6PrintReceipt · fsEnter)")
        check("x6PrintReceipt" in ci and "티니프린트" not in ci and "Tiny Print" not in ci and "iPad" not in ci,
              "iv-care-v40 캐시 i18n.js 에 티니프린트/Tiny Print/iPad 없음")
        ca = cache_text(page, "iv-care-v40", "./admin.html") or ""
        check("kioskGuide" in ca and "kioskAndroid" in ca and "kioskIpad" not in ca,
              "iv-care-v40 캐시 admin.html: #kioskGuide·#kioskAndroid 만(아이패드 절 없음)")
        check(cache_text(page, "iv-care-v40", "./x6-ble.js?v=40") is not None, "iv-care-v40 캐시에 x6-ble.js?v=40 적재")

        # 전환 후 — 키오스크 잠금 + 결과 화면 단일 출력 버튼
        check(page.evaluate("() => document.documentElement.classList.contains('kiosk39')") is True,
              "전환 후: html.kiosk39 클래스")
        st = page.evaluate("""() => ({ osY: getComputedStyle(document.body).overscrollBehaviorY,
          state: history.state })""")
        check(st.get("osY") == "contain", "전환 후: overscroll-behavior-y contain (%s)" % st.get("osY"))
        check(isinstance(st.get("state"), dict) and st["state"].get("ivcKiosk") == 39,
              "전환 후: history 가드 상태 {ivcKiosk:39} — %s" % st.get("state"))
        page.evaluate("history.back()")
        page.wait_for_timeout(500)
        check("/index.html" in page.url and page.locator("#chips .chip").count() > 0 and
              page.evaluate("() => history.state && history.state.ivcKiosk === 39"),
              "전환 후: 뒤로가기 눌러도 같은 환자 화면 유지 · 가드 재장전 (%s)" % page.url)
        check(cm_probe(page, "body").get("notPrevented") is False, "전환 후: 일반 영역 contextmenu 차단")
        run_flow_skin(page)
        check(raw_hits(page) == [], "전환 후 결과 화면 raw i18n 키 0건 (%s)" % raw_hits(page)[:6])
        check(not nemonic_hits(page.locator("body").inner_text()) and page.locator("#saveNemonic").count() == 0,
              "전환 후: 네모닉 버튼/문구 0건")
        pbs = print_buttons_in(page, "#resultInner")
        check(len(pbs) == 1 and pbs[0]["id"] == "resultPrint" and pbs[0]["x6"] == "plan",
              "전환 후: 결과 화면 출력 버튼 정확히 1개 (#resultPrint) — %s" % pbs)
        check(page.locator("#saveThermal58").count() == 0 and page.locator("#printReceipt").count() == 0,
              "전환 후: 58mm 이미지 저장·접수표 출력(58mm) 버튼 0건")
        check(forbidden_hits(page.locator("#resultInner").inner_text()) == [],
              "전환 후: 결과 화면 티니프린트/아이패드/58mm 이미지 저장 0건")
        check(errs == [], "B 전환 후 콘솔/페이지 에러 0건 (%s)" % errs[:3])

        # 오프라인 폴백 — 캐시된 v40 세트로 부팅 · 키오스크 잠금 유지
        print("-- 오프라인 폴백")
        SITE["offline"] = True
        page.reload(wait_until="load")
        wait_chips(page)
        srcs_off = script_srcs(page)
        check(len(srcs_off) == 8 and all(s.endswith("?v=40") for s in srcs_off),
              "오프라인 reload: 캐시된 index.html 로 부팅 · ?v=40 스크립트 8종")
        check(page.evaluate("() => document.documentElement.classList.contains('kiosk39')") is True,
              "오프라인: html.kiosk39 클래스")
        check(page.evaluate("() => history.state && history.state.ivcKiosk === 39") is True, "오프라인: history 가드 armed")
        check(cm_probe(page, "body").get("notPrevented") is False, "오프라인: contextmenu 차단")
        page.evaluate("history.back()")
        page.wait_for_timeout(500)
        check("/index.html" in page.url and page.locator("#chips .chip").count() > 0,
              "오프라인: 뒤로가기 후에도 환자 화면 유지")
        off_fetch = page.evaluate("""async () => {
          const r = await fetch('./i18n.js?v=40');
          const t = await r.text();
          return { status: r.status, hasKey: t.indexOf('x6PrintReceipt:') >= 0 && t.indexOf('fsEnter:') >= 0 };
        }""")
        check(off_fetch.get("status") == 200 and off_fetch.get("hasKey"),
              "오프라인: fetch('./i18n.js?v=40') 캐시 폴백 200 · v40 내용 %s" % off_fetch)
        SITE["offline"] = False
        check(errs == [], "B 전체 콘솔/페이지 에러 0건 (%s)" % errs[:3])
        ctx.close()
    finally:
        httpd.shutdown()
        SITE["offline"] = False


# ---------------------------------------------------------------------------
# K. 모바일 390×844 — X6 지원 환경
# ---------------------------------------------------------------------------
def part_k_mobile(browser):
    print("\n== K. 모바일 390×844 — 단일 출력 버튼 · X6 직출력(지원) · 동의서 완료 큰 버튼 · v39/v38/v37 회귀")
    SITE["offline"] = False
    SITE["files"] = blank_config(state_now())
    httpd, base = start_server()
    try:
        ctx, page, errs = new_ctx(browser, init=BT_CANCEL_JS)
        downloads = []
        page.on("download", lambda d: downloads.append(d))
        page.goto(base + "/index.html?mode=iv", wait_until="load")
        wait_chips(page)

        st = page.evaluate("""() => ({
          kiosk: document.documentElement.classList.contains('kiosk39'),
          osY: getComputedStyle(document.body).overscrollBehaviorY,
          osYh: getComputedStyle(document.documentElement).overscrollBehaviorY,
          osX: getComputedStyle(document.body).overscrollBehaviorX,
          userSel: getComputedStyle(document.body).userSelect,
          inpSel: getComputedStyle(document.getElementById('inp')).userSelect,
          vw: window.innerWidth, sw: document.documentElement.scrollWidth,
          fsDisp: getComputedStyle(document.getElementById('btnFullscreen')).display,
          state: history.state,
          bt: !!(window.X6BLE && X6BLE.supported()),
          density: window.X6BLE.getState().density,
          lsDensity: localStorage.getItem('ivc.x6.density')
        })""")
        check(st["kiosk"] is True, "환자 화면: html.kiosk39 적용")
        check(st["osY"] == "contain" and st["osYh"] == "contain" and st["osX"] == "contain",
              "overscroll-behavior contain (body %s/%s · html %s) — 당겨서 새로고침 차단" % (st["osY"], st["osX"], st["osYh"]))
        check(st["userSel"] == "none" and st["inpSel"] != "none",
              "롱프레스 선택 최소화: 본문 user-select none(%s) · 입력창은 선택 가능(%s)" % (st["userSel"], st["inpSel"]))
        check(st["sw"] <= st["vw"] + 1, "가로 넘침 0 (%s ≤ %s)" % (st["sw"], st["vw"]))
        check(st["fsDisp"] == "none", "폰 폭 390: ⛶ 전체화면 버튼 숨김 (display %s)" % st["fsDisp"])
        check(isinstance(st["state"], dict) and st["state"].get("ivcKiosk") == 39, "history 가드 상태 {ivcKiosk:39} — %s" % st["state"])
        check(st["bt"] is True, "K 환경: Web Bluetooth 지원 모의(navigator.bluetooth)")
        check(st["density"] == "normal" and st["lsDensity"] == "normal",
              "v40: 부팅 시 진하기 보통(normal) 고정 — 미리 심은 dark 를 normal 로 (%s / %s)" % (st["density"], st["lsDensity"]))

        # 환자 화면에 보이는 관리자·바깥 링크 0건
        la = patient_link_audit(page)
        check(la["anchors"] == [], "환자 화면: <a href> 링크 0개 (%s)" % la["anchors"][:4])
        check(la["blank"] == 0 and la["ext"] == [] and la["adminish"] == 0,
              "환자 화면: target=_blank 0 · 바깥 http(s) 링크 0 · admin 링크 0")
        check(la["adminWord"] is False, "환자 화면 본문에 '관리자' 문구 0건")

        # contextmenu — 일반 영역 차단 / 입력·서명·진단 로그 허용
        check(cm_probe(page, "body")["notPrevented"] is False, "우클릭: 본문 빈 영역 → 기본 메뉴 차단")
        check(cm_probe(page, ".brand")["notPrevented"] is False, "우클릭: 병원명/로고(.brand) → 차단")
        check(cm_probe(page, "#thread")["notPrevented"] is False, "우클릭: 채팅 영역 → 차단")
        check(cm_probe(page, "#inp")["notPrevented"] is True, "우클릭 예외: #inp 입력창 → 허용(붙여넣기 메뉴)")
        check(cm_probe(page, "#consentName")["notPrevented"] is True, "우클릭 예외: #consentName 입력창 → 허용")
        check(cm_probe(page, "#sigPad")["notPrevented"] is True, "우클릭 예외: #sigPad 서명 캔버스 → 허용")
        check(cm_probe(page, ".sigpad")["notPrevented"] is True, "우클릭 예외: .sigpad 서명 영역 → 허용")
        # v39 예외 회귀 — [data-x6="log"] 요소가 있어도(진단 로그) 복사 메뉴 허용
        page.evaluate("""() => { const p = document.createElement('pre'); p.id = 'probe-x6-log'; p.setAttribute('data-x6', 'log'); p.textContent = 'log'; document.body.appendChild(p); }""")
        check(cm_probe(page, "#probe-x6-log")["notPrevented"] is True,
              "우클릭 예외(v39 회귀): [data-x6=\"log\"] 진단 로그 → 허용(복사)")
        page.evaluate("() => { const p = document.getElementById('probe-x6-log'); if (p) p.remove(); }")

        # 뒤로가기 가드 — launcher 에서 3번
        urls = []
        for _ in range(3):
            page.evaluate("history.back()")
            page.wait_for_timeout(450)
            urls.append(page.url)
        check(all("/index.html?mode=iv" in u for u in urls) and page.url == base + "/index.html?mode=iv",
              "뒤로가기 3회 → 같은 환자 화면 유지 (%s)" % urls)
        check(page.locator("#chips .chip").count() > 0 and page.evaluate("() => history.state && history.state.ivcKiosk === 39"),
              "뒤로가기 후: 상담 시작 칩 그대로 · history 가드 재장전")

        # 상담 진행 → 결과 화면
        run_flow_skin(page)
        res = page.locator("#resultInner")
        rtxt = res.inner_text()
        check(page.locator("#resultView").is_visible(), "상담 결과 화면 표시")
        page.evaluate("history.back()")
        page.wait_for_timeout(500)
        check(page.url == base + "/index.html?mode=iv" and page.locator("#resultView").is_visible() and
              page.locator("#resultInner .rec-card").count() == 3,
              "상담 결과 중 뒤로가기 → 결과 화면·추천 카드 3개 그대로 (앱 밖으로 안 나감)")

        check(raw_hits(page) == [], "결과 화면 raw i18n 키 0건 (%s)" % raw_hits(page)[:6])
        check(not nemonic_hits(page.locator("body").inner_text()) and page.locator("#saveNemonic").count() == 0 and
              page.locator("[id*=emonic]").count() == 0,
              "v38 유지: 네모닉 버튼/문구 0건")
        check(not mix_hits(rtxt) and res.locator("[data-mix]").count() == 0 and res.locator(".notes__k").count() == 0,
              "v37 유지: 환자 결과 화면 배합금기 0건")
        check(res.locator(".rec-card").count() == 3, "v34 유지: 추천 수액 3가지 카드")

        # v40 핵심 — 출력 버튼 정확히 1개
        pbs = print_buttons_in(page, "#resultInner")
        check(len(pbs) == 1 and pbs[0]["id"] == "resultPrint" and pbs[0]["x6"] == "plan",
              "v40: 결과 화면 출력 관련 버튼 정확히 1개 (#resultPrint) — %s" % pbs)
        rp = page.locator("#resultPrint")
        check(rp.count() == 1 and re.sub(r"\s+", " ", rp.inner_text()).strip() == "🖨️ 접수표 출력",
              "v40: 단일 출력 버튼 라벨 '🖨️ 접수표 출력' — '%s'" % re.sub(r"\s+", " ", rp.inner_text()).strip())
        check(page.locator("#resultInner #printReceipt, #resultInner #saveThermal58, #resultInner .btn--print").count() == 0,
              "v40: 접수표 출력(58mm)·58mm 이미지 저장 버튼 0건")
        check(rp.evaluate("el => { const r = el.getBoundingClientRect(); const cs = getComputedStyle(el); return { w: Math.round(r.width), h: Math.round(r.height), vw: window.innerWidth, fs: parseFloat(cs.fontSize) }; }")["w"] >= 300,
              "v40: 단일 출력 버튼 풀폭")
        # 하단 X6 상태/진하기/안내 박스 0건
        gone_sel = '.x6-panel, .x6-seg, .x6-log, .x6-note, [data-x6="panel"], [data-x6="status"], [data-x6="disc"], [data-x6="dev"], [data-x6-density], [data-x6="log"], .paper-hint, #paperHint, #x6PkgHost'
        check(page.locator(gone_sel).count() == 0, "v40: 환자 화면 X6 상태 패널·진하기 선택기·진단 로그·하단 안내문 0건")
        r_hits = forbidden_hits_result(rtxt)
        check(r_hits == [], "v40: 결과 화면 금지 문구 0건(진하기/진하게/연하게/X6 미연결/연결 해제/프린터 미연결/티니프린트/아이패드/58mm 이미지 저장) %s" % r_hits)
        check("58mm" not in rtxt, "v40: 결과 화면 '58mm' 문구 0건")
        check(page.locator("#resultInner #resultPrintErr").count() == 1 and page.locator("#resultPrintErr").is_hidden(),
              "v40: 오류 안내는 평소 숨김(대기 상태)")

        # 코스 선택 전 잠금 → 선택 후 활성
        check(rp.is_disabled() is True and rp.get_attribute("data-x6-locked") == "1", "코스 선택 전: 단일 출력 버튼 잠김(data-x6-locked=1)")
        res.locator(".rec-card").first.click()
        page.wait_for_timeout(400)
        rp = page.locator("#resultPrint")
        check(rp.is_disabled() is False and rp.get_attribute("data-x6-locked") is None, "코스 선택 후: 단일 출력 버튼 활성")

        # 산출물 — 390×844 환자 결과 화면
        rp.scroll_into_view_if_needed()
        page.wait_for_timeout(350)
        shot = DOWN / "iv_v40_clean_result_mobile.png"
        page.screenshot(path=str(shot))
        w, h = png_size(shot)
        check(shot.exists() and shot.stat().st_size > 20000 and w == 390 and h == 844,
              "산출물 downloads/iv_v40_clean_result_mobile.png 저장 (%sx%s · %d bytes)" % (w, h, shot.stat().st_size if shot.exists() else 0))

        # thermal58 spec → 384px 캔버스 (X6 전송용) 확인
        cvw = page.evaluate("() => { const s = window.__ivThermal58Spec.plan(); const c = s ? window.__ivThermal58Canvas(s) : null; return c ? c.width : 0; }")
        check(cvw == 384, "X6 전송용 접수표 캔버스 가로 384px (%s)" % cvw)

        # X6 지원 환경: 단일 버튼 클릭 → X6 직출력 호출(requestDevice) · 다운로드 0
        rp.click()
        page.wait_for_timeout(900)
        rd = page.evaluate("() => window.__rdCalls || 0")
        xs = page.evaluate("() => window.X6BLE.getState()")
        check(rd == 1, "X6 지원: 단일 버튼 클릭 → X6BLE.printCanvas 경로 실행 (requestDevice %d회)" % rd)
        check(xs.get("status") == "error" and xs.get("errorCode") == "cancelled" and xs.get("busy") is False,
              "X6 지원: 프린터 선택 취소 → error/cancelled · busy 해제 (%s)" % xs.get("status"))
        check(len(downloads) == 0, "X6 지원: 클릭 시 다운로드(58mm PNG 저장) 0건")
        check(page.locator("#resultPrintErr").is_hidden(), "X6 지원: 취소는 조용히 — 오류 안내 숨김 유지")
        check(re.sub(r"\s+", " ", page.locator("#resultPrint").inner_text()).strip() == "🖨️ 접수표 출력",
              "X6 지원: 클릭 후 버튼 라벨 원복 '🖨️ 접수표 출력'")
        check(xs.get("density") == "normal", "X6 출력 진하기 보통(normal) 고정")

        # 실패 시에만 인라인 안내 — printCanvas 강제 실패
        page.evaluate("""() => {
          window.__origPrintCanvas = window.X6BLE.printCanvas;
          window.X6BLE.printCanvas = function () { const e = new Error('mock fail'); e.code = 'connect_failed'; return Promise.reject(e); };
        }""")
        page.locator("#resultPrint").click()
        page.wait_for_timeout(600)
        err_txt = page.locator("#resultPrintErr").inner_text() if page.locator("#resultPrintErr").is_visible() else ""
        check(page.locator("#resultPrintErr").is_visible() and err_txt != "" and "연결하지 못했어요" in err_txt,
              "실패 시: 인라인 짧은 안내 표시 — '%s'" % err_txt[:60])
        check(forbidden_hits(err_txt) == [] and "58mm" not in err_txt, "실패 안내에 티니프린트/58mm 폴백 문구 0건")
        check(page.locator("#toast").is_visible() and "출력 실패" in page.locator("#toast").inner_text(),
              "실패 시: 토스트 안내 표시")
        page.evaluate("() => { window.X6BLE.printCanvas = window.__origPrintCanvas; }")
        page.locator("#resultPrint").click()
        page.wait_for_timeout(700)
        check(page.locator("#resultPrintErr").is_hidden(), "다음 출력 시: 이전 오류 안내 자동 숨김")
        check(page.evaluate("() => window.__rdCalls || 0") == 2, "재출력: X6 직출력 경로 다시 호출(누적 2회)")
        check(len(downloads) == 0, "실패·재시도 동안 다운로드 0건 유지")

        # 패키지 화면 — 출력 버튼 1개 · X6 직출력 · 티니프린트/58mm 0
        page.click("#openPackagesResult")
        page.wait_for_selector("#packagesModal:not([hidden])", timeout=5000)
        page.wait_for_timeout(400)
        page.locator("#pkgGrid .pkg-card").first.click()
        page.wait_for_timeout(500)
        pbp = print_buttons_in(page, "#pkgBar")
        check(len(pbp) == 1 and pbp[0]["id"] == "pkgPrint" and pbp[0]["x6"] == "package",
              "패키지 화면: 출력 버튼 정확히 1개 (#pkgPrint) — %s" % pbp)
        pkg_txt = page.locator("#packagesModal .modal__panel").inner_text()
        check(forbidden_hits(pkg_txt) == [] and "58mm" not in pkg_txt, "패키지 화면: 티니프린트/아이패드/58mm 문구 0건")
        check(page.locator("#packagesModal .x6-panel, #packagesModal .x6-seg, #x6PkgHost").count() == 0,
              "패키지 화면: 하단 X6 상태 패널·진하기 선택기 0건")
        before = page.evaluate("() => window.__rdCalls || 0")
        page.click("#pkgPrint")
        page.wait_for_timeout(800)
        check(page.evaluate("() => window.__rdCalls || 0") == before + 1, "패키지 화면: 단일 버튼 클릭 → X6 직출력 경로 호출")
        check(len(downloads) == 0, "패키지 화면: 다운로드 0건")
        page.click("#pkgDone")
        page.wait_for_timeout(500)

        # 동의서 흐름 → 자동 저장 → 완료 화면 큰 단일 출력 버튼
        page.click("#openConsent")
        page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
        page.wait_for_timeout(300)
        page.fill("#consentName", "홍길동")
        page.check("#consentAgree1")
        page.check("#consentAgree2")
        c = page.locator("#sigPad")
        c.scroll_into_view_if_needed()
        bb = c.bounding_box()
        page.mouse.move(bb["x"] + 30, bb["y"] + 40)
        page.mouse.down()
        page.mouse.move(bb["x"] + 120, bb["y"] + 90, steps=6)
        page.mouse.move(bb["x"] + 200, bb["y"] + 50, steps=6)
        page.mouse.up()
        page.wait_for_timeout(200)
        page.click("#consentConfirm")
        page.wait_for_timeout(1200)
        check(page.locator("#consentDone").is_visible(), "동의서 확인 → 완료 화면(#consentDone) — v37 흐름 유지")
        arch = page.evaluate("async () => { try { const rows = await window.IVCONSENT_STORE.list(); return rows.length; } catch (e) { return -1; } }")
        check(arch >= 1, "v37 유지: 동의서 완료 시 태블릿 보관함에 자동 저장 (%s건)" % arch)
        geo = page.evaluate("""() => { const b=document.querySelector('#consentBigPrint'); const r=b.getBoundingClientRect(); const cs=getComputedStyle(b);
          return { h:Math.round(r.height), w:Math.round(r.width), vw:window.innerWidth, fs:parseFloat(cs.fontSize), fw:parseInt(cs.fontWeight,10),
                   txt:b.innerText.replace(/\\n/g,' ').replace(/\\s+/g,' ').trim(), dis:b.disabled, x6:b.getAttribute('data-x6-print'), has58:b.hasAttribute('data-consent-58') }; }""")
        check("블루투스 출력" in geo["txt"] and geo["x6"] == "plan" and geo["has58"] is False,
              "v40: 동의서 완료 큰 버튼 '🖨️ 블루투스 출력' · X6 직출력 전용 — '%s'" % geo["txt"])
        check(geo["h"] >= 78 and geo["w"] >= geo["vw"] * 0.9 and geo["fs"] >= 22 and geo["fw"] >= 700,
              "큰 출력 버튼 풀폭 %d×%dpx · 글자 %.1fpx 굵기 %d" % (geo["w"], geo["h"], geo["fs"], geo["fw"]))
        check(geo["dis"] is False, "큰 출력 버튼 활성")
        done_txt = page.locator("#consentDone").inner_text()
        check(forbidden_hits(done_txt) == [] and "58mm" not in done_txt, "v40: 동의서 완료 화면 티니프린트/아이패드/58mm 폴백 문구 0건")
        check(page.locator("#consentDone .x6-panel, #consentDone .x6-seg, #consentDone [data-x6-density]").count() == 0,
              "v40: 동의서 완료 화면 진하기 선택기·상태 패널 0건")
        page.wait_for_timeout(250)
        shot2 = DOWN / "iv_v40_consent_done_mobile.png"
        page.screenshot(path=str(shot2))
        w2, h2 = png_size(shot2)
        check(shot2.exists() and shot2.stat().st_size > 15000 and w2 == 390 and h2 == 844,
              "산출물 downloads/iv_v40_consent_done_mobile.png 저장 (%sx%s · %d bytes)" % (w2, h2, shot2.stat().st_size if shot2.exists() else 0))

        # 큰 버튼 클릭 → X6 직출력 · 다운로드 0
        before = page.evaluate("() => window.__rdCalls || 0")
        page.click("#consentBigPrint")
        page.wait_for_timeout(900)
        check(page.evaluate("() => window.__rdCalls || 0") == before + 1, "동의서 완료 큰 버튼 클릭 → X6 직출력 경로 호출")
        check(len(downloads) == 0, "동의서 완료 큰 버튼 클릭 → 다운로드 0건")
        check(re.sub(r"\s+", " ", page.locator("#consentBigPrint").inner_text()).strip() == "🖨️ 블루투스 출력",
              "큰 버튼 라벨 원복 '🖨️ 블루투스 출력'")

        # 동의서 완료 중 뒤로가기 → 화면 유지
        page.evaluate("history.back()")
        page.wait_for_timeout(450)
        check(page.url == base + "/index.html?mode=iv" and page.locator("#consentModal").is_visible() and page.locator("#consentDone").is_visible(),
              "동의서 완료 중 뒤로가기 → 화면 유지(모달 그대로)")
        check(errs == [], "K 콘솔/페이지 에러 0건 (%s)" % errs[:3])
        ctx.close()
    finally:
        httpd.shutdown()


# ---------------------------------------------------------------------------
# U. Web Bluetooth 미지원 환경 — 폴백 없이 짧은 안내만
# ---------------------------------------------------------------------------
def part_u_unsupported(browser):
    print("\n== U. Web Bluetooth 미지원 환경 — 같은 단일 버튼이 짧은 안내만(다운로드 0 · 티니프린트 0)")
    SITE["offline"] = False
    SITE["files"] = blank_config(state_now())
    httpd, base = start_server()
    try:
        ctx, page, errs = new_ctx(browser, init=NO_BT_JS)
        downloads = []
        page.on("download", lambda d: downloads.append(d))
        page.goto(base + "/index.html?mode=iv", wait_until="load")
        wait_chips(page)
        check(page.evaluate("() => window.X6BLE.supported()") is False, "U 환경: Web Bluetooth 미지원 모의")
        run_flow_skin(page)
        page.locator("#resultInner .rec-card").first.click()
        page.wait_for_timeout(400)
        pbs = print_buttons_in(page, "#resultInner")
        check(len(pbs) == 1 and pbs[0]["id"] == "resultPrint", "미지원: 결과 화면 출력 버튼 여전히 정확히 1개 — %s" % pbs)
        rp = page.locator("#resultPrint")
        check(rp.is_disabled() is False, "미지원: 단일 버튼은 비활성이 아니라 눌러서 안내를 받는다")
        rp.click()
        page.wait_for_timeout(500)
        check(len(downloads) == 0, "미지원: 클릭 시 58mm 이미지 저장 다운로드 0건(폴백 제거)")
        toast_txt = page.locator("#toast").inner_text() if page.locator("#toast").is_visible() else ""
        check(page.locator("#toast").is_visible() and "안드로이드 Chrome에서 열어 주세요" in toast_txt,
              "미지원: 토스트 '안드로이드 Chrome에서 열어 주세요' — '%s'" % toast_txt[:70])
        err_txt = page.locator("#resultPrintErr").inner_text() if page.locator("#resultPrintErr").is_visible() else ""
        check(page.locator("#resultPrintErr").is_visible() and "안드로이드 Chrome에서 열어 주세요" in err_txt,
              "미지원: 인라인 짧은 안내 — '%s'" % err_txt[:70])
        check(forbidden_hits(toast_txt + " " + err_txt) == [] and "58mm" not in (toast_txt + err_txt),
              "미지원: 안내에 티니프린트/아이패드/58mm 폴백 문구 0건")
        check(re.sub(r"\s+", " ", rp.inner_text()).strip() == "🖨️ 접수표 출력", "미지원: 버튼 라벨 유지 '🖨️ 접수표 출력'")
        check(page.locator("#resultPrintErr").is_visible(), "미지원: 오류일 때만 인라인 안내 표시")

        # 동의서 완료 큰 버튼도 같은 규칙(폴백 없이 짧은 안내)
        page.click("#openConsent")
        page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
        page.wait_for_timeout(300)
        page.fill("#consentName", "홍길동")
        page.check("#consentAgree1")
        page.check("#consentAgree2")
        c = page.locator("#sigPad")
        c.scroll_into_view_if_needed()
        bb = c.bounding_box()
        page.mouse.move(bb["x"] + 30, bb["y"] + 40)
        page.mouse.down()
        page.mouse.move(bb["x"] + 120, bb["y"] + 90, steps=6)
        page.mouse.move(bb["x"] + 200, bb["y"] + 50, steps=6)
        page.mouse.up()
        page.wait_for_timeout(200)
        page.click("#consentConfirm")
        page.wait_for_timeout(1200)
        check(page.locator("#consentDone").is_visible(), "미지원: 동의서 완료 화면 표시")
        geo = page.evaluate("""() => { const b=document.querySelector('#consentBigPrint');
          return { txt:b.innerText.replace(/\\n/g,' ').replace(/\\s+/g,' ').trim(), x6:b.getAttribute('data-x6-print'), has58:b.hasAttribute('data-consent-58'), dis:b.disabled }; }""")
        check("블루투스 출력" in geo["txt"] and geo["x6"] == "plan" and geo["has58"] is False and geo["dis"] is False,
              "미지원: 큰 버튼도 '🖨️ 블루투스 출력' 단일 버튼(폴백 속성 없음) — %s" % geo)
        doesn = page.locator("#consentDone").inner_text()
        check("58mm" not in doesn and forbidden_hits(doesn) == [], "미지원: 동의서 완료 화면에 58mm 저장/티니프린트 안내 0건")
        chint = page.locator("#cdoneHint").inner_text()
        check(chint != "" and forbidden_hits(chint) == [] and "58mm" not in chint,
              "미지원: 동의서 완료 힌트에 거짓 폴백 안내 0건 — '%s'" % chint[:60])
        page.click("#consentBigPrint")
        page.wait_for_timeout(500)
        check(len(downloads) == 0, "미지원: 큰 버튼 클릭 → 다운로드 0건")
        errc = page.locator("#consentPrintErr").inner_text() if page.locator("#consentPrintErr").is_visible() else ""
        check(page.locator("#consentPrintErr").is_visible() and "안드로이드 Chrome에서 열어 주세요" in errc,
              "미지원: 큰 버튼 클릭 → 인라인 짧은 안내 — '%s'" % errc[:70])
        check(errs == [], "U 콘솔/페이지 에러 0건 (%s)" % errs[:3])
        ctx.close()
    finally:
        httpd.shutdown()


# ---------------------------------------------------------------------------
# T. 태블릿 800×1280 — 전체화면 버튼 · 숨은 관리자 진입
# ---------------------------------------------------------------------------
def seed_clinic(page, clinic="h-p0uhe2", name="광안참이비인후과"):
    page.evaluate("""(a) => {
      localStorage.setItem('ivc.clinic.' + a[0], a[1]);
      localStorage.setItem('ivc.data.' + a[0], '{}');
    }""", [clinic, name])


def part_t_tablet(browser):
    print("\n== T. 태블릿 800×1280 — ⛶ 전체 화면 토글 · 병원명/로고 5번 연속 탭 숨은 관리자 진입(v39 회귀)")
    SITE["offline"] = False
    SITE["files"] = blank_config(state_now())
    httpd, base = start_server()
    try:
        # T1. 지원 브라우저 — 전체화면 진입/해제
        ctx, page, errs = new_ctx(browser, init=NO_BT_JS, viewport={"width": 800, "height": 1280})
        page.goto(base + "/index.html?mode=iv&clinic=h-p0uhe2", wait_until="load")
        seed_clinic(page)
        page.reload(wait_until="load")
        wait_chips(page)
        check(page.locator("#clinicLabel").inner_text().strip() == "광안참이비인후과",
              "태블릿: ?clinic=h-p0uhe2 병원명 표시 — '%s'" % page.locator("#clinicLabel").inner_text().strip())
        fs = page.evaluate("""() => { const b = document.getElementById('btnFullscreen'); const r = b.getBoundingClientRect(); const cs = getComputedStyle(b);
          return { hidden: b.hidden, disp: cs.display, w: Math.round(r.width), h: Math.round(r.height),
                   label: b.getAttribute('aria-label'), pressed: b.getAttribute('aria-pressed'), vw: window.innerWidth,
                   sw: document.documentElement.scrollWidth, supported: !!(document.documentElement.requestFullscreen || document.documentElement.webkitRequestFullscreen) }; }""")
        check(fs["supported"] is True, "T1: Chromium 은 Fullscreen API 지원")
        check(fs["hidden"] is False and fs["disp"] != "none" and fs["w"] >= 24 and fs["h"] >= 24,
              "T1: 헤더 구석 ⛶ 전체화면 버튼 보임 (%sx%s · %s)" % (fs["w"], fs["h"], fs["disp"]))
        check(fs["label"] == "전체 화면" and fs["pressed"] == "false", "T1: 버튼 라벨 '전체 화면' · aria-pressed false")
        check(fs["sw"] <= fs["vw"] + 1, "T1: 태블릿 가로 넘침 0 (%s ≤ %s)" % (fs["sw"], fs["vw"]))
        page.click("#btnFullscreen")
        page.wait_for_timeout(700)
        f1 = page.evaluate("""() => ({ fs: !!document.fullscreenElement, pressed: document.getElementById('btnFullscreen').getAttribute('aria-pressed'),
          label: document.getElementById('btnFullscreen').getAttribute('aria-label'), url: location.href })""")
        check(f1["fs"] is True and f1["pressed"] == "true" and f1["label"] == "전체 화면 닫기",
              "T1: ⛶ 클릭 → 전체화면 진입 · aria-pressed true · 라벨 '전체 화면 닫기'")
        page.click("#btnFullscreen")
        page.wait_for_timeout(700)
        f2 = page.evaluate("""() => ({ fs: !!document.fullscreenElement, pressed: document.getElementById('btnFullscreen').getAttribute('aria-pressed'),
          label: document.getElementById('btnFullscreen').getAttribute('aria-label') })""")
        check(f2["fs"] is False and f2["pressed"] == "false" and f2["label"] == "전체 화면",
              "T1: ⛶ 다시 클릭 → 전체화면 해제 · 라벨 '전체 화면'")

        # T2. 숨은 관리자 진입 — clinic 파라미터 보존
        brand = page.locator(".brand")
        for _ in range(4):
            brand.click()
            page.wait_for_timeout(70)
        page.wait_for_timeout(400)
        check("/index.html?mode=iv&clinic=h-p0uhe2" in page.url and page.locator("#chips .chip").count() > 0,
              "T2: 병원명/로고 4번 탭 → 이동 안 함")
        page.reload(wait_until="load")
        wait_chips(page)
        for _ in range(5):
            brand.click()
            page.wait_for_timeout(600)
        page.wait_for_timeout(400)
        check("/index.html" in page.url and "admin.html" not in page.url, "T2: 2초를 넘긴 5번 탭(600ms 간격) → 이동 안 함")
        page.reload(wait_until="load")
        wait_chips(page)
        for _ in range(5):
            brand.click()
            page.wait_for_timeout(60)
        page.wait_for_url("**/admin.html*", timeout=8000)
        page.wait_for_timeout(400)
        check(page.url.endswith("/admin.html?clinic=h-p0uhe2"), "T2: 2초 안 5번 연속 탭 → admin.html?clinic=h-p0uhe2 (%s)" % page.url)
        check("관리자" in page.title() and page.locator("header .adm-tag").count() == 1,
              "T2: 숨은 진입 도착 화면 = admin.html 관리자 화면 ('%s')" % page.title())
        check(errs == [], "T: 콘솔/페이지 에러 0건 (%s)" % errs[:3])
        ctx.close()

        # T3. clinic 없는 기본 주소 — 5탭 → admin.html (파라미터 없음)
        ctx2, page2, errs2 = new_ctx(browser, init=NO_BT_JS, viewport={"width": 800, "height": 1280})
        page2.goto(base + "/index.html?mode=iv", wait_until="load")
        wait_chips(page2)
        for _ in range(5):
            page2.locator(".brand").click()
            page2.wait_for_timeout(60)
        page2.wait_for_url("**/admin.html", timeout=8000)
        page2.wait_for_timeout(300)
        check(page2.url.endswith("/admin.html"), "T3: 기본(파라미터 없음) 5탭 → admin.html (%s)" % page2.url)
        ctx2.close()

        # T4. Fullscreen API 미지원 — ⛶ 숨김 · 키오스크 잠금 유지
        ctx3, page3, errs3 = new_ctx(browser, init=NO_BT_JS + "\n" + NO_FS_JS, viewport={"width": 800, "height": 1280})
        page3.goto(base + "/index.html?mode=iv", wait_until="load")
        wait_chips(page3)
        fsn = page3.evaluate("""() => { const b = document.getElementById('btnFullscreen'); const cs = getComputedStyle(b);
          return { hidden: b.hidden, disp: cs.display, supported: !!(document.documentElement.requestFullscreen || document.documentElement.webkitRequestFullscreen),
                   kiosk: document.documentElement.classList.contains('kiosk39'), state: history.state }; }""")
        check(fsn["supported"] is False and fsn["hidden"] is True and fsn["disp"] == "none",
              "T4 미지원: ⛶ 버튼 자연스럽게 숨김")
        check(fsn["kiosk"] is True and isinstance(fsn["state"], dict) and fsn["state"].get("ivcKiosk") == 39,
              "T4 미지원: 키오스크 잠금(kiosk39·history 가드)은 그대로 동작")
        check(page3.locator("#chips .chip").count() > 0 and errs3 == [], "T4 미지원: 상담 화면 정상 · 콘솔 에러 0건")
        ctx3.close()
    finally:
        httpd.shutdown()


# ---------------------------------------------------------------------------
# E. 4개 국어
# ---------------------------------------------------------------------------
def part_e_i18n(browser):
    print("\n== E. 4개 국어 — fsEnter/fsExit/x6PrintReceipt 실제 번역 · 미지원 안내 4개 국어 · raw 키 0")
    SITE["offline"] = False
    SITE["files"] = blank_config(state_now())
    httpd, base = start_server()
    try:
        ctx, page, errs = new_ctx(browser, init=NO_BT_JS, viewport={"width": 800, "height": 1280})
        page.goto(base + "/index.html?mode=iv", wait_until="load")
        wait_chips(page)
        keys = ["fsEnter", "fsExit", "x6PrintReceipt", "x6UnsupportedTip", "csDonePrint", "csDoneHintX6"]
        trans = page.evaluate("""(args) => {
          const out = {};
          for (const l of args.langs) { out[l] = {}; for (const k of args.keys) out[l][k] = String(window.IVI18N.t(l, k)); }
          return out;
        }""", {"langs": ["ko", "en", "ja", "zh"], "keys": keys})
        bad_key, bad_ko, bad_foreign, bad_word = [], [], [], []
        for lang in ("ko", "en", "ja", "zh"):
            for k in keys:
                v = trans[lang][k]
                if not v or v == k:
                    bad_key.append("%s:%s" % (lang, k))
                elif lang == "ko" and not HANGUL_RE.search(v):
                    bad_ko.append(k)
                elif lang != "ko" and HANGUL_RE.search(v):
                    bad_foreign.append("%s:%s" % (lang, k))
                if lang == "ko" and k == "x6UnsupportedTip" and "안드로이드 Chrome에서 열어 주세요" not in v:
                    bad_word.append("%s:%s=%s" % (lang, k, v))
        check(not bad_key, "i18n: %s 키 실제 문구 4개 국어 %s" % (keys, bad_key[:5]))
        check(not bad_ko, "i18n: ko 키 모두 한글 문구 %s" % bad_ko[:5])
        check(not bad_foreign, "i18n: en/ja/zh 에 한글 혼입 0 %s" % bad_foreign[:5])
        check(not bad_word, "i18n: ko 미지원 안내 '안드로이드 Chrome에서 열어 주세요' %s" % bad_word)
        all_vals = " ".join(v for l in trans.values() for v in l.values())
        check(forbidden_hits(all_vals) == [], "i18n: 4개 국어 번역 값에 티니프린트/아이패드/58mm 이미지 저장 0건")
        check(trans["ko"]["x6PrintReceipt"] == "접수표 출력" and trans["ko"]["csDonePrint"] == "블루투스 출력",
              "ko: x6PrintReceipt '접수표 출력' · csDonePrint '블루투스 출력'")
        check(trans["ko"]["fsEnter"] == "전체 화면" and trans["ko"]["fsExit"] == "전체 화면 닫기",
              "ko: fsEnter '전체 화면' · fsExit '전체 화면 닫기'")
        check(len(set(trans[l]["x6PrintReceipt"] for l in ("en", "ja", "zh"))) == 3,
              "en/ja/zh x6PrintReceipt 서로 다른 번역 — %s / %s / %s" % (trans["en"]["x6PrintReceipt"], trans["ja"]["x6PrintReceipt"], trans["zh"]["x6PrintReceipt"]))
        ctx.close()

        for lang in ("en", "ja", "zh"):
            ctxl, pagel, errsl = new_ctx(browser, init=NO_BT_JS, viewport={"width": 800, "height": 1280})
            pagel.goto(base + "/index.html?mode=iv&lang=" + lang, wait_until="load")
            wait_chips(pagel)
            lab = pagel.evaluate("() => document.getElementById('btnFullscreen').getAttribute('aria-label')")
            check(lab == trans[lang]["fsEnter"], "[%s] 전체화면 버튼 aria-label 번역 — '%s'" % (lang, lab))
            check(raw_hits(pagel) == [], "[%s] 환자 화면 raw i18n 키 0건 (%s)" % (lang, raw_hits(pagel)[:5]))
            check(errsl == [], "[%s] 콘솔/페이지 에러 0건 (%s)" % (lang, errsl[:3]))
            ctxl.close()
    finally:
        httpd.shutdown()


# ---------------------------------------------------------------------------
# G. admin.html — 직원용 키오스크 잠금 가이드 카드(안드로이드만)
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
    print("\n== G. admin.html — 직원용 키오스크 잠금 가이드 카드(#kioskGuide) 안드로이드만 · v38 유지")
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
        check(page.locator("#kioskGuide").is_visible() is False, "G: 로그인 전에는 #kioskGuide 보이지 않음(직원 로그인 후에만)")
        page.fill("#loginId", "soomedicare")
        page.fill("#loginPassword", "owner-pw")
        page.click("#loginBtn")
        page.wait_for_selector("#editorView:not([hidden])", timeout=15000)
        page.wait_for_timeout(700)

        g = page.locator("#kioskGuide")
        check(g.count() == 1 and g.is_visible(), "G: 로그인 후 #kioskGuide 카드 표시")
        gt = g.inner_text()
        check("태블릿 키오스크 잠금 가이드" in gt, "G: 카드 제목 '태블릿 키오스크 잠금 가이드'")
        a = page.locator("#kioskAndroid")
        i = page.locator("#kioskIpad")
        at = a.inner_text() if a.count() else ""
        check(a.count() == 1 and a.is_visible() and "안드로이드" in at, "G: 안드로이드 절 표시")
        for term in ["설정", "보안 및 개인정보 보호", "기타 보안 설정", "앱 고정", "최근 앱", "이 앱 고정", "뒤로 가기", "PIN"]:
            check(term in at, "G 안드로이드 절: '%s'" % term)
        check(i.count() == 0 and "아이패드" not in gt and "사용법 유도" not in gt and "손쉬운 사용" not in gt,
              "G: 아이패드 절·사용법 유도 안내 0건")
        check("2초 안에 5번 연속 탭" in gt and "병원명·로고" in gt and "?clinic=" in gt,
              "G: 숨은 관리자 진입 방법(병원명·로고 2초 안 5번 연속 탭 · ?clinic= 유지) 안내")
        check("전체 화면" in gt and "홈 화면에 추가" in gt and "뒤로 가기" in gt,
              "G: 주소창 숨김(⛶ 전체 화면 · 홈 화면에 추가) · 뒤로 가기 안내")
        check("직원·간호사" in gt, "G: 직원·간호사용 안내 문구")

        lay = page.evaluate("""() => { const el = document.getElementById('kioskGuide'); const r = el.getBoundingClientRect();
          return { w: Math.round(r.width), h: Math.round(r.height), vw: window.innerWidth, sw: document.documentElement.scrollWidth,
                   steps: el.querySelectorAll('.kiosk-step').length }; }""")
        check(lay["sw"] <= lay["vw"] + 1, "G: admin 가로 넘침 0 (%s ≤ %s)" % (lay["sw"], lay["vw"]))
        check(lay["w"] >= 600 and lay["h"] >= 200, "G: 가이드 카드 %d×%dpx" % (lay["w"], lay["h"]))
        check(lay["steps"] == 1, "G: 키오스크 단계 카드 1개(안드로이드만) — %s" % lay["steps"])

        # v38 회귀 — 58mm 고정 · #cfgMixHint · 안내에 티니프린트/58mm 이미지 저장 없음
        pf = page.locator("#cfgPaperField")
        pft = pf.inner_text() if pf.count() else ""
        check(pf.count() == 1 and "58mm 고정" in pft and page.locator("#cfgPaper").count() == 0, "v38 유지: admin 접수표 용지 '58mm 고정'")
        check(forbidden_hits(pft) == [], "v40: admin 용지 안내에 티니프린트/58mm 이미지 저장 0건")
        hint = page.locator("#cfgMixHint")
        ht = hint.inner_text() if hint.count() else ""
        check(hint.count() == 1 and "환자 화면에는 숨기고 관리자 모드·의료진 접수표에만 표시됩니다." in ht, "v38 유지: #cfgMixHint 문구")

        g.scroll_into_view_if_needed()
        page.wait_for_timeout(300)
        shot = DOWN / "iv_v40_admin_kiosk_guide.png"
        g.screenshot(path=str(shot))
        check(shot.exists() and shot.stat().st_size > 15000, "산출물 downloads/iv_v40_admin_kiosk_guide.png 저장")
        check(errs == [], "G: admin 콘솔/페이지 에러 0건 (%s)" % errs[:3])
        ctx.close()
    finally:
        SITE["files"] = SITE_BACKUP
        httpd.shutdown()


def main():
    only = set(x.strip().upper() for x in os.environ.get("V40_PARTS", "").split(",") if x.strip())

    def want(k):
        return (not only) or (k in only)

    if want("A"):
        part_a_static()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        if want("B"):
            part_b_upgrade(browser)
        if want("K"):
            part_k_mobile(browser)
        if want("U"):
            part_u_unsupported(browser)
        if want("T"):
            part_t_tablet(browser)
        if want("E"):
            part_e_i18n(browser)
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
