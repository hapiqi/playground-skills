#!/usr/bin/env python3
"""Build a structured-notes skeleton from an extracted paper structure.

Usage:
    python3 build_notes_skeleton.py --structure STRUCTURE.json --out OUT.json

Turns the layout/structure extraction into a fill-in skeleton for the agent:
    - paper_card: unified fields (title/authors/affiliation/research_question/
      data/methods/main_findings/limitations/contribution), each with a value
      slot (null) to be filled by the agent and an anchor slot;
    - sections: the paper's own sections (heading + page + block_id), each with
      purpose/method/results/conclusion slots;
    - anchor_index: every block -> (page, section, bbox, kind, text preview),
      so each note can point back to a block_id / page;
    - knowledge_candidates: frequent all-caps abbreviations (term candidates to
      help the agent, NOT a definitive answer).

This keeps the notes skeleton aligned to the paper's real section order rather
than a generic template.
"""
import argparse
import json
import os
import re
import sys

STOP = {"THE", "AND", "FOR", "WITH", "ARE", "NOT", "BUT", "FROM", "THAT", "THIS",
        "WAS", "WERE", "WHICH", "THEY", "THEIR", "THEN", "THAN", "WHEN", "WHILE",
        "THERE", "THESE", "THOSE", "INTO", "OVER", "UNDER", "EACH", "MORE", "MOST",
        "FIG", "TABLE", "AL", "ET"}

ABBR_RE = re.compile(r"\b[A-Z][A-Z0-9]{1,6}\b")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--structure", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    with open(args.structure, encoding="utf-8") as f:
        st = json.load(f)

    blocks = st.get("structure", [])
    sections = st.get("sections", [])

    # anchor index
    anchor_index = []
    for b in blocks:
        anchor_index.append({
            "block_id": b.get("id"),
            "page": b.get("page"),
            "bbox": [b.get("x0"), b.get("y0"), b.get("x1"), b.get("y1")],
            "kind": b.get("kind"),
            "text_preview": (b.get("text") or "")[:160],
        })

    # assign each block to the current section (blocks between headings)
    sec_of = {}
    cur_sec = None
    sec_blocks = {s.get("block_id"): s for s in sections}
    for b in blocks:
        if b.get("id") in sec_blocks:
            cur_sec = b.get("id")
        sec_of[b.get("id")] = cur_sec
    for a in anchor_index:
        a["section"] = sec_blocks.get(sec_of[a["block_id"]], {}).get("title") if sec_of[a["block_id"]] in sec_blocks else None

    # paper card fields
    card_fields = ["title", "authors", "affiliation", "research_question",
                   "data", "methods", "main_findings", "limitations", "contribution"]
    paper_card = {f: {"value": None, "anchor": None} for f in card_fields}

    # section skeleton
    sec_out = []
    for s in sections:
        sec_out.append({"number": s.get("number"), "title": s.get("title"),
                        "page": s.get("page"), "block_id": s.get("block_id"),
                        "purpose": None, "method": None, "results": None, "conclusion": None})

    # knowledge candidates: frequent all-caps abbreviations
    counts = {}
    for b in blocks:
        if b.get("kind") == "formula" or b.get("header_footer"):
            continue
        for tok in ABBR_RE.findall(b.get("text") or ""):
            tok = tok.strip(".,:;()[]")
            if tok in STOP or len(tok) < 2:
                continue
            counts[tok] = counts.get(tok, 0) + 1
    candidates = [{"term": t, "count": c} for t, c in
                  sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])) if c >= 2]

    result = {
        "paper_card": paper_card,
        "sections": sec_out,
        "anchor_index": anchor_index,
        "knowledge_candidates": candidates,
        "summary": {"blocks": len(blocks), "sections": len(sections),
                    "anchor_index": len(anchor_index), "candidates": len(candidates)},
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({"status": "ok", "summary": result["summary"], "out": args.out},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
