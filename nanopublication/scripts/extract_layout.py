#!/usr/bin/env python3
"""Layout-aware text extraction with multi-column reading-order recovery.

Usage:
    python3 extract_layout.py --pdf PDF --out OUT.json

Uses `pdftotext -bbox-layout` for word-level coordinates, then:
    1. groups words into lines by y;
    2. classifies each line as full-width (spans most of the page), centred
       (title/author/page number), or a column line;
    3. detects the column split from the left edges (x0) of column lines;
    4. emits blocks in reading order: top-matter (full/centred) first, then
       left column top-to-bottom, then right column top-to-bottom;
    5. tags repeated top/bottom margin blocks as header/footer.

Output JSON:
    {"pages":[{"page","width","height","columns","blocks":[{"id","page","col",
      "x0","y0","x1","y1","kind","text","header_footer"}]}], "summary":{...}}
"""
import argparse
import json
import os
import re
import subprocess
import sys

WORD_RE = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)</word>')
PAGE_RE = re.compile(r'<page width="([\d.]+)" height="([\d.]+)">')
PAGE_END = re.compile(r'</page>')

FULL_WIDTH_RATIO = 0.55
CENTER_RATIO = 0.05
HEADER_RATIO = 0.09
FOOTER_RATIO = 0.88


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def group_lines(words, ytol=3.0, xgap=25.0):
    """Group words into lines by y, but never merge words separated by a large
    horizontal gap (that gap is the space between two columns, not word spacing)."""
    lines = []
    for w in sorted(words, key=lambda w: (w["y0"], w["x0"])):
        yc = (w["y0"] + w["y1"]) / 2.0
        placed = False
        for ln in lines:
            if abs((ln["y0"] + ln["y1"]) / 2.0 - yc) <= ytol:
                # horizontal proximity: overlap, or a small (intra-line) gap
                if w["x0"] <= ln["x1"] + xgap:
                    ln["words"].append(w)
                    ln["y0"] = min(ln["y0"], w["y0"])
                    ln["y1"] = max(ln["y1"], w["y1"])
                    ln["x0"] = min(ln["x0"], w["x0"])
                    ln["x1"] = max(ln["x1"], w["x1"])
                    placed = True
                    break
        if not placed:
            lines.append({"words": [w], "y0": w["y0"], "y1": w["y1"], "x0": w["x0"], "x1": w["x1"]})
    for ln in lines:
        ln["words"].sort(key=lambda w: w["x0"])
        ln["text"] = " ".join(w["text"] for w in ln["words"])
        ln["xc"] = (ln["x0"] + ln["x1"]) / 2.0
        ln["span"] = ln["x1"] - ln["x0"]
    lines.sort(key=lambda ln: ln["y0"])
    return lines


def classify_line(ln, width, left_margin):
    # "full" = starts at the body's left edge AND spans most of the width
    # (justified body text); a long centred title also spans a lot but starts
    # notably to the right of the margin, so it must not be "full".
    if ln["span"] > FULL_WIDTH_RATIO * width and ln["x0"] <= left_margin + 15.0:
        return "full"
    if abs(ln["xc"] - width / 2.0) < CENTER_RATIO * width and ln["x0"] > left_margin + 15.0:
        return "center"
    return "column"


def _is_body_line(ln):
    return len(re.findall(r"[A-Za-z0-9]", ln.get("text", ""))) >= 4


def detect_column_bounds(column_lines, width):
    # Only body-like lines count for column detection: superscripts, equation
    # fragments and page numbers are too short and would create phantom columns.
    body = [ln for ln in column_lines if _is_body_line(ln)]
    if not body:
        return [(0, width)]
    x0s = sorted(ln["x0"] for ln in body)
    gaps = [(x0s[i + 1] - x0s[i], (x0s[i], x0s[i + 1])) for i in range(len(x0s) - 1)]
    gaps.sort(reverse=True)
    if gaps and gaps[0][0] > 0.20 * width:
        split = (gaps[0][1][0] + gaps[0][1][1]) / 2.0
        left = sum(1 for ln in body if ln["x0"] < split)
        right = sum(1 for ln in body if ln["x0"] >= split)
        if left >= 4 and right >= 4:
            return [(0, split), (split, width)]
    return [(0, width)]


def is_margin(ln, height):
    return ln["y1"] < HEADER_RATIO * height or ln["y0"] > FOOTER_RATIO * height


def reconstruct_table(lines, y_tol=5.0, x_tol=15.0):
    """Rebuild a Markdown grid from short lines (cells) by clustering y into
    rows and ordering x within each row. Returns Markdown or None.

    Rejects blocks whose cells are not x-aligned into a small number of columns
    (e.g. equations with scattered symbols), and blocks full of equation glyphs."""
    if len(lines) < 3:
        return None
    if not all(len(ln["text"]) < 40 for ln in lines):
        return None
    # equation glyphs: not a table
    if any(any(ch in ln["text"] for ch in "=<>⟨⟩∑∫√×±") for ln in lines):
        return None
    rows = []
    for ln in sorted(lines, key=lambda l: l["y0"]):
        placed = False
        for row in rows:
            if abs(row["y"] - ln["y0"]) <= y_tol:
                row["cells"].append(ln)
                placed = True
                break
        if not placed:
            rows.append({"y": ln["y0"], "cells": [ln]})
    rows.sort(key=lambda r: r["y"])
    if len(rows) < 2:
        return None
    for row in rows:
        row["cells"].sort(key=lambda c: c["x0"])
    ncol = max(len(r["cells"]) for r in rows)
    if ncol < 2:
        return None
    # x-alignment: cells should cluster into ~ncol tight columns
    xs = sorted(c["x0"] for row in rows for c in row["cells"])
    clusters = 1 + sum(1 for a, b in zip(xs, xs[1:]) if b - a > x_tol)
    if clusters > ncol + 1:
        return None
    out = []
    for ri, row in enumerate(rows):
        cells = [c["text"] for c in row["cells"]]
        cells += [""] * (ncol - len(cells))
        out.append("| " + " | ".join(cells) + " |")
        if ri == 0:
            out.append("| " + " | ".join(["---"] * ncol) + " |")
    return "\n".join(out)


