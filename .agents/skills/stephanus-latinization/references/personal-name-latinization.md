# B. 人名形态拉丁化

保留原名部分音节或词干轮廓，参照历史上外来人名进入拉丁语的构词惯例，生成拉丁语式名与姓。可单独使用，也可接在方法 A 的历史中间形之后。

## 参考材料

- Dan H. Nicolson，*Orthography of Names and Epithets: Latinization of Personal Names*，*Taxon* 23(4)（1974），549–561 页（本地 `data/references/latinization-personal-names.pdf`）。重点参考第 550、552 页的人名词干提取与后缀惯例（注意区分人类姓名与植物种加词，不照搬植物学专用后缀）。
- 英国国家档案馆 [How to decline personal names](https://www.nationalarchives.gov.uk/latin/reference/how-to-decline-personal-names/)（查拉丁人名主格与斜格形式）。

## 操作要点

1. **先查有无现成拉丁名形**：用 `search_names` 查罗马字或音近词干，若本地 Medieval、`kaikki` 或 `latin-proper-names` 已有贴切的生僻拉丁名形，优先直接借用。
2. **类推构形要有具体参照**：没有现成名字时，提取原名核心音节，参照真实拉丁人名／氏族名构形（如 Nicolson 举的 `Albert → Albertus`、`Fuchs → Fuchsius`，或罗马氏族名 `-ius / -ia`、指小后缀 `-illa / -olus` 等）。不要不看性别和名姓分工，给任何日语罗马字机械套 `-a` 或 `-us`。
3. **主格交付与词形核验**：独立姓名一律用主格；不确定某个构形是否撞上拉丁普通词屈折时，可用 `analyze_latin` 辅助检查。若目标语言是意、法、西语而非拉丁语，还需按[目标语言姓名适配](target-language-name-adaptation.md)转为现代语种习惯，不能拿拉丁语变格直接冒充现代语言名字。

形成链简记为：`原读音／中间形 → 参照的拉丁姓名模式 → 词干保留与后缀加工 → 完整基础姓名`。
