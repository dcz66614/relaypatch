# RelayPatch R4 费用区间核算（清单第 2 项）：修正后的费用口径

## R5 更正（2026-11-29；本节新增，本文件 R4 正文数字不改写）

GPT R4 §2 裁决：本文件 §3.2 的 G3 85 笔（$2.0824064）**不得全部归入 live3**，须按供应商分拆。分拆（已从磁盘重算，`artifacts/R4/verify_g3.py` 原方法；详见 `artifacts/R5/cost_interval_r5.md` §1）：**OpenAI 64 笔 $1.1534336（= 64 × $0.0180224）计入 live3 lineage；DeepSeek 21 笔 $0.9289728（= 21 × $0.0442368；12 笔无记录 $0.5308416 + 9 笔 live2 failed 记录 $0.3981312）归属 live2**。因此本文件 §0/§4 的 live3 情景上界被取代：**条件情景 $15.6306289 → $14.7016561；严格结构 $23.7799474 → $22.8509746；无假设 $27.3213124 → $26.3923396**（加法链见 R5 文件 §1）。**$13.5482225 / $21.6975410 只在“G3 归属被推翻”的回退说明里出现。**措辞统一：**$0.4398532 只写“条件性时间窗上界”；B1′ $8.5891717 只写“依赖 A1/A2 的结构性上界”，绝不写“无条件严格硬上界”；$12.1305367 写“G1 无时间窗假设参考上界”。**本文件其余数字（已知费用 $12.1531821、G1/G2 分量、B1′ 三个分量 2.4130445 + 3.1556004 + 3.0205268 = 8.5891717、G3 总数 85 笔 / $2.0824064）经 R5 重算无出入，维持不变。live2 自身 43 笔 DeepSeek 重跑同价缺口见 R5 文件 §2（新增评估）。

- 工作目录：`~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`（以下路径均为相对路径）
- 方法：全部离线、零模型调用、未重跑任何调用；所有数字用 Decimal 从 JSONL / ledger / 源码原始文件重算；报告文字与磁盘不符时以磁盘为准。
- 重算脚本（只读；SQLite 一律 `mode=ro`）：`artifacts/R4/recompute_cost_interval.py` → `artifacts/R4/cost_recompute.json`；`artifacts/R4/recompute_cost_interval2.py` → `artifacts/R4/cost_recompute2.json`；`artifacts/R4/recompute_cost_interval3.py`（按分钟 repeat 混合扫描，输出 `artifacts/R4/recompute3_stdout.log`）；`artifacts/R4/recompute_cost_interval4.py`（live2 77 笔形态核查，输出 `artifacts/R4/recompute4_stdout.log`）。
- 本文件只提供 figures 与替换文本；**未直接编辑** `live3.md`、`report.json`、`report.html`、`review_package.md`、`attempt_reconciliation.md`、`live3_run.json`、`live3_verdict.json` 等共享文件，由报告编辑员统一应用。
- 并行说明：本文件写作时报告编辑员已在共享文件上落盘了 R4 改写（`live3.md` R4-01–R4-08、`report.json` limitations、`attempt_reconciliation.md` 文件头 R4 订正与 §5.2/§5.4、`review_package.md` R4-04 等）。§5 替换对照表以**本文件写作时的当前磁盘文本**为准，并逐项标注“编辑员已应用”与“本文件新增待补”，避免重复改写或冲突。**本文件新增的核心增量是两项编辑员尚无的 figures：严格结构上界 B1′ $8.5891717（§2）与 live2 系未知首轮缺口 $2.0824064（§3，新发现的第四缺口分量）。这两项改变情景上界：编辑员已落盘的 $13.5482225 已不完整，须改为 $15.6306289（条件情景）/ $23.7799474（严格结构）。**

## 0. 结论先行（修正后的费用口径，全文统一用这一版）

**已知可恢复费用（下界）：$12.1531821** = JSONL priced $12.1305367 + 重跑首轮 $0.0196632 + 孤儿单次 $0.0029822（list-price estimate；invoice unknown）。**$0.0226454 不得再全部写成“重跑首轮费用”**——它是重跑首轮 $0.0196632 + 孤儿单次 $0.0029822 之和（GPT R3 §9 第一处残留；R3 §3.1 已接受该拆分）。

除已知费用外，有**三个彼此不重叠的缺口分量**，必须单独报告，**不得再把任何区间写成“真实总费用区间”**（R3 的 `[$12.1531821, $12.5930353]` 已撤回）：

| # | 缺口分量 | 下界 | 上界 | 性质 |
|---|---|---|---|---|
| G1 | 同价重跑（未识别） | $0 | 条件性上界 $0.4398532；**严格结构上界 $8.5891717**（本文件 §2，新）；无假设上界 $12.1305367 | 估计；见 §2 |
| G2 | live3 unknown-cost 运行（410 次） | $0 | $0.9551872（held 预留，53 笔 openai 预留 × $0.0180224） | 预留，不是支出；见 §3.1 |
| G3 | **live2 系未知首轮（新发现，85 笔）** | $0 | **$2.0824064**（live2 账本持有预留） | 预留，不是支出；见 §3.2 |

修正后的总额（各分量取上界、保守相加；分量互不重叠，见 §4）：

- **下界（已知费用）：$12.1531821。**
- **条件情景上界（沿用 R3 条件性上界 $0.4398532）：$15.6306289**（= 12.1531821 + 0.4398532 + 0.9551872 + 2.0824064）。**编辑员已落盘的 $13.5482225 已不完整**：它的加法本身无误（12.1531821 + 0.4398532 + 0.9551872 = 13.5482225，已复核），但漏了 G3 $2.0824064。
- **严格结构上界（G1 改用 B1′ $8.5891717）：$23.7799474**（= 12.1531821 + 8.5891717 + 0.9551872 + 2.0824064）。
- **无假设上界（G1 改用平凡上界 $12.1305367）：$27.3213124**（= 12.1531821 + 12.1305367 + 0.9551872 + 2.0824064）。
- **最佳估计（点估计，仅此一定位）：约 $12.1545**（= 12.1531821 + 约 $0.0013）。它是依赖假设的点估计（G1 约 $0.0013、G2/G3 真实支出约 $0），**不得写成区间、不得写成已证实总额**。

## 1. 各分量从磁盘重算（逐项复核）

### 1.1 已知费用 $12.1531821：全部复现，无出入

