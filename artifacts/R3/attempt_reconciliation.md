# RelayPatch R3 证据：300 个重跑作业的尝试级对账（worker 3）

## R5 更正（2026-11-29；本节新增，本文件 R3/R4 正文数字不改写）

GPT R4 §2 裁决：G3 85 笔（$2.0824064）**不得全部归入 live3**，须按供应商分拆。分拆（已从磁盘重算，`artifacts/R4/verify_g3.py` 原方法；详见 `artifacts/R5/cost_interval_r5.md` §1）：**OpenAI 64 笔 $1.1534336（= 64 × $0.0180224）计入 live3 lineage；DeepSeek 21 笔 $0.9289728（= 21 × $0.0442368）归属 live2**。因此本文件文件头 R4 订正与 §5.4/§8 的 live3 情景上界被取代：**条件情景 $15.6306289 → $14.7016561；严格结构 $23.7799474 → $22.8509746；无假设上界（§0 未列，R4 文件 §4 有）$27.3213124 → $26.3923396**（加法链见 R5 文件 §1）。**$13.5482225 / $21.6975410 只在“G3 归属被推翻”的回退说明里出现。**措辞统一：**$0.4398532 只写“条件性时间窗上界”；B1′ $8.5891717 只写“依赖 A1/A2 的结构性上界”，绝不写“无条件严格硬上界”；$12.1305367 写“G1 无时间窗假设参考上界”。**本文件其余数字（已知费用 $12.1531821、549 行尝试账本、G1/G2 分量、G3 总数 85 笔 / $2.0824064）经 R5 重算无出入，维持不变。live2 自身 43 笔 DeepSeek 重跑同价缺口见 R5 文件 §2（新增评估；本文件 §9 第 5 条“未评估”已过期）。

- 工作目录：`~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`（以下路径均为相对路径）
- 方法：全部离线、零模型调用、未重跑任何调用；所有数字用 Decimal 从原始文件重算；报告文字与磁盘不符时以磁盘为准。
- 构建脚本：`artifacts/R3/build_attempt_ledger.py`（只读连接 `mode=ro`；内含断言，任一重算数对不上即失败退出；本次全部通过）。
- 逐尝试表：`artifacts/R3/attempt_ledger.csv`（549 行物理调用记录，SHA-256 `31da4916e58a34435cd6e0ac3aea20d8bb3d84f57610073736ad322bbb1baf1c`）
- 机器可读汇总：`artifacts/R3/attempt_reconciliation_summary.json`（与 CSV 由同一脚本生成）

## R4 订正（2026-11-29；本节新增，§6 原文引文不改写）

1. **“真实总额落在 [$12.1531821, $12.5930353]”一句已撤回。** R3 终审裁决（`artifacts/R2/gpt_r3_verdict.md` §3.3–§3.4）：该区间未计入 410 次 unknown-cost 运行的持有预留 $0.9551872；即使在两个缺口上界均有效的假设下保守相加，情景上界也应为 **$13.5482225**（= 12.1531821 + 0.4398532 + 0.9551872），且只能视为依赖假设的情景上界，不能认定为已证实的实际费用上界。**R4 费用口径（四部分单独报告）**：(1) 已知可恢复费用（下界）$12.1531821 = JSONL priced $12.1305367 + 重跑首轮 $0.0196632 + 孤儿单次 $0.0029822；(2) 同价重跑缺口（条件性估计）下界 $0、条件性上界 $0.4398532、严格结构上界 $8.5891717、最佳估计约 $0.0013；(3) 410 次运行费用 unknown，持有预留 $0.9551872（预留不是支出）；(4) live2 系未知首轮缺口（R4 费用核算新发现）：85 笔，下界 $0、上界 $2.0824064（live2 账本持有预留；预留不是支出）。**条件情景上界 $15.6306289**（= 12.1531821 + 0.4398532 + 0.9551872 + 2.0824064）；**严格结构上界 $23.7799474**（G1 改用 B1′ $8.5891717）；**无假设上界 $27.3213124**。R4 初版的 $13.5482225 因漏计 G3 而不完整。真实总额未完全测量；最佳估计约 $12.1545（点估计，探索性）。
2. **“fail-closed 上界”改为“条件性上界”。** $0.4398532 依赖“未检测重跑的末轮落在已检测簇时间窗内”的假设，无法排除窗外重跑，不是严格意义上的硬上界（R3 §3.2）。本文件 §5.2 标题与 §5.4 表格已按此改写；§6 原文引文不改写，以本节为准。§5.2 的条件性上界之外，R4 费用核算另给出严格结构上界 B1′ $8.5891717（见 `artifacts/R4/cost_interval.md` §2），与本文件的 $0.4398532 并列。
3. **$0.0226454 的拆分**：$0.0226454 = 重跑首轮 $0.0196632 + 孤儿单次 $0.0029822，不得再全部写成“重跑首轮费用”。本文件 §1、§7② 的“首轮合计 $0.0226454”已改为“首轮+孤儿合计”。
4. 本文件标题的“300 个重跑作业”沿用 R2 旧分类；正确分类为 **249 真重跑 + 51 单次调用**（见 §7①），标题措辞以 §7① 为准。

