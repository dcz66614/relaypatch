# RelayPatch R2 证据 (a)：冻结文档 02 / 03 / 04 / 07 原文

冻结文档为项目交付时冻结的决策文件；本证据只引用原文，不改写原文。文件本身随 R2 包上传 Drive（见总清单）。

## 1. 文档清单

| 文件 | 字节 | 内容 |
|---|---|---|
| `02_EXECUTION_PLAN.md` | 26,751 | 固定工作包 W00–W27；§五 R0 离线基础（W00–W07）、§六 R1 两家供应商完整可用路径（W08–W14）、§七 R2 框架接入（W15–W18）、§八 R3 原生状态传输（W19–W21）、§九 R4 异构研究支线（W22–W23）、§十 质量与供应链（W24–W27）、§十一 依赖与并行顺序 |
| `03_TECHNICAL_SPEC.md` | 16,747 | 固定目标合同；§1 系统边界、§2 责任模块、§3 消息种类、§4 目标消息格式、§5 任务合同、§6 精确信息与有损信息、§7 差量规范、§8 会话生命周期、§9 状态机与幂等、§10 错误分类和恢复、§11 通道准入、§12 调度选择、§13 成本记录、§14 安全与完整性、§15 可执行验收映射 |
| `04_EVALUATION_PROTOCOL.md` | 12,851 | 固定产品评测；§1 要检验的问题、§2 三种证据层级、§3 公平基线、§4 任务集、§5 数据分割与防泄漏、**§6 样本规模与不确定性**、§7 核心指标、§8 配对分析、§9 成本与质量的联合放行、§10 消融设计、§11 失败注入、§12 资源预算与停止、§13 可复现实验包、§14 发布图表的最小内容 |
| `07_NATIVE_RESEARCH_PLAN.md` | 20,423 | 固定原生实验边界；§一 研究问题与已有证据、§二 六个硬门槛、§三 元数据与兼容指纹、§四 数据、任务和防泄漏设计、§五 实验 A 原生 token IDs、§六 实验 B 同模型精确 KV、§七 实验 C 异构 latent、§八 完整成本与网络盈亏、§九 延迟、资源与运行控制、§十 统计准入与盲测规则、§十一 多跳、版本漂移与自动否决、§十二 预算、工作包与停止、§十三 原始依据 |

## 2. 04 §6 样本规模与不确定性（全文逐字引用）

> 先用 24–30 个不同任务、每任务 3 次重复做探索，检查仪器、计费和严重退化。重复运行不是新的独立任务。这个规模不能证明 1–2 个百分点的严格质量非劣。
>
> 正式验收根据探索中的配对分歧率做功效估计，再决定任务数。在优化组与基线真实成功率相同、配对分歧率约 0.10、非劣界限 0.02、单侧 alpha=0.05、功效 0.80 的简化正态近似下，任务数量约为 `0.10 × (1.645 + 0.842)^2 / 0.02^2`，即约 1546 个独立任务。此算例只是预算规划，实际要考虑任务簇、重复运行和分歧率不确定性。
>
> 若预算只能支持几百任务且区间跨过门槛，结论应为 INCONCLUSIVE。不能事后放宽质量门槛，把更多重复 seed 当成足够样本，或只选最有利任务。也无需无止境追逐精度；预算耗尽后保留证据并结束该轮。

## 3. 与裁决相关的其他 04 条款（逐字引用）

### §7 核心指标——总费用

> 金额至少分为三栏：供应商 raw usage；按当日明确价格计算的费用；若可取得的账单实付核对。只有第三栏才是 invoice。缺失 usage、未知模型 revision 或响应丢失均保留 unknown，不能把未收到响应的调用记为免费。

### §7 核心指标——每个合格结果成本

> `CPAO = 所有被分配任务的全部已知成本 / 合格结果数`。合格结果数为零时显示 undefined 或 infinity，并显示总花费。成本不全时 CPAO 标 partial，不作为节省结论。

### §7 核心指标——质量

> 对于 binary success，比较同一任务两条件的成功差。主要质量门槛可设为优化组相对强基线的单侧 95% 区间下界大于 -2 个百分点；这是预先选定的产品决策。

### §8 配对分析

> 主要分析以任务为重采样单位：对同一任务的多次运行先聚合，再进行配对 bootstrap，例如 10000 次。分别计算成功差、总成本比与 CPAO 比的区间。记录 seed 与代码。

> 多个主比较进行预先选定的多重比较控制，例如 Holm，或明确分别报告而不作总体显著性宣称。

