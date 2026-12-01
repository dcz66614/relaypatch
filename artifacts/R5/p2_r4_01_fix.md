# RelayPatch R5：P2-R4-01 三处修复（修复前后对照）

- 工作目录：`~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`（以下路径均为相对路径）
- 方法：全部离线、零模型调用、未重跑任何实验；所有数字以磁盘重算为准（费用重算见 `artifacts/R5/cost_interval_r5.md`）。
- 本文件记录 GPT R4 §7 指出的三处不一致的逐项修复（含来源定位、修复前后对照、残留说明）。验证器新增检查与回归测试见 §3。

## 1. 修复 (a)：harness-error 的 strict-reading note 仍写旧说法

### 1.1 来源定位（逐层追踪）

| 层 | 位置 | 内容 |
|---|---|---|
| 生成器（源头） | `artifacts/W12/make_live3_results.py:957-960` | `"stated rule instead (harness-error runs excluded and listed; "`——旧字符串的字面来源 |
| 冻结聚合文件 | `artifacts/W12/results/live3_run.json:280836`（`verdict.strict_reading_note`） | 旧文原样落盘；同文件 `failures.note`（第 280811 行附近）已是正确表述 |
| 报告构建器（报告的源头） | `relaypatch/relaypatch/report.py:541`（旧） | `"strict_reading_note": verdict["strict_reading_note"]`——原样复制冻结 note |
| 报告 | `artifacts/W13/report.json:38`（旧） | 旧文；与同文件第 255 行 failures note 直接矛盾 |
| 报告页 | `relaypatch/examples/report.html`（旧，第 103 行附近） | 旧文（由构建器渲染） |

旧文与正确表述的矛盾（GPT R4 §7.1）：旧文称 “harness-error runs excluded and listed”，而同一报告的 failures note（report.json 第 255 行，R4 已是正确口径）称 “the 263 harness-error runs are listed in excluded_samples and counted in the denominator as failures (S0 …; S2a is the from-denominator-excluded sensitivity recomputation …)”。

### 1.2 修复前后对照

**修复前（report.json:38，冻结记录原文）：**

> Under the live2 script's literal code shorthand (`not harness_errors`), any harness error voids coverage and the verdict would be INCONCLUSIVE. This aggregation follows the stated rule instead (harness-error runs excluded and listed; coverage breaks only if a task-condition is left unmeasured). A reviewer may overrule this call; the numbers for the strict reading are in this record.

**修复后（report.json:38，重建后；report.html 第 103 行同步）：**

> Under the live2 script's literal code shorthand (`not harness_errors`), any harness error voids coverage and the verdict would be INCONCLUSIVE. This aggregation follows the stated rule instead (the 263 harness-error runs are listed in excluded_samples and counted in the denominator as failures under S0; the from-denominator-excluded recomputation is S2a only, changing the three mean differences by at most 0.025pp; coverage breaks only if a task-condition is left unmeasured). A reviewer may overrule this call; the numbers for the strict reading are in this record.

**改动位置（报告的源头）：** `relaypatch/relaypatch/report.py` 新增 `CORRECTED_STRICT_READING_NOTE` 常量，`build_report()` 中 `verdict.strict_reading_note` 改为该修正文本，不再原样复制冻结 note；注释写明冻结文件仍保留旧文的原因。随后用 `python3 artifacts/W13/build_report.py` 重建 `report.json` 与 `report.html`（重建后 SHA-256：report.json `6b81a94a5c0110b5cc5b17a01ad9850f23da149b38d0f0829a57f454a0b1d18f`；report.html `95897106b79b0d31148b0610d28b9ca6cad9c867b7ea7deba32c004e59bb896b`）。

### 1.3 核对

- `report.json` 与 `report.html` 全文：**“harness-error runs excluded and listed” 0 命中**（grep 实测）。
- `cpao_unit` 里的 **“unknown-cost runs excluded”未动**（report.json `cpao_unit` / HTML 费用段仍有该表述；它是“费用 unknown 的运行不计入 CPAO 分母”的正确表述，与 harness-error 口径无关）。
- `failures.note`（S0 计入分母作失败；S2a 排除重算，变化 ≤0.025pp）未改，与修正后的 note 一致。
- `live3.md` 全文仍有 2 处 “excluded and listed” 字面出现，**均为对旧文的显式引用，不是现行主张**：R4-07 节（“冻结记录中的 `excluded_samples` 键名与 `strict_reading_note` 的 ‘excluded and listed’ 为冻结原文”）与 R5-03 节（记录本次修复对象）。验证器只对 report.json / report.html 断言旧短语 absent，范围正确。