## 0. 结论先行

1. **R2 的 $12.1531821 算术成立，但解释必须改写。** JSONL $12.1305367 + 首轮/孤儿 $0.0226454 的加法逐笔重算无误；但“300 个重跑作业”这一分类是错的：**249 个是真重跑（两次物理调用），51 个是单次调用**（见 §7 订正①）。$0.0226454 = 249 个重跑首轮 $0.0196632 + 51 个孤儿单次 $0.0029822。
2. **同价重跑无法逐条区分，且已被证实存在一整类。** deepseek 臂全部按 `$0` 计价（122,341 笔 priced 全为 `0`），其重跑在金额上恒不可见；openai 臂同价重跑（首末两次 actual 恰好相等）同样不可见。首轮调用的 request_id、时间、usage 在磁盘上**一个都没恢复**（300/300 缺失，见 §4）。
3. **修正后的对账结论（原文见 §6；区间句以文件头 R4 订正为准）：在可恢复范围内的对账总额为 $12.1531821；另有明确的不可恢复缺口，下界 $0、条件性上界 $0.4398532、严格结构上界 $8.5891717，最佳估计约 $0.0013；另有 410 次运行费用 unknown（持有预留 $0.9551872，未计入上述缺口）；另有 live2 系未知首轮缺口 85 笔（上界 $2.0824064）。** 真实总额未完全测量（R4 订正：不得再表述为“真实总额落在 [$12.1531821, $12.5930353]”；条件情景上界 $15.6306289、严格结构上界 $23.7799474 仅在所述假设下成立，原 $13.5482225 漏计 G3）。

## 1. 现有算法的盲点（R2 证据 (f) 的算法到底怎么对账）

现有算法是 `artifacts/W12/ledger_join_check.py`（与 `artifacts/W12/reconciliation_check.py` 同一 join 的另一实现）：

- 以 `reservation_id` 为键，把 JSONL 的 `priced_usd` 与账本 `costs` 表的 `:settlement` 行做等值 join；`ledger − JSONL ≠ 0` 的记为 diff rid，`仅账本有` 的记为 orphan rid；reconciled 总额 = JSONL 合计 + diff rid 的账本值之和 + orphan rid 的账本值之和。
- 本轮从磁盘重算，R2 的数全部复现：fresh diff 230（账本 $0.0156712 / JSONL $0.0153672）、carried diff 19（账本 $0.0039920 / JSONL $0.0035250）、fresh orphan 51（账本 $0.0029822）；首轮+孤儿合计 $0.0226454（重跑首轮 $0.0196632 + 孤儿单次 $0.0029822）；JSONL 合计 $12.1305367；reconciled $12.1531821。见 §8。

盲点（按严重程度排序；每条均已对代码与磁盘核对）：

**盲点 1——同价重跑在金额 join 中恒不可见。** `relaypatch/relaypatch/costs.py:41-46` 的 `CostLedger.record` 是 `INSERT OR IGNORE`：同 `entry_id` 同 digest 静默 no-op，不同 digest 才报 `cost entry idempotency conflict`。`artifacts/W12/run_live3.py:678-717` 的 `settle_attempt` 捕获该异常记为 `settlement_failed`，同值重结则正常返回 `settled`。于是：首末两次 actual 恰好相等时，账本值 = JSONL 值、结算状态 = `settled`，join 看到的是一个与单次调用**逐字段相同**的记录。本轮实测：全部 244,570 笔 priced attempt 中 `settlement_failed` 恰为 249 笔，与 249 个 diff rid **一一对应**（§2）；除此之外没有任何字段能标记一次重跑。

