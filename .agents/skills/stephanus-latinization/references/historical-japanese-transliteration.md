# A. 历史日语转写

以十六至十七世纪欧洲传教士文献中的日语拼写习惯为桥梁，先把现代假名读音转成历史风味中间形，再进入目标语言姓名体系。

## 本地参考材料

- Jaime González-Bolado，*Found in Transliteration: Japanese Names in Missionary Sources on Hideyoshi’s Invasions of Korea*，*Japan Review* 40（2025），213–240 页（本地 `data/references/found-in-transliteration-jstage.pdf`）。重点看 217–220 页拼写规律及附录人名地名实录。
- 国立国语研究所现代罗马字体系说明（本地 `data/references/ninjal-romanization.html`）。

## 第一步：从读音生成历史中间形

先用 `search_names` 定下假名读音，`transliterate_name` 取现代罗马字基线，再参考传教士文献常见拼写特征按姓、名分别类推（论文第 220 页核心特征）：

| 现代读音线索 | 传教士文献写法 | 示例与注意 |
|---|---|---|
| `h` 音节 | 常写作 `f` | Hakata → Fakata（结合具体元音环境） |
| `sh` | 常写作 `x` | Shimo → Ximo；Koishi → Coixi |
| `ts` | 常写作 `c` 或 `ç` | Tsushima → Çuxima；Mutsumi → Muçumi |
| `a / o / u` 前的 `k` | 常写作 `c` | Wakaba → Wacaba；Makoto → Macoto（`i / e` 前的 `k` 不改 `c`） |

无对应特征的音节保持现代基线即可，不必硬凑未经文献支持的字母变形；文献中附带的官衔敬称不搬入现代别名。

## 第二步：适配为目标语言真实姓名

除非用户明确只要第一步的历史转写，否则**不能停在 `Muçumi Wacaba`、`Coixi Comeiji` 这类中间形**。拿到中间形后，转入[目标语言姓名适配](target-language-name-adaptation.md)，在目标语言中寻找音节轮廓相近的较生僻真实姓名，或参照真实名姓构形压缩重组（如 `Coixi Comeiji → Cosima Comini`、`Masaoca Xiki → Sicco Mazzocca`）。

交付时写出完整链路：`原读音 → 历史中间形 → 目标语言参照 → 完整基础名`。