### 1.4 残留（必须如实说明，不得谎称已修）

**冻结文件未改写**：`artifacts/W12/make_live3_results.py:957-960` 与 `artifacts/W12/results/live3_run.json:280836` 不在 R5 文件归属内，未改动，仍保留旧文作为冻结记录。后果：任何直接读冻结 `live3_run.json` 的 `strict_reading_note` 的人仍会看到旧说法；报告侧（report.json / report.html）已是正确表述。若终审要求冻结文件本身也改，需主协调员另行授权（改写冻结聚合文件与生成器，并重新冻结 SHA 清单）；R5 不擅自改写。`live3_verdict.json` 不含 `strict_reading_note` 字段，无此残留。

## 2. 修复 (b)：release_decision.md R4 决定部分仍写旧上界 $13.5482225

### 2.1 修复前后对照

**修复前（“决定（R4 改写）”费用条）：**

> 费用口径（R4）：$12.1531821 是可恢复下界……情景上界 $13.5482225 仅在假设下成立。

**修复后（同一条，改为 R5 口径）：**

> 费用口径（R5，按 GPT R4 §2 分拆 G3）：$12.1531821 是可恢复下界（JSONL priced $12.1305367 + 重跑首轮 $0.0196632 + 孤儿单次 $0.0029822）；真实总额未完全测量（同价重跑缺口下界 $0、条件性时间窗上界 $0.4398532、依赖 A1/A2 的结构性上界 $8.5891717、最佳估计约 $0.0013；另有 410 次运行费用 unknown，持有 $0.9551872；G3 分拆：64 笔 OpenAI $1.1534336 计入 live3 lineage，21 笔 DeepSeek $0.9289728 归属 live2；情景上界：条件 $14.7016561、严格结构 $22.8509746、无假设 $26.3923396，仅在假设下成立；若 G3 分拆被推翻则回退为条件 $13.5482225、严格结构 $21.6975410）。

同文件“局限与待办”费用条同步改为 R5 口径（条件 $14.7016561、严格结构 $22.8509746、无假设 $26.3923396）；文件顶部新增 “R5 更新”一节（R4 数字已取代的声明 + P2-R4-01 已修 + W11 状态）。“R4 更新”历史节保留不动（R4 当时的记录）。

核对：`release_decision.md` 中 `$13.5482225` / `$21.6975410` 仅出现在含“回退”二字的行内（验证器断言）；`$15.6306289` / `$23.7799474` / `$27.3213124` 不再作为 live3 口径出现。

## 3. 修复 (c)：历史验收表核心负例 9/9 → 10/10；W11 状态按本轮实际完成情况写

### 3.1 核心负例 9/9 → 10/10

**修复前（验收表）：**

> | 核心负例 | 9/9 通过（缺失请求键、未知供应商、401/429 映射、stale delta、重复 offer/ack 幂等、错误答案 fail-closed、旧 epoch 收据、未知 revision、invoke_native Unsupported） |

**修复后：**

> | 核心负例 | 10/10 通过（缺失请求键、未知供应商、401 不重试、429 限流重试、stale delta、重复 offer/ack 幂等、错误答案 fail-closed、旧 epoch 收据、未知 revision、invoke_native Unsupported） |

**误计来源（磁盘实测）：** `artifacts/W14/release_candidate/negative_cases.json` 实测含 **10 个 case、全部通过**（`all_passed: true`）：`validate_request_missing_model`、`adapter_config_unknown_provider`、`map_error_401_authentication_no_retry`、`map_error_429_rate_limited_retry`、`stale_delta_rejected`、`duplicate_offer_ack_idempotent`、`complete_wrong_answer_fails_closed`、`stale_receiver_epoch_rejected`、`unknown_revision_stays_unknown`、`invoke_native_unsupported`。原表把 401 与 429 两个独立 case 并成一项“401/429 映射”，故误计为 9/9（R2 证据 (i) D-I1 已认定；GPT R2 已修正为 10/10；GPT R4 §7.3 再次指出）。