**盲点 2——deepseek 臂整体不可见。** `run_live3.py` 对 deepseek 一律 `priced = {"amount": "0"}`（relay 臂免费），故 deepseek 重跑的首末金额恒为 `$0 = $0`，永不产生 diff。122,341 笔 deepseek priced 全为 `0`，其重跑只能经由 orphan 路径（stub 记录）被发现——本轮只发现 9 个 deepseek 孤儿（见 §7 订正①）。deepseek 重跑的真实条数无法从金额得知，只能估计（§5）。

**盲点 3——账本行不携带任何调用身份。** `costs` 表每行只有 `{entry_id, component, value, unit, basis}`（实测采样见 §2）：无时间戳、无 request_id、无 usage、无 attempt 序号；且主键 `(tenant, task, entry_id)` 决定每 reservation_id 最多只存一行 settlement。账本能证明“首轮花了多少钱”，不能证明“首轮是哪一次调用”。

**盲点 4——JSONL 只保留末轮尝试。** `run_live3.py:827-846` 的 `append_record` 是追加写（非覆盖），但 `run_job` 每次崩溃重启后 `attempt_no` 归零（`run_live3.py:880-895`：`reservation_id = f"live3-{provider}-{task}-{condition}-r{repeat}-a{attempt_no}"`），跨进程重跑复用同一 `...-a1` rid；`load_resume_state`（`run_live3.py:1040-1092`）只跳过 JSONL 已有 key 的作业，未记录的作业重跑。因此首轮调用若未及落盘 JSONL，其 request_id/时间/usage 永远丢失——没有任何其他文件补写它（已穷举的源见 §2）。

**盲点 5——进程内重试与跨进程重跑的 rid 语义不同，算法不区分。** 进程内重试用 `a2/a3` 新 rid（本轮仅 3 条两尝试记录，全是 deepseek transport_error 后重试成功，见 §8），join 能正确分开计；跨进程重跑复用 `a1`，join 把两次物理调用坍缩成一个 rid。算法把“同一 rid”当作“同一次调用”，这是判断 (b) PARTIAL 的根源。

## 2. 恢复方法（用了哪些日志字段、怎么关联）

### 2.1 穷举的磁盘源与各自的贡献

| 源 | 是否含首轮调用身份 | 实际贡献 |
|---|---|---|
| `artifacts/W12/results/live3_runs.jsonl`（244,980 行） | 否（只含末轮） | 末轮尝试全字段：`provider_request_id`、`utc_time`、`priced_usd`、`normalized_usage`（input/output/cached）、`latency_seconds`、`settlement.status/reason`；`settlement_failed + cost entry idempotency conflict` 恰 249 笔，与 diff rid 一一对应，是重跑的唯一阳性标记 |
| `artifacts/W12/live3_costs.sqlite3`（465,057 行）与 `live2_costs.sqlite3` | 否（行无时间/request_id/usage） | 首轮/孤儿金额：`:settlement` 行的 `value`；`reservation` 195,917 笔 / `settlement` 195,745 笔 / `release` 73,395 笔；结算合计 live3 $7.5485169、live2 $18.445265781（本轮重算，与 R2 一致） |
| `artifacts/W12/live3_run.stdout`（4,039,101 行，单个 JSON 汇总） | 否 | 仅 `ledger_report` 条目（reservation/settlement/release 值）与逐 rid `{held, outcome}` 映射（`settled`/`unknown` 二值）；无 request_id、无时间、无 usage |
| `artifacts/W12/live3_run.stderr` 及归档 `live3_run.stderr.20261128-173440`、`-182702` | 否 | 仅进度行（`resuming: N runs already recorded`、每 2,000 作业一行）与 `ARM STOPPED` 行；无逐尝试记录 |
| `artifacts/W12/live2_run*.stderr`（first_run / resume1 / live2_run） | 否 | 崩溃/恢复时间点：live2 guard trip ~14:25、resume1、仅 openai repeat-2 恢复；`live2_runs.jsonl` 中 62 笔 conflict（见 §7 订正③） |
| `artifacts/W12/results/live2_runs.jsonl`（90,866 行） | 否 | 19 个 carried diff 的记录与 live3 携带版**逐字段相同**（同一 14:57 末轮、同一 request_id）；首轮同样无记录 |
| `artifacts/W12/live3_monitor.log` / `live3_monitor.out` / `live3_progress.json` / `live3_monitor_status.json` | 否 | 仅聚合轮询（jobs/spent/failed/pid/fds）；无逐尝试记录 |
| sqlite 辅助表 `events` / `request_uses` / `handoffs` / `execution_intents` / `task_budgets`（两库） | 否 | 全部为空（0 行） |
| `artifacts/W12/live3_run.json`（`ledger_check`、`execution`） | 否 | 交叉核对：`attempts_per_run {0: 263, 1: 244714, 2: 3}`、`harness_errors` 263 条与 263 条零尝试 stub 记录的 key 集合**完全相等** |

