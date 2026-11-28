# Project Stephanus

项目约定、演进路线与多代理协作纪律以 [agent.md](agent.md) 为准，执行任何任务前必须遵守。

日语姓名转译为拉丁／罗曼、希腊、日耳曼、凯尔特或世界语别名及候选修饰，**优先**使用 [stephanus-latinization skill](.agents/skills/stephanus-latinization/SKILL.md)；外语姓名转译为日语姓名及罗马音，**优先**使用 [stephanus-japanization skill](.agents/skills/stephanus-japanization/SKILL.md)；仅当上述两个 Skill 不适用（如非日语↔非日语、日语→英语或其他本地词典语种、混血／架空／不明源语）或产不出理想方向时，回退使用 [stephanus-multilingual skill](.agents/skills/stephanus-multilingual/SKILL.md)（严格锁定本地已装离线词典语种）。纯查词、通用翻译、数据扩建与代码维护按对应任务直接处理。
