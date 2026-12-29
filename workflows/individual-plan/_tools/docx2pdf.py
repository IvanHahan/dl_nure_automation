"""Convert the plan .docx to PDF via HTML + headless Chrome, one print per Word section.
Usage: python docx2pdf.py in.docx out.pdf workdir

Handles what the department form uses: sections, tables, merged cells, vertical text. Exits with an
error if the PDF text differs from the .docx. Layout still has to be checked by eye.
"""

import html
import os
import re
import subprocess
import sys
import warnings
from collections import Counter

import docx
import pymupdf
from docx.oxml.ns import qn

warnings.filterwarnings("ignore")

src, dst, work = map(os.path.abspath, sys.argv[1:4])
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
d = docx.Document(src)


def W(e, a, dv=None):
    return dv if e is None else e.get(qn("w:" + a), dv)


def pt(tw):
    return f"{int(tw) / 20:g}pt"


STY = {s.get(qn("w:styleId")): s for s in d.styles.element.iter(qn("w:style"))}


def on(rpr, tag):
    e = rpr.find(qn("w:" + tag)) if rpr is not None else None
    return e is not None and W(e, "val", "1") not in ("0", "false", "none")


def run_css(rpr):
    sz = W(rpr.find(qn("w:sz")) if rpr is not None else None, "val", "24")
    css = [f"font-size:{int(sz) / 2:g}pt"]
    if on(rpr, "b"):
        css.append("font-weight:bold")
    if on(rpr, "i"):
        css.append("font-style:italic")
    if on(rpr, "u"):
        css.append("text-decoration:underline")
    f = W(rpr.find(qn("w:rFonts")) if rpr is not None else None, "ascii")
    if f and f.startswith("Arial"):
        css.append("font-family:Arial")
    h = W(rpr.find(qn("w:highlight")) if rpr is not None else None, "val")
    if h and h != "none":
        css.append(f"background:{h}")
    return ";".join(css)


def para(p):
    ppr = p.pPr

    def g(t):
        return ppr.find(qn("w:" + t)) if ppr is not None else None

    sp, ind = g("spacing"), g("ind")
    css = [
        f"margin:{pt(W(sp, 'before', 0))} {pt(W(ind, 'right', 0))} {pt(W(sp, 'after', 0))} {pt(W(ind, 'left', 0))}",
        f"text-indent:{pt(W(ind, 'firstLine', 0))}",
    ]
    line, rule = int(W(sp, "line", 240)), W(sp, "lineRule", "auto")
    css.append(
        f"line-height:{pt(line)}" if rule == "exact" else f"line-height:{1.15 * line / 240:.3f}"
    )
    jc = W(g("jc"), "val", "left")
    css.append("text-align:" + {"both": "justify", "end": "right", "start": "left"}.get(jc, jc))
    mark = run_css(ppr.find(qn("w:rPr")) if ppr is not None else None)
    out, brk = [], False
    for r in p.iter(qn("w:r")):
        t = ""
        for c in r:
            if c.tag == qn("w:t"):
                t += html.escape(c.text or "")
            elif c.tag == qn("w:tab"):
                t += "\t"
            elif c.tag == qn("w:br"):
                if W(c, "type") == "page":
                    brk = True
                else:
                    t += "<br>"
        if t:
            out.append(f'<span style="{run_css(r.rPr)}">{t}</span>')
    body = "".join(out) or f'<span style="{mark}">&#8203;</span>'
    # The paragraph's own font size sets the minimum line box only when it is empty.
    base = "" if not out else "font-size:1pt;"
    return f'<p style="{base}{";".join(css)}">{body}</p>' + (
        '<div class="pb"></div>' if brk else ""
    )


def border(e):
    if e is None:
        return None
    if W(e, "val") in ("nil", "none"):
        return "none"
    c = W(e, "color", "auto")
    return f"{int(W(e, 'sz', 4)) / 8:g}pt solid #{'000' if c == 'auto' else c}"


