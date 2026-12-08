# recap.json 字段

所有文字字段都有建议长度上限；`build_recap.py` 会对超长发出警告。

```jsonc
{
  "title": "京都慢行",            // ≤ 12 字，封面大标题
  "subtitle": "京都 · 奈良 · 大阪 四日",  // ≤ 20 字
  "dates": "2026.11.14 – 11.17",
  "travelers": "我和阿宁",        // 可省略
  "tagline": "把红叶留在口袋里",   // ≤ 16 字，封面钩子
  "cover_photo": null,            // 图片路径，可省略

  "stats": [                      // 2–4 项，只放行程单里确有依据的数字
    {"value": "4", "label": "天"},
    {"value": "3", "label": "座城市"}
  ],

  "route": [                      // 途经地点，按顺序，3–7 个
    {"name": "京都", "note": "Day 1–2"}
  ],

  "days": [                       // 每天一项，最多 7 天（再多请合并）
    {
      "day": 1, "date": "11.14", "city": "京都",
      "title": "红叶初见",          // ≤ 10 字
      "summary": "……",             // ≤ 56 字，日记口吻
      "highlights": ["伏见稻荷日出前登顶", "……"],  // ≤ 3 条，每条 ≤ 18 字
      "photo": null
    }
  ],

  "highlights": [                 // 恰好 3 个高光瞬间
    {"title": "清晨的千本鸟居", "story": "……", "day": 1, "photo": null}
  ],                              // title ≤ 12 字，story ≤ 50 字

  "meaning": {
    "headline": "这是我们第一次不赶路",   // ≤ 22 字
    "body": "……"                         // ≤ 90 字
  },
  "praise": ["……", "……"],         // 2–4 条，每条 ≤ 28 字，称道之处

  "closing": {"line": "下一站，等你", "signature": "— 2026 秋"},

  "caption": {
    "xiaohongshu": {"title": "", "body": "", "tags": ["#京都", "#旅行回顾"]},
    "instagram":   {"body": "", "tags": ["#kyoto"]}
  }
}
```

图片路径相对于 `recap.json` 所在目录；构建时会内联为 data URI，因此 `index.html` 可单独分享。
