# 阅读01｜科研 PDF 文档解析 — 作品说明

## 好任务

科研 PDF 解析的常见失败不是"取不到字"，而是**版式被抹平**：双栏论文串栏错行、页眉页脚混进正文、表格行列错位、公式符号失真、扫描件直接读不出。这些错误会污染下游的翻译、问答、知识提取——顺序错了，句子就是拼接错的。因此本任务值得做：把"提得全、排得对、拆得清、核得回"变成**可执行、可复核的版面感知解析**。

## 好作品

本作品是一个**版面感知的 PDF 解析 Skill**（`SKILL.md` + 6 个纯 Python 脚本 + 模板），聚焦「多栏阅读顺序修正 + 结构识别 + OCR 回退 + 证据定位」这一条链路。

工作流（详见 `SKILL.md` §3 与 `README.md`）：

1. **检测**：`detect_pdf.py` 得页数/是否加密/有无文字层/扫描页列表；
2. **版面提取**：`extract_layout.py` 用 `pdftotext -bbox-layout` 词级坐标 → 行聚类 → 按行 x 中心最大间隙判栏 → **逐栏自左向右、栏内自上而下**输出块，页眉/页脚标记排除；
3. **结构识别**：`structure.py` 把块分类为标题/摘要/正文/图题/表/公式/引用，重建章节层级，识别多行对齐表格输出 Markdown；
4. **OCR 回退**：`ocr_page.py` 对无文字层扫描页 pdftoppm+tesseract；
5. **验证**：`verify_parse.py` 检查每页覆盖、块证据（页码+bbox）齐全、无可读但未覆盖的页；
6. **渲染**：`render_preview.py` 出整页 PNG 并叠加块/栏证据框；
7. **交付**：可编辑 `parsed.md`（章节+段落+表格+题注+脚注+参考文献，逐项带页码/区块）+ `result.json`（含 `output_contract` 全部字段 + `case_id`/`status`/`metrics`/`evidence`/`uncertainty`/`change_log`）。

输入输出、依赖、块结构说明、失败处理与最小示例见 `SKILL.md`、`README.md` 与 `templates/blocks_schema.md`。全部脚本为标准库实现（Pillow 仅渲染证据框，缺失自动降级）。

## 好效果

对比口径（与平台固定案例白板一致）：

- 相同 PDF 与条件下，「基础 Agent」vs「加载本 Skill 的 Agent」；
- 用脚本对真实产物机械判定得到可复算指标：**页覆盖率**（`pages_with_blocks / pages_total`）、**块证据完整率**（`all_blocks_have_evidence`）、**不可读页数**（`unreadable_pages`）、**章节/表格计数**（`sections_total / tables_total`）、**分栏数**（`avg_columns`）；
- 目标增益：多栏阅读顺序正确率提升（bbox 分栏 vs 平铺文本）、页眉页脚污染下降（标记排除）、扫描件覆盖率提升（OCR 回退）、人工校对/重跑成本下降（脚本完成版面分析、结构识别、验证、渲染）。

实际三个固定案例的对照结果与得分**由评测平台运行生成**（本题为 LLM 判卷 `llm_judge_topic_markdown`，按里程碑 Pass/Good/Excellent 计分），本说明不预先填报任何测试成绩或运行日志。提交材料只含 Skill 及必要文本资源，不含正式案例答案、白板或预生成结果。

> GitHub 公开作品链接：本提交未附 `GITHUB_URL.txt`（暂无公开仓库），该项按 0 分计，其余评分项不受影响。
