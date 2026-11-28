# Project Stephanus 项目约定

## 项目定位与演进路线

本项目是提供给创作者的跨语言人名转换工具，遵循 MVP 准则。允许提供多种可能的参考结果，不要求研究级准确性，不要求转换前后意义不变，不设置统一的量化评分指标，也不需要过于完整严密的防御性解释。

整体规划分四步推进（当前交接基线、词库覆盖与各阶段具体落地方案见 [ROADMAP.md](ROADMAP.md)）：
1. **第一阶段（已完成）**：日语名字 → 拉丁语及罗曼语族（法、意、西、葡等）名字转译（入口见 [stephanus-latinization skill](.agents/skills/stephanus-latinization/SKILL.md)）。
2. **第二阶段（已完成）**：目标范围已拓展至希腊语族（古／现）、日耳曼语族（德／古诺尔斯／瑞／冰）、凯尔特语族（爱尔兰／威尔士／苏格兰盖尔）及世界语，已并入 [stephanus-latinization skill](.agents/skills/stephanus-latinization/SKILL.md)（`v1.2.0`）。
3. **第三阶段（已完成）**：支持将外语名字反向转译为日语名字及 Hepburn 罗马音（入口见 [stephanus-japanization skill](.agents/skills/stephanus-japanization/SKILL.md)）。
4. **第四阶段（已完成）**：以双层回退入口实现本地已装词典语种间的全面保意象互译（回退入口见 [stephanus-multilingual skill](.agents/skills/stephanus-multilingual/SKILL.md)，前两个 Skill 始终优先）。

## 必须遵守的项目原则

1. **沟通直白易懂**：与用户交流一律优先说人话、打直球，解释取舍时讲清实际影响，少堆砌数据库或工程黑话。
2. **MVP 与复用优先**：所有轮子尽可能直接复用，严禁过度工程化、过度防御性编程、绕弯子的假抽象，以及冗余的免责套话。
3. **精简优先级**：处理问题严格遵循 **删除 > 简化 > 优化 > 自动化**。优先砍掉无用之物，而不是给废代码做简化、优化或自动化。
4. **务实验收（对统筹者放开，对 GPT 严卡）**：
   - **Antigravity（统筹审阅者）** 拥有按工程实际需要执行验证与回归确认的裁量权，目标是真正确保功能正确与性能达标，不做脱离实际的形式主义自证。
   - **Codex/GPT（代码子代理）** 必须被严格限制防御性倾向：禁止哈希校验、禁止写一次性验收报告落盘锁死、禁止为应付假想审阅者而堆砌过度防御代码、长篇自证说明或无意义的全盘重扫；子代理只做最小必要的针对性验证，完成后交由 Antigravity 审阅。
5. **双向质疑与前置复核**：
   - **不盲信历史成果**：此前由 GPT/Codex 留下的代码、文档、验收记录与设计均需以怀疑眼光审视，实测核实后再依赖。
   - **复核用户指令**：用户的建议或命令也可能有误（如参数名、模型名、路径或假设偏差），执行前必须先核查事实；发现不准确或不合理之处，先向用户指出并确认后再执行。

## 多代理分工与单向调用纪律

- **统筹与终审**：由 **Antigravity（反重力）** 担任唯一统筹者，负责架构把关、任务拆解、结果复核与代码审阅。
- **代码子代理**：执行代码编写、重构或排查任务时，优先由 Antigravity 通过 CLI 调用 **Codex CLI** 的 **`gpt-6.2-astra`** 模型，思考强度设为 `high` 或 `xhigh`（命令示例：`codex exec --ephemeral -s workspace-write -m gpt-6.2-astra -c model_reasoning_effort="high" ...`）；当 Codex 官方通道额度告急或不可用时，自动回退至 **`ccs-aihub/gpt-6.2-astra`**（次备 `ccs-fluxion-ai/gpt-6.2-astra`）。
- **严禁反向调用**：**只允许 Antigravity 单向调用 Codex，绝对禁止 Codex 反向调用 Antigravity**（禁止在 Codex 会话、配置、脚本或子任务中以任何形式回调或套娃调用 Antigravity）。
