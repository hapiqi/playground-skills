---
name: paper-nanopublication
description: >-
  Decompose a paper's key conclusions into atomic, verifiable assertions
  (subject-predicate-object), bind each to a minimal evidence fragment and its
  page/block position, record source metadata, and export machine-readable
  Nanopublication formats (JSON-LD / Trig). Use whenever an agent must turn
  paper claims into structured, traceable knowledge units.
---

# 微型出版物（Nanopublication）

把论文关键结论拆成**一条条可独立判断真假的原子断言**，每条绑定最小证据片段与原文位置、记录来源元数据，并导出可机器读取的 Nanopublication 结构（JSON-LD / Trig）。核心保证四项：**拆得细、对得上、追得回、读得懂**。

## 0. 触发与适用条件

- 适用：需要把论文结论拆成 subject-predicate-object 断言、绑定证据与来源、导出可机器解析的结构（JSON-LD/Trig）。
- 不适用：只需整段摘要、不需要断言粒度/证据锚点/序列化形态时——本题要求结构化断言，拒绝把整段话塞进一个字段。

## 1. 输入

运行时刻固定输入（以实际文件为准，不臆测内容）：

| 路径 | 内容 |
| --- | --- |
| `/input/case.json` | 案例定义：`case_id`、任务说明、论文 PDF 路径、输入约束、`output_contract` |
| `/input/task.md` | 题目原文（本题为 Nanopublication） |
| 论文 PDF | 路径在 `case.json` 给出；**真实 PDF，无预抽取答案层** |

先读 `/input/case.json` 与 `/input/task.md`，再读 PDF 实际内容。**不依据错误的领域标签补造内容**；标签只作检索提示。

## 2. 输出

工作目录 `/app/work`；最终结果写入 `/app/output`：

| 文件 | 说明 |
| --- | --- |
| `result.json` | 结构化结果（§8），**含 `case.json` 的 `output_contract` 全部字段** + `case_id`/`status`/`sources`/`uncertainty`/`change_log` |
| `np.json` | 可编辑断言集（source 元数据 + assertions[]，见 `templates/nanopub_schema.md`） |
| `nanopubs.jsonld` | 机器可读 JSON-LD 导出 |
| `nanopubs.trig` | 机器可读 Trig 导出（每条断言 = assertion/provenance/pubinfo 命名图） |
| `skeleton.json` | 来源元数据候选 + 锚点索引 + 候选句（`build_np_skeleton.py` 生成） |
| `verify.json` | 校验结果（`validate_nanopub.py` 生成） |

## 3. 完整工作流

### 步骤 1：读题与识别边界
读 `/input/case.json` 与 `task.md`，记录 `case_id`、PDF 路径、任务范围与 `output_contract`。写一句"本次交付什么"到 `change_log`。

### 步骤 2：提取论文结构（脚本，不耗模型请求）
```bash
python3 "$SKILL_DIR/scripts/detect_pdf.py" --pdf <PDF> --out /app/work/info.json
python3 "$SKILL_DIR/scripts/extract_layout.py" --pdf <PDF> --out /app/work/blocks.json
python3 "$SKILL_DIR/scripts/structure.py" --blocks /app/work/blocks.json --out /app/work/structure.json
python3 "$SKILL_DIR/scripts/parse_tables.py" --pdf <PDF> --out /app/work/tables.json
```
扫描页按 §6 走 OCR 回退。

### 步骤 3：生成 Nanopublication 骨架（脚本）
```bash
python3 "$SKILL_DIR/scripts/build_np_skeleton.py" --structure /app/work/structure.json --out /app/work/skeleton.json
```
产出：来源元数据候选（标题/作者候选、年份/DOI 正则）、`anchor_index`（`block_id`→页码/章节/bbox）、候选句（带锚点）。候选只是提示，**由模型确认**。

### 步骤 4：拆断言 + 绑证据 + 记来源（模型请求，只花在判读上）
逐句阅读 `skeleton.candidate_sentences` 与 `blocks.json` 原文，按 §5 口径生成 `np.json`：
- **拆断言**：每个复合句拆成多条 subject-predicate-object 原子断言，保留 `condition`/`modality`；
- **绑证据**：每条断言填 `evidence.quote`（最小充分片段）+ `anchor`（`block_id`/`page:N`/`bbox`）+ `evidence_type`（direct/indirect）；
- **记来源**：填 `source`（标题/作者/年份/DOI/版本），缺失标 `null` + 说明。

**predicate 必须取自 `templates/predicate_vocab.json`**（受控词表：measures/has_value/uses_method/compares_to/correlates_with/affects/contains/located_in/defined_as/reports）。

### 步骤 5：校验 + 导出（脚本）
```bash
python3 "$SKILL_DIR/scripts/validate_nanopub.py" --np /app/output/np.json --skeleton /app/work/skeleton.json --vocab "$SKILL_DIR/templates/predicate_vocab.json" --out /app/work/verify.json
python3 "$SKILL_DIR/scripts/export_nanopub.py" --np /app/output/np.json --outdir /app/output
```
`validate_nanopub.py` 检查：三元组齐全、predicate 在受控词表、证据锚点可解析、来源元数据完整、断言过宽/证据缺失。不通过则回到步骤 4 补。

### 步骤 6：组装交付物
把 `np.json` 的内容写进 `result.json`（§8），连同 `nanopubs.jsonld`/`nanopubs.trig` 交付。

## 4. 拆解与绑定口径（拆得细 / 对得上）

