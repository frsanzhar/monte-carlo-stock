"""Typeset the four-page research papers."""
import re
from pathlib import Path

from matplotlib import get_data_path
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, Table, TableStyle

ROOT = Path(__file__).resolve().parent
PDF = ROOT / "output/pdf"
WIDTH, HEIGHT = A4
LEFT = 48
W = WIDTH - 2*LEFT
INK, GREEN, GREY, LIGHT = map(HexColor, ["#162D48", "#00786F", "#45596A", "#C6D8DC"])
FONTS = Path(get_data_path()) / "fonts/ttf"


def fonts():
    for family in ["Serif", "Sans"]:
        for suffix in ["", "-Bold"]:
            name = family + suffix
            pdfmetrics.registerFont(TTFont(name, str(FONTS / f"DejaVu{name}.ttf")))
        pdfmetrics.registerFontFamily(family, normal=family, bold=family+"-Bold")


def table(block):
    lines = [line.strip("|").split("|") for line in block.splitlines()]
    align = [s.strip().endswith(":") for s in lines.pop(1)]
    widths = {2: [.24, .76], 3: [.45, .30, .25], 5: [.38, .14, .15, .19, .14]}
    rows = []
    for i, line in enumerate(lines):
        row = []
        for right, cell in zip(align, line):
            style = ParagraphStyle("cell", fontName="Sans" if i else "Sans-Bold",
                                   fontSize=9, leading=12, alignment=2 if right else 0,
                                   textColor=INK if i else GREEN)
            row.append(Paragraph(cell.strip(), style))
        rows.append(row)
    t = Table(rows, colWidths=[v*W for v in widths[len(align)]])
    t.setStyle(TableStyle([
        ("LINEABOVE", (0, 0), (-1, 0), 1, GREEN),
        ("LINEBELOW", (0, 0), (-1, -1), .45, LIGHT),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    return t


def paragraph(block, page):
    font, size, lead, color, before, after = "Serif", 10.7, 15.6, INK, 0, 8
    if block.startswith("# "):
        font, size, lead, after = "Serif-Bold", 25 if page == 1 else 20.5, 30, 10
    elif block.startswith("## "):
        font, size, lead, color, after = "Sans", 12.2, 17, GREEN, 10
    elif block.startswith("### "):
        font, size, lead, color, before, after = "Sans-Bold", 11.2, 15, GREEN, 5, 5
    elif block.startswith("*Figure"):
        font, size, lead, color, after = "Sans", 8.6, 11.6, GREY, 8
        block = block.strip("*")
    elif block.startswith("["):
        font, size, lead, after = "Sans", 8.25, 10.7, 3
    elif block.startswith("> "):
        font, size, lead, color = "Serif-Bold", 10.5, 15, GREEN
        block = block[2:]
    block = re.sub(r"^#+ ", "", block)
    block = re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", block)
    block = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)",
                   r'<link color="#00786F" href="\2">\1</link>', block)
    style = ParagraphStyle("text", fontName=font, fontSize=size, textColor=color, leading=lead)
    return Paragraph(block, style), before, after


def page_frame(c, page, label, footer):
    c.setFillColor(GREEN)
    c.setFont("Sans-Bold", 8.4)
    c.drawString(LEFT, HEIGHT-36, "QUANTITATIVE FINANCE     /     STUDY 03")
    c.setFont("Sans", 8.4)
    c.drawRightString(WIDTH-LEFT, HEIGHT-36, label)
    c.setStrokeColor(LIGHT)
    for y in (HEIGHT-46, 42):
        c.line(LEFT, y, WIDTH-LEFT, y)
    c.setFillColor(GREY)
    c.drawString(LEFT, 26, footer)
    c.drawRightString(WIDTH-LEFT, 26, f"0{page}    /    04")


def render(source, dest, label, footer):
    c = Canvas(str(PDF / dest), pagesize=A4, invariant=1)
    manuscript = (ROOT / source).read_text()
    c.setTitle(manuscript.splitlines()[0].lstrip("# "))
    c.setAuthor("")
    for i, page in enumerate(manuscript.split("\n---\n"), 1):
        page_frame(c, i, label, footer)
        y = HEIGHT-62
        for block in page.strip().split("\n\n"):
            if block.startswith("!["):
                picture = ImageReader(str(ROOT / block.split("](")[1][:-1]))
                w, h = picture.getSize()
                y -= W*h/w
                c.drawImage(picture, LEFT, y, W, W*h/w)
                y -= 4
                continue
            obj, before, after = (table(block), 2, 10) if block.startswith("|") else paragraph(block, i)
            _, height = obj.wrap(W, HEIGHT)
            y -= height + before
            obj.drawOn(c, LEFT, y)
            y -= after
        print("Page", i, "clearance above footer (pt)", round(y-42))
        if y < 44:
            raise ValueError(f"Page {i} needs a shorter layout.")
        c.showPage()
    c.save()


if __name__ == "__main__":
    PDF.mkdir(parents=True, exist_ok=True)
    fonts()
    render("paper.md", "stock-risk.pdf", "AMZN     /     MONTE CARLO", "Stock returns and drawdown risk")
    render("accuracy.md", "forecast-accuracy.pdf", "2020 TO 2025     /     MONTE CARLO",
           "Forecast accuracy across six US stocks")
    render("holdout.md", "forecast-2026.pdf", "2026     /     MONTE CARLO",
           "Forecasting six US stocks through 28 December 2026")
