"""80mm 접수표 미리보기 PNG를 만든다.

실제 앱을 headless Chromium으로 띄워 상담을 끝까지 진행한 뒤,
「접수표 출력」과 같은 인쇄 레이아웃(@page 80mm / margin 3mm)으로 PDF를 만들고
300dpi PNG로 변환한다(영수증 프린터에서 나올 모양 그대로).

이 컨테이너에는 'Noto Sans KR'(태블릿 기본 한글 폰트)이 없어 대체 폰트로 떨어지므로,
미리보기에서만 가장 가까운 'Noto Sans CJK KR'을 지정한다. 앱 파일은 건드리지 않는다.

usage: LD_LIBRARY_PATH=... python3 tools/render-receipt.py <url-or-file> <out.png>
"""
import sys, pathlib, tempfile
import pymupdf
from playwright.sync_api import sync_playwright

src = sys.argv[1]
out = pathlib.Path(sys.argv[2])
case = sys.argv[3] if len(sys.argv) > 3 else "normal"  # normal | warning
out.parent.mkdir(parents=True, exist_ok=True)
url = pathlib.Path(src).resolve().as_uri() if not src.startswith("http") else src

IDLE = "() => { const i = document.querySelector('#inp'); return !!i && !i.disabled; }"

PREVIEW_CSS = """
#receiptOut{font-family:'Noto Sans CJK KR','Noto Sans KR',sans-serif !important}
html,body{margin:0 !important;padding:0 !important}
"""


def chip(page, text):
    return page.locator("#chips .chip", has_text=text).first


def pick(page, text):
    c = chip(page, text)
    c.wait_for(state="visible", timeout=25000)
    page.wait_for_function(IDLE, timeout=25000)
    page.wait_for_timeout(150)
    c.click()


def run():
    pdf_path = out.with_suffix(".pdf")
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 520, "height": 1100})
        errors = []
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.add_init_script("window.print = function(){};")
        page.goto(url)
        page.wait_for_selector("#chips .chip", state="visible", timeout=20000)
        page.wait_for_function(IDLE, timeout=20000)

        pick(page, "피곤")
        page.click("#bundleBtn")
        pick(page, "2~3일")
        pick(page, "수면 부족")
        pick(page, "임신" if case == "warning" else "해당 사항 없음")
        page.wait_for_selector("#bundleBtn", state="visible", timeout=15000)
        page.wait_for_function(IDLE, timeout=15000)
        page.click("#bundleBtn")

        page.wait_for_selector("#printReceipt", state="visible", timeout=45000)
        page.click("#printReceipt")
        page.wait_for_selector("#receiptOut .rc-title", state="attached", timeout=10000)

        page.emulate_media(media="print")
        page.evaluate("""(css) => {
            const s = document.createElement('style');
            s.textContent = css;
            document.head.appendChild(s);
        }""", PREVIEW_CSS)
        page.wait_for_timeout(400)
        text = page.locator("#receiptOut").inner_text()
        h_px = page.evaluate("document.getElementById('receiptOut').getBoundingClientRect().height")
        h_mm = h_px * 25.4 / 96
        # @page margin 3mm 을 그대로 재현: 페이지 80mm, 본문은 페이지 박스 안쪽 3mm 에서 시작
        page.pdf(path=str(pdf_path), width="80mm", height=f"{h_mm + 6:.1f}mm",
                 margin={"top": "3mm", "bottom": "3mm", "left": "3mm", "right": "3mm"},
                 print_background=True)
        browser.close()

    doc = pymupdf.open(pdf_path)
    pg = doc[0]
    print("pdf page size:", round(pg.rect.width / 72 * 25.4, 1), "x",
          round(pg.rect.height / 72 * 25.4, 1), "mm")
    pix = pg.get_pixmap(dpi=300)
    pix.save(str(out))
    print("saved:", out, pix.width, "x", pix.height, "px")
    print("errors:", errors)
    print("has 접수번호:", "접수번호" in text)
    print("--- receipt text ---")
    print(text)


run()
