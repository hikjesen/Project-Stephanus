# 英语与古英语构名指南（`en`）

补齐本地 17 语种底座中的英语目标语构形规范。本地 `kaikki` 已收录逾 86.8 万条英语词目与 20.2 万条英语专名，另可结合 `medieval-names` 中的大量古英语（`Old English`）、中古英语（`Middle English`）与安格鲁-诺曼历史人名实录。

## 一、词库检索入口

- **按意象查英语词汇与古雅词**：`stephanus_lookup_words(query="<concept>", language="en", mode="meaning")`（留意带 `archaic / poetic / dialect` 标签或古英语词源的词，避开过于生硬的现代普通名词直拼）。
- **查真实英语名与历史异写**：`stephanus_search_names(query="<stem>", language="en")` 或不锁语种查 `medieval-names`（筛选 `ORIGIN` 为 `Old English / Middle English / Anglo-Norman` 的实录）。
- **查同源与变体**：拿到条目 ID 后调 `stephanus_find_related_names` 找少见拼写、方言变体或苏格兰低地形式。

## 二、四个高辨识度的英语命名层

英语姓名由多个历史层次叠成，挑对层次就能既保意象又有真实感：

1. **古英语双词根名（Anglo-Saxon Dithematic）**
   - 古英语盛行「词素＋词素」复合人名，如 `Ælf- / Alf-`（精灵）、`Æthel- / Ethel-`（高贵）、`Ead- / Ed-`（丰饶）、`Leof-`（挚爱）、`Sun- / Wyn-`（喜悦）、`Wulf-`（狼）配 `-ric / -red / -win / -gifu / -flæd / -thryth / -hild / -mund`（如 `Eadwine`、`Aelfgifu`、`Leofwynn`、`Aldous`、`Rowan`）。
   - 现代创作可直接使用其保留下来的现代拼写（如 `Aelwen / Elwin / Osric / Mildred / Aldwin`），或在古英语词根上做轻微现代拼写平滑。
2. **中世纪与安格鲁-诺曼雅致真名**
   - 借助 `medieval-names` 挖掘历史实录但现代少见的变体（如 `Aveline`、`Clarice`、`Iseult`、`Wymond`、`Gervase`、`Maud`、`Amice`），适合古典奇幻或欧洲历史风。
3. **自然地景与古方言姓氏（Topographic & Habitational Surnames）**
   - 英语姓氏极擅长承载自然意象：通过古英语／中古英语地貌词尾组合出极有真实感的姓氏，如 `-ley / -leigh`（林间空地）、`-wood / -hurst / -shaw`（林地）、`-brook / -bourne / -ford / -well`（溪水泉渡）、`-moor / -heath / -fen`（荒原泽地）、`-cliff / -stone / -crag / -ridge`（崖石山脊）、`-stead / -wick / -ton / -by`（居所村落）、`-royd / -thwaite`（北部方言林间垦地）。
   - 选姓时先用 `stephanus_search_names(..., language="en", category="surname")` 或不限类别核验是否已有真实少见姓氏（如 `Ashworth`、`Fairfax`、`Hawthorne`、`Redshaw`、`Blackwell`、`Alderley`），再按需参照真实结构微调。
4. **凯尔特／苏格兰低地渗入层与文学植物名**
   - 英语圈大量吸收了康沃尔、苏格兰低地与威尔士地名/自然名（如 `Rowan` 花楸、`Briar` 蔷薇、`Linden` 椴树、`Sorrel` 酸模、`Kestrel` 红隼、`Morwenna`、`Caledon`），极适合保意象且听感清雅的角色名。

## 三、选材与避坑要点

- **避免直接拿两个现代高频普通名词硬拼**：像 `Moonlight`、`Starblade` 一类偏网游外号；把意象落到古英语词根或地貌姓尾（如“月＋林间空地”落成 `Selwood / Lunesdale / Monleigh` 风格）会立刻自然得多。
- **声形托意技巧**：保留源名读音骨架时，优先落到英格兰/苏格兰真实稀有姓或中世纪名形上（如靠辅音轮廓落到 `Mervyn / Alaric / Lysander / Corwin / Verity`），兼顾读音呼应与语义气质。
