"""v18 검증 — 「패키지 메뉴판」 → 「맞춤 수액 프로그램 / 프로그램」 문구 통일.

A. 정적 점검
   - sw.js CACHE = iv-care-v18 (v17 문자열 없음)
   - config.js · Code.gs 변경 없음 (git HEAD와 동일)
   - i18n.js KO/EN/JA/ZH 사전의 pkgBtn·pkgBtnShort·btnPkg·pkgTitle 에 옛 '메뉴' 표현 0건
B. 환자 화면 (로컬 모드, KO·EN·JA·ZH)
   - 상단 버튼 라벨·aria-label, 모달 제목, 모달 kicker, 화면 문구에 '메뉴판' 0건
   - 결과 화면 버튼 라벨
C. 관리자 화면
   - 편집 섹션 「수액 프로그램」, 안내 문구 「맞춤 수액 프로그램」, 「메뉴판」 0건
   - 통계 설명 문구 소스에 「프로그램에서 선택된 패키지」

usage: LD_LIBRARY_PATH=/workspace/.local/browser-libs/usr/lib/x86_64-linux-gnu \\
       python3 tools/verify-v18.py [out_dir]
"""
import pathlib
import shutil
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC_ROOT = ROOT

# v15: config.js 에 실제 syncUrl 이 들어가 있어 admin.html 이 로그인 화면을 띄운다.
# 이 회귀 테스트는 「로컬 모드(시트 연동 없음)」를 검증하므로, 앱 파일은 건드리지 않고
# 임시 복사본에서 config.js 의 syncUrl 만 비워서 실행한다.
_TMP = pathlib.Path(tempfile.mkdtemp(prefix="ivc-v18-"))
for _f in ROOT.iterdir():
    if _f.is_file():
        shutil.copy2(_f, _TMP / _f.name)
(_TMP / "config.js").write_text("window.IVC_CONFIG = { syncUrl: '' };\n", encoding="utf-8")
ROOT = _TMP
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else _TMP / "verify-v18"
OUT.mkdir(parents=True, exist_ok=True)

IDLE = "() => { const i = document.querySelector('#inp'); return !!i && !i.disabled; }"

EXPECT = {
    "ko": {"long": "맞춤 수액 프로그램", "short": "프로그램", "title": "맞춤 수액 프로그램"},
    "en": {"long": "Tailored IV Program", "short": "Program", "title": "Tailored IV Program"},
    "ja": {"long": "カスタム点滴プログラム", "short": "プログラム", "title": "カスタム点滴プログラム"},
    "zh": {"long": "定制输液方案", "short": "方案", "title": "定制输液方案"},
}
OLD_MENU_WORDS = ["메뉴판", "メニュー", "菜单", "Package menu", "Package Menu", "choose-your-own package menu"]

failures = []


def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        failures.append(msg)


def static_checks():
    print("== A. 정적 점검 ==")
    sw = (SRC_ROOT / "sw.js").read_text(encoding="utf-8")
    check("var CACHE = 'iv-care-v18';" in sw, "sw.js: CACHE = iv-care-v18")
    check("iv-care-v17" not in sw, "sw.js: iv-care-v17 문자열 없음")
    for name in ("config.js", "Code.gs"):
        try:
            head = subprocess.run(["git", "show", "HEAD:" + name], cwd=str(SRC_ROOT),
                                  capture_output=True, text=True, check=True).stdout
            now = (SRC_ROOT / name).read_text(encoding="utf-8")
            check(head == now, f"{name}: 변경 없음 (HEAD와 동일)")
        except Exception as e:  # noqa: BLE001
            print(f"SKIP {name} 비교 불가: {e}")
    i18n = (SRC_ROOT / "i18n.js").read_text(encoding="utf-8")
    for w in ["패키지 메뉴판", "선택별 패키지 메뉴판", "パッケージメニュー", "套餐菜单", "Package menu", "Choose-Your-Own Package Menu"]:
        check(w not in i18n, f"i18n.js: 옛 문구 '{w}' 없음")
    idx = (SRC_ROOT / "index.html").read_text(encoding="utf-8")
    # 주석 3곳(/* 패키지 메뉴판 */)을 제외한 사용자 노출 문구에 '메뉴판'이 없어야 한다
    import re
    no_comments = re.sub(r"/\*.*?\*/", "", idx, flags=re.S)
    check("메뉴판" not in no_comments, "index.html: 주석 제외 '메뉴판' 0건")
    adm = (SRC_ROOT / "admin.html").read_text(encoding="utf-8")
    check("메뉴판" not in adm, "admin.html: '메뉴판' 0건")
    check("section('수액 프로그램'," in adm, "admin.html: 편집 섹션 '수액 프로그램'")
    check("'프로그램에서 선택된 패키지'" in adm, "admin.html: 통계 설명 '프로그램에서 선택된 패키지'")
    check("환자 화면(상담·결과·접수표·맞춤 수액 프로그램)" in adm, "admin.html: 안내 문구 맞춤 수액 프로그램")
    check("결과 화면과 맞춤 수액 프로그램에 금액이 나오지 않아요." in adm, "admin.html: 가격 스위치 설명 맞춤 수액 프로그램")


