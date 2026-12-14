# 阅读15｜文献知识图谱构建 — 作品说明

## 好任务

把论文读进知识图谱最常见的失败不是抽不出词，而是**凭空补全、共现当证据、跨篇乱合并、导出没法查**。本任务值得做：把"抽得准、连得对、对得齐、查得到回得去"变成**可运行、可复核的图谱构建**。

## 好作品

本作品是一个**文献知识图谱构建 Skill**（`SKILL.md` + 4 个脚本 + 8 个模板），聚焦「实体识别 + 关系抽取 + 来源绑定 + 跨篇对齐 + 图谱导出 + 查询」这一条链路。

工作流（详见 `SKILL.md` §3 与 `README.md`）：

1. **盘点语料**：`corpus_inventory.py` 防御式读 `corpus-manifest.json`/`material.json`/两篇正文，认准 source_id 与 paragraph_id；
2. **抽实体**（模型）：按 6 类实体词表抽真实对象，每个带 `mentions[]`（source_id + paragraph_id + 原文短引）；
3. **抽关系**（模型）：按 8 类关系词表建边，只建有证据的关系，标方向/条件/强度；
4. **跨篇对齐**（模型）：别名合并写 rationale；同名术语不能判定同/异则 `keep_separate`；不合成跨篇结论；
5. **校验导出**：`validate_graph.py`（证据/对齐/查询）+ `export_graph.py`（GraphML/CSV/JSON）；
6. **查询**：≥3 个真实查询，`query_graph.py`（node/neighbors/relation/verify）复现，结果带证据。

输入输出、字段字典（`templates/graph_schema.md`）、实体/关系词表、查询模板、示例图谱（标注为示例）见 `SKILL.md` 与 `README.md`。脚本纯标准库实现。

**本题关键约束已内化**：输入是两篇独立论文文本（JATS 段落，非 PDF）；位置用 paragraph_id 而非 PDF 页码；根 DOI/title/authors 不套用第二篇；同名跨篇术语不默认合并；不推断图像/附件/底层数据。

## 好效果

对比口径（与平台固定案例白板一致）：

- 相同语料、相同要求与预算下，「基础 Agent」vs「加载本 Skill 的 Agent」；
- 用脚本对真实产物机械判定得到可复算指标：**节点证据完整率**（`nodes_ok / nodes_total`）、**边证据完整率**（`edges_ok / edges_total`）、**对齐记录数**（`alignment_records`）、**查询可答数**（`queries_answered`）；
- 目标增益：实体忠实原文不补全（抽得准）、关系有证据有方向（连得对）、别名合并有依据且不错误合并（对得齐）、GraphML/CSV 可查询且每条带 source_id/paragraph_id/quote（查得到回得去）。

实际三个固定案例的对照结果与得分**由评测平台运行生成**（本题为人工评审 `human_review_only`），本说明不预先填报任何测试成绩或运行日志。提交材料只含 Skill 及必要文本资源，不含正式案例答案、白板或预生成结果。

> GitHub 公开作品链接：本提交未附 `GITHUB_URL.txt`（暂无公开仓库），该项按 0 分计，其余评分项不受影响。