| 分量 | 重算结果 | 来源与方法 |
|---|---|---|
| JSONL priced 合计 | **$12.1305367**（244,570 笔：openai 122,229 笔 / $12.1305367；deepseek 122,341 笔 / **$0**，非零 0 笔） | 流式扫描 `artifacts/W12/results/live3_runs.jsonl`（244,980 行），Decimal 求和；与 `live3_run.json` totals 一致 |
| 重跑首轮 | **$0.0196632**（249 笔：fresh 230 笔 $0.0156712；carried 19 笔 $0.0039920） | `artifacts/R3/attempt_ledger.csv` 按 `source=ledger_settlement_first_attempt` 求和；与 `attempt_reconciliation_summary.json` 一致 |
| 孤儿单次 | **$0.0029822**（51 笔：openai 42 笔；deepseek 9 笔 $0） | 同 CSV 按 `source=ledger_settlement_single_call` 求和 |
| 首轮+孤儿合计 | **$0.0226454**（= 0.0196632 + 0.0029822） | 加法复核；**正确 composition 是两项之和，不是“重跑首轮费用”** |
| 可恢复对账总额 | **$12.1531821**（= 12.1305367 + 0.0226454） | 与 `live3_run.json` `reconciled_total_cost_usd` 一致 |
| 末轮合计（核对用） | $0.0188922（249 笔）；549 行总计 $0.0415376；300 job（249 双行 + 51 单行） | CSV 求和复核；与 GPT R3 §3.1 独立复算一致 |

### 1.2 $0.4398532 的推导：算术复现，假设依赖成立（GPT R3 §3.2 的批评成立）

按 `artifacts/R3/build_attempt_ledger.py` 的 `winsum` 原算法逐字复现（末轮 `utc_time` 落在窗内即计入）：

| 簇 | 窗口（UTC 2026-11-28） | 作业 | 金额合计 |
|---|---|---|---|
| B：FD 崩溃恢复 | 17:22:35–17:35:15 | 13,914 笔（openai 6,635 / deepseek 7,279） | $0.4344490 |
| C：断网恢复 | 18:27:45–18:27:50 | 72 笔（openai 25 / deepseek 47） | $0.0018230 |
| A：live2 恢复 | 14:57:50–14:57:57 | 20 笔（openai 20 / deepseek 0） | $0.0035812 |
| **合计** | — | **14,006 笔** | **$0.4398532** |

加法复核：12.1531821 + 0.4398532 = **12.5930353**；再加 held 0.9551872 = **13.5482225**。两式算术无误。问题不在算术，在假设：$0.4398532 依赖“未识别同价重跑的末轮全部落在三个已识别簇时间窗内”，证据文件自身承认窗外重跑会低估（`attempt_reconciliation.md` §5.2）。因此它只能称**条件性上界**，不是严格 fail-closed 硬上界。编辑员已在各文件把 “fail-closed 上界”改为“条件性上界”（`attempt_reconciliation.md` §5.2 标题与 §5.4 表已改；§6 原文引文保留，以文件头 R4 订正为准）。

### 1.3 最佳估计约 $0.0013：算术复现，定位为依赖假设的点估计

按同一脚本公式重算（openai repeat 对 121,968 对、恰好相等 6,057 对）：同价概率 p = 0.0496605667…；stub 率 s = 0.1381526018…；受害 openai 作业 V ≈ 304.01；未识别 openai 同价重跑 ≈ **13.01 笔**；未识别 deepseek ≈ **56.15 次**（$0）；openai priced 均价 $0.0000992443…；缺口估计 = **$0.0012913323… ≈ $0.0013**；最佳估计总额 = 12.1531821 + 0.0012913323 = **$12.1544734… ≈ $12.1545**。敏感性：p 在 0.03–0.08 时缺口约 $0.00078–$0.00208（与 R3 的约 $0.0008–$0.0022 一致）。

依赖的假设（GPT R3 §3.2 已指出，本文件重申）：(i) repeat 间同价概率可代理崩溃重跑同价概率；(ii) 两供应商 stub 概率相同；(iii) deepseek 同价概率恒为 1（计价 `$0`）。**因此约 $0.0013 只是“缺口可能量级”的点估计，不是完整性证明；约 $12.1545 同理。**

### 1.4 410 条 unknown-cost 运行与 held $0.9551872：复现，并首次分解到每笔预留

- 410 次的构成（JSONL 重算）：**263 条 0 尝试 harness-error stub**（无 reservation_id）+ **147 条 transport_error 记录**（带 rid）。全部 410 条均为 fresh（carried 0 条）；按供应商：openai 261 / deepseek 149。
- held $0.9551872 的来源（`artifacts/W12/live3_costs.sqlite3` 只读重算）：reservation 合计 $1,323.7092352 − settlement $7.5485169 − release $1,315.2055311 = **$0.9551872**；held 非零预留 **53 笔**；与 `live3_run.json` / `live3_verdict.json` 一致。
- 预留定额（`relaypatch/bench/live.py` `worst_case_reserve_usd`，峰时价 × 固定 token 数）：openai **$0.0180224/次**、deepseek 官方 $0.0442368/次；live3 deepseek 臂预留一律 `$0`（反代免费）。53 × $0.0180224 = **$0.9551872**，恰好相等。
- held 的逐笔分解（首次算出）：147 条 transport rid 上持有 **$0.9011200**（50 笔 openai × $0.0180224；97 笔 deepseek $0）；另 **25 笔无结算预留**持有 **$0.0540672**（3 笔 openai × $0.0180224；22 笔 deepseek $0）——这 25 笔是账本中有预留、无结算、且 JSONL 中没有任何带该 rid 的记录：其中 22 笔的 key 在 JSONL 中是 0 尝试 stub，3 笔的 key 在 JSONL 中是两尝试 priced 记录（a1 transport_error、a2 成功，即 `attempts_per_run {2: 3}` 的 3 条）。三者合计 0.9011200 + 0.0540672 = **$0.9551872**，无余项。
- 含义：held 覆盖了全部 410 次 unknown-cost 运行中**有预留**的部分（147 transport rid + 25 笔无记录预留中的 3 笔 openai a1）；263 条 stub 中 241 条根本没有预留（异常发生在 reserve 之前，未产生调用，费用 $0）。held 是**最坏情况预留**，不是支出；真实支出 ∈ [0, 0.9551872]。

### 1.5 物理调用计数口径（“未识别调用”的定义，本文件统一口径）

真实物理调用总数恒等式（live3 样本口径）：

> JSONL attempts **244,720**（= 成功 244,570 + transport_error 150；含 3 次进程内 a2 重试）+ 已识别首轮 **249** + 孤儿单次 **51** + **U**（未识别同价首轮）+ **85**（live2 系未知首轮，§3.2）

