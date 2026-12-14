# 术语表模板（glossary）

术语表是强制中间产物，采用 JSON 数组，每个条目至少包含以下字段：

```json
[
  {
    "id": "T1",
    "source": "源语术语（照抄原文）",
    "translation": "锁定译名",
    "note": "学科领域 / 一词多义适用条件 / 缩写全称说明（可选）",
    "first_occurrence": "P2-3"
  }
]
```

约定：

- `id` 全篇唯一，翻译段落用 `terms_used` 引用，保证“术语表被真正执行”而非只写在提示里。
- 缩写：首次出现写“全称（缩写）”，此后统一用缩写；词条 `note` 记录全称。
- 一词多义：拆成多条，`note` 写明各自适用上下文。
- 无法确定译法的术语：`translation` 留空字符串，`note` 标“待人工确认”，并在译文段中 `uncertain=true`。

示例（示意，非正式案例）：

```json
[
  {"id": "T1", "source": "spurious correlation", "translation": "伪相关", "note": "统计/因果推断", "first_occurrence": "P1-2"},
  {"id": "T2", "source": "confounder", "translation": "混杂因素", "note": "流行病学", "first_occurrence": "P3-1"}
]
```
