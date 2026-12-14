# 图谱查询模板（≥3 个真实查询）

每个查询用 `query_graph.py` 可复现，返回结果子图 + 支撑证据 + 无法确定的项。

| # | 查询 | 图操作 | 期望结果 |
| - | - | - | - |
| 1 | 某实体（如材料/方法）出现在哪几篇论文、哪些段落？ | `--op node --term <label>` | 节点 + mentions（source_id/paragraph_id/quote） |
| 2 | 某节点的邻居有哪些？用了什么关系？ | `--op neighbors --node <id>` | 邻居节点 + 关联边 |
| 3 | 哪些边属于某关系类型（如 uses / outperforms）？ | `--op relation --rel <type>` | 边列表 + 证据 |
| 4 | 跨论文同一概念是否合并？依据是什么？ | 查 alignment | merge/keep_separate + rationale |
| 5 | 某结论由哪些证据支持？ | 查节点的 mentions / 入边 | 证据链 |

## 查询结果要求

- 每个查询返回 `result_nodes` / `result_edges`，节点与边都带 `source_id` + `paragraph_id` + 原文短引；
- 查询无结果或关系不确定 → `status=undetermined` 并说明，不编结果；
- 同一术语跨论文若不能确定是同一实例 → 不合并，`alignment.decision=keep_separate` 并写理由。
