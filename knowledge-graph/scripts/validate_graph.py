#!/usr/bin/env python3
"""Validate a knowledge-graph deliverable (graph.json) for schema and evidence.

Usage:
    python3 validate_graph.py --graph GRAPH.json \
        [--entity-vocab templates/entity_vocab.json] \
        [--relation-vocab templates/relation_vocab.json] --out OUT.json

Checks:
    - every node has a unique id, a valid entity_type, a label and >=1 mention
      carrying {source_id, paragraph_id, quote};
    - every edge references existing nodes, uses a controlled relation type and
      carries evidence {source_id, paragraph_id, quote};
    - alignment records are present (cross-paper merge/keep-separate rationale);
    - at least 3 queries are present with a question and a result/status.

Output JSON: {"status":"ok|partial", "checks":{...}, "problems":[...]}
"""
import argparse
import json
import os
import sys

DEFAULT_ENTITY = ["researcher", "material", "method", "task", "metric", "conclusion"]
DEFAULT_RELATION = ["uses", "compares", "outperforms", "supports", "contradicts",
                    "evaluates", "measures", "related_to"]


def load_vocab(path, key, default):
    if path and os.path.exists(path):
        d = json.load(open(path, encoding="utf-8"))
        return [x["id"] for x in d.get(key, [])]
    return default


def mention_ok(m):
    return isinstance(m, dict) and (m.get("source_id") and m.get("paragraph_id") and (m.get("quote") or "").strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--graph", required=True)
    ap.add_argument("--entity-vocab", default=None)
    ap.add_argument("--relation-vocab", default=None)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    g = json.load(open(args.graph, encoding="utf-8"))
    entity_types = load_vocab(args.entity_vocab, "entity_types", DEFAULT_ENTITY)
    relation_types = load_vocab(args.relation_vocab, "relation_types", DEFAULT_RELATION)

    problems = []
    nodes = g.get("nodes", [])
    edges = g.get("edges", [])
    node_ids = set()
    n_node_ok = 0
    for nd in nodes:
        if not nd.get("node_id"):
            problems.append("node missing node_id")
            continue
        if nd["node_id"] in node_ids:
            problems.append(f"duplicate node_id {nd['node_id']}")
        node_ids.add(nd["node_id"])
        if nd.get("entity_type") not in entity_types:
            problems.append(f"node {nd.get('node_id')}: entity_type '{nd.get('entity_type')}' not in vocab")
        if not (nd.get("label") or "").strip():
            problems.append(f"node {nd.get('node_id')}: empty label")
        mentions = nd.get("mentions", [])
        if not mentions or not any(mention_ok(m) for m in mentions):
            problems.append(f"node {nd.get('node_id')}: no valid mention {source_id,paragraph_id,quote}")
        else:
            n_node_ok += 1

    n_edge_ok = 0
    for e in edges:
        if e.get("source") not in node_ids or e.get("target") not in node_ids:
            problems.append(f"edge {e.get('edge_id')}: source/target not in nodes")
            continue
        if e.get("relation") not in relation_types:
            problems.append(f"edge {e.get('edge_id')}: relation '{e.get('relation')}' not in vocab")
        ev = e.get("evidence") or {}
        if not mention_ok(ev):
            problems.append(f"edge {e.get('edge_id')}: missing evidence {source_id,paragraph_id,quote}")
        else:
            n_edge_ok += 1

    alignment = g.get("alignment", [])
    queries = g.get("queries", [])
    n_query_ok = sum(1 for q in queries if q.get("query") and (q.get("result_nodes") or q.get("result_edges") or q.get("status")))

    checks = {
        "nodes_total": len(nodes),
        "nodes_ok": n_node_ok,
        "edges_total": len(edges),
        "edges_ok": n_edge_ok,
        "alignment_records": len(alignment),
        "queries_total": len(queries),
        "queries_answered": n_query_ok,
    }
    ok = (len(nodes) > 0 and n_node_ok == len(nodes)
          and n_edge_ok == len(edges)
          and len(alignment) > 0
          and n_query_ok >= 3)

    result = {"status": "ok" if ok else "partial", "checks": checks, "problems": problems}
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({"status": result["status"], "checks": checks,
                      "problems": len(problems), "out": args.out}, ensure_ascii=False))


if __name__ == "__main__":
    main()