结论：**没有任何磁盘源记录首轮调用的 request_id、时间或 usage。** 恢复的上限就是：末轮全字段 + 首轮金额 + 首轮时间窗（由崩溃时间框定）。

### 2.2 关联方法

1. **重建 300 rid 集**：与 `ledger_join_check.py` 相同的 join（Decimal 精确比较），复现 fresh diff 230、carried diff 19、orphan 51；断言 `settlement_failed/conflict` 的 attempt 集合与 249 个 diff rid 完全相等（构建脚本断言，见 §10）。
2. **末轮关联**：以 rid → JSONL attempt（`attempt_of_rid`），取 `provider_request_id`、`utc_time`、`priced_usd`、usage 三字段、`latency_seconds`、`settlement`，并记录 JSONL 行号作为证据引用。
3. **首轮关联**：以 rid → 账本 `:settlement` 行，只取 `value`（金额）；`request_id`/`utc_time`/usage 填 `UNKNOWN`，不编造。首轮时间只给崩溃框定的界（见下）。
4. **孤儿定性**：对 51 个 orphan rid 逐个查其 key 的 JSONL 记录——**全部 51 条都是 0 尝试的 harness-error stub**（`status failed`、`reason harness_error: OSError: [Errno 24] Too many open files: '.../live3_runs.jsonl'`），且 stub 行号全部落在 107,785–108,697，即首进程输出的尾部（首进程 resume 时已记录 108,707 行，见 `live3_run.stderr.20261128-173440`）。结合 `run_live3.py:1007-1035` 的 `safe_run_job`（`run_job` 抛错 → 尝试补写 stub 记录；补写也失败则该作业无记录）与 `load_resume_state`（status 为 completed/failed 的 key 一律跳过）：stub 一旦写成，该 key 即被 resume 跳过，**不会发生第二次物理调用**。因此 51 个孤儿是单次调用，不是重跑（订正见 §7①）。
5. **崩溃时间窗（首轮时间的界）**：
   - Cluster A（live2 恢复）：末轮 14:57:50–57Z（19 笔）；首轮在 live2 guard trip 14:25 之前。
   - Cluster B（FD 泄漏死亡 ~17:21）：末轮 17:22:35–17:35:15Z（214 笔，repeat-2）；首轮在首进程 16:33–17:21 之间。佐证：263 条 stub 行号 107,755–108,707，邻近正常记录的时间为 17:17:30–17:18:15；17:18:15 之后首进程再无成功记录。
   - Cluster C（断网 ~18:23）：末轮 18:27:45–50Z（16 笔，全为 repeat-3，第三进程 18:27:30 启动后 15–20 秒内）；首轮在第二进程 17:22–18:23 之间。
   - 17:35:16–18:27:44 之间**零** conflict 末轮，说明 B 簇的重跑队列在 17:35:15 即已穷尽（§5 上界的依据之一）。

## 3. 逐尝试表：位置、格式与核对

- **文件**：`artifacts/R3/attempt_ledger.csv`（549 行数据 + 表头；另有同脚本生成的 `artifacts/R3/attempt_reconciliation_summary.json`）。
- **粒度**：每次物理调用一行。249 个真重跑作业各 2 行（首轮 + 末轮）；51 个孤儿单次调用各 1 行——**不伪造不存在的第二次调用**。共 300 个作业、549 行。
- **列**：`job_key, reservation_id, job_class, physical_call_no, physical_calls_in_job, source, provider, provider_request_id, utc_time, first_attempt_time_bound, amount_usd, amount_source, input_tokens, output_tokens, cached_tokens, latency_seconds, outcome, settlement_status, settlement_reason, jsonl_line, ledger_entry_id, notes`。
  - `job_class`：`re_run_diff_fresh`（230）、`re_run_diff_carried`（19）、`orphan_single_call`（51）。
  - `source`：`ledger_settlement_first_attempt`（首轮金额）/ `jsonl_final_attempt`（末轮全字段）/ `ledger_settlement_single_call`（孤儿单次金额）。
  - 首轮行与孤儿行：`provider_request_id`、`utc_time`、`input_tokens`、`output_tokens`、`cached_tokens`、`latency_seconds` 为 `UNKNOWN`/空——这是恢复的真实边界，不是省略。
  - 末轮行：`provider_request_id` 249 个互不相同（构建脚本断言），证明 249 次末轮确为 249 次不同物理调用。
