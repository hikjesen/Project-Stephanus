---
name: stephanus-multilingual
description: "第四阶段全语种保意象互译回退 Skill。优先层（stephanus-latinization 与 stephanus-japanization）始终优先触发；仅在非日语↔非日语、日语→五大欧语族以外的本地词典语种（如英语或后续新装语种）、混血/架空/不明源语，或前两个 Skill 产不出理想方向需要切换通用意象重构时调用本 Skill。严格锁定本地已装离线词典语种，先聊意象倾向，再按多路线产出完整姓名。纯查词、通用翻译与项目维护不走本流程。"
metadata:
  version: "1.0.0"
---

# Stephanus 全语种保意象互译（通用回退入口）

面向创作者的跨语种人名互译回退通道，采用「**源名解构 → 意象中枢 → 目标语构形插件**」三段管线，在不依赖点对点双语套路的前提下守住原名意象与目标语真实命名质感。

## 路由优先级与离线词典锁（必须先检）

1. **前两个 Skill 永远优先**：
   - `日语 → 拉丁／罗曼、希腊、日耳曼、凯尔特、世界语`：优先走 [stephanus-latinization](../stephanus-latinization/SKILL.md)；
   - `任意外语 → 日语`：优先走 [stephanus-japanization](../stephanus-japanization/SKILL.md)；
   - 仅当超出上述语种对（如 `非日语 ↔ 非日语`、`日语 → 英语` 或未来新装语种）、源名为混血／架空／不明语种，或前两个 Skill 产不出理想方案需回退重做时，才进入本流程。
2. **严格锁定本地已装离线词典**：
   - 开始创作前调用 `stephanus_list_sources` 查看 `lexicon_languages`（当前 17 种主力语种：`ja / la / fr / it / es / pt / en / grc / el / de / non / sv / is / ga / cy / gd / eo`，随后续 `append-kaikki` 增量自动扩展）。
   - 若指定的目标语（或明确的自然语言源语）不在 `lexicon_languages` 中：**不要硬编或联网硬撑，直接告知用户该语种尚未安装本地离线词典**，并给出扩库命令 `uv run stephanus append-kaikki --languages <code>`（名单外语种可用 `<code>:<LanguageName>`，如 `sa:Sanskrit`），请用户扩库后再试。混血／架空源名不受源语词典锁限制，但目标语仍须在 `lexicon_languages` 内。

## 工具接入

优先调用 `stephanus_*` 七个只读 MCP 工具（用法见 [工具指南](../stephanus-latinization/references/tool-usage.md)）；未挂载 MCP 时回退到 CLI（`uv run stephanus ...`）。本地词库未命中具体词时换用同族概念词或意象簇词，不要在 MCP 与 CLI 间重复查同一个空词。

## 标准流程

1. **源名四维解构**
   参照 [源名解构与意象簇指南](references/imagery-hub-and-deconstruction.md)，拆开名与姓，分别查清：
   - **词源与字面核**（`search_names` / `lookup_words` / `get_entry` / `analyze_latin`，追溯化石化名字的历史原义）；
   - **声形轮廓**（音节数、重音/音拍节奏、辅音骨架、尾音与转写读音）；
   - **意象与气质坐标**（显性画面、隐性冷暖/时代气质、同音联想或人物典故）；
   - **结构约束**（单名还是名＋姓、是否保留原姓/局部音节、性别或中性气质）。

2. **先聊倾向，再展开意象簇**
   先做少量查证摸清底料，向用户提供**至少 3 个互不重复的意象方向**（源自原名词源、派生联想、文化典故或质感画面；仅换目标语或换同义比喻不算新方向）。若目标语尚未确定，一并在 `lexicon_languages` 内确认目标语或由 AI 按气质匹配。
   等用户拍板后（用户已明确方向或交由 AI 自选时直接推进），将选定方向展开为**三层意象簇**（核心本象词 ＋ 质感修饰词 ＋ 关联场域词），再用「先 `lookup_words(mode="meaning")` 找目标语意象词根 → 再 `search_names` / `find_related_names` 找派生真名、历史异写或同源名」的两步跳板法检索。