其中 **U = U_openai + U_deepseek**：U 是“结算价恰好等于末轮价、因而在金额 join 中不可见的重跑首轮数”。U_openai 估计 ≈ 13.0 笔（美元缺口 ≈ $0.0013）；U_deepseek 估计 ≈ 56.1 次（美元缺口 $0，只增调用次数）。U 的精确计数**无法从磁盘确定**——这是同价重跑缺口的本质，也是 §2 必须用上界而非逐条计数的原因。deepseek 臂 122,341 笔 priced 全为 `$0`，其重跑在金额上恒不可见（`run_live3.py` 对 deepseek 一律 `priced = {"amount": "0"}`）。

## 2. 更严格的 fail-closed 上界：B1′ $8.5891717（可算出，但很松——如实报告）

### 2.1 结论

**能算出一个与时间窗无关的严格结构上界：B1′ = $8.5891717**（122,811 个候选末轮作业的 JSONL priced 金额之和）。它替代 $0.4398532 作为“严格”上界；$0.4398532 降级保留为**条件性上界**（仅在时间窗假设下成立）。但必须同时明说：**B1′ 非常松**——它假定 122,811 个候选末轮中**每一个**都藏着一次同价首轮，而最佳估计只有约 13 笔。从磁盘**算不出更紧的严格上界**（§2.4）。

### 2.2 方法（不依赖检测簇时间窗，只依赖 runner 的结构性质）

一个未识别同价重跑的末轮必须满足两条结构条件（均可从代码与磁盘验证）：

- **A1（进程先后）：末轮必在崩溃后重启的进程里。** `run_live3.py`：`settle_attempt` 先于 `append_record`（结算 675–717 行附近，落盘 827–846 行）；`load_resume_state`（1040–1092 行）只跳过 JSONL 已有 key 的作业，未记录的作业才在重启后重跑；`run_job` 每次进程重启后 `attempt_no` 归零、复用同一 `...-a1` rid（880–895 行）；进程内重试用新 rid `a2/a3`（磁盘上仅 3 条，且 JSONL 可见）。因此：跨进程重跑的末轮不可能出现在跑首轮的同一进程里；只能出现在之后的进程里。
- **A2（崩溃前夕 repeat）：首轮必是崩溃进程在崩溃前夕正在跑的 repeat。** 崩溃前夕正在跑的 repeat 可从磁盘直接观测（按分钟 repeat 混合 + stub/diff 的 repeat 分布），不需要假设末轮聚簇：
  - live2 guard trip（~14:25）+ 死锁杀进程（~14:40）：14:25 前 r2/r3 末轮分别止于 13:38:01 / 13:39:09，此后只剩 r1（至 14:25:34 的 233 笔为 trip 当分钟的 in-flight 收尾）；live2 62 个 conflict 重跑**全部是 r1**（openai 19 + deepseek 43）。故 live2 损失只可能是 r1。
  - live3 P1 FD 死亡（~17:21）：r1 末轮止于 17:01:37（deepseek 臂 r1 波次结束；openai r1 全是 carried，无 fresh）；此后只剩 r2（17:01–17:18:15）；263 条 stub **全部是 r2**（openai 211 / deepseek 52）；fresh diff 214 笔全是 r2。故 P1 损失只可能是 r2。
  - live3 P2 断网（~18:23）：r2 末轮止于 18:08:19，此后只剩 r3（18:08:22–18:23:55）；C 簇 diff 16 笔全是 r3。故 P2 损失只可能是 r3。
  - P3 跑完（至 19:08:11），无后续崩溃，无 P3 损失。
  - （注：双臂各跑各的波次——deepseek 臂 r1 16:35–17:01、r2 自 17:01；openai 臂 r2 自 17:05——故“P1 内 r1/r2 时间重叠”只是双臂并行，不是波次混杂；崩溃前夕的 repeat 判定以分钟混合为准，不受此影响。）

候选集 = {carried r1 末轮，utc ≥ 14:57:50Z（live2 resume1 启动）} ∪ {fresh P2 r2 末轮} ∪ {fresh P3 r3 末轮}：

| 候选集 | 作业数 | 金额合计 |
|---|---|---|
| carried r1 末轮 ≥ 14:57:50Z | 16,826 笔（openai；deepseek $0 计 0 笔） | $2.4130445 |
| fresh P2 r2 末轮（17:22–18:23） | 55,211 笔（openai 27,271 / deepseek 27,940） | $3.1556004 |
| fresh P3 r3 末轮（≥ 18:27） | 50,774 笔（openai 25,283 / deepseek 25,491） | $3.0205268 |
| **B1′ 合计** | **122,811 笔** | **$8.5891717** |

### 2.3 适用条件与假设依赖（必须随数字一起引用）

- B1′ 依赖 A1（代码结构）与 A2（崩溃前夕 repeat 的磁盘观测）。A2 是**经验性**的：它断言崩溃前夕未在跑的 repeat 没有静默损失——依据是 (i) 该 repeat 的末轮早已停止且全部已记录，(ii) 该 repeat 在该崩溃中检测到的 diff/stub 为 0，(iii) 静默损失只发生在落盘失败（EMFILE 退化期）或进程死亡瞬间（settle→append 窗口），而这两者都只影响当时在跑的作业。A2 比 R3 的时间窗假设弱得多（它不限定末轮落在几分钟的簇内，只限定 repeat），但它仍不是数学证明：若有极个别作业因调度异常在崩溃前夕之外丢失，B1′ 会低估。无法从磁盘排除这一可能，只能声明。
- B1′ 的排除项（经磁盘核实）：carried 末轮 < 14:57:50Z 共 25,180 笔、$1.7176584（其中 r1 24,004 笔 $1.6297519、r2 588 笔 $0.0443140、r3 588 笔 $0.0435925；均为 live2 首进程末轮，不可能是重跑末轮；其中 233 笔 $0.0333156 落在 14:25:00–14:25:34，为 guard trip 当分钟的 in-flight 收尾，仍属首进程）、fresh P1 全部末轮（59,462 笔，$0.3829751；首个 live3 进程；其 live2 系损失见 §3.2，不属于同价重跑口径）、fresh P2 r3 末轮（30,247 笔，$0.9861284；P2 的 r3 波次在 P1 崩溃之后开始，不可能是 P1 损失的重跑）、fresh P3 r2 末轮（0 笔，不存在）。
- 关键闭环核查（B1′ 不漏 live2 系 settled 首轮）：live2 账本 ledger-only settlement 为 **0 笔**——每一个 live2 结算 rid 都在 live2 JSONL priced 里。因此不存在“已结算、未记录、又在 live3 P1 重跑”的 live2 首轮（那种重跑会换 live3- rid，使 join 失效）；P1 末轮不可能是 settled live2 首轮的重跑。live2 未结算的首轮见 §3.2（另行按预留框住，不与 B1′ 重复计算）。

### 2.4 为什么算不出更紧的严格上界（以及两个更松的参照上界）