### 3.2 W11 状态（按本轮实际完成情况）

**R5 本轮磁盘核查结果：WB 终报未见。** 本工作员在工作目录内未找到 WB（W11 补齐工作员）的终报或新的 W11 证据文件；R4 的 `artifacts/R4/w11_sandbox.md`（§局限）仍写：沙箱只隔离网络，不隔离文件系统；无 mount namespace、无 seccomp、无资源限制；分离守护进程仍可存活。因此按任务要求如实写，**不得提前写成已完成**：

**修复后（release_decision.md 顶部 R5 一节 + “决定”一节 W11 句 + “局限与待办”W11 条，三处一致）：**

（2026-11-29 W11 同步更新：WB 已完成并落盘证据 `artifacts/R5/w11_execution_safety.md`；下文引文已按新状态改写，旧文逐字见 `artifacts/R5/w11_status_update.md` §1。本节首段为 WCD 当轮磁盘核查的历史记录，不改写。）

> 网络命名空间隔离已实现（R4，`unshare -U -r -n`；网络逃逸子问题 P1-R2-03_NETWORK_ESCAPE 已关闭）；**文件访问限制、资源限制、进程树终止三项均已实现**（WB，证据 `artifacts/R5/w11_execution_safety.md`：文件访问 mount cover、资源限制 CPU 120 s / 地址空间 2 GiB / 进程数 256 / 文件描述符 256、超时终止整个进程树，均已实测）。按 GPT R4 §3.3 定性，本实现为“具有内核网络隔离的受限执行环境”，不是完整操作系统沙箱。剩余局限：具名路径遮盖非完整文件系统、非 root degraded 档只有网络隔离、无 seccomp/cgroups。R4 清单第 2 项（W11）就此关闭；整体发行仍待 R5 终审。

若 WB 后续完成并落盘证据，须由 WB 或同步工作员更新本文件三处 W11 表述，并同步更新验证器 `negative_examples_and_w11_status` 检查（该检查当前断言“仍待补”在场；WB 完成后须改为断言三项已完成及其证据引用）。

（2026-11-29 W11 同步更新：上段指示已执行——本文件三处 W11 表述（§3.2 引文、本表第 18 行、§6 R5-5）已改写为已完成态，验证器检查已改为断言三项已完成及其证据引用，见 `artifacts/R5/w11_status_update.md`。）

## 4. 验证器新增检查与回归测试

`artifacts/W13/validate_report.py` 新增 3 项检查（原有 15 项不动）：

| # | 检查名 | 断言内容 |
|---|---|---|
| 16 | `strict_reading_note_consistent` | report `strict_reading_note` 与 failures note 均含“counted in the denominator as failures”与“S2a”；旧短语在 report.json 与 HTML 中 0 命中；HTML 仍含 cpao 的“unknown-cost runs excluded” |
| 17 | `upper_bounds_consistent_across_files` | R5 三组上界与分拆金额在 report 费用 limitation、live3.md 费用节、release_decision.md 中一致；R4 数字不在 report 费用 limitation 中作为 live3 总额出现；$13.5482225 / $21.6975410 只出现在含“回退”/“fallback”的行内；judgment limitation 含 R5 上界 |
| 18 | `negative_examples_and_w11_status` | release_decision.md 含“10/10 通过”、不含“9/9 通过”；含“网络命名空间隔离已实现”与“文件访问 / 资源限制 / 进程树 / 三项均已实现”与证据引用 `w11_execution_safety.md`；不含“仍待补”（2026-11-29 W11 同步更新，旧断言“仍待补在场”已取代，见 `artifacts/R5/w11_status_update.md`） |

`relaypatch/tests/test_report.py` 新增 `TestR5Fixes`（2 个测试）：(i) 构建器以修正 note 替代冻结 note（fixture 的 note 为占位符亦然），HTML 中旧短语 absent、cpao 表述保留；(ii) 费用 limitations 含 R5 三组上界与分拆金额、不含 R4 数字、含回退句、含“depends on A1/A2”。

