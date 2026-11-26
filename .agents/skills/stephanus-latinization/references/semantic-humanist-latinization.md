# C. 人文主义语义改名

借鉴欧洲人文主义学者按本名含义改用拉丁／希腊名形的传统（如 `Kremer → Mercator`“商人”、`Bauer → Agricola`“农夫”），舍弃日语原音外壳，围绕词义、同音借义或人物典故重构姓名。

## 参考实例

- Gerard Kremer → Gerardus Mercator（[U.S. Department of State 传记](https://art.state.gov/personnel/gerard_mercator/)）
- Georg Bauer → Georgius Agricola（[Deutsche Biographie](https://www.deutsche-biographie.de/gnd118501062.html)）
- Nicolson（1974）第 550 页关于整体或局部意译改名的归纳（本地 `data/references/latinization-personal-names.pdf`）。

## 操作要点

1. **先取整体词义，再看拆字或借音**：优先用 `lookup_words` 查姓名中的完整日语词（如「早苗」直取“幼苗”，不必硬拆“早＋苗”）；整词无义或需拓宽路线时，再拆查单字（`kanjidic2`）、用假名查同音异字借义（如 `さなえ → 佐名恵 → 恵 → Gratia`），或结合人物关键典故。
2. **概念转拉丁词与姓名化**：
   - 用英语概念桥接拉丁词库：`lookup_words(query="sincere", language="la", mode="meaning")`，挑准词根后再用 `search_names` 找同源人名（接方法 D）。
   - 若直接把拉丁名词、形容词或分词用作人文主义笔名／姓氏（如 `Anicetus Fictor`、`Verissimus Castellanus`），注意词性、性数一致及在人名位置上的可读性。
3. **姓氏独立构思**：姓氏可取原姓的核心意象（如「古明地」取“明亮山地”类推 `Claramontia`）、借用语义呼应的真实欧洲姓氏，或与方法 A/B 混搭（如姓留音、名取义）；不要把所有日语姓氏都套成 `de + 地点` 短语。

形成链简记为：`原词义／同音借义／人物典故 → 核心概念 → 拉丁词汇或姓名材料 → 完整基础姓名`。
