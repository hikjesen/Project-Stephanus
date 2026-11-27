# Project Stephanus 交接现状与后续规划

更新时间：2026-11-28

## 一、当前基线（第一、二、三阶段与 17 语种词库均已完成）

### 1. 运行环境与维护入口
- **主力维护环境**：由 **Antigravity** 统筹维护，全局 MCP 配置（`~/.gemini/config/mcp_config.json`）挂载本地 `stephanus` 服务，七个只读工具可直接调用。
- **代码执行分工**：代码改动由 Antigravity 单向调度本机 Codex CLI（默认 `gpt-6.2-astra`，思考强度 `high`/`xhigh`；额度告急时自动回退至 `ccs-aihub/gpt-6.2-astra`）执行，再由 Antigravity 逐文件审阅与验证（详见 [agent.md](agent.md)）。
- **代码与技能现状**：
  - `src/stephanus/` 保持轻量只读查询内核＋单趟导入器，并新增：
    - **释义反查排序修复**（`mode="meaning"` 忽略维基词典括号注释，按词义精准度、常规汉字与本语种文字优先重排，解决 `jmdict / kanjidic2` 及多语种反查乱排问题）；
    - **日本人名读音排序优化**（读音查询优先展示真实汉字姓名，保留 `popular / population_estimate` 参考）；
    - **北欧与扩展拉丁字母折算**（`ø→o / þ→th / ð→d / ł→l`）及**希腊语拉丁转写读音提取**（`forms[].romanization`）；
    - **Kaikki 单语种增量追加命令**（`uv run stephanus append-kaikki --languages ...`，默认跳过非人名纯屈折变位表，支持按语种提交与断点续传）；
    - **轻量烟雾测试**（[tests/test_smoke.py](tests/test_smoke.py)）。
  - 起名 Skill 现已并列提供两套完整入口：
    - 正向（日语 → 拉丁／罗曼、希腊、日耳曼、凯尔特、世界语）：[.agents/skills/stephanus-latinization/](.agents/skills/stephanus-latinization/SKILL.md)（`v1.2.0`，含按语族按需加载的希腊、日耳曼与凯尔特、世界语参考卡）
    - 反向（外语 → 日语姓名＋假名＋Hepburn 罗马音）：[.agents/skills/stephanus-japanization/](.agents/skills/stephanus-japanization/SKILL.md)（`v1.0.0`）

### 2. 本地词库状态与分发提醒
- **本地词库最新实测（2026-11-27）**：`data/stephanus.sqlite` 约 **898.7 MB**，收录 **493.7 万条条目**、**266.9 万条压缩记录**、覆盖 **99 种语言**。
- **本次增量扩充**：已通过 `stephanus append-kaikki` 一次性补齐 **15 种外语词目与人名词典**（新增约 164.5 万条精简词目与人名），连同原有日语（`ja`）与拉丁语（`la`），共 **17 种主力语言**具备完整离线词典与词源：
  - 罗曼语族与英语：`la / fr / it / es / pt / en`
  - 希腊语族：`grc`（古希腊）、`el`（现代希腊）
  - 日耳曼语族：`de / non`（古诺尔斯）、`sv / is`
  - 凯尔特语族：`ga`（爱尔兰）、`cy`（威尔士）、`gd`（苏格兰盖尔）
  - 人工语与日语：`eo`（世界语）、`ja`（日语）
- **GitHub Release 同步提醒**：由于 `data/` 不进 Git 仓库，GitHub 上旧的 `compact-v1` Release 附件仍为扩库前版本。若要在其他电脑部署最新 17 语种运行包，执行 `uv run python scripts/package_runtime.py --output stephanus-runtime.zip` 重新打包上传即可。

---

## 二、现有词库家底盘点

| 数据类别 | 当前已装入的内容 | 状态 |
|---|---|---|
| **人名写法与关联**（`onomaverse` + `medieval-names` + `latin-proper-names` + `kaikki` 各语种人名） | 覆盖 99 种语言写法、历史实录与本土词源（含古希腊、凯尔特、古诺尔斯、德、法、意、西、葡、英、拉丁、世界语等） | **已就绪**（满足二、三、四阶段主力语种） |
| **日语姓名与字词**（`jmnedict` + `jmdict` + `kanjidic2` + 原生双库 + `romkan`） | 51.6 万日本姓名、30.2 万日语词义、1.3 万汉字字义与名乘、同音字库、人口常用度与罗马字互转 | **已就绪**（正向解析与反向转日语均已打通） |
| **普通词义与词源词典**（`kaikki` 17 语种 + `verba`） | `ja / la / fr / it / es / pt / en / grc / el / de / non / sv / is / ga / cy / gd / eo` 完整离线词目与词源（另含 `verba` 英拉反查与 Whitaker 形态分析） | **主力语种已配齐**，其余语种可随时用 `stephanus append-kaikki` 按需追加 |

---

## 三、后续推进路线

### 第四阶段：全语种名字全面互译（下一阶段）
- 第一、二、三阶段与 17 语种离线词典底座均已完成，现有 7 个只读 MCP 工具天然支持任意语种双向查证，无需为每对语言重写代码。
- 进入第四阶段时，只需在 Skill 层打通「**源名字拆解（读音轮廓 ＋ 词源／意象） → 目标语族选材与构形适配**」通用路由，按需用 `stephanus append-kaikki` 增补其他冷门语种，并在需要跨机部署时运行 `scripts/package_runtime.py` 发布新版离线运行包。
