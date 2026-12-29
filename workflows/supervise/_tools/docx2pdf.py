"""Render a simple python-docx document (paragraphs + runs) to PDF with reportlab.
Usage: python -I docx2pdf.py in.docx out.pdf"""
import sys, re
from xml.sax.saxutils import escape
import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH as A
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.fonts import addMapping

D = "/System/Library/Fonts/Supplemental/"
for name, f in [("TNR", "Times New Roman.ttf"), ("TNR-B", "Times New Roman Bold.ttf"),
                ("TNR-I", "Times New Roman Italic.ttf"), ("TNR-BI", "Times New Roman Bold Italic.ttf")]:
    pdfmetrics.registerFont(TTFont(name, D + f))
pdfmetrics.registerFont(TTFont("SYM", "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"))
addMapping("TNR", 0, 0, "TNR"); addMapping("TNR", 1, 0, "TNR-B")
addMapping("TNR", 0, 1, "TNR-I"); addMapping("TNR", 1, 1, "TNR-BI")

src, dst = sys.argv[1], sys.argv[2]
d = docx.Document(src)
BASE = 14
ALIGN = {A.CENTER: TA_CENTER, A.RIGHT: TA_RIGHT, A.JUSTIFY: TA_JUSTIFY}


def run_markup(r):
    t = escape(r.text)
    t = re.sub(r" {2,}", lambda m: "&nbsp;" * len(m.group()), t)
    t = re.sub(r"([\u2610\u2611\u2612])", r'<font name="SYM">\1</font>', t)
    if r.bold: t = f"<b>{t}</b>"
    if r.italic: t = f"<i>{t}</i>"
    if r.underline: t = f"<u>{t}</u>"
    if r.font.size and r.font.size.pt != BASE:
        t = f'<font size="{r.font.size.pt}">{t}</font>'
    return t


story = []
for p in d.paragraphs:
    if not p.text.strip():
        story.append(Spacer(1, BASE * 1.15))
        continue
    sizes = [r.font.size.pt for r in p.runs if r.font.size] or [BASE]
    size = max(sizes) if len(set(sizes)) == 1 and len(sizes) == len(p.runs) else BASE
    fi = p.paragraph_format.first_line_indent
    st = ParagraphStyle("p", fontName="TNR", fontSize=BASE, leading=size * 1.15 * 1.15 if size == BASE else size * 1.3,
                        alignment=ALIGN.get(p.alignment, TA_LEFT),
                        firstLineIndent=(fi.mm * mm) if fi else 0)
    cols = re.split(r" {3,}", p.text.strip())
    if len(cols) == 3:  # signature-style line: name | position | signature, aligned in fixed columns
        W = (210 - 30 - 15) * mm
        widths = [W * 0.30, W * 0.45, W * 0.25]
        al = [TA_LEFT, TA_CENTER, TA_CENTER]
        cells = [Paragraph(escape(c), ParagraphStyle("c", parent=st, firstLineIndent=0, alignment=al[i],
                 fontSize=size, leading=size * 1.25)) for i, c in enumerate(cols)]
        t = Table([cells], colWidths=widths)
        t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                               ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
        story.append(t)
        continue
    story.append(Paragraph("".join(run_markup(r) for r in p.runs), st))

doc = SimpleDocTemplate(dst, pagesize=A4, leftMargin=30 * mm, rightMargin=15 * mm,
                        topMargin=20 * mm, bottomMargin=20 * mm, title=src.rsplit("/", 1)[-1][:-5])
doc.build(story)
print("ok", dst)
