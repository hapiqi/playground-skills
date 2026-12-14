#!/usr/bin/env python3
"""Classify layout blocks into document structure and extract simple tables.

Usage:
    python3 structure.py --blocks BLOCKS.json --out OUT.json

Adds `kind` to each block (heading/para/caption/table/formula/ref/other),
reconstructs a section hierarchy from numbered headings, and detects table-like
blocks (multi-line text with aligned columns) to emit Markdown tables.

Output JSON:
    {"structure": [...], "sections": [...], "tables": [...],
     "summary": {"headings":N, "tables":N, ...}}
"""
import argparse
import json
import os
import re
import sys

HEADING_RE = re.compile(r"^\s*(\d+(?:\.\d+)*\.?)[ \t]+[A-Z].{0,120}$")
ABSTRACT_RE = re.compile(r"^\s*abstract\b", re.I)
CAPTION_RE = re.compile(r"^\s*(?:Fig(?:ure)?\.?|Table)\s*\d+", re.I)
FORMULA_RE = re.compile(r"(\\\[|\\begin\{equation\}|\$\$|=\s*$)")
CITE_RE = re.compile(r"^\s*\[\s*\d+\s*\](?:\s|$)|\(\s*[A-Z][A-Za-z\-]+,\s*\d{4}")


def classify(text):
    t = text.strip()
    if not t:
        return "empty"
    if HEADING_RE.match(t):
        return "heading"
    if ABSTRACT_RE.match(t):
        return "abstract"
    if CAPTION_RE.match(t):
        return "caption"
    if FORMULA_RE.search(t) and len(t) < 200:
        return "formula"
    if CITE_RE.match(t):
        return "ref"
    return "para"


def is_table_block(block):
    """Heuristic: many short lines with consistent internal gaps -> table."""
    lines = block.get("text", "").split("\n")
    if len(lines) < 2:
        return False
    # two or more whitespace-separated fields on most lines
    fields = [len(re.split(r"\s{2,}", ln.strip())) for ln in lines if ln.strip()]
    return len(fields) >= 2 and sum(1 for f in fields if f >= 2) >= max(2, len(fields) // 2)


def lines_to_markdown_table(lines):
    rows = []
    for ln in lines:
        cells = [c.strip() for c in re.split(r"\s{2,}", ln.strip()) if c.strip()]
        if cells:
            rows.append(cells)
    if not rows:
        return None
    ncol = max(len(r) for r in rows)
    rows = [r + [""] * (ncol - len(r)) for r in rows]
    out = []
    out.append("| " + " | ".join(rows[0]) + " |")
    out.append("| " + " | ".join(["---"] * ncol) + " |")
    for r in rows[1:]:
        out.append("| " + " | ".join(r) + " |")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--blocks", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    with open(args.blocks, encoding="utf-8") as f:
        data = json.load(f)
    pages = data.get("pages", [])

    structure = []
    sections = []
    tables = []
    n_head = n_tab = 0
    for pg in pages:
        for b in pg.get("blocks", []):
            # a block may start with a numbered heading followed by body text
            # (single-column pages merge them); split so the heading is a section.
            text = b.get("text", "")
            lines = text.split("\n")
            eff = [b]
            if (len(lines) > 1 and b.get("col", 0) != -1
                    and HEADING_RE.match(lines[0].strip())):
                hb = dict(b)
                hb["text"] = lines[0].strip()
                hb["kind"] = "heading"
                eff = [hb]
                rest = "\n".join(lines[1:]).strip()
                if rest:
                    rb = dict(b)
                    rb["id"] = b["id"] + "r"
                    rb["text"] = rest
                    rb["kind"] = classify(rest)
                    eff.append(rb)
            for eb in eff:
                # extract_layout pre-fills kind="unknown" for most blocks and
                # "table" for reconstructed grids; classify everything unknown.
                if eb.get("kind") in (None, "unknown"):
                    eb["kind"] = classify(eb.get("text", ""))
                structure.append(eb)
                # title/author/affiliation sit at the top of page 1 (centred
                # top matter). A numbered heading is valid only below that title
                # block on page 1, or anywhere on later pages (no title block).
                page_num = eb.get("page", 1)
                below_title_block = (page_num > 1) or (eb.get("y0", 0) > 0.25 * pg.get("height", 792))
                if eb["kind"] == "heading" and eb.get("col", 0) != -1 and below_title_block:
                    m = HEADING_RE.match(eb["text"].strip())
                    sections.append({"title": eb["text"].strip(), "page": eb["page"],
                                     "number": m.group(1) if m else None, "block_id": eb["id"]})
                    n_head += 1
                elif eb.get("table_markdown"):
                    tables.append({"block_id": eb["id"], "page": eb["page"],
                                   "markdown": eb["table_markdown"], "confidence": "high"})
                    n_tab += 1
                elif eb["kind"] in ("para", "caption", "other") and is_table_block(eb):
                    md = lines_to_markdown_table(eb["text"].split("\n"))
                    if md:
                        tables.append({"block_id": eb["id"], "page": eb["page"],
                                       "markdown": md, "confidence": "low"})
                        n_tab += 1

    result = {
        "structure": structure,
        "sections": sections,
        "tables": tables,
        "summary": {"blocks": len(structure), "headings": n_head, "tables": n_tab,
                    "sections": len(sections)},
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({"status": "ok", "summary": result["summary"], "out": args.out},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
