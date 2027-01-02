"""v43 검증 — 동의서 완료 화면 「✅ 출력 요청 완료」 + 작은 「재출력」 버튼 · admin.html 「🖨️ 다시 출력」 탭 · X6 자동 재연결(getDevices)

A. 정적 — sw.js `iv-care-v43` 단일 캐시 · index/admin/care 스크립트 `?v=43`(receipt58.js 공용 렌더러 포함) ·
   무변경 파일(config.js·Code.gs·core.js·photos.js·qrcode-mini.js·consent-doc.js·consent-store.js) 유지 ·
   i18n.js csReprint/csPrintedOk/csPrintedSub/csReprintHint 4개 국어 · index.html 완료 화면(작은 재출력·중복 저장 줄 제거) ·
   admin.html 「🖨️ 다시 출력」 섹션·보관함 재출력 버튼·X6 자동 연결 안내 · x6-ble.js getDevices 자동 재연결 코드
E. 4개 국어 런타임 — IVI18N.t(lang, key) 새 키 값 일치 · en/ja/zh 한글 혼입 0
S. 서비스워커 — 새 컨텍스트에서 활성화 후 캐시는 iv-care-v43 하나뿐 · receipt58.js?v=43 프리캐시 · 로드 스크립트 9종 ?v=43
B. X6 자동 재연결 — mock navigator.bluetooth.getDevices(): 허용 기기 반환 → requestDevice 미호출 자동 연결 성공 ·
   연결 실패·무응답(4초 타임아웃)·허용 기기 없음 → requestDevice 폴백 · requestDevice 성공 시 lastDeviceId/Name 저장 · 재출력 시 재사용
K. 모바일 390×844 — 초기 큰 「🖨️ 사전 문진표 출력」 → (mock X6 성공 출력) → 「✅ 출력 요청 완료」 + 「다음 환자분 · 처음으로」 강조 +
   작은 「재출력」 → 재출력 클릭 시 X6 재호출(저장 스냅샷과 같은 58mm 캔버스) · 다운로드 0 · 개인정보 외부 전송 0 · 콘솔 에러 0 ·
   산출물 downloads/iv_v43_after_print_reprint_mobile.png
L. en/ja/zh 완료 화면 — 새 문구 4개 국어 반영
R. admin.html — 「🖨️ 다시 출력」 탭(최신순 목록: 시각·성명·코스·금액) · 「재출력 (X6)」 클릭 → X6 직출력 · 보관함 「재출력」 버튼 ·
   기존 저장분(printSnapshot 없음) 복원 · 미지원 브라우저 안내 · 콘솔 에러 0 · 외부 전송 0(성명·서명) ·
   산출물 downloads/iv_v43_admin_reprint_tab_mobile.png
G. 회귀 — v42(큰 버튼 문구·안내) · v41(결과 화면 #openConsent 하나·#resultPrint 없음·서명 화면 확인/닫기만·저장 되읽기 검증) ·
   v40(단일 출력·X6 전용·실패 시 큰 버튼 유지·미지원 안내) · v39(키오스크 숨은 진입·환자 화면 관리자 링크 0) · 환자 화면 배합금기 0
Q. 58mm 렌더러 동등성 — v42(HEAD) 와 v43 receipt58.js 캔버스가 픽셀 단위로 동일

usage: LD_LIBRARY_PATH=/workspace/.libdeps/root/usr/lib/x86_64-linux-gnu \\
       python3 tools/verify-v43.py [out_dir]
       전체 실행은 약 4~5분이라 셸 제한(300초)에 걸리기 쉽다 — 아래 두 번으로 나눠 실행한다(둘 다 ALL PASS 확인).
       V43_PARTS=A,E,S,B,K  (약 70초 · 189 PASS)   /   V43_PARTS=L,R,G,Q  (약 234초 · 82 PASS)
"""
import importlib.util
import os
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("v41", HERE / "verify-v41.py")
v41 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v41)

from playwright.sync_api import sync_playwright  # noqa: E402

SRC_ROOT = HERE.parent
DOWN = pathlib.Path("/workspace/downloads")
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path("/workspace/work/v43/verify")
OUT.mkdir(parents=True, exist_ok=True)
DOWN.mkdir(parents=True, exist_ok=True)

V42_REF = "e6e9f50"   # 직전 배포 v42
VER = "43"
failures = v41.failures
check = v41.check

EXPECT = {
    "ko": {
        "csReprint": "재출력", "csPrintedOk": "출력 요청 완료",
        "csPrintedSub": "사전 문진표를 프린터로 보냈어요.", "csReprintHint": "종이가 없거나 걸렸을 때만 눌러 주세요.",
    },
    "ja": {
        "csReprint": "再印刷", "csPrintedOk": "印刷を送信しました",
        "csPrintedSub": "事前問診票をプリンターに送信しました。", "csReprintHint": "用紙切れや詰まったときだけ押してください。",
    },
    "zh": {
        "csReprint": "重新打印", "csPrintedOk": "已发送打印请求",
        "csPrintedSub": "预问诊表已发送到打印机。", "csReprintHint": "仅在缺纸或卡纸时请按。",
    },
    "en": {
        "csReprint": "Reprint", "csPrintedOk": "Print request sent",
        "csPrintedSub": "The pre-visit form was sent to the printer.", "csReprintHint": "Press only if the paper ran out or jammed.",
    },
}
ORDER = ["ko", "ja", "zh", "en"]          # i18n.js 안에서 나오는 순서
KEYS = ["csReprint", "csPrintedOk", "csPrintedSub", "csReprintHint"]
HANGUL_RE = re.compile(r"[\uAC00-\uD7A3]")
PROTECTED = ["config.js", "Code.gs", "core.js", "photos.js", "qrcode-mini.js", "consent-doc.js", "consent-store.js",
             "manifest.json", "V25_START_KR.md"]
CHANGED_OK = {"index.html", "i18n.js", "admin.html", "care.html", "sw.js", "x6-ble.js", "receipt58.js",
              "README.md", "tools/verify-v43.py"}


def git_out(args):
    return subprocess.run(["git"] + args, cwd=str(SRC_ROOT), capture_output=True, text=True, check=True).stdout


# ---------------------------------------------------------------------------
# X6 블루투스 모의 객체 — 실제 GATT 대신 메모리에서 쓰기 횟수만 센다.
# ---------------------------------------------------------------------------
BT_BASE_JS = """
(() => {
  window.__rdCalls = 0; window.__gdCalls = 0; window.__gattCalls = 0; window.__writes = 0;
  var writeChar = { properties: { writeWithoutResponse: true, write: true },
    writeValueWithoutResponse: function (b) { window.__writes++; return Promise.resolve(); },
    writeValue: function (b) { window.__writes++; return Promise.resolve(); } };
  var notifyChar = { startNotifications: function () { return Promise.resolve(); },
    addEventListener: function () {}, stopNotifications: function () { return Promise.resolve(); } };
  var svc = { getCharacteristic: function (u) { return Promise.resolve(String(u).indexOf('ae01') >= 0 ? writeChar : notifyChar); } };
  window.__mkDev = function (name, id, mode) {
    mode = mode || 'ok';
    return { id: id, name: name, addEventListener: function () {},
      gatt: { connected: false,
        connect: function () { window.__gattCalls++;
          if (mode === 'fail') return Promise.reject(new DOMException('connect failed', 'NetworkError'));
          if (mode === 'hang') return new Promise(function () {});
          this.connected = true; return Promise.resolve(); },
        disconnect: function () { this.connected = false; },
        getPrimaryService: function () { return Promise.resolve(svc); } } };
  };
})();
"""
BT_AUTO_OK = BT_BASE_JS + """
  window.__devs = [__mkDev('X6-ABC', 'dev-x6-1', 'ok')];
  Object.defineProperty(navigator, 'bluetooth', { configurable: true, value: {
    getDevices: function () { window.__gdCalls++; return Promise.resolve(window.__devs); },
    requestDevice: function () { window.__rdCalls++; return Promise.reject(new DOMException('cancel', 'NotFoundError')); }
  }});
  try { localStorage.setItem('ivc.x6.lastDeviceId', 'dev-x6-1'); localStorage.setItem('ivc.x6.lastDeviceName', 'X6-ABC'); } catch (e) {}
"""
BT_AUTO_BY_NAME = BT_BASE_JS + """
  window.__devs = [__mkDev('X6-NAME', 'id-other', 'ok')];
  Object.defineProperty(navigator, 'bluetooth', { configurable: true, value: {
    getDevices: function () { window.__gdCalls++; return Promise.resolve(window.__devs); },
    requestDevice: function () { window.__rdCalls++; return Promise.reject(new DOMException('cancel', 'NotFoundError')); }
  }});
"""
BT_AUTO_FAIL = BT_BASE_JS + """
  window.__devs = [__mkDev('X6-ABC', 'dev-x6-1', 'fail')];
  Object.defineProperty(navigator, 'bluetooth', { configurable: true, value: {
    getDevices: function () { window.__gdCalls++; return Promise.resolve(window.__devs); },
    requestDevice: function () { window.__rdCalls++; return Promise.reject(new DOMException('cancel', 'NotFoundError')); }
  }});
  try { localStorage.setItem('ivc.x6.lastDeviceId', 'dev-x6-1'); localStorage.setItem('ivc.x6.lastDeviceName', 'X6-ABC'); } catch (e) {}
"""
BT_AUTO_HANG = BT_BASE_JS + """
  window.__devs = [__mkDev('X6-ABC', 'dev-x6-1', 'hang')];
  Object.defineProperty(navigator, 'bluetooth', { configurable: true, value: {
    getDevices: function () { window.__gdCalls++; return Promise.resolve(window.__devs); },
    requestDevice: function () { window.__rdCalls++; return Promise.reject(new DOMException('cancel', 'NotFoundError')); }
  }});
  try { localStorage.setItem('ivc.x6.lastDeviceId', 'dev-x6-1'); localStorage.setItem('ivc.x6.lastDeviceName', 'X6-ABC'); } catch (e) {}
"""
BT_AUTO_EMPTY = BT_BASE_JS + """
  window.__devs = [];
  Object.defineProperty(navigator, 'bluetooth', { configurable: true, value: {
    getDevices: function () { window.__gdCalls++; return Promise.resolve(window.__devs); },
    requestDevice: function () { window.__rdCalls++; return Promise.reject(new DOMException('cancel', 'NotFoundError')); }
  }});
"""
BT_PAIR_OK = BT_BASE_JS + """
  window.__paired = __mkDev('X6-NEW', 'dev-new-7', 'ok');
  Object.defineProperty(navigator, 'bluetooth', { configurable: true, value: {
    requestDevice: function () { window.__rdCalls++; return Promise.resolve(window.__paired); }
  }});
"""
BT_AUTO_OK_FOR_K = BT_AUTO_OK     # 환자 화면 K·admin R 공용 — 허용 기기 자동 재연결 + requestDevice 미호출

