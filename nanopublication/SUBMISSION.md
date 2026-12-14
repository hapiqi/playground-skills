# 阅读14｜微型出版物（Nanopublication）— 作品说明

## 好任务

把论文"读进知识库"最常见的失败不是提取不出字，而是**结论被整段压扁**：一段复合句塞进一个字段、证据只给笼统出处、断言/证据/来源链路断掉、导出结构下游还要人工清洗。本任务值得做：把"拆得细、对得上、追得回、读得懂"变成**可执行、可复核的断言抽取**。

## 好作品

本作品是一个 **Nanopublication 抽取 Skill**（`SKILL.md` + 9 个脚本 + 5 个模板），聚焦「断言拆解 + 证据绑定 + 来源元数据 + 结构化导出」这一条链路。

工作流（详见 `SKILL.md` §3 与 `README.md`）：

1. **提取结构**（脚本）：`detect_pdf.py` → `extract_layout.py`（多栏阅读顺序）→ `structure.py`（真实章节/表格）→ `parse_tables.py`；
2. **生成骨架**：`build_np_skeleton.py` 提取来源元数据候选（标题/作者/年份/DOI）、逐块锚点索引、候选句；
3. **拆断言绑证据**（模型）：按受控词表把结论拆成 subject-predicate-object 原子断言，每条绑定最小证据片段 + `block_id`/页码 + direct/indirect；
4. **校验导出**：`validate_nanopub.py` 检查三元组/词表/证据/来源/过宽，`export_nanopub.py` 导出 JSON-LD 与 Trig；
5. **交付**：`result.json`（含 `output_contract` 全部字段）+ `np.json`（可编辑）+ `nanopubs.jsonld`/`nanopubs.trig`（机器可读）。

字段字典（`templates/nanopub_schema.md`）、受控词表（`templates/predicate_vocab.json`，10 类关系）、20 条断言示例（`templates/example_nanopubs.json`，标注为示例）、异常处理与最小示例见 `SKILL.md` 与 `README.md`。脚本纯标准库实现。

## 好效果

对比口径（与平台固定案例白板一致）：

- 相同论文、相同工具权限与预算下，「基础 Agent」vs「加载本 Skill 的 Agent」；
- 用脚本对真实产物机械判定得到可复算指标：**三元组完整率**（`triples_complete / assertions_total`）、**词表合规率**（`predicate_in_vocab / assertions_total`）、**证据绑定率**（`evidence_bound / assertions_total`）、**来源完整率**（`source_complete / assertions_total`）、**候选句规模**（`candidate_sentences`）；
- 目标增益：原子断言取代整段摘要（拆得细）、每条断言绑定可解析证据锚点（对得上）、断言-证据-来源链路完整（追得回）、JSON-LD/Trig 下游可直接解析（读得懂）。

实际三个固定案例的对照结果与得分**由评测平台运行生成**（本题为人工评审 `human_review_only`），本说明不预先填报任何测试成绩或运行日志。提交材料只含 Skill 及必要文本资源，不含正式案例答案、白板或预生成结果。

> GitHub 公开作品链接：本提交未附 `GITHUB_URL.txt`（暂无公开仓库），该项按 0 分计，其余评分项不受影响。