- 更紧的上界需要界定“崩溃前夕退化期内实际尝试过的作业数”。退化期的起止无法从磁盘精确界定：EMFILE 首次出现只以 stub 记录（17:17:30–17:18:15）与 stderr 进度行为间接可观测，而**无记录的落盘失败本身不留时间戳**；在退化期内尝试过的作业中，已记录的、stub 的、静默丢失的三类无法逐条区分。因此候选集无法缩小到“退化期内尝试过的作业”，只能放大到“重启后该 repeat 的全部末轮”。
- 参照上界（供 GPT 比较松紧度）：
  - **B1（不限 repeat，只限进程）：$10.0299032**（159,928 笔 = carried ≥14:57:50Z $2.8676476 + fresh P2 $4.1417288 + fresh P3 $3.0205268）。B1′ 在 B1 基础上再用 repeat 排除掉 $1.4407315（carried r2/r3 ≥14:57:50Z $0.4546031 + fresh P2 r3 $0.9861284）。
  - **B0（无假设平凡上界）：$12.1305367**（全部 244,570 笔 priced 之和，即假定每一个 priced 作业都有一次同价首轮）。B0 不依赖任何结构假设；B1′/B1 依赖 A1（+A2）。
- 处置：**$0.4398532 保留，但只能称“条件性上界”**（编辑员已改）；**B1′ $8.5891717 是本文件给出的严格结构上界**，与 $0.4398532 并列报告，适用条件见 §2.3；B0 $12.1305367 作为无假设参照列在附录，不进入主口径。

## 3. 另外两个缺口分量

### 3.1 G2：live3 unknown-cost（410 次）——上界 $0.9551872（已验证，见 §1.4）

真实支出 ∈ [0, 0.9551872]。held 是预留不是支出；CPAO partial。

### 3.2 G3：live2 系未知首轮（新发现）——上界 $2.0824064（85 笔）

**发现**：live2 账本有 **86 笔预留无结算**（reservation 90,943 笔 − settlement 90,857 笔），持有合计 **$2.1266432**。其中 85 笔属于 live3 样本作业在 live2 的**未知首轮**（live2 尝试过、从未完成、唯一完成记录在 live3 JSONL 里），其费用未知、只受 live2 预留约束；另 1 笔（$0.0442368）属于 live2 内已完成的作业，不计入 live3 缺口（见下）。

| 子项 | 笔数 | 上界 | 依据 |
|---|---|---|---|
| live2 账本中无记录（key 在 live2 JSONL 中完全不存在），job 在 live3 中以 fresh 记录完成 | 76 笔（openai r2 64 笔 $1.1534336；deepseek r1 12 笔 $0.5308416） | $1.6842752 | 预留：openai 64 × $0.0180224；deepseek 12 × $0.0442368；key 全部在 live3 JSONL 中（fresh） |
| live2 记录为 transport_error 失败（无 priced），job 在 live3 中完成 | 9 笔（deepseek r1，$0.0442368/笔） | $0.3981312 | live2 JSONL 9 条 failed deepseek 记录（R2 (f) §4 已确认的 9 条）；key 全部在 live3 JSONL 中 |
| **G3 合计（live3 口径）** | **85 笔** | **$2.0824064** | = 1.6842752 + 0.3981312 |

- **排除的 1 笔（已披露，不计入 G3）**：`live2-deepseek-S2405_date_filter_tz-B3_rule_reference-r1-a1`，预留 $0.0442368；其 a1 为 transport_error，a2 成功 priced $0.007292934（官方 DeepSeek），该作业**已在 live2 内完成**。live3 deepseek 臂按既定决定全部新跑（不继承 live2 deepseek 记录），故该 a1 费用属 live2，不属 live3 缺口。G3 严格口径因此是 85 笔 / $2.0824064，不是 86 笔 / $2.1266432。
- **归属边界（供 GPT 裁决）**：G3 计入 live3 总额的理由与已计入的 19 笔 carried diff（$0.0039920）一致——那些也是 live2 首轮、live3 末轮，且 R3/live3_run.json 的 reconciled 定义本来就把“live3 作业的首轮成本”算进来，不论结算落在哪个账本。区别仅在于这 85 笔的首轮**未结算、费用未知**，故只能按 live2 预留框住。与之相对、**不计入**的是 live2 内已完成的 deepseek 作业（live2 priced 合计 $18.406596886 中的 deepseek 部分）：那些作业在 live2 已有完成记录，live3 deepseek 臂是按新实验版本决定重跑的，不构成 live3 作业的“首轮”。
- **与 G1/G2 不重叠**：G3 的 rid 均无 live2 结算（故不在 $0.0196632 里）；其 live3 末轮是 fresh priced 记录（故不在 G1 的同价重跑口径里——G1 要求首轮已结算且与末轮同价）；其预留在 live2 账本（故不在 live3 held $0.9551872 里）。三者账本、rid 前缀（live2- vs live3-）、结算状态均不相交，可保守相加。
- **机制推断（标注为推断，非证明）**：64 笔 openai r2 应是在 live2 openai 臂 ~16:15 停止时在途被杀（预留已记、调用中途被杀、未结算、无记录），随后在 live3 P1 以 fresh 记录重跑；13 笔 deepseek r1（含排除的 1 笔）应是在 live2 guard trip ~14:25 / 死锁杀进程 ~14:40 时在途丢失。推断依据：repeat 与时间边界（§2.2 A2 的同一组观测）；精确丢失时刻磁盘上无记录。

## 4. 修正后的费用口径全文（报告编辑员直接采用的版本）