TINY_PRINT_JS = """async () => {
  const c = document.createElement('canvas'); c.width = 384; c.height = 20;
  const g = c.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, 384, 20);
  try { await window.X6BLE.printCanvas(c); return { ok: true, state: window.X6BLE.getState() }; }
  catch (e) { return { ok: false, code: e && e.code, state: window.X6BLE.getState() }; }
}"""


def x6_fresh_page(browser, base, init_js):
    ctx, page, errs = v41.new_ctx(browser, init=init_js)
    page.goto(base + "/index.html?mode=iv", wait_until="load")
    v41.wait_chips(page)
    return ctx, page, errs


# ---------------------------------------------------------------------------
# A. 정적 점검
# ---------------------------------------------------------------------------
def part_a_static():
    print("\n== A. 정적 점검 — sw iv-care-v43 · ?v=43 · receipt58 공용 렌더러 · i18n 4개 국어 · admin 다시 출력 탭")
    sw = (SRC_ROOT / "sw.js").read_text(encoding="utf-8")
    idx = (SRC_ROOT / "index.html").read_text(encoding="utf-8")
    adm = (SRC_ROOT / "admin.html").read_text(encoding="utf-8")
    car = (SRC_ROOT / "care.html").read_text(encoding="utf-8")
    i18n = (SRC_ROOT / "i18n.js").read_text(encoding="utf-8")
    r58 = (SRC_ROOT / "receipt58.js").read_text(encoding="utf-8")
    x6 = (SRC_ROOT / "x6-ble.js").read_text(encoding="utf-8")

    check("var CACHE = 'iv-care-v43';" in sw, "sw.js: CACHE = 'iv-care-v43'")
    check(not re.search(r"iv-care-v\d+", sw.replace("iv-care-v43", "")), "sw.js: 옛 캐시 이름 없음")
    check("offline-first app shell, v43" in sw, "sw.js: 헤더 주석 v43")
    m = re.search(r"var ASSETS = \[(.*?)\];", sw, re.S)
    assets = m.group(1) if m else ""
    ajs = re.findall(r"'(\.[^']+\.js\?v=\d+)'", assets)
    check(len(ajs) == 9 and all(a.endswith("?v=43") for a in ajs), "sw.js ASSETS: 스크립트 9종 모두 ?v=43 — %s" % ajs)
    check("./receipt58.js?v=43" in ajs, "sw.js ASSETS: 공용 58mm 렌더러 ./receipt58.js?v=43 프리캐시")
    check("?v=42" not in sw and "iv-care-v42" not in sw, "sw.js: ?v=42·iv-care-v42 없음")

    for name, html, n in (("index.html", idx, 9), ("admin.html", adm, 8), ("care.html", car, 1)):
        vs = re.findall(r"<script src=\"\./([a-z0-9-]+\.js)\?v=(\d+)\"", html)
        check(len(vs) == n and all(v == "43" for _, v in vs),
              "%s: 스크립트 %d종 모두 ?v=43 — %s" % (name, n, [a + "?v=" + v for a, v in vs]))
        check("?v=42" not in html and "?v=41" not in html, "%s: 옛 버전 쿼리(?v=42/41) 없음" % name)
    check("src=\"./receipt58.js?v=43\"" in idx and "src=\"./receipt58.js?v=43\"" in adm,
          "index·admin 모두 공용 렌더러 receipt58.js?v=43 를 불러온다")
    check("src=\"./x6-ble.js?v=43\"" in adm and "src=\"./qrcode-mini.js?v=43\"" in adm,
          "admin.html: X6 전송 x6-ble.js · QR qrcode-mini.js 를 함께 불러온다(X6 연결 로직 재사용)")

    # 무변경 파일 — v42(e6e9f50) 대비 바뀐 파일은 허용 목록 안에만
    changed = set(x.strip() for x in git_out(["diff", "--name-only", V42_REF]).splitlines() if x.strip())
    untracked = set(x.strip() for x in git_out(["ls-files", "--others", "--exclude-standard"]).splitlines()
                    if x.strip() and "__pycache__" not in x)
    allchg = changed | untracked
    check(allchg <= CHANGED_OK, "v42(e6e9f50) 대비 변경·추가 파일이 허용 목록 안 — %s" % sorted(allchg - CHANGED_OK))
    for p in PROTECTED:
        check(p not in allchg, "무변경 유지: %s" % p)
    for name in ("config.js", "Code.gs", "core.js", "photos.js", "qrcode-mini.js", "consent-doc.js", "consent-store.js"):
        now = (SRC_ROOT / name).read_bytes()
        old = v41.git_show_bytes(V42_REF, name)
        check(now == old, "%s 내용 v42(e6e9f50)과 동일" % name)
    check("receipt58.js" in allchg, "신규 공용 렌더러 receipt58.js")

    # receipt58.js — 공용 58mm 렌더러 (네트워크·i18n 의존 없음)
    check("root.IVR58 = { WIDTH: WIDTH, BASE: BASE, FONT: FONT, wrapText: wrapText, canvas: canvas, fileName: fileName };" in r58,
          "receipt58.js: window.IVR58 공개(canvas·wrapText·fileName)")
    check("var WIDTH = 384;" in r58 and "function canvas(spec){" in r58 and "function wrapText(ctx, text, maxW){" in r58,
          "receipt58.js: 384px 1비트 캔버스 렌더러·줄바꿈 공용 함수")
    check("T('" not in r58 and "careUrl" not in r58 and "fetch(" not in r58 and "XMLHttpRequest" not in r58,
          "receipt58.js: i18n(T)·페이지 상태(careUrl)·네트워크에 의존하지 않는 순수 캔버스 렌더러")
    check("spec.qr" in r58 and "spec.labels" in r58, "receipt58.js: QR 주소·라벨을 spec 에서 받는다(스냅샷 재출력용)")
    # index.html — 렌더러 중복 없음(본체는 receipt58.js 한 곳)
    body_layout = idx.count("function layout(ctx, draw){")
    check(body_layout == 0, "index.html: 58mm 레이아웃 본체 없음(중복 0) — receipt58.js 한 곳 (%d)" % body_layout)
    check("function thermal58Canvas(spec){ return window.IVR58.canvas(spec); }" in idx,
          "index.html: thermal58Canvas 가 IVR58.canvas 로 위임")
    check("function wrapThermalText(ctx, text, maxW){ return window.IVR58.wrapText(ctx, text, maxW); }" in idx,
          "index.html: wrapThermalText 위임 유지")
    check("qr: careUrl(), labels: { price: T('priceLabel'), unknown: T('hvUnknown') }" in idx,
          "index.html: spec(plan/package/check)에 qr·labels 포함")

    # index.html — 완료 화면(v43): 큰 버튼 → 출력 성공 뒤 「출력 요청 완료」+ 작은 「재출력」 + 다음 환자 강조
    check(idx.count('id="consentBigPrint"') == 1, "index.html: #consentBigPrint 1개")
    check('id="consentBigPrintTxt">사전 문진표 출력</span>' in idx, "index.html: 정적 폴백 라벨 '사전 문진표 출력' (v42 유지)")
    check(idx.count('id="consentReprintBtn"') == 1 and 'id="consentReprintTxt">재출력<' in idx,
          "index.html: 작은 재출력 버튼 #consentReprintBtn · 라벨 '재출력'")
    check('id="consentPrintedOkTxt">출력 요청 완료<' in idx and 'id="consentPrintedBox"' in idx,
          "index.html: 출력 성공 상태 #consentPrintedBox · '출력 요청 완료'")
    check('id="consentPrintWrap"' in idx, "index.html: 큰 버튼 영역 #consentPrintWrap 분리(출력 성공 시 숨김)")
    check("cdone-saved" not in idx and "cdoneSavedTxt" not in idx,
          "index.html: 상단 녹색 배지와 중복이던 아래 💾 저장 완료 줄(cdone-saved/cdoneSavedTxt) 제거")
    check("function setConsentPrinted(on){" in idx and "done.classList.toggle('is-printed', !!on)" in idx,
          "index.html: 출력 성공 후 화면 전환 setConsentPrinted → #consentDone.is-printed")
    check(".consent__done.is-printed .cdone-next{" in idx and "background:#1E6B5A" in idx,
          "index.html: is-printed 일 때 「다음 환자분 · 처음으로」 강조(진한 초록)")
    check(".cdone-reprint{" in idx and "min-height:46px" in idx, "index.html: 재출력 작은 보조 버튼 스타일(46px · 큰 버튼 88px 보다 작음)")
    check("if (kind !== 'check' && $('#consentDone') && !$('#consentDone').hidden && kind === consentPrintKind()) setConsentPrinted(true);" in idx,
          "index.html: X6 출력 성공(await X6BLE.printCanvas) 뒤에만 완료 상태로 전환")
    check("printSnapshot: consentPrintSnapshot()," in idx and "function consentPrintSnapshot()" in idx,
          "index.html: 동의서 저장 레코드에 printSnapshot(사전 문진표 스냅샷) 함께 저장")
    check("printSnapshot:" in idx and "fetch(" not in idx.split("function consentPrintSnapshot()")[1].split("function showConsentDone")[0],
          "index.html: 스냅샷 저장은 태블릿 로컬 레코드에만(외부 전송 없음)")
    check("T('csPrintedOk')" in idx and "T('csPrintedSub')" in idx and "T('csReprint')" in idx and "T('csReprintHint')" in idx,
          "index.html: 새 문구가 i18n csPrintedOk/csPrintedSub/csReprint/csReprintHint 를 그대로 사용")
    check("T('csDoneHintX6')" in idx and "T('csDonePrint')" in idx and "T('csDoneSub')" in idx,
          "index.html: v42 큰 버튼 문구·안내 키 유지")

    # i18n.js — 4개 국어 새 문구
    for k in KEYS:
        vals = re.findall(r"(?<![A-Za-z0-9_])" + k + r":\s*'((?:[^'\\]|\\.)*)'", i18n)
        check(len(vals) == 4, "i18n.js: %s 항목 4개 국어 — %d개" % (k, len(vals)))
        for lang, v in zip(ORDER, vals):
            check(v == EXPECT[lang][k], "i18n.js [%s] %s = '%s'" % (lang, k, v))
    check("csReprint: '재출력'" in i18n and "csReprint: '再印刷'" in i18n and "csReprint: '重新打印'" in i18n and "csReprint: 'Reprint'" in i18n,
          "i18n.js: 재출력 / 再印刷 / 重新打印 / Reprint")
    check("csDonePrint: '사전 문진표 출력'" in i18n, "i18n.js: v42 csDonePrint 유지")

    # admin.html — 「🖨️ 다시 출력」 탭 + 보관함 재출력 + 자동 연결 안내
    check('id="reprintSection"' in adm and 'id="reprintList"' in adm and '<h2 class="sec-title">🖨️ 다시 출력</h2>' in adm,
          "admin.html: 「🖨️ 다시 출력」 섹션(#reprintSection · #reprintList)")
    check(adm.find('id="reprintSection"') < adm.find('id="archiveSection"'),
          "admin.html: 다시 출력 섹션이 동의서 보관함 바로 위에 있다")
    check("재출력 (X6)" in adm, "admin.html: 각 행에 「재출력 (X6)」 버튼")
    check("data-act=\"reprint\"" in adm and '>재출력</button>' in adm, "admin.html: 동의서 보관함 버튼 옆에도 「재출력」 버튼")
    check("function reprintRecord(e){" in adm and "X6BLE.printCanvas(cv)" in adm and "IVR58.canvas(reprintSpec(e))" in adm,
          "admin.html: 재출력 = IVR58.canvas(스냅샷 or 기본 필드 복원) → X6BLE.printCanvas (중복 구현 없음)")
    check("function reprintFallbackSpec(e)" in adm and "printSnapshot" in adm,
          "admin.html: printSnapshot 이 없는 기존 저장분은 기본 필드로 58mm 사전 문진표 복원")
    check("chrome://flags/#enable-web-bluetooth-new-permissions-backend" in adm and "<b>Enabled</b>" in adm,
          "admin.html: 병원 태블릿 1회 설정 안내(chrome://flags … → Enabled → 재시작)")
    # v43 추가: default(테스트 계정)는 이 태블릿 전체 보기 · 다른 병원 ID는 배지 · 특정 병원은 안내 1줄
    check("if (clinic === 'default'){" in adm and "archiveItems = all;" in adm,
          "admin.html: clinic === 'default'(테스트/샘플 계정)는 이 태블릿에 저장된 전체 동의서를 보관함·다시 출력에 표시")
    check("arch-clinic-badge" in adm and "다른 병원 ID · " in adm,
          "admin.html: 다른 병원 ID로 저장된 항목에 작은 배지(다른 병원 ID · clinic)")
    check("'참고: 이 태블릿에 다른 병원 ID(' + ids.join(', ') + ')로 저장된 동의서 ' + others.length + '건이 있어요.'" in adm,
          "admin.html: 특정 병원 계정 — 다른 병원 ID 저장분이 있으면 상단 1줄 안내")
    check('id="archiveOtherNote"' in adm and 'id="reprintOtherNote"' in adm, "admin.html: 보관함·다시 출력 상단 안내 요소")
    check("clinic: CLINIC," in idx and "function normClinic(s){" in idx and "var CLINIC = normClinic(QS.get('clinic') || QS.get('c'));" in idx,
          "index.html: 저장 레코드의 clinic = 현재 화면의 clinic 값(CLINIC) — admin 의 clinic 정규화와 동일 규칙")
    kiosk = adm.split('id="kioskGuide"')[1].split("</div>\n  </section>")[0]
    check("chrome://flags/#enable-web-bluetooth-new-permissions-backend" in kiosk,
          "admin.html: 자동 연결 안내가 #kioskGuide(안드로이드 가이드) 안에 있다")
    check("페어링 창 없이 마지막 X6 프린터에 자동으로 연결" in kiosk, "admin.html: 안내 문구 — 페어링 창 없이 마지막 X6 프린터에 자동 연결")

    # x6-ble.js — getDevices 자동 재연결
    check("ivc.x6.lastDeviceId" in x6 and "ivc.x6.lastDeviceName" in x6, "x6-ble.js: 마지막 기기 id/이름을 localStorage 에 기억")
    check("navigator.bluetooth.getDevices" in x6 and "async function silentReconnect()" in x6,
          "x6-ble.js: getDevices() 로 이전에 허용된 기기에 조용히 재연결")
    check("SILENT_TIMEOUT_MS = 4000" in x6, "x6-ble.js: 자동 재연결 시도 4초 타임아웃")
    check("rememberDevice(device);" in x6 and "rememberDevice(device)" in x6, "x6-ble.js: 연결 성공 때마다 마지막 기기 저장")
    check("requestDevice({" in x6 and "navigator.bluetooth.requestDevice" in x6, "x6-ble.js: requestDevice() 페어링 창 폴백 유지")
    check("fetch(" not in x6 and "XMLHttpRequest" not in x6, "x6-ble.js: 네트워크 요청 없음(BLE 로컬)")

    # 회귀 표식
    check(idx.count('id="openConsent"') == 1 and 'id="resultPrint"' not in idx,
          "v41 유지: 결과 화면 단일 액션 #openConsent · #resultPrint 없음")
    check('id="consentPrint"' not in idx and 'id="consentPng"' not in idx and 'data-consent-58=' not in idx,
          "v41/v40 유지: 서명 화면 인쇄·PNG 버튼 없음 · data-consent-58 설정 없음")
    check("res.ok === true && res.verified === true" in idx and 'id="consentRetry"' in idx,
          "v41 유지: 저장 되읽기 검증(verified) 뒤에만 완료 · 실패 시 재시도")
    check("kiosk39" in idx and "v37" in idx, "v39/v37 유지: 키오스크 숨은 진입·동의서 완료 흐름")


