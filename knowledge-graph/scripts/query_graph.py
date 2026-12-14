#!/usr/bin/env python3
"""Run simple queries over a knowledge graph (graph.json).

Usage:
    python3 query_graph.py --graph GRAPH.json --op node --term "silver"
    python3 query_graph.py --graph GRAPH.json --op neighbors --node n001
    python3 query_graph.py --graph GRAPH.json --op relation --rel uses
    python3 query_graph.py --graph GRAPH.json --op verify

Operations:
    node      find nodes whose label/aliases contain --term
    neighbors neighbours + incident edges of --node
    relation  all edges of --rel
    verify    check that the queries recorded in graph.json reference existing
              nodes/edges (result consistency)

Each returned node/edge keeps its source_id/paragraph_id/quote evidence so the
result subgraph remains traceable back to the original text.
"""
import argparse
import json
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--graph", required=True)
    ap.add_argument("--op", required=True, choices=["node", "neighbors", "relation", "verify"])
    ap.add_argument("--term", default=None)
    ap.add_argument("--node", default=None)
    ap.add_argument("--rel", default=None)
    args = ap.parse_args()

    g = json.load(open(args.graph, encoding="utf-8"))
    nodes = g.get("nodes", [])
    edges = g.get("edges", [])
    node_by_id = {n.get("node_id"): n for n in nodes}

    if args.op == "node":
        term = (args.term or "").lower()
        hits = [n for n in nodes if term in (n.get("label") or "").lower()
                or any(term in (a or "").lower() for a in n.get("aliases", []))]
        print(json.dumps({"op": "node", "term": args.term, "matches": hits}, ensure_ascii=False, indent=2))

    elif args.op == "neighbors":
        nid = args.node
        if nid not in node_by_id:
            print(json.dumps({"op": "neighbors", "node": nid, "error": "node not found"}, ensure_ascii=False))
            sys.exit(1)
        inc = [e for e in edges if e.get("source") == nid or e.get("target") == nid]
        nbrs = [node_by_id[e["target"] if e["source"] == nid else e["source"]] for e in inc
                if (e["target"] if e["source"] == nid else e["source"]) in node_by_id]
        print(json.dumps({"op": "neighbors", "node": node_by_id[nid],
                          "neighbors": nbrs, "edges": inc}, ensure_ascii=False, indent=2))

    elif args.op == "relation":
        hits = [e for e in edges if e.get("relation") == args.rel]
        print(json.dumps({"op": "relation", "relation": args.rel, "edges": hits}, ensure_ascii=False, indent=2))

    elif args.op == "verify":
        problems = []
        for q in g.get("queries", []):
            for nid in q.get("result_nodes", []):
                if nid not in node_by_id:
                    problems.append(f"query '{q.get('query')}': result node {nid} not in graph")
            for eid in q.get("result_edges", []):
                if not any(e.get("edge_id") == eid for e in edges):
                    problems.append(f"query '{q.get('query')}': result edge {eid} not in graph")
        print(json.dumps({"op": "verify", "queries": len(g.get("queries", [])),
                          "consistent": not problems, "problems": problems}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
