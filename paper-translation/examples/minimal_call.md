# 最小调用示例（示意，非正式案例）

> 本文件全部内容为**接口示意**，用于说明输入、调用方式和输出结构；
> 不包含任何正式案例的答案、测试成绩或运行日志。正式案例由平台提供。

## 1. 输入

`/input/case.json`（示意）：

```json
{
  "case_id": "demo",
  "material": "demo.pdf",
  "range": "abstract+introduction",
  "output_contract": ["result", "evidence", "status"]
}
```

## 2. 调用步骤（Agent 视角）

```bash
# 0. 读题面
#    cat /input/task.md

# 1. 抽取 PDF 文本
python3 scripts/translate_workflow.py extract --pdf demo.pdf --out /app/work/source.txt

# 2. 段落清单
python3 scripts/translate_workflow.py segment --text /app/work/source.txt --out /app/work/segments.json

# 3. 建立并锁定术语表（Agent 依据原文抽取，写入 glossary.json）

# 4. 逐段翻译（Agent 依据 segments.json 与 glossary.json 完成，写入 translation.json）

# 5. 自检
python3 scripts/translate_workflow.py verify \
  --translation /app/work/translation.json \
  --glossary /app/work/glossary.json \
  --out /app/work/verification.json

# 6. 组装结果
python3 scripts/translate_workflow.py assemble \
  --case-id demo \
  --translation /app/work/translation.json \
  --glossary /app/work/glossary.json \
  --verification /app/work/verification.json \
  --status success \
  --summary "..." \
  --out /app/output/result.json
```

## 3. 输出结构（示意）

`/app/output/result.json`：

```json
{
  "case_id": "demo",
  "status": "success",
  "summary": "示意：完成摘要与引言的双语对照翻译",
  "translation": {
    "format": "paragraph_aligned_bilingual",
    "segments": [
      {
        "id": "P1-1",
        "source_page": 1,
        "source_text": "Original sentence (demo).",
        "translation": "示意译文（示例，非正式答案）",
        "terms_used": [],
        "uncertain": false,
        "note": ""
      }
    ]
  },
  "glossary": [],
  "verification": {"segment_count": 1},
  "uncertainty": [],
  "change_records": []
}
```