# ---------------------------------------------------------------------------
# E. 4개 국어 런타임
# ---------------------------------------------------------------------------
def part_e_i18n(browser):
    print("\n== E. 4개 국어 런타임 — IVI18N.t(lang, key)")
    v41.SITE["offline"] = False
    v41.SITE["files"] = v41.blank_config(v41.state_now())
    httpd, base = v41.start_server()
    try:
        ctx, page, errs = v41.new_ctx(browser, init=v41.NO_BT_JS)
        page.goto(base + "/index.html?mode=iv", wait_until="load")
        v41.wait_chips(page)
        trans = page.evaluate("""(args) => {
          const out = {};
          for (const l of args.langs) { out[l] = {}; for (const k of args.keys) out[l][k] = String(window.IVI18N.t(l, k)); }
          return out;
        }""", {"langs": ["ko", "en", "ja", "zh"], "keys": KEYS})
        for lang in ("ko", "en", "ja", "zh"):
            for k in KEYS:
                check(trans[lang][k] == EXPECT[lang][k], "[%s] t(%s) = '%s'" % (lang, k, trans[lang][k]))
            joined = " ".join(trans[lang][k] for k in KEYS)
            if lang == "ko":
                check(HANGUL_RE.search(joined) is not None, "[ko] 새 문구 한글")
            else:
                check(HANGUL_RE.search(joined) is None, "[%s] 한글 혼입 0" % lang)
        check(errs == [], "E 콘솔/페이지 에러 0건 (%s)" % errs[:3])
        ctx.close()
    finally:
        httpd.shutdown()


# ---------------------------------------------------------------------------
# S. 서비스워커 캐시
# ---------------------------------------------------------------------------
def part_s_sw(browser):
    print("\n== S. 서비스워커 — 단일 캐시 iv-care-v43 · 캐시된 파일 새 버전")
    v41.SITE["offline"] = False
    v41.SITE["files"] = v41.blank_config(v41.state_now())
    httpd, base = v41.start_server()
    try:
        ctx, page, errs = v41.new_ctx(browser, init=v41.BT_CANCEL_JS)
        page.goto(base + "/index.html?mode=iv", wait_until="load")
        v41.wait_chips(page)
        page.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=40000)
        snap = v41.wait_sw_active(page, "iv-care-v43")
        check(snap.get("keys") == ["iv-care-v43"], "캐시는 iv-care-v43 하나뿐 — %s" % snap)
        ents = v41.cache_entries(page, "iv-care-v43")
        want = ["/config.js?v=43", "/core.js?v=43", "/photos.js?v=43", "/i18n.js?v=43", "/qrcode-mini.js?v=43",
                "/consent-doc.js?v=43", "/consent-store.js?v=43", "/x6-ble.js?v=43", "/receipt58.js?v=43",
                "/index.html", "/admin.html", "/care.html"]
        check(all(w in ents for w in want), "iv-care-v43 캐시에 ?v=43 JS 9종 + HTML 3종 프리캐시")
        check(not any(e.endswith(".js") for e in ents), "iv-care-v43 캐시에 버전 없는 .js 항목 없음")
        ci = v41.cache_text(page, "iv-care-v43", "./i18n.js?v=43") or ""
        check("csReprint: '재출력'" in ci and "csPrintedOk: '출력 요청 완료'" in ci, "캐시된 i18n.js?v=43 에 새 문구")
        hi = v41.cache_text(page, "iv-care-v43", "./index.html") or ""
        check("?v=43" in hi and 'id="consentReprintBtn"' in hi, "캐시된 index.html 이 ?v=43 · 재출력 버튼 포함")
        r58 = v41.cache_text(page, "iv-care-v43", "./receipt58.js?v=43") or ""
        check("root.IVR58" in r58, "캐시된 receipt58.js?v=43 적재")
        srcs = v41.script_srcs(page)
        check(len(srcs) == 9 and all(s.endswith("?v=43") for s in srcs), "로드된 스크립트 9종 ?v=43")
        check(errs == [], "S 콘솔/페이지 에러 0건 (%s)" % errs[:3])
        ctx.close()
    finally:
        httpd.shutdown()


