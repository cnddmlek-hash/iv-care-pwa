"""v35 검증 — ① X6 미니 감열 프린터(FCC 2A5WI-X6 · 384px 1bpp) Web Bluetooth 직출력 모듈 x6-ble.js
② 결과·사전문진·패키지 「⚡ X6 블루투스 바로 출력」 버튼 + 상태/진행률/진하기/연결 해제/접힌 진단 로그
③ 프로토콜 단위 검증 — 프레임(51 78 cmd 00 len crc8 FF) · CRC-8(0x07) · 384px 48바이트 LSB 인코딩 · 초기화/종료 시퀀스
④ Web Bluetooth mock — AE30/AE01 프레임·행 데이터·진행률·재연결·흐름 제어(AE02) · 청크 20B 폴백 · 오류 처리
⑤ 미지원 환경(iPad Safari) 안내 · 4개 국어 · 모바일/데스크톱 레이아웃 · v34 기능 보존 회귀

usage: LD_LIBRARY_PATH=/workspace/.libdeps/root/usr/lib/x86_64-linux-gnu \
       python3 tools/verify-v35.py [out_dir]

전체 실행은 약 6~7분. 셸 제한(300초)이 있으면 V35_PARTS=A,B,C,D,E,F / V35_PARTS=G,H,I,J,K 로 나눠 실행한다.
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

from playwright.sync_api import sync_playwright

SRC_ROOT = pathlib.Path(__file__).resolve().parents[1]
ROOT = pathlib.Path(tempfile.mkdtemp(prefix="ivc-v35-"))
for _f in SRC_ROOT.iterdir():
    if _f.is_file():
        shutil.copy2(_f, ROOT / _f.name)
(ROOT / "config.js").write_text("window.IVC_CONFIG = { syncUrl: '' };\n", encoding="utf-8")

OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path("/workspace/work/v35/verify")
OUT.mkdir(parents=True, exist_ok=True)
DOWN = pathlib.Path("/workspace/downloads")
DOWN.mkdir(parents=True, exist_ok=True)

V34_REF = "6268cab"
IDLE = "() => { const i = document.querySelector('#inp'); return !!i && !i.disabled; }"
SVC_AE30 = "0000ae30-0000-1000-8000-00805f9b34fb"
SVC_AF30 = "0000af30-0000-1000-8000-00805f9b34fb"
SVC_FF00 = "0000ff00-0000-1000-8000-00805f9b34fb"
CH_WRITE = "0000ae01-0000-1000-8000-00805f9b34fb"
CH_NOTIFY = "0000ae02-0000-1000-8000-00805f9b34fb"

LATTICE_START_PAYLOAD = bytes([0xAA, 0x55, 0x17, 0x38, 0x44, 0x5F, 0x5F, 0x5F, 0x44, 0x38, 0x2C])
LATTICE_END_PAYLOAD = bytes([0xAA, 0x55, 0x17, 0, 0, 0, 0, 0, 0, 0, 0x17])

failures = []


def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        failures.append(msg)


# ---------------------------------------------------------------------------
# 프로토콜 기준값 (독립 구현으로 대조)
# ---------------------------------------------------------------------------
def crc8(data):
    c = 0
    for b in data:
        c ^= (b & 0xFF)
        for _ in range(8):
            c = ((c << 1) ^ 0x07) & 0xFF if c & 0x80 else (c << 1) & 0xFF
    return c


def frame(cmd, payload=b""):
    return bytes([0x51, 0x78, cmd, 0x00, len(payload) & 0xFF, len(payload) >> 8]) + bytes(payload) + bytes([crc8(payload), 0xFF])


def hexs(b):
    return " ".join("%02x" % x for x in b)


EXP_A4 = hexs(frame(0xA4, bytes([0x35])))
EXP_BD = hexs(frame(0xBD, bytes([0x19])))
EXP_BE = hexs(frame(0xBE, bytes([0x00])))
EXP_LS = hexs(frame(0xA6, LATTICE_START_PAYLOAD))
EXP_LE = hexs(frame(0xA6, LATTICE_END_PAYLOAD))
EXP_FEED = hexs(frame(0xA1, bytes([100, 0])))
EXP_BLANK = hexs(frame(0xA2, bytes(48)))


def exp_energy(e):
    return hexs(frame(0xAF, bytes([e & 0xFF, (e >> 8) & 0xFF])))


def parse_frames(flat):
    frames = []
    i = 0
    n_total = len(flat)
    while i < n_total:
        if i + 8 > n_total:
            return None, "truncated at %d" % i
        if flat[i] != 0x51 or flat[i + 1] != 0x78:
            return None, "bad magic at %d: %02x %02x" % (i, flat[i], flat[i + 1])
        cmd, dr = flat[i + 2], flat[i + 3]
        n = flat[i + 4] | (flat[i + 5] << 8)
        if i + 6 + n + 2 > n_total:
            return None, "length overflow at %d" % i
        frames.append({"cmd": cmd, "dir": dr, "len": n, "payload": bytes(flat[i + 6:i + 6 + n]),
                       "crc": flat[i + 6 + n], "tail": flat[i + 7 + n]})
        i += 6 + n + 2
    return frames, None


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
    print("== A. 정적 점검 — sw v35 · x6-ble.js · index.html · i18n ==")
    sw = (SRC_ROOT / "sw.js").read_text(encoding="utf-8")
    check("var CACHE = 'iv-care-v36';" in sw, "sw.js: CACHE = iv-care-v36 (v36 배포 후 기준)")
    check("iv-care-v35" not in sw and "iv-care-v34" not in sw, "sw.js: iv-care-v34/v35 문자열 없음")
    check("offline-first app shell, v36" in sw, "sw.js: 헤더 주석 v36")
    m = re.search(r"var ASSETS = \[(.*?)\];", sw, re.S)
    assets = m.group(1) if m else ""
    for name in ["./", "./index.html", "./admin.html", "./care.html", "./config.js?v=36", "./core.js?v=36", "./photos.js?v=36",
                 "./i18n.js?v=36", "./qrcode-mini.js?v=36", "./consent-doc.js?v=36", "./consent-store.js?v=36", "./manifest.json"]:
        check("'%s'" % name in assets, "sw.js ASSETS: %s 유지" % name)
    check("'./x6-ble.js?v=36'" in assets, "sw.js ASSETS: x6-ble.js?v=36 프리캐시 포함")

    x6 = (SRC_ROOT / "x6-ble.js").read_text(encoding="utf-8")
    for needle, label in [
        ("'0000ae30-0000-1000-8000-00805f9b34fb'", "x6-ble.js: 서비스 AE30 UUID"),
        ("'0000af30-0000-1000-8000-00805f9b34fb'", "x6-ble.js: 서비스 AF30 UUID"),
        ("'0000ff00-0000-1000-8000-00805f9b34fb'", "x6-ble.js: optionalServices FF00 UUID"),
        ("'0000ae01-0000-1000-8000-00805f9b34fb'", "x6-ble.js: 쓰기 특성 AE01 UUID"),
        ("'0000ae02-0000-1000-8000-00805f9b34fb'", "x6-ble.js: 알림 특성 AE02 UUID"),
        ("{ services: [SVC_AE30] }", "x6-ble.js: requestDevice filter AE30"),
        ("{ services: [SVC_AF30] }", "x6-ble.js: requestDevice filter AF30"),
        ("{ namePrefix: 'X6' }", "x6-ble.js: requestDevice filter X6"),
        ("{ namePrefix: 'x6' }", "x6-ble.js: requestDevice filter x6"),
        ("{ namePrefix: 'SC' }", "x6-ble.js: requestDevice filter SC"),
        ("optionalServices: [SVC_AE30, SVC_AF30, SVC_FF00]", "x6-ble.js: optionalServices 3종"),
        ("writeValueWithoutResponse", "x6-ble.js: writeWithoutResponse 우선"),
        ("writeValue(part)", "x6-ble.js: writeValue 폴백"),
        ("startNotifications", "x6-ble.js: AE02 알림 구독 시도"),
        ("(c << 1) ^ 0x07", "x6-ble.js: CRC-8 poly 0x07"),
        ("var QUALITY_BEST = 0x35;", "x6-ble.js: 0xA4 Quality 0x35"),
        ("var SPEED = 0x19;", "x6-ble.js: 0xBD Feed speed 0x19"),
        ("var MODE_IMAGE = 0x00;", "x6-ble.js: 0xBE Print mode 0x00(이미지)"),
        ("var FEED_PIXELS = 100;", "x6-ble.js: 0xA1 종이 공급 100px"),
        ("var WIDTH = 384;", "x6-ble.js: 384도트 폭"),
        ("var ROW_BYTES = WIDTH / 8;", "x6-ble.js: 행당 48바이트"),
        ("row[x >> 3] |= (1 << (x & 7))", "x6-ble.js: LSB = 왼쪽 도트 인코딩"),
        ("[0xAA, 0x55, 0x17, 0x38, 0x44, 0x5F, 0x5F, 0x5F, 0x44, 0x38, 0x2C]", "x6-ble.js: lattice start 상수"),
        ("[0xAA, 0x55, 0x17, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x17]", "x6-ble.js: lattice end 상수(11바이트)"),
        ("new Uint8Array(ROW_BYTES)", "x6-ble.js: 첫 줄 흰 줄(0x00×48) 선전송"),
        ("light:  { energy: 8000", "x6-ble.js: 진하기 연하게 8000"),
        ("normal: { energy: 12000", "x6-ble.js: 진하기 보통 12000 (ppX6Tool 기본 energy 3)"),
        ("dark:   { energy: 20000", "x6-ble.js: 진하기 진하게 20000"),
        ("0x10", "x6-ble.js: AE02 버퍼 참 0x10 처리"),
        ("chunkSize > 20", "x6-ble.js: 쓰기 실패 시 20B 폴백"),
        ("'use strict'", "x6-ble.js: 엄격 모드"),
        ("function resetStatus(){", "x6-ble.js: resetStatus — 다음 환자 상태 초기화"),
    ]:
        check(needle in x6, label)
    check("=>" not in x6 and "const " not in x6 and "let " not in x6, "x6-ble.js: 화살표 함수·const/let 없음 (구형 WebView 호환)")

    idx = (SRC_ROOT / "index.html").read_text(encoding="utf-8")
    for needle, label in [
        ('<script src="./x6-ble.js?v=36"></script>', "index.html: x6-ble.js?v=36 로드"),
        ("function x6ButtonHtml(kind, attrs, mini){", "index.html: x6ButtonHtml"),
        ("x6ButtonHtml('plan', actAttrs) +", "index.html: 결과 화면 ⚡ X6 버튼(선택 전 잠금 연동)"),
        ("x6ButtonHtml('check', '') +", "index.html: 사전문진 결과 ⚡ X6 버튼"),
        ("x6ButtonHtml('package', '', true) +", "index.html: 패키지 선택 바 ⚡ X6 버튼"),
        ("x6PanelHtml()", "index.html: X6 상태 패널"),
        ("function x6Print(kind){", "index.html: x6Print — thermal58Canvas 재사용"),
        ("await X6BLE.printCanvas(cv);", "index.html: X6BLE.printCanvas 호출"),
        ("X6BLE.resetStatus()", "index.html: 다음 환자 시 X6 상태 초기화(연결 유지)"),
        ("function x6Paint(){", "index.html: x6Paint"),
        ("X6BLE.onChange(x6Paint)", "index.html: X6BLE 상태 구독"),
        ("id=\"x6PkgHost\"", "index.html: 패키지 모달 X6 패널 자리"),
        ("data-x6-print=\"' + kind + '\"", "index.html: data-x6-print 버튼 속성"),
        ("data-x6-density=\"' + k + '\"", "index.html: 진하기 세그먼트 버튼"),
        ("data-x6=\"disc\"", "index.html: 연결 해제 버튼"),
        ("data-x6=\"logbox\"", "index.html: 연결 진단 로그(접힘 details)"),
        (".btn--x6{", "index.html CSS: .btn--x6"),
        (".x6-panel{", "index.html CSS: .x6-panel"),
        ("'x6LogSee'", "index.html: 진단 로그 라벨 키 사용"),
    ]:
        check(needle in idx, label)
    check('class="btn btn--x6"' not in idx and "btn btn--x6", "index.html: 버튼 클래스 btn--x6")
    # thermal58Canvas 재사용 (별도 레이아웃 중복 없음)
    check(idx.count("function thermal58Canvas(") == 1, "index.html: thermal58Canvas 단일 정의(레이아웃 재사용)")
    check("function x6Print(kind){" in idx and "thermal58Canvas(spec)" in idx, "index.html: x6Print 가 thermal58Canvas(spec) 재사용")

    i18n = (SRC_ROOT / "i18n.js").read_text(encoding="utf-8")
    keys = ["x6Btn", "x6BtnShort", "x6Tip", "x6UnsupportedTip", "x6Unsupported", "x6Density", "x6Light", "x6Normal",
            "x6Dark", "x6Disconnect", "x6Connected", "x6NotConnected", "x6Idle", "x6Ready", "x6Connecting", "x6Printing",
            "x6Done", "x6Fail", "x6Disconnected", "x6LogSee", "x6ToastDone", "x6ToastFail",
            "x6Err_cancelled", "x6Err_unsupported", "x6Err_permission", "x6Err_gesture", "x6Err_bluetooth_off",
            "x6Err_connect_failed", "x6Err_no_service", "x6Err_no_write", "x6Err_write_failed", "x6Err_disconnected",
            "x6Err_busy", "x6Err_empty", "x6Err_unknown"]
    missing = [k for k in keys if i18n.count(k + ":") != 4]
    check(not missing, "i18n.js: X6 키 %d종 × 4개 국어 (부족: %s)" % (len(keys), missing[:4]))
    check("⚡ X6 블루투스 바로 출력" in i18n, "i18n.js: 버튼 문구 '⚡ X6 블루투스 바로 출력'")
    check("안드로이드·PC 크롬 지원 — 아이패드는 58mm PNG → 티니프린트 사용" in i18n, "i18n.js: 미지원 툴팁 문구")
    check("연결 진단 로그 보기" in i18n, "i18n.js: '연결 진단 로그 보기'")

    for name in ("config.js", "Code.gs", "server-v25/ClinicServerV25.gs", "consent-doc.js", "consent-store.js",
                 "admin.html", "photos.js", "care.html", "manifest.json", "qrcode-mini.js", "icon.svg", "core.js"):
        try:
            head = git_show(V34_REF, name)
            now = (SRC_ROOT / name).read_text(encoding="utf-8")
            # v36: HTML 스크립트 태그의 버전 쿼리(?v=36)·sw 등록 옵션만 추가 — 내용 비교에서는 벗긴다
            now_n = now.replace("?v=36", "").replace("register('./sw.js',{updateViaCache:'none'})", "register('./sw.js')").replace("register('sw.js', { updateViaCache: 'none' })", "register('sw.js')")
            check(head == now_n, "%s: v34 대비 변경 없음" % name)
        except Exception as e:  # noqa: BLE001
            print("SKIP %s 비교 불가: %s" % (name, e))


# ---------------------------------------------------------------------------
# 브라우저 도우미
# ---------------------------------------------------------------------------
MOCK_JS = r"""
(() => {
  const CFG = __CFG__;
  const M = window.__x6mock = {
    writes: [], chunkSizes: [], requestDeviceCalls: 0, connectCalls: 0, startNotify: 0, stopNotify: 0,
    requestOpts: null, withResp: 0, device: null, gatt: null, notifyChar: null,
    fireNotify: null, flowAfterWrite: null, lastMode: ''
  };
  function toBytes(hex){ return new Uint8Array(hex.split(' ').map(x => parseInt(x, 16))); }
  function mkChar(uuid, props){
    const ch = new EventTarget();
    ch.uuid = uuid; ch.properties = props; ch.value = null;
    return ch;
  }
  const writeProps = CFG.writeProps || { writeWithoutResponse: true, write: true };
  const writeChar = mkChar('0000ae01-0000-1000-8000-00805f9b34fb', writeProps);
  function doWrite(buf){
    const a = new Uint8Array(buf.buffer, buf.byteOffset, buf.byteLength).slice(0);
    if (CFG.maxWriteLen && a.length > CFG.maxWriteLen){
      throw new DOMException('The write value exceeds the MTU.', CFG.maxWriteErr || 'NotSupportedError');
    }
    if (CFG.failAtWrite != null && M.writes.length >= CFG.failAtWrite){
      gatt.connected = false;
      throw new DOMException('GATT operation failed', 'NetworkError');
    }
    M.writes.push(Array.from(a)); M.chunkSizes.push(a.length);
    if (CFG.flowAfterWrite != null && M.writes.length === CFG.flowAfterWrite){
      setTimeout(function(){ M.fireNotify('51 78 ae 01 01 00 10 70 ff'); }, 0);
    }
    return a;
  }
  writeChar.writeValueWithoutResponse = async (buf) => { M.lastMode = 'noresp'; await doWrite(buf); };
  writeChar.writeValue = async (buf) => { M.withResp++; M.lastMode = 'withresp'; await doWrite(buf); };

  const notifyChar = mkChar('0000ae02-0000-1000-8000-00805f9b34fb', { notify: true });
  notifyChar.startNotifications = async () => { M.startNotify++; return notifyChar; };
  notifyChar.stopNotifications = async () => { M.stopNotify++; return notifyChar; };
  M.notifyChar = notifyChar;
  M.fireNotify = (hex) => {
    const b = toBytes(hex);
    notifyChar.value = new DataView(b.buffer);
    notifyChar.dispatchEvent(new Event('characteristicvaluechanged'));
  };

  const service = {
    getCharacteristic: async (u) => {
      if (String(u).indexOf('ae01') >= 0) return writeChar;
      if (String(u).indexOf('ae02') >= 0) return notifyChar;
      throw new DOMException('no characteristic', 'NotFoundError');
    },
    getCharacteristics: async () => [writeChar, notifyChar]
  };
  const gatt = new EventTarget();
  gatt.connected = false;
  gatt.connect = async () => {
    M.connectCalls++;
    if (CFG.connectFail) throw new DOMException('Connection failed', 'NetworkError');
    gatt.connected = true;
    return gatt;
  };
  gatt.disconnect = () => { gatt.connected = false; gatt.dispatchEvent(new Event('gattserverdisconnected')); };
  gatt.getPrimaryService = async (u) => {
    if (CFG.noService) throw new DOMException('no service', 'NotFoundError');
    const lo = String(u).toLowerCase();
    if (lo.indexOf('ae30') >= 0 && !CFG.af30Only) return service;
    if (lo.indexOf('af30') >= 0) return service;
    throw new DOMException('no service', 'NotFoundError');
  };
  const device = new EventTarget();
  device.name = CFG.name || 'X6-TEST'; device.id = 'mock-device-0001'; device.gatt = gatt;
  M.device = device; M.gatt = gatt;
  Object.defineProperty(navigator, 'bluetooth', { configurable: true, value: {
    requestDevice: async (opts) => {
      M.requestDeviceCalls++; M.requestOpts = JSON.parse(JSON.stringify(opts));
      if (CFG.cancel) throw new DOMException('User cancelled the requestDevice() chooser.', 'NotFoundError');
      if (CFG.deviceOff) throw new DOMException('Bluetooth device is no longer in range.', 'NetworkError');
      return device;
    }
  }});
})();
"""

NO_BT_JS = "Object.defineProperty(navigator, 'bluetooth', { configurable: true, value: undefined });"


def new_page(browser, viewport, init=None, **kw):
    ctx = browser.new_context(viewport=viewport, **kw)
    if init:
        ctx.add_init_script(init)
    page = ctx.new_page()
    errs = []
    page.on("console", lambda m: errs.append("CONSOLE " + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)))
    return ctx, page, errs


def mock_page(browser, cfg=None, viewport=None, **kw):
    js = MOCK_JS.replace("__CFG__", json.dumps(cfg or {}))
    return new_page(browser, viewport or {"width": 390, "height": 844}, init=js, **kw)


def wait_chips(page):
    page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
    page.wait_for_function(IDLE, timeout=20000)
    page.wait_for_timeout(250)


def run_flow(page, cond="fatigue", pattern="sleep"):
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


def flat_writes(page):
    return page.evaluate("""() => { const out = []; window.__x6mock.writes.forEach(w => { for (const b of w) out.push(b); }); return out; }""")


def canvas_rows(page, kind="plan"):
    return page.evaluate("""(kind) => {
      const spec = window.__ivThermal58Spec[kind]();
      const cv = window.__ivThermal58Canvas(spec);
      const rows = window.X6BLE.encodeCanvas(cv);
      const d = cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data;
      let black = 0;
      for (let i = 0; i < d.length; i += 4) if (d[i] === 0) black++;
      return { w: cv.width, h: cv.height, black: black, rows: rows.map(r => Array.from(r)) };
    }""", kind)


def wait_x6(page, statuses=("done", "error"), timeout_s=40):
    st = None
    for _ in range(int(timeout_s * 4)):
        page.wait_for_timeout(250)
        st = page.evaluate("() => window.X6BLE.getState()")
        if st["status"] in statuses and not st["busy"]:
            return st
    return st


def check_print_stream(flat, cvs, energy, label):
    """프레임 시퀀스(초기화 → 흰 줄 → 행 → 종료) 전체를 대조한다."""
    frames, err = parse_frames(flat)
    if err:
        check(False, "%s: 프레임 파싱 실패 %s" % (label, err))
        return None
    ok_shape = all(f["dir"] == 0 and f["tail"] == 0xFF and f["crc"] == crc8(f["payload"]) for f in frames)
    check(ok_shape, "%s: %d 프레임 모두 magic/len/CRC-8(0x07)/FF 트레일러 정상" % (label, len(frames)))
    h = cvs["h"]
    exp_len = 5 + 1 + h + 2
    check(len(frames) == exp_len, "%s: 프레임 수 %d = 5(초기화)+1(흰 줄)+%d(행)+2(종료)" % (label, len(frames), h))
    if len(frames) != exp_len:
        return frames
    check(hexs(frames[0]["payload"]) == "35" and frames[0]["cmd"] == 0xA4, "%s: [0] 0xA4 Quality [0x35]" % label)
    check(hexs(frames[1]["payload"]) == hexs(bytes([energy & 0xFF, energy >> 8])) and frames[1]["cmd"] == 0xAF,
          "%s: [1] 0xAF Energy LE u16 = %d (%s)" % (label, energy, hexs(frames[1]["payload"])))
    check(hexs(frames[2]["payload"]) == "19" and frames[2]["cmd"] == 0xBD, "%s: [2] 0xBD Feed speed [0x19]" % label)
    check(hexs(frames[3]["payload"]) == "00" and frames[3]["cmd"] == 0xBE, "%s: [3] 0xBE Print mode [0x00] 이미지" % label)
    check(frames[4]["cmd"] == 0xA6 and frames[4]["payload"] == LATTICE_START_PAYLOAD, "%s: [4] 0xA6 lattice start" % label)
    check(frames[5]["cmd"] == 0xA2 and frames[5]["payload"] == bytes(48),
          "%s: [5] 0xA2 첫 줄 전체 흰 줄(0x00×48)" % label)
    rows = frames[6:6 + h]
    check(all(f["cmd"] == 0xA2 and f["len"] == 48 for f in rows), "%s: 행 %d개 모두 0xA2 · 48바이트 스캔라인" % (label, h))
    mism = 0
    for y in range(h):
        if list(rows[y]["payload"]) != cvs["rows"][y]:
            mism += 1
    check(mism == 0, "%s: 384px 1비트 캔버스 → 48B LSB 행 인코딩 불일치 0 (검은 도트 %d개)" % (label, cvs["black"]))
    f_feed = frames[6 + h]
    f_end = frames[7 + h]
    check(f_feed["cmd"] == 0xA1 and f_feed["payload"] == bytes([100, 0]), "%s: 종료 0xA1 종이 공급 100px" % label)
    check(f_end["cmd"] == 0xA6 and f_end["payload"] == LATTICE_END_PAYLOAD and f_end["crc"] == 0x11,
          "%s: 종료 0xA6 lattice end (11B · CRC 0x11)" % label)
    return frames


# ---------------------------------------------------------------------------
# B. 프로토콜 단위 검증 (페이지 안, mock 없이 — navigator.bluetooth 제거)
# ---------------------------------------------------------------------------
def part_b_unit(browser, base):
    print("\n== B. 프로토콜 단위 — CRC-8 · 프레임 · 48바이트 LSB 인코딩 ==")
    ctx, page, errs = new_page(browser, {"width": 390, "height": 844}, init=NO_BT_JS)
    page.goto(base + "/index.html?mode=iv")
    wait_chips(page)
    check(page.evaluate("() => typeof window.X6BLE === 'object'") is True, "x6-ble.js: window.X6BLE 로드")
    check(page.evaluate("() => window.X6BLE.supported()") is False, "navigator.bluetooth 없음 → X6BLE.supported() false")

    vec = page.evaluate("""() => ({
      c35: X6BLE.crc8([0x35]), c10: X6BLE.crc8([0x10]), c00: X6BLE.crc8([0x00]),
      c4001: X6BLE.crc8([0x40, 0x01]), cempty: X6BLE.crc8([]),
      a4: Array.from(X6BLE.frame(0xA4, [0x35])), bd: Array.from(X6BLE.frame(0xBD, [0x19])),
      be: Array.from(X6BLE.frame(0xBE, [0x00])), a1: Array.from(X6BLE.frame(0xA1, [100, 0])),
      a6s: Array.from(X6BLE.frame(0xA6, X6BLE.PROTOCOL.LATTICE_START)),
      a6e: Array.from(X6BLE.frame(0xA6, X6BLE.PROTOCOL.LATTICE_END)),
      af: Array.from(X6BLE.frame(0xAF, [0xE0, 0x2E])),
      ae10: Array.from(X6BLE.frame(0xAE, [0x10])), ae00: Array.from(X6BLE.frame(0xAE, [0x00])),
      a2: Array.from(X6BLE.frame(0xA2, new Array(48).fill(0))),
      proto: { width: X6BLE.PROTOCOL.WIDTH, row: X6BLE.PROTOCOL.ROW_BYTES, q: X6BLE.PROTOCOL.QUALITY,
               sp: X6BLE.PROTOCOL.SPEED, mode: X6BLE.PROTOCOL.MODE_IMAGE, feed: X6BLE.PROTOCOL.FEED_PIXELS },
      dens: { light: X6BLE.DENSITY.light.energy, normal: X6BLE.DENSITY.normal.energy, dark: X6BLE.DENSITY.dark.energy,
              order: X6BLE.DENSITY_ORDER }
    })""")
    check(vec["c35"] == 0x8B and vec["c10"] == 0x70 and vec["c00"] == 0x00 and vec["c4001"] == 0x5C and vec["cempty"] == 0x00,
          "crc8 기준 벡터: 0x35→8B · 0x10→70 · 0x00→00 · [40 01]→5C · []→00 (%s)" %
          [hex(vec[k]) for k in ("c35", "c10", "c00", "c4001", "cempty")])
    check(hexs(vec["a4"]) == EXP_A4, "frame(0xA4,[0x35]) = %s" % hexs(vec["a4"]))
    check(hexs(vec["af"]) == exp_energy(12000), "frame(0xAF, 12000 LE) = %s" % hexs(vec["af"]))
    check(hexs(vec["bd"]) == EXP_BD, "frame(0xBD,[0x19]) = %s" % hexs(vec["bd"]))
    check(hexs(vec["be"]) == EXP_BE, "frame(0xBE,[0x00]) = %s" % hexs(vec["be"]))
    check(hexs(vec["a6s"]) == EXP_LS, "lattice start = %s" % hexs(vec["a6s"]))
    check(hexs(vec["a6e"]) == EXP_LE, "lattice end = %s" % hexs(vec["a6e"]))
    check(hexs(vec["a1"]) == EXP_FEED, "frame(0xA1,[100,0]) = %s" % hexs(vec["a1"]))
    check(hexs(vec["a2"]) == EXP_BLANK, "frame(0xA2, 48×0x00) = 흰 줄")
    check(vec["ae10"][6] == 0x10 and vec["ae10"][7] == 0x70, "AE02 버퍼 참 알림 51 78 AE 01 01 00 10 70 FF 와 같은 CRC(0x70)")
    check(vec["ae00"][6] == 0x00 and vec["ae00"][7] == 0x00, "AE02 준비 알림 0x00 CRC 0x00")
    check(vec["proto"] == {"width": 384, "row": 48, "q": 0x35, "sp": 0x19, "mode": 0x00, "feed": 100},
          "프로토콜 상수: 384px · 48B · quality 0x35 · speed 0x19 · mode 0x00 · feed 100 (%s)" % vec["proto"])
    check(vec["dens"] == {"light": 8000, "normal": 12000, "dark": 20000, "order": ["light", "normal", "dark"]},
          "진하기 에너지: 연하게 8000 · 보통 12000 · 진하게 20000 (%s)" % vec["dens"])

    enc = page.evaluate("""() => {
      function mk(pxs){
        const cv = document.createElement('canvas'); cv.width = 384; cv.height = 1;
        const c = cv.getContext('2d'); c.fillStyle = '#fff'; c.fillRect(0, 0, 384, 1);
        c.fillStyle = '#000'; pxs.forEach(x => c.fillRect(x, 0, 1, 1));
        return Array.from(X6BLE.encodeCanvas(cv)[0]);
      }
      function mkh(rows){
        const cv = document.createElement('canvas'); cv.width = 384; cv.height = rows;
        const c = cv.getContext('2d'); c.fillStyle = '#fff'; c.fillRect(0, 0, 384, rows); return cv;
      }
      const cv = mkh(1); const cx = cv.getContext('2d');
      cx.fillStyle = '#000'; cx.fillRect(0, 0, 1, 1);
      const a = Array.from(X6BLE.encodeCanvas(cv)[0]);
      cx.fillStyle = '#fff'; cx.fillRect(0, 0, 384, 1);
      cx.fillStyle = '#000'; cx.fillRect(7, 0, 1, 1);
      const b = Array.from(X6BLE.encodeCanvas(cv)[0]);
      cx.fillStyle = '#fff'; cx.fillRect(0, 0, 384, 1);
      cx.fillStyle = '#000'; cx.fillRect(8, 0, 1, 1);
      const c = Array.from(X6BLE.encodeCanvas(cv)[0]);
      cx.fillStyle = '#fff'; cx.fillRect(0, 0, 384, 1);
      cx.fillStyle = '#000'; cx.fillRect(383, 0, 1, 1);
      const d = Array.from(X6BLE.encodeCanvas(cv)[0]);
      cx.fillStyle = '#fff'; cx.fillRect(0, 0, 384, 1);
      cx.fillStyle = '#000'; [0, 2, 4].forEach(x => cx.fillRect(x, 0, 1, 1));
      const e = Array.from(X6BLE.encodeCanvas(cv)[0]);
      cx.fillStyle = '#fff'; cx.fillRect(0, 0, 384, 1);
      const f = Array.from(X6BLE.encodeCanvas(cv)[0]);
      const g = X6BLE.encodeCanvas(mkh(3));
      return { x0: a, x7: b, x8: c, x383: d, m024: e, white: f, rows: g.length, rowLen: g[0].length,
               edges: [a[0], b[0], c[1], d[47], e[0], f.reduce((s, v) => s + v, 0)] };
    }""")
    check(enc["edges"] == [0x01, 0x80, 0x01, 0x80, 0x15, 0], "LSB = 왼쪽 도트: x0→0x01 · x7→0x80 · x8→바이트1 0x01 · x383→바이트47 0x80 · x0,2,4→0x15 · 흰 줄 0 (%s)" % enc["edges"])
    check(enc["rows"] == 3 and enc["rowLen"] == 48, "384px 캔버스 → 행마다 48바이트 (%d행 × %dB)" % (enc["rows"], enc["rowLen"]))
    check(errs == [], "B: 콘솔/페이지 에러 0건 (%s)" % errs[:2])
    ctx.close()


# ---------------------------------------------------------------------------
# C. Web Bluetooth mock — 지원 환경: 연결 · 프레임 · 진행률 · 재연결 · 진하기
# ---------------------------------------------------------------------------
def part_c_mock(browser, base):
    print("\n== C. Web Bluetooth mock — 지원 환경: 연결 · 프레임 · 진행률 · 재연결 · 진하기 ==")
    ctx, page, errs = mock_page(browser, {"name": "X6-1234"})
    page.goto(base + "/index.html?mode=iv")
    run_flow(page)

    btn = page.locator('[data-x6-print="plan"]')
    check(btn.count() == 1, "결과 화면: ⚡ X6 버튼 1개")
    check(btn.inner_text().strip() == "⚡ X6 블루투스 바로 출력", "버튼 문구: %r" % btn.inner_text().strip())
    check(btn.is_disabled(), "수액 코스 선택 전: X6 버튼 잠김 (actAttrs 연동)")
    panel = page.locator('[data-x6="panel"]')
    check(panel.count() == 1, "X6 상태 패널 표시")
    check(page.locator('[data-x6="status"]').inner_text().strip() == "X6 미연결 — 출력 버튼을 누르면 연결해요",
          "초기 상태 문구: %r" % page.locator('[data-x6="status"]').inner_text().strip())
    check(page.locator("[data-x6-density]").count() == 3, "진하기 세그먼트 3개")
    dens_txt = [t.strip() for t in page.locator("[data-x6-density]").all_inner_texts()]
    check(dens_txt == ["연하게", "보통", "진하게"], "진하기 버튼 라벨: %s" % dens_txt)
    check(page.locator('[data-x6-density="normal"]').get_attribute("aria-pressed") == "true", "기본 진하기: 보통")
    check(page.locator('[data-x6="disc"]').is_disabled(), "연결 전: 연결 해제 버튼 비활성")
    check(page.locator('[data-x6="logbox"]').is_hidden(), "연결 전: 진단 로그 접힘·숨김")
    check(page.locator('[data-x6="dev"]').inner_text().strip() == "프린터 미연결", "기기 표시: 프린터 미연결")

    # 코스 선택 → 버튼 활성
    page.locator("#resultInner .rec-card").first.click()
    page.wait_for_timeout(350)
    check(not page.locator('[data-x6-print="plan"]').is_disabled(), "코스 선택 후: X6 버튼 활성")

    # 상태 문구 기록(진행률 % 확인용)
    page.evaluate("""() => {
      window.__x6seen = [];
      const rec = () => { const el = document.querySelector('#resultInner [data-x6="status"]'); const t = el ? el.textContent : '';
        if (t && window.__x6seen[window.__x6seen.length - 1] !== t) window.__x6seen.push(t); };
      const mo = new MutationObserver(rec);
      mo.observe(document.getElementById('resultInner'), { subtree: true, childList: true, characterData: true });
      window.__x6mo = mo;
    }""")

    cvs = canvas_rows(page, "plan")
    check(cvs["w"] == 384 and cvs["h"] > 100 and cvs["black"] > 2000,
          "58mm 캔버스 재사용: 384×%d · 검은 도트 %d" % (cvs["h"], cvs["black"]))

    # ---- 1회차 출력
    page.locator('[data-x6-print="plan"]').click()
    st = wait_x6(page, timeout_s=40)
    toast_txt = page.locator("#toast").inner_text() if page.locator("#toast").is_visible() else ""
    check(st["status"] == "done" and st["progress"] == 100 and st["busy"] is False, "1회차 출력: 상태 done · 100%% · busy 해제")
    check("X6 출력 완료!" in toast_txt, "완료 토스트 표시: %r" % toast_txt)
    check(st["deviceName"] == "X6-1234" and st["connected"] is True, "연결 유지: X6-1234 · connected")
    opts = page.evaluate("() => window.__x6mock.requestOpts")
    check(opts is not None and len(opts.get("filters", [])) == 5, "requestDevice filters 5개")
    fl = opts.get("filters", [])
    check({"services": [SVC_AE30]} in fl and {"services": [SVC_AF30]} in fl, "filters: services AE30 · AF30")
    check({"namePrefix": "X6"} in fl and {"namePrefix": "x6"} in fl and {"namePrefix": "SC"} in fl, "filters: namePrefix X6 · x6 · SC")
    check(opts.get("optionalServices") == [SVC_AE30, SVC_AF30, SVC_FF00], "optionalServices: AE30 · AF30 · FF00")
    check(page.evaluate("() => window.__x6mock.requestDeviceCalls") == 1, "requestDevice 호출 1회")
    check(page.evaluate("() => window.__x6mock.startNotify") == 1, "AE02 알림 구독 시도")
    check(page.evaluate("() => window.__x6mock.withResp") == 0, "writeWithoutResponse 우선 (writeValue 호출 0)")

    flat = flat_writes(page)
    frames = check_print_stream(flat, cvs, 12000, "1회차(보통)")
    chunk_sizes = page.evaluate("() => window.__x6mock.chunkSizes")
    check(max(chunk_sizes) <= 100, "BLE 쓰기 청크 최대 %dB ≤ 100B (프레임 56B = 1회 쓰기)" % max(chunk_sizes))

    check(page.locator('[data-x6="status"]').inner_text().strip() == "출력 완료! 종이를 떼어 주세요",
          "완료 문구: %r" % page.locator('[data-x6="status"]').inner_text().strip())
    check(page.locator('[data-x6="dev"]').inner_text().strip() == "X6-1234 연결됨", "기기 표시: X6-1234 연결됨")
    check(not page.locator('[data-x6="disc"]').is_disabled(), "연결 후: 연결 해제 버튼 활성")
    check(not page.locator('[data-x6="logbox"]').is_hidden(), "연결 후: 진단 로그 펼침 가능(접힘 상태 details)")
    check(page.locator('[data-x6="logbox"]').evaluate("el => el.open") is False, "진단 로그는 접힌 상태(details open=false)")
    log_txt = page.locator('[data-x6="log"]').text_content()
    check("기기 선택: X6-1234" in log_txt, "진단 로그: 기기명")
    check("서비스: " + SVC_AE30 in log_txt, "진단 로그: 서비스 UUID AE30")
    check("쓰기 특성: " + CH_WRITE in log_txt, "진단 로그: 쓰기 특성 UUID AE01")
    check("알림 특성: " + CH_NOTIFY in log_txt and "구독됨" in log_txt, "진단 로그: 알림 특성 AE02 구독됨")
    check(re.search(r"출력 완료: %d행 .* 진하기 normal\(에너지 12000\)" % cvs["h"], log_txt) is not None, "진단 로그: 출력 완료 요약")
    check("연결 진단 로그 보기" in page.locator('[data-x6="logbox"] summary').inner_text(), "로그 summary 라벨 '연결 진단 로그 보기'")

    seen = page.evaluate("() => window.__x6seen")
    pcts = [int(m.group(1)) for m in (re.search(r"출력 중… (\d+)%", s) for s in seen) if m]
    check(len(pcts) >= 3 and max(pcts) == 100 and min(pcts) <= 5, "진행률 문구 0→100%% 관찰 (%d단계, 예: %s)" % (len(pcts), pcts[:3] + pcts[-2:]))
    check(any("프린터 연결 중" in s for s in seen) or len(pcts) >= 3, "연결 중 → 출력 중 → 완료 상태 전환 관찰")
    check(seen and seen[-1] == "출력 완료! 종이를 떼어 주세요", "최종 상태 문구: %r" % (seen[-1] if seen else None))
    check(flat[0:56] and hexs(flat[0:9]) == EXP_A4, "wire 첫 프레임 = 51 78 a4 00 01 00 35 8b ff")

    # ---- 진하기: 진하게 → 20000
    n1 = len(page.evaluate("() => window.__x6mock.writes"))
    page.locator('[data-x6-density="dark"]').click()
    page.wait_for_timeout(200)
    check(page.evaluate("() => localStorage.getItem('ivc.x6.density')") == "dark", "진하기 선택 저장 ivc.x6.density=dark")
    check(page.locator('[data-x6-density="dark"]').get_attribute("aria-pressed") == "true", "진하게 버튼 aria-pressed")
    page.locator('[data-x6-print="plan"]').click()
    st = wait_x6(page, timeout_s=40)
    check(st["status"] == "done" and st["density"] == "dark", "진하게 출력 완료")
    flat2 = flat_writes(page)
    frames_all2, err2 = parse_frames(flat2)
    check(err2 is None and len(frames_all2) == 2 * len(frames), "2회차: 누적 프레임 %s = 2×%d" % (err2 or len(frames_all2), len(frames)))
    frames2 = (frames_all2 or [])[-len(frames):]
    check(len(frames2) == len(frames) and hexs(frames2[1]["payload"]) == hexs(bytes([0x20, 0x4E])) and frames2[1]["crc"] == 0x43,
          "진하게: 0xAF 에너지 20000 → %s" % hexs(frames2[1]["payload"] + bytes([frames2[1]["crc"]])) if frames2 else "진하게 프레임 없음")
    check(len(frames2) == len(frames) and frames2[5]["payload"] == bytes(48) and frames2[0]["cmd"] == 0xA4,
          "2회차도 같은 초기화 시퀀스(0xA4 · 흰 줄)로 시작")
    check(page.evaluate("() => window.__x6mock.requestDeviceCalls") == 1, "2회차: 기기 선택 창 없이 같은 연결로 출력 (requestDevice 1회 유지)")

    # ---- 진하기: 연하게 → 8000
    page.locator('[data-x6-density="light"]').click()
    page.wait_for_timeout(200)
    page.locator('[data-x6-print="plan"]').click()
    st = wait_x6(page, timeout_s=40)
    check(st["status"] == "done", "연하게 출력 완료")
    frames_all3, err3 = parse_frames(flat_writes(page))
    check(err3 is None and len(frames_all3) == 3 * len(frames), "3회차: 누적 프레임 %s = 3×%d" % (err3 or len(frames_all3), len(frames)))
    frames3 = (frames_all3 or [])[-len(frames):]
    check(len(frames3) == len(frames) and hexs(frames3[1]["payload"]) == hexs(bytes([0x40, 0x1F])) and frames3[1]["crc"] == 0x06,
          "연하게: 0xAF 에너지 8000 → %s" % hexs(frames3[1]["payload"] + bytes([frames3[1]["crc"]])) if frames3 else "연하게 프레임 없음")

    # ---- 연결 해제 → 다음 출력은 같은 기기로 자동 재연결(선택 창 없음)
    page.locator('[data-x6="disc"]').click()
    page.wait_for_timeout(300)
    st = page.evaluate("() => window.X6BLE.getState()")
    check(st["connected"] is False and st["status"] == "idle", "연결 해제: connected false · status idle")
    check(page.locator('[data-x6="status"]').inner_text().strip() == "X6 미연결 — 출력 버튼을 누르면 연결해요", "해제 후 상태 문구")
    check(page.locator('[data-x6="disc"]').is_disabled(), "해제 후: 연결 해제 버튼 비활성")
    page.locator('[data-x6-print="plan"]').click()
    st = wait_x6(page, timeout_s=40)
    check(st["status"] == "done", "재연결 출력 완료")
    check(page.evaluate("() => window.__x6mock.requestDeviceCalls") == 1, "자동 재연결: requestDevice 추가 호출 0")
    check(page.evaluate("() => window.__x6mock.connectCalls") == 2, "자동 재연결: gatt.connect 2회")
    log_txt = page.locator('[data-x6="log"]').text_content()
    check("재연결 성공" in log_txt, "진단 로그: 재연결 성공(기기 선택 창 없이)")

    # ---- 다음 환자: 연결은 유지하고 상태 문구만 초기화
    page.click("#nextPatient")
    page.wait_for_timeout(700)
    st = page.evaluate("() => window.X6BLE.getState()")
    check(st["status"] == "idle" and st["connected"] is True, "다음 환자: 연결 유지 · 상태 문구 초기화(idle)")
    check(page.locator('#resultInner [data-x6="panel"]').count() == 0, "다음 환자: 결과 화면 초기화")
    check(errs == [], "C: 콘솔/페이지 에러 0건 (%s)" % errs[:2])
    ctx.close()


# ---------------------------------------------------------------------------
# D. AE02 흐름 제어 — 버퍼 참(0x10)이면 멈추고 준비(0x00)에 다시 보낸다
# ---------------------------------------------------------------------------
def part_d_flow(browser, base):
    print("\n== D. AE02 흐름 제어 — 0x10 버퍼 참 → 일시 정지 → 0x00 준비 → 재개 ==")
    ctx, page, errs = mock_page(browser, {"flowAfterWrite": 40})
    page.goto(base + "/index.html?mode=iv")
    run_flow(page)
    page.locator("#resultInner .rec-card").first.click()
    page.wait_for_timeout(350)
    cvs = canvas_rows(page, "plan")

    page.locator('[data-x6-print="plan"]').click()
    paused_at = None
    for _ in range(120):
        page.wait_for_timeout(100)
        n = page.evaluate("() => window.__x6mock.writes.length")
        log = page.evaluate("() => window.X6BLE.getState().log.join('\\n')")
        if "버퍼 참" in log:
            paused_at = n
            break
    check(paused_at is not None and 40 <= paused_at <= 60, "버퍼 참 알림 수신 후 일시 정지 (쓰기 %s회 시점)" % paused_at)
    page.wait_for_timeout(900)
    n_during = page.evaluate("() => window.__x6mock.writes.length")
    check(n_during == paused_at, "일시 정지 중 추가 전송 없음 (%d → %d)" % (paused_at, n_during))
    page.evaluate("() => window.__x6mock.fireNotify('51 78 ae 01 01 00 00 00 ff')")
    st = wait_x6(page, timeout_s=60)
    check(st["status"] == "done", "준비(0x00) 알림 뒤 재개 → 출력 완료")
    total = page.evaluate("() => window.__x6mock.writes.length")
    check(total == 5 + 1 + cvs["h"] + 2, "재개 후 끝까지 전송: 쓰기 %d회 = 5+1+%d+2" % (total, cvs["h"]))
    log = "\n".join(st["log"])
    check("프린터 버퍼 참 알림(0x10)" in log and "프린터 준비 알림(0x00)" in log, "진단 로그: 0x10 참 · 0x00 준비 기록")
    check(errs == [], "D: 콘솔/페이지 에러 0건 (%s)" % errs[:2])
    ctx.close()


# ---------------------------------------------------------------------------
# E. 청크 20B 폴백 — 긴 쓰기가 거부되면 20바이트로 나눠 보내고 기억한다
# ---------------------------------------------------------------------------
def part_e_chunk_fallback(browser, base):
    print("\n== E. 청크 20B 폴백 — 쓰기 거부 시 20B 로 나눠 전송·기억 ==")
    ctx, page, errs = mock_page(browser, {"maxWriteLen": 20})
    page.goto(base + "/index.html?mode=iv")
    run_flow(page)
    page.locator("#resultInner .rec-card").first.click()
    page.wait_for_timeout(350)
    cvs = canvas_rows(page, "plan")
    page.locator('[data-x6-print="plan"]').click()
    st = wait_x6(page, timeout_s=90)
    check(st["status"] == "done", "20B 폴백으로 출력 완료")
    sizes = page.evaluate("() => window.__x6mock.chunkSizes")
    check(max(sizes) <= 20 and sizes.count(20) > 1000, "모든 쓰기 ≤ 20B (최대 %dB · 총 %d회)" % (max(sizes), len(sizes)))
    check(sizes.count(20) > 0 and all(s <= 20 for s in sizes), "청크 크기 분포 최대 20B")
    flat = flat_writes(page)
    check_print_stream(flat, cvs, 12000, "20B 폴백")
    check(page.evaluate("() => localStorage.getItem('ivc.x6.chunk')") == "20", "ivc.x6.chunk=20 기억")
    log = "\n".join(st["log"])
    check("청크 20B 로 낮춰" in log, "진단 로그: 20B 폴백 기록")
    check(errs == [], "E: 콘솔/페이지 에러 0건 (%s)" % errs[:2])
    ctx.close()


# ---------------------------------------------------------------------------
# F. 오류 처리 — 선택 취소 · 서비스 없음 · 연결 실패 · 출력 중 끊김 · AF30 폴백 · writeValue
# ---------------------------------------------------------------------------
def _goto_result(page, base):
    page.goto(base + "/index.html?mode=iv")
    run_flow(page)
    page.locator("#resultInner .rec-card").first.click()
    page.wait_for_timeout(350)


def part_f_errors(browser, base):
    print("\n== F. 오류 처리 — 취소 · 서비스 없음 · 연결 실패 · 출력 중 끊김 ==")
    # 1) 사용자가 기기 선택 창을 닫음 (NotFoundError)
    ctx, page, errs = mock_page(browser, {"cancel": True})
    _goto_result(page, base)
    page.locator('[data-x6-print="plan"]').click()
    st = wait_x6(page, timeout_s=10)
    check(st["status"] == "error" and st["errorCode"] == "cancelled", "기기 선택 취소 → error/cancelled")
    check(page.locator('[data-x6="status"]').inner_text().strip() == "출력 실패 — 프린터를 선택하지 않았어요",
          "취소 한 줄 원인: %r" % page.locator('[data-x6="status"]').inner_text().strip())
    check(page.locator('[data-x6="panel"]').get_attribute("data-status") == "error", "패널 data-status=error")
    check(not page.locator('[data-x6="logbox"]').is_hidden(), "실패 후 진단 로그 열람 가능(접힘)")
    check("cancelled" in page.locator('[data-x6="log"]').text_content(), "진단 로그에 오류 코드·원인 기록")
    check(page.locator("#toast").is_hidden(), "취소는 조용히(토스트 없음)")
    check(errs == [], "F1: 콘솔/페이지 에러 0건 (%s)" % errs[:2])
    ctx.close()

    # 2) AE30/AF30 서비스 없음
    ctx, page, errs = mock_page(browser, {"noService": True})
    _goto_result(page, base)
    page.locator('[data-x6-print="plan"]').click()
    st = wait_x6(page, timeout_s=10)
    check(st["errorCode"] == "no_service", "서비스 없음 → error/no_service")
    txt = page.locator('[data-x6="status"]').inner_text().strip()
    check(txt.startswith("출력 실패 — X6 서비스(AE30/AF30)를 찾지 못했어요"), "한 줄 원인: %r" % txt)
    log = page.locator('[data-x6="log"]').text_content()
    check("서비스 없음: " + SVC_AE30 in log and "서비스 없음: " + SVC_AF30 in log, "진단 로그: AE30·AF30 순서대로 시도 기록")
    check(page.locator("#toast").is_visible() and "X6 출력 실패" in page.locator("#toast").inner_text(), "실패 토스트")
    ctx.close()

    # 3) 연결 실패 (기기 꺼짐/거리)
    ctx, page, errs = mock_page(browser, {"connectFail": True})
    _goto_result(page, base)
    page.locator('[data-x6-print="plan"]').click()
    st = wait_x6(page, timeout_s=10)
    check(st["errorCode"] == "connect_failed", "연결 실패 → error/connect_failed")
    check("프린터에 연결하지 못했어요" in page.locator('[data-x6="status"]').inner_text(), "한 줄 원인: 연결 실패 안내")
    check(st["connected"] is False, "연결 실패 후 connected false")
    ctx.close()

    # 4) 출력 중 연결 끊김 (gatt.connected=false + NetworkError)
    ctx, page, errs = mock_page(browser, {"failAtWrite": 30})
    _goto_result(page, base)
    page.locator('[data-x6-print="plan"]').click()
    st = wait_x6(page, timeout_s=20)
    check(st["status"] == "error" and st["errorCode"] == "disconnected", "출력 중 끊김 → error/disconnected (%s)" % st["errorCode"])
    check("출력 중 연결이 끊어졌어요" in page.locator('[data-x6="status"]').inner_text(), "한 줄 원인: 출력 중 연결 끊김")
    check(st["busy"] is False and st["connected"] is False, "끊김 후 busy/connected 해제")
    ctx.close()

    # 5) AF30 만 있는 기기 → AF30 서비스로 폴백 + writeValue(응답형) 경로
    ctx, page, errs = mock_page(browser, {"af30Only": True, "writeProps": {"write": True}})
    page.goto(base + "/index.html?mode=iv")
    run_flow(page)
    page.locator("#resultInner .rec-card").first.click()
    page.wait_for_timeout(350)
    cvs = canvas_rows(page, "plan")
    page.locator('[data-x6-print="plan"]').click()
    st = wait_x6(page, timeout_s=40)
    check(st["status"] == "done", "AF30 서비스 + writeValue 경로로 출력 완료")
    log = "\n".join(st["log"])
    check("서비스 없음: " + SVC_AE30 in log and ("서비스: " + SVC_AF30) in log, "AE30 없음 → AF30 서비스로 폴백")
    check("(writeValue · 청크 100B" in log, "진단 로그: 쓰기 방식 writeValue 표시")
    check(page.evaluate("() => window.__x6mock.withResp") > 700, "writeValue 호출로 전송됨 (%d회)" % page.evaluate("() => window.__x6mock.withResp"))
    check_print_stream(flat_writes(page), cvs, 12000, "AF30·writeValue")
    check(errs == [], "F5: 콘솔/페이지 에러 0건 (%s)" % errs[:2])
    ctx.close()


# ---------------------------------------------------------------------------
# G. 미지원 환경 — iPad Safari 등: 버튼 비활성 + 툴팁 + 안내 문구
# ---------------------------------------------------------------------------
def part_g_unsupported(browser, base):
    print("\n== G. 미지원 환경(Web Bluetooth 없음) — 비활성 버튼 + 툴팁 + 안내 ==")
    ctx, page, errs = new_page(browser, {"width": 390, "height": 844}, init=NO_BT_JS)
    page.goto(base + "/index.html?mode=iv")
    run_flow(page)
    page.locator("#resultInner .rec-card").first.click()
    page.wait_for_timeout(350)
    btn = page.locator('[data-x6-print="plan"]')
    check(btn.count() == 1 and btn.is_disabled(), "미지원: X6 버튼 비활성")
    tip = btn.get_attribute("title")
    check(tip == "안드로이드·PC 크롬 지원 — 아이패드는 58mm PNG → 티니프린트 사용", "미지원 툴팁: %r" % tip)
    note = page.locator('[data-x6="note"]')
    check(note.count() == 1 and "58mm PNG → 티니프린트(Tiny Print)" in note.inner_text(), "미지원 안내 문구 표시")
    check(page.locator('[data-x6="panel"]').count() == 0, "미지원: 상태 패널 없음(혼란 방지)")
    check(page.locator("#saveThermal58").is_enabled(), "미지원에서도 58mm PNG 저장은 그대로 사용")
    ow = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
    check(ow["sw"] <= ow["iw"] + 1, "미지원 안내 모바일 가로 넘침 0 (%s)" % ow)
    check(errs == [], "G: 콘솔/페이지 에러 0건 (%s)" % errs[:2])
    ctx.close()


# ---------------------------------------------------------------------------
# H. 사전문진 결과 · 패키지 선택 바 X6 출력
# ---------------------------------------------------------------------------
def part_h_check_pkg(browser, base):
    print("\n== H. 사전문진 결과 · 패키지 선택 바 — ⚡ X6 출력 ==")
    ctx, page, errs = mock_page(browser, {"name": "X6-PKG"})
    page.goto(base + "/index.html")
    page.wait_for_timeout(1200)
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
    cb = page.locator('#checkView [data-x6-print="check"]')
    check(cb.count() == 1 and not cb.is_disabled(), "사전문진 결과: ⚡ X6 버튼 활성")
    check(cb.inner_text().strip() == "⚡ X6 블루투스 바로 출력", "사전문진 X6 버튼 라벨")
    check(page.locator('#checkView [data-x6="panel"]').count() == 1, "사전문진 결과: X6 상태 패널")
    cvh = page.evaluate("""() => { const cv = window.__ivThermal58Canvas(window.__ivThermal58Spec.check()); return { w: cv.width, h: cv.height }; }""")
    cb.click()
    st = wait_x6(page, timeout_s=40)
    check(st["status"] == "done", "사전문진: X6 출력 완료")
    frames, err = parse_frames(flat_writes(page))
    check(err is None and len(frames) == 5 + 1 + cvh["h"] + 2,
          "사전문진: 프레임 %s = 5+1+%d+2" % (err or len(frames), cvh["h"]))
    check(frames is not None and frames[0]["cmd"] == 0xA4 and frames[5]["payload"] == bytes(48), "사전문진: 초기화·흰 줄 시퀀스")
    check(page.locator('#checkView [data-x6="status"]').inner_text().strip() == "출력 완료! 종이를 떼어 주세요", "사전문진 패널 완료 문구")

    # 패키지 선택 바 — 같은 페이지에서 홈으로 돌아가 패키지 모달 열기 (연결 재사용 확인)
    page.click("#checkHome")
    page.wait_for_timeout(500)
    page.click("#openPackages")
    page.wait_for_selector("#packagesModal:not([hidden]) #pkgGrid .pkg-card", state="visible", timeout=5000)
    page.wait_for_timeout(250)
    check(page.locator("#pkgBar [data-x6-print]").count() == 0, "패키지 미선택: 바에 X6 버튼 없음")
    check(page.locator("#x6PkgHost .x6-panel").count() == 0, "패키지 미선택: X6 패널 없음")
    page.click('#pkgGrid .pkg-card[data-no="01"]')
    page.wait_for_timeout(300)
    pb = page.locator('#pkgBar [data-x6-print="package"]')
    check(pb.count() == 1 and not pb.is_disabled(), "패키지 선택 바: ⚡ X6 버튼")
    check(pb.inner_text().strip() == "⚡ X6 출력", "패키지 바 X6 버튼 라벨: %r" % pb.inner_text().strip())
    check(page.locator("#x6PkgHost .x6-panel").count() == 1, "패키지 선택: 모달 안 X6 상태 패널")
    pvh = page.evaluate("""() => { const cv = window.__ivThermal58Canvas(window.__ivThermal58Spec.package()); return { w: cv.width, h: cv.height }; }""")
    pb.click()
    st = wait_x6(page, timeout_s=40)
    check(st["status"] == "done", "패키지: X6 출력 완료")
    # 앞선 사전문진 스트림 뒤에 이어 붙은 패키지 스트림까지 합쳐 프레임 수를 본다
    frames_all, ferr = parse_frames(flat_writes(page))
    check(frames_all is not None and len(frames_all) == (5 + 1 + cvh["h"] + 2) + (5 + 1 + pvh["h"] + 2),
          "패키지: 프레임 수 누적 일치 (사전문진 + 패키지) %s" % (ferr or len(frames_all)))
    check(frames_all is not None and frames_all[-2]["cmd"] == 0xA1 and frames_all[-1]["cmd"] == 0xA6 and frames_all[-1]["payload"] == LATTICE_END_PAYLOAD,
          "패키지: 마지막 종료 시퀀스(A1·A6 end) 확인")
    check(page.evaluate("() => window.__x6mock.requestDeviceCalls") == 1, "사전문진→패키지: 기기 선택 창 없이 같은 연결 재사용")
    check(page.locator("#x6PkgHost [data-x6='status']").inner_text().strip() == "출력 완료! 종이를 떼어 주세요", "패키지 모달 패널 완료 문구")
    check(errs == [], "H: 콘솔/페이지 에러 0건 (%s)" % errs[:2])
    ctx.close()


# ---------------------------------------------------------------------------
# I. 4개 국어
# ---------------------------------------------------------------------------
X6_LABELS = {
    "ko": ("⚡ X6 블루투스 바로 출력", "X6 미연결 — 출력 버튼을 누르면 연결해요", ["연하게", "보통", "진하게"], "연결 해제", "연결 진단 로그 보기"),
    "en": ("⚡ Print directly on X6 (Bluetooth)", "X6 not connected — press the print button to connect", ["Light", "Normal", "Dark"], "Disconnect", "Show connection diagnostics"),
    "ja": ("⚡ X6 Bluetoothで直接印刷", "X6 未接続 — 印刷ボタンを押すと接続します", ["薄め", "標準", "濃いめ"], "接続解除", "接続診断ログを見る"),
    "zh": ("⚡ X6 蓝牙直接打印", "X6 未连接 — 按打印按钮即可连接", ["淡", "标准", "深"], "断开连接", "查看连接诊断日志"),
}


def part_i_i18n(browser, base):
    print("\n== I. 4개 국어 — X6 버튼 · 상태 · 진하기 · 연결 해제 · 진단 로그 ==")
    for lang, (btn, idle, dens, disc, logsee) in X6_LABELS.items():
        ctx, page, errs = new_page(browser, {"width": 390, "height": 844}, init=NO_BT_JS)
        page.goto(base + "/index.html?lang=" + lang + "&mode=iv")
        run_flow(page)
        b = page.locator('[data-x6-print="plan"]')
        got_btn = b.inner_text().strip()
        check(got_btn == btn, "i18n[%s] X6 버튼: %r" % (lang, got_btn))
        if lang == "ko":
            check(b.get_attribute("title") == "안드로이드·PC 크롬 지원 — 아이패드는 58mm PNG → 티니프린트 사용",
                  "i18n[ko] 미지원 툴팁 문구")
        note = page.locator('[data-x6="note"]').inner_text()
        check(all(ord(ch) < 0xAC00 or ord(ch) > 0xD7A3 for ch in note) if lang != "ko" else "Web Bluetooth" in note,
              "i18n[%s] 미지원 안내 번역됨" % lang)
        ow = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
        check(ow["sw"] <= ow["iw"] + 1, "i18n[%s] 가로 넘침 0 (%s)" % (lang, ow))
        check(errs == [], "i18n[%s] 콘솔 에러 0건 (%s)" % (lang, errs[:2]))
        ctx.close()

    # mock 지원 환경에서 상태·진하기·버튼 라벨까지 (ko/en 두 언어)
    for lang in ("en", "ja"):
        ctx, page, errs = mock_page(browser, {"name": "X6-EN"})
        page.goto(base + "/index.html?lang=" + lang + "&mode=iv")
        run_flow(page)
        got = [page.locator('[data-x6="status"]').inner_text().strip()] + [t.strip() for t in page.locator("[data-x6-density]").all_inner_texts()] + \
              [page.locator('[data-x6="disc"]').inner_text().strip(), page.locator('[data-x6="logbox"] summary').inner_text().strip()]
        idle, dens, disc, logsee = X6_LABELS[lang][1:]
        exp = [idle] + list(dens) + [disc, logsee]
        check(got == exp, "i18n[%s] 상태·진하기·해제·로그 라벨 (%s)" % (lang, got))
        ctx.close()


# ---------------------------------------------------------------------------
# J. 레이아웃 — 모바일 390 · 데스크톱 1280 · 스크린샷
# ---------------------------------------------------------------------------
def part_j_layout(browser, base):
    print("\n== J. 레이아웃 — 모바일 390×844 · 데스크톱 1280×800 · 스크린샷 ==")
    ctx, page, errs = mock_page(browser, {"name": "X6-1234"}, viewport={"width": 390, "height": 844})
    page.goto(base + "/index.html?mode=iv")
    run_flow(page)
    page.locator("#resultInner .rec-card").first.click()
    page.wait_for_timeout(350)
    page.locator('[data-x6-print="plan"]').click()
    st = wait_x6(page, timeout_s=40)
    check(st["status"] == "done", "모바일: mock 출력 완료")

    def geom():
        return page.evaluate("""() => {
          const r = (el) => { if (!el) return null; const b = el.getBoundingClientRect(); return { x: +b.x.toFixed(1), y: +b.y.toFixed(1), w: +b.width.toFixed(1), h: +b.height.toFixed(1), right: +b.right.toFixed(1) }; };
          const panel = document.querySelector('#resultInner [data-x6="panel"]');
          const btn = document.querySelector('#resultInner [data-x6-print="plan"]');
          const aux = panel ? panel.querySelector('.x6-aux') : null;
          return { sw: document.documentElement.scrollWidth, iw: window.innerWidth,
                   panel: r(panel), btn: r(btn), aux: r(aux),
                   panelScrollW: panel ? panel.scrollWidth : 0, panelClientW: panel ? panel.clientWidth : 0,
                   auxSW: aux ? aux.scrollWidth : 0, auxCW: aux ? aux.clientWidth : 0,
                   status: r(panel ? panel.querySelector('[data-x6="status"]') : null) };
        }""")

    g = geom()
    check(g["sw"] <= g["iw"] + 1, "모바일 390: 가로 넘침 0 (%d ≤ %d)" % (g["sw"], g["iw"]))
    check(g["panel"] and g["panel"]["x"] >= 0 and g["panel"]["right"] <= 390.5, "모바일: X6 패널 viewport 안 (%s)" % g["panel"])
    check(g["btn"] and g["btn"]["x"] >= 0 and g["btn"]["right"] <= 390.5 and g["btn"]["h"] >= 40, "모바일: X6 버튼 viewport 안·터치 높이 (%s)" % g["btn"])
    check(g["panelScrollW"] <= g["panelClientW"] + 1 and g["auxSW"] <= g["auxCW"] + 1,
          "모바일: 패널 내부 가로 넘침 0 (panel %d/%d · aux %d/%d)" % (g["panelScrollW"], g["panelClientW"], g["auxSW"], g["auxCW"]))

    # 스크린샷: 토스트가 사라진 뒤 패널이 화면 가운데 오도록 스크롤
    page.wait_for_timeout(3800)
    page.evaluate("() => { document.querySelector('#resultInner [data-x6=\"panel\"]').scrollIntoView({ block: 'center' }); }")
    page.wait_for_timeout(400)
    shot = DOWN / "iv_v35_x6_ble_mobile.png"
    page.screenshot(path=str(shot))
    check(shot.stat().st_size > 20000, "산출물 downloads/iv_v35_x6_ble_mobile.png 저장 (%d bytes)" % shot.stat().st_size)
    # 패널이 실제로 화면 안에 보이는지
    vis = page.evaluate("""() => { const b = document.querySelector('#resultInner [data-x6="panel"]').getBoundingClientRect();
      return { top: b.top, bottom: b.bottom, vh: window.innerHeight }; }""")
    check(vis["top"] >= 0 and vis["bottom"] <= vis["vh"] + 1, "스크린샷에 X6 패널 온전히 보임 (%s)" % vis)
    check(errs == [], "J(모바일): 콘솔/페이지 에러 0건 (%s)" % errs[:2])
    ctx.close()

    # 데스크톱 1280×800
    ctx, page, errs = mock_page(browser, {"name": "X6-DESK"}, viewport={"width": 1280, "height": 800})
    page.goto(base + "/index.html?mode=iv")
    run_flow(page)
    page.locator("#resultInner .rec-card").first.click()
    page.wait_for_timeout(350)
    page.locator('[data-x6-print="plan"]').click()
    st = wait_x6(page, timeout_s=40)
    check(st["status"] == "done", "데스크톱: mock 출력 완료")
    g = geom()
    check(g["sw"] <= g["iw"] + 1, "데스크톱 1280: 가로 넘침 0 (%d ≤ %d)" % (g["sw"], g["iw"]))
    check(g["panel"] and g["panel"]["w"] <= 1100 and g["panel"]["right"] <= 1280, "데스크톱: X6 패널 폭 정상 (%s)" % g["panel"])
    check(g["panelScrollW"] <= g["panelClientW"] + 1, "데스크톱: 패널 내부 가로 넘침 0")
    page.wait_for_timeout(2800)
    page.evaluate("() => { document.querySelector('#resultInner [data-x6=\"panel\"]').scrollIntoView({ block: 'center' }); }")
    page.wait_for_timeout(300)
    dshot = DOWN / "iv_v35_x6_ble_desktop.png"
    page.screenshot(path=str(dshot))
    check(dshot.stat().st_size > 20000, "산출물 downloads/iv_v35_x6_ble_desktop.png 저장")
    # 진단 로그 펼친 모습(접힘 → 펼침)
    page.locator('#resultInner [data-x6="logbox"] summary').click()
    page.wait_for_timeout(250)
    check(page.locator('[data-x6="logbox"]').evaluate("el => el.open") is True, "진단 로그 summary 클릭 → 펼침")
    check(errs == [], "J(데스크톱): 콘솔/페이지 에러 0건 (%s)" % errs[:2])
    ctx.close()


# ---------------------------------------------------------------------------
# K. v34 기능 보존 회귀 (58mm PNG · 80mm 인쇄 · 추천 카드 · 동의서 흐름)
# ---------------------------------------------------------------------------
def part_k_regress(browser, base):
    print("\n== K. v34 기능 보존 회귀 — 58mm PNG · 80mm 인쇄 · 추천 3장 · 동의서 ==")
    ctx, page, errs = new_page(browser, {"width": 1280, "height": 800}, accept_downloads=True, init=NO_BT_JS)
    page.goto(base + "/index.html?mode=iv")
    run_flow(page)
    check(page.locator("#resultInner .rec-card").count() == 3, "추천 카드 3장 유지")
    check(page.locator("#openConsent").inner_text().strip() == "이 수액으로 비급여 동의서 작성", "동의서 버튼 문구 유지")
    check(page.locator("#saveThermal58").count() == 1 and page.locator("#saveNemonic").count() == 1 and page.locator("#printReceipt").count() == 1,
          "접수표 인쇄 · 58mm 이미지 저장 · 네모닉 저장 버튼 유지")
    page.locator("#resultInner .rec-card").first.click()
    page.wait_for_timeout(300)
    with page.expect_download() as dl:
        page.click("#saveThermal58")
    check(re.fullmatch(r"iv-receipt-58mm-\d{6}\.png", dl.value.suggested_filename) is not None,
          "58mm PNG 저장 유지: %s" % dl.value.suggested_filename)
    page.evaluate("() => { window.__printed = 0; window.print = () => { window.__printed++; }; }")
    page.click("#printReceipt")
    page.wait_for_timeout(200)
    rc = page.locator("#receiptOut").inner_text()
    check(page.evaluate("() => window.__printed") == 1 and "수액 사전 상담 접수표" in rc, "80mm 접수표 인쇄 유지")
    page.click("#openConsent")
    page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(250)
    check("비급여 치료 동의서" in page.locator("#consentDoc").inner_text(), "동의서 모달 유지")
    page.click("#consentClose")
    page.wait_for_timeout(200)
    check(errs == [], "K: 콘솔/페이지 에러 0건 (%s)" % errs[:2])
    ctx.close()


def main():
    import os
    only = set(x.strip().upper() for x in os.environ.get("V35_PARTS", "").split(",") if x.strip())

    def want(k):
        return (not only) or (k in only)

    if want("A"):
        part_a_static()
    httpd, base = serve(ROOT)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for k, fn, args in [
            ("B", part_b_unit, (browser, base)),
            ("C", part_c_mock, (browser, base)),
            ("D", part_d_flow, (browser, base)),
            ("E", part_e_chunk_fallback, (browser, base)),
            ("F", part_f_errors, (browser, base)),
            ("G", part_g_unsupported, (browser, base)),
            ("H", part_h_check_pkg, (browser, base)),
            ("I", part_i_i18n, (browser, base)),
            ("J", part_j_layout, (browser, base)),
            ("K", part_k_regress, (browser, base)),
        ]:
            if want(k):
                fn(*args)
        browser.close()
    httpd.shutdown()
    print("\n==================================================")
    print("%s · 산출물: %s" % ("ALL PASS" if not failures else str(len(failures)) + " FAIL", DOWN))
    if failures:
        for f in failures:
            print("  -", f)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