### §9 成本与质量的联合放行

> 路线同时满足以下条件才默认启用：能力和隔离检查通过；任务在覆盖范围；质量非劣结果通过；完整费用可观测；相对强基线的成本改善区间下界为正；没有不可接受的尾延迟或恢复风险。20% 点估计改善是优先产品目标，不是替代区间的硬证据。
>
> 质量通过但不省费用：允许作为调试或诊断功能，不能默认标省钱。省费用但质量失败：关闭该任务族路线。结果不确定：保持 portable 或原生基线，收集更多独立样本直到预定预算结束。

### §13 可复现实验包

> 每个正式结果包含：实验 ID、时间、Git SHA、环境和锁文件、任务列表 hash、数据许可、模型和 endpoint、可观测 revision、温度和随机种子、prompt/template hash、缓存条件、策略配置、原始已脱敏 usage、完整尝试记录、评分器和版本、聚合脚本、排除样本及原因、成功与失败结果。

## 4. 预注册的排除规则（逐字引用）

live2 预注册（`artifacts/W12/live2_preregistration.json`，`exclusion_rules` 字段）与 live3 预注册（`artifacts/W12/live3_preregistration.json`，同字段）原文相同：

> a run is excluded only if the harness itself errors; excluded runs are listed with their reason, never silently dropped

live3 预注册的裁决规则（`verdict_rule` 字段，原文）：

> INCONCLUSIVE unless live quality and live cost are both measured on the formal sample; thresholds are never relaxed after the fact; repeats are not independent samples

## 5. 两种读法的原文对照（请 GPT 裁决）

### 读法 A——任务单位规则（live3 聚合实际采用）

- 依据：04 §6“重复运行不是新的独立任务”+ §8“主要分析以任务为重采样单位”+ 预注册排除规则（§4 上文）。
- 内容：harness-error 运行逐条列出 key 与原因；只有当某个 task×condition **没有任何一条评分运行**时，覆盖才破裂；263 条 harness-error 运行本身不使覆盖破裂。
- 结果：coverage_complete = true，verdict = PASS（live3_run.json verdict 块原文见证据 (f) §5）。

### 读法 B——严格字面规则（live2 聚合脚本的代码）

- 依据：`artifacts/W12/make_live2_results.py` 第 589–599 行（字面代码）：
  - 第 591 行：`and unscored_n == 0 and not harness_errors`
  - 第 610–611 行：若 `harness_errors` 非空，reasons 追加 `f"{len(harness_errors)} harness errors"`，verdict 判 INCONCLUSIVE。
- 内容：任一条 harness-error 即 void 覆盖；live3 有 263 条，故 verdict = INCONCLUSIVE。
- live3 verdict 记录本身已载明（`live3_run.json` → `verdict.strict_reading_verdict`，原文）：
  > INCONCLUSIVE
- 以及 `strict_reading_note`（原文）：
  > Under the live2 script's literal code shorthand (`not harness_errors`), any harness error voids coverage and the verdict would be INCONCLUSIVE. This aggregation follows the stated rule instead (harness-error runs excluded and listed; coverage breaks only if a task-condition is left unmeasured). A reviewer may overrule this call; the numbers for the strict reading are in this record.

### 诚实说明：04 §6 没有逐字写出 harness-error 排除规则

必须如实指出：04 §6 的原文只规定了样本单位是任务、重复不是独立任务、以及不得事后放宽门槛；**它没有逐字写出“harness-error 运行可排除”或“覆盖仅在 task×condition 无评分运行时破裂”**。读法 A 是对 §6/§8 加预注册排除规则的**解释**，不是 §6 的逐字条文。读法 B 则是 live2 聚合脚本的**字面代码**。两种读法各有原文依据，R2 不替审阅者选边；数字在两种读法下相同（敏感性分析见 `artifacts/R2/sensitivity.md`，S2a/S2b），分歧纯属规则解释。

## 6. 07 原生研究计划的相关门槛（逐字引用，说明 live3 不适用原生标准）

- §十：`默认研究非劣界为成功率下降不超过 1 个百分点`——这是原生路线的更严格标准；live3 是 portable 路线，适用 04 的 2 个百分点。
- §四：`重复 seed 只是同一任务的重复测量，不能把样本数翻倍。资源不够就缩小拟支持范围，不能缩小样本后保持同等统计承诺。`
- §十二：`不得通过删难例、降低非劣要求、挑最快 seed 或更换弱基线挽救结论。`