# ---------------------------------------------------------------------------
# B. X6 자동 재연결 (getDevices)
# ---------------------------------------------------------------------------
def part_b_autoconnect(browser):
    print("\n== B. X6 자동 재연결 — getDevices 허용 기기 · 실패/무응답/없음 시 requestDevice 폴백")
    v41.SITE["offline"] = False
    v41.SITE["files"] = v41.blank_config(v41.state_now())
    httpd, base = v41.start_server()
    try:
        # B1. 저장된 id 일치 + getDevices 허용 기기 → 조용히 자동 연결, requestDevice 0회
        ctx, page, errs = x6_fresh_page(browser, base, BT_AUTO_OK)
        r = page.evaluate(TINY_PRINT_JS)
        st = r.get("state") or {}
        check(r.get("ok") is True and st.get("status") == "done", "B1: getDevices 허용 기기로 출력 성공(status=done) — %s" % r.get("code"))
        check(page.evaluate("() => window.__gdCalls") == 1, "B1: navigator.bluetooth.getDevices() 1회 호출")
        check(page.evaluate("() => window.__rdCalls") == 0, "B1: requestDevice() 페어링 창 0회 (자동 재연결)")
        check(page.evaluate("() => window.__gattCalls") == 1 and page.evaluate("() => window.__writes") > 20,
              "B1: gatt.connect 1회 · 실제 BLE 쓰기 %d회" % page.evaluate("() => window.__writes"))
        logtxt = "\n".join(st.get("log") or [])
        check("자동 재연결 성공" in logtxt, "B1: 진단 로그에 '자동 재연결 성공'")
        prefs = page.evaluate("() => [localStorage.getItem('ivc.x6.lastDeviceId'), localStorage.getItem('ivc.x6.lastDeviceName')]")
        check(prefs == ["dev-x6-1", "X6-ABC"], "B1: lastDeviceId/lastDeviceName 저장 — %s" % prefs)
        # 같은 페이지에서 다시 출력 → getDevices/requestDevice 재호출 없이 기존 연결 재사용
        r2 = page.evaluate(TINY_PRINT_JS)
        check(r2.get("ok") is True and page.evaluate("() => window.__gdCalls") == 1 and page.evaluate("() => window.__rdCalls") == 0,
              "B1: 두 번째 출력은 기존 GATT 연결 재사용(getDevices·requestDevice 재호출 0)")
        check(errs == [], "B1 콘솔/페이지 에러 0건 (%s)" % errs[:3])
        ctx.close()

        # B2. 저장된 id 가 없어도 X6 이름 필터 일치 → 자동 연결
        ctx, page, errs = x6_fresh_page(browser, base, BT_AUTO_BY_NAME)
        r = page.evaluate(TINY_PRINT_JS)
        check(r.get("ok") is True and page.evaluate("() => window.__rdCalls") == 0,
              "B2: 저장 id 없어도 X6 이름(X6-NAME) 기기로 자동 재연결 · requestDevice 0회")
        prefs = page.evaluate("() => [localStorage.getItem('ivc.x6.lastDeviceId'), localStorage.getItem('ivc.x6.lastDeviceName')]")
        check(prefs == ["id-other", "X6-NAME"], "B2: 연결 성공 뒤 새 기기 id/이름을 다시 저장 — %s" % prefs)
        check(errs == [], "B2 콘솔/페이지 에러 0건 (%s)" % errs[:3])
        ctx.close()

        # B3. 허용 기기 연결 실패 → requestDevice 폴백
        ctx, page, errs = x6_fresh_page(browser, base, BT_AUTO_FAIL)
        r = page.evaluate(TINY_PRINT_JS)
        check(page.evaluate("() => window.__gdCalls") == 1 and page.evaluate("() => window.__rdCalls") == 1,
              "B3: 자동 재연결 실패 → requestDevice() 폴백 1회 호출")
        logtxt = "\n".join((r.get("state") or {}).get("log") or [])
        check("자동 재연결 실패" in logtxt, "B3: 진단 로그에 '자동 재연결 실패' 후 폴백")
        check(r.get("ok") is False and r.get("code") == "cancelled", "B3: 선택 창 취소 → 오류 코드 cancelled — %s" % r.get("code"))
        check(errs == [], "B3 콘솔/페이지 에러 0건 (%s)" % errs[:3])
        ctx.close()

        # B4. 허용 기기 없음(getDevices → []) → requestDevice 폴백
        ctx, page, errs = x6_fresh_page(browser, base, BT_AUTO_EMPTY)
        r = page.evaluate(TINY_PRINT_JS)
        check(page.evaluate("() => window.__gdCalls") == 1 and page.evaluate("() => window.__rdCalls") == 1,
              "B4: 허용 기기 0대 → requestDevice() 폴백")
        ctx.close()

        # B5. getDevices 무응답 → 4초 타임아웃 뒤 requestDevice 폴백
        ctx, page, errs = x6_fresh_page(browser, base, BT_AUTO_HANG)
        t0 = page.evaluate("() => Date.now()")
        r = page.evaluate(TINY_PRINT_JS)
        dt = page.evaluate("() => Date.now()") - t0
        check(page.evaluate("() => window.__rdCalls") == 1, "B5: 자동 재연결 4초 무응답 타임아웃 → requestDevice() 폴백")
        check(3500 <= dt <= 12000, "B5: 타임아웃 대기 약 4초 뒤 폴백 — %dms" % dt)
        logtxt = "\n".join((r.get("state") or {}).get("log") or [])
        check("4초 초과" in logtxt or "시간 초과" in logtxt, "B5: 진단 로그에 타임아웃 기록")
        ctx.close()

        # B6. getDevices 미지원(기존 브라우저) → requestDevice 로 연결 성공 · 성공 뒤 lastDevice 저장
        ctx, page, errs = x6_fresh_page(browser, base, BT_PAIR_OK)
        r = page.evaluate(TINY_PRINT_JS)
        st = r.get("state") or {}
        check(r.get("ok") is True and st.get("status") == "done", "B6: getDevices 없는 브라우저 — requestDevice 경로로 연결·출력 성공")
        check(page.evaluate("() => window.__rdCalls") == 1, "B6: requestDevice 1회 호출")
        prefs = page.evaluate("() => [localStorage.getItem('ivc.x6.lastDeviceId'), localStorage.getItem('ivc.x6.lastDeviceName')]")
        check(prefs == ["dev-new-7", "X6-NEW"], "B6: requestDevice 연결 성공 뒤에도 lastDeviceId/Name 저장 — %s" % prefs)
        check(errs == [], "B6 콘솔/페이지 에러 0건 (%s)" % errs[:3])
        ctx.close()
    finally:
        httpd.shutdown()


# ---------------------------------------------------------------------------
# K. 모바일 390×844 — 완료 화면 → 출력 → 출력 요청 완료 + 재출력
# ---------------------------------------------------------------------------
def run_to_consent_done(page, lang="ko", name="홍길동"):
    v41.open_consent_form(page)
    page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(350)
    v41.fill_sign(page, name)
    page.click("#consentConfirm")
    page.wait_for_function("() => { const d = document.querySelector('#consentDone'); return d && !d.hidden; }", timeout=8000)
    page.wait_for_timeout(500)


INITIAL_JS = """() => {
  const big = document.querySelector('#consentBigPrint');
  const box = document.querySelector('#consentPrintedBox');
  const wrap = document.querySelector('#consentPrintWrap');
  const rp = document.querySelector('#consentReprintBtn');
  const next = document.querySelector('#consentDoneNext');
  const cs = getComputedStyle(big), ns = getComputedStyle(next);
  const rb = big.getBoundingClientRect(), rr = rp.getBoundingClientRect();
  return {
    bigVis: !!(big && big.offsetParent !== null), bigTxt: big ? big.innerText.replace(/\\s+/g, ' ').trim() : '',
    printWrapHidden: wrap ? wrap.hidden : null, boxHidden: box ? box.hidden : null,
    rpVis: !!(rp && rp.offsetParent !== null), rpTxt: rp ? rp.innerText.trim() : '',
    nextTxt: next.innerText.replace(/\\s+/g, ' ').trim(),
    nextBg: ns.backgroundColor, nextFs: parseFloat(ns.fontSize), nextH: Math.round(next.getBoundingClientRect().height),
    bigH: Math.round(rb.height), bigFs: parseFloat(cs.fontSize),
    isPrinted: document.querySelector('#consentDone').classList.contains('is-printed'),
    doneTxt: document.querySelector('#consentDone').innerText
  };
}"""

PRINTED_JS = """() => {
  const big = document.querySelector('#consentBigPrint');
  const wrap = document.querySelector('#consentPrintWrap');
  const box = document.querySelector('#consentPrintedBox');
  const rp = document.querySelector('#consentReprintBtn');
  const next = document.querySelector('#consentDoneNext');
  const ok = document.querySelector('#consentPrintedOk');
  const ns = getComputedStyle(next), rs = getComputedStyle(rp);
  const rbox = box.getBoundingClientRect(), rr = rp.getBoundingClientRect(), rn = next.getBoundingClientRect();
  return {
    bigVis: !!(big && big.offsetParent !== null),
    wrapHidden: wrap ? wrap.hidden : null, boxHidden: box ? box.hidden : null,
    okTxt: ok ? ok.innerText.replace(/\\s+/g, ' ').trim() : '',
    subTxt: document.querySelector('#consentPrintedSub').innerText.trim(),
    rpVis: !!(rp && rp.offsetParent !== null), rpTxt: rp.innerText.replace(/\\s+/g, ' ').trim(),
    rpH: Math.round(rr.height), rpW: Math.round(rr.width), rpFs: parseFloat(rs.fontSize), rpDisabled: rp.disabled,
    hintTxt: document.querySelector('#consentReprintHint').innerText.trim(),
    nextTxt: next.innerText.replace(/\\s+/g, ' ').trim(), nextBg: ns.backgroundColor, nextFs: parseFloat(ns.fontSize), nextH: Math.round(rn.height),
    isPrinted: document.querySelector('#consentDone').classList.contains('is-printed'),
    rpX6: rp.getAttribute('data-x6-print'),
    rpInView: rr.top >= 0 && rr.bottom <= window.innerHeight,
    nextInView: rn.top >= 0 && rn.bottom <= window.innerHeight,
    boxTop: Math.round(rbox.top), vh: window.innerHeight,
    doneTxt: document.querySelector('#consentDone').innerText
  };
}"""

CANVAS_HASH_JS = """(cv) => {
  const d = cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data;
  let h = 2166136261 >>> 0;
  for (let i = 0; i < d.length; i += 4) { const v = d[i] < 128 ? 1 : 0; h ^= (v + i); h = Math.imul(h, 16777619) >>> 0; }
  return [cv.width, cv.height, h];
}"""
WRAP_PRINT_JS = """() => { const o = window.X6BLE.printCanvas; window.__cvs = []; window.__pc = 0;
  window.X6BLE.printCanvas = function (cv) { window.__pc++; window.__cvs.push(cv); return o.call(window.X6BLE, cv); }; }"""


