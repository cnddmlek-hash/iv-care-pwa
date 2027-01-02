"""v42 검증 — 동의서 완료 화면 큰 출력 버튼 문구 「🖨️ 블루투스 출력」 → 「🖨️ 사전 문진표 출력」 (4개 국어)

A. 정적 — sw.js `iv-care-v42` 단일 캐시 · index/admin/care 스크립트 `?v=42` · sw ASSETS `?v=42` ·
   무변경 파일(config.js·Code.gs·core.js·x6-ble.js·consent-doc.js·consent-store.js…) 무수정 ·
   i18n.js csDonePrint/csDoneSub/csDoneHintX6/csDoneAlt58 4개 국어 새 문구 · 옛 「접수표」 0 ·
   index.html 정적 폴백 「사전 문진표 출력」 · 🖨️ 아이콘 유지 · #consentBigPrint 1개
E. 4개 국어 런타임 — IVI18N.t(lang, key) 가 새 문구와 정확히 일치 · en/ja/zh 한글 혼입 0
S. 서비스워커 — 새 컨텍스트에서 활성화 후 캐시는 iv-care-v42 하나뿐 · 캐시된 index/i18n 이 새 버전
K. 모바일 390×844 — 피부 상담 → 추천 카드 → 비급여 동의서 작성 → 서명 → 확인(저장 검증) → 완료 화면:
   #consentBigPrint 안쪽 라벨이 정확히 「사전 문진표 출력」(화면상 「🖨️ 사전 문진표 출력」) ·
   위 안내(csDoneSub) 「…사전 문진표를 바로 출력하세요.」 · 아래 안내(csDoneHintX6) 「…사전 문진표를 바로 출력해요.」 ·
   완료 화면에 「접수표」 0 · 콘솔 에러 0 · 산출물 downloads/iv_v42_consent_done_print_label.png
L. 다른 3개 국어(en/ja/zh) 실제 화면 — 완료 화면까지 진행해 큰 버튼 라벨이 기대 문구와 정확히 일치 · 콘솔 에러 0

usage: LD_LIBRARY_PATH=/workspace/.libdeps/root/usr/lib/x86_64-linux-gnu \\
       python3 tools/verify-v42.py [out_dir]
       전체 실행은 약 2분. 셸 제한(300초)이 있으면 V42_PARTS=A,E / S / K / L 로 나눠 실행한다.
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
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path("/workspace/work/v42/verify")
OUT.mkdir(parents=True, exist_ok=True)

V41_REF = "6a7ac84"
VER = "42"
failures = v41.failures   # v41.check 가 같은 목록에 기록한다
check = v41.check

EXPECT = {
    "ko": {
        "csDonePrint": "사전 문진표 출력",
        "csDoneSub": "아래 큰 버튼을 눌러 사전 문진표를 바로 출력하세요.",
        "csDoneHintX6": "버튼을 누르면 X6 블루투스 프린터로 사전 문진표를 바로 출력해요.",
        "csDoneAlt58": "사전 문진표 출력 (블루투스)",
    },
    "ja": {
        "csDonePrint": "事前問診票を印刷",
        "csDoneSub": "下の大きなボタンを押して事前問診票を印刷してください。",
        "csDoneHintX6": "ボタンを押すと X6 Bluetooth プリンターで事前問診票を直接印刷します。",
        "csDoneAlt58": "事前問診票を印刷（Bluetooth）",
    },
    "zh": {
        "csDonePrint": "打印预问诊表",
        "csDoneSub": "请按下方的大按钮直接打印预问诊表。",
        "csDoneHintX6": "按下按钮即可通过 X6 蓝牙打印机直接打印预问诊表。",
        "csDoneAlt58": "打印预问诊表（蓝牙）",
    },
    "en": {
        "csDonePrint": "Print Pre-visit Form",
        "csDoneSub": "Tap the big button below to print the pre-visit form.",
        "csDoneHintX6": "Tap the button to print the pre-visit form directly on the X6 Bluetooth printer.",
        "csDoneAlt58": "Print pre-visit form (Bluetooth)",
    },
}
ORDER = ["ko", "ja", "zh", "en"]          # i18n.js 안에서 나오는 순서
KEYS = ["csDonePrint", "csDoneSub", "csDoneHintX6", "csDoneAlt58"]
# 옛 라벨·옛 용어. 'Bluetooth printer'/'蓝牙打印机' 같은 정상 문구(프린터 이름)는 걸리지 않게 뒤를 본다.
OLD_RE = re.compile(r"접수표|受付票|接诊单|[Rr]eceipt|블루투스 출력|Bluetooth 印刷|Bluetooth print(?!er)|蓝牙打印(?!机)")
def old_hits(s):
    return sorted(set(m.group(0) for m in OLD_RE.finditer(s)))
PROTECTED = ["config.js", "Code.gs", "core.js", "x6-ble.js", "photos.js", "qrcode-mini.js",
             "consent-doc.js", "consent-store.js", "manifest.json", "V25_START_KR.md"]
CHANGED_OK = {"index.html", "i18n.js", "admin.html", "care.html", "sw.js", "README.md", "tools/verify-v42.py"}
HANGUL_RE = re.compile(r"[\uAC00-\uD7A3]")


def git_out(args):
    return subprocess.run(["git"] + args, cwd=str(SRC_ROOT), capture_output=True, text=True, check=True).stdout


# ---------------------------------------------------------------------------
# A. 정적 점검
# ---------------------------------------------------------------------------
def part_a_static():
    print("\n== A. 정적 점검 — sw iv-care-v42 · ?v=42 · i18n 4개 국어 새 문구 · 무변경 파일")
    sw = (SRC_ROOT / "sw.js").read_text(encoding="utf-8")
    idx = (SRC_ROOT / "index.html").read_text(encoding="utf-8")
    adm = (SRC_ROOT / "admin.html").read_text(encoding="utf-8")
    car = (SRC_ROOT / "care.html").read_text(encoding="utf-8")
    i18n = (SRC_ROOT / "i18n.js").read_text(encoding="utf-8")

    check("var CACHE = 'iv-care-v42';" in sw, "sw.js: CACHE = 'iv-care-v42'")
    check(not re.search(r"iv-care-v\d+", sw.replace("iv-care-v42", "")), "sw.js: 옛 캐시 이름 없음")
    check("offline-first app shell, v42" in sw, "sw.js: 헤더 주석 v42")
    m = re.search(r"var ASSETS = \[(.*?)\];", sw, re.S)
    assets = m.group(1) if m else ""
    ajs = re.findall(r"'(\./[^']+\.js\?v=\d+)'", assets)
    check(len(ajs) == 8 and all(a.endswith("?v=42") for a in ajs), "sw.js ASSETS: 스크립트 8종 모두 ?v=42 — %s" % ajs)
    check("?v=41" not in sw, "sw.js: ?v=41 없음")

    for name, html, n in (("index.html", idx, 8), ("admin.html", adm, 5), ("care.html", car, 1)):
        vs = re.findall(r"<script src=\"\./([a-z0-9-]+\.js)\?v=(\d+)\"", html)
        check(len(vs) == n and all(v == "42" for _, v in vs),
              "%s: 스크립트 %d종 모두 ?v=42 — %s" % (name, n, [a + "?v=" + v for a, v in vs]))
        check("?v=41" not in html and "?v=40" not in html, "%s: 옛 버전 쿼리(?v=41/40) 없음" % name)

    # 무변경 파일 — v41 커밋(6a7ac84) 대비 바뀐 파일은 허용 목록 안에만
    changed = set(x.strip() for x in git_out(["diff", "--name-only", V41_REF]).splitlines() if x.strip())
    check(changed <= CHANGED_OK, "v41(6a7ac84) 대비 변경 파일이 허용 목록 안 — %s" % sorted(changed - CHANGED_OK))
    for f in ("index.html", "i18n.js", "admin.html", "care.html", "sw.js"):
        check(f in changed, "변경됨: %s" % f)
    for p in PROTECTED:
        check(p not in changed, "무변경 유지: %s" % p)
    for name in ("config.js", "Code.gs", "core.js", "x6-ble.js"):
        now = (SRC_ROOT / name).read_bytes()
        old = subprocess.run(["git", "show", V41_REF + ":" + name], cwd=str(SRC_ROOT), capture_output=True, check=True).stdout
        check(now == old, "%s 내용 v41(6a7ac84)과 동일" % name)

    # i18n.js — 4개 국어 csDone* 문구
    for k in KEYS:
        vals = re.findall(r"(?<![A-Za-z0-9_])" + k + r":\s*'((?:[^'\\]|\\.)*)'", i18n)
        check(len(vals) == 4, "i18n.js: %s 항목 4개 국어 4개 — %d개" % (k, len(vals)))
        for lang, v in zip(ORDER, vals):
            check(v == EXPECT[lang][k], "i18n.js [%s] %s = '%s'" % (lang, k, v))
    # 완료 화면 라벨·설명 키(csDonePrint/csDoneSub/csDoneHintX6/csDoneAlt58)에 옛 문구가 남지 않았는지.
    # csDoneHint58 은 버튼 라벨이 아니라 「이 기기에서는 블루투스 출력이 안 돼요」 안내(미사용 키)라 제외.
    bad_lines = []
    for line in i18n.splitlines():
        s = line.split("/*")[0]
        if any((k + ":") in s for k in KEYS):
            hit = old_hits(s)
            if hit:
                bad_lines.append((hit, s.strip()[:70]))
    check(bad_lines == [], "i18n.js 완료 화면 문구 키(csDonePrint/csDoneSub/csDoneHintX6/csDoneAlt58)에 옛 문구 0 — %s" % bad_lines[:3])
    check("csDonePrint: '사전 문진표 출력'" in i18n, "i18n.js: ko csDonePrint '사전 문진표 출력'")
    check("'접수표'" not in "".join(l for l in i18n.splitlines() if "csDone" in l), "i18n.js csDone 줄: '접수표' 0")

    # index.html — 정적 폴백 라벨 · 🖨️ 아이콘 유지 · 버튼 1개
    check(idx.count('id="consentBigPrint"') == 1, "index.html: #consentBigPrint 1개")
    check('id="consentBigPrintTxt">사전 문진표 출력</span>' in idx, "index.html: 정적 폴백 라벨 '사전 문진표 출력'")
    check('cdone-print-ico" aria-hidden="true">🖨️</span>' in idx, "index.html: 버튼 아이콘 🖨️ 유지 → 화면상 '🖨️ 사전 문진표 출력'")
    check(">블루투스 출력<" not in idx, "index.html: 정적 '블루투스 출력' 라벨 없음")
    check("T('csDonePrint')" in idx and "T('csDoneSub')" in idx and "T('csDoneHintX6')" in idx,
          "index.html: 완료 화면이 i18n csDonePrint/csDoneSub/csDoneHintX6 를 그대로 사용")
    check("v37" in idx and "kiosk39" in idx and "consentConfirm" in idx and "resultPrint" not in idx,
          "v41까지의 흐름 유지(키오스크 v39 · 서명 확인 · v41 결과 화면 단일 액션)")


# ---------------------------------------------------------------------------
# E. 4개 국어 런타임
# ---------------------------------------------------------------------------
def part_e_i18n(browser):
    print("\n== E. 4개 국어 런타임 — IVI18N.t(lang, key)")
    v41.SITE["offline"] = False
    v41.SITE["files"] = v41.blank_config(v41.state_now())
    httpd, base = v41.start_server()
    try:
        ctx, page, errs = v41.new_ctx(browser, init=v41.NO_BT_JS, viewport={"width": 390, "height": 844})
        page.goto(base + "/index.html?mode=iv", wait_until="load")
        v41.wait_chips(page)
        trans = page.evaluate("""(args) => {
          const out = {};
          for (const l of args.langs) { out[l] = {}; for (const k of args.keys) out[l][k] = String(window.IVI18N.t(l, k)); }
          return out;
        }""", {"langs": ["ko", "en", "ja", "zh"], "keys": KEYS + ["csDonePrinted", "csDoneBadge", "csDoneTitle"]})
        for lang in ("ko", "en", "ja", "zh"):
            for k in KEYS:
                check(trans[lang][k] == EXPECT[lang][k], "[%s] t(%s) = '%s'" % (lang, k, trans[lang][k]))
            joined = " ".join(trans[lang][k] for k in KEYS)
            check(old_hits(joined) == [], "[%s] csDone 번역 값에 옛 문구 0" % lang)
            if lang == "ko":
                check(HANGUL_RE.search(trans[lang]["csDonePrint"]) is not None, "[ko] csDonePrint 한글")
            else:
                check(HANGUL_RE.search(joined) is None, "[%s] 한글 혼입 0" % lang)
            check(trans[lang]["csDonePrinted"] and trans[lang]["csDonePrinted"] != "csDonePrinted",
                  "[%s] csDonePrinted 유지 — '%s'" % (lang, trans[lang]["csDonePrinted"]))
        check(errs == [], "E 콘솔/페이지 에러 0건 (%s)" % errs[:3])
        ctx.close()
    finally:
        httpd.shutdown()


# ---------------------------------------------------------------------------
# S. 서비스워커 캐시
# ---------------------------------------------------------------------------
def part_s_sw(browser):
    print("\n== S. 서비스워커 — 단일 캐시 iv-care-v42 · 캐시된 파일 새 버전")
    v41.SITE["offline"] = False
    v41.SITE["files"] = v41.blank_config(v41.state_now())
    httpd, base = v41.start_server()
    try:
        ctx, page, errs = v41.new_ctx(browser, init=v41.BT_CANCEL_JS)
        page.goto(base + "/index.html?mode=iv", wait_until="load")
        v41.wait_chips(page)
        page.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=40000)
        snap = v41.wait_sw_active(page, "iv-care-v42")
        check(snap.get("keys") == ["iv-care-v42"], "캐시는 iv-care-v42 하나뿐 — %s" % snap)
        ents = v41.cache_entries(page, "iv-care-v42")
        want = ["/config.js?v=42", "/core.js?v=42", "/photos.js?v=42", "/i18n.js?v=42", "/qrcode-mini.js?v=42",
                "/consent-doc.js?v=42", "/consent-store.js?v=42", "/x6-ble.js?v=42", "/index.html", "/admin.html", "/care.html"]
        check(all(w in ents for w in want), "iv-care-v42 캐시에 ?v=42 JS 8종 + HTML 3종 프리캐시")
        check(not any(e.endswith(".js") for e in ents), "iv-care-v42 캐시에 버전 없는 .js 항목 없음")
        ci = v41.cache_text(page, "iv-care-v42", "./i18n.js?v=42") or ""
        check("csDonePrint: '사전 문진표 출력'" in ci and "csDoneSub: '아래 큰 버튼을 눌러 사전 문진표를 바로 출력하세요.'" in ci,
              "캐시된 i18n.js?v=42 에 새 문구")
        hi = v41.cache_text(page, "iv-care-v42", "./index.html") or ""
        check("?v=42" in hi and 'id="consentBigPrintTxt">사전 문진표 출력<' in hi, "캐시된 index.html 이 ?v=42 · 새 폴백 라벨")
        srcs = v41.script_srcs(page)
        check(len(srcs) == 8 and all(s.endswith("?v=42") for s in srcs), "로드된 스크립트 8종 ?v=42")
        check(errs == [], "S 콘솔/페이지 에러 0건 (%s)" % errs[:3])
        ctx.close()
    finally:
        httpd.shutdown()


# ---------------------------------------------------------------------------
# K. 모바일 390×844 — 동의서 완료 화면 큰 버튼 라벨
# ---------------------------------------------------------------------------
def run_to_consent_done(page, lang="ko", name="홍길동"):
    v41.open_consent_form(page)
    page.wait_for_selector("#consentModal:not([hidden])", timeout=5000)
    page.wait_for_timeout(350)
    v41.fill_sign(page, name)
    page.click("#consentConfirm")
    page.wait_for_function("() => { const d = document.querySelector('#consentDone'); return d && !d.hidden; }", timeout=8000)
    page.wait_for_timeout(500)


def done_label(page):
    return page.evaluate("""() => {
      const btn = document.querySelector('#consentBigPrint');
      const txt = document.querySelector('#consentBigPrintTxt');
      const sub = document.querySelector('#cdoneSub');
      const hint = document.querySelector('#cdoneHint');
      const r = btn.getBoundingClientRect(); const cs = getComputedStyle(btn);
      return { full: btn.innerText.replace(/\\s+/g, ' ').trim(), label: txt.textContent.trim(),
               sub: sub.textContent.trim(), hint: hint.textContent.trim(),
               h: Math.round(r.height), w: Math.round(r.width), vw: window.innerWidth,
               fs: parseFloat(cs.fontSize), fw: parseInt(cs.fontWeight, 10), dis: btn.disabled,
               x6: btn.getAttribute('data-x6-print'), has58: btn.hasAttribute('data-consent-58') };
    }""")


def part_k_mobile(browser):
    print("\n== K. 모바일 390×844 — 동의서 완료 화면 큰 버튼 「🖨️ 사전 문진표 출력」")
    v41.SITE["offline"] = False
    v41.SITE["files"] = v41.blank_config(v41.state_now())
    httpd, base = v41.start_server()
    try:
        ctx, page, errs = v41.new_ctx(browser, init=v41.BT_CANCEL_JS)
        downloads = []
        page.on("download", lambda d: downloads.append(d))
        page.goto(base + "/index.html?mode=iv", wait_until="load")
        v41.wait_chips(page)
        run_to_consent_done(page, "ko", "홍길동")
        g = done_label(page)
        check(g["label"] == "사전 문진표 출력", "K: #consentBigPrintTxt 라벨이 정확히 '사전 문진표 출력' — '%s'" % g["label"])
        check(g["full"] == "🖨️ 사전 문진표 출력", "K: 큰 버튼 화면상 문구 '🖨️ 사전 문진표 출력' — '%s'" % g["full"])
        check(g["sub"] == "아래 큰 버튼을 눌러 사전 문진표를 바로 출력하세요.", "K: 위 안내 — '%s'" % g["sub"])
        check(g["hint"] == "버튼을 누르면 X6 블루투스 프린터로 사전 문진표를 바로 출력해요.", "K: 아래 안내 — '%s'" % g["hint"])
        done_txt = page.locator("#consentDone").inner_text()
        check("접수표" not in done_txt and "블루투스 출력" not in done_txt, "K: 완료 화면에 '접수표'·'블루투스 출력' 0건")
        check("사전 문진표" in g["sub"] and "사전 문진표" in g["hint"], "K: 위/아래 안내 모두 '사전 문진표'로 통일")
        check(g["x6"] == "plan" and g["has58"] is False, "K: v40 유지 — data-x6-print=plan · data-consent-58 없음")
        check(g["h"] >= 78 and g["w"] >= g["vw"] * 0.9 and g["fs"] >= 22 and g["fw"] >= 700 and g["dis"] is False,
              "K: 큰 버튼 풀폭 %d×%dpx · 글자 %.1fpx 굵기 %d · 활성" % (g["w"], g["h"], g["fs"], g["fw"]))
        rows = v41.idb_rows(page)
        check(len(rows) == 1 and rows[0].get("patientName") == "홍길동" and rows[0].get("sig") is True,
              "K: v41 유지 — 확인 → IndexedDB 실제 저장(되읽기) 후 완료 화면 — %s" % rows)
        sw = page.evaluate("async () => (await caches.keys()).slice().sort()")
        check(sw == ["iv-care-v42"], "K: 페이지 컨텍스트 캐시 iv-care-v42 단일 — %s" % sw)

        # 산출물 스크린샷 — 큰 버튼이 화면 안에 오도록 스크롤
        page.evaluate("() => { const b = document.querySelector('#consentBigPrint'); if (b && b.scrollIntoView) b.scrollIntoView({ block: 'center' }); }")
        page.wait_for_timeout(450)
        shot = DOWN / "iv_v42_consent_done_print_label.png"
        page.screenshot(path=str(shot))
        w, h = v41.png_size(shot)
        check(shot.exists() and shot.stat().st_size > 20000 and w == 390 and h == 844,
              "산출물 downloads/iv_v42_consent_done_print_label.png 저장 (%sx%s · %d bytes)" % (w, h, shot.stat().st_size if shot.exists() else 0))
        inview = page.evaluate("""() => { const r = document.querySelector('#consentBigPrint').getBoundingClientRect();
          return r.top >= 0 && r.bottom <= window.innerHeight; }""")
        check(inview is True, "산출물: 큰 「🖨️ 사전 문진표 출력」 버튼이 화면 안에 보임")

        # 클릭 → X6 직출력 경로(선택 취소 모의) → 라벨 원복
        before = page.evaluate("() => window.__rdCalls || 0")
        page.click("#consentBigPrint")
        page.wait_for_timeout(900)
        check(page.evaluate("() => window.__rdCalls || 0") == before + 1, "K: 큰 버튼 클릭 → X6 직출력 경로 호출(requestDevice)")
        check(len(downloads) == 0, "K: 큰 버튼 클릭 → 다운로드 0건")
        check(re.sub(r"\s+", " ", page.locator("#consentBigPrint").inner_text()).strip() == "🖨️ 사전 문진표 출력",
              "K: 클릭 취소 후 라벨 원복 '🖨️ 사전 문진표 출력'")
        check(errs == [], "K 콘솔/페이지 에러 0건 (%s)" % errs[:3])
        ctx.close()
    finally:
        httpd.shutdown()


# ---------------------------------------------------------------------------
# L. en / ja / zh 실제 완료 화면
# ---------------------------------------------------------------------------
def part_l_langs(browser):
    print("\n== L. en/ja/zh 실제 완료 화면 — 큰 버튼 라벨")
    v41.SITE["offline"] = False
    v41.SITE["files"] = v41.blank_config(v41.state_now())
    httpd, base = v41.start_server()
    try:
        for lang in ("en", "ja", "zh"):
            ctx, page, errs = v41.new_ctx(browser, init=v41.BT_CANCEL_JS)
            page.goto(base + "/index.html?mode=iv&lang=" + lang, wait_until="load")
            v41.wait_chips(page)
            run_to_consent_done(page, lang, "Hong")
            g = done_label(page)
            check(g["label"] == EXPECT[lang]["csDonePrint"], "[%s] #consentBigPrintTxt = '%s'" % (lang, g["label"]))
            check(g["full"] == "🖨️ " + EXPECT[lang]["csDonePrint"], "[%s] 화면상 '%s'" % (lang, g["full"]))
            check(g["sub"] == EXPECT[lang]["csDoneSub"], "[%s] 위 안내 — '%s'" % (lang, g["sub"]))
            check(g["hint"] == EXPECT[lang]["csDoneHintX6"], "[%s] 아래 안내 — '%s'" % (lang, g["hint"]))
            dt = page.locator("#consentDone").inner_text()
            check(old_hits(dt) == [], "[%s] 완료 화면에 옛 문구 0 %s" % (lang, old_hits(dt)))
            check(errs == [], "[%s] 콘솔/페이지 에러 0건 (%s)" % (lang, errs[:3]))
            ctx.close()
    finally:
        httpd.shutdown()


def main():
    only = set(x.strip().upper() for x in os.environ.get("V42_PARTS", "").split(",") if x.strip())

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
        if want("K"):
            part_k_mobile(browser)
        if want("L"):
            part_l_langs(browser)
        browser.close()
    print("\n==================================================")
    print("%s · 산출물: %s" % ("ALL PASS" if not failures else str(len(failures)) + " FAIL", OUT))
    if failures:
        for f in failures:
            print("  -", f)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
