# 工具与运行指南

七个只读 MCP 工具与本地 CLI 共用同一套查询内核。

## 调用优先级

1. **优先用宿主已挂载的 MCP 工具**（功能名见下表，前缀依客户端而定）。
2. **MCP 不可用时回退到 CLI**（在项目根目录执行）：

```powershell
uv run stephanus names '古明地' --source jmnedict --limit 5
```

若查询返回空列表，说明该词在库内无直接记录，直接换近义概念、查词根或进入创作，不必换接口重查同一词。

## 七个工具与 CLI 对照

| MCP 工具 | CLI 命令 | 用途与常用参数 |
|---|---|---|
| `stephanus_list_sources(include_resources=false)` | `sources [--include-resources]` | 查看已接入的数据源与覆盖语种 |
| `stephanus_search_names(query, language, category, source, mode, limit, offset)` | `names QUERY [--language ...] [--category given\|surname] [--source ...] [--mode ...]` | 查人名写法、假名读音或释义 |
| `stephanus_lookup_words(query, language, source, mode, limit, offset)` | `words QUERY [--language ...] [--source ...] [--mode ...]` | 查日语词义、汉字字义、拉丁词典及英拉反查 |
| `stephanus_find_related_names(identifier, relation, limit, offset)` | `related ID [--relation ...]` | 查某人名条目的历史异写、相似名、文化对应与各语种写法 |
| `stephanus_get_entry(identifier)` | `entry ID` | 读取单条记录的完整义项、词源、词形、历史年代与出处 |
| `stephanus_transliterate_name(text, scheme)` | `transliterate KANA [--scheme hepburn\|kunrei\|hiragana\|katakana]` | 假名与现代罗马字互转（汉字需先用 `search_names` 查准假名） |
| `stephanus_analyze_latin(text, limit)` | `analyze WORD [--limit ...]` | 用 Whitaker 分析拉丁语屈折词形，还原词目与词性变格 |

## 实用查询窍门

- **检索键已自动忽略拉丁长短音、希腊重音、世界语戴帽及北欧扩展字母**：查 `virtus`、`chloe`、`ferreol`、`Thor`（命中 `Þór`）、`Odin`（命中 `Óðinn`）、`Soren`（命中 `Søren`）、`cielo`（命中 `ĉielo`）均可直接命中；日语假名自动折算平片假名并保留清浊音区分。
- **17 语种离线词典均支持按英文概念反查**：用 `lookup_words(query="<concept>", language="la|fr|it|es|pt|en|grc|el|de|non|sv|is|ga|cy|gd|eo|ja", mode="meaning")`（查拉丁语还可加 `source="verba"` 看 Smith & Hall 的 `latin_equivalents`）；反查汉字与名乘用 `source="kanjidic2", mode="meaning"`。
- **希腊语可用拉丁字母直查**：`grc / el` 的拉丁转写已写入读音表，搜 `Kallisto / Alexandros / phos` 可直接命中希腊原文词条。
- **先看列表摘要，挑中再拉详情**：列表 `description` 截断为 240 字，只有准备实际采用的少数条目才调 `get_entry` 看 `extra.knowledge`（含 `senses`、`etymology`、`forms`、`related_words`、`attestations`、`nanori`）。
- **别漏掉 `language="und"` 的欧洲名字**：Medieval 与 Onomaverse 的规范名常标为 `und`（未定文献语种），查欧洲人名起点时不要一开始就把 `language` 死锁在单一语种，先查名字再看详情里的 `ORIGIN / AREA / CASE` 或 `find_related_names` 的各语种变体。
- **注意格形式与规范名区别**：Medieval 记录里标 `CASE=gen/dat/abl` 的是文献斜格，做人名主格成品前需核对主格形式；Onomaverse 主要存写法与跨语种对应关系，不含完整词源正文，查词义配合 `kaikki`、`medieval-names`、`verba` 使用。