- **拆得细**：一个复合句（并列/因果）拆成多条各自可判真假的断言；保留让结论成立的范围与条件（温度、截断、样本量）；
- **对得上**：`evidence.quote` 是最小充分片段，不是整段；锚点粒度匹配可核验性；区分 `direct`（直接支撑）与 `indirect`（推断）；
- **追得回**：断言→证据→论文→作者→年份→版本的链路完整，可回到原文；
- **读得懂**：字段、受控词表、序列化形态约定明确，JSON-LD/Trig 下游可直接解析。

## 5. 断言字段与受控词表

- 每条断言：`subject`/`predicate`/`object` + `condition`/`modality`（fact/claim/inference）；
- `predicate` 见 `templates/predicate_vocab.json`；数值带单位、主体与关系方向准确、不混淆主体；
- 复合句拆解示例（示意）："X 在 1300 K 的 D 为 2.1e-9 且与实验差 8%" → ① X `has_value` D=2.1e-9（条件 1300 K）② 计算值 `compares_to` 实验值（偏差 8%）。

## 6. 异常处理

| 情形 | 处置 |
| --- | --- |
| 加密 PDF | 记录无法解密，`status=refused` |
| 扫描件/无文字层 | `ocr_page.py` 回退；OCR 不确定项标 `undetermined` |
| 证据跨图表 | 记录图表位置，`evidence_type=indirect` + 说明 |
| 断言找不到支撑片段 | `evidence.quote` 留空 + 说明，不编证据 |
| 断言与证据冲突 | 记入 `uncertainty`，标注两处原文与矛盾点 |
| 字段缺失（年份/DOI） | `null` + 说明，不臆造 |

## 7. 预算与增量保存

预算：**64 次模型请求、900 秒、单次响应含推理 16384 tokens**。
- 检测/提取/骨架/校验/导出全走脚本；模型请求只花在：读题、拆断言、绑证据、记来源；
- 长文先交付"来源元数据 + 关键结论的断言"，再增量补细节断言；
- 不足时 `status=partial`，写明未覆盖的段落与未解析断言。

## 8. result.json 字段

```json
{
  "case_id": "<case.json 的 case_id>",
  "status": "success|partial|undetermined|refused",
  "status_reason": "状态原因",
  "source": {"paper_title": "...", "authors": [], "year": 2024, "doi": "...", "version": "..."},
  "assertions": [ {"subject": "...", "predicate": "np:measures", "object": "...",
                   "condition": "...", "modality": "fact",
                   "evidence": {"quote": "...", "anchor": "b001c0000", "page": 1, "evidence_type": "direct"}} ],
  "evidence": [],
  "uncertainty": [],
  "sources": ["实际读取的输入文件路径"],
  "change_log": [ {"step": "步骤名", "note": "做了什么/发现什么"} ],
  "<output_contract 中的每个字段名>": "<对应真实结果>"
}
```

**若 `case.json` 声明了 `output_contract`，其每个字段名都必须出现在 `result.json` 顶层**；缺少的字段如实标注"材料未提供，无法判定"。

## 9. 诚实原则

- 不编造：断言忠实原文，数值/变量/条件与原文一致；
- 不臆断：找不到支撑、关系方向存疑、来源缺失都如实标注；
- 不冒充：最小示例标"示例"，不冒充正式案例结果；
- 可复核：每条断言可按锚点回到原文逐条核对。

## 10. 最小调用示例（示例，非正式案例结果）

输入 `case.json`（示意）：
```json
{ "case_id": "example-np", "material": "/input/example.pdf", "output_contract": ["assertions", "source"] }
```
示例论文（示意）：
> "The self-diffusion coefficient of liquid Ag is 2.1×10⁻⁹ m²/s at 1300 K."

调用（示意）：
```bash
python3 "$SKILL_DIR/scripts/detect_pdf.py" --pdf /input/example.pdf --out /app/work/info.json
python3 "$SKILL_DIR/scripts/extract_layout.py" --pdf /input/example.pdf --out /app/work/blocks.json
python3 "$SKILL_DIR/scripts/structure.py" --blocks /app/work/blocks.json --out /app/work/structure.json
python3 "$SKILL_DIR/scripts/build_np_skeleton.py" --structure /app/work/structure.json --out /app/work/skeleton.json
# 模型生成 np.json（示例）
python3 "$SKILL_DIR/scripts/validate_nanopub.py" --np /app/output/np.json --skeleton /app/work/skeleton.json --vocab "$SKILL_DIR/templates/predicate_vocab.json" --out /app/work/verify.json
python3 "$SKILL_DIR/scripts/export_nanopub.py" --np /app/output/np.json --outdir /app/output
```
示意输出（标注为示例）：
> `np.json.assertions[0]` = `{subject: "液态 Ag 的自扩散系数", predicate: "np:has_value", object: "2.1×10⁻⁹ m²/s", condition: "1300 K", evidence: {quote: "2.1×10⁻⁹ m²/s at 1300 K", anchor: "b001c0000", page: 1, evidence_type: "direct"}}`

> 以上为示意示例，仅说明接口；正式案例由评测平台提供。

## 11. 关键方法说明

- **结构化提取复用**：`extract_layout.py`/`structure.py` 提供按阅读顺序、带锚点的原文；
- **来源元数据候选 + 锚点索引**：`build_np_skeleton.py` 提取标题/作者候选、年份/DOI 正则、逐块锚点映射与候选句；
- **受控词表 + 校验**：`predicate_vocab.json` 约束关系类型，`validate_nanopub.py` 检查三元组/词表/证据/来源/过宽；
- **标准序列化导出**：`export_nanopub.py` 生成 JSON-LD 与 Trig。

依赖与安装见 `README.md`。