def part_k_mobile(browser):
    print("\n== K. 모바일 390×844 — 초기 큰 출력 버튼 → 출력 성공 → ✅ 출력 요청 완료 + 작은 재출력 → 재출력 X6 재호출")
    v41.SITE["offline"] = False
    v41.SITE["files"] = v41.blank_config(v41.state_now())
    httpd, base = v41.start_server()
    try:
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, accept_downloads=True)
        ctx.add_init_script(BT_AUTO_OK_FOR_K)
        page = ctx.new_page()
        errs, downloads, reqs = [], [], []
        page.on("console", lambda m: errs.append("CONSOLE " + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)))
        page.on("download", lambda d: downloads.append(d))

        def on_req(r):
            reqs.append((r.method, r.url, r.post_data or ""))
        page.on("request", on_req)
        page.goto(base + "/index.html?mode=iv", wait_until="load")
        v41.wait_chips(page)
        run_to_consent_done(page, "ko", "김보관")

        # 초기 상태 — 큰 버튼 하나 + 중복 저장 줄 제거
        st0 = page.evaluate(INITIAL_JS)
        check(st0["bigVis"] is True and st0["bigTxt"] == "🖨️ 사전 문진표 출력",
              "K 초기: 큰 버튼 보임 '🖨️ 사전 문진표 출력' — '%s'" % st0["bigTxt"])
        check(st0["boxHidden"] is True and st0["rpVis"] is False and st0["isPrinted"] is False,
              "K 초기: 완료 표시·작은 재출력 버튼은 숨김 · is-printed 아님")
        check(st0["doneTxt"].count("동의서 저장 완료") == 1 and "💾" not in st0["doneTxt"],
              "K 초기: 중복이던 아래 💾 동의서 저장 완료 줄 제거(배지 1곳만)")
        check(st0["nextBg"].replace(" ", "") in ("rgb(255,253,251)", "rgba(0,0,0,0)") or st0["nextH"] <= 60,
              "K 초기: 다음 환자 버튼은 아직 보조 스타일(bg=%s h=%d)" % (st0["nextBg"], st0["nextH"]))
        check(st0["bigH"] >= 78, "K 초기: 큰 버튼 높이 %dpx" % st0["bigH"])

        # 저장 레코드에 printSnapshot 스냅샷(같은 사전 문진표 데이터)
        rows = page.evaluate("async () => await window.IVCONSENT_STORE.list()")
        check(len(rows) == 1 and rows[0].get("patientName") == "김보관", "K: IndexedDB 보관함에 1건 저장(김보관)")
        ps = rows[0].get("printSnapshot") or {}
        spec = ps.get("spec") or {}
        check(ps.get("kind") == "plan" and spec.get("title") and isinstance(spec.get("rows"), list) and len(spec.get("rows") or []) == 3
              and len(spec.get("sections") or []) == 2 and spec.get("qr") and (spec.get("labels") or {}).get("price"),
              "K: 저장 레코드 printSnapshot — kind=%s · title=%s · rows=%d · sections=%d · qr=%s" % (
                  ps.get("kind"), spec.get("title"), len(spec.get("rows") or []), len(spec.get("sections") or []), bool(spec.get("qr"))))

        # 출력 전 — 외부 요청 0건 확인용 기준
        ext_before = [r for r in reqs if not r[1].startswith(base)]
        check(len(ext_before) == 0, "K: 저장까지 외부 요청 0건 (요청 %d건 모두 로컬)" % len(reqs))

        page.evaluate(WRAP_PRINT_JS)
        page.click("#consentBigPrint")
        page.wait_for_function("() => { const b = document.querySelector('#consentPrintedBox'); return b && !b.hidden; }", timeout=90000)
        page.wait_for_timeout(500)
        st = page.evaluate(PRINTED_JS)
        check(st["bigVis"] is False and st["wrapHidden"] is True, "K 출력 후: 큰 버튼 숨김 (실수로 또 누르지 않음)")
        check(st["boxHidden"] is False and st["isPrinted"] is True, "K 출력 후: #consentPrintedBox 표시 · #consentDone.is-printed")
        check(st["okTxt"] == "✅ 출력 요청 완료", "K 출력 후: '✅ 출력 요청 완료' 표시 — '%s'" % st["okTxt"])
        check(st["subTxt"] == "사전 문진표를 프린터로 보냈어요.", "K 출력 후: 안내 '%s'" % st["subTxt"])
        check(st["rpVis"] is True and st["rpTxt"] == "재출력", "K 출력 후: 작은 「재출력」 버튼 보임 — '%s'" % st["rpTxt"])
        check(st["rpX6"] == "plan", "K 출력 후: 재출력 버튼이 X6 인쇄 경로(data-x6-print=plan)에 연결")
        check(st["rpH"] <= 56 and st["rpFs"] <= 16 and st["rpW"] < 390 * 0.6,
              "K 출력 후: 재출력은 작은 보조 버튼 — %dx%dpx · 글자 %.1fpx" % (st["rpW"], st["rpH"], st["rpFs"]))
        check(st["nextTxt"] == "다음 환자분 · 처음으로", "K 출력 후: 다음 환자 버튼 — '%s'" % st["nextTxt"])
        check(st["nextBg"].replace(" ", "") == "rgb(30,107,90)" and st["nextH"] >= 64 and st["nextFs"] >= 19,
              "K 출력 후: 「다음 환자분 · 처음으로」 강조(초록 %s · %dpx · %.1fpx)" % (st["nextBg"], st["nextH"], st["nextFs"]))
        check(st["hintTxt"] == "종이가 없거나 걸렸을 때만 눌러 주세요.", "K 출력 후: 재출력 안내 — '%s'" % st["hintTxt"])
        check("접수표" not in st["doneTxt"] and "블루투스 출력" not in st["doneTxt"], "K 출력 후: 완료 화면에 옛 문구 '접수표'·'블루투스 출력' 0")
        check(st["rpInView"] is True and st["nextInView"] is True, "K 출력 후: 재출력 버튼과 다음 환자 버튼이 390×844 화면 안에 보임")

        # X6 호출 — 자동 재연결(getDevices)로 requestDevice 없이 실제 BLE 쓰기까지
        check(page.evaluate("() => window.__pc") == 1, "K 출력 후: X6BLE.printCanvas 1회 호출")
        check(page.evaluate("() => window.__rdCalls") == 0 and page.evaluate("() => window.__gdCalls") == 1,
              "K 출력 후: getDevices 자동 재연결(1회) · requestDevice 0회")
        w1 = page.evaluate("() => window.__writes")
        check(w1 > 500, "K 출력 후: X6 BLE 쓰기 %d회(58mm 384px 이미지 전송)" % w1)
        check(page.evaluate("() => X6BLE.getState().status") == "done" and page.evaluate("() => X6BLE.getState().busy") is False,
              "K 출력 후: X6 상태 done · busy 아님")
        check(len(downloads) == 0, "K 출력 후: 다운로드 0건(직출력 전용)")

        # 스냅샷·첫 출력 캔버스 해시 — 같은 데이터인지
        h = page.evaluate("""async (H) => {
          const rows = await window.IVCONSENT_STORE.list(); const spec = rows[0].printSnapshot.spec;
          const hash = new Function('return ' + H)(); const cv = window.IVR58.canvas(spec);
          return { snap: hash(cv), first: hash(window.__cvs[0]) };
        }""", CANVAS_HASH_JS)
        check(h["snap"] == h["first"] and h["snap"][0] == 384 and h["snap"][1] > 200,
              "K: 출력한 58mm 캔버스가 저장 스냅샷과 동일 (384×%d · 해시 %s)" % (h["snap"][1], h["snap"][2]))

        # 산출물 스크린샷 — 출력 후 상태 + 아래 작은 재출력 버튼
        try:
            page.evaluate("() => { const m = document.querySelector('#consentModal .modal__panel'); if (m) m.scrollTop = 0; }")
        except Exception:  # noqa: BLE001
            pass
        page.wait_for_timeout(400)
        shot = DOWN / "iv_v43_after_print_reprint_mobile.png"
        page.screenshot(path=str(shot))
        w_, h_ = v41.png_size(shot)
        check(shot.exists() and shot.stat().st_size > 15000 and w_ == 390 and h_ == 844,
              "산출물 downloads/iv_v43_after_print_reprint_mobile.png 저장 (%sx%s · %d bytes)" % (
                  w_, h_, shot.stat().st_size if shot.exists() else 0))

        # 재출력 클릭 → X6 재호출 · 같은 스냅샷 캔버스
        before_calls = page.evaluate("() => window.__pc")
        before_w = page.evaluate("() => window.__writes")
        page.click("#consentReprintBtn")
        page.wait_for_function("(b) => window.__pc > b && X6BLE.getState().status === 'done' && !X6BLE.getState().busy",
                               arg=before_calls, timeout=90000)
        page.wait_for_timeout(400)
        check(page.evaluate("() => window.__pc") == before_calls + 1,
              "K 재출력: «재출력» 클릭 → X6BLE.printCanvas 재호출 (%d → %d)" % (before_calls, page.evaluate("() => window.__pc")))
        check(page.evaluate("() => window.__writes") > before_w + 500,
              "K 재출력: X6 BLE 쓰기 다시 %d회 → 총 %d회" % (page.evaluate("() => window.__writes") - before_w, page.evaluate("() => window.__writes")))
        h2 = page.evaluate("""(H) => { const hash = new Function('return ' + H)(); return hash(window.__cvs[window.__cvs.length - 1]); }""", CANVAS_HASH_JS)
        check(h2 == h["snap"], "K 재출력: 재출력 캔버스 = 저장 스냅샷과 동일 (384×%d)" % h2[1])
        st2 = page.evaluate(PRINTED_JS)
        check(st2["isPrinted"] is True and st2["boxHidden"] is False and st2["rpTxt"] == "재출력" and st2["rpDisabled"] is False,
              "K 재출력: 완료 상태 유지 · 재출력 버튼 다시 활성")
        check(page.evaluate("() => window.__rdCalls") == 0, "K 재출력: requestDevice 0회 유지(기존 연결 재사용)")

        # 개인정보 외부 전송 0건 — 모든 요청이 로컬 서버(127.0.0.1)뿐 · 성명·서명이 요청 본문에 없음
        ext = [r for r in reqs if not r[1].startswith(base)]
        check(len(ext) == 0, "K: 외부 도메인 요청 0건 (전체 %d건 로컬) — %s" % (len(reqs), [r[1][:40] for r in ext[:3]]))
        check(all("김보관" not in (r[1] + (r[2] or "")) and "data:image/png" not in (r[1] + (r[2] or "")) for r in reqs),
              "K: 어떤 요청에도 성명·서명 데이터 없음")
        check(all(r[0] == "GET" for r in reqs), "K: POST 요청 0건")
        check(errs == [], "K 콘솔/페이지 에러 0건 (%s)" % errs[:3])

        # 다음 환자 버튼 → 모달 닫힘(처음으로)
        page.click("#consentDoneNext")
        page.wait_for_timeout(500)
        check(page.evaluate("() => document.querySelector('#consentModal').hidden") is True,
              "K: 「다음 환자분 · 처음으로」 → 동의서 모달 닫힘")
        ctx.close()
    finally:
        httpd.shutdown()


