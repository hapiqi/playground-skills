#!/usr/bin/env python3
"""Render structured notes (notes.json) to a standalone HTML preview.

Usage:
    python3 render_notes.py --notes NOTES.json --out PREVIEW.html [--title T]

Produces an HTML file that shows the paper card, per-section summaries,
knowledge points and their anchors, so a human reviewer can inspect the notes
without the original JSON. Pure Python (no pandoc required). Optionally also
writes notes.md (editable Markdown) next to the preview.
"""
import argparse
import html
import json
import os
import sys


def esc(s):
    return html.escape(str(s if s is not None else ""))


def card_rows(card):
    rows = []
    order = ["title", "authors", "affiliation", "research_question", "data",
             "methods", "main_findings", "limitations", "contribution"]
    for f in order:
        entry = card.get(f, {})
        if not isinstance(entry, dict):
            entry = {"value": entry}
        val = entry.get("value")
        anchor = entry.get("anchor")
        unav = entry.get("unavailable") or entry.get("reason")
        disp = esc(val) if val not in (None, "", []) else f"<i>未报告</i>{'：' + esc(unav) if unav else ''}"
        anchor_disp = esc(anchor) if anchor else "—"
        rows.append(f"<tr><th>{esc(f)}</th><td>{disp}</td><td class='a'>{anchor_disp}</td></tr>")
    return "\n".join(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--notes", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", default="Structured Notes")
    args = ap.parse_args()

    notes = json.load(open(args.notes, encoding="utf-8"))
    card = notes.get("paper_card", {})
    sections = notes.get("sections", [])
    kps = notes.get("knowledge_points", [])

    sec_html = []
    for s in sections:
        parts = []
        for key, label in (("purpose", "目的"), ("method", "方法"), ("results", "结果"), ("conclusion", "结论"), ("summary", "摘要")):
            if s.get(key):
                parts.append(f"<p><b>{label}</b>：{esc(s[key])}</p>")
        anchor = s.get("anchor") or s.get("block_id")
        sec_html.append(
            f"<section><h3>{esc(s.get('title', ''))}"
            f" <span class='loc'>页 {esc(s.get('page'))}｜{esc(anchor)}</span></h3>"
            f"{''.join(parts)}</section>")

    kp_html = []
    for k in kps:
        kp_html.append(f"<li><b>{esc(k.get('term', ''))}</b>：{esc(k.get('definition', k.get('note', '')))}"
                       f" <span class='loc'>{esc(k.get('anchor', ''))}</span></li>")
    kp_block = f"<h2>知识点</h2><ul>{''.join(kp_html)}</ul>" if kp_html else ""

    page = f"""<!DOCTYPE html>
<html lang="zh"><head><meta charset="utf-8">
<title>{esc(args.title)}</title>
<style>
body{{font-family:-apple-system,'Segoe UI','Noto Sans CJK SC',sans-serif;max-width:900px;margin:24px auto;padding:0 16px;color:#1a1a1a;line-height:1.6}}
h1{{border-bottom:2px solid #444;padding-bottom:8px}}h2{{margin-top:28px;color:#333}}
table{{border-collapse:collapse;width:100%;margin:12px 0}}th,td{{border:1px solid #ccc;padding:6px 10px;text-align:left;vertical-align:top}}
th{{background:#f2f2f2;width:140px}}td.a,.loc{{color:#666;font-size:0.9em;font-family:monospace}}
section{{border:1px solid #e0e0e0;border-radius:6px;padding:10px 14px;margin:10px 0}}
ul{{padding-left:22px}}i{{color:#888}}
</style></head><body>
<h1>{esc(notes.get('title') or args.title)}</h1>
<div class='meta'><b>case_id</b>：{esc(notes.get('case_id', '—'))}　<b>状态</b>：{esc(notes.get('status', '—'))}</div>
<h2>论文卡片</h2>
<table>{card_rows(card)}</table>
<h2>章节总结</h2>
{''.join(sec_html)}
{kp_block}
<h2>不确定与边界</h2>
<ul>{''.join(f"<li>{esc(u)}</li>" for u in notes.get('uncertainty', [])) or '<li>无</li>'}</ul>
</body></html>"""

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(page)
    print(json.dumps({"status": "ok", "out": args.out, "bytes": len(page)},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