def table(t):
    pr = t.tblPr
    grid = [int(W(c, "w")) for c in t.tblGrid.findall(qn("w:gridCol"))]
    sid = W(pr.find(qn("w:tblStyle")), "val")
    tb = pr.find(qn("w:tblBorders"))
    if tb is None and sid in STY:
        tb = next(STY[sid].iter(qn("w:tblBorders")), None)
    ind = int(W(pr.find(qn("w:tblInd")), "w", 0)) - 108
    rows = []
    trs = t.tr_lst
    for tr in trs:
        c, cells = 0, []
        for tc in tr.tc_lst:
            tp = tc.tcPr
            n = int(W(tp.find(qn("w:gridSpan")), "val", 1))
            vm = tp.find(qn("w:vMerge"))
            cells.append((c, n, None if vm is None else W(vm, "val", "continue"), tc))
            c += n
        rows.append(cells)
    out = [
        f'<table style="width:{pt(sum(grid))};margin-left:{pt(ind)}"><colgroup>'
        + "".join(f'<col style="width:{pt(g)}">' for g in grid)
        + "</colgroup>"
    ]
    for ri, cells in enumerate(rows):
        trp = trs[ri].trPr
        h = W(trp.find(qn("w:trHeight")) if trp is not None else None, "val")
        out.append(f'<tr style="{"height:" + pt(h) if h else ""}">')
        for c, n, vm, tc in cells:
            if vm == "continue":
                continue
            rs, last = 1, tc
            if vm == "restart":
                for later in rows[ri + 1 :]:
                    m = [x for x in later if x[0] == c and x[2] == "continue"]
                    if not m:
                        break
                    rs, last = rs + 1, m[0][3]
            tp = tc.tcPr
            css = [
                "vertical-align:"
                + {"center": "middle", "bottom": "bottom"}.get(
                    W(tp.find(qn("w:vAlign")), "val"), "top"
                )
            ]
            for side in ("top", "left", "bottom", "right"):
                own = (last if side == "bottom" else tc).tcPr.find(qn("w:tcBorders"))
                b = border(own.find(qn("w:" + side))) if own is not None else None
                if b is None and tb is not None:
                    edge = {
                        "top": ri == 0,
                        "bottom": ri + rs == len(rows),
                        "left": c == 0,
                        "right": c + n == len(grid),
                    }[side]
                    b = border(
                        tb.find(
                            qn(
                                "w:"
                                + (
                                    side
                                    if edge
                                    else ("insideH" if side in ("top", "bottom") else "insideV")
                                )
                            )
                        )
                    )
                if b:
                    css.append(f"border-{side}:{b}")
            inner = "".join(para(p) for p in tc.p_lst)
            # Word autofits narrow columns so that a single number never wraps; do it via padding.
            width = sum(grid[c : c + n])
            css.append(f"padding:0 {0.5 if width < 640 else 3.5}pt")
            if " " not in "".join(x.text or "" for x in tc.iter(qn("w:t"))).strip() and width < 640:
                css.append("white-space:nowrap")
                inner = inner.replace('<p style="', '<p style="white-space:nowrap;')
            td = W(tp.find(qn("w:textDirection")), "val")
            if td in ("btLr", "tbRl"):
                # Indents run along the rotated text, not across the column; keep lines tight so they fit.
                inner = re.sub(r'(<p style="[^"]*?)margin:[^;]*;', r"\1margin:0;", inner)
                inner = re.sub(r"line-height:[^;]*;", "line-height:1.1;white-space:normal;", inner)
                css.append("padding:0")
                rot = ";transform:rotate(180deg)" if td == "btLr" else ""
                hs = [
                    int(W(x.trPr.find(qn("w:trHeight")) if x.trPr is not None else None, "val", 0))
                    for x in trs[ri : ri + rs]
                ]
                size = f";height:{pt(sum(hs) - 80)}" if all(hs) else ""
                inner = f'<div style="writing-mode:vertical-rl;display:flex;flex-direction:column;justify-content:center;width:{width / 20 - 1:g}pt{size}{rot}">{inner}</div>'
            out.append(f'<td colspan="{n}" rowspan="{rs}" style="{";".join(css)}">{inner}</td>')
        out.append("</tr>")
    return "".join(out) + "</table>"


sections, cur = [], []
for e in d.element.body:
    if e.tag == qn("w:p"):
        cur.append(para(e))
        s = e.pPr.find(qn("w:sectPr")) if e.pPr is not None else None
        if s is not None:
            sections.append((s, cur))
            cur = []
    elif e.tag == qn("w:tbl"):
        cur.append(table(e))
    elif e.tag == qn("w:sectPr"):
        sections.append((e, cur))

final = pymupdf.open()
for i, (s, parts) in enumerate(sections):
    sz, m = s.find(qn("w:pgSz")), s.find(qn("w:pgMar"))
    page = (
        f"@page{{size:{pt(W(sz, 'w'))} {pt(W(sz, 'h'))};margin:"
        + " ".join(
            pt(int(W(m, k)) - (240 if k in ("left", "right") else 0))
            for k in ("top", "right", "bottom", "left")
        )
        + "}"
    )
    css = page + (
        "body{margin:0;padding:0 12pt;font-family:'Times New Roman';}p{white-space:pre-wrap;overflow-wrap:break-word}"
        "table{border-collapse:collapse;table-layout:fixed}td{padding:0 5.4pt}tr{break-inside:avoid}"
        ".pb{break-after:page}"
    )
    h, o = os.path.join(work, f"s{i}.html"), os.path.join(work, f"s{i}.pdf")
    open(h, "w").write(
        f'<!doctype html><html lang="uk"><meta charset="utf-8"><style>{css}</style><body>{"".join(parts)}</body></html>'
    )
    if os.path.exists(o):
        os.remove(o)  # never merge a stale print
    subprocess.run(
        [
            CHROME,
            "--headless",
            "--disable-gpu",
            "--no-first-run",
            f"--user-data-dir={work}/chrome",
            "--no-pdf-header-footer",
            f"--print-to-pdf={o}",
            "file://" + h,
        ],
        check=True,
        timeout=45,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    final.insert_pdf(pymupdf.open(o))


def characters(text):
    return Counter(re.sub(r"[\s\u200b\u00ad]", "", text))


want = characters("".join(t.text or "" for t in d.element.body.iter(qn("w:t"))))
got = characters("".join(p.get_text() for p in final))
if want != got:
    sys.exit(f"PDF text differs: missing {dict(want - got)}, extra {dict(got - want)}")
final.save(dst, garbage=4, deflate=True)
print("Text matches the .docx.")
for i, p in enumerate(final):
    print(i + 1, tuple(round(x) for x in p.rect[2:]), repr(p.get_text()[:60]))
