"""인쇄(80mm) · 네모닉 80×80mm 저장 이미지를 headless Chromium으로 검증한다.

1) 다크모드(color_scheme=dark) + @media print 에서 접수표가 흰 바탕·검정 글자로만 나오는지
2) 80mm / A4 용지에서 좌우가 잘리지 않는지 (PDF 픽셀 여백 측정)
3) 「네모닉 저장」 버튼이 640×640 흰 바탕 PNG를 파일로 저장(다운로드)하는지 + 콘솔 에러 0

usage: LD_LIBRARY_PATH=/workspace/.local/browser-libs/usr/lib/x86_64-linux-gnu \
       python3 tools/verify-print-nemonic.py [out_dir]
"""
import sys, pathlib

import pymupdf
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "index.html"
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "work" / "verify"
CASE = sys.argv[2] if len(sys.argv) > 2 else "normal"   # normal | warning
OUT.mkdir(parents=True, exist_ok=True)

IDLE = "() => { const i = document.querySelector('#inp'); return !!i && !i.disabled; }"

# 컨테이너에는 태블릿 기본 한글 폰트가 없다 — 미리보기에서만 대체 폰트를 쓴다(앱 파일은 그대로).
PREVIEW_CSS = """
#receiptOut{font-family:'Noto Sans CJK KR','Noto Sans KR',sans-serif !important}
html,body{margin:0 !important;padding:0 !important}
"""


def pick(page, text):
    c = page.locator("#chips .chip", has_text=text).first
    c.wait_for(state="visible", timeout=25000)
    page.wait_for_function(IDLE, timeout=25000)
    page.wait_for_timeout(120)
    c.click()


def run_consult(page, warning=(CASE == "warning")):
    page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
    page.wait_for_function(IDLE, timeout=20000)
    pick(page, "피곤")
    page.click("#bundleBtn")
    pick(page, "2~3일")
    pick(page, "수면 부족")
    pick(page, "임신" if warning else "해당 사항 없음")
    page.wait_for_selector("#bundleBtn", state="visible", timeout=15000)
    page.wait_for_function(IDLE, timeout=15000)
    page.click("#bundleBtn")
    page.wait_for_selector("#printReceipt", state="visible", timeout=45000)


def ink_bounds_mm(pdf_path, dpi=300):
    """PDF 1쪽에서 잉크(비백색) 픽셀의 좌우 여백을 mm로 돌려준다."""
    doc = pymupdf.open(pdf_path)
    pg = doc[0]
    pix = pg.get_pixmap(dpi=dpi)
    w, h = pix.width, pix.height
    samples = pix.samples
    n = pix.n
    left, right = None, None
    for x in range(w):
        col_dark = False
        for y in range(0, h, 2):
            i = (y * w + x) * n
            if samples[i] < 200 or samples[i + 1] < 200 or samples[i + 2] < 200:
                col_dark = True
                break
        if col_dark:
            if left is None:
                left = x
            right = x
    mm = 25.4 / dpi
    return (None if left is None else left * mm,
            None if right is None else (w - 1 - right) * mm,
            w * mm)