# ---------------------------------------------------------------------------
# L. en/ja/zh 완료 화면
# ---------------------------------------------------------------------------
def part_l_langs(browser):
    print("\n== L. en/ja/zh 완료 화면 — 새 문구 4개 국어")
    v41.SITE["offline"] = False
    v41.SITE["files"] = v41.blank_config(v41.state_now())
    httpd, base = v41.start_server()
    try:
        for lang in ("en", "ja", "zh"):
            ctx, page, errs = v41.new_ctx(browser, init=BT_AUTO_OK_FOR_K)
            page.goto(base + "/index.html?mode=iv&lang=" + lang, wait_until="load")
            v41.wait_chips(page)
            run_to_consent_done(page, lang, "Hong")
            g = page.evaluate("""() => ({
              big: document.querySelector('#consentBigPrint').innerText.replace(/\\s+/g, ' ').trim(),
              ok: document.querySelector('#consentPrintedOkTxt').textContent.trim(),
              sub: document.querySelector('#consentPrintedSub').textContent.trim(),
              rp: document.querySelector('#consentReprintTxt').textContent.trim(),
              hint: document.querySelector('#consentReprintHint').textContent.trim(),
              next: document.querySelector('#consentDoneNext').textContent.trim()
            })""")
            e = EXPECT[lang]
            big_label = {"en": "Print Pre-visit Form", "ja": "事前問診票を印刷", "zh": "打印预问诊表"}[lang]
            check(g["big"] == "🖨️ " + big_label, "[%s] 초기 큰 버튼 라벨 — '%s'" % (lang, g["big"]))
            check(g["ok"] == e["csPrintedOk"], "[%s] 출력 요청 완료 — '%s'" % (lang, g["ok"]))
            check(g["sub"] == e["csPrintedSub"], "[%s] 안내 — '%s'" % (lang, g["sub"]))
            check(g["rp"] == e["csReprint"] and g["hint"] == e["csReprintHint"], "[%s] 재출력 버튼 '%s' · 안내 '%s'" % (lang, g["rp"], g["hint"]))
            check(HANGUL_RE.search(g["ok"] + g["sub"] + g["rp"] + g["hint"]) is None, "[%s] 새 문구 한글 혼입 0" % lang)
            check(errs == [], "[%s] 콘솔/페이지 에러 0건 (%s)" % (lang, errs[:3]))
            ctx.close()
    finally:
        httpd.shutdown()


