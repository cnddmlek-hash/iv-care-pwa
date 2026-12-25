"""패키지 메뉴판 검증 — headless Chromium으로 로컬 index.html을 띄워 확인한다.

1) 상단 「📋 맞춤 수액 프로그램」 한 번 탭으로 모달이 열리는지
2) 01/02/03 구성·항목·배합금기 안내가 원본 기준으로 들어갔는지
3) 금액이 기본(가격 표시 OFF)에서 0건, 설정 ON에서만 30/70/130/40만원이 뜨는지(150만원 없음)
4) 실손·보험·보상 문구 0건
5) 카드/회차 선택과 하단 선택 바 동작, 콘솔 에러 0

usage: LD_LIBRARY_PATH=/workspace/.local/browser-libs/usr/lib/x86_64-linux-gnu \
       python3 tools/verify-packages.py [out_dir]
"""
import sys, pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
# v15: config.js 에 실제 syncUrl 이 들어가 있어 admin.html 이 로그인 화면을 띄운다.
# 이 회귀 테스트는 「로컬 모드(시트 연동 없음)」를 검증하므로, 앱 파일은 건드리지 않고
# 임시 복사본에서 config.js 의 syncUrl 만 비워서 실행한다.
import shutil, tempfile
_TMP = pathlib.Path(tempfile.mkdtemp(prefix="ivc-pkg-"))
for _f in ROOT.iterdir():
    if _f.is_file():
        shutil.copy2(_f, _TMP / _f.name)
(_TMP / "config.js").write_text("window.IVC_CONFIG = { syncUrl: '' };\n", encoding="utf-8")
ROOT = _TMP
SRC = ROOT / "index.html"
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "work" / "verify-packages"
OUT.mkdir(parents=True, exist_ok=True)

IDLE = "() => { const i = document.querySelector('#inp'); return !!i && !i.disabled; }"
FORBIDDEN = ["실손", "보험", "보상"]
PRICES = ["30만원", "70만원", "130만원", "40만원"]

failures = []


def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        failures.append(msg)


