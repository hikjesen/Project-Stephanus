# Project Stephanus

面向创作者的本地跨语言人名与词典工具。当前已完成全部四个阶段，配齐 17 种主力语言的本地离线词典底座，并提供双层路由的三套创作 Skill：优先使用 [stephanus-latinization](.agents/skills/stephanus-latinization/SKILL.md)（日语 → 拉丁／罗曼、希腊、日耳曼、凯尔特、世界语）与 [stephanus-japanization](.agents/skills/stephanus-japanization/SKILL.md)（外语 → 日语及 Hepburn 罗马音），其余语种对或疑难场景回退至 [stephanus-multilingual](.agents/skills/stephanus-multilingual/SKILL.md)（严格锁定本地已装离线词典语种）。

项目约定与协作原则见 [agent.md](agent.md)，当前交接基线与后续演进规划见 [ROADMAP.md](ROADMAP.md)。

## 快速上手

环境要求 Python 3.12+ 与 `uv`。本机运行数据已就绪，在项目根目录即可直接查询：

```powershell
uv sync
uv run stephanus sources
uv run stephanus names '佐藤' --language ja --limit 5
uv run stephanus names 'あおい' --mode reading --limit 10
uv run stephanus names 'John' --source onomaverse --limit 5
uv run stephanus words '光' --source jmdict --limit 5
uv run stephanus words 'light' --mode meaning --language ja --limit 5
uv run stephanus words 'courage' --language la --mode meaning --limit 5
uv run stephanus words 'virtus' --language la --limit 5
uv run stephanus entry 'onomaverse:john-fn'
uv run stephanus related 'onomaverse:john-fn' --limit 10
uv run stephanus transliterate 'しんじ' --scheme hepburn
uv run stephanus analyze 'amavit'
```

在新机器上部署时，无需从头下载原始大词典：
1. 克隆本仓库源码；
2. 从 [compact-v2 Release](https://github.com/hikjesen/Project-Stephanus/releases/tag/compact-v2) 下载 `stephanus-compact-v2-runtime.zip` 解压到项目根目录（保留 `data/` 与 `vendor/` 结构，或解压到独立目录并设置 `STEPHANUS_HOME`）；
3. 执行 `uv sync` 即可使用 CLI 或启动 MCP。

## MCP 服务

```powershell
uv run stephanus serve
```

通过 stdio 提供七个只读工具：
- `stephanus_list_sources`：查看已接入的数据源与索引语种
- `stephanus_search_names`：按写法、读音或释义搜索人名（`mode`: `auto / text / reading / meaning`；`category`: `given / surname`）
- `stephanus_lookup_words`：查询日语词义、汉字字义、拉丁词典及英拉反查
- `stephanus_find_related_names`：查询人名历史变体、相似名、文化对应与各语种写法
- `stephanus_get_entry`：读取条目的义项、词源、词形、历史记录与出处
- `stephanus_transliterate_name`：假名与罗马字互转（`hepburn / kunrei / hiragana / katakana`）
- `stephanus_analyze_latin`：进程内调用 Whitaker 分析拉丁语屈折词形

通用客户端配置模板见 [mcp-config.json](mcp-config.json)（将 `REPLACE_WITH_ABSOLUTE_PROJECT_PATH` 替换为项目绝对路径即可；Antigravity 全局配置位于 `~/.gemini/config/mcp_config.json`）。

## 名称转译 Skill（双层路由）

- **优先｜日语名 → 多语族外语名（拉丁／罗曼、希腊、日耳曼、凯尔特、世界语）**：[.agents/skills/stephanus-latinization/SKILL.md](.agents/skills/stephanus-latinization/SKILL.md)
- **优先｜外语名 → 日语名＋罗马音**：[.agents/skills/stephanus-japanization/SKILL.md](.agents/skills/stephanus-japanization/SKILL.md)
- **回退｜全语种保意象互译（非日语 ↔ 非日语、日语 → 英语等其余已装词典语种，或前两入口不奏效时）**：[.agents/skills/stephanus-multilingual/SKILL.md](.agents/skills/stephanus-multilingual/SKILL.md)

三者均采用“先提供至少三个互不重复的意象方向聊倾向 → 拍板后结合本地词库产出至少四个多路线完整姓名”的两步流程，并将案例精简留存于本地 `data/examples/`（已被 Git 忽略）。

## 数据组成与按需扩建

日常运行仅依赖 `data/stephanus.sqlite`、`data/raw/japanese-personal-name-dataset/japanese_names.sqlite`、`vendor/jinmei-dict`、`vendor/verba`（Whitaker 引擎及词表）与 `vendor/python-romkan`，不进入 Git 历史；上游词库许可说明保存在本地 `data/source-notices/`。使用 [scripts/package_runtime.py](scripts/package_runtime.py) 可重新打包运行数据：

```powershell
uv run python scripts/package_runtime.py --output stephanus-runtime.zip
```

若要向现有 `data/stephanus.sqlite` 增量追加新的 Kaikki 语种词典（默认跳过非人名纯屈折变位，自动拉取单语种包）：

```powershell
uv run stephanus append-kaikki --languages nl,da,no,br
# 名单外冷门语种可直接指定 Kaikki 官方英文语言名
uv run stephanus append-kaikki --languages sa:Sanskrit
```

仅在需要从上游原始资料从零重建整库时，在新的 `STEPHANUS_HOME` 目录执行单趟构建：

```powershell
uv run stephanus fetch --include-pruned
uv run stephanus import --languages ja,la
```