- **独立核对**（构建脚本之外另行重算）：CSV 求和——首轮 $0.0196632、末轮 $0.0188922、孤儿 $0.0029822，合计 $0.0415376；249 个重跑作业两次调用合计 $0.0385554；`UNKNOWN` 的 request_id/时间行恰为 300 行（249 首轮 + 51 孤儿）。

示例（`live3-openai-P2239_numeric_unit_error-B3_rule_reference-r2-a1`，R2 的最大单笔差）：
- 首轮行：金额 $0.0002861（账本 settlement），request_id/time/usage 均为 UNKNOWN，时间界 16:33–17:21Z。
- 末轮行：`chatcmpl-EpGQh9IWezfhofgrK0efHpARyFHBb` @ 2026-11-28T17:23:09Z，$0.0000821，input 256 / output 113 / cached 0，`settlement_failed / cost entry idempotency conflict`，JSONL 第 109,454 行。

## 4. 恢复覆盖率

| 项目 | 恢复情况 |
|---|---|
| 作业数：300 | 全部 300 个作业均已逐个建档（249 真重跑 + 51 孤儿单次） |
| 末轮调用（249 笔）：request_id / 时间 / 金额 / usage / 延迟 | **249/249 全部恢复**（JSONL 全字段） |
| 首轮调用（249 笔）：金额 | **249/249 恢复**（账本 settlement 值） |
| 首轮调用（249 笔）：request_id / 时间 / usage | **0/249 恢复——磁盘上不存在** |
| 孤儿单次调用（51 笔）：金额 | **51/51 恢复**（账本 settlement 值；其中 42 笔 openai $0.0029822，9 笔 deepseek $0） |
| 孤儿单次调用（51 笔）：request_id / 时间 / usage | **0/51 恢复——磁盘上不存在** |
| 涉及金额：首轮+孤儿 $0.0226454 / 末轮 $0.0188922 | 金额面 100% 恢复；调用身份面首轮 0% 恢复 |

直白地说：**能恢复的是“花了多少钱”，不能恢复的是“哪一次调用花的”**。对 249 个重跑作业，我们能证明两次物理调用都发生过（末轮的 conflict 标记 + 账本的首轮结算），但首轮调用的身份（request_id、精确时间、token 数）已永久丢失。

## 5. 不可恢复缺口（同价重跑）

### 5.1 下界：$0

下界为 $0，依据：磁盘上**没有检测到任何一例**同价重跑——全部 249 个可检测重跑的首末金额均不相等；51 个孤儿均非重跑。$0 是“已证实缺口”，不是“真实缺口”。

### 5.2 上界：$0.4398532（条件性上界，非严格硬上界——R4 订正）

**构造**：未检测到的同价重跑，其末轮必然落在三个已检测重跑簇的时间窗内（重跑队列按 wave 顺序在恢复进程启动之初执行；17:35:16–18:27:44 间零检测末轮，见 §2.2⑤），且其缺失的首轮金额**等于**其末轮金额（同价的定义）。因此把三个窗内**全部** priced 作业的 JSONL 金额加总，即为缺口的上界——即便窗内每一个作业都是未检测到的同价重跑，缺口也不可能超过它。

| 簇 | 窗口（UTC 2026-11-28） | 窗内作业 | 窗内金额合计 |
|---|---|---|---|
| B：FD 崩溃恢复 | 17:22:35–17:35:15 | 13,914 笔（openai 6,635 / deepseek 7,279） | $0.4344490 |
| C：断网恢复 | 18:27:45–18:27:50 | 72 笔（openai 25 / deepseek 47） | $0.0018230 |
| A：live2 恢复 | 14:57:50–14:57:57 | 20 笔（openai 20 / deepseek 0） | $0.0035812 |
| **合计** | — | **14,006 笔** | **$0.4398532** |