**验收结果（2026-11-29 R5 本轮实测）：验证器 18/18 通过（15 原有 + 3 新增）；全量套件 `cd relaypatch && python3 -m unittest discover -s tests`：Ran 265 tests，OK (skipped=1)。**

## 5. 逐文件改动对照表（P2-R4-01 部分；费用重算部分见 `artifacts/R5/cost_interval_r5.md` §4）

| 文件 | 改动 |
|---|---|
| `artifacts/W13/report.json` | 经构建器重建：`verdict.strict_reading_note`（:38）修正；limitations[1]（:616）与 limitations[5]（:620）改为 R5 费用口径 |
| `relaypatch/examples/report.html` | 经构建器重建：第 103 行 strict-reading 段修正；第 99 行 judgment 条改为 R5 口径；费用段含 R5 三组上界 |
| `relaypatch/relaypatch/report.py` | 新增 `CORRECTED_STRICT_READING_NOTE`；`build_report()` 以修正文本替代冻结 note；limitations 费用与 judgment 条改写为 R5 口径 |
| `artifacts/W12/live3.md` | 费用节改为 R5 口径；局限“对账”条改写；末尾新增 R5 一节（R5-01–R5-03） |
| `artifacts/W14/release_decision.md` | 顶部新增 R5 一节；决定部分费用条与 W11 句改写；局限费用条与 W11 条改写；核心负例 9/9 → 10/10 |
| `relaypatch/README.md` | 费用措辞 R4 → R5（含分拆与三组上界 + 回退）；无 W11 旧表述 |
| `artifacts/R4/cost_interval.md` | 仅顶部加 dated “R5 更正”小节 |
| `artifacts/R3/attempt_reconciliation.md` | 仅顶部加 dated “R5 更正”小节 |
| `artifacts/W13/validate_report.py` | 新增检查 16–18（见 §4） |
| `relaypatch/tests/test_report.py` | 新增 `TestR5Fixes`（2 个测试） |
| `artifacts/R5/cost_interval_r5.md`（新） | R5 费用 canonical 文件 |
| `artifacts/R5/p2_r4_01_fix.md`（本文件，新） | P2-R4-01 修复对照 |

未改动（按任务归属）：`artifacts/W12/make_live3_results.py`、`artifacts/W12/results/live3_run.json`（见 §1.4 残留）、`relaypatch/relaypatch/verification/verifiers.py`、`relaypatch/tests/test_recovery.py`、`artifacts/R1/review_package.md`（见 §6）、`tasks/progress.json`、`tasks/NEXT_ACTION.md`、wheel 相关文件。

## 6. 供同步工作员写入 `review_package.md` 的确切措辞（old→new 字符串；本工作员未改该文件）

以下 old 字符串按 2026-11-29 磁盘原文逐字抄录（行号为改动时行号）；同步工作员按此替换，并新增 R5 一节。

**R5-1（第 19 行 (b) 小结句）：**

- old：`条件情景上界 $15.6306289、严格结构上界 $23.7799474 仅在所述假设下成立（原 $13.5482225 漏计 live2 系缺口 G3 $2.0824064）；同价缺口另有严格结构上界 $8.5891717；最佳估计约 $12.1545 为探索性`
- new：`条件情景上界 $14.7016561、严格结构上界 $22.8509746、无假设上界 $26.3923396 仅在所述假设下成立（R5 按 GPT R4 §2 分拆 G3：64 笔 OpenAI $1.1534336 计入 live3 lineage，21 笔 DeepSeek $0.9289728 归属 live2；R4 的 $15.6306289 / $23.7799474 计入全部 85 笔 G3，已取代；$13.5482225 / $21.6975410 只在回退说明里出现）；同价缺口另有依赖 A1/A2 的结构性上界 $8.5891717；最佳估计约 $12.1545 为探索性`

**R5-2（第 122 行 R4-04 费用口径段）：**

