"""v41 검증 — 동의서 서명 화면 정리(확인·닫기만) · 결과 화면 「이 수액으로 비급여 동의서 작성」 하나
   · 저장 검증(되읽기) 후에만 완료 배지 · 저장 실패 경고+재시도 · admin 보관함 조회 · 개인정보 외부 전송 0

A. 정적 점검 — sw.js `iv-care-v41` · ASSETS/스크립트 `?v=41` · 무변경 파일(v40 대비)
   + v41: 동의서 서명 화면 #consentConfirm/#consentClose2 만(#consentPrint/#consentPng 0) ·
     결과 화면 #resultPrint/#pkgPrint/resultPrintErr 0 · #openConsent 1개(메인 액션) · checkResultPrint 는 유지 ·
     i18n 에서 80mm/PNG/이미지로 저장/원내 보관용 인쇄 문구·죽은 키 제거 · consent-store 저장 되읽기 검증 ·
     index 확인 핸들러 verified===true 일 때만 완료 · v40/v39 핵심 기능 유지
E. 4개 국어 — csBtnConfirm/csBtnClose/csPreviewNote/csSaveErrInline/csRetry/csDonePrint 실제 번역 · 금지 문구 0
B. 업그레이드 시뮬레이션 — 옛 상태(v40 SW·iv-care-v40) → v41 배포 후 reload → ?v=41 세트 · iv-care-v41 만 ·
   오프라인 폴백 · 캐시된 index 동의서 버튼 2개
K. 모바일 390×844 — 홈·질문·결과·패키지·동의서 작성·동의서 완료 전 화면 금지 문구 0 ·
   결과 화면 「이 수액으로 비급여 동의서 작성」 단일 액션(접수표 출력 0) · 추천 선택 → 동의서 →
   서명 화면 확인/닫기만 → 확인 → 실제 IndexedDB 기록(되읽기) → 완료 배지 → 큰 🖨️ 블루투스 출력(X6 호출) ·
   산출물 downloads/iv_v41_result_single_consent_btn_mobile.png · downloads/iv_v41_consent_form_clean_mobile.png
S. 저장 실패 — (1) verified 없는 ok 응답 (2) 저장 예외 (3) IndexedDB put + localStorage setItem 실제 차단(용량 초과 모사):
   완료 화면·배지 금지 · ⚠️ 경고 + 다시 시도 → 복구 후 재시도 성공 · 보관함 0→1건
R. admin.html 동의서 보관함 — 환자 화면에서 저장한 동의서가 로그인 후 #archiveList 에 보이고
   보기/인쇄 모달에 성명·서명 표시 · 직원용 인쇄(A4)·PNG 저장 버튼 유지 · 80mm 0
P. 개인정보 — "성명과 서명은 이 태블릿 밖으로 전송되지 않아요." 문구와 실제 동작 일치:
   동의서 확인 처리 중 외부 요청 0 · 익명 통계 payload 에 성명/서명 없음 · consent-store 에 통신 코드 0
C. 사전문진 결과(단순 안내 화면) — 접수표 출력 1개 유지(문맥상 유지) · 금지 문구 0
G. admin.html 회귀 — #kioskGuide 안드로이드 절만 · 58mm 고정 · #cfgMixHint · 콘솔 에러 0

usage: LD_LIBRARY_PATH=/workspace/.libdeps/root/usr/lib/x86_64-linux-gnu \\
       python3 tools/verify-v41.py [out_dir]
       전체 실행은 약 4~5분. 셸 제한(300초)이 있으면 V41_PARTS=A,E / B / K / S / R / P / C / G 로 나눠 실행한다.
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
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path("/workspace/work/v41/verify")
OUT.mkdir(parents=True, exist_ok=True)
DOWN = pathlib.Path("/workspace/downloads")
DOWN.mkdir(parents=True, exist_ok=True)

V40_REF = "73df368"   # 옛 상태(직전 v40 마지막 커밋) 기준
VER = "41"

# 환자 화면에 노출되면 안 되는 문구 (v41)
FORBIDDEN = ["80mm", "80 mm", "A4/80", "원내 보관용 인쇄", "이미지로 저장", "이미지 저장", "PNG",
             "티니프린트", "Tiny Print", "TinyPrint", "네모닉", "Nemonic"]
# 환자 결과 화면에서 없어져야 하는 출력 관련 문구 (v41: 동의서 확인 전에는 출력 불가)
RESULT_FORBIDDEN = FORBIDDEN + ["접수표", "출력"]
RAW_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?:x6[A-Z][A-Za-z0-9_]*|btnPrint58|btnThermal58|btnThermal58Short|paperLabel|paper80|paper58|"
    r"paperHint58|paper58Tip|btnThermal58Tip|btnNemo|toastNemoSaved|paperAria|toastPaper|ckPrint58|fsEnter|fsExit|"
    r"x6PrintReceipt|csBtnConfirm|csBtnClose|csPreviewNote|csSaveErrInline|csRetry|csDonePrint|csDoneBadge)(?![A-Za-z0-9_])")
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
    """직전 배포 상태: v40 HTML/sw/JS 한 세트(서비스워커 v40 캐시)."""
    return state_from_ref(V40_REF)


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


def fill_sign(page, name="홍길동"):
    page.fill("#consentName", name)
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


def open_consent_form(page):
    """상담 결과 → 추천 카드 선택 → 「이 수액으로 비급여 동의서 작성」 → 서명 화면."""
    run_flow_skin(page)
    page.locator("#resultInner .rec-card").first.click()
    page.wait_for_timeout(400)
    page.click("#openConsent")
    page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(350)


def forbidden_hits(text):
    return [w for w in FORBIDDEN if w in text]


def result_forbidden_hits(text):
    return [w for w in RESULT_FORBIDDEN if w in text]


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
    return page.evaluate("""(sel) => {
      const el = document.querySelector(sel);
      if (!el) return null;
      const e = new MouseEvent('contextmenu', { bubbles: true, cancelable: true });
      const notPrevented = el.dispatchEvent(e);
      return { notPrevented: notPrevented, prevented: e.defaultPrevented };
    }""", selector)


def buttons_in(page, scope):
    return page.evaluate("""(scope) => {
      const root = document.querySelector(scope);
      if (!root) return [];
      return Array.from(root.querySelectorAll('button')).map(b => ({
        id: b.id || '', txt: (b.innerText || '').replace(/\\s+/g, ' ').trim(),
        cls: b.className || '', x6: b.getAttribute('data-x6-print'), dis: b.disabled,
        vis: b.offsetParent !== null
      }));
    }""", scope)


def idb_rows(page):
    """프로덕션 코드와 별개로 IndexedDB 원본을 직접 읽어 실제 기록 여부를 확인한다."""
    return page.evaluate("""() => new Promise((resolve) => {
      try {
        const req = indexedDB.open('iv-care-consent-db', 1);
        req.onupgradeneeded = function () {
          const db = req.result;
          if (!db.objectStoreNames.contains('consents')) db.createObjectStore('consents', { keyPath: 'id' });
        };
        req.onsuccess = function () {
          const db = req.result;
          try {
            const tx = db.transaction('consents', 'readonly');
            const r = tx.objectStore('consents').getAll();
            r.onsuccess = function () {
              resolve((r.result || []).map(x => ({ id: x.id, patientName: x.patientName,
                createdAt: x.createdAt, sig: !!(x.signatureDataUrl || ''), clinic: x.clinic })));
            };
            r.onerror = function () { resolve([]); };
          } catch (e) { resolve([]); }
        };
        req.onerror = function () { resolve([]); };
      } catch (e) { resolve([]); }
    })""")


def store_list(page):
    return page.evaluate("async () => { try { return await window.IVCONSENT_STORE.list(); } catch (e) { return []; } }")


# ---------------------------------------------------------------------------
# A. 정적 점검
# ---------------------------------------------------------------------------
def part_a_static():
    print("\n== A. 정적 점검 — sw v41 · ?v=41 · 동의서 버튼 2개 · 결과 화면 메인 액션 1개 · 저장 검증 · 금지 문구 0")
    sw = (SRC_ROOT / "sw.js").read_text(encoding="utf-8")
    check("var CACHE = 'iv-care-v41';" in sw, "sw.js: CACHE = iv-care-v41")
    check(all(("iv-care-v%d" % v) not in sw for v in range(13, 41)), "sw.js: 옛 캐시 이름(iv-care-v13~v40) 문자열 없음")
    check("offline-first app shell, v41" in sw, "sw.js: 헤더 주석 v41")
    m = re.search(r"var ASSETS = \[(.*?)\];", sw, re.S)
    assets = m.group(1) if m else ""
    asset_list = re.findall(r"'([^']+)'", assets)
    js_assets = [a for a in asset_list if a.endswith(".js") or ".js?" in a]
    check(len(js_assets) == 8 and all(a == "./%s.js?v=41" % a[2:-8] for a in js_assets),
          "sw.js ASSETS: JS 8종 모두 ?v=41 URL — %s" % js_assets)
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

    expected = {
        "index.html": ["./config.js", "./core.js", "./photos.js", "./qrcode-mini.js", "./i18n.js",
                       "./consent-doc.js", "./consent-store.js", "./x6-ble.js"],
        "admin.html": ["./config.js", "./core.js", "./photos.js", "./consent-doc.js", "./consent-store.js"],
        "care.html": ["./config.js"],
    }
    for name, want in expected.items():
        html = (SRC_ROOT / name).read_text(encoding="utf-8")
        srcs = re.findall(r'<script[^>]*\bsrc="([^"]+)"', html)
        check(srcs == [w + "?v=41" for w in want], "%s: 로컬 스크립트 %d종 모두 ?v=41 — %s" % (name, len(want), srcs))
        check("updateViaCache:'none'" in html or "updateViaCache: 'none'" in html, "%s: sw 등록 updateViaCache none" % name)
        for w in want:
            check((w + "?v=41") in asset_list, "%s 의 %s?v=41 가 sw.js ASSETS 에 있음" % (name, w))

    # 무변경 파일 — v40 대비
    check(git_show(V40_REF, "consent-store.js") != (SRC_ROOT / "consent-store.js").read_text(encoding="utf-8"),
          "consent-store.js: v41 저장 검증(되읽기) 코드로 변경됨")
    for name in ("config.js", "Code.gs", "server-v25/ClinicServerV25.gs", "core.js", "photos.js",
                 "qrcode-mini.js", "x6-ble.js", "manifest.json",
                 "icon.svg", "icon-192.png", "icon-512.png", "icon-maskable-512.png", "icon-180.png"):
        try:
            if name.endswith(".png"):
                same = git_show_bytes(V40_REF, name) == (SRC_ROOT / name).read_bytes()
            else:
                same = git_show(V40_REF, name) == (SRC_ROOT / name).read_text(encoding="utf-8")
            check(same, "%s: v40 대비 내용 무변경" % name)
        except Exception as e:  # noqa: BLE001
            print("SKIP %s 비교 불가: %s" % (name, e))

    # consent-doc.js — 주석 한 줄만 변경
    old_doc = git_show(V40_REF, "consent-doc.js").splitlines()
    new_doc = (SRC_ROOT / "consent-doc.js").read_text(encoding="utf-8").splitlines()
    check(old_doc[1:] == new_doc[1:], "consent-doc.js: 코드·문서 문구 무변경(머리 주석 한 줄만 정리)")

    # care.html / admin.html — ?v=41 승격뿐
    care_head = git_show(V40_REF, "care.html")
    care_now = (SRC_ROOT / "care.html").read_text(encoding="utf-8").replace("?v=41", "?v=40")
    check(care_head == care_now, "care.html: v40 대비 변경은 ?v=41 승격뿐")
    adm_head = git_show(V40_REF, "admin.html")
    adm_now = (SRC_ROOT / "admin.html").read_text(encoding="utf-8").replace("?v=41", "?v=40")
    check(adm_head == adm_now, "admin.html: v40 대비 변경은 ?v=41 승격뿐")

    # ---- index.html — v39 키오스크 잠금 유지 ----
    idx = (SRC_ROOT / "index.html").read_text(encoding="utf-8")
    check("function initKiosk39()" in idx and "initKiosk39();" in idx, "index.html: v39 키오스크 initKiosk39 유지")
    check("var KIOSK39 = { ADMIN_TAPS: 5, TAP_WINDOW_MS: 2000, GUARD: 39 };" in idx, "index.html: KIOSK39 상수 유지(5탭·2초·가드 39)")
    check("function armBackGuard39()" in idx and "window.addEventListener('popstate'" in idx, "index.html: 뒤로가기 가드 유지")
    check('id="btnFullscreen"' in idx and "root.requestFullscreen || root.webkitRequestFullscreen" in idx,
          "index.html: ⛶ 전체 화면 토글 유지")
    check(re.search(r"<a\b[^>]*admin\.html", idx) is None and 'target="_blank"' not in idx,
          "index.html: admin 직접 링크·target=_blank 0건")
    check(idx.count("admin.html") == 4 and "var base = 'admin.html';" in idx,
          "index.html: 'admin.html' 문자열은 숨은 진입 코드·주석 4곳뿐")

    # ---- index.html — v41 동의서 서명 화면: 확인 + 닫기만 ----
    m_acts = re.search(r'<div class="consent__acts">(.*?)</div>', idx, re.S)
    acts_html = m_acts.group(1) if m_acts else ""
    acts_ids = re.findall(r'id="([^"]+)"', acts_html)
    check(acts_ids == ["consentConfirm", "consentClose2"],
          "index.html: .consent__acts 버튼은 #consentConfirm · #consentClose2 둘뿐 — %s" % acts_ids)
    check(acts_html.count("<button") == 2, "index.html: .consent__acts button 정확히 2개")
    check('id="consentPrint"' not in idx and 'id="consentPng"' not in idx,
          "index.html: #consentPrint · #consentPng 요소 0건")
    check("$('#consentPrint')" not in idx and "`#consentPrint`" not in idx and "consentPrint'" not in idx,
          "index.html: #consentPrint 참조 0건")
    check("$('#consentPng')" not in idx and "consentPng'" not in idx, "index.html: #consentPng 참조 0건")
    check("btn--print" not in acts_html, "index.html: 서명 화면 버튼에 btn--print 없음")
    check("T('csBtnPrint')" not in idx and "T('csBtnPng')" not in idx and "T('csPngSaved')" not in idx and
          "T('csPngFail')" not in idx and "T('csPrintUnsupported')" not in idx,
          "index.html: 제거한 i18n 키(csBtnPrint/csBtnPng/csPngSaved/csPngFail/csPrintUnsupported) 참조 0건")

    # ---- index.html — v41 결과 화면: 「이 수액으로 비급여 동의서 작성」 하나, 접수표 출력 0 ----
    check(idx.count('id="resultPrint"') == 0 and "resultPrint" not in idx,
          "index.html: 결과 화면 #resultPrint(접수표 출력) 0건 — resultPrint 문자열 없음")
    check("id=\"resultPrintErr\"" not in idx and "resultPrintErr" not in idx, "index.html: #resultPrintErr 0건")
    check(idx.count('id="pkgPrint"') == 0 and "pkgPrint" not in idx, "index.html: 패키지 바 #pkgPrint 0건")
    check(idx.count('id="openConsent"') == 1 and "T('btnConsentGo')" in idx,
          "index.html: #openConsent(이 수액으로 비급여 동의서 작성) 1개 유지")
    check(idx.count('data-x6-print="plan"') == 0 and idx.count('data-x6-print="package"') == 0,
          "index.html: 정적 data-x6-print=plan/package 버튼 0건(완료 큰 버튼은 동적으로만 설정)")
    check(idx.count('id="checkResultPrint"') == 1 and "btn--print-main" in idx,
          "index.html: 사전문진 결과 #checkResultPrint 1개 유지(수액 코스·동의서 흐름 없는 단순 안내 화면)")
    check(idx.count('class="btn btn--x6 btn--print-main"') == 1, "index.html: btn--x6 btn--print-main 버튼 1개(checkResultPrint 뿐)")

    # ---- index.html — 저장 검증 후에만 완료 ----
    check("if (res && res.ok === true && res.verified === true){" in idx,
          "index.html: 확인 핸들러가 res.ok===true && res.verified===true 일 때만 완료 화면")
    check("사용자에게 완료 배지" not in idx and "showConsentDone();\n      } else {" in idx,
          "index.html: 저장 실패(else)에서는 showConsentDone 을 부르지 않는다")
    check("function showConsentErr()" in idx and 'id="consentSaveErr"' in idx and 'id="consentRetry"' in idx,
          "index.html: #consentSaveErr 경고 + #consentRetry 다시 시도 버튼 유지")
    check("T('csSaveErrInline')" in idx and "T('csRetry')" in idx, "index.html: 저장 실패 경고 문구·재시도 라벨 i18n 사용")
    check("CSTORE.save(entry).then(" in idx and ".catch(function (){" in idx,
          "index.html: CSTORE.save 예외(reject)도 catch 에서 실패 처리")
    check("consentSavedFp = '';" in idx and idx.count("consentSavedFp = '';") >= 3,
          "index.html: 저장 실패 시 consentSavedFp 초기화(같은 동의서 재시도 가능)")

    # v40 유지 — X6 진하기 보통 고정 · consentBigPrint data-x6-print
    check("X6BLE.setDensity('normal')" in idx and idx.count("X6BLE.setDensity('normal')") >= 2,
          "index.html: v40 유지 — X6 진하기 보통(normal) 고정")
    check("btn.setAttribute('data-x6-print', consentPrintKind())" in idx, "index.html: 동의서 완료 큰 버튼 data-x6-print 유지")
    check("x6ButtonHtml('" not in idx and idx.count("x6PanelHtml") == 1, "index.html: X6 상태 패널·구 버튼 렌더 0건(v40 유지)")

    # ---- 금지 문구: 환자 화면 소스 0건 (index / i18n / care) ----
    for name in ("index.html", "i18n.js", "care.html"):
        txt = (SRC_ROOT / name).read_text(encoding="utf-8")
        hit = [w for w in FORBIDDEN if w in txt]
        check(hit == [], "%s: 80mm/A4-80/원내 보관용 인쇄/이미지로 저장/이미지 저장/PNG/티니프린트/네모닉 0건 %s" % (name, hit))
    check('id="saveNemonic"' not in idx and "saveThermal58('" not in idx and "saveThermal58(\"" not in idx and
          'id="saveThermal58"' not in idx and 'id="checkThermal58"' not in idx and 'id="pkgThermal58"' not in idx,
          "index.html: 네모닉·58mm 이미지 저장 버튼/호출 0건(v40 유지 — 함수 정의만 남음)")
    check("T('btnPrint58')" not in idx and "T('btnThermal58')" not in idx and "T('paperHint58')" not in idx,
          "index.html: 58mm 이미지 저장 i18n 키 참조 0건(v40 유지)")

    # ---- i18n ----
    i18n = (SRC_ROOT / "i18n.js").read_text(encoding="utf-8")
    for dead in ("csBtnPrint", "csBtnPng", "csBtnArchive", "csPngSaved", "csPngFail", "csPrintUnsupported", "ckPrint"):
        check(re.search(r"(?<![A-Za-z0-9_])%s\s*:" % dead, i18n) is None, "i18n.js: 죽은 키 %s 삭제" % dead)
    for key in ("csBtnConfirm", "csBtnClose", "csPreviewNote", "csSaveErrInline", "csRetry", "csDonePrint", "csNameHint"):
        check(i18n.count(key + ":") == 4, "i18n.js: %s 4개 국어 모두 존재" % key)
    check(i18n.count("⚠️") == 4, "i18n.js: csSaveErrInline 경고 문구(⚠️) 4개 국어")
    check(i18n.count("fsEnter:") == 4 and i18n.count("fsExit:") == 4 and i18n.count("x6PrintReceipt:") == 4,
          "i18n.js: v39/v40 키(fsEnter·fsExit·x6PrintReceipt) 4개 국어 유지")

    # ---- consent-store.js — 되읽기 검증 ----
    cs = (SRC_ROOT / "consent-store.js").read_text(encoding="utf-8")
    check("function sameRecord(got, entry)" in cs, "consent-store.js: sameRecord(기록 내용 일치) 확인 함수")
    check("function idbSaveVerified(entry)" in cs and "os.get(entry.id)" in cs,
          "consent-store.js: IndexedDB put 뒤 새 읽기 트랜잭션으로 get 되읽기")
    check("function lsSaveVerified(entry)" in cs and "lsFind(entry.id)" in cs,
          "consent-store.js: localStorage setItem 뒤 다시 읽어 확인")
    check("verified: true, backend: 'indexeddb'" in cs and "verified: okLs, backend: 'localstorage'" in cs,
          "consent-store.js: ok 는 되읽기 확인(verified)된 경우에만 true")
    check("SAVE_TIMEOUT_MS" in cs and "withTimeout(" in cs and "idb_unverified" in cs,
          "consent-store.js: 시간 초과·되읽기 실패 시 실패 처리")
    check("function mergeRows(" in cs and "mergeRows((rows || []).filter(Boolean), lsRead())" in cs,
          "consent-store.js: list() 가 IndexedDB + localStorage 항목 합쳐 반환")
    check("fetch(" not in cs and "XMLHttpRequest" not in cs and "sendBeacon" not in cs and "WebSocket" not in cs,
          "consent-store.js: 외부 통신 코드 0건(이 태블릿에만 저장)")

    # ---- admin.html — 직원용 보관함 인쇄/저장 유지 ----
    adm = (SRC_ROOT / "admin.html").read_text(encoding="utf-8")
    check('id="archiveModalPrint"' in adm and ">인쇄 (A4)<" in adm, "admin.html: 직원용 보관함 인쇄(A4) 버튼 유지")
    check('id="archiveModalPng"' in adm and ">PNG 저장<" in adm, "admin.html: 직원용 보관함 PNG 저장 버튼 유지")
    check("80mm" not in adm and "80 mm" not in adm, "admin.html: 80mm 문구 0건")
    check('id="kioskGuide"' in adm and 'id="kioskAndroid"' in adm and 'id="kioskIpad"' not in adm,
          "admin.html: v40 유지 — #kioskGuide 안드로이드 절만")
    check('id="cfgPaperFixed"' in adm and "58mm 고정" in adm and 'id="cfgPaper"' not in adm,
          "admin.html: v38 유지 — 접수표 용지 58mm 고정")
    check('id="cfgMixHint"' in adm, "admin.html: #cfgMixHint 유지")

    # ---- manifest ----
    man = json.loads((SRC_ROOT / "manifest.json").read_text(encoding="utf-8"))
    check(man.get("display") == "standalone", "manifest.json: display = standalone 유지")


# ---------------------------------------------------------------------------
# E. 4개 국어
# ---------------------------------------------------------------------------
def part_e_i18n(browser):
    print("\n== E. 4개 국어 — csBtnConfirm/csBtnClose/csPreviewNote/csSaveErrInline/csRetry/csDonePrint 실제 번역")
    i18n = (SRC_ROOT / "i18n.js").read_text(encoding="utf-8")
    SITE["offline"] = False
    SITE["files"] = blank_config(state_now())
    httpd, base = start_server()
    try:
        ctx, page, errs = new_ctx(browser, init=NO_BT_JS, viewport={"width": 800, "height": 1280})
        page.goto(base + "/index.html?mode=iv", wait_until="load")
        wait_chips(page)
        keys = ["csBtnConfirm", "csBtnClose", "csPreviewNote", "csSaveErrInline", "csRetry", "csDonePrint", "csNameHint"]
        trans = page.evaluate("""(args) => {
          const out = {};
          for (const l of args.langs) { out[l] = {}; for (const k of args.keys) out[l][k] = String(window.IVI18N.t(l, k)); }
          return out;
        }""", {"langs": ["ko", "en", "ja", "zh"], "keys": keys})
        bad_key, bad_ko, bad_foreign, bad_warn, bad_confirm = [], [], [], [], []
        for lang in ("ko", "en", "ja", "zh"):
            for k in keys:
                v = trans[lang][k]
                if not v or v == k:
                    bad_key.append("%s:%s" % (lang, k))
                elif lang == "ko" and not HANGUL_RE.search(v):
                    bad_ko.append(k)
                elif lang != "ko" and HANGUL_RE.search(v):
                    bad_foreign.append("%s:%s" % (lang, k))
            if "⚠️" not in trans[lang]["csSaveErrInline"]:
                bad_warn.append(lang)
            if "확인" not in trans[lang]["csPreviewNote"] and "Confirm" not in trans[lang]["csPreviewNote"] and \
                    "確認" not in trans[lang]["csPreviewNote"] and "确认" not in trans[lang]["csPreviewNote"]:
                bad_confirm.append(lang)
        check(not bad_key, "i18n: %s 실제 문구 4개 국어 %s" % (keys, bad_key[:5]))
        check(not bad_ko, "i18n: ko 키 모두 한글 문구 %s" % bad_ko[:5])
        check(not bad_foreign, "i18n: en/ja/zh 에 한글 혼입 0 %s" % bad_foreign[:5])
        check(not bad_warn, "i18n: csSaveErrInline 4개 국어 모두 ⚠️ 경고 %s" % bad_warn)
        check(not bad_confirm, "i18n: csPreviewNote 4개 국어 모두 「확인/Confirm」 안내 %s" % bad_confirm)
        all_vals = " ".join(v for l in trans.values() for v in l.values())
        check(forbidden_hits(all_vals) == [], "i18n: 번역 값에 금지 문구 0건")
        check(trans["ko"]["csBtnConfirm"] == "확인" and trans["ko"]["csBtnClose"] == "닫기",
              "ko: csBtnConfirm '확인' · csBtnClose '닫기'")
        check(trans["ko"]["csNameHint"] == "성명과 서명은 이 태블릿 밖으로 전송되지 않아요.",
              "ko: csNameHint 문구 유지 — '%s'" % trans["ko"]["csNameHint"])
        check("저장하지 못했어요" in trans["ko"]["csSaveErrInline"] and "다시 시도" in trans["ko"]["csSaveErrInline"],
              "ko: csSaveErrInline 에 실패 경고 + 다시 시도 안내")
        check(len(set(trans[l]["csBtnConfirm"] for l in ("en", "ja", "zh"))) >= 2, "en/ja/zh 확인 라벨 번역됨")
        ctx.close()

        for lang in ("en", "ja", "zh"):
            ctxl, pagel, errsl = new_ctx(browser, init=NO_BT_JS, viewport={"width": 800, "height": 1280})
            pagel.goto(base + "/index.html?mode=iv&lang=" + lang, wait_until="load")
            wait_chips(pagel)
            check(raw_hits(pagel) == [], "[%s] 환자 화면 raw i18n 키 0건 (%s)" % (lang, raw_hits(pagel)[:5]))
            txt = pagel.locator("body").inner_text()
            check(forbidden_hits(txt) == [], "[%s] 홈 화면 금지 문구 0건 %s" % (lang, forbidden_hits(txt)))
            check(errsl == [], "[%s] 콘솔/페이지 에러 0건 (%s)" % (lang, errsl[:3]))
            ctxl.close()
    finally:
        httpd.shutdown()


# ---------------------------------------------------------------------------
# B. 업그레이드 시뮬레이션 v40 → v41
# ---------------------------------------------------------------------------
def part_b_upgrade(browser):
    print("\n== B. 업그레이드 시뮬레이션 — 옛 상태(v40 SW·iv-care-v40 캐시) → v41")
    SITE["offline"] = False
    SITE["files"] = blank_config(old_state())
    httpd, base = start_server()
    try:
        ctx, page, errs = new_ctx(browser, init=BT_CANCEL_JS)
        page.goto(base + "/index.html?mode=iv", wait_until="load")
        page.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=30000)
        page.wait_for_function("async () => (await caches.keys()).indexOf('iv-care-v40') >= 0", timeout=30000)
        snap = sw_snapshot(page)
        check(snap.get("keys") == ["iv-care-v40"], "옛 상태: 서비스워커 v40 캐시만 존재 %s" % snap)
        old_srcs = script_srcs(page)
        check(len(old_srcs) == 8 and all(s.endswith("?v=40") for s in old_srcs), "옛 상태 스크립트 ?v=40 8종")

        SITE["files"] = blank_config(state_now())
        REQUEST_LOG.clear()
        page.reload(wait_until="load")
        wait_chips(page)
        srcs = script_srcs(page)
        check(len(srcs) == 8 and all(s.endswith("?v=41") for s in srcs),
              "v41 배포 후 reload: index.html 이 ?v=41 스크립트 8종 로드 — %s" % srcs)
        req_js = sorted(set(u for (_, u) in REQUEST_LOG
                             if u.split("?")[0].endswith(".js") and not u.split("?")[0].endswith("/sw.js")))
        check(all("?v=41" in u for u in req_js) and len(req_js) >= 8,
              "v41 배포 후 reload: 실제 요청한 JS 모두 ?v=41 (%d개)" % len(req_js))
        snap = wait_sw_active(page, "iv-care-v41")
        check(snap.get("keys") == ["iv-care-v41"], "새 서비스워커 활성: 캐시는 iv-care-v41 만 남고 iv-care-v40 삭제 — %s" % snap)

        ents = cache_entries(page, "iv-care-v41")
        want_ents = ["/core.js?v=41", "/i18n.js?v=41", "/x6-ble.js?v=41", "/config.js?v=41", "/photos.js?v=41",
                     "/qrcode-mini.js?v=41", "/consent-doc.js?v=41", "/consent-store.js?v=41", "/index.html"]
        check(all(w in ents for w in want_ents), "iv-care-v41 캐시: ?v=41 JS 8종 + html 프리캐시")
        check(not any(e.endswith(".js") for e in ents), "iv-care-v41 캐시에 버전 없는 .js 항목 없음")
        for hn in ("./index.html", "./admin.html", "./care.html"):
            ht = cache_text(page, "iv-care-v41", hn) or ""
            check("?v=41" in ht, "iv-care-v41 캐시의 %s 가 새 버전(?v=41 스크립트)" % hn)
        hi = cache_text(page, "iv-care-v41", "./index.html") or ""
        check('id="consentConfirm"' in hi and "consentClose2" in hi and 'id="consentPrint"' not in hi and
              "resultPrint" not in hi and "function initKiosk39()" in hi,
              "iv-care-v41 캐시 index.html: 동의서 버튼 2개(확인·닫기) · resultPrint 0 · v39 키오스크 코드")
        ci = cache_text(page, "iv-care-v41", "./i18n.js?v=41") or ""
        check("csSaveErrInline:" in ci and "⚠️" in ci and "80mm" not in ci and "PNG" not in ci and "csBtnPrint" not in ci,
              "iv-care-v41 캐시 i18n.js: v41 저장 경고 · 80mm/PNG/csBtnPrint 없음")
        cs_cached = cache_text(page, "iv-care-v41", "./consent-store.js?v=41") or ""
        check("function idbSaveVerified" in cs_cached and "function sameRecord" in cs_cached,
              "iv-care-v41 캐시 consent-store.js: 저장 되읽기 검증 코드")

        check(page.evaluate("() => document.documentElement.classList.contains('kiosk39')") is True,
              "전환 후: html.kiosk39 클래스 유지")
        check(isinstance(page.evaluate("() => history.state"), dict) and
              page.evaluate("() => history.state").get("ivcKiosk") == 39,
              "전환 후: history 가드 상태 {ivcKiosk:39}")

        # 오프라인 폴백
        print("-- 오프라인 폴백")
        SITE["offline"] = True
        page.reload(wait_until="load")
        wait_chips(page)
        srcs_off = script_srcs(page)
        check(len(srcs_off) == 8 and all(s.endswith("?v=41") for s in srcs_off),
              "오프라인 reload: 캐시된 index.html 로 부팅 · ?v=41 스크립트 8종")
        off_fetch = page.evaluate("""async () => {
          const r = await fetch('./consent-store.js?v=41');
          const t = await r.text();
          return { status: r.status, hasVerify: t.indexOf('idbSaveVerified') >= 0 };
        }""")
        check(off_fetch.get("status") == 200 and off_fetch.get("hasVerify"),
              "오프라인: fetch('./consent-store.js?v=41') 캐시 폴백 200 · v41 저장 검증 코드 %s" % off_fetch)
        SITE["offline"] = False
        check(errs == [], "B 전체 콘솔/페이지 에러 0건 (%s)" % errs[:3])
        ctx.close()
    finally:
        httpd.shutdown()
        SITE["offline"] = False


# ---------------------------------------------------------------------------
# K. 모바일 390×844 — 결과 화면 단일 액션(동의서 작성) → 서명 → 확인 → 완료 큰 블루투스 출력
# ---------------------------------------------------------------------------
def part_k_mobile(browser):
    print("\n== K. 모바일 390×844 — 전 화면 금지 문구 0 · 결과 화면 동의서 작성 하나 · 서명 화면 확인/닫기만 · 저장 검증 · 큰 블루투스 출력")
    SITE["offline"] = False
    SITE["files"] = blank_config(state_now())
    httpd, base = start_server()
    try:
        ctx, page, errs = new_ctx(browser, init=BT_CANCEL_JS)
        downloads = []
        page.on("download", lambda d: downloads.append(d))
        page.goto(base + "/index.html?mode=iv", wait_until="load")
        wait_chips(page)

        # 1) 홈(런처) 화면
        home_txt = page.locator("body").inner_text()
        check(forbidden_hits(home_txt) == [], "홈(런처) 화면: 금지 문구 0건 %s" % forbidden_hits(home_txt))
        check(raw_hits(page) == [], "홈(런처) 화면: raw i18n 키 0건 (%s)" % raw_hits(page)[:5])
        st = page.evaluate("""() => ({
          kiosk: document.documentElement.classList.contains('kiosk39'),
          osY: getComputedStyle(document.body).overscrollBehaviorY,
          userSel: getComputedStyle(document.body).userSelect,
          inpSel: getComputedStyle(document.getElementById('inp') || document.body).userSelect,
          sw: document.documentElement.scrollWidth, vw: window.innerWidth,
          state: history.state, bt: !!(window.X6BLE && X6BLE.supported()),
          density: window.X6BLE.getState().density
        })""")
        check(st["kiosk"] is True and st["osY"] == "contain", "v39 유지: html.kiosk39 · overscroll contain")
        check(st["sw"] <= st["vw"] + 1, "홈 화면 가로 넘침 0 (%s ≤ %s)" % (st["sw"], st["vw"]))
        check(isinstance(st["state"], dict) and st["state"].get("ivcKiosk") == 39, "v39 유지: history 가드 armed")
        check(st["bt"] is True and st["density"] == "normal", "X6 지원 모의 · v40 유지: 진하기 normal 고정")
        check(cm_probe(page, "body")["notPrevented"] is False and cm_probe(page, "#inp")["notPrevented"] is True,
              "v39 유지: 우클릭 차단(본문) · 입력창 예외")
        check("관리자" not in home_txt, "환자 화면에 '관리자' 문구 0건")
        # 뒤로가기 가드
        page.evaluate("history.back()")
        page.wait_for_timeout(450)
        check("/index.html?mode=iv" in page.url and page.locator("#chips .chip").count() > 0,
              "v39 유지: 뒤로가기 → 같은 환자 화면 유지 (%s)" % page.url)

        # 2) 질문(대화) 화면 스캔
        wait_chips(page)
        click_chip(page, "skin")
        page.wait_for_selector("#bundleBtn:not([hidden])", timeout=5000)
        page.wait_for_timeout(150)
        chat_txt = page.locator("body").inner_text()
        check(forbidden_hits(chat_txt) == [], "질문(대화) 화면: 금지 문구 0건 %s" % forbidden_hits(chat_txt))
        check(raw_hits(page) == [], "질문(대화) 화면: raw i18n 키 0건 (%s)" % raw_hits(page)[:5])
        page.click("#bundleBtn")
        page.wait_for_timeout(1800)
        wait_idle(page)
        click_chip(page, "days")
        click_chip(page, "dry")
        click_chip(page, "none")
        page.wait_for_selector("#bundleBtn:not([hidden])", timeout=10000)
        wait_idle(page)
        page.click("#bundleBtn")
        page.wait_for_selector("#resultView:not([hidden])", timeout=45000)
        page.wait_for_timeout(900)

        # 3) 결과 화면 — 「이 수액으로 비급여 동의서 작성」 단일 액션
        res = page.locator("#resultInner")
        rtxt = res.inner_text()
        check(page.locator("#resultView").is_visible(), "상담 결과 화면 표시")
        check(res.locator(".rec-card").count() == 3, "v34 유지: 추천 수액 3가지 카드")
        check(not [w for w in MIX_WORDS if w in rtxt] and res.locator("[data-mix]").count() == 0,
              "v37 유지: 환자 결과 화면 배합금기 0건")
        check(raw_hits(page) == [], "결과 화면 raw i18n 키 0건 (%s)" % raw_hits(page)[:6])
        check(forbidden_hits(rtxt) == [], "결과 화면: 금지 문구(80mm/PNG/티니프린트/네모닉 등) 0건 %s" % forbidden_hits(rtxt))
        rf = result_forbidden_hits(rtxt)
        check(rf == [], "v41: 결과 화면에 '접수표'/'출력' 문구 0건 %s" % rf)
        rbtns = buttons_in(page, "#resultInner")
        ids = [b["id"] for b in rbtns if b["vis"]]
        check("resultPrint" not in ids and page.locator("#resultPrint").count() == 0 and
              res.locator("[data-x6-print]").count() == 0,
              "v41: 결과 화면 접수표 출력(#resultPrint) 버튼 0건 · data-x6-print 0건")
        x6_btns = [b for b in rbtns if b["x6"] or ("btn--x6" in b["cls"])]
        check(x6_btns == [], "v41: 결과 화면 X6/인쇄 버튼 0건 — %s" % [(b["id"], b["txt"]) for b in x6_btns])
        primary = [b for b in rbtns if b["vis"] and ("btn--primary" in b["cls"] or b["id"] == "openConsent")]
        check(len(primary) == 1 and primary[0]["id"] == "openConsent" and primary[0]["txt"] == "이 수액으로 비급여 동의서 작성",
              "v41: 결과 화면 메인 액션 버튼은 「이 수액으로 비급여 동의서 작성」(#openConsent) 단 1개 — %s" % [(b["id"], b["txt"]) for b in primary])
        ghost_ids = [b["id"] for b in rbtns if b["vis"] and b["id"]]
        check(ghost_ids == ["openConsent", "nextPatient", "openPackagesResult", "seeChat", "copySummary"],
              "v41: 결과 화면 버튼 구성 — 메인 1개 + 보조(다음 환자·프로그램·대화·요약) — %s" % ghost_ids)
        check(page.locator("#openConsent").is_disabled() is True, "v40 유지: 코스 선택 전에는 「비급여 동의서 작성」 잠김")
        check(res.locator("[id*=Print], [id*=print]").count() == 0, "v41: 결과 화면에 인쇄(print) 요소 0건")


        # 패키지(맞춤 수액 프로그램) 화면 — 직접 출력 없음 · 동의서 작성만
        page.click("#openPackagesResult")
        page.wait_for_selector("#packagesModal:not([hidden])", timeout=5000)
        page.wait_for_timeout(300)
        pkg_txt0 = page.locator("#packagesModal .modal__panel").inner_text()
        check(forbidden_hits(pkg_txt0) == [], "패키지 화면(선택 전): 금지 문구 0건 %s" % forbidden_hits(pkg_txt0))
        page.locator("#pkgGrid .pkg-card").first.click()
        page.wait_for_timeout(500)
        pkg_txt = page.locator("#packagesModal .modal__panel").inner_text()
        check(forbidden_hits(pkg_txt) == [] and "접수표" not in pkg_txt and "출력" not in pkg_txt,
              "v41: 패키지 화면 금지 문구·접수표/출력 문구 0건 %s" % forbidden_hits(pkg_txt))
        pbtns = buttons_in(page, "#pkgBar")
        check(page.locator("#pkgPrint").count() == 0 and page.locator("#pkgBar [data-x6-print]").count() == 0,
              "v41: 패키지 바 직접 출력(#pkgPrint) 0건 — %s" % [(b["id"], b["txt"]) for b in pbtns])
        check(any(b["id"] == "pkgConsent" for b in pbtns) and page.locator("#pkgConsent").is_visible(),
              "v41: 패키지 바에는 「동의서 작성」(#pkgConsent)만 — '%s'" % page.locator("#pkgConsent").inner_text().strip())
        before_rd = page.evaluate("() => window.__rdCalls || 0")
        check(page.locator("#pkgBar").get_attribute("data-x6-print") is None, "패키지 바에 data-x6-print 없음")
        page.click("#pkgClear"); page.wait_for_timeout(300)
        page.click("#pkgDone"); page.wait_for_timeout(400)
        check(page.evaluate("() => window.__rdCalls || 0") == before_rd and len(downloads) == 0,
              "패키지 화면에서 X6 호출·다운로드 0건")

        # 4) 추천 카드 선택 → 「이 수액으로 비급여 동의서 작성」 → 서명 화면
        res.locator(".rec-card").first.click()
        page.wait_for_timeout(450)
        check(page.locator("#openConsent").is_disabled() is False, "추천 카드 선택 후: 「비급여 동의서 작성」 활성")

        # 산출물 1 — 결과 화면(선택 후 · 메인 액션 「이 수액으로 비급여 동의서 작성」 하나)
        page.evaluate("() => { const b = document.querySelector('#openConsent'); if (b && b.scrollIntoView) b.scrollIntoView({ block: 'start' }); }")
        page.wait_for_timeout(400)
        shot1 = DOWN / "iv_v41_result_single_consent_btn_mobile.png"
        page.screenshot(path=str(shot1))
        w1, h1 = png_size(shot1)
        check(shot1.exists() and shot1.stat().st_size > 20000 and w1 == 390 and h1 == 844,
              "산출물 downloads/iv_v41_result_single_consent_btn_mobile.png 저장 (%sx%s · %d bytes)" % (w1, h1, shot1.stat().st_size if shot1.exists() else 0))
        inview = page.evaluate("""() => { const r = document.querySelector('#openConsent').getBoundingClientRect();
          return r.top >= 0 && r.bottom <= window.innerHeight; }""")
        check(inview is True, "산출물 1: 「이 수액으로 비급여 동의서 작성」 버튼이 화면 안에 보임")
        check(page.locator("#openConsent").is_disabled() is False, "산출물 1: 「이 수액으로 비급여 동의서 작성」 버튼 활성(선택 후)")

        page.click("#openConsent")
        page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
        page.wait_for_timeout(400)
        check(page.locator("#consentDone").is_hidden(), "동의서 모달: 서명 화면(#consentDone 숨김)")
        cbtns = buttons_in(page, "#consentModal .consent__acts")
        check([b["id"] for b in cbtns] == ["consentConfirm", "consentClose2"] and
              [b["txt"] for b in cbtns] == ["확인", "닫기"],
              "v41: 동의서 서명 화면 버튼은 「확인」·「닫기」 둘뿐 — %s" % [(b["id"], b["txt"]) for b in cbtns])
        check(page.locator("#consentPrint").count() == 0 and page.locator("#consentPng").count() == 0,
              "v41: #consentPrint(원내 보관용 인쇄)·#consentPng(이미지로 저장) 0건")
        check(page.locator("#consentModal [data-x6-print]").count() == 0, "서명 화면에는 출력 버튼 없음(data-x6-print 0)")
        modal_txt = page.locator("#consentModal").inner_text()
        check(forbidden_hits(modal_txt) == [], "v41: 동의서 서명 화면 금지 문구 0건 %s" % forbidden_hits(modal_txt))
        check("접수표" not in modal_txt and "출력" not in modal_txt, "v41: 서명 화면에 접수표/출력 문구 0건")
        check(page.locator("#consentLead").inner_text() == "아래 내용을 확인하고 성명 입력·서명 후 「확인」을 눌러 주세요.",
              "v41: 동의서 안내문이 「확인」 안내로 정리 — '%s'" % page.locator("#consentLead").inner_text())
        check(page.locator("#consentNameHint").inner_text() == "성명과 서명은 이 태블릿 밖으로 전송되지 않아요.",
              "문구: '성명과 서명은 이 태블릿 밖으로 전송되지 않아요.' 유지")

        # 산출물 2 — 동의서 서명 화면(확인 + 닫기만)
        page.evaluate("() => { const b = document.querySelector('#consentConfirm'); if (b && b.scrollIntoView) b.scrollIntoView({ block: 'center' }); }")
        page.wait_for_timeout(450)
        shot2 = DOWN / "iv_v41_consent_form_clean_mobile.png"
        page.screenshot(path=str(shot2))
        w2, h2 = png_size(shot2)
        check(shot2.exists() and shot2.stat().st_size > 20000 and w2 == 390 and h2 == 844,
              "산출물 downloads/iv_v41_consent_form_clean_mobile.png 저장 (%sx%s · %d bytes)" % (w2, h2, shot2.stat().st_size if shot2.exists() else 0))
        inview2 = page.evaluate("""() => { const a = document.querySelector('#consentConfirm').getBoundingClientRect();
          const b = document.querySelector('#consentClose2').getBoundingClientRect();
          return a.top >= 0 && b.bottom <= window.innerHeight; }""")
        check(inview2 is True, "산출물 2: 확인·닫기 버튼이 화면 안에 보임")

        # 5) 입력·서명 → 확인 → 실제 저장 검증 → 완료 배지 → 큰 블루투스 출력
        fill_sign(page, "홍길동")
        check(page.locator("#consentSaveErr").is_hidden(), "확인 전: 저장 실패 경고 숨김")
        page.click("#consentConfirm")
        page.wait_for_timeout(1300)
        check(page.locator("#consentDone").is_visible(), "v41: 확인 → 완료 화면(#consentDone) 표시")
        check(page.locator("#consentSaveErr").is_hidden(), "저장 성공: 실패 경고 숨김")
        badge_txt = page.locator("#consentDone").inner_text()
        check("동의서 저장 완료" in badge_txt and "동의서가 저장되었어요" in badge_txt,
              "v41: 저장 검증 후에만 「동의서 저장 완료」 배지·완료 화면")
        check(forbidden_hits(badge_txt) == [] and "접수표" not in page.locator("#consentLead").inner_text(),
              "동의서 완료 화면 금지 문구 0건 %s" % forbidden_hits(badge_txt))
        # (a) 저장소 API 로 확인
        rows = store_list(page)
        check(len(rows) == 1 and rows[0].get("patientName") == "홍길동" and rows[0].get("signatureDataUrl", "").startswith("data:image/png"),
              "v41: 확인 직후 태블릿 보관함(IVCONSENT_STORE.list) 1건 — 성명·서명 저장 (%s건)" % len(rows))
        # (b) IndexedDB 원본을 직접 읽어 실제 기록 확인
        raw = idb_rows(page)
        check(len(raw) == 1 and raw[0].get("patientName") == "홍길동" and raw[0].get("sig") is True,
              "v41: IndexedDB(iv-care-consent-db/consents) 원본에 실제 기록됨 — %s" % raw)
        backend = page.evaluate("() => window.IVCONSENT_STORE.backend()")
        check(backend == "indexeddb", "저장 백엔드: %s" % backend)
        # (c) 완료 화면 큰 블루투스 출력 버튼
        geo = page.evaluate("""() => { const b=document.querySelector('#consentBigPrint'); const r=b.getBoundingClientRect(); const cs=getComputedStyle(b);
          return { h:Math.round(r.height), w:Math.round(r.width), vw:window.innerWidth, fs:parseFloat(cs.fontSize), fw:parseInt(cs.fontWeight,10),
                   txt:b.innerText.replace(/\\n/g,' ').replace(/\\s+/g,' ').trim(), dis:b.disabled, x6:b.getAttribute('data-x6-print'), has58:b.hasAttribute('data-consent-58') }; }""")
        check("블루투스 출력" in geo["txt"] and geo["x6"] == "plan" and geo["has58"] is False,
              "v40 유지: 완료 화면 큰 버튼 '🖨️ 블루투스 출력' · data-x6-print=plan — '%s'" % geo["txt"])
        check(geo["h"] >= 78 and geo["w"] >= geo["vw"] * 0.9 and geo["fs"] >= 22 and geo["fw"] >= 700 and geo["dis"] is False,
              "큰 출력 버튼 풀폭 %d×%dpx · 글자 %.1fpx 굵기 %d · 활성" % (geo["w"], geo["h"], geo["fs"], geo["fw"]))
        before = page.evaluate("() => window.__rdCalls || 0")
        page.click("#consentBigPrint")
        page.wait_for_timeout(900)
        check(page.evaluate("() => window.__rdCalls || 0") == before + 1,
              "완료 화면 큰 「블루투스 출력」 클릭 → X6 직출력 경로 호출(requestDevice)")
        check(len(downloads) == 0, "큰 버튼 클릭 → 다운로드 0건(v40 유지)")
        xs = page.evaluate("() => window.X6BLE.getState()")
        check(xs.get("density") == "normal" and xs.get("errorCode") == "cancelled",
              "X6 진하기 normal 고정 · 선택 취소는 조용히")
        check(re.sub(r"\s+", " ", page.locator("#consentBigPrint").inner_text()).strip() == "🖨️ 블루투스 출력",
              "큰 버튼 라벨 원복 '🖨️ 블루투스 출력'")

        # 다음 환자 → 보관함은 그대로(영속)
        page.click("#consentDoneNext")
        page.wait_for_timeout(700)
        check(page.locator("#consentModal").is_hidden(), "다음 환자 → 동의서 모달 닫힘")
        check(page.evaluate("() => true") and len(store_list(page)) == 1, "다음 환자 후에도 보관함 1건 유지(영속 저장)")
        check(errs == [], "K 콘솔/페이지 에러 0건 (%s)" % errs[:3])
        ctx.close()
    finally:
        httpd.shutdown()


# ---------------------------------------------------------------------------
# S. 저장 실패 — 완료 금지 · 경고 + 다시 시도
# ---------------------------------------------------------------------------
def part_s_storage_fail(browser):
    print("\n== S. 저장 실패 — (1) 검증 없는 ok 응답 (2) 저장 예외 (3) IDB put+localStorage 실제 차단 → 완료 금지 · 경고 · 재시도")
    SITE["offline"] = False
    SITE["files"] = blank_config(state_now())
    httpd, base = start_server()
    try:
        ctx, page, errs = new_ctx(browser, init=BT_CANCEL_JS)

        def prep(name):
            """새 동의서 서명 화면까지: 새로고침 → 상담 → 추천 선택 → 비급여 동의서 작성 → 입력·서명."""
            page.goto(base + "/index.html?mode=iv", wait_until="load")
            wait_chips(page)
            open_consent_form(page)
            fill_sign(page, name)
            check(page.locator("#consentDone").is_hidden() and page.locator("#consentSaveErr").is_hidden(),
                  "S(%s) 준비: 서명 화면 · 완료/경고 숨김" % name)

        # (1) verified 없는 ok 응답 — "실제 기록 확인" 없이는 완료 금지
        prep("가검증")
        page.evaluate("""() => { window.__origSave = window.IVCONSENT_STORE.save;
          window.IVCONSENT_STORE.save = function () { return Promise.resolve({ ok: true }); }; }""")
        page.click("#consentConfirm")
        page.wait_for_timeout(700)
        check(page.locator("#consentDone").is_hidden(), "S1: verified 없는 ok 응답 → 완료 화면 안 뜸")
        check(page.locator("#consentSaveErr").is_visible(), "S1: 저장 실패 경고(#consentSaveErr) 표시")
        check(page.locator("#consentDone").is_hidden() and
              page.evaluate("() => { const d = document.querySelector('#consentDone'); return d.hidden || getComputedStyle(d).display === 'none'; }"),
              "S1: 완료 배지('동의서 저장 완료') 영역이 저장 전에는 숨겨져 있음")
        etxt = page.locator("#consentSaveErr").inner_text()
        check("⚠️" in etxt and "저장하지 못했어요" in etxt and "다시 시도" in etxt,
              "S1: 경고 문구에 ⚠️·저장하지 못했어요·다시 시도 안내 — '%s'" % etxt[:70].replace("\n", " "))
        check("저장되지 않았어요" in etxt, "S1: '저장되지 않았어요' 명시")
        check(page.locator("#consentRetry").is_visible() and "다시 시도" in page.locator("#consentRetry").inner_text(),
              "S1: 다시 시도 버튼(#consentRetry) 표시")
        check(page.locator("#toast").is_visible() and "저장하지 못했어요" in page.locator("#toast").inner_text(),
              "S1: 토스트 '태블릿에 저장하지 못했어요' 표시")
        check(len(store_list(page)) == 0 and len(idb_rows(page)) == 0, "S1: 보관함·IndexedDB 0건(저장 안 됨)")
        # 복구 후 다시 시도 → 성공
        page.evaluate("() => { window.IVCONSENT_STORE.save = window.__origSave; }")
        page.click("#consentRetry")
        page.wait_for_timeout(1300)
        check(page.locator("#consentDone").is_visible() and page.locator("#consentSaveErr").is_hidden(),
              "S1: 다시 시도 → 검증 저장 성공 → 완료 화면 · 경고 숨김")
        rows = store_list(page)
        check(len(rows) == 1 and rows[0].get("patientName") == "가검증", "S1: 다시 시도 후 보관함 1건('가검증')")
        check(len(idb_rows(page)) == 1, "S1: IndexedDB 원본에도 1건")

        # (2) 저장 예외(reject)
        prep("나오류")
        page.evaluate("""() => {
          window.__origSave2 = window.IVCONSENT_STORE.save;
          window.IVCONSENT_STORE.save = function () {
            var e = new Error('QuotaExceededError'); e.name = 'QuotaExceededError';
            return Promise.reject(e);
          };
        }""")
        page.click("#consentConfirm")
        page.wait_for_timeout(700)
        check(page.locator("#consentDone").is_hidden() and page.locator("#consentSaveErr").is_visible(),
              "S2: CSTORE.save reject(QuotaExceededError) → 완료 화면 금지 · 경고 표시")
        check(len(store_list(page)) == 1, "S2: 보관함은 1건 그대로(새 동의서 저장 안 됨)")
        page.evaluate("() => { window.IVCONSENT_STORE.save = window.__origSave2; }")
        page.click("#consentRetry")
        page.wait_for_timeout(1300)
        check(page.locator("#consentDone").is_visible() and page.locator("#consentSaveErr").is_hidden(),
              "S2: 다시 시도 → 성공 · 경고 숨김")
        rows2 = store_list(page)
        check(len(rows2) == 2 and any(r.get("patientName") == "나오류" for r in rows2),
              "S2: 보관함 2건 · '나오류' 저장됨")

        # (3) 실제 차단 — IndexedDB put + localStorage.setItem 모두 throw (용량 초과·시크릿 모드 모사)
        prep("다실패")
        page.evaluate("""() => {
          window.__origPut = IDBObjectStore.prototype.put;
          window.__origSetItem = Storage.prototype.setItem;
          IDBObjectStore.prototype.put = function () { throw new DOMException('QuotaExceededError', 'QuotaExceededError'); };
          Storage.prototype.setItem = function () { throw new DOMException('QuotaExceededError', 'QuotaExceededError'); };
        }""")
        page.click("#consentConfirm")
        page.wait_for_timeout(900)
        check(page.locator("#consentDone").is_hidden(), "S3: IndexedDB·localStorage 모두 실패 → 완료 화면 안 뜸")
        check(page.locator("#consentSaveErr").is_visible(), "S3: 저장 실패 경고 표시")
        check(page.locator("#consentRetry").is_visible(), "S3: 다시 시도 버튼 표시")
        check(len(store_list(page)) == 2 and len(idb_rows(page)) == 2, "S3: 보관함 2건 그대로(실패한 동의서 기록 안 됨)")
        # 복구 후 재시도 → 성공
        page.evaluate("""() => {
          IDBObjectStore.prototype.put = window.__origPut;
          Storage.prototype.setItem = window.__origSetItem;
        }""")
        page.click("#consentRetry")
        page.wait_for_timeout(1400)
        check(page.locator("#consentDone").is_visible() and page.locator("#consentSaveErr").is_hidden(),
              "S3: 저장소 복구 후 다시 시도 → 검증 저장 성공 · 완료 화면")
        rows3 = store_list(page)
        check(len(rows3) == 3 and any(r.get("patientName") == "다실패" for r in rows3),
              "S3: 보관함 3건 · '다실패' 실제 저장")
        check(len(idb_rows(page)) == 3, "S3: IndexedDB 원본 3건")
        check(errs == [], "S 콘솔/페이지 에러 0건 (%s)" % errs[:3])
        ctx.close()
    finally:
        httpd.shutdown()


# ---------------------------------------------------------------------------
# R. admin.html 동의서 보관함 — 환자 화면 저장분이 보관함에 보인다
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


def part_r_admin_archive(browser):
    print("\n== R. admin.html 동의서 보관함 — 환자 화면에서 저장한 동의서가 직원 보관함에 보이고 보기/인쇄가 열린다")
    SITE["offline"] = False
    SITE_BACKUP = SITE["files"]
    httpd, base = start_server()
    try:
        # 1) 환자 화면(같은 컨텍스트·같은 origin)에서 동의서 저장 — 원격 설정 없는 config
        SITE["files"] = blank_config(state_now())
        ctx = browser.new_context(viewport={"width": 390, "height": 844})
        ctx.add_init_script(BT_CANCEL_JS)
        page = ctx.new_page()
        errs = []
        page.on("console", lambda m: errs.append("CONSOLE " + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)))
        page.goto(base + "/index.html?mode=iv", wait_until="load")
        wait_chips(page)
        open_consent_form(page)
        fill_sign(page, "김보관")
        page.click("#consentConfirm")
        page.wait_for_timeout(1300)
        check(page.locator("#consentDone").is_visible(), "R: 환자 화면 동의서 확인 → 완료 화면")
        rows = store_list(page)
        check(len(rows) == 1 and rows[0].get("patientName") == "김보관", "R: 환자 화면에서 1건 저장(김보관)")
        course_saved = rows[0].get("courseName", "") if rows else ""
        check(bool(course_saved), "R: 저장 항목에 코스명 있음 — '%s'" % course_saved)

        # 2) admin.html — 같은 컨텍스트의 새 탭, 로그인용 mock 동기화 URL
        files = state_now()
        files["config.js"] = b"window.IVC_CONFIG = { syncUrl: 'https://script.google.com/macros/s/MOCK/exec' };\n"
        SITE["files"] = files
        mock = MockApi()
        ctx.route("**/script.google.com/**", mock.handle)
        ap = ctx.new_page()
        aerrs = []
        ap.on("console", lambda m: aerrs.append("CONSOLE " + m.text) if m.type == "error" else None)
        ap.on("pageerror", lambda e: aerrs.append("PAGEERR " + str(e)))
        ap.on("dialog", lambda d: d.accept())
        ap.goto(base + "/admin.html", wait_until="load")
        ap.wait_for_selector("#loginView:not([hidden])", timeout=15000)
        ap.fill("#loginId", "soomedicare")
        ap.fill("#loginPassword", "owner-pw")
        ap.click("#loginBtn")
        ap.wait_for_selector("#editorView:not([hidden])", timeout=15000)
        ap.wait_for_selector("#archiveList .arch-item", timeout=10000)
        ap.wait_for_timeout(400)

        al = ap.locator("#archiveList")
        alt = al.inner_text()
        check(al.locator(".arch-item").count() == 1, "R: admin.html 로그인 후 #archiveList 에 1건 (.arch-item)")
        check("김보관" in alt, "R: 보관함 목록에 환자 성명 '김보관' 표시 — '%s'" % alt.replace("\n", " ")[:90])
        check(course_saved and course_saved in alt, "R: 보관함 항목에 코스명 '%s' 표시" % course_saved)
        check(al.locator('.arch-item__sig img').count() == 1 and
              (al.locator('.arch-item__sig img').get_attribute("src") or "").startswith("data:image/png"),
              "R: 보관함 항목에 서명 이미지 표시")
        arch_txt = ap.locator("#archiveSection").inner_text()
        staff_forbid = [w for w in ["80mm", "80 mm", "A4/80", "원내 보관용 인쇄", "티니프린트", "Tiny Print", "네모닉", "Nemonic"] if w in arch_txt]
        check(staff_forbid == [], "R: admin 보관함에 80mm·원내 보관용 인쇄·티니프린트·네모닉 0건 %s (직원용 'PNG 저장' 버튼은 유지)" % staff_forbid)
        check("PNG 저장" in arch_txt, "R: 직원용 보관함 항목에 'PNG 저장' 버튼 유지")

        # 산출물 — 직원용 동의서 보관함 목록(모바일 폭 390×844)
        shot = DOWN / "iv_v41_admin_archive_mobile.png"
        ap.set_viewport_size({"width": 390, "height": 844})
        ap.wait_for_timeout(400)
        ap.evaluate("() => { const e = document.querySelector('#archiveSection'); if (e && e.scrollIntoView) e.scrollIntoView({ block: 'start' }); }")
        ap.wait_for_timeout(300)
        ap.screenshot(path=str(shot))
        ws, hs = png_size(shot)
        check(shot.exists() and ws == 390 and hs == 844, "산출물 downloads/iv_v41_admin_archive_mobile.png 저장 (%sx%s)" % (ws, hs))

        # 보기/인쇄 모달 — 성명·서명 문서 표시 · 직원용 인쇄(A4)·PNG 저장 버튼 유지
        al.locator('button[data-act="view"]').first.click()
        ap.wait_for_selector("#archiveModal:not([hidden])", timeout=5000)
        ap.wait_for_timeout(300)
        doc_txt = ap.locator("#archiveDoc").inner_text()
        check("김보관" in doc_txt and "비급여 치료 동의서" in doc_txt, "R: 보기/인쇄 모달에 동의서 문서·성명 표시")
        check(ap.locator("#archiveModalPrint").inner_text().strip() == "인쇄 (A4)" and ap.locator("#archiveModalPng").is_visible(),
              "R: 직원용 인쇄(A4) 버튼과 PNG 저장 버튼 유지(직원 화면 기능 보존)")
        check(ap.locator("#archiveModalPrint").is_visible(), "R: 보기 모달 인쇄 버튼 보임")
        ap.click("#archiveModalClose2")
        ap.wait_for_timeout(300)
        check(errs == [] and aerrs == [], "R: 환자·admin 콘솔/페이지 에러 0건 (%s / %s)" % (errs[:2], aerrs[:2]))
        ctx.close()
    finally:
        SITE["files"] = SITE_BACKUP
        httpd.shutdown()


# ---------------------------------------------------------------------------
# P. 개인정보 — 성명·서명 외부 전송 0
# ---------------------------------------------------------------------------
def part_p_privacy(browser):
    print("\n== P. 개인정보 — '성명과 서명은 이 태블릿 밖으로 전송되지 않아요.' 문구와 실제 동작 일치")
    SITE["offline"] = False
    SITE_BACKUP = SITE["files"]
    httpd, base = start_server()
    reqs = []

    def mock_sync(route):
        req = route.request
        reqs.append({"method": req.method, "url": req.url, "body": req.post_data or ""})
        q = urllib.parse.parse_qs(urllib.parse.urlparse(req.url).query)
        if req.method == "GET" and (q.get("action") or [""])[0] == "getConfig":
            route.fulfill(status=200, content_type="application/json",
                          headers={"Access-Control-Allow-Origin": "*"},
                          body=json.dumps({"ok": True, "clinic": "default", "data": None, "version": 0}))
            return
        route.fulfill(status=200, content_type="application/json",
                      headers={"Access-Control-Allow-Origin": "*"}, body=json.dumps({"ok": True}))
    try:
        files = state_now()
        files["config.js"] = b"window.IVC_CONFIG = { syncUrl: 'https://script.google.com/macros/s/MOCK/exec' };\n"
        SITE["files"] = files
        ctx, page, errs = new_ctx(browser, init=BT_CANCEL_JS)
        ctx.route("**/script.google.com/**", mock_sync)
        page.goto(base + "/index.html?mode=iv", wait_until="load")
        wait_chips(page)
        open_consent_form(page)          # 결과 화면(익명 통계 전송 포함) → 동의서 서명 화면
        logstat = [r for r in reqs if '"logStat"' in r["body"] or "logStat" in r["body"]]
        check(len(logstat) >= 1, "P: 결과 화면에서 익명 통계(logStat) 1건 전송 (원격 동기화 모의) — %d건" % len(logstat))
        if logstat:
            try:
                payload = json.loads(logstat[-1]["body"])
            except Exception:  # noqa: BLE001
                payload = {}
            keys = set(payload.keys())
            check(not (keys & {"patientName", "name", "signature", "signatureDataUrl", "birth", "phone"}),
                  "P: logStat payload 에 성명·서명 등 개인정보 키 없음 — %s" % sorted(keys))
            check("홍길동" not in logstat[-1]["body"], "P: logStat body 에 환자 성명 없음")
        check(page.locator("#consentNameHint").inner_text() == "성명과 서명은 이 태블릿 밖으로 전송되지 않아요.",
              "P: 화면 문구 '성명과 서명은 이 태블릿 밖으로 전송되지 않아요.'")
        reqs.clear()
        fill_sign(page, "홍길동")
        page.click("#consentConfirm")
        page.wait_for_timeout(1300)
        check(page.locator("#consentDone").is_visible(), "P: 확인 → 저장 완료 화면")
        check(len(reqs) == 0, "P: 확인(서명→저장→완료) 처리 중 외부 요청 0건 — %s" % [(r["method"], r["url"][:50]) for r in reqs[:3]])
        rows = store_list(page)
        sig = rows[0].get("signatureDataUrl", "") if rows else ""
        check(len(rows) == 1 and rows[0].get("patientName") == "홍길동" and sig.startswith("data:image/png"),
              "P: 성명·서명은 이 태블릿 IndexedDB 보관함에만 저장")
        check(all("홍길동" not in (r["url"] + r["body"]) and "data:image/png" not in (r["url"] + r["body"]) for r in reqs),
              "P: 어떤 요청에도 성명·서명 데이터 없음")
        # 큰 버튼(블루투스 출력) 클릭도 외부 요청 없음
        page.click("#consentBigPrint")
        page.wait_for_timeout(800)
        check(len(reqs) == 0, "P: 큰 「블루투스 출력」 클릭에도 외부 요청 0건(X6 BLE 로컬 전송)")
        check(errs == [], "P 콘솔/페이지 에러 0건 (%s)" % errs[:3])
        ctx.close()
    finally:
        SITE["files"] = SITE_BACKUP
        httpd.shutdown()


# ---------------------------------------------------------------------------
# C. 사전문진 결과(단순 안내 화면) — 접수표 출력 1개 유지
# ---------------------------------------------------------------------------
def part_c_check(browser):
    print("\n== C. 사전문진 결과(수액 코스·동의서 흐름 없는 단순 안내 화면) — 접수표 출력 1개 유지 · 금지 문구 0")
    SITE["offline"] = False
    SITE["files"] = blank_config(state_now())
    httpd, base = start_server()
    try:
        ctx, page, errs = new_ctx(browser, init=BT_CANCEL_JS, viewport={"width": 390, "height": 844})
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
        check(page.locator("#checkView .check-sum").count() > 0, "C: 사전문진 결과 화면 표시")
        cbtns = buttons_in(page, "#checkView .check-acts")
        print_btns = [b for b in cbtns if b["x6"]]
        check(len(cbtns) == 4 and [b["id"] for b in cbtns] == ["checkNextPatient", "checkResultPrint", "checkCopy", "checkHome"],
              "C: 사전문진 결과 — 다음 환자·접수표 출력·요약 복사·처음으로 — %s" % [(b["id"], b["txt"]) for b in cbtns])
        check(len(print_btns) == 1 and print_btns[0]["id"] == "checkResultPrint" and print_btns[0]["txt"] == "🖨️ 접수표 출력",
              "C: 사전문진 결과 출력 버튼은 #checkResultPrint 1개(수액 코스·동의서 흐름 없음 — 문맥상 유지) — %s" % [(b["id"], b["txt"]) for b in print_btns])
        ctxt = page.locator("#checkView").inner_text()
        check(forbidden_hits(ctxt) == [], "C: 사전문진 결과 화면 금지 문구 0건 %s" % forbidden_hits(ctxt))
        check(raw_hits(page) == [], "C: 사전문진 결과 raw i18n 키 0건 (%s)" % raw_hits(page)[:5])
        before = page.evaluate("() => window.__rdCalls || 0")
        page.click("#checkResultPrint")
        page.wait_for_timeout(800)
        check(page.evaluate("() => window.__rdCalls || 0") == before + 1, "C: 사전문진 결과 접수표 출력 → X6 직출력 경로 호출")
        check(errs == [], "C 콘솔/페이지 에러 0건 (%s)" % errs[:3])
        ctx.close()
    finally:
        httpd.shutdown()


# ---------------------------------------------------------------------------
# G. admin.html 회귀
# ---------------------------------------------------------------------------
def part_g_admin(browser):
    print("\n== G. admin.html 회귀 — #kioskGuide 안드로이드만 · 58mm 고정 · #cfgMixHint · 직원용 보관함 인쇄 유지")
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
        check(page.locator("#kioskGuide").is_visible() is False, "G: 로그인 전에는 #kioskGuide 보이지 않음")
        page.fill("#loginId", "soomedicare")
        page.fill("#loginPassword", "owner-pw")
        page.click("#loginBtn")
        page.wait_for_selector("#editorView:not([hidden])", timeout=15000)
        page.wait_for_timeout(700)

        g = page.locator("#kioskGuide")
        check(g.count() == 1 and g.is_visible(), "G: 로그인 후 #kioskGuide 카드 표시")
        gt = g.inner_text()
        check("태블릿 키오스크 잠금 가이드" in gt and "안드로이드" in page.locator("#kioskAndroid").inner_text(),
              "G: v40 유지 — 키오스크 가이드 안드로이드 절")
        check(page.locator("#kioskIpad").count() == 0 and "아이패드" not in gt, "G: 아이패드 절 0건")
        pf = page.locator("#cfgPaperField")
        pft = pf.inner_text() if pf.count() else ""
        check(pf.count() == 1 and "58mm 고정" in pft and page.locator("#cfgPaper").count() == 0,
              "G: v38 유지 — 접수표 용지 58mm 고정 표시")
        check(page.locator("#cfgMixHint").count() == 1, "G: v38 유지 — #cfgMixHint")
        adm_txt = page.locator("body").inner_text()
        check(forbidden_hits(adm_txt) == [] and "80mm" not in adm_txt, "G: admin 화면에 80mm·티니프린트 등 금지 문구 0건 %s" % forbidden_hits(adm_txt))
        check(page.locator("#archiveModalPrint").count() == 1 and page.locator("#archiveModalPng").count() == 1,
              "G: 직원용 보관함 인쇄(A4)·PNG 저장 버튼 유지")
        check(errs == [], "G: admin 콘솔/페이지 에러 0건 (%s)" % errs[:3])
        ctx.close()
    finally:
        SITE["files"] = SITE_BACKUP
        httpd.shutdown()


def main():
    only = set(x.strip().upper() for x in os.environ.get("V41_PARTS", "").split(",") if x.strip())

    def want(k):
        return (not only) or (k in only)

    if want("A"):
        part_a_static()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        if want("E"):
            part_e_i18n(browser)
        if want("B"):
            part_b_upgrade(browser)
        if want("K"):
            part_k_mobile(browser)
        if want("S"):
            part_s_storage_fail(browser)
        if want("R"):
            part_r_admin_archive(browser)
        if want("P"):
            part_p_privacy(browser)
        if want("C"):
            part_c_check(browser)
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
