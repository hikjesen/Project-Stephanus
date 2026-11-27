# 希腊语族构名（古希腊 `grc` / 现代希腊 `el`）

用于将日语人名转译为古希腊古典名或现代希腊姓名。本地词库已收录完整的 `grc` 与 `el` 词目、词源、人名及拉丁转写读音。

## 书写与名姓规范

- **统一书写格式**：候选表中一律**拉丁转写在前，括号附希腊原文拼写**，如 `Kallisto (Καλλιστώ)`、`Nikos Petridis (Νίκος Πετρίδης)`。
- **古希腊路线（`grc`）**：遵循古典习惯，**保持单名本色，不刻意硬配按古希腊词根造的假现代姓或现代希腊姓**；需要区分或增强风味时，可按需附古典父名属格（如 `Lykaiou` “吕开俄斯之女/子”）或城邦／地域出身称谓（如 `Milesios`、`Epheseia`），并标明其为古典称谓。
- **现代希腊路线（`el`）**：采用标准「名＋现代希腊姓」，姓氏参照真实现代希腊构形（如 `-opoulos / -akis / -idis / -iadis / -ou / -os` 及其阴性属格形式 `-ou / -i / -a`）。

## 词库检索与构名手法

1. **按英文意象反查希腊词根**：
   - 古希腊：`stephanus_lookup_words(query="<concept>", language="grc", mode="meaning")`（如 `light → φάος / λευκός`，`shadow → σκιά`）；
   - 现代希腊：`stephanus_lookup_words(query="<concept>", language="el", mode="meaning")`；
   - 拉丁字母反查希腊词：`stephanus_search_names(query="Kallisto")` 或 `stephanus_lookup_words(query="phos", language="grc", mode="reading")`。
2. **古希腊双词根复合名**：
   - 古希腊传统人名大量由两个词根拼合而成（如 `Philo-` 爱、`Theo-` 神、`Kalli-` 美、`Leuko-` 白/明、`Niko-` 胜、`Chryso-` 金 + `-kles / -doros / -philos / -nike / -thea / -phoros / -medes` 等），女性常见 `-o (-ώ)`、`-is (-ίς)`、`-e (-η)`、`-ia (-ία)`、`-anthe (-άνθη)` 收尾。
   - 先用本地词库核实前后词根的真实古希腊词形与词义，再参照历史实录人名调整连接元音（多用 `-o-`）与词尾。
3. **本语族直接音形适配**：
   - 从日语原读音直接贴合希腊音系与拼写（如开音节清脆收尾、`-o / -a / -is / -os` 对应日语尾音），无需绕道 16 世纪葡萄牙传教士拼写。