- old：`(2) 同价重跑缺口（条件性估计）下界 $0、条件性上界 $0.4398532、严格结构上界 $8.5891717、最佳估计约 $0.0013；(3) 410 次运行费用 unknown，持有预留 $0.9551872（预留不是支出）；(4) live2 系未知首轮缺口 85 笔、上界 $2.0824064（live2 账本持有预留；预留不是支出）。条件情景上界 $15.6306289；严格结构上界 $23.7799474；无假设上界 $27.3213124（仅在所述假设下；原 $13.5482225 漏计 G3）。`
- new：`(2) 同价重跑缺口（条件性估计）下界 $0、条件性时间窗上界 $0.4398532、依赖 A1/A2 的结构性上界 $8.5891717、最佳估计约 $0.0013；(3) 410 次运行费用 unknown，持有预留 $0.9551872（预留不是支出）；(4) live2 系未知首轮缺口 85 笔、上界 $2.0824064（live2 账本持有预留；预留不是支出），按 GPT R4 §2 分拆：64 笔 OpenAI $1.1534336 计入 live3 lineage，21 笔 DeepSeek $0.9289728 归属 live2。条件情景上界 $14.7016561；严格结构上界 $22.8509746；无假设上界 $26.3923396（仅在所述假设下；R4 的 $15.6306289 / $23.7799474 / $27.3213124 已取代；$13.5482225 / $21.6975410 只在回退说明里出现）。`

**R5-3（第 129 行旧措辞清理表“真实总额落在…”行处理栏末句）：**

- old：`另：R4 费用核算新增 G3（85 笔，$2.0824064）与 B1′（$8.5891717），条件情景上界修正为 $15.6306289、严格结构上界 $23.7799474，见 ` + `` `artifacts/R4/cost_interval.md` `` + ` §5。`
- new：`另：R4 费用核算新增 G3（85 笔，$2.0824064）与 B1′（$8.5891717）；R5 按 GPT R4 §2 分拆 G3（OpenAI 64 笔 $1.1534336 计入 live3、DeepSeek 21 笔 $0.9289728 归属 live2），条件情景上界修正为 $14.7016561、严格结构上界 $22.8509746、无假设上界 $26.3923396，见 ` + `` `artifacts/R5/cost_interval_r5.md` `` + `。`

**R5-4（第 130 行旧 harness-error 排除说明行处理栏末句）：**

- old：`冻结记录原文不改写；本文件 (a) 节正文早已按此订正（R3）`
- new：`冻结记录原文不改写；本文件 (a) 节正文早已按此订正（R3）。R5 已修报告侧：` + `` `report.json` `` + ` / ` + `` `report.html` `` + ` 的 ` + `` `strict_reading_note` `` + ` 改为正确表述（S0 计入分母作失败；S2a 排除重算），见 ` + `` `artifacts/R5/p2_r4_01_fix.md` `` + ` (a)；冻结的 ` + `` `live3_run.json` `` + ` 原文未改写。`

**R5-5（建议新增的 R5 一节，供同步工作员附在 R4 一节之后；全文如下）：**

> ### R5 更新（2026-11-29，R4 终审 FAIL 后）
>
> GPT R4 裁决 FINAL_VERDICT: FAIL（同一对话第 4/5 轮；裁决原文 `artifacts/R2/gpt_r4_verdict.md`）。R5 返工两项：(1) 费用按 GPT R4 §2 分拆 G3——OpenAI 64 笔 $1.1534336 计入 live3 lineage，DeepSeek 21 笔 $0.9289728 归属 live2；live3 情景上界：条件 $14.7016561、严格结构 $22.8509746、无假设 $26.3923396（回退口径：条件 $13.5482225、严格结构 $21.6975410）；live2 自身 43 笔 DeepSeek 重跑同价缺口已评估（最佳估计约 $0.0007，条件性时间窗上界 $0.063661417），见 `artifacts/R5/cost_interval_r5.md`。(2) P2-R4-01 三处已修：报告 `strict_reading_note` 改为正确表述（S0 计入分母作失败；S2a 排除重算）；`release_decision.md` 改为 R5 上界口径；核心负例更正为 10/10；W11：网络命名空间隔离、文件访问、资源限制、进程树终止三项均已实现（WB，证据 `artifacts/R5/w11_execution_safety.md`），见 `artifacts/R5/w11_status_update.md`。验证器 18/18 通过，全量套件 265 测试通过。