> **已知可恢复费用（下界）：$12.1531821**（list-price estimate；invoice unknown）= JSONL priced $12.1305367（244,570 笔；openai 122,229 笔，deepseek 122,341 笔 $0）+ 重跑首轮 $0.0196632（249 笔）+ 孤儿单次 $0.0029822（51 笔）。$0.0226454 = 重跑首轮 $0.0196632 + 孤儿单次 $0.0029822，不得再全部写成“重跑首轮费用”。
>
> **缺口分三部分单独报告，真实总额未完全测量，不得再把任何区间写成真实总费用区间：**
>
> 1. **同价重跑缺口（G1）：下界 $0；条件性上界 $0.4398532**（依赖“未检测重跑的末轮落在已检测簇时间窗内”的假设，不是严格硬上界）；**严格结构上界 $8.5891717**（122,811 个候选末轮的 JSONL 金额之和；候选集 = carried r1 末轮 ≥14:57:50Z $2.4130445 + fresh P2 r2 末轮 $3.1556004 + fresh P3 r3 末轮 $3.0205268；适用条件：末轮必在重启后的进程、首轮必是崩溃前夕正在跑的 repeat——见 `artifacts/R4/cost_interval.md` §2；无假设平凡上界 $12.1305367）；**最佳估计约 $0.0013**（约 13 笔 openai 同价重跑，另约 56 次 deepseek $0 重跑不产生美元缺口；依赖 repeat 间同价概率代理与两供应商相同 stub 概率等假设，仅为点估计）。
> 2. **live3 unknown-cost 缺口（G2）：410 次运行费用 unknown，下界 $0、上界 $0.9551872**（held 预留 = 53 笔 openai 预留 × $0.0180224；其中 147 条 transport rid 上 $0.9011200、另 25 笔无记录预留上 $0.0540672；预留不是支出；CPAO partial）。
> 3. **live2 系未知首轮缺口（G3）：85 笔，下界 $0、上界 $2.0824064**（live2 账本持有预留：64 笔 openai r2 $1.1534336 + 21 笔 deepseek r1 $0.9289728；预留不是支出；另 1 笔 live2 内已完成作业的 a1 $0.0442368 不计入，见 §3.2）。
>
> **修正后的总额：下界 $12.1531821；条件情景上界 $15.6306289**（= 12.1531821 + 0.4398532 + 0.9551872 + 2.0824064，仅在所述假设下成立，非已证实的真实上界；R3 的 $13.5482225 因漏计 G3 而不完整）；**严格结构上界 $23.7799474**（= 12.1531821 + 8.5891717 + 0.9551872 + 2.0824064）；**无假设上界 $27.3213124**（= 12.1531821 + 12.1305367 + 0.9551872 + 2.0824064）。**最佳估计约 $12.1545（点估计，探索性）**，前提是 G1 约 $0.0013 且 G2/G3 真实支出约 $0——该前提未经证实，不得把 $12.1545 写成已证实总额或区间。

## 5. 逐文件替换文本对照表（编辑员统一应用；本文件不直接改共享文件）

说明：(i) “当前旧文”按本文件写作时的磁盘文本抄录；编辑员在应用时若文件已被他人改动，以磁盘最新文本为准、按本表的新文精神改写。(ii) “编辑员已应用”指报告编辑员在并行 R4 改写中已落盘的内容，本表不再重复派发，只列出**本文件新增的待补改动**（主要是 G3 与 B1′，以及 §8/§9 的两处残留）。(iii) “原文照抄”引文块（冻结裁决记录 / R3 原文引用）一律不改写，以 R4 订正节为准——本表逐项注明。

### 5.1 `artifacts/W12/live3.md`

| # | 位置（当前旧文） | 新文（编辑员待补） | 状态 |
|---|---|---|---|
| L-1 | 费用节（“对账后实际总花费：$12.1531821 …（3）在上述假设下情景上界为 $13.5482225（= 12.1531821 + 0.4398532 + 0.9551872），仅为情景上界、非已证实的真实上界。真实总额未完全测量；最佳估计约 $12.1545（探索性）。”） | 在（2）后加（3）live2 系未知首轮缺口（G3）：85 笔，下界 $0、上界 $2.0824064（live2 账本持有预留；预留不是支出）；并把（3）原编号改为（4），改写为：“（4）情景上界（仅在上述假设下）：条件情景上界 $15.6306289（= 12.1531821 + 0.4398532 + 0.9551872 + 2.0824064）；严格结构上界 $23.7799474（同价缺口改用 B1′ $8.5891717）；无假设上界 $27.3213124（同价缺口改用 $12.1305367）。真实总额未完全测量；最佳估计约 $12.1545（点估计，探索性）。”同时在（1）同价缺口句后加：“严格结构上界 $8.5891717（见 `artifacts/R4/cost_interval.md` §2）。” | 待补（费用节其余部分编辑员已应用） |
| L-2 | 局限节“对账”条：“…另有同价重跑造成的不可恢复缺口 [$0, $0.4398532]；…” | 改为：“…另有三部分缺口：同价重跑缺口下界 $0、条件性上界 $0.4398532、严格结构上界 $8.5891717；live3 unknown-cost 缺口上界 $0.9551872（held）；live2 系未知首轮缺口上界 $2.0824064（live2 held）；…” | 待补 |
| L-3 | R4-04 节第 4 条：“情景上界（仅在上述假设下）：$13.5482225（= 12.1531821 + 0.4398532 + 0.9551872），非已证实的真实上界。” | 改为：“情景上界（仅在上述假设下）：条件情景上界 $15.6306289（= 12.1531821 + 0.4398532 + 0.9551872 + 2.0824064，含新增 G3）；严格结构上界 $23.7799474（G1 改用 B1′ $8.5891717）；无假设上界 $27.3213124（G1 改用 $12.1305367）。R4 初版的 $13.5482225 因漏计 G3 $2.0824064 而不完整，以此为准。”并在 R4-04 第 2 条后加 G3 条目（与 §4 口径全文一致）。 | 待补 |
| L-4 | R4-04 节“冻结记录原文残留的处理”段 | 在段末加：“另：本节的 $13.5482225 已由费用核算员复核为算术正确但分量不完整（漏 G3），以本文件费用节与 `artifacts/R4/cost_interval.md` §4 的 $15.6306289 / $23.7799474 为准。” | 待补 |
| L-5 | 首行 verdict reason 引文（“…first-attempt costs of re-attempted jobs 0.0226454…”） | **不改写**（冻结裁决记录原文；编辑员 R4-04 已注明以订正为准）。$0.0226454 的拆分以费用节与 R4-04 为准。 | 已处置（不改） |
| L-6 | R3-04 节 §6 原文引文（“…真实总额落在 [$12.1531821, $12.5930353]…”） | **不改写**（R3 原文引文；编辑员已在 R4-04 注明以订正为准）。 | 已处置（不改） |
| L-7 | 第 7 行严格读法说明（harness-error 任务单位规则句） | **不改写正文**。正确口径见 R4-07（harness-error 计入分母作失败；符合排除口径的是 S2a）。本行是 GPT 已接受的判断调用 (a) 覆盖规则表述，不是“排除说明”；S0 行为见第 73 行与 R4-07。 | 已处置（见 §5.5） |

### 5.2 `artifacts/W13/report.json`（经 `relaypatch/relaypatch/report.py` 生成器重建；改生成器后重建并重跑验证器）

