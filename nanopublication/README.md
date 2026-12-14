# Paper Nanopublication — 使用与方法说明

用「提取结构 → 生成骨架 → 拆断言绑证据 → 校验导出」链路，把论文结论拆成原子断言（subject-predicate-object），绑定证据与来源，导出 JSON-LD/Trig。

## 1. 依赖与安装

| 依赖 | 用途 | 缺失时行为 |
| --- | --- | --- |
| Python 3.8+ | 所有脚本 | 必需 |
| `pdftotext`/`pdfinfo`（poppler） | 文字层 + bbox 布局 | 无则 `status=refused` |
| `pdftoppm` + `tesseract` | 扫描页 OCR | 无则扫描页 `partial`，不编造 |

脚本均为纯 Python 标准库（含 JSON-LD/Trig 生成，无需 rdflib）。运行时刻设 `$SKILL_DIR` 为 SKILL.md 所在目录。

## 2. 调用步骤

见 `SKILL.md` §3。命令摘要：

```bash
python3 "$SKILL_DIR/scripts/detect_pdf.py" --pdf <PDF> --out /app/work/info.json
python3 "$SKILL_DIR/scripts/extract_layout.py" --pdf <PDF> --out /app/work/blocks.json
python3 "$SKILL_DIR/scripts/structure.py" --blocks /app/work/blocks.json --out /app/work/structure.json
python3 "$SKILL_DIR/scripts/parse_tables.py" --pdf <PDF> --out /app/work/tables.json
python3 "$SKILL_DIR/scripts/build_np_skeleton.py" --structure /app/work/structure.json --out /app/work/skeleton.json
# 模型生成 /app/output/np.json（source + assertions，均带证据锚点）
python3 "$SKILL_DIR/scripts/validate_nanopub.py" --np /app/output/np.json --skeleton /app/work/skeleton.json --vocab "$SKILL_DIR/templates/predicate_vocab.json" --out /app/work/verify.json
python3 "$SKILL_DIR/scripts/export_nanopub.py" --np /app/output/np.json --outdir /app/output
```

## 3. 输入输出

- 输入：`/input/case.json`（`case_id`、PDF 路径、`output_contract`）、`/input/task.md`、真实论文 PDF。
- 输出：`/app/output/` 下 `result.json`（含 `output_contract` 全部字段）、`np.json`、`nanopubs.jsonld`、`nanopubs.trig`；`/app/work/` 下 `skeleton.json`、`verify.json`、`blocks.json`、`structure.json` 等中间产物。

## 4. 关键方法与口径

- **结构化提取复用**：`extract_layout.py`（多栏阅读顺序）+ `structure.py`（真实章节/表格）提供带锚点原文；
- **来源候选 + 锚点索引**：`build_np_skeleton.py` 提取标题/作者候选、年份/DOI 正则、逐块锚点映射与候选句；
- **受控词表 + 校验**：`templates/predicate_vocab.json` 约束关系类型（10 类），`validate_nanopub.py` 检查三元组/词表/证据/来源/过宽；
- **标准导出**：`export_nanopub.py` 生成 JSON-LD（`@context`+`@graph`）与 Trig（assertion/provenance/pubinfo 命名图）。

## 5. 适用场景与限制

- 适用：可抽取文字层或可 OCR 的论文；需要把结论拆成可检索、可机器读取断言（知识单元构建）的场景。
- 限制：断言拆解与关系类型判断由模型完成（受预算约束）；数值与变量按原文保留，不自动单位换算；无 rdflib，Trig 为受控的手写序列化（覆盖本题约定字段）；扫描件与乱码按 OCR/字符集如实标注。

## 6. 失败处理与自查

- 失败：脚本返回非零码并打印原因；加密/无文字层/缺工具逐项记录。
- 自查：`verify.json` 的 `checks`（triples_complete / predicate_in_vocab / evidence_bound / source_complete）与 `problems`；`skeleton.json.summary` 的 anchor_index/candidate_sentences 计数；导出文件 `nanopubs.jsonld`/`nanopubs.trig`。