3. **多路线分配（至少 4 个完整候选）**
   默认给出**至少 4 个完整候选**（以目标语自然名姓习惯为准；古希腊路线依古典传统保持单名或附父名／城邦称谓；避免全组共用同一个自造姓氏）：
   - **回应项（≥1）**：正面落地用户选定的意象方向；
   - **独立起点项（≥2）**：从用户所选意象之外的原名材料出发（另一层词源、原名读音、不同意象侧面等）；
   - **三轨均衡覆盖**（允许某一条同时担当回应项或独立起点项）：
     - **A. 词源核义生僻真名**：在目标语中挑词源直接指向该意象（或意象簇）的真实少见姓名或历史异写；
     - **B. 意象簇词根重构**：用目标语已查实的意象词根，按该语族地道构名文法拼造（如双词根复合、派生后缀、名乘选字、地景氏族姓等）；
     - **C. 声形托意**：保留源名读音轮廓，但在目标语中优先落到意象贴合或气质不违和的真实姓名／宛字／词根上；
   - **历史同源变体不做限制**：通过 `find_related_names` 或词源查出的历史同源名／文化等价名，**即使比较通俗也可以直接列入候选**，只需在依据中如实标明「历史同源／文化等价」即可；
   - **可选修饰与象征单名**：对基础名做进一步音节、词尾或选字修饰时，写作「完整基础姓名 → 完整修饰姓名」，**合算 1 个候选**；全组主候选之外可按需附带 **0 或 1 个有明确象征含义的无姓氏单人名**（不顶替主候选名额）。

4. **目标语书写与读音规范**
   - **日语目标**：统一附带 **汉字写法 ＋ 平假名读音 ＋ `stephanus_transliterate_name(kana, scheme="hepburn")` 核验后的 Hepburn 罗马音**，按 `姓 名` 顺序排列；
   - **非拉丁文字目标**（如希腊语 `grc / el` 及后续新装的斯拉夫/闪米特等语种）：统一写作 **拉丁转写在前＋括号附原文**（如 `Phoibe (Φοίβη)`）；
   - **拼读不直观的拉丁字母语种**（如爱尔兰、威尔士、苏格兰盖尔、古诺尔斯、冰岛语）：在表格或形成链中顺手附一句简短读音提示。

5. **按需查阅参考卡**（复用既有参考卡，每次只加载本次源语与目标语用到的部分）：

| 环节／目标语族 | 适用场景 | 参考 |
|---|---|---|
| 源名解构与意象簇检索 | 四维拆解、三层意象簇、两步跳板检索法与同源处理 | [源名解构与意象簇指南](references/imagery-hub-and-deconstruction.md) |
| 英语／古英语（`en`） | 英语传统名姓、古英语双词根、地貌姓与凯尔特/诺曼层选材 | [英语构名指南](references/english-onomastics.md) |
| 日语（`ja`） | 语义选字与稀有姓、近音切拍归化、古风宛字借字 | [语义选字](../stephanus-japanization/references/semantic-kanji-selection.md) / [近音归化](../stephanus-japanization/references/phonetic-adaptation.md) / [古风宛字](../stephanus-japanization/references/ateji-and-classical-forms.md) |
| 拉丁／罗曼（`la/fr/it/es/pt`） | 人文主义语义改名、欧洲既有姓名检索、拉丁化形态与适配修饰 | [语义改名](../stephanus-latinization/references/semantic-humanist-latinization.md) / [欧洲姓名](../stephanus-latinization/references/romance-onomastics.md) / [人名拉丁化](../stephanus-latinization/references/personal-name-latinization.md) / [目标语言适配](../stephanus-latinization/references/target-language-name-adaptation.md) |
| 希腊语族（`grc / el`） | 古希腊双词根与古典称谓、现代希腊名姓与转写 | [希腊语构名](../stephanus-latinization/references/greek-onomastics.md) |
| 日耳曼与凯尔特（`de/non/sv/is`、`ga/cy/gd`） | 德／北欧双词根与父姓、爱尔兰／威尔士／苏格兰盖尔名姓 | [日耳曼与凯尔特构名](../stephanus-latinization/references/germanic-celtic-onomastics.md) |
| 世界语（`eo`） | 纯正世界语构词后缀与欧化自然名形 | [世界语构名](../stephanus-latinization/references/esperanto-naming.md) |

## 交付与案例留存

- **表达干净利落**：先给完整候选表（标明构造起点与轨道、基础姓名及名姓顺序、可选修饰名、目标语言／风格、核心依据），再给每条简短形成链与关键条目 ID。如实区分历史同源名、真实名姓与本次创作，不写防御性免责套话。
- **案例归档**：正式产出候选后，按 [案例模板](assets/case-template.md) 写入 `data/examples/<源名小写连字符>-to-<目标语代码>-YYYYMMDD-HHmmss.md`（`Asia/Shanghai` 时区），并给出文件链接。未选用的单人名段落直接删掉；同一轮后续修改追加到原文件。