| # | 位置（当前旧文） | 新文（编辑员待补） | 状态 |
|---|---|---|---|
| J-1 | `limitations[1]`（Invoice cost is unknown…）“…(2) the same-price re-run gap, a conditional estimate — lower bound $0, conditional upper bound $0.4398532, best estimate about $0.0013 (…); (3) a further unknown-cost gap: 410 runs never got usage, held reservations $0.9551872 (a reservation, not spend). Under those stated assumptions only, a scenario upper bound is $13.5482225 (= 12.1531821 + 0.4398532 + 0.9551872), not a proven true bound. Best estimate about $12.1545 (exploratory).…” | 在 (2) 后加：“; the strict structural upper bound is $8.5891717 (see artifacts/R4/cost_interval.md §2)”; 把 (3) 改为 “(3) a further unknown-cost gap: 410 runs never got usage, held reservations $0.9551872 (a reservation, not spend); (4) a live2-lineage unknown first-attempt gap: 85 runs, held reservations $2.0824064 in the live2 ledger (a reservation, not spend)”; 把情景上界句改为：“Under those stated assumptions only, a conditional scenario upper bound is $15.6306289 (= 12.1531821 + 0.4398532 + 0.9551872 + 2.0824064); the strict structural upper bound is $23.7799474 (same-price gap at $8.5891717); the assumption-free upper bound is $27.3213124 — none is a proven true bound. Best estimate about $12.1545 (exploratory point estimate only).” | 待补（limitations[1] 其余部分编辑员已应用；注意 report.json 由 report.py 生成，须同步改生成器，见 J-4） |
| J-2 | `limitations[5]`（Judgment calls, R4 status…）“…(b) the ledger reconciliation … with a same-price gap, conditional upper bound $0.4398532, best estimate about $0.0013 — R3 verdict: known-cost recovery ACCEPTED, the complete interval NOT ACCEPTED AS COMPLETE; the fee wording was restated in R4 (recoverable lower bound $12.1531821 reported separately from the gap estimates and the 410 unknown-cost runs, held $0.9551872);…” | 在 “…held $0.9551872)” 后加：“, plus a newly found live2-lineage unknown first-attempt gap of 85 runs, held $2.0824064 (see artifacts/R4/cost_interval.md §3.2); the conditional scenario upper bound is $15.6306289 and the strict structural upper bound is $23.7799474 (the earlier $13.5482225 omitted the live2-lineage gap)”; 并在 (b) 句中 “conditional upper bound $0.4398532” 后加 “(strict structural upper bound $8.5891717)”。 | 待补 |
| J-3 | `verdict.reason`（“…first-attempt costs of re-attempted jobs 0.0226454…”） | **不改写冻结原文**；R6 更正（2026-11-29）：报告侧 `report.json` / `report.html` 的 `verdict.reason` 已改为正确拆分（重跑首轮 $0.0196632 + 孤儿单次 $0.0029822），见 `artifacts/R6/p2_r5_01_fix.md`；冻结的 `live3_run.json` 原文未改写。 | 已处置（冻结不改；报告侧 R6 已修） |
| J-4 | `relaypatch/relaypatch/report.py`（生成器）：limitations 费用条（约 585–600 行）与 judgment 条（约 690 行）仍写 $13.5482225 / 条件性上界 $0.4398532（无 B1′、无 G3） | 按 J-1/J-2 的新文同步改写生成器字符串，然后重建 `report.json` 与 `relaypatch/examples/report.html` 并重跑验证器（编辑员已走通过的流程：验证器 15/15）。`report.html` 第 95/99 行随重建同步。`relaypatch/build/lib/relaypatch/report.py` 为陈旧构建产物，须与源码同步或标注不作发行依据（编辑员定夺）。 | 待补 |
| J-5 | `report.json` 的 `reconciled_unit` | 已是正确拆分（“JSONL priced sum + re-run first-attempt costs $0.0196632 + single-call orphan settlements $0.0029822”），**无需再改**。 | 已应用 |

### 5.3 `artifacts/R3/attempt_reconciliation.md`

| # | 位置（当前旧文） | 新文（编辑员待补） | 状态 |
|---|---|---|---|
| A-1 | 文件头 R4 订正第 1 条（“…情景上界也应为 $13.5482225（= 12.1531821 + 0.4398532 + 0.9551872）…”与三部分口径） | 改为四部分口径（与 §4 一致）：在 (3) 后加 “(4) live2 系未知首轮缺口（R4 费用核算新发现）：85 笔，下界 $0、上界 $2.0824064（live2 账本持有预留；预留不是支出）”；把情景上界句改为：“条件情景上界 $15.6306289（= 12.1531821 + 0.4398532 + 0.9551872 + 2.0824064）；严格结构上界 $23.7799474（G1 改用 B1′ $8.5891717，见 `artifacts/R4/cost_interval.md` §2）；无假设上界 $27.3213124。” | 待补 |
| A-2 | 文件头 R4 订正第 2 条（“…本文件 §5.2 标题与 §5.4 表格已按此改写；§6 原文引文不改写，以本节为准。”） | 在句末加：“§5.2 的条件性上界之外，R4 费用核算另给出严格结构上界 B1′ $8.5891717（见 `artifacts/R4/cost_interval.md` §2），与本文件的 $0.4398532 并列。” | 待补 |
| A-3 | §5.4 缺口总表（第 137–140 行，含“条件性上界 $0.4398532”“情景上界 $13.5482225”“真实总额 未完全测量；可恢复下界 $12.1531821；最佳估计约 $12.1545”） | 增加行：“| 严格结构上界 B1′（R4 新增） | $8.5891717（122,811 候选末轮；见 `artifacts/R4/cost_interval.md` §2） |”；增加行：“| live2 系未知首轮缺口 G3（R4 新增） | 下界 $0 / 上界 $2.0824064（85 笔） |”；把“情景上界”行改为：“| 条件情景上界（R4 修正） | $15.6306289（= 12.1531821 + 0.4398532 + 0.9551872 + 2.0824064；原 $13.5482225 漏计 G3） |”；增加行：“| 严格结构总额上界（R4 新增） | $23.7799474（G1 改用 B1′） |”。 | 待补 |
| A-4 | §8 数字总表（第 180–181 行，仍为旧文）：“| 不可恢复缺口 | 下界 $0 / 上界 $0.4398532 / 最佳估计约 $0.0013 |”“| 真实总额区间 | [$12.1531821, $12.5930353]；最佳估计约 $12.1545 |” | 改为：“| 不可恢复缺口 G1（同价重跑） | 下界 $0 / 条件性上界 $0.4398532 / 严格结构上界 $8.5891717 / 最佳估计约 $0.0013 |”“| 真实总额 | 未完全测量；可恢复下界 $12.1531821；条件情景上界 $15.6306289；严格结构上界 $23.7799474；最佳估计约 $12.1545（点估计，探索性） |”；并加行：“| live2 系未知首轮缺口 G3 | 下界 $0 / 上界 $2.0824064（85 笔） |”“| live3 unknown-cost 缺口 G2 | 下界 $0 / 上界 $0.9551872（410 次，held） |”。 | 待补（编辑员称 §5.2/§5.4 已改，但 §8 表仍为旧文，本文件核实） |
| A-5 | §9 第 3 条（“…只能给出区间 [$0, $0.4398532] 与最佳估计 ~$0.0013。上界依赖‘未检测重跑末轮落在已检测簇时间窗内’…”） | 改为：“同价重跑的条数与金额无法逐条确定：条件性区间 [$0, $0.4398532]（依赖时间窗假设）；严格结构上界 $8.5891717（见 `artifacts/R4/cost_interval.md` §2）；最佳估计 ~$0.0013（点估计）。” | 待补 |
| A-6 | §9 第 6 条（“410 笔 unknown-cost 运行的 held 预留 $0.9551872（R2 (f) §4–§5）不在本次任务范围内，未重算，沿用 R2 结论。”） | 改为：“410 笔 unknown-cost 运行的 held 预留 $0.9551872 已由 R4 费用核算从磁盘重算复核（live3 账本：reservation $1,323.7092352 − settlement $7.5485169 − release $1,315.2055311；53 笔 openai 预留 × $0.0180224；分解见 `artifacts/R4/cost_interval.md` §1.4）。另新增 live2 系未知首轮缺口 G3（85 笔，上界 $2.0824064），见该文件 §3.2。” | 待补（该条“未重算”已过期） |
| A-7 | §6 原文引文（第 148 行，“…真实总额落在 [$12.1531821, $12.5930353]…”） | **不改写**（R3 原文引文；文件头 R4 订正第 150 行 R4 注已注明以订正为准）。 | 已处置（不改） |
| A-8 | §0 第 3 条、§1“首轮+孤儿合计 $0.0226454” | 编辑员已改写（§0 称区间句以文件头 R4 订正为准；§1 已写拆分），**无需再改**。 | 已应用 |

