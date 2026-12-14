# blocks.json 结构说明（extract_layout.py 输出）

```json
{
  "pages": [
    {
      "page": 1,
      "width": 612.0,
      "height": 792.0,
      "columns": 2,
      "blocks": [
        {
          "id": "b001c0000",
          "page": 1,
          "col": 0,
          "x0": 72.0, "y0": 80.0, "x1": 260.0, "y1": 96.0,
          "kind": "unknown",
          "text": "block text",
          "header_footer": false
        }
      ]
    }
  ],
  "summary": { "pages": 1, "blocks": 1, "avg_columns": 2.0 }
}
```

- `id`：`b<页码><列><序号>`，稳定且可定位回原文；
- `col`：0 为最左栏；多栏按"逐栏自左向右、栏内自上而下"输出；
- `header_footer`：`true` 表示页眉/页脚（默认不进正文，但保留原文）；
- `kind`：由 `structure.py` 填充为 `heading/abstract/para/caption/table/formula/ref/other`。

> 本文件为通用说明，与 `extract_layout.py` / `structure.py` 的实现保持一致。
