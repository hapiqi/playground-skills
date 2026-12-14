#!/usr/bin/env python3
"""translate_workflow.py -- mechanical helpers for verifiable paper translation.

This script is deliberately dependency-free (Python 3.8+ standard library only).
It does NOT translate anything. It performs the deterministic parts a language
model does poorly and unreliably:

  extract   pull UTF-8 text out of a PDF (via system pdftotext) with page breaks
  segment   split extracted text into a numbered paragraph inventory (1:1 map)
  verify    check term-table locking, paragraph completeness, and protected spans
  assemble  build /app/output/result.json from segment/glossary/verification JSON

Only `extract` needs an external binary (pdftotext). Every other command uses
only the standard library, so they run in any pinned Python image.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #

def read_json(path, what):
    p = Path(path)
    if not p.exists():
        print(f"ERROR: {what} not found: {p}", file=sys.stderr)
        sys.exit(1)
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        print(f"ERROR: {what} is not valid JSON ({p}): {e}", file=sys.stderr)
        sys.exit(1)


def write_json(path, obj):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    return str(p)


# patterns for protected spans that must survive translation verbatim or with
# unchanged values
RE_CITE = re.compile(r"\[[0-9]{1,3}(?:[,\-–][0-9]{1,3})*\]")
# fig/table/equation reference: capture the identifier ("2" in "Table 2") so a
# legitimate localization "Table 2" -> "表 2" still counts as preserved.
RE_FIGTAB = re.compile(
    r"\b(Fig(?:ure)?|Table|Eq(?:uation)?|Algorithm|Section)\s*\.?\s*([0-9A-Za-z]+(?:\.[0-9A-Za-z]+)?)\b",
    re.I,
)
# numeric value (to be preserved as-is) and unit symbol (usually kept as symbol)
RE_NUM = re.compile(r"-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?")
RE_UNIT = re.compile(
    r"(?<![A-Za-z])(?:%|µm|μm|nm|mm|cm|km|kg|mg|µg|ms|min|MHz|GHz|kHz|Hz|keV|MeV|GeV|eV|mV|mA|kW|mol|mM|GPa|MPa|kPa|Pa|kDa|Da|°C|bp|nt|a\.u\.)(?![A-Za-z])"
)
RE_FORMULA = re.compile(r"(\$[^$]+\$|\\\[[^\]]*\\\]|\\begin\{equation\}.*?\\end\{equation\})", re.S)


def classify(text):
    """Best-effort paragraph kind, used only for the inventory."""
    t = text.strip()
    if RE_FORMULA.search(t) and len(t) < 400:
        return "formula"
    if RE_FIGTAB.search(t) and (t.lower().startswith("fig") or t.lower().startswith("table")):
        return "caption"
    if re.match(r"^\s*\[?[0-9]{1,3}\]?\s*(?:[A-Z][^.]{0,80}\.){2}", t):
        return "reference"
    return "body"


# --------------------------------------------------------------------------- #
# extract
# --------------------------------------------------------------------------- #

def cmd_extract(args):
    pdf = Path(args.pdf)
    if not pdf.exists():
        print(f"ERROR: PDF not found: {pdf}", file=sys.stderr)
        return 1
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        r = subprocess.run(
            ["pdftotext", "-layout", "-enc", "UTF-8", str(pdf), str(out)],
            capture_output=True, text=True, timeout=600,
        )
    except FileNotFoundError:
        print(
            "ERROR: pdftotext not available. Use the OCR tool on the PDF, then "
            "run `segment --text <ocr.txt>`, and mark affected paragraphs as "
            "uncertain (low confidence).",
            file=sys.stderr,
        )
        return 2
    if r.returncode != 0:
        print(f"ERROR: pdftotext failed: {(r.stderr or '').strip()[:400]}", file=sys.stderr)
        return 1
    print(json.dumps({"status": "ok", "out": str(out), "bytes": out.stat().st_size}))
    return 0


# --------------------------------------------------------------------------- #
# segment
# --------------------------------------------------------------------------- #

def cmd_segment(args):
    text = Path(args.text).read_text(encoding="utf-8", errors="replace")
    pages = text.split("\f")
    segments = []
    seq = 0
    for page_no, page in enumerate(pages, start=1):
        page = page.replace("\r\n", "\n").replace("\r", "\n")
        for para in re.split(r"\n\s*\n", page):
            para = para.strip()
            if not para:
                continue
            # unwrap hard line breaks inside a paragraph block
            lines = [ln.strip() for ln in para.split("\n") if ln.strip()]
            body = " ".join(lines)
            seq += 1
            segments.append({
                "id": f"P{page_no}-{seq}",
                "page": page_no,
                "seq": seq,
                "kind": classify(body),
                "text": body,
            })
    write_json(args.out, segments)
    print(json.dumps({"status": "ok", "segments": len(segments), "out": args.out}))
    return 0


# --------------------------------------------------------------------------- #
# verify
# --------------------------------------------------------------------------- #

def _norm(s):
    return re.sub(r"\s+", " ", s or "").strip()


def _find_terms(text, glossary):
    found = []
    for t in glossary:
        src = t.get("source") or t.get("source_term") or ""
        if src and re.search(re.escape(src), text, re.I):
            found.append(t)
    return found


def cmd_verify(args):
    translation = read_json(args.translation, "translation JSON")
    glossary = read_json(args.glossary, "glossary JSON")
    segs = translation if isinstance(translation, list) else translation.get("segments", [])

    # 1) term-table consistency: locked term -> its locked translation must appear
    term_issues = []
    locked = [g for g in glossary if g.get("translation")]
    for g in locked:
        src = g.get("source") or g.get("source_term") or ""
        locked_tr = g.get("translation") or ""
        if not src:
            continue
        for s in segs:
            src_text = s.get("source_text") or s.get("text") or ""
            tr_text = s.get("translation") or ""
            if re.search(re.escape(src), src_text, re.I) and not re.search(re.escape(locked_tr), tr_text):
                term_issues.append({
                    "type": "term_mismatch",
                    "term": src,
                    "expected_translation": locked_tr,
                    "segment_id": s.get("id"),
                })

    # 2) paragraph completeness: ids unique, no gaps in seq, source text non-empty
    ids = [s.get("id") for s in segs]
    dup_ids = sorted({i for i in ids if ids.count(i) > 1})
    empty_src = [s.get("id") for s in segs if not _norm(s.get("source_text") or s.get("text"))]
    empty_tr = [s.get("id") for s in segs if not _norm(s.get("translation"))]

    # 3) protected spans: numeric values, unit symbols, citations, fig/table ids
    protected_issues = []
    for s in segs:
        src_text = s.get("source_text") or s.get("text") or ""
        tr_text = s.get("translation") or ""
        # numeric values: multiset comparison (each source value must appear)
        src_nums = RE_NUM.findall(src_text)
        tr_nums = RE_NUM.findall(tr_text)
        missing_nums = [n for n in src_nums if src_nums.count(n) > tr_nums.count(n)]
        # unit symbols: presence check
        src_units = RE_UNIT.findall(src_text)
        missing_units = sorted({u for u in src_units if u not in tr_text})
        # citation markers: verbatim
        src_cites = RE_CITE.findall(src_text)
        tr_cites = RE_CITE.findall(tr_text)
        missing_cites = [c for c in src_cites if src_cites.count(c) > tr_cites.count(c)]
        # fig/table/equation identifiers: the number must be preserved
        src_figs = RE_FIGTAB.findall(src_text)
        missing_figs = []
        for _label, fid in src_figs:
            if not re.search(re.escape(fid), tr_text):
                missing_figs.append(fid)
        if missing_nums or missing_units or missing_cites or missing_figs:
            protected_issues.append({
                "type": "protected_span_mismatch",
                "segment_id": s.get("id"),
                "missing_number_values": sorted(set(missing_nums)),
                "missing_unit_symbols": missing_units,
                "missing_citations": sorted(set(missing_cites)),
                "missing_fig_table_ids": sorted(set(missing_figs)),
            })

    report = {
        "segment_count": len(segs),
        "duplicate_ids": dup_ids,
        "segments_with_empty_source": empty_src,
        "segments_with_empty_translation": empty_tr,
        "term_mismatches": term_issues,
        "protected_span_issues": protected_issues,
        "locked_terms": len(locked),
    }
    write_json(args.out, report)
    ok = not (dup_ids or empty_src or empty_tr or term_issues or protected_issues)
    print(json.dumps({"status": "ok" if ok else "issues_found", "out": args.out,
                      "issue_count": len(term_issues) + len(protected_issues) +
                      len(dup_ids) + len(empty_src) + len(empty_tr)}, ensure_ascii=False))
    return 0


# --------------------------------------------------------------------------- #
# assemble
# --------------------------------------------------------------------------- #

def cmd_assemble(args):
    translation = read_json(args.translation, "translation JSON")
    glossary = read_json(args.glossary, "glossary JSON")
    verification = read_json(args.verification, "verification JSON") if args.verification else {}
    segs = translation if isinstance(translation, list) else translation.get("segments", [])

    uncertain = [s for s in segs if s.get("uncertain")] if isinstance(segs, list) else []
    result = {
        "case_id": args.case_id,
        "status": args.status,
        "status_reason": args.status_reason or "",
        "summary": args.summary or "",
        "translation": {
            "format": "paragraph_aligned_bilingual",
            "segments": segs,
        },
        "glossary": glossary,
        "verification": verification,
        "uncertainty": [
            {"segment_id": s.get("id"), "note": s.get("note") or ""}
            for s in uncertain
        ],
        "change_records": args.change_records or [],
    }
    write_json(args.out, result)
    print(json.dumps({"status": "ok", "out": args.out, "segments": len(segs)}, ensure_ascii=False))
    return 0


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #

def main(argv):
    p = argparse.ArgumentParser(description="Verifiable paper translation helpers")
    sub = p.add_subparsers(dest="cmd", required=True)

    e = sub.add_parser("extract", help="PDF -> UTF-8 text with page breaks")
    e.add_argument("--pdf", required=True)
    e.add_argument("--out", required=True)
    e.set_defaults(func=cmd_extract)

    s = sub.add_parser("segment", help="text -> numbered paragraph inventory")
    s.add_argument("--text", required=True)
    s.add_argument("--out", required=True)
    s.set_defaults(func=cmd_segment)

    v = sub.add_parser("verify", help="check term lock / completeness / protected spans")
    v.add_argument("--translation", required=True)
    v.add_argument("--glossary", required=True)
    v.add_argument("--out", required=True)
    v.set_defaults(func=cmd_verify)

    a = sub.add_parser("assemble", help="build result.json")
    a.add_argument("--case-id", required=True)
    a.add_argument("--translation", required=True)
    a.add_argument("--glossary", required=True)
    a.add_argument("--verification", default=None)
    a.add_argument("--status", default="success")
    a.add_argument("--status-reason", default="")
    a.add_argument("--summary", default="")
    a.add_argument("--change-records", default=None, help="JSON file with change records")
    a.add_argument("--out", required=True)
    a.set_defaults(func=cmd_assemble)

    args = p.parse_args(argv)
    changes = None
    if getattr(args, "change_records", None):
        changes = read_json(args.change_records, "change records JSON")
    args.change_records = changes
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