上界的假设已明示：未检测重跑的末轮不超出已检测末轮的时间跨度。该假设有实证支撑（重跑队列在 17:35:15 穷尽），但不是数学证明；若有极个别重跑因 worker 调度拖到窗外，上界会低估——对此我们无法从磁盘排除，只能声明。

### 5.3 最佳估计：约 $0.0013（约 13 笔 openai 同价重跑 + 约 56 次 deepseek $0 重跑）

估计方法（全部量均从磁盘算出，公式见构建脚本）：

1. **同价概率 p**：同一 `(task, condition)` 的 openai repeat 两两比较，121,968 对中有 6,057 对金额**恰好相等**，故 p ≈ 0.0497。这是“两次独立调用定价恰好相等”的盘内代理估计。
2. **stub 率 s**：设 openai 受害作业总数为 V，stub 概率为 s（与 provider 无关，因 append 路径相同）。观测：openai 孤儿 42 = s·V；openai diff 249 = (1−s)·V·(1−p)。解得 s ≈ 0.1382，V ≈ 304。
3. **未检测 openai 同价重跑** ≈ V·(1−s)·p ≈ **13.0 笔**；按 openai priced 均价 $0.00009924 计，约 **$0.0013**。
4. **deepseek**：同价概率恒为 1（计价 `$0`）。deepseek 孤儿 9 笔 ⇒ 受害总数 ≈ 9/s ≈ 65，其中未检测（未 stub）约 **56 次**，金额贡献 **$0**（只增加调用次数，不增加美元）。
5. **敏感性**：p 在 0.03–0.08 之间变动时，未检测 openai 重跑约 8–22 笔，缺口约 $0.0008–$0.0022。

交叉核对：估计的受害作业 provider 构成 openai:deepseek ≈ 304:65 ≈ 82:18，与 degraded 窗口内 stub 记录的构成（openai 211 : deepseek 52 ≈ 80:20）一致。另一交叉数（stub 跨度内已完成记录 openai 562 : deepseek 22）只覆盖窗口早期（17:17:30–17:18:15），不作为估计依据，特此说明。

### 5.4 缺口总表

| 口径 | 金额 |
|---|---|
| 已证实缺口（下界） | $0 |
| 最佳估计缺口 | 约 $0.0013（约 13 笔 openai + 约 56 次 deepseek $0 调用） |
| 条件性上界（R4 订正：原称 fail-closed 上界） | $0.4398532（依赖时间窗假设，非严格硬上界） |
| 严格结构上界 B1′（R4 新增） | $8.5891717（122,811 候选末轮；见 `artifacts/R4/cost_interval.md` §2） |
| 另：410 次 unknown-cost 运行（R4 补充，不在同价重跑缺口内） | 持有预留 $0.9551872（预留不是支出） |
| live2 系未知首轮缺口 G3（R4 新增） | 下界 $0 / 上界 $2.0824064（85 笔） |
| 条件情景上界（R4 修正） | $15.6306289（= 12.1531821 + 0.4398532 + 0.9551872 + 2.0824064；原 $13.5482225 漏计 G3） |
| 严格结构总额上界（R4 新增） | $23.7799474（G1 改用 B1′） |
| 真实总额（R4 订正） | 未完全测量；可恢复下界 $12.1531821；最佳估计约 $12.1545（探索性） |

## 6. 修正后的对账结论（原文）

> **修正后的对账结论（R3 worker 3，2026-11-28，全部数字从磁盘重算）：**
>
> 在可恢复范围内，对账总额为 **$12.1531821**，由三部分组成：JSONL priced 合计 $12.1305367（244,570 笔），加 249 个崩溃后重跑作业的首轮调用 $0.0196632（fresh 230 笔 $0.0156712；carried 19 笔 $0.0039920），加 51 个单次调用孤儿作业的结算 $0.0029822（42 笔 openai；9 笔 deepseek，金额 $0）。249 个重跑作业的末轮调用均已逐条恢复（request_id、时间、usage 见 `artifacts/R3/attempt_ledger.csv`，共 549 行物理调用记录）；249 个首轮调用与 51 个孤儿调用的 request_id、精确时间与 usage 在磁盘上不存在，无法恢复，仅金额可恢复。
>
> 另有**明确的不可恢复缺口**：同价重跑（同一 reservation_id、同一金额、多次物理调用）在金额 join 中不可见。缺口下界为 **$0**（未检测到任何一例同价重跑）；fail-closed 上界为 **$0.4398532**（三个重跑簇时间窗内全部 14,006 笔作业的 JSONL 金额之和，构造见证据 §5.2）；最佳估计约 **$0.0013**（约 13 笔 openai 同价重跑，另约 56 次 deepseek $0 重跑不产生美元缺口）。因此真实总额落在 **[$12.1531821, $12.5930353]**，最佳估计约 **$12.1545**。$12.1531821 不应再表述为精确的真实总额，而应表述为**在可恢复范围内的对账总额（下界）**。