def run():
    static_checks()
    url = (ROOT / "index.html").as_uri()
    admin_url = (ROOT / "admin.html").as_uri()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        errors = []

        # ---------- 환자 화면 KO ----------
        print("\n== B. 환자 화면 ==")
        ctx = browser.new_context(viewport={"width": 1280, "height": 800})
        page = ctx.new_page()
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(url)
        page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
        page.wait_for_function(IDLE, timeout=20000)
        page.wait_for_timeout(300)

        exp = EXPECT["ko"]
        check(page.locator("#pkgBtnLong").inner_text().strip() == exp["long"],
              f"KO 상단 버튼 긴 라벨 '{exp['long']}'")
        check(page.locator("#pkgBtnShort").inner_text().strip() == exp["short"],
              f"KO 상단 버튼 짧은 라벨 '{exp['short']}'")
        check(page.locator("#openPackages").get_attribute("aria-label") == exp["long"],
              f"KO aria-label '{exp['long']}'")
        page.locator("#openPackages").click()
        page.wait_for_selector("#packagesModal:not([hidden])", timeout=5000)
        page.wait_for_timeout(200)
        check(page.locator("#pkgTitle").inner_text().strip() == exp["title"], f"KO 모달 제목 '{exp['title']}'")
        check(page.locator("#pkgKicker").inner_text().strip() == "원내 수액 패키지", "KO kicker 유지 '원내 수액 패키지'")
        body = page.locator("body").inner_text()
        check("메뉴판" not in body, "KO 화면 문구에 '메뉴판' 0건")
        page.screenshot(path=str(OUT / "v18-ko-modal.png"))
        page.keyboard.press("Escape")
        page.wait_for_timeout(150)

        # 다른 언어 전환
        for lang in ("en", "ja", "zh"):
            page.locator(f'#langToggle button[data-lang="{lang}"]').click()
            page.wait_for_timeout(300)
            e = EXPECT[lang]
            check(page.locator("#pkgBtnLong").inner_text().strip() == e["long"], f"{lang.upper()} 버튼 긴 라벨 '{e['long']}'")
            check(page.locator("#pkgBtnShort").inner_text().strip() == e["short"], f"{lang.upper()} 버튼 짧은 라벨 '{e['short']}'")
            check(page.locator("#openPackages").get_attribute("aria-label") == e["long"], f"{lang.upper()} aria-label")
            page.locator("#openPackages").click()
            page.wait_for_selector("#packagesModal:not([hidden])", timeout=5000)
            page.wait_for_timeout(200)
            check(page.locator("#pkgTitle").inner_text().strip() == e["title"], f"{lang.upper()} 모달 제목 '{e['title']}'")
            b = page.locator("body").inner_text()
            check(all(w.lower() not in b.lower() for w in OLD_MENU_WORDS), f"{lang.upper()} 화면에 옛 '메뉴' 표현 0건")
            page.screenshot(path=str(OUT / f"v18-{lang}-modal.png"))
            page.keyboard.press("Escape")
            page.wait_for_timeout(150)
        page.locator('#langToggle button[data-lang="ko"]').click()
        page.wait_for_timeout(200)

        # 결과 화면 버튼 라벨 (상담 1회 진행)
        def pick(text):
            c = page.locator("#chips .chip", has_text=text).first
            c.wait_for(state="visible", timeout=25000)
            page.wait_for_function(IDLE, timeout=25000)
            page.wait_for_timeout(150)
            c.click()

        pick("피곤")
        page.wait_for_selector("#bundleBtn:not([hidden])", timeout=10000)
        page.locator("#bundleBtn").click()
        pick("2~3일")
        pick("수면 부족")
        pick("해당 사항 없음")
        page.wait_for_selector("#bundleBtn:not([hidden])", timeout=15000)
        page.wait_for_function(IDLE, timeout=25000)
        page.wait_for_timeout(150)
        page.locator("#bundleBtn").click()
        page.wait_for_selector("#resultView:not([hidden]) #openPackagesResult", timeout=25000)
        check("맞춤 수액 프로그램" in page.locator("#openPackagesResult").inner_text(), "결과 버튼 라벨 '맞춤 수액 프로그램'")
        check("메뉴판" not in page.locator("body").inner_text(), "결과 화면까지 '메뉴판' 0건")
        page.screenshot(path=str(OUT / "v18-ko-result.png"))
        page.close()

        # ---------- 관리자 화면 ----------
        print("\n== C. 관리자 화면 ==")
        adm = ctx.new_page()
        adm.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        adm.on("pageerror", lambda e: errors.append(str(e)))
        adm.on("dialog", lambda d: d.accept())
        adm.goto(admin_url)
        adm.wait_for_selector("#editorView:not([hidden])", timeout=15000)
        adm.wait_for_timeout(300)
        atxt = adm.locator("body").inner_text()
        check("메뉴판" not in atxt, "관리자 화면 '메뉴판' 0건")
        check("수액 프로그램" in adm.locator("#courseFields").inner_text(), "관리자 편집 섹션 '수액 프로그램'")
        check("맞춤 수액 프로그램" in atxt, "관리자 안내 문구 '맞춤 수액 프로그램'")
        adm.screenshot(path=str(OUT / "v18-admin.png"))
        adm.close()

        browser.close()

    check(len(errors) == 0, f"콘솔 에러 0건 (실제 {len(errors)}건: {errors[:3]})")
    print("\nRESULT:", "ALL PASS" if not failures else f"{len(failures)} FAIL")
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    run()
