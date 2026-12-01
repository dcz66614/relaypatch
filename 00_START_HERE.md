# RelayPatch 交接包使用说明

**版本 0.1 研究与执行基线　研究日期 2026 年 11 月 21 日**

本包面向 Muse 执行。目标是交付一个跨模型多智能体任务交接运行时：控制消息由代码处理，数据按需要交接，模型通信按实际能力选择通道，并对整个任务的成本和结果负责。

先阅读 `01_PROJECT_PROPOSAL.md` 与 `02_EXECUTION_PLAN.md`，再阅读 `03_TECHNICAL_SPEC.md`、`04_EVALUATION_PROTOCOL.md` 和 `05_RESEARCH_REVIEW.md`。不要把现有离线代码当成已经接通商业模型或 GPU 的产品。`relaypatch/IMPLEMENTATION_STATUS.md` 是当前实现的事实清单；`VALIDATION_REPORT.md` 记录本包实际完成的验证。项目书及执行计划另有内容一致的 DOCX，给人阅读；Markdown 是 Muse 继续实施的主要入口。

## 给 Muse 的直接任务

把本包作为项目基线，在自己的工作环境解压后执行 `MUSE_EXECUTOR.md`。先运行离线测试和演示，建立基准，再按任务依赖完成首个可用版本。遇到实现选择，按既定决策和验收条件自行处理；缺少外部权限、API 密钥或 GPU 时，将受影响任务标为 `BLOCKED_EXTERNAL`，继续所有独立工作。禁止用模拟响应把外部集成标成通过。

研究路线与产品路线分开。便携通道是第一版可用产品；同模型缓存和异构隐状态是有实验准入条件的扩展。只要优良的原生交接更省，运行时应选择原生交接；只要任务适合一个智能体，就保留单智能体方案。不要为了展示 RelayPatch 而制造昂贵基线。

## 文件地图

| 文件或目录 | 用途 |
| --- | --- |
| `01_PROJECT_PROPOSAL.md` 及 DOCX | 用户、问题、技术判断、产品边界、差异化、里程碑与商业假设 |
| `02_EXECUTION_PLAN.md` 及 DOCX | 按依赖执行的工作包、文件目标、命令、验收与失败处理 |
| `03_TECHNICAL_SPEC.md` | 模块合同、状态机、会话失效、消息格式、传输选择和安全边界 |
| `04_EVALUATION_PROTOCOL.md` | 成本口径、强基线、质量非劣检验、对照设计和停止条件 |
| `05_RESEARCH_REVIEW.md` | 研究结论、竞品边界、负结果与阅读范围 |
| `06_PRODUCT_AND_LAUNCH.md` | 首屏体验、演示、文案、增长验证和商业化条件 |
| `07_NATIVE_RESEARCH_PLAN.md` | token、同模型 KV 与异构 latent 的分层实验、准入与停止条件 |
| `AGENTS.md` | 接管仓库后的持续开发约定 |
| `MUSE_EXECUTOR.md` | 自主执行入口、角色分工、停止与恢复规则 |
| `AUTONOMOUS_BUILD_SKILL.md` | 按 skill-creator 原则编排的可移植执行说明，不依赖特定 Muse 私有接口 |
| `sources/` | 来源清单、阅读深度、仓库快照、机器可读索引 |
| `tasks/` | 工作包状态与依赖、默认配置、恢复记录模板 |
| `relaypatch/` | 可运行的 Python 离线核心、演示、测试和后续开发入口 |
| `reviews/` | 独立技术与代码审查、两项缺陷的前后证据和复现脚本 |
| `launch/` | 英文 README 草稿与公开实验发布模板 |
| `VALIDATION_REPORT.md` | 实测范围、测试结果、文档检查和未验证部分 |
| `MANIFEST.sha256` | 解压后校验文件完整性；不包含自身 |

## 首次运行

代码声明 Python 3.11 或更新版本；本包实际验证环境为 Linux x86_64 / Python 3.12.14，其他组合尚未实测。无需模型密钥即可运行包内离线示例。执行方法以 `relaypatch/README.md` 为准；先 `cd relaypatch`，从源码运行测试和演示。不要直接运行从研究资料下载的第三方脚本。

## 完成状态的用语

`OFFLINE_VERIFIED` 表示本地确定性逻辑已验证；`LIVE_VERIFIED` 需要真实供应商调用、可核验 usage、冻结环境和任务质量证据；`RESEARCH_VALIDATED` 还需要模型对、任务族、参数选择和盲测记录。没有后两种证据，就不写“已实现跨厂商向量通信”“已经节省费用”或“达到论文效果”。

项目名称 RelayPatch 是工作名。网络检索未发现明显同名 agent 产品，但这不是商标或包名可用性审查；发布前按计划再次检查。高 star、用户增长、商业收入与收购均是未验证目标。