**R4 注（§6 原文引文不改写，以文件头 R4 订正为准）**：上引中“fail-closed 上界”改为“条件性上界”；“因此真实总额落在 [$12.1531821, $12.5930353]”一句已撤回——该区间未计入 410 次 unknown-cost 运行的持有预留 $0.9551872；条件情景上界 $15.6306289、严格结构上界 $23.7799474 仅在所述假设下成立（原 $13.5482225 漏计 live2 系缺口 G3 $2.0824064）；真实总额未完全测量。

## 7. 与 R2 证据 (f) 的出入对照（以磁盘为准的订正）

① **“300 个重跑作业”→ 249 个重跑 + 51 个单次调用。** R2 (f) §2 与 `make_live3_results.py:611-630` 把 51 个 orphan 说成“重跑后被覆盖的首轮结算”/“重跑失败于 transport error”。磁盘证据相反：51 条记录**全是 0 尝试的 EMFILE stub**（`safe_run_job` 补写路径，`run_live3.py:1007-1035`），stub 行号 107,785–108,697 位于首进程输出尾部；stub 使 key 被 resume 跳过，故无第二次物理调用。`$0.0226454` 的加法不变，但其中 $0.0029822 不是“重跑首轮成本”，是“单次调用的结算”。本证据的 CSV 按此订正：孤儿每作业 1 行。

② **R2 (f) 的金额数字全部复现，无出入。** JSONL $12.1305367、fresh diff 账本 $0.0156712、carried diff 账本 $0.0039920、orphan $0.0029822、首轮+孤儿合计 $0.0226454（重跑首轮 $0.0196632 + 孤儿单次 $0.0029822）、reconciled $12.1531821——本轮 Decimal 重算逐项一致。

③ **`run_live3.py:1048` 的 “live2's 62 orphaned settlements have no JSONL record” 已过期。** 当前磁盘：live2 账本 90,857 笔结算与 live2 JSONL 90,857 笔 priced 的 rid 集合**完全相同**，ledger-only 孤儿为 **0**；62 是 live2 文件中 conflict 标记的重跑数（43 笔 deepseek + 19 笔 openai，账本和 $0.102056828，其中 19 笔 carried 入 live3）。live2 的首轮身份同样无法恢复（live2 文件只存 14:57 末轮）。

④ **R2 (f) §4 的 live2“9 条 failed deepseek 记录”复现一致。** live2 JSONL 90,866 行 = 90,857 priced + 9 条 failed deepseek（结算前失败，预留已释放未结算），与账本差 9 的解释一致；不在本次 300 作业范围内，仅作核对。

## 8. 数字总表（全部从磁盘重算）