### 5.4 `artifacts/R1/review_package.md`

| # | 位置（当前旧文） | 新文（编辑员待补） | 状态 |
|---|---|---|---|
| R-1 | 第 19 行 (b) 小结（“…真实总额未完全测量（R4 订正：上句区间已撤回；另有 410 次运行费用 unknown，持有 $0.9551872；情景上界 $13.5482225 仅在假设下成立；最佳估计约 $12.1545 为探索性）。…”） | 把“情景上界 $13.5482225 仅在假设下成立”改为“条件情景上界 $15.6306289、严格结构上界 $23.7799474 仅在所述假设下成立（原 $13.5482225 漏计 live2 系缺口 G3 $2.0824064）；同价缺口另有严格结构上界 $8.5891717”。 | 待补 |
| R-2 | R4-04 节费用口径段（“…(3) 410 次运行费用 unknown，持有预留 $0.9551872（预留不是支出）。情景上界（仅在上述假设下）$13.5482225。…”） | 改为四部分口径（与 §4 一致）：加 (4) live2 系未知首轮缺口 85 笔、上界 $2.0824064；情景上界改为“条件情景上界 $15.6306289；严格结构上界 $23.7799474；无假设上界 $27.3213124”。 | 待补 |
| R-3 | R4-04 节旧措辞清理表（第 129 行“真实总额落在…”行） | 在“处理”栏末加：“另：R4 费用核算新增 G3（85 笔，$2.0824064）与 B1′（$8.5891717），条件情景上界修正为 $15.6306289、严格结构上界 $23.7799474，见 `artifacts/R4/cost_interval.md` §5。” | 待补 |
| R-4 | 第 71 行 R3 送审问题 (b)（历史送审问题原文，含“缺口上下界 [$0, $0.4398532]”） | **不改写**（历史送审记录；R4-04 为准）。 | 已处置（不改） |
| R-5 | 第 48/50 行 R3 (b) 节 §6 引文（冻结引用） | **不改写**（R3 原文引用；本文件 (b) 节与 R4-04 已用删除线/订正覆盖——编辑员已应用）。 | 已处置（不改） |
| R-6 | 第 284–285、322、332、467、470 行 (b) 节与核对清单（$0.0226454 拆分） | 编辑员已用删除线订正为拆分（重跑首轮 $0.0196632 + 孤儿单次 $0.0029822），**无需再改**。 | 已应用 |

### 5.5 harness-error 排除措辞（补充任务②的扫查结果）

扫查范围：`attempt_reconciliation.md`、`live3.md`、`report.json`、`review_package.md`、`live3_run.json`、`live3_verdict.json`、`relaypatch/relaypatch/report.py`、`relaypatch/examples/report.html`（grep `excluded|不计入|被排除|排除` 全文）。

**正确口径（全文统一）：harness-error 计入分母作失败（S0，冻结代码实际行为：263 条记录带 `task_passed=False`，R2 sensitivity.md S2b 证实与 S0 差值完全相同）；符合排除口径的只有 R2 敏感性 S2a（把 263 条从每任务分母中剔除重算，三组均值差变化 ≤ 0.025pp，裁决不变）。**

| # | 位置（当前旧文） | 处置与新文（编辑员待补） | 状态 |
|---|---|---|---|
| H-1 | `review_package.md` 第 296 行节标题：“### 判断调用 (a)：263 条 harness-error 记录的排除”；第 305–306 行：“任务单位读法是对 §6/§8 加预注册排除规则的解释，不是 §6 的逐字条文。”；第 431 行 R1 终审问题 (a)（“…按任务单位规则排除是否成立…”） | **标题与问题句不改写**（R1/R2/R3 历史记录；编辑员 R4-04 清理表已 disposition：正确口径见该表 harness 行；(a) 节正文 R3 已按正确口径订正，第 337–338 行已写明旧说法不准确）。若编辑员愿加注，可在第 296 行标题下加一句：“（标题沿用 R1 旧措辞；正确口径：harness-error 计入分母作失败，排除口径仅 S2a——见 R4-04 清理表。）” | 已处置（历史标题保留 + 已有订正；加注可选） |
| H-2 | `live3.md` 第 7 行严格读法说明；`live3_run.json` 第 280811 行 `excluded_notes`（“a run is excluded only if the harness itself errors…”）与第 280836 行 `strict_reading_note`（“…harness-error runs excluded and listed…”）；`report.json` 第 38 行 `strict_reading_note`（同文） | **均不改写**（冻结记录原文；编辑员 live3.md R4-07 已注明“措辞以本节为准，不改写冻结记录”）。正确口径以 live3.md R4-07 与 report.json failures note（第 249 行，已是正确口径）为准。 | 已处置（不改） |
| H-3 | `relaypatch/relaypatch/report.py` 第 80–95 行 `collect_failures` docstring（“a run is excluded only if the harness itself errors…”）与 `live3_run.json` 的 `excluded_samples` 键名 | **生成器注释与键名不改**（冻结口径的来源；改键名会破坏既有引用）。编辑员如改报告文本，以 live3.md R4-07 为准；代码注释如需澄清可加一句：“（注：‘excluded’指列入 excluded_samples 清单并计入分母作失败，不是剔除；排除重算仅 S2a。）”——由编辑员定夺是否加注。 | 待编辑员定夺（可选加注） |
| H-4 | `report.json` 各处 `cpao_unit`：“USD per qualified result (partial: unknown-cost runs excluded)”（×7） | **不改**。此处的 excluded 指 CPAO 分母排除费用 unknown 的运行（费用未知无法计入），与 harness-error 口径无关；措辞正确。 | 不改（已核实无误） |
| H-5 | `attempt_reconciliation.md` 中的 harness-error 表述（§2 孤儿定性、§8 “零尝试 stub 记录 263 条”） | **不改**。均为事实陈述（stub 记录的成因与定性），不含“排除”主张。 | 不改（已核实无误） |

