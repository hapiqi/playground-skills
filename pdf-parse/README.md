# Research PDF Parsing — 使用与方法说明

用「检测 → 版面提取 → 结构识别 → OCR 回退 → 验证 → 渲染」链路，把科研 PDF 解析成有序、可溯源的结构化结果（块/章节/表格）。

## 1. 依赖与安装

| 依赖 | 用途 | 缺失时行为 |
| --- | --- | --- |
| Python 3.8+ | 所有脚本 | 必需 |
| `pdftotext`/`pdfinfo`（poppler） | 文字层 + bbox 布局 | 无则 `status=refused` |
| `pdftoppm` + `tesseract` | 扫描页 OCR | 无则扫描页 `partial`，不编造 |
| Pillow（PIL） | 渲染证据框 | 无则只出整页 PNG，不画框 |
| `gs` | PNG 回退 | 无则只缺 PNG |

脚本均为纯 Python 标准库（Pillow 仅渲染证据框时用到，缺失自动降级）。运行时刻把 `$SKILL_DIR` 设为 SKILL.md 所在目录。

## 2. 调用步骤

见 `SKILL.md` §3。命令摘要：

```bash
python3 "$SKILL_DIR/scripts/detect_pdf.py" --pdf <PDF> --out /app/work/info.json
python3 "$SKILL_DIR/scripts/extract_layout.py" --pdf <PDF> --out /app/work/blocks.json
python3 "$SKILL_DIR/scripts/structure.py" --blocks /app/work/blocks.json --out /app/work/structure.json
python3 "$SKILL_DIR/scripts/parse_tables.py" --pdf <PDF> --out /app/work/tables.json
# 有扫描页时：
python3 "$SKILL_DIR/scripts/ocr_page.py" --pdf <PDF> --pages "<页号>" --outdir /app/work/ocr --lang eng
python3 "$SKILL_DIR/scripts/verify_parse.py" --info /app/work/info.json --blocks /app/work/blocks.json --out /app/work/verify.json
python3 "$SKILL_DIR/scripts/render_preview.py" --pdf <PDF> --outdir /app/output --pages "1,2" --blocks /app/work/blocks.json
```

## 3. 输入输出

- 输入：`/input/case.json`（含 `case_id`、PDF 路径、`output_contract`）、`/input/task.md`、真实材料 PDF。
- 输出：`/app/output/` 下 `result.json`（含 `output_contract` 全部字段 + `case_id`/`status`/`metrics`/`evidence`/`uncertainty`/`change_log`）、`blocks.json`、`structure.json`、`parsed.md`、`ocr/`、`preview-*.png`。

## 4. 关键方法与口径

- **词级 bbox 布局**：`pdftotext -bbox-layout` 取词坐标，行按 y 聚类，栏按行 x 中心最大间隙判定；
- **多栏阅读顺序**：逐栏自左向右、栏内自上而下，页眉/页脚按上下边距 + 跨页重复标记排除；
- **结构分类**：标题（编号正则）/摘要/图题/表/公式/引用/正文的规则分类，编号标题重建层级；
- **表格网格重建**：`extract_layout.py` 用词级坐标按 y 分行、x 分列重建 Markdown，列对齐校验剔除方程误判；`parse_tables.py` 用 `pdftotext -layout` 列对齐输出作单栏补充；
- **OCR 回退 + 证据**：扫描页 pdftoppm+tesseract，所有块带页码+bbox。

## 5. 适用场景与限制

- 适用：可抽取文字层或可 OCR 的科研论文 PDF；双栏/多栏/单栏版式；含表格/公式/引用/脚注的论文。
- 限制：合并单元格/多层表头的表格拆列可能不准；窄「单位」列可能被 pdftotext 词分割合并进相邻列（标 confidence）；图片型表格与栅格化公式不转写只标注；加密 PDF 无法解析；OCR 质量受分辨率与字体影响。

## 6. 失败处理与自查

- 失败：脚本返回非零码并打印原因；加密/无文字层/缺工具逐项记录，不臆造。
- 自查：`verify.json` 的 `checks`（pages_with_blocks / unreadable_pages / all_blocks_have_evidence）；`structure.json.summary` 的 headings/tables/sections 计数；渲染缺失项见 `render_preview.py` 输出。
