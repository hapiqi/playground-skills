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

HEADING_RE = re.compile(r"^\s*(\d+(?:\.\d+)*\.?)\s+[A-Z].{0,120}$")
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
            b["kind"] = classify(b.get("text", ""))
            structure.append(b)
            if b["kind"] == "heading":
                m = HEADING_RE.match(b["text"].strip())
                sections.append({"title": b["text"].strip(), "page": b["page"],
                                 "number": m.group(1) if m else None, "block_id": b["id"]})
                n_head += 1
            elif b.get("table_markdown"):
                tables.append({"block_id": b["id"], "page": b["page"],
                               "markdown": b["table_markdown"], "confidence": "high"})
                n_tab += 1
            elif b["kind"] in ("para", "caption", "other") and is_table_block(b):
                md = lines_to_markdown_table(b["text"].split("\n"))
                if md:
                    tables.append({"block_id": b["id"], "page": b["page"],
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