| 项目 | 数值 |
|---|---|
| JSONL priced attempt | 244,570 笔 / $12.1305367（openai 122,229 笔 / $12.1305367；deepseek 122,341 笔 / $0） |
| JSONL 带 rid 无 priced attempt | 150 笔（全为 transport_error，`unknown_outcome`） |
| JSONL attempt 结算状态 | settled 244,321；settlement_failed（idempotency conflict）249；unknown_outcome 150 |
| live3 账本 settlement | 195,745 笔 / $7.5485169；reservation 195,917 笔 / $1,323.7092352；release 73,395 笔 / $1,315.2055311 |
| live2 账本 settlement | 90,857 笔 / $18.445265781；reservation 90,943 笔 / $2,740.0945664；release 90,857 笔 / $2,719.522657419 |
| fresh diff 230 | 账本 $0.0156712 / JSONL $0.0153672 / 差 +$0.0003040；全为 openai；repeat-2 214 笔、repeat-3 16 笔 |
| carried diff 19 | 账本 $0.0039920 / JSONL $0.0035250 / 差 +$0.0004670；全为 openai repeat-1；末轮全在 14:57:50–57Z |
| orphan 51 | 账本 $0.0029822（openai 42 笔 $0.0029822；deepseek 9 笔 $0）；全为 repeat-2；记录全为 0 尝试 EMFILE stub |
| 零尝试 stub 记录 | 263 条（EMFILE 无路径 185、EMFILE 含 JSONL 路径 73、SQLite 5）；其中 51 条有结算（即孤儿），212 条无结算 |
| 两尝试记录 | 3 条（全 deepseek，a1 transport_error → a2 成功；进程内重试，rid 不同，不在 300 内） |
| priced attempt 按 `-aN` 后缀 | a1 244,567 笔；a2 3 笔 |
| 冲突标记末轮时间分布 | 14:5x 19 笔；17:2x 207 笔；17:3x 7 笔；18:2x 16 笔（18:27:45–50Z） |
| 249 个重跑作业两次调用合计 | $0.0385554（首轮 $0.0196632 + 末轮 $0.0188922） |
| 可恢复对账总额 | $12.1531821（= $12.1305367 + $0.0196632 + $0.0029822） |
| 不可恢复缺口 G1（同价重跑） | 下界 $0 / 条件性上界 $0.4398532 / 严格结构上界 $8.5891717 / 最佳估计约 $0.0013 |
| 真实总额 | 未完全测量；可恢复下界 $12.1531821；条件情景上界 $15.6306289；严格结构上界 $23.7799474；最佳估计约 $12.1545（点估计，探索性） |
| live2 系未知首轮缺口 G3 | 下界 $0 / 上界 $2.0824064（85 笔） |
| live3 unknown-cost 缺口 G2 | 下界 $0 / 上界 $0.9551872（410 次，held） |
| live2 自身重跑（上下文） | 62 笔 conflict（deepseek 43 + openai 19）；账本 $0.102056828 / JSONL $0.063387933；ledger-only 孤儿 0 |

## 9. 未解决的缺口（明确列出）

1. **249 个首轮调用的身份永久缺失**：request_id、精确时间（只知崩溃前的界）、input/output/cached token 数——磁盘上无任何来源可补。任何声称逐条还原首轮调用身份的说法均无依据。
2. **51 个孤儿调用的身份同样缺失**（同上）。
3. **同价重跑的条数与金额无法逐条确定**：条件性区间 [$0, $0.4398532]（依赖时间窗假设）；严格结构上界 $8.5891717（见 `artifacts/R4/cost_interval.md` §2）；最佳估计 ~$0.0013（点估计）。
4. **deepseek 重跑总数无法从金额确定**：估计约 65 次受害调用（9 已见孤儿 + 约 56 未见），金额影响为 $0，但调用次数缺口本身不可精确核实。
5. **live2 未携带的 43 笔 deepseek 重跑**（账本 $0.098064828）属于 live2 自身的对账范围，不在本次 300 作业内；其同价重跑缺口同样未评估。
6. **410 笔 unknown-cost 运行的 held 预留 $0.9551872 已由 R4 费用核算从磁盘重算复核**（live3 账本：reservation $1,323.7092352 − settlement $7.5485169 − release $1,315.2055311；53 笔 openai 预留 × $0.0180224；分解见 `artifacts/R4/cost_interval.md` §1.4）。另新增 live2 系未知首轮缺口 G3（85 笔，上界 $2.0824064），见该文件 §3.2。

## 10. 复现方法

```bash
cd ~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff
python3 artifacts/R3/build_attempt_ledger.py   # 只读；重算 300 rid、生成 CSV 与 summary JSON
# 独立核对 CSV：
python3 -c "import csv; from decimal import Decimal; rows=list(csv.DictReader(open('artifacts/R3/attempt_ledger.csv'))); print(len(rows), sum(Decimal(r['amount_usd']) for r in rows if r['source']=='ledger_settlement_first_attempt'), sum(Decimal(r['amount_usd']) for r in rows if r['source']=='jsonl_final_attempt'), sum(Decimal(r['amount_usd']) for r in rows if r['source']=='ledger_settlement_single_call'))"
# 期望：549 行；0.0196632；0.0188922；0.0029822
```

核对要点：`ledger_join_check.py` 的 join 逻辑未改动（只读复现）；`costs.py:41-46` 的 no-op/conflict 规则与 `run_live3.py:678-717` 的 settle 捕获是盲点的代码依据；`run_live3.py:880-895` 的 rid 生成与 `1040-1092` 的 resume 跳过是跨进程重跑复用 `a1` 的依据。
