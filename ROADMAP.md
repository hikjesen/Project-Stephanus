# Project Stephanus 交接现状与后续规划

更新时间：2026-11-28

## 一、当前基线（全部四阶段与 17 语种离线词典底座均已完成）

### 1. 运行环境与维护入口
- **主力维护环境**：由 **Antigravity** 统筹维护，全局 MCP 配置（`~/.gemini/config/mcp_config.json`）挂载本地 `stephanus` 服务，七个只读工具可直接调用。
- **代码执行分工**：代码改动由 Antigravity 单向调度本机 Codex CLI（默认 `gpt-6.2-astra`，思考强度 `high`/`xhigh`；额度告急时自动回退至 `ccs-aihub/gpt-6.2-astra`）执行，再由 Antigravity 逐文件审阅与验证（详见 [agent.md](agent.md)）。
- **代码与技能现状**：
  - `src/stephanus/` 保持轻量只读查询内核＋单趟导入器，并具备：
    - **释义反查排序修复**（`mode="meaning"` 忽略维基词典括号注释与英文前导冠词／不定式 `the / a / an / to`，按词义精准度、常规汉字与本语种文字优先重排）；
    - **日本人名读音排序优化**（读音查询优先展示真实汉字姓名，保留 `popular / population_estimate` 参考）；
    - **动态离线词典语种暴露**（`list_sources` 返回 `lexicon_languages`，实时反映当前已装完整词典的语种）；
    - **北欧与扩展拉丁字母折算**（`ø→o / þ→th / ð→d / ł→l`）及**希腊语拉丁转写读音提取**（`forms[].romanization`）；
    - **Kaikki 单语种增量追加命令**（`uv run stephanus append-kaikki --languages ...`，内置常见欧亚语种映射并支持 `code:LanguageName` 任意语种按需 1 分钟追加，默认跳过非人名纯屈折变位表）；
    - **轻量回归测试**（[tests/test_smoke.py](tests/test_smoke.py)）。
  - 起名 Skill 采用**双层优先／回退路由**：
    - **优先｜正向（日语 → 拉丁／罗曼、希腊、日耳曼、凯尔特、世界语）**：[.agents/skills/stephanus-latinization/](.agents/skills/stephanus-latinization/SKILL.md)（`v1.2.0`）
    - **优先｜反向（外语 → 日语姓名＋假名＋Hepburn 罗马音）**：[.agents/skills/stephanus-japanization/](.agents/skills/stephanus-japanization/SKILL.md)（`v1.0.0`）
    - **回退｜全语种保意象互译（非日语 ↔ 非日语、日语 → 英语等其余已装词典语种、混血／架空／疑难场景）**：[.agents/skills/stephanus-multilingual/](.agents/skills/stephanus-multilingual/SKILL.md)（`v1.0.0`，严格锁定 `lexicon_languages`，直接复用前两套参考卡并补齐英语构形卡与意象簇解构卡）。

### 2. 本地词库状态与 `compact-v2` 分发
- **本地词库实测（2026-11-28）**：`data/stephanus.sqlite` 约 **898.7 MB**，收录 **493.7 万条条目**、**266.9 万条压缩记录**、覆盖 **99 种人名关联网语言**，其中 **17 种主力语言**具备完整离线词典与词源：
  - 罗曼语族与英语：`la / fr / it / es / pt / en`
  - 希腊语族：`grc`（古希腊）、`el`（现代希腊）
  - 日耳曼语族：`de / non`（古诺尔斯）、`sv / is`
  - 凯尔特语族：`ga`（爱尔兰）、`cy`（威尔士）、`gd`（苏格兰盖尔）
  - 人工语与日语：`eo`（世界语）、`ja`（日语）
- **离线分发包**：`compact-v2` Release 已同步 17 语种离线运行包（`stephanus-compact-v2-runtime.zip`），新机器克隆源码＋解压该压缩包＋`uv sync` 即可开箱即用。

---

## 二、现有词库家底盘点

| 数据类别 | 当前已装入的内容 | 状态 |
|---|---|---|
| **人名写法与关联**（`onomaverse` + `medieval-names` + `latin-proper-names` + `kaikki` 各语种人名） | 覆盖 99 种语言写法、历史实录与本土词源 | **已就绪** |
| **日语姓名与字词**（`jmnedict` + `jmdict` + `kanjidic2` + 原生双库 + `romkan`） | 51.6 万日本姓名、30.2 万日语词义、1.3 万汉字字义与名乘、同音字库、人口常用度与罗马字互转 | **已就绪** |
| **普通词义与词源词典**（`kaikki` 17 语种 + `verba`） | `ja / la / fr / it / es / pt / en / grc / el / de / non / sv / is / ga / cy / gd / eo` 完整离线词目与词源（另含 `verba` 英拉反查与 Whitaker 形态分析） | **主力 17 语种已配齐**，其余语种可用 `stephanus append-kaikki` 随时追加 |

---

## 三、后续按需演进方向

- **按需扩展新语种**：当创作者需要 17 语种之外的语言（如俄语、波兰语、芬兰语、阿拉伯语、中文、韩语、梵语）时，运行 `uv run stephanus append-kaikki --languages ...` 后，`list_sources` 的 `lexicon_languages` 会自动纳入新语种，`stephanus-multilingual` 即可直接启用，按需补一张对应语族的构形参考卡即可。
- **跨机同步**：若后续追加了新语种，随时执行 `uv run python scripts/package_runtime.py --output data/stephanus-runtime.zip` 打包迁移。
