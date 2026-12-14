#!/usr/bin/env python3
"""Extract tables from a PDF using pdftotext's column-aligned (-layout) output.

Usage:
    python3 parse_tables.py --pdf PDF --out OUT.json

`pdftotext -layout` keeps table columns aligned with whitespace, which is much
easier to reconstruct than word-level boxes for simple ruled/bordered tables.
Detection: a run of >=2 consecutive lines, each with >=2 whitespace-separated
fields, is treated as a table. Output Markdown tables with page + line evidence.

Limitations (recorded, not guessed): merged cells / multi-row headers / very
irregular spacing may produce imperfect grids; such tables are flagged
`confidence: low` instead of being silently misaligned.

Output JSON:
    {"tables":[{"page":N,"markdown":"...","evidence_lines":[...],"confidence":"high|low"}]}
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def is_table_line(ln):
    return len(re.split(r"\s{2,}", ln.strip())) >= 2


def line_to_cells(ln):
    return [c.strip() for c in re.split(r"\s{2,}", ln.strip()) if c.strip()]


def cells_to_markdown(rows):
    ncol = max(len(r) for r in rows)
    rows = [r + [""] * (ncol - len(r)) for r in rows]
    out = ["| " + " | ".join(rows[0]) + " |",
           "| " + " | ".join(["---"] * ncol) + " |"]
    for r in rows[1:]:
        out.append("| " + " | ".join(r) + " |")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    if not shutil.which("pdftotext"):
        print(json.dumps({"status": "refused", "detail": "pdftotext unavailable"}))
        sys.exit(2)

    p = run(["pdftotext", "-layout", "-enc", "UTF-8", args.pdf, "-"])
    if p.returncode != 0:
        print(json.dumps({"status": "refused", "detail": p.stderr.strip()}))
        sys.exit(2)

    pages = p.stdout.split("\f")
    while pages and pages[-1].strip() == "":
        pages.pop()

    tables = []
    for pi, page_text in enumerate(pages, 1):
        lines = page_text.splitlines()
        i = 0
        while i < len(lines):
            if is_table_line(lines[i]):
                j = i
                while j < len(lines) and is_table_line(lines[j]):
                    j += 1
                run_lines = lines[i:j]
                if len(run_lines) >= 2:
                    rows = [line_to_cells(ln) for ln in run_lines]
                    ncol = max(len(r) for r in rows)
                    # confidence: high if every row has the same cell count
                    conf = "high" if all(len(r) == ncol for r in rows) else "low"
                    tables.append({"page": pi, "markdown": cells_to_markdown(rows),
                                   "evidence_lines": list(range(i + 1, j + 1)),
                                   "confidence": conf})
                i = j
            else:
                i += 1

    result = {"tables": tables, "summary": {"tables": len(tables)}}
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({"status": "ok", "tables": len(tables), "out": args.out},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