# ---------------------------------------------------------------------------
# R. admin.html — 다시 출력 탭 · 보관함 재출력 · 기존 저장분 · 미지원 안내 · 개인정보
# ---------------------------------------------------------------------------
def part_r_admin(browser):
    print("\n== R. admin.html — 「🖨️ 다시 출력」 탭 · 저장된 사전 문진표 재출력 (X6) · 보관함 재출력 · 기존 저장분 복원 · default 계정 전체 보기")
    v41.SITE["offline"] = False
    SITE_BACKUP = v41.SITE["files"]
    httpd, base = v41.start_server()
    try:
        v41.SITE["files"] = v41.blank_config(v41.state_now())
        ctx = browser.new_context(viewport={"width": 390, "height": 844})
        ctx.add_init_script(BT_AUTO_OK_FOR_K)

        # 기본(default) 환자 화면을 먼저 열어 — 다른 병원 ID(h-test1) 화면이 쓸 설정을 이 브라우저 저장소에 심는다
        page = ctx.new_page()
        errs = []
        page.on("console", lambda m: errs.append("CONSOLE " + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)))
        page.goto(base + "/index.html?mode=iv", wait_until="load")
        v41.wait_chips(page)
        seed = page.evaluate("""() => { try {
            const d = { clinic: '테스트이비인후과', products: window.IVCORE.PRODUCTS, courses: window.IVCORE.COURSES,
                        packages: window.IVCORE.PACKAGES, showPrice: true, priceRev: 2 };
            localStorage.setItem('ivc.data.h-test1', JSON.stringify(d)); return d.courses.length;
          } catch (e) { return -1; } }""")
        check(seed > 0, "R: 다른 병원 ID(h-test1) 환자 화면용 설정을 이 기기 저장소에 준비(%d개 코스)" % seed)

        # 1) 다른 병원 ID(clinic=h-test1) 환자 화면에서 먼저 저장 — entry.clinic 이 현재 clinic 값과 일치하는지
        ph = ctx.new_page()
        herrs = []
        ph.on("console", lambda m: herrs.append("CONSOLE " + m.text) if m.type == "error" else None)
        ph.on("pageerror", lambda e: herrs.append("PAGEERR " + str(e)))
        ph.goto(base + "/index.html?mode=iv&clinic=h-test1", wait_until="load")
        v41.wait_chips(ph)
        check(ph.locator("#clinicLabel").inner_text().strip() == "테스트이비인후과", "R: ?clinic=h-test1 환자 화면 — 병원명 '테스트이비인후과'")
        run_to_consent_done(ph, "ko", "이타원")
        rows_h = v41.store_list(ph)
        rec_h = [r for r in rows_h if r.get("patientName") == "이타원"]
        check(len(rec_h) == 1 and rec_h[0].get("clinic") == "h-test1",
              "R: ?clinic=h-test1 환자 화면에서 저장한 레코드의 clinic 이 현재 clinic 값과 일치 — '%s'" % (rec_h[0].get("clinic") if rec_h else None))
        check(bool((rec_h[0].get("printSnapshot") or {}).get("spec")) if rec_h else False, "R: h-test1 저장 레코드에도 printSnapshot.spec")
        check(herrs == [], "R(h-test1 환자 화면): 콘솔/페이지 에러 0건 (%s)" % herrs[:3])
        ph.close()

        # 2) 기본(default) 병원 환자 화면에서 저장 — printSnapshot 포함
        run_to_consent_done(page, "ko", "김보관")
        rows = v41.store_list(page)
        me = [r for r in rows if r.get("patientName") == "김보관"]
        check(len(me) == 1 and (me[0].get("clinic") or "default") == "default",
              "R: 기본 환자 화면에서 저장한 레코드의 clinic == 'default' — '%s'" % (me[0].get("clinic") if me else None))
        check(bool((me[0].get("printSnapshot") or {}).get("spec")), "R: 저장 레코드에 printSnapshot.spec 있음")
        course_saved = me[0].get("courseName", "") if me else ""
        price_saved = me[0].get("priceText", "") if me else ""
        # printSnapshot 이 없는 '기존 저장분' 1건 추가(하위 호환) — 김보관보다 60초 전
        page.evaluate("""async () => {
          const rs = await window.IVCONSENT_STORE.list(); const r = rs.filter(x => x.patientName === '김보관')[0];
          const legacy = JSON.parse(JSON.stringify(r)); delete legacy.printSnapshot;
          legacy.id = 'clegacy43'; legacy.patientName = '박기존'; legacy.createdAt = (r.createdAt || Date.now()) - 60000;
          await window.IVCONSENT_STORE.save(legacy);
        }""")

        # 3) admin.html — 같은 컨텍스트의 새 탭(기본 clinic=default · 테스트/샘플 계정), 로그인용 mock 동기화 URL
        files = v41.state_now()
        files["config.js"] = b"window.IVC_CONFIG = { syncUrl: 'https://script.google.com/macros/s/MOCK/exec' };\n"
        v41.SITE["files"] = files
        mock = v41.MockApi()
        areqs = []

        def mock_handle(route):
            rq = route.request
            areqs.append((rq.method, rq.url, rq.post_data or ""))
            mock.handle(route)
        ctx.route("**/script.google.com/**", mock_handle)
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
        ap.wait_for_selector("#reprintList .reprint-item", timeout=10000)
        ap.wait_for_timeout(400)

        # default(테스트 계정) — 이 태블릿에 저장된 전체 3건(김보관·박기존·이타원)이 보관함·다시 출력 모두에 보인다
        check(ap.evaluate("() => document.querySelector('#clinicSelect').value") == "default", "R: 테스트 계정 기본 clinic=default 로 로그인")
        arch_n = ap.locator("#archiveList .arch-item").count()
        check(arch_n == 3, "R: default 테스트 계정 — 동의서 보관함에 다른 병원 ID 저장분까지 전체 3건 표시 (%d건)" % arch_n)
        items = ap.locator("#reprintList .reprint-item")
        check(items.count() == 3, "R: default 테스트 계정 — 다시 출력 목록에도 전체 3건 (%d건)" % items.count())
        arch_txt = ap.locator("#archiveList").inner_text()
        check("김보관" in arch_txt and "박기존" in arch_txt and "이타원" in arch_txt,
              "R: default 보관함 목록에 김보관(default)·박기존(default)·이타원(h-test1) 모두 표시")
        badges = ap.locator("#archiveList .arch-clinic-badge")
        check(badges.count() == 1 and "h-test1" in badges.first.inner_text() and "다른 병원" in badges.first.inner_text(),
              "R: default 보관함 — 다른 병원 ID(h-test1) 항목에 작은 배지 '다른 병원 ID · h-test1' (1개)")
        rbad = ap.locator("#reprintList .arch-clinic-badge")
        check(rbad.count() == 1 and "h-test1" in rbad.first.inner_text(),
              "R: default 다시 출력 목록에도 다른 병원 ID(h-test1) 배지 1개")
        check(ap.evaluate("() => document.querySelector('#archiveOtherNote').hidden") is True
              and ap.evaluate("() => document.querySelector('#reprintOtherNote').hidden") is True,
              "R: default 계정은 '다른 병원 ID' 안내 줄 없음(전체를 보여 주므로)")

        # 다시 출력 탭/섹션
        sec = ap.locator("#reprintSection")
        check(sec.is_visible(), "R: #reprintSection 「🖨️ 다시 출력」 탭 보임")
        stxt = sec.inner_text()
        check("🖨️ 다시 출력" in stxt and "X6 블루투스 프린터로 다시 출력" in stxt, "R: 섹션 제목·설명 문구")
        first_txt = items.nth(0).inner_text().replace("\n", " | ")
        check("김보관" in first_txt and course_saved in first_txt and price_saved in first_txt,
              "R: 각 행에 시각 · 환자 성명 · 선택 코스 · 금액 표시(최신순 첫 행 김보관) — '%s'" % first_txt[:120])
        check("이타원" in items.nth(1).inner_text(), "R: 다시 출력 목록 최신순 — 김보관(default) 다음이 이타원(h-test1)")
        check(re.search(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}", first_txt) is not None, "R: 행에 저장 시각 표시")
        rb = ap.locator("#reprintList [data-reprint]")
        check(rb.count() == 3 and all(rb.nth(i).inner_text().strip() == "재출력 (X6)" for i in range(rb.count())),
              "R: 각 행에 「재출력 (X6)」 버튼")
        check("기존 저장분" in items.nth(2).inner_text(), "R: printSnapshot 없는 기존 저장분은 '기존 저장분' 표시")
        # 보관함 버튼 옆 재출력
        ab = ap.locator('#archiveList button[data-act="reprint"]')
        check(ab.count() == 3 and all(ab.nth(i).inner_text().strip() == "재출력" for i in range(ab.count())),
              "R: 동의서 보관함 행에도 「재출력」 버튼 (보기/인쇄 · PNG 저장 · 삭제 옆)")
        check(ap.locator('#archiveList button[data-act="view"]').count() == 3 and ap.locator('#archiveList button[data-act="png"]').count() == 3
              and ap.locator('#archiveList button[data-act="del"]').count() == 3,
              "R: 보관함 기존 버튼(보기/인쇄·PNG 저장·삭제) 유지")
        # X6 자동 연결 안내 (키오스크 가이드)
        guide = ap.locator("#kioskGuide").inner_text()
        check("chrome://flags/#enable-web-bluetooth-new-permissions-backend" in guide and "Enabled" in guide and "자동" in guide,
              "R: #kioskGuide 에 병원 태블릿 1회 자동 연결 설정 안내")
        check("아이패드" not in guide and "iPad" not in guide, "R: 안내는 안드로이드만(v40 유지) · 아이패드 문구 0")

        # 산출물 — 다시 출력 탭/목록 화면 (390×844)
        try:
            ap.wait_for_function("() => document.querySelector('#toast').hidden", timeout=6000)
        except Exception:  # noqa: BLE001
            pass
        shot = DOWN / "iv_v43_admin_reprint_tab_mobile.png"
        ap.evaluate("() => { const e = document.querySelector('#reprintSection'); if (e && e.scrollIntoView) e.scrollIntoView({ block: 'start' }); }")
        ap.wait_for_timeout(350)
        ap.screenshot(path=str(shot))
        ws, hs = v41.png_size(shot)
        check(shot.exists() and shot.stat().st_size > 15000 and ws == 390 and hs == 844,
              "산출물 downloads/iv_v43_admin_reprint_tab_mobile.png 저장 (%sx%s · %d bytes)" % (ws, hs, shot.stat().st_size if shot.exists() else 0))

        # 재출력 (X6) 클릭 → X6 직출력 호출 + 성공 안내 + 같은 스냅샷 캔버스
        ap.evaluate(WRAP_PRINT_JS)
        rb.first.click()
        ap.wait_for_function("() => { const n = document.querySelector('#reprintNote'); return n && !n.hidden && n.className.indexOf('is-ok') >= 0; }", timeout=90000)
        ap.wait_for_timeout(300)
        note = ap.locator("#reprintNote").inner_text().strip()
        check("김보관" in note and "사전 문진표를 다시 출력했어요" in note, "R: 「재출력 (X6)」 클릭 → X6 직출력 성공 안내 — '%s'" % note)
        check(ap.evaluate("() => window.__pc") == 1 and ap.evaluate("() => window.__writes") > 500,
              "R: X6BLE.printCanvas 1회 호출 · BLE 쓰기 %d회" % ap.evaluate("() => window.__writes"))
        check(ap.evaluate("() => window.__rdCalls") == 0 and ap.evaluate("() => window.__gdCalls") == 1,
              "R: admin 에서도 getDevices 자동 재연결(1회) · requestDevice 0회")
        hr = ap.evaluate("""async (H) => {
          const rows = await window.IVCONSENT_STORE.list(); const r = rows.filter(x => x.patientName === '김보관')[0];
          const hash = new Function('return ' + H)();
          return { snap: hash(window.IVR58.canvas(r.printSnapshot.spec)), sent: hash(window.__cvs[0]) };
        }""", CANVAS_HASH_JS)
        check(hr["snap"] == hr["sent"] and hr["sent"][0] == 384,
              "R: admin 재출력 캔버스 = 저장된 printSnapshot 과 동일 (384×%d)" % hr["sent"][1])

        # 보관함의 「재출력」 버튼 — 기존 저장분(printSnapshot 없음) → 기본 필드로 복원해 재출력
        before = ap.evaluate("() => window.__pc")
        w0 = ap.evaluate("() => window.__writes")
        ab.nth(2).click()
        ap.wait_for_function("(b) => window.__pc > b && X6BLE.getState().status === 'done' && !X6BLE.getState().busy", arg=before, timeout=90000)
        ap.wait_for_timeout(300)
        note2 = ap.locator("#reprintNote").inner_text().strip()
        check("박기존" in note2 and ap.evaluate("() => window.__pc") == before + 1 and ap.evaluate("() => window.__writes") > w0 + 100,
              "R: 보관함 「재출력」 — 기존 저장분(printSnapshot 없음)도 기본 필드로 58mm 복원해 X6 재출력 — '%s'" % note2)
        hl = ap.evaluate("""(H) => { const hash = new Function('return ' + H)(); const cv = window.__cvs[window.__cvs.length - 1]; return hash(cv); }""", CANVAS_HASH_JS)
        check(hl[0] == 384 and hl[1] > 100, "R: 기존 저장분 재출력 캔버스 384×%d" % hl[1])

        # 개인정보 — admin 의 외부 요청(모의 시트)에 성명·서명 없음 · 로컬 IndexedDB 만 사용
        check(all("김보관" not in (x[1] + (x[2] or "")) and "이타원" not in (x[1] + (x[2] or "")) and "data:image/png" not in (x[1] + (x[2] or ""))
                  for x in areqs),
              "R: admin 외부 요청(모의 시트 %d건)에 성명·서명 데이터 없음" % len(areqs))
        ext = [r for r in areqs if "script.google.com" not in r[1]]
        check(len(ext) == 0, "R: admin 외부 요청은 설정 동기화(모의)뿐 — 재출력 중 외부 전송 0건")
        check(aerrs == [] and errs == [], "R: admin·환자 콘솔/페이지 에러 0건 (%s / %s)" % (errs[:2], aerrs[:2]))
        ap.close()

        # 4) 특정 병원 계정(clinic=h-test1) — 본인 병원 항목만 + 다른 병원 ID 안내 1줄
        ap2 = ctx.new_page()
        aerrs2 = []
        ap2.on("console", lambda m: aerrs2.append("CONSOLE " + m.text) if m.type == "error" else None)
        ap2.on("pageerror", lambda e: aerrs2.append("PAGEERR " + str(e)))
        ap2.on("dialog", lambda d: d.accept())
        ap2.goto(base + "/admin.html?clinic=h-test1", wait_until="load")
        ap2.wait_for_selector("#loginView:not([hidden])", timeout=15000)
        ap2.fill("#loginId", "soomedicare")
        ap2.fill("#loginPassword", "owner-pw")
        ap2.click("#loginBtn")
        ap2.wait_for_selector("#editorView:not([hidden])", timeout=15000)
        ap2.wait_for_selector("#archiveList .arch-item", timeout=10000)
        ap2.wait_for_timeout(500)
        check(ap2.evaluate("() => document.querySelector('#clinicSelect').value") == "h-test1", "R(h-test1): 특정 병원 clinic=h-test1 로 로그인")
        a2n = ap2.locator("#archiveList .arch-item").count()
        check(a2n == 1 and "이타원" in ap2.locator("#archiveList").inner_text(),
              "R(h-test1): 특정 병원 계정 — 보관함에는 본인 병원 항목 1건(이타원)만 (%d건)" % a2n)
        r2n = ap2.locator("#reprintList .reprint-item").count()
        check(r2n == 1 and "이타원" in ap2.locator("#reprintList").inner_text(),
              "R(h-test1): 다시 출력 목록에도 본인 병원 항목 1건만 (%d건)" % r2n)
        check(ap2.locator("#archiveList .arch-clinic-badge").count() == 0 and ap2.locator("#reprintList .arch-clinic-badge").count() == 0,
              "R(h-test1): 본인 병원 목록에는 '다른 병원' 배지 없음")
        want_note = "참고: 이 태블릿에 다른 병원 ID(default)로 저장된 동의서 2건이 있어요."
        note_a = ap2.locator("#archiveOtherNote")
        note_r = ap2.locator("#reprintOtherNote")
        check(note_a.is_visible() and note_a.inner_text().strip() == want_note,
              "R(h-test1): 보관함 상단 1줄 안내 — '%s'" % note_a.inner_text().strip())
        check(note_r.is_visible() and note_r.inner_text().strip() == want_note,
              "R(h-test1): 다시 출력 상단에도 같은 1줄 안내")
        check("김보관" not in ap2.locator("#archiveList").inner_text() and "박기존" not in ap2.locator("#archiveList").inner_text(),
              "R(h-test1): 다른 병원 ID(default) 항목은 목록에 섞이지 않음")
        check(aerrs2 == [], "R(h-test1): 콘솔/페이지 에러 0건 (%s)" % aerrs2[:3])
        ctx.close()
    finally:
        v41.SITE["files"] = SITE_BACKUP
        httpd.shutdown()



def part_r2_admin_unsupported(browser):
    print("\n== R2. admin.html 미지원 브라우저 — 짧은 안내 · 콘솔 에러 0")
    v41.SITE["offline"] = False
    SITE_BACKUP = v41.SITE["files"]
    httpd, base = v41.start_server()
    try:
        v41.SITE["files"] = v41.blank_config(v41.state_now())
        ctx = browser.new_context(viewport={"width": 390, "height": 844})
        ctx.add_init_script(v41.NO_BT_JS)
        page = ctx.new_page()
        page.goto(base + "/index.html?mode=iv", wait_until="load")
        v41.wait_chips(page)
        run_to_consent_done(page, "ko", "이미지원")
        # 미지원: 큰 버튼 클릭 → 완료 상태로 넘어가지 않고 짧은 안내
        page.click("#consentBigPrint")
        page.wait_for_timeout(500)
        st = page.evaluate("""() => ({ boxHidden: document.querySelector('#consentPrintedBox').hidden,
          bigVis: !!document.querySelector('#consentBigPrint').offsetParent,
          err: document.querySelector('#consentPrintErr').innerText.trim() })""")
        check(st["boxHidden"] is True and st["bigVis"] is True, "R2(환자): 미지원 기기 — 출력 성공 아님(큰 버튼 유지·완료 표시 안 함)")
        check("블루투스" in st["err"], "R2(환자): 미지원 안내 표시 — '%s'" % st["err"][:50])
        files = v41.state_now()
        files["config.js"] = b"window.IVC_CONFIG = { syncUrl: 'https://script.google.com/macros/s/MOCK/exec' };\n"
        v41.SITE["files"] = files
        mock = v41.MockApi()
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
        ap.wait_for_timeout(600)
        rtxt = ap.locator("#reprintSection").inner_text()
        check("안드로이드 Chrome" in rtxt and "쓸 수 없어요" in rtxt, "R2(admin): 미지원 기기 — 다시 출력 목록에 짧은 안내")
        ara = ap.locator('#archiveList button[data-act="reprint"]')
        check(ara.count() == 1, "R2(admin): 보관함에는 항목 1건 · 재출력 버튼")
        ara.first.click()
        ap.wait_for_timeout(400)
        note = ap.locator("#reprintNote").inner_text().strip()
        check("쓸 수 없어요" in note, "R2(admin): 미지원 기기에서 재출력 클릭 → 짧은 안내 — '%s'" % note[:60])
        check(aerrs == [], "R2: admin 콘솔/페이지 에러 0건 (%s)" % aerrs[:3])
        ctx.close()
    finally:
        v41.SITE["files"] = SITE_BACKUP
        httpd.shutdown()


# ---------------------------------------------------------------------------
# G. 회귀 — v42·v41·v40·v39
# ---------------------------------------------------------------------------
def part_g_regression(browser):
    print("\n== G. 회귀 — v42 문구 · v41 단일 액션·서명 화면 2버튼 · v40 실패 시 큰 버튼 유지 · v39 키오스크 · 환자 화면 배합금기 0")
    v41.SITE["offline"] = False
    v41.SITE["files"] = v41.blank_config(v41.state_now())
    httpd, base = v41.start_server()
    try:
        # 결과 화면 → 동의서 서명 화면 (출력 전)
        ctx, page, errs = v41.new_ctx(browser, init=v41.BT_CANCEL_JS)
        page.goto(base + "/index.html?mode=iv", wait_until="load")
        v41.wait_chips(page)
        v41.run_flow_skin(page)
        res = page.locator("#resultView")
        res_txt = res.inner_text()
        check("배합금기" not in res_txt and "혼합 금지" not in res_txt and "별도 라인" not in res_txt,
              "G: 환자 결과 화면에 배합금기 문구 0 (v37 유지)")
        btns = v41.buttons_in(page, "#resultView")
        oc = [b for b in btns if b["id"] == "openConsent"]
        check(len(oc) == 1 and "이 수액으로 비급여 동의서 작성" in oc[0]["txt"],
              "G: 결과 화면 메인 액션「이 수액으로 비급여 동의서 작성」(#openConsent) 1개")
        check("resultPrint" not in res.inner_html(), "G: #resultPrint 없음 (v41 유지)")
        check(v41.result_forbidden_hits(res_txt) == [], "G: 결과 화면 금지 문구 0 %s" % v41.result_forbidden_hits(res_txt))
        page.locator("#resultInner .rec-card").first.click()
        page.wait_for_timeout(400)
        page.click("#openConsent")
        page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
        page.wait_for_timeout(350)
        form_btns = v41.buttons_in(page, "#consentModal .consent__acts")
        check([b["id"] for b in form_btns] == ["consentConfirm", "consentClose2"] and [b["txt"] for b in form_btns] == ["확인", "닫기"],
              "G: 동의서 서명 화면 액션 버튼은 확인·닫기 2개만 — %s" % [(b["id"], b["txt"]) for b in form_btns])
        ftxt = page.locator("#consentModal").inner_text()
        check(v41.forbidden_hits(ftxt) == [], "G: 서명 화면 금지 문구(80mm·PNG·티니프린트·네모닉…) 0 %s" % v41.forbidden_hits(ftxt))
        check(page.locator("#consentDone").is_hidden(), "G: 확인 전에는 완료 화면(출력 버튼·재출력) 숨김")
        # v42 큰 버튼 초기 문구 (아직 저장 전이라 모달 안) — 사전 확인용 정적 폴백
        check("사전 문진표 출력" in page.locator("#consentBigPrint").inner_text(),
              "G: 큰 버튼 문구 v42 유지 — '%s'" % page.locator("#consentBigPrint").inner_text().strip())
        check(errs == [], "G 콘솔/페이지 에러 0건 (%s)" % errs[:3])
        ctx.close()

        # v40 실패 유지: X6 연결 실패(취소 아님 — connect_failed) → 큰 버튼 그대로 + 인라인 오류 + 완료 표시 안 함
        ctx = browser.new_context(viewport={"width": 390, "height": 844})
        ctx.add_init_script(BT_PAIR_FAIL)
        page = ctx.new_page()
        errs2 = []
        page.on("console", lambda m: errs2.append("CONSOLE " + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs2.append("PAGEERR " + str(e)))
        page.goto(base + "/index.html?mode=iv", wait_until="load")
        v41.wait_chips(page)
        run_to_consent_done(page, "ko", "홍길동")
        page.click("#consentBigPrint")
        page.wait_for_function("() => { const e = document.querySelector('#consentPrintErr'); return e && !e.hidden && e.innerText.trim(); }", timeout=20000)
        page.wait_for_timeout(300)
        st = page.evaluate("""() => ({ boxHidden: document.querySelector('#consentPrintedBox').hidden,
          bigVis: !!document.querySelector('#consentBigPrint').offsetParent, isPrinted: document.querySelector('#consentDone').classList.contains('is-printed'),
          err: document.querySelector('#consentPrintErr').innerText.trim(), bigTxt: document.querySelector('#consentBigPrint').innerText.replace(/\\s+/g, ' ').trim() })""")
        check(st["boxHidden"] is True and st["isPrinted"] is False and st["bigVis"] is True,
              "G: X6 연결 실패 시 큰 버튼 그대로(완료 표시·재출력 전환 없음) → 다시 시도 가능")
        check("출력" in st["err"] or "실패" in st["err"] or "연결" in st["err"] or "프린터" in st["err"],
              "G: 실패 안내가 인라인으로 표시 — '%s'" % st["err"][:60])
        check(st["bigTxt"] == "🖨️ 사전 문진표 출력", "G: 실패 뒤 큰 버튼 라벨 원복 — '%s'" % st["bigTxt"])
        check(errs2 == [], "G(실패 경로) 콘솔/페이지 에러 0건 (%s)" % errs2[:3])
        ctx.close()
    finally:
        httpd.shutdown()


BT_PAIR_FAIL = BT_BASE_JS + """
  window.__paired = __mkDev('X6-NEW', 'dev-new-7', 'fail');
  Object.defineProperty(navigator, 'bluetooth', { configurable: true, value: {
    requestDevice: function () { window.__rdCalls++; return Promise.resolve(window.__paired); }
  }});
"""


# ---------------------------------------------------------------------------
# Q. 58mm 렌더러 동등성 — v42(HEAD) vs v43 receipt58.js
# ---------------------------------------------------------------------------
def part_q_equiv(browser):
    print("\n== Q. 58mm 렌더러 동등성 — v42(e6e9f50) 캔버스 == v43 receipt58.js 캔버스 (픽셀 단위)")
    HASH_JS = """() => {
      const spec = window.__ivThermal58Spec.plan();
      spec.when = '2027-01-02 (토) 12:00';   /* 두 버전을 같은 조건에서 비교하도록 시각 고정 */
      const cv = window.__ivThermal58Canvas(spec);
      const d = cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data;
      let h = 2166136261 >>> 0, black = 0;
      for (let i = 0; i < d.length; i += 4) { const v = d[i] < 128 ? 1 : 0; black += v; h ^= (v + i); h = Math.imul(h, 16777619) >>> 0; }
      return { w: cv.width, h: cv.height, black: black, hash: h };
    }"""
    SITE_BACKUP = v41.SITE["files"]
    v41.SITE["offline"] = False
    httpd, base = v41.start_server()
    try:
        res = {}
        for tag, files in (("v42", v41.state_from_ref(V42_REF)), ("v43", v41.state_now())):
            v41.SITE["files"] = v41.blank_config(files)
            ctx, page, errs = v41.new_ctx(browser, init=v41.BT_CANCEL_JS)
            page.goto(base + "/index.html?mode=iv", wait_until="load")
            v41.wait_chips(page)
            v41.open_consent_form(page)
            page.wait_for_timeout(300)
            res[tag] = page.evaluate(HASH_JS)
            if errs:
                check(False, "Q [%s] 콘솔 에러 — %s" % (tag, errs[:2]))
            ctx.close()
        check(res["v42"]["w"] == res["v43"]["w"] == 384 and res["v42"]["h"] == res["v43"]["h"],
              "Q: 캔버스 크기 동일 — v42 %dx%d · v43 %dx%d" % (res["v42"]["w"], res["v42"]["h"], res["v43"]["w"], res["v43"]["h"]))
        check(res["v42"]["black"] == res["v43"]["black"] and res["v42"]["hash"] == res["v43"]["hash"],
              "Q: 58mm 출력 픽셀 해시 동일 (검정 도트 %d · hash %s)" % (res["v43"]["black"], res["v43"]["hash"]))
    finally:
        v41.SITE["files"] = SITE_BACKUP
        httpd.shutdown()


def main():
    only = set(x.strip().upper() for x in os.environ.get("V43_PARTS", "").split(",") if x.strip())

    def want(k):
        return (not only) or (k in only)

    if want("A"):
        part_a_static()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        if want("E"):
            part_e_i18n(browser)
        if want("S"):
            part_s_sw(browser)
        if want("B"):
            part_b_autoconnect(browser)
        if want("K"):
            part_k_mobile(browser)
        if want("L"):
            part_l_langs(browser)
        if want("R"):
            part_r_admin(browser)
            part_r2_admin_unsupported(browser)
        if want("G"):
            part_g_regression(browser)
        if want("Q"):
            part_q_equiv(browser)
        browser.close()
    print("\n==================================================")
    print("%s · 산출물: %s" % ("ALL PASS" if not failures else str(len(failures)) + " FAIL", OUT))
    if failures:
        for f in failures:
            print("  -", f)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