def make_blocks(group, page, col, seq, height):
    blocks = []
    for lines in group:
        y0 = min(ln["y0"] for ln in lines)
        y1 = max(ln["y1"] for ln in lines)
        x0 = min(ln["x0"] for ln in lines)
        x1 = max(ln["x1"] for ln in lines)
        text = "\n".join(ln["text"] for ln in lines)
        # header: near the top; footer: near the bottom and short (page number)
        hf = (y1 < HEADER_RATIO * height) or (y0 > 0.85 * height and len(text) < 30)
        block = {"id": f"b{page:03d}c{col}{seq:03d}", "page": page, "col": col,
                 "x0": round(x0, 1), "y0": round(y0, 1), "x1": round(x1, 1), "y1": round(y1, 1),
                 "kind": "unknown", "text": text, "header_footer": hf}
        md = reconstruct_table(lines)
        if md:
            block["table_markdown"] = md
            block["kind"] = "table"
        blocks.append(block)
        seq += 1
    return blocks, seq


def group_vertically(lines, gap_factor=1.5, min_gap=6.0):
    groups = []
    cur = []
    for ln in lines:
        if cur and (ln["y0"] - cur[-1]["y1"]) > gap_factor * max(ln["y1"] - ln["y0"], min_gap):
            groups.append(cur)
            cur = []
        cur.append(ln)
    if cur:
        groups.append(cur)
    return groups


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    if not os.path.exists(args.pdf):
        print(json.dumps({"status": "refused", "detail": f"PDF not found: {args.pdf}"}))
        sys.exit(2)

    xml = run(["pdftotext", "-bbox-layout", "-enc", "UTF-8", args.pdf, "-"]).stdout

    pages = []
    cur = None
    for raw in xml.splitlines():
        m = PAGE_RE.search(raw)
        if m:
            cur = {"page": len(pages) + 1, "width": float(m.group(1)), "height": float(m.group(2)), "words": []}
            pages.append(cur)
            continue
        if PAGE_END.search(raw):
            cur = None
            continue
        m = WORD_RE.search(raw)
        if m and cur is not None:
            cur["words"].append({"x0": float(m.group(1)), "y0": float(m.group(2)),
                                 "x1": float(m.group(3)), "y1": float(m.group(4)), "text": m.group(5)})

    out_pages = []
    total_blocks = total_cols = 0
    for pg in pages:
        lines = group_lines(pg["words"])
        left_margin = min((ln["x0"] for ln in lines), default=0.0)
        for ln in lines:
            ln["cls"] = classify_line(ln, pg["width"], left_margin)
        column_lines = [ln for ln in lines if ln["cls"] == "column"]
        bounds = detect_column_bounds(column_lines, pg["width"])
        n_cols = len(bounds) if column_lines else 1
        multi = n_cols >= 2

        # assign column index to column lines
        col_of = {}
        for ln in column_lines:
            for ci, (cx0, cx1) in enumerate(bounds):
                if cx0 <= ln["x0"] < cx1:
                    col_of[id(ln)] = ci
                    break
            else:
                col_of[id(ln)] = 0

        # top matter vs body depends on layout:
        #  - multi-column: full-width lines span both columns -> top matter;
        #  - single-column: reading order is simply top-to-bottom, so every line
        #    (title, author, abstract, equations, captions) is body; only
        #    header/footer lines are flagged and moved to the end.
        if multi:
            top_lines = sorted([ln for ln in lines if ln["cls"] in ("full", "center")], key=lambda ln: ln["y0"])
            body_by_col = {ci: [ln for ln in column_lines if col_of.get(id(ln)) == ci] for ci in range(n_cols)}
        else:
            top_lines = []
            body_by_col = {0: sorted(lines, key=lambda ln: ln["y0"])}

        seq = 0
        blocks = []
        # 1) top matter (title/abstract/author), ordered by y
        b, seq = make_blocks(group_vertically(top_lines), pg["page"], -1, seq, pg["height"])
        blocks.extend(b)

        # 2) columns left to right, top to bottom
        for ci in range(n_cols):
            col_groups = group_vertically(sorted(body_by_col.get(ci, []), key=lambda ln: ln["y0"]))
            b, seq = make_blocks(col_groups, pg["page"], ci, seq, pg["height"])
            blocks.extend(b)

        # keep reading order but place header/footer blocks at the end, flagged
        body = [b for b in blocks if not b["header_footer"]]
        hf = [b for b in blocks if b["header_footer"]]
        blocks = body + hf

        total_blocks += len(blocks)
        total_cols += n_cols
        out_pages.append({"page": pg["page"], "width": pg["width"], "height": pg["height"],
                          "columns": n_cols, "blocks": blocks})

    result = {"pages": out_pages,
              "summary": {"pages": len(out_pages), "blocks": total_blocks,
                          "avg_columns": round(total_cols / max(len(out_pages), 1), 2)}}
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({"status": "ok", "pages": len(out_pages), "blocks": total_blocks,
                      "out": args.out}, ensure_ascii=False))


if __name__ == "__main__":
    main()
