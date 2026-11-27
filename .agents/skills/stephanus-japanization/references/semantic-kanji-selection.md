# 语义选字与稀有姓氏（路线 A）

将外语名的词源、词根或派生画面转译为自然、有辨识度的日本汉字姓名。

## 检索步骤

1. **查清源名底料**：用 `stephanus_search_names`、`stephanus_lookup_words` 与 `stephanus_get_entry` 核实外语名原义、构词词根与历史变体（覆盖 `kaikki / medieval-names / verba / onomaverse`）。
2. **反查日语意象词与汉字**：
   - 用英文核心概念词查日语词汇：`stephanus_lookup_words(query="<concept>", language="ja", mode="meaning")`；
   - 查单字汉字及其音训读与名乘：`stephanus_lookup_words(query="<concept>", source="kanjidic2", mode="meaning")`，挑中后调 `get_entry` 读取 `pronunciations` 与 `nanori`（名乘读法常能给出比普通训读更雅致的人名读音）。
3. **筛出少见而雅致的真实姓氏**：
   - 用意象关键词或首字查 `stephanus_search_names(..., language="ja", category="surname")`；
   - 查看 `japanese-personal-name-dataset` 返回的 `population_estimate`：优先挑**真实存在、读音清晰、但人口偏少**（避开十万级以上的超高频大街姓如佐藤、铃木、高桥、田中）的雅致姓氏，如地理风景姓、古地名姓或和语训读姓。
4. **合成与节奏检验**：
   - 避免姓和名堆砌同偏旁或重复声母，优先 2+2 或 2+1、3+1 的自然音拍节奏（如 3–4 拍姓＋2–3 拍名）；
   - 定好平假名读音后，用 `stephanus_transliterate_name(kana, scheme="hepburn")` 输出标准罗马音。