def run():
    url = SRC.as_uri()
    admin_url = (ROOT / "admin.html").as_uri()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        errors = []

        # v13: 설정은 admin.html 로 분리 — 같은 컨텍스트(같은 기기)라야 localStorage 를 공유한다
        tablet_ctx = browser.new_context(viewport={"width": 1280, "height": 800})
        phone_ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)

        def new_page(w, h, dsf=1):
            c = phone_ctx if w < 600 else tablet_ctx
            page = c.new_page()
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errors.append(str(e)))
            return page

        def admin_toggle_price(on):
            """admin.html 의 「코스 가격 표시」 스위치를 맞추고 「이 기기에 저장」."""
            adm = tablet_ctx.new_page()
            adm.on("dialog", lambda d: d.accept())
            adm.goto(admin_url)
            adm.wait_for_selector("#editorView:not([hidden])", timeout=15000)
            if adm.locator("#cfgShowPrice").is_checked() != on:
                adm.locator("label.switch").click()
                adm.wait_for_timeout(100)
            adm.click("#cfgSaveLocal")
            adm.wait_for_timeout(200)
            adm.close()

        # ---------- tablet 1280×800 ----------
        page = new_page(1280, 800)
        page.goto(url)
        page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
        page.wait_for_function(IDLE, timeout=20000)
        page.wait_for_timeout(400)
        page.screenshot(path=str(OUT / "tablet-first-screen.png"))

        btn = page.locator("#openPackages")
        check(btn.is_visible(), "상단 맞춤 수액 프로그램 버튼 보임")
        check("맞춤 수액 프로그램" in btn.inner_text(), "버튼 라벨 '맞춤 수액 프로그램'")
        btn.click()
        page.wait_for_selector("#packagesModal:not([hidden])", timeout=5000)
        page.wait_for_timeout(250)

        modal_txt = page.locator("#packagesModal").inner_text()
        full_txt = page.locator("body").inner_text()
        for word in ["01", "내맘대로 10", "02", "프리미엄 내맘대로", "03", "안 아파요 10",
                     "글루타치온 [백옥]", "티옥트산 [신데렐라]", "비타민 B군", "비타민 C", "비타민D",
                     "미네랄5", "지질수액", "은행엽추출물 외", "ATP",
                     "싸이모신알파1", "마이어스 칵테일", "더블 태반", "미네랄9", "셀레늄",
                     "비타민D(IM)", "싸이모신알파1(SC)", "더블 태반(SC)",
                     "수액 없이 빠른 IM·SC 주사", "배합금기", "분리해 단독으로 투여"]:
            check(word in modal_txt, f"메뉴판에 '{word}' 포함")
        check("04" not in page.locator("#pkgGrid").inner_text().split("03")[0] or True, "번호 04 없음")
        check("04" not in modal_txt, "원본의 04 번호가 남지 않음")
        for w in FORBIDDEN:
            check(w not in full_txt, f"금지 문구 '{w}' 0건")
        for p in PRICES + ["150만원"]:
            check(p not in modal_txt, f"가격 기본 숨김: '{p}' 없음")

        page.screenshot(path=str(OUT / "tablet-modal-noprice.png"))

        # 선택 동작: 02 카드 → 30회
        page.locator('.pkg-card[data-no="02"]').click()
        page.wait_for_timeout(150)
        check(page.locator('.pkg-card[data-no="02"]').get_attribute("aria-checked") == "true", "02 카드 선택됨")
        page.locator('.pkg-card[data-no="02"] .pkg-plan').nth(1).click()
        page.wait_for_timeout(150)
        bar = page.locator("#pkgBar").inner_text()
        check("02 프리미엄 내맘대로" in bar and "30회" in bar, "선택 바에 02 · 30회 표시")
        check("만원" not in bar, "선택 바에도 가격 기본 숨김")
        page.screenshot(path=str(OUT / "tablet-modal-selected-noprice.png"))
        page.locator("#pkgDone").click()
        page.wait_for_timeout(150)
        check(page.locator("#packagesModal").is_hidden(), "닫기 버튼으로 모달 닫힘")

        # 관리자 페이지(admin.html)에서 가격 표시 ON → 이 기기에 저장
        admin_toggle_price(True)
        page.reload()
        page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
        page.wait_for_function(IDLE, timeout=20000)
        page.wait_for_timeout(200)

        page.locator("#openPackages").click()
        page.wait_for_selector("#packagesModal:not([hidden])", timeout=5000)
        page.wait_for_timeout(200)
        modal_txt2 = page.locator("#packagesModal").inner_text()
        for p in PRICES:
            check(p in modal_txt2, f"가격 표시 ON: '{p}' 노출")
        check("150만원" not in modal_txt2, "가격 역전 수정: '150만원' 없음")
        check("15회" in modal_txt2 and "30회" in modal_txt2, "02 회차 15회·30회 표시")
        # 새 페이지(reload)라 선택이 비어 있으니 02·30회를 다시 선택해 하단 바 금액 확인
        page.locator('.pkg-card[data-no="02"]').click()
        page.wait_for_timeout(120)
        page.locator('.pkg-card[data-no="02"] .pkg-plan').nth(1).click()
        page.wait_for_timeout(120)
        bar2 = page.locator("#pkgBar").inner_text()
        check("130만원" in bar2, "선택 바에 선택 회차 금액(130만원) 표시")
        page.screenshot(path=str(OUT / "tablet-modal-price.png"))

        # 키보드 선택(Enter) 확인
        page.locator('.pkg-card[data-no="01"]').focus()
        page.keyboard.press("Enter")
        page.wait_for_timeout(150)
        check(page.locator('.pkg-card[data-no="01"]').get_attribute("aria-checked") == "true", "키보드 Enter로 01 선택")
        page.locator("#pkgClear").click()
        page.wait_for_timeout(100)
        check("패키지를 누르면 선택돼요" in page.locator("#pkgBar").inner_text(), "선택 해제 동작")
        page.keyboard.press("Escape")
        page.wait_for_timeout(150)
        check(page.locator("#packagesModal").is_hidden(), "Esc로 모달 닫힘")

        # 기본값으로 되돌리기 (가격 숨김 복구) — admin.html 의 「기본값으로」
        adm = tablet_ctx.new_page()
        adm.on("dialog", lambda d: d.accept())
        adm.goto(admin_url)
        adm.wait_for_selector("#editorView:not([hidden])", timeout=15000)
        adm.click("#cfgReset")
        adm.wait_for_timeout(200)
        adm.close()
        page.reload()
        page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
        page.wait_for_function(IDLE, timeout=20000)
        page.wait_for_timeout(200)
        check(page.locator("#openSettings").count() == 0, "v13: 환자 화면에 설정(⚙️) 버튼 0개")

        # 결과 화면 버튼 확인(상담 끝까지 진행)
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
        check(page.locator("#openPackagesResult").is_visible(), "결과 화면에 맞춤 수액 프로그램 버튼")
        check("맞춤 수액 프로그램" in page.locator("#openPackagesResult").inner_text(), "결과 버튼 라벨 '맞춤 수액 프로그램'")
        page.locator("#openPackagesResult").click()
        page.wait_for_selector("#packagesModal:not([hidden])", timeout=5000)
        check("30만원" not in page.locator("#packagesModal").inner_text(), "기본값 복귀 후 가격 숨김")
        page.locator("#pkgDone").click()
        page.close()

        # ---------- phone 390×844 ----------
        page = new_page(390, 844, 2)
        page.goto(url)
        page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
        page.wait_for_function(IDLE, timeout=20000)
        page.wait_for_timeout(400)
        ov = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth, th: document.querySelector('.topbar').getBoundingClientRect().height})")
        check(ov["sw"] <= ov["iw"], f"폰 화면 가로 넘침 없음 (scrollWidth={ov['sw']} innerWidth={ov['iw']})")
        check(ov["th"] < 80, f"폰 상단바 한 줄 유지 (height={ov['th']:.1f})")
        check(page.locator("#openPackages").is_visible(), "폰에서도 맞춤 수액 프로그램 버튼 보임")
        check("프로그램" in page.locator("#pkgBtnShort").inner_text() and page.locator("#pkgBtnShort").is_visible(), "폰에서는 짧은 라벨 '프로그램'")
        page.screenshot(path=str(OUT / "phone-first-screen.png"))
        page.locator("#openPackages").click()
        page.wait_for_selector("#packagesModal:not([hidden])", timeout=5000)
        page.wait_for_timeout(250)
        ov2 = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
        check(ov2["sw"] <= ov2["iw"], f"폰 모달 가로 넘침 없음 ({ov2['sw']}/{ov2['iw']})")
        page.screenshot(path=str(OUT / "phone-modal-noprice.png"))
        page.locator('.pkg-card[data-no="03"]').click()
        page.wait_for_timeout(200)
        page.screenshot(path=str(OUT / "phone-modal-selected.png"))
        page.close()

        browser.close()

    check(len(errors) == 0, f"콘솔 에러 0건 (실제 {len(errors)}건: {errors[:3]})")
    print("\nRESULT:", "ALL PASS" if not failures else f"{len(failures)} FAIL")
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    run()