### 5.6 其他须同步的文件（编辑员注意）

- `artifacts/W12/results/live3_run.json` / `live3_verdict.json`：`reason` 字段为冻结记录原文（“first-attempt costs of re-attempted jobs 0.0226454”），**不改写**；但 `live3_run.json` 的 `ledger_check.reconciliation`（`first_attempt_costs_usd: "0.0226454"`、`re_attempted_jobs: 300`）沿用 R2 旧分类（300 个重跑作业）——编辑员定夺是否在 R4 加注拆分字段（本文件建议：不改历史 JSON 值，在 `live3.md` R4-04 与本文件 §1 注明 300 = 249 真重跑 + 51 单次调用、$0.0226454 = $0.0196632 + $0.0029822）。
- `artifacts/R2/evidence_f_reconciliation.md` §2/§5：R2 历史证据，**不改写**；其 “300 个重跑作业”与“首轮成本 $0.0226454”以 R3 `attempt_reconciliation.md` §7① 与本文件 §1 为准。
- `artifacts/R3/attempt_reconciliation_summary.json`：机器可读汇总仍载 `corrected_total_range_usd: ["12.1531821", "12.5930353"]` 与 `fail_closed_upper_bound_usd: "0.4398532"`——**该文件是 R3 冻结产物，不改写**；R4 口径以本文件为准，编辑员如需机器可读版可由本文件 §4 生成新 JSON（本文件未生成，由编辑员定夺）。
- `tasks/NEXT_ACTION.md` / `tasks/progress.json`：主协调员代写（本工作员写不了），此处不列替换文本；建议主协调员把 G3 与 B1′、修正后上界 $15.6306289 / $23.7799474 同步进去。

## 6. 未解决的缺口（明确列出）

1. **249 个首轮调用与 51 个孤儿调用的身份永久缺失**（request_id、精确时间、usage；磁盘上无来源可补）。不影响金额，但任何逐条还原首轮身份的说法均无依据。
2. **同价重跑的精确条数与金额无法逐条确定**：只能给出下界 $0、条件性上界 $0.4398532、严格结构上界 $8.5891717、无假设上界 $12.1305367、最佳估计约 $0.0013。B1′ 仍非常松（候选 122,811 笔 vs 估计约 13 笔）；更紧的严格上界算不出（§2.4）。
3. **deepseek 重跑总数无法从金额确定**：估计约 65 次受害调用（9 已见孤儿 + 约 56 未见），金额影响 $0，调用次数缺口本身不可精确核实。
4. **G2/G3 的真实支出未知**：held/预留只是最坏情况上界；真实支出 ∈ [0, 上界]，无发票可核对。最佳估计约 $12.1545 的前提（G2/G3 真实支出约 $0）未经证实。
5. **G3 的归属边界待 GPT 裁决**：85 笔 live2 首轮计入 live3 缺口的理由与已计入的 19 笔 carried diff 一致（§3.2），但“live2 未完成作业的首轮属 live3”这一界定本身可由 GPT 推翻；若推翻，条件情景上界退回 $13.5482225、严格结构上界退回 $21.6975410（= 12.1531821 + 8.5891717 + 0.9551872）。
6. **live2 自身的同价重跑缺口未评估**：live2 未携带的 43 笔 deepseek 重跑（账本 $0.098064828）与其未识别同价重跑属于 live2 自身范围，不在本文件口径内；live2 全部 priced $18.406596886 亦不计入 live3 总额（live3 deepseek 臂按决定重跑，见 §3.2）。
7. **B1′ 的 A2 假设是经验性的**（§2.3）：崩溃前夕 repeat 的磁盘观测支撑它，但不是数学证明；若有极个别作业在崩溃前夕之外静默丢失，B1′ 会低估。无法从磁盘排除，只能声明。
8. **本文件写作时共享文件正被并行改写**：§5 对照表以写作时的磁盘文本为准；编辑员应用时须以最新磁盘文本复核，数字以本文件 §1–§3（及 `cost_recompute.json` / `cost_recompute2.json`）为准。

## 附录：重算方法与复现命令

```bash
cd ~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff
python3 artifacts/R4/recompute_cost_interval.py   # 只读；写 artifacts/R4/cost_recompute.json
python3 artifacts/R4/recompute_cost_interval2.py  # 只读；写 artifacts/R4/cost_recompute2.json
python3 artifacts/R4/recompute_cost_interval3.py  # 只读流式；按分钟 repeat 混合（输出 recompute3_stdout.log）
python3 artifacts/R4/recompute_cost_interval4.py  # 只读；live2 77 笔形态核查（输出 recompute4_stdout.log）
# 独立核对 CSV（与 R3 §10 相同）：
python3 -c "import csv; from decimal import Decimal; rows=list(csv.DictReader(open('artifacts/R3/attempt_ledger.csv'))); print(len(rows), sum(Decimal(r['amount_usd']) for r in rows if r['source']=='ledger_settlement_first_attempt'), sum(Decimal(r['amount_usd']) for r in rows if r['source']=='jsonl_final_attempt'), sum(Decimal(r['amount_usd']) for r in rows if r['source']=='ledger_settlement_single_call'))"
# 期望：549 行；0.0196632；0.0188922；0.0029822
# 独立核对 held：
python3 -c "print(53 * 0.0180224)"  # 期望 0.9551872（Decimal 精确值以脚本为准，此处仅量级核对）
```

核对要点：JSONL 扫描为流式（不 whole-file 读入）；SQLite 一律 `file:...?mode=ro`；金额一律 Decimal；`winsum` 与 R3 `build_attempt_ledger.py` 同算法；B1′ 候选集定义见 §2.2；G3 的 85 笔以 live2 账本无结算预留 + key 在 live3 JSONL 中为准（其中 76 笔在 live2 JSONL 中无记录、9 笔为 live2 failed 记录；另 1 笔已完成记录的 a1 已排除并披露）。
