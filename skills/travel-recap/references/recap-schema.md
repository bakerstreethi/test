# recap.json 字段

所有文字字段有建议长度上限；`build_recap.py` 会对超长发出警告。
素材一律用 `ingest_media.py` 产出的编号引用（p01 照片 / v01 视频），路径由 `media.json` 解析。
一个素材可写成字符串 `"p03"`，需要拍立得小字时写成对象 `{"id": "p03", "caption": "稻荷山 05:42"}`。

```jsonc
{
  "title": "京都慢行",              // ≤ 12 字
  "subtitle": "京都 · 奈良 · 大阪 四日",  // ≤ 20 字
  "dates": "2026.11.14 – 11.17",
  "travelers": "我和阿宁",
  "tagline": "把红叶留在口袋里",     // ≤ 16 字，封面钩子
  "dedication": "阿宁",             // 可选，封面显示"献给 ××"（手写体）
  "cover_media": "v01",            // 可选，照片或视频

  "music": {                        // 可选
    "file": "music.m4a",            // 相对本文件；用户自己的音乐
    "start": 0,                     // 从第几秒开始（选副歌）
    "bpm": 96,                      // analyze_music.py --write 自动写入；有它页面切换踩拍
    "title": ""
  },

  "stats": [{"value": "4", "label": "天"}],   // 2–4 项，只放有依据的数字；纯数字会做滚动计数
  "route": [{"name": "京都", "note": "Day 1–2"}],   // 3–7 个

  "days": [
    {
      "day": 1, "date": "11.14", "city": "京都",
      "title": "红叶初见",           // ≤ 10 字
      "summary": "……",              // ≤ 56 字，日记口吻
      "highlights": ["……"],         // ≤ 3 条，每条 ≤ 18 字
      "media": ["p01", {"id": "p02", "caption": "町屋 · 夜"}],  // 0–4 个：1 个全屏，2–4 个拍立得
      "dur": 4.2                    // 可选，覆盖该页时长（秒）
    }
  ],

  "highlights": [                   // 恰好 3 个
    {"title": "千本鸟居的清晨", "story": "……", "day": 2, "media": ["p03"]}   // title ≤12，story ≤50
  ],

  "meaning": {
    "headline": "……",              // ≤ 22 字
    "body": "……",                  // ≤ 90 字
    "media": ["p04", "p06", "p08"] // 可选，最多 3 张，顶部小条
  },
  "praise": ["……"],                 // 2–4 条，每条 ≤ 28 字

  "closing": {"line": "下一站，等你", "signature": "— 2026 · 秋"},   // 结尾背景自动用回忆墙

  "caption": {
    "xiaohongshu": {"title": "", "body": "", "tags": ["#京都旅行"]},
    "instagram": {"body": "", "tags": ["#kyoto"]}
  }
}
```

主题在命令行 `--theme` 指定（也可写 `"theme": "ink"`）：`dusk` 黄昏暖调 · `ink` 深色电影感 · `fresh` 清爽浅色 · `hoo` 品牌紫+荧光黄绿。