def main():
    url = SRC.as_uri()
    results = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 520, "height": 1100}, accept_downloads=True)
        page = ctx.new_page()
        errors = []
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.add_init_script("window.print = function(){};")
        # v15: 원격 동기화·익명 통계 요청은 모의 응답(실제 시트에 닿지 않게)
        import json as _json
        page.route("**/script.google.com/**", lambda route: route.fulfill(
            status=200, content_type="application/json",
            body=_json.dumps({"ok": True, "data": None, "version": 0})))
        page.goto(url)
        run_consult(page, warning=(CASE == "warning"))

        # ---- 1. 인쇄: 다크모드 + print 미디어에서도 흰 바탕·검정 글자
        page.click("#printReceipt")
        page.wait_for_selector("#receiptOut .rc-title", state="attached", timeout=10000)
        page.emulate_media(media="print", color_scheme="dark")
        page.evaluate("""(css) => {
            const s = document.createElement('style');
            s.textContent = css;
            document.head.appendChild(s);
        }""", PREVIEW_CSS)
        page.wait_for_timeout(300)

        style = page.evaluate("""() => {
            const el = document.getElementById('receiptOut');
            const cs = getComputedStyle(el);
            const row = el.querySelector('.rc-row__v');
            const rs = row ? getComputedStyle(row) : null;
            const bodyCs = getComputedStyle(document.body);
            return {
              bg: cs.backgroundColor, color: cs.color, scheme: cs.colorScheme,
              filter: cs.filter, shadow: cs.boxShadow,
              rowColor: rs ? rs.color : null, rowBg: rs ? rs.backgroundColor : null,
              bodyBg: bodyCs.backgroundColor, bodyScheme: bodyCs.colorScheme,
              widthPx: el.getBoundingClientRect().width
            };
        }""")
        results.append(("print-dark-style", style))

        h_px = page.evaluate("document.getElementById('receiptOut').getBoundingClientRect().height")
        h_mm = h_px * 25.4 / 96

        # 80mm 감열지
        p80 = OUT / f"print-80mm-dark-{CASE}.pdf"
        page.pdf(path=str(p80), width="80mm", height=f"{h_mm + 8:.1f}mm",
                 margin={"top": "4mm", "bottom": "4mm", "left": "4mm", "right": "4mm"},
                 print_background=True)
        # A4 (인쇄 스풀러 기본값) — 가운데 정렬 + 좌우 안 잘림
        pA4 = OUT / f"print-a4-dark-{CASE}.pdf"
        page.pdf(path=str(pA4), width="210mm", height="297mm",
                 margin={"top": "4mm", "bottom": "4mm", "left": "4mm", "right": "4mm"},
                 print_background=True)

        for name, path in (("80mm", p80), ("A4", pA4)):
            left, right, page_w = ink_bounds_mm(path)
            results.append((f"ink-margins-{name}",
                            {"left_mm": None if left is None else round(left, 2),
                             "right_mm": None if right is None else round(right, 2),
                             "page_w_mm": round(page_w, 1)}))
        # 80mm PDF를 PNG로도 남긴다
        doc = pymupdf.open(p80)
        doc[0].get_pixmap(dpi=300).save(str(OUT / f"print-80mm-dark-{CASE}.png"))

        # ---- 2. 네모닉 80×80mm 저장(바로 다운로드)
        page.emulate_media(media="screen", color_scheme="light")
        page.wait_for_timeout(120)
        png_path = OUT / f"nemonic-80x80-{CASE}.png"
        with page.expect_download(timeout=15000) as dl:
            page.click("#saveNemonic")
        download = dl.value
        download.save_as(str(png_path))
        results.append(("nemonic-download-name", download.suggested_filename))

        im = Image.open(png_path).convert("RGB")
        w, h = im.size
        px = im.load()
        dark = 0
        left = right = top = bottom = None
        for yy in range(h):
            for xx in range(w):
                r, g, b = px[xx, yy]
                if r < 128 or g < 128 or b < 128:
                    dark += 1
                    left = xx if left is None else min(left, xx)
                    right = xx if right is None else max(right, xx)
                    top = yy if top is None else min(top, yy)
                    bottom = yy if bottom is None else max(bottom, yy)
        corner = px[0, 0]
        results.append(("nemonic-png", {
            "size": [w, h], "corner_px": corner, "dark_ratio": round(dark / (w * h), 4),
            "margin_left_px": left, "margin_right_px": None if right is None else w - 1 - right,
            "margin_top_px": top, "margin_bottom_px": None if bottom is None else h - 1 - bottom,
            "mm_per_px": round(80 / w, 4)}))
        results.append(("console-errors", errors))
        browser.close()

    for k, v in results:
        print(k, "=", v)

    ok = True
    st = dict(results)["print-dark-style"]
    if st["bg"] != "rgb(255, 255, 255)" or st["color"] != "rgb(0, 0, 0)":
        ok = False; print("FAIL: 인쇄 색상이 흰 바탕/검정 글자가 아님")
    if "only light" not in (st["scheme"] or "") and "light only" not in (st["scheme"] or ""):
        ok = False; print("FAIL: 인쇄 color-scheme 이 only light 가 아님")
    for name in ("80mm", "A4"):
        b = dict(results)[f"ink-margins-{name}"]
        if b["left_mm"] is None or b["left_mm"] < 2.0 or b["right_mm"] < 2.0:
            ok = False; print(f"FAIL: {name} 좌우 여백 부족 {b}")
    nm = dict(results)["nemonic-png"]
    if nm["size"] != [640, 640] or nm["corner_px"] != (255, 255, 255) or nm["dark_ratio"] < 0.02:
        ok = False; print("FAIL: 네모닉 PNG 확인 필요", nm)
    if results[-1][1]:
        ok = False; print("FAIL: 콘솔 에러", results[-1][1])
    print("RESULT:", "PASS" if ok else "FAIL")


main()
