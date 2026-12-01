# W12 live3 对比结果（RP-W12-20261128-live3）

**Verdict: INCONCLUSIVE** — live quality measured on the full formal sample (6805 tasks; every task-condition has scored runs); every primary comparison's one-sided 95% lower bound exceeds the -2 pp bound; BUT live cost NOT fully measured on the formal sample: 410 runs never got usage so their cost is unknown (never $0); held reservations 0.9551872 USD bound the gap; reconciled total 12.1531821 USD is known-cost-only (JSONL priced 12.1305367 + first-attempt costs of re-attempted jobs 0.0226454); CPAO partial; invoice unknown. Cost completeness is a necessary condition for PASS (preregistration literal reading: INCONCLUSIVE unless live quality AND live cost are both measured); verdict INCONCLUSIVE.（R3 已修裁决器：`artifacts/W12/results/live3_run.json` / `live3_verdict.json` 的 verdict 已由 PASS 改为 INCONCLUSIVE，比较数字不变，见 `artifacts/R3/adjudicator_fix.md`。本文件此前写 PASS 是旧版本，已按修后裁决器同步。）

冻结设计：6805 个任务 × 6 个条件 × 3 次重复 × 2 个供应商 = 244980 次调用；种子 20261129；每任务随机化条件顺序；冷（第 1 次）/热（第 2–3 次）分层；提示词 v2；任务列表 hash `sha256:221045bf9907f000e6085fa3a038b925a067864ece457eaa71b02dd3262549a8`。
继承：48,876 条 openai 记录从 live2 继承（同模型 gpt-6-luna、同直连 API、同提示词 v2、同任务/条件/重复，离线字段 0 不符）；deepseek 臂全部 122,490 次在反代上新跑（裸 id deepseek-v4.1-flash，$0）。live2 的 deepseek 记录（官方 API）未继承。
严格读法说明：本次聚合有 263 条 harness-error 记录；按 live2 脚本字面代码（`not harness_errors`）verdict 应为 INCONCLUSIVE；按其注释与 04 §6 的任务单位规则（harness-error 仅在使某任务-条件无评分运行时才破坏完整性），本次 0 个任务-条件无评分运行，verdict 按比较结果定。两种读法的数字都在 live3_run.json 的 verdict 里，复核者可推翻本判断。
运行窗口：2026-11-28T13:22:03Z – 2026-11-28T19:08:11Z（UTC）。

## 执行

- 记录：244980 / 244980（缺失 0，重复 0，多余 0）
- 状态：{'completed': 244555, 'failed': 425}；未评分 0；harness 错误 263；传输失败 147
- 尝试：244720 次调用，3 次重试，传输错误 150 次
- 通过：165571 / 244980（67.6%）

## 费用（三栏）

- 供应商 raw usage：输入 85123965 token（其中缓存命中 16217111），输出 18137843 token（其中推理 12169629）
- 按当日明确价格计算：$12.130537（list-price estimate）
- 对账后实际总花费：$12.1531821（在可恢复范围内的对账总额，下界——不是精确的真实总额。JSONL priced 合计 $12.1305367 + 249 个真重跑作业的首轮调用费用 $0.0196632 + 51 个单次调用孤儿作业的结算 $0.0029822；249 个重跑作业的末轮调用已逐条恢复，见 `artifacts/R3/attempt_ledger.csv`，共 549 行物理调用记录）。另有明确的不可恢复缺口，分四部分单独报告（R5 费用口径，按 GPT R4 §2 分拆 G3；R3 的“真实总额落在 [$12.1531821, $12.5930353]”一句已撤回，见本文件末尾 R5 一节）：（1）同价重跑缺口为条件性估计——下界 $0、条件性时间窗上界 $0.4398532（依赖“未检测重跑的末轮落在已检测簇时间窗内”的假设，不是严格硬上界）、依赖 A1/A2 的结构性上界 $8.5891717（见 `artifacts/R4/cost_interval.md` §2；绝不是无条件严格硬上界）、最佳估计约 $0.0013；（2）另有 410 次运行费用 unknown，持有预留 $0.9551872（预留不是支出，未计入同价重跑缺口）；（3）live2 系未知首轮缺口（G3）：85 笔，下界 $0、上界 $2.0824064（live2 账本持有预留；预留不是支出），按 GPT R4 §2 分拆：64 笔 OpenAI $1.1534336 计入 live3 lineage，21 笔 DeepSeek $0.9289728 归属 live2（见 `artifacts/R5/cost_interval_r5.md` §1）；（4）情景上界（仅在上述假设下）：条件情景上界 $14.7016561（= 12.1531821 + 0.4398532 + 0.9551872 + 1.1534336）；严格结构上界 $22.8509746（同价缺口改用 B1′ $8.5891717）；无假设上界 $26.3923396（同价缺口改用 G1 无时间窗假设参考上界 $12.1305367）。若 G3 分拆归属被推翻、85 笔全部排除出 live3，则回退为条件情景 $13.5482225、严格结构 $21.6975410。真实总额未完全测量；最佳估计约 $12.1545（点估计，探索性）。订正：51 个 orphan 不是重跑，是 0 尝试 EMFILE stub 的单次调用；“300 个重跑作业”的说法已作废，正确分类是 249 真重跑 + 51 单次调用。详见 `artifacts/R3/attempt_reconciliation.md` §6 修正后的对账结论原文（本文件末尾 R3 一节亦全文引用；其区间句以 R4 一节的订正为准）。
- 发票栏：unknown（不是 0）
- 预留总额：$1,323.709235；结算后持有：$0.955187；ledger 与 JSONL 对账后一致（reconciliation）：True
- CPAO（全部已知成本 / 合格结果）：$0.000073（PARTIAL：有 410 次运行未收到 usage，费用 unknown，不作为省钱结论）
- 未收到 usage 的运行：410 次（费用 unknown，对应预留持有 $0.955187，不是支出）

## 条件对比

| 条件 | 通过率 | 费用 | CPAO | 字节 |
|---|---|---|---|---|
| B0_single_agent | 76.4% (31202/40830) | $1.848360 | $0.000059 | 6575590 |
| B1_native_handoff | 55.7% (22762/40830) | $1.533825 | $0.000067 | 1641384 |
| B2_native_cache | 55.7% (22754/40830) | $1.526374 | $0.000067 | 628372 |
| B3_rule_reference | 67.1% (27396/40830) | $1.952739 | $0.000071 | 8060601 |
| B5_relaypatch | 74.6% (30447/40830) | $3.170651 | $0.000104 | 84691964 |
| naive_full_history | 75.9% (31010/40830) | $2.098587 | $0.000068 | 10531863 |

**B2 标注（R4）：B2_LIVE_CACHE_EFFECT: NOT_ESTABLISHED；B2_OFFLINE_BYTE_ACCOUNTING: MEASURED。**B1 与 B2 发给模型的载荷逐字节相同（6,805/6,805 任务离线重建比对 0 差异，标准字节合计各 273,903；`bench/baselines/strategies.py` 的 `build_payload` 对 B1 与 B2 返回同一 transmitted 字典，B2 只多算离线缓存命中字节）；供应商报告的 cached_tokens 在两臂上逐格相同（OpenAI 臂全部为 0，W09 探针证据亦全部为 0；DeepSeek 臂冷/热各 31,104 / 62,208，两臂相同）；B2 的差别只存在于离线字节记账（热运行缓存命中 1,013,384 字节；发送字节 628,372 vs 1,641,384）。live3 没有测量过真实供应商缓存的开关效应，不得把 B2 的 −0.02pp 解读为缓存效应。

## 主要比较（配对 bootstrap 10,000 次，任务为单位，Holm 校正）

- B5_relaypatch_vs_B1_native_handoff：+18.8pp，95% CI [+17.9, +19.7]，单侧下界 +18.1pp，非劣界限 通过，费用比 2.07，CPAO 比 1.55
- B2_native_cache_vs_B1_native_handoff：-0.0pp，95% CI [-0.2, +0.2]，单侧下界 -0.2pp，非劣界限 通过，费用比 1.00，CPAO 比 1.00（R4 标注：B2_LIVE_CACHE_EFFECT: NOT_ESTABLISHED；B2_OFFLINE_BYTE_ACCOUNTING: MEASURED——该 −0.02pp 不是缓存效应的测量）
- B3_rule_reference_vs_B1_native_handoff：+11.3pp，95% CI [+10.7, +12.1]，单侧下界 +10.8pp，非劣界限 通过，费用比 1.27，CPAO 比 1.06

## 失败原因

- verifier_mismatch：35149
- structured_missing：9483
- verifier_missing：9450
- verifier_missing+verifier_mismatch：6646
- structured_missing+structured_mismatch+verifier_missing：5621
- scorer_error:verifier_error: only restricted JSON values are allowed; floats forbidden：4619
- structured_missing+verifier_mismatch：2209
- structured_missing+verifier_missing：2079
- structured_missing+structured_mismatch+verifier_mismatch：2010
- structured_mismatch+verifier_mismatch：1460
- score_failed_unspecified：425
- structured_missing+structured_mismatch：131
- structured_mismatch：82
- scorer_error:scorer_error: object of type 'int' has no len()：27
- scorer_error:scorer_error: only restricted JSON values are allowed; floats forbidden：16
- scorer_error:scorer_error: 'NoneType' object has no attribute 'replace'：1
- structured_mismatch+verifier_missing：1

## 成本与质量联合读数（04 §9）

B5 质量非劣通过，但费用高于 B1（费用比 2.07）：允许作为调试或诊断功能，不能默认标省钱。本轮没有省钱结论。**正式 verdict 为 INCONCLUSIVE（见首行；三组质量比较的数值本身仍通过 −2pp 界限，但正式结论不是 PASS）。**

## 局限与说明

- 模型 revision 均为 unknown（供应商不暴露 revision）
- DeepSeek 价格按每次调用的 UTC 时段分峰/谷；预留一律按峰时价
- OpenAI SDK 在适配器内对 429/5xx 做有限重试（默认最多 2 次）；本聚合统计的是适配器级尝试，SDK 内部重试不单独记为尝试，但重试的调用无 completion、无费用，不影响费用合计
- 传输失败的运行（连接错误等）按保守口径计为未通过（与 live2 聚合一致）；敏感性分析（将其从分母中排除）的比较结果见 live3_run.json的 sensitivity_transport_failed_excluded，不改变 verdict；**S0 正确描述是“harness-error 计作失败”**：冻结代码的 per-task 聚合把 263 条 harness-error 运行计入分母并计为失败（它们带 `task_passed=False`），R2 sensitivity.md S2b 证实“计为失败”与 S0 的差值完全相同。符合排除口径的是 **S2a**（把 263 条 harness-error 运行从每任务分母中剔除重算，三组均值差变化 ≤ 0.025pp，裁决不变）。本文件旧版“harness-error 的运行不计入质量分析”的说法不准确，已按 R2 sensitivity.md §S2a/S2b 订正；263 条记录按 key + 原因列在 live3_run.json 的 excluded_samples 里，永不静默丢弃；任务级样本单位是任务（04 §6/§8），一次运行失败不使该任务未测量
- 适配器把未分类的连接错误记为 error_code 'unknown'，runner 不重试该类错误（只重试 rate_limited/timeout/server_error）；这是 live1 沿用的行为，见 live3.md 执行一节的传输失败计数
- live3_run.json 不内嵌全部 244,980 条运行记录；完整记录见 results/live3_runs.jsonl
- 费用为 list-price estimate，不是发票；发票栏 unknown
- 对账：ledger 与 JSONL 的表面差额已按 reservation_id 逐条对账；真实支出由 JSONL 计价和 + 首轮/孤儿结算构成（见上文费用一节的 R3 修正分类：249 真重跑 + 51 单次调用孤儿，51 个孤儿是 0 尝试 EMFILE stub，不是重跑）；对账后两边在可恢复范围内一致，另有缺口：同价重跑缺口下界 $0、条件性时间窗上界 $0.4398532、依赖 A1/A2 的结构性上界 $8.5891717；live3 unknown-cost 缺口上界 $0.9551872（held）；live2 系未知首轮缺口上界 $2.0824064（live2 held；其中计入 live3 lineage 的 OpenAI 64 笔 $1.1534336，归属 live2 的 DeepSeek 21 笔 $0.9289728）；live3 情景上界：条件 $14.7016561、严格结构 $22.8509746、无假设 $26.3923396（R5 口径，见本文件末尾 R5 一节）；逐条核对脚本见 reconciliation_check.py 与 ledger_join_check.py，逐尝试表见 `artifacts/R3/attempt_ledger.csv`

## 证据文件

- results/live3_run.json（聚合 + 每任务 + 比较 + verdict）
- results/live3_runs.jsonl（全部运行记录）
- results/live3_verdict.json（verdict 记录）
- live3_costs.sqlite3（W06 ledger，新跑部分）
- live2_costs.sqlite3（W06 ledger，继承部分）
- live3_cost_note.md（成本定夺）
- live3_preregistration.json（已冻结）

## R3 更新（2026-11-28，R2 终审 FAIL 后；本节新增，R1/R2 历史正文不改写）

### R3-01 verdict：INCONCLUSIVE（裁决器已修）

见首行。`artifacts/W12/make_live3_results.py` 已修（成本完整性为 PASS 的必要条件），`live3_run.json` / `live3_verdict.json` 的 verdict 已由 PASS 改为 INCONCLUSIVE；三组主比较数字逐位不变（B5 +18.822pp / 下界 +18.070pp；B2 −0.020pp / 下界 −0.196pp；B3 +11.349pp / 下界 +10.774pp）。证据：`artifacts/R3/adjudicator_fix.md`。

### R3-02 模板分割正式结论句（原文照抄）

> 若无法仅靠既有数据满足冻结协议，正式实验维持 INCONCLUSIVE、既有数据降为探索性证据

依据：`artifacts/R3/template_split.md`。27 种模板 27/27 跨 calibration / 已观察 holdout；相对于冻结 28 任务真正新的模板类型是 0 种，27 种模板与冻结集相同。模板簇 bootstrap：B5 vs B1 单侧 95% 下界 +7.41pp（种子 20261130；另三个种子 +7.36、+7.31、+7.31pp）；GPT 的约 +7.37pp 在磁盘上无出处，只写我方重算值。既有 holdout 全文统一标记为**已观察（observed），非盲测 holdout**。

### R3-03 分层限定说明（原文照抄）

> **限定说明（R3-05，分层重算，2026-11-28，依据：`artifacts/W12/results/live3_runs.jsonl`，sha256 `3da20852700f7842b8d6583789b702727c4b8f4896edd32b7603569f04da0f08`；重算脚本 `artifacts/R3/recompute_stratified.py`）：**
>
> live3 整体的 B5 − B1 差值 +18.82pp（95% CI [+17.93, +19.75]pp）**不得单独引用**。该差值几乎全部来自 2,430 个 B1/B2/B3 未获得评分必需材料的任务：在这 2,430 个任务上 B5 通过率 69.37%，B1 仅 11.24%，差值 +58.13pp（95% CI [+56.57, +59.71]pp）。B1 在这些任务上的失败是设计造成的——B1 只发送合同 `required_fields`，而评分器要求 `required_material` 中的 6 个额外字段（`currency` 1,458 任务、`revision_note` 243、`audit_note` 243、`expected_currency` 243、`source` 与 `duplicate_source` 243），缺一即判失败；B1/B2/B3 的离线完整性在恰好这 2,430 个任务上失败。
>
> 在 4,375 个 B1 材料齐全的任务上，B5 通过率 77.46%，B1 通过率 80.47%，B5 反而低 **3.01pp**（配对均值差 −3.013pp，95% CI [−3.30, −2.73]pp，单侧 95% 下界 −3.25pp）。该区间整体低于 0，也整体低于 −2pp 非劣界限：**在材料齐全的子集上单独按 −2pp 界限判定，B5 不通过非劣检验。**换用结果定义的子集划分（R2：4,442 任务，−2.96pp；R3：3,980 任务，−2.64pp），结论相同。
>
> 因此，live3 证明的只是“在 B1 被剥夺评分必需材料时，补齐材料大幅提高通过率”，**没有证明** RelayPatch 本身优于一个获得相同信息的强基线。在双方信息相同的任务上，B5 低于 B1 约 3pp，且原因未查明。任何“B5 优于 B1”的表述必须同时附带本分层结果，不得只报整体 +18.82pp。
>
> 另：B2 的 live“缓存”未经证实。B1 与 B2 发给模型的载荷逐字节相同，供应商报告的 cached_tokens 在两臂上逐格相同（OpenAI 臂全部为 0；DeepSeek 臂冷/热各 31,104 / 62,208，两臂相同），B2 的差别只存在于离线字节记账（热运行 1,013,384 字节）。live3 没有测量过真实供应商缓存的开关效应。B3 在材料不全任务上的部分恢复（+32.41pp）亦不得解读为补齐了缺失字段——B3 同样丢 extra 字段；其通过部分来自评分器对回显字段只查存在、不查值，以及固定 budget `{"currency": "USD"}` 泄露的 USD 先验（真实币种为 USD 的任务上 B3 通过率 78.5%，其他币种约 63%~67%）。
>
> 订正：不存在独立的“时区”字段——时区信息编码在 `date_filter_tz` 三个 deadline 值的 ISO 8601 偏移量里，B1 完整发送了这三个值，这 243 个任务属于材料齐全的 4,375 子集。

依据：`artifacts/R3/required_material.md` §5。

### R3-04 修正后的对账结论（原文照抄）

> **修正后的对账结论（R3 worker 3，2026-11-28，全部数字从磁盘重算）：**
>
> 在可恢复范围内，对账总额为 **$12.1531821**，由三部分组成：JSONL priced 合计 $12.1305367（244,570 笔），加 249 个崩溃后重跑作业的首轮调用 $0.0196632（fresh 230 笔 $0.0156712；carried 19 笔 $0.0039920），加 51 个单次调用孤儿作业的结算 $0.0029822（42 笔 openai；9 笔 deepseek，金额 $0）。249 个重跑作业的末轮调用均已逐条恢复（request_id、时间、usage 见 `artifacts/R3/attempt_ledger.csv`，共 549 行物理调用记录）；249 个首轮调用与 51 个孤儿调用的 request_id、精确时间与 usage 在磁盘上不存在，无法恢复，仅金额可恢复。
>
> 另有**明确的不可恢复缺口**：同价重跑（同一 reservation_id、同一金额、多次物理调用）在金额 join 中不可见。缺口下界为 **$0**（未检测到任何一例同价重跑）；fail-closed 上界为 **$0.4398532**（三个重跑簇时间窗内全部 14,006 笔作业的 JSONL 金额之和，构造见证据 §5.2）；最佳估计约 **$0.0013**（约 13 笔 openai 同价重跑，另约 56 次 deepseek $0 重跑不产生美元缺口）。因此真实总额落在 **[$12.1531821, $12.5930353]**，最佳估计约 **$12.1545**。$12.1531821 不应再表述为精确的真实总额，而应表述为**在可恢复范围内的对账总额（下界）**。

依据：`artifacts/R3/attempt_reconciliation.md` §6。

### R3-05 范围授权状态

无正式范围变更批准，只有 Sam 口头指定（2026-11-24 12:44:50/57 GMT 选定 OpenAI + DeepSeek 并上传两把密钥；两句原话已找到、可引用：“openai 和 dsh吧 试一下”（附两把密钥文件，`message:31776980-ee16-46a6-8de0-78d32e85fd44`）、“codex和dsh”（`message:0b4d0837-3cb1-45db-8a0e-4bf13fbd2cfe`），出处 `~/workspace/agents/c993f9ae-da76-4077-9dc2-4b8985e96530/tool-output/context_fetch-call_01a20e25ec43741294bacf396a5a309a.txt` 第 164–165 行——该文件是保存下来的 agent context-fetch transcript，非聊天原生 transcript 存档；R4 更正：R3“逐字检索零命中”的说法是检索范围漏了 `~/workspace/agents/*/tool-output/`，已作废）。合规路径：(a) 补范围变更说明由 Sam 确认，或 (b) 列为未覆盖的冻结合同缺口、正式结论维持 INCONCLUSIVE；**R3 终审已采用路径 (b)**（`artifacts/R2/gpt_r3_verdict.md` §7）。依据：`artifacts/R3/scope_authorization.md`（R4 已更正）。

### R3-06 live2 旧快照标注

`artifacts/W12/results/live2_run.json` / `live2_verdict.json` 所载的 50,319 条是**旧快照**（live2 首次止损时 50,319/244,980 处触发）；live2 最终为 90,866 条记录，缺失 154,114 条（R2 P2-1 已修正）。live2 的 INCONCLUSIVE 结论不变。

### R3-07 隔离修复（2 号工作员）引用

`relaypatch/relaypatch/verification/verifiers.py` 与 `artifacts/W11/verification.md` 已由 2 号工作员改好（本文件不重复其内容；总清单 `artifacts/R3/r3_evidence_index.md` 引用）。2 号工作的独立证据文件 `artifacts/R3/isolation_fix.md`（15,534 B，258 行）已在磁盘上并已上传 Drive（链接见总清单；注：7 号核查时该文件尚未落盘，误记为缺失，协调员已补传并更正）。

## R4 更新（2026-11-29，R3 终审 FAIL 后；本节新增，R1/R2/R3 历史正文不改写）

### R4-01 R3 终审：FAIL（同一对话第 3/5 轮）

R3 消息 2026-11-29 00:10 GMT 发出，GPT 回复于 00:22–00:25 GMT 取回，裁决原文存档于 `artifacts/R2/gpt_r3_verdict.md`。**FINAL_VERDICT: FAIL，不批准公开发行。**决定性阻断三项：W11 安全合同尚未满足、完整费用对账不能成立、R3 修后完整代码及新发行候选尚未提交。R3 接受了三项正确决定（live3 正式裁决降为 INCONCLUSIVE、披露材料齐全子集负面结果、撤销旧 wheel 发行资格），应当保留。

### R4-02 四问裁决（R3 §11，全文照录要点）

| 送审问题 | 裁决 |
|---|---|
| (a) harness-error 覆盖规则 | **ACCEPTED，维持关闭** |
| (b) 已知费用对账 | **ACCEPTED**（549 行尝试账本独立复算一致：重跑首轮 $0.0196632、末轮 $0.0188922、孤儿单次 $0.0029822，合计 $0.0415376；249 组双行、51 组单行；249 个首末金额均不相等） |
| (b) 完整费用区间及不可恢复缺口 | **NOT ACCEPTED AS COMPLETE**（见 R4-04） |
| (c) 成本不完整时必须 INCONCLUSIVE | **ACCEPTED**（成本完整性为 PASS 的必要条件；报告文件已显示 INCONCLUSIVE，但 R3 Drive 侧裁决器与 verdict 记录为旧版，GPT 未取得验证——见 R4-05） |
| 模板分割降为探索性证据 | **ACCEPTED**（正式结论句成立；原冻结实验的确认性资格无法恢复） |
| 模板簇 +7.41pp | **独立复算通过，允许探索性引用**（GPT 自算 +7.41017pp，与我方 +7.41pp 一致；R2 的约 +7.37pp 不必继续引用） |
| 材料齐全子集 −3.01pp | **独立复算通过，阻断无条件优势主张**（加权贡献分解：材料不全子集 +20.76pp、材料齐全子集 −1.94pp，合计 +18.82pp） |
| B2 缓存 | **NOT ESTABLISHED**（见 R4-03） |
| 供应商范围 | **当前采用路径 (b)**（见 R4-06） |
| W11 安全合同 | **FAIL**（仍为发行阻断；R4 清单第 2 项，另行处理，不在本节） |
| 公开发行 | **NOT APPROVED** |

### R4-03 B2 重新标注（清单第 3 项）

**B2_LIVE_CACHE_EFFECT: NOT_ESTABLISHED；B2_OFFLINE_BYTE_ACCOUNTING: MEASURED。**本标注适用于本文件全部历史章节中对 B2 的一切引用（条件名 `B2_native_cache` 是实验设计的历史名称，不表示已测得缓存效应）。

依据（全部从磁盘重算/重建，2026-11-29）：

- B1 与 B2 发给模型的载荷逐字节相同：6,805/6,805 任务离线重建比对 0 差异，标准字节合计各 273,903（`bench/baselines/strategies.py` 的 `build_payload` 对 B1 与 B2 返回同一 transmitted 字典，B2 只多算离线缓存命中字节）。
- 供应商报告的 cached_tokens 在两臂上逐格相同：OpenAI 臂全部为 0（244,980 条记录中 openai 臂 12 个条件×分层格合计 cached_tokens 均为 0，非零 0 笔；W09 探针证据 `artifacts/W09/live_request_evidence*.json` 亦全部为 0）；DeepSeek 臂冷/热各 31,104 / 62,208，两臂相同。
- B2 的差别只存在于离线字节记账：热运行缓存命中 1,013,384 字节；发送字节 628,372 vs 1,641,384。
- live3 没有测量过真实供应商缓存的开关效应：无缓存开/关对照组。因此 B2 的 −0.02pp（95% CI [−0.2, +0.2]）不是缓存效应的测量，不得解读为“缓存无损”或“缓存有效”。

同步位置：本文件条件对比表下注、主要比较 B2 条、R4-03 本节；`artifacts/W13/report.json`（B2 headline 行与 B2 比较条均带 `cache_effect` / `offline_byte_accounting` 字段及 `note`）与 `relaypatch/examples/report.html`（经 W13 报告构建器重新生成，验证器 15/15 通过）；`relaypatch/README.md`；`artifacts/W14/capability_matrix.json`；`artifacts/R1/review_package.md` R4 一节。

### R4-04 费用口径修正（清单第 2 项；费用核算口径统一）

R3 §3.3–§3.4 裁决：已知费用恢复接受，但“真实总额落在 [$12.1531821, $12.5930353]”的表述**不成立**——该区间未计入 410 次 unknown-cost 运行的持有预留 $0.9551872；即使在两个缺口上界均有效的假设下保守相加，情景上界也应为 $13.5482225，且只能视为依赖假设的情景上界，不能认定为已证实的实际费用上界；$0.4398532 不是严格意义上的 fail-closed 硬上界（依赖“未检测重跑末轮落在已检测簇时间窗内”的假设，无法排除窗外重跑）。

**R4 费用口径（全文统一，三部分单独报告，不得再把任何区间写成真实总费用区间）：**

1. **已知可恢复费用（下界）：$12.1531821** = JSONL priced $12.1305367 + 重跑首轮 $0.0196632 + 孤儿单次 $0.0029822（list-price estimate；invoice unknown）。$0.0226454 不得再全部写成“重跑首轮费用”。
2. **同价重跑缺口（条件性估计）：下界 $0、条件性上界 $0.4398532、严格结构上界 $8.5891717、最佳估计约 $0.0013**（约 13 笔 openai 同价重跑，另约 56 次 deepseek $0 重跑不产生美元缺口；估计依赖 repeat 间同价概率代理与两供应商相同 stub 概率等假设；严格结构上界见 `artifacts/R4/cost_interval.md` §2，候选集 122,811 笔）。“fail-closed 上界”的说法改为“条件性上界”。
3. **live2 系未知首轮缺口（G3；R4 费用核算新发现）：85 笔，下界 $0、上界 $2.0824064**（live2 账本持有预留：64 笔 openai r2 $1.1534336 + 21 笔 deepseek r1 $0.9289728；预留不是支出；另 1 笔 live2 内已完成作业的 a1 $0.0442368 不计入。归属边界待 GPT 裁决：若推翻，条件情景上界退回 $13.5482225、严格结构上界退回 $21.6975410。见 `artifacts/R4/cost_interval.md` §3.2；独立核对脚本 `artifacts/R4/verify_g3.py`）。
4. **其他 unknown-cost 缺口：410 次运行费用 unknown，持有预留 $0.9551872**（预留不是支出；CPAO partial）。
5. **情景上界（仅在上述假设下）：条件情景上界 $15.6306289**（= 12.1531821 + 0.4398532 + 0.9551872 + 2.0824064，含新增 G3）；**严格结构上界 $23.7799474**（G1 改用 B1′ $8.5891717）；**无假设上界 $27.3213124**（G1 改用 $12.1305367）。R4 初版的 $13.5482225 因漏计 G3 $2.0824064 而不完整，以此为准。**真实总额未完全测量**；最佳估计约 $12.1545（点估计，探索性）。**（R5 更正：本条数字已被 R5 取代——条件 $14.7016561、严格结构 $22.8509746、无假设 $26.3923396；以本文件费用节与 `artifacts/R5/cost_interval_r5.md` §1 为准，本条仅作 R4 历史记录。）**

**冻结记录原文残留的处理**：本文件首行 verdict reason 引文（“first-attempt costs of re-attempted jobs 0.0226454”）与 R3-04 节引用的 §6 原文中的“真实总额落在 [$12.1531821, $12.5930353]”一句，均属冻结裁决记录 / R3 原文引文，措辞本身不改写，**以本节订正为准**。`artifacts/W13/report.json` 的 `verdict.reason` 亦为冻结记录原文照抄（构建器原文复制），以 limitations 中的 R4 订正为准；`reconciled_unit` 已改为正确拆分。**R6 更正（2026-11-29）：本句已过时——R6 已修报告侧：`report.json` / `report.html` 的 `verdict.reason` 改为正确拆分（重跑首轮 $0.0196632 + 孤儿单次 $0.0029822），见 `artifacts/R6/p2_r5_01_fix.md`；冻结的 `live3_run.json` 原文未改写。**另：本节的 $13.5482225 已由费用核算员复核为算术正确但分量不完整（漏 G3），以本文件费用节与 `artifacts/R4/cost_interval.md` §4 的 $15.6306289 / $23.7799474 为准。**R5 更正：本段所指数字已被 R5 取代（条件 $14.7016561、严格结构 $22.8509746、无假设 $26.3923396；$13.5482225 / $21.6975410 只在回退说明里出现），以本文件费用节与 `artifacts/R5/cost_interval_r5.md` §1 为准；R4 数字仅作历史记录。**

### R4-05 R3 漏传原因与本次补传（判断调用 (c) 的验证缺口）

R3 裁决 §4 查实：GPT 直接下载 Drive 中的裁决器及裁决记录后发现版本问题——Drive 实际状态为 `live3_verdict.json` 仍为 PASS、`make_live3_results.py` 仍为修复前版本（SHA-256 `275ef98a04d2fe4499c325725c83689b05238264d6adfdcfab338b25ee1214fe`，不含新增的 `decide_verdict()` 函数）、原源码 ZIP 为 R2 版本、旧 wheel 仍含 PASS。GPT 明确写道：这不能证明磁盘上的修复没有完成，但证明当前 Drive 补审材料尚不足以独立验证修后的代码。

**漏传原因**：R3 同步时只更新了 `live3.md` / `report.json` / `report.html`（GPT 实测这三项确为 INCONCLUSIVE，且 `report.json` SHA `a3522607…`、`report.html` SHA `85a3b1d9…` 与 R3 证据清单一致），未同步修后裁决器、verdict 记录与源码 ZIP；R3 证据总清单未把这三项列为必传核对项。

**磁盘侧逐项 SHA 核对（本工作员 2026-11-29 实测；磁盘修复本身是真实的）：**

| 文件 | 磁盘 SHA-256 | 核对结果 |
|---|---|---|
| `artifacts/W12/make_live3_results.py` | `77f48658d4e42651a8f7e2e6be97cab5d2dac0f5947c06918a0525094e14a180` | 与 `adjudicator_fix.md` 声明的修后 SHA 一致；`decide_verdict()` 在第 255 行 |
| `artifacts/W12/results/live3_verdict.json` | `8957569f7138ea55d11d894d120175564c1e6e816a480ca213761d0eaa4ce447` | verdict **INCONCLUSIVE**（非 GPT 在 Drive 上见到的 PASS） |
| `artifacts/W12/results/live3_run.json` | `2c47f9b3ae4937cac25ff5290c355d86798423ae7009026e10b93ee8bf5409aa` | verdict **INCONCLUSIVE**；比较数字未动 |
| `artifacts/R3/attempt_ledger.csv` | `31da4916e58a34435cd6e0ac3aea20d8bb3d84f57610073736ad322bbb1baf1c` | 与 GPT 实测一致 |
| `artifacts/W13/report.json`（R4 重建后） | `5bba7b38129efab6d9facfadfb1f2c25d949171b676d55f0d2131c0e494a724b` | verdict INCONCLUSIVE；验证器 15/15 通过 |
| `relaypatch/examples/report.html`（R4 重建后） | `f71ebb34b2f3c14fa0241147f997380192e24d5db24775e739cd44a89c6a28b5` | verdict INCONCLUSIVE；验证器 15/15 通过 |

**本次补传**：按主聊说明，R3 漏传的文件已在 R4 补传至同一 Drive 归档目录（`RelayPatch-R1-R2-evidence`），逐项 SHA 核对见上表磁盘侧结果。［证据同步员终报的“R3 漏传原因与本次补传结果”原文：待主聊转发后补入本节——本节上述事实（GPT §4 查实 + 磁盘 SHA 实测）已可独立核对。］

### R4-06 范围授权更正（Sam 原话已找到；路径 (b) 已采用）

R3“逐字检索零命中”的结论是错的（检索范围漏了 `~/workspace/agents/*/tool-output/`）。两句 Sam 原话已找到、可引用：

- “openai 和 dsh吧 试一下”（2026-11-24T12:44:50.276+00:00，附两把密钥文件；`message:31776980-ee16-46a6-8de0-78d32e85fd44`）
- “codex和dsh”（2026-11-24T12:44:57.147+00:00，7 秒后；`message:0b4d0837-3cb1-45db-8a0e-4bf13fbd2cfe`）

出处：`~/workspace/agents/c993f9ae-da76-4077-9dc2-4b8985e96530/tool-output/context_fetch-call_01a20e25ec43741294bacf396a5a309a.txt` 第 164–165 行。该文件是保存下来的 agent context-fetch transcript（头标注 “User-visible main-chat turns only”，窗口 2026-11-23T14:21:12Z → 2026-11-24T15:21:36Z），**不是聊天原生 transcript 存档**。详见 `artifacts/R3/scope_authorization.md` 文件头 R4 更正与 §2 #0 行。

**重新评估**：原话证明 Sam 本人于 2026-11-24 12:44:50/57 GMT 选定 OpenAI + DeepSeek 并上传两把密钥（路径 (a) 补确认的证据基础已变：草稿可直接引用原话，不再依赖第二手记忆转述）。原话**仍不能证明**：Sam 同意放弃 Anthropic/Gemini、同意修订冻结文档、或同意改变 W09 验收口径——补确认时仍须请 Sam 对偏离本身明确表态。**仍无正式范围变更批准文件。**即使日后取得补充批准，也只解决 W09 工程范围问题，不改变已经发生的实验数据分割及成本缺口，**不使 live3 恢复为正式 PASS**（R3 裁决 §7）。**路径 (b) 已由 R3 终审采用**（“接受，当前适用”）。

### R4-07 harness-error 口径确认（§9 第二处残留已清理）

正确口径：**harness-error 计入分母作失败**（冻结代码实际行为；S0）。符合排除口径的只有 R2 敏感性 **S2a**（把 263 条 harness-error 运行从每任务分母中剔除重算，三组均值差变化 ≤ 0.025pp，裁决不变）。冻结记录中的 `excluded_samples` 键名与 `strict_reading_note` 的 “excluded and listed” 为冻结原文，措辞以本节为准，不改写冻结记录。`artifacts/W13/report.json` 的 failures note 已是正确口径。

### R4-08 发行主张收缩（清单第 5 项）

发行主张已收缩为**诊断库 + 探索性证据**，正式实验维持 INCONCLUSIVE；旧 wheel 继续标注不可作发行候选（不重建 wheel，新发行候选待 R4 终审后另行验收与打包）。改写全文见 `artifacts/W14/release_decision.md` R4 一节（逐句检查：探索性证据——模板簇 B5 下界 +7.41pp 附全部限定：已观察 holdout、B1 材料不足、不能推广至未见模板或强基线、区间暴宽（模板簇 95% CI [+5.54, +33.40]pp）、+18.82pp 由 7 种模板驱动——不得写成正式结论；分层限定阻断无条件“B5 优于 B1”主张：4,375 材料齐全任务 B5 −3.01pp，加权贡献分解材料不全子集 +20.76pp、材料齐全子集 −1.94pp）。

## R5 更新（2026-11-29，R4 终审 FAIL 后；本节新增，R1–R4 历史正文不改写）

### R5-01 费用口径：G3 按 GPT R4 §2 分拆（R4 数字已取代）

GPT R4 §2 裁决：G3 85 笔不得全部归入 live3。分拆（已从磁盘重算，见 `artifacts/R5/cost_interval_r5.md` §1；核对脚本 `artifacts/R4/verify_g3.py` 原方法）：

- **OpenAI 64 笔，$1.1534336（= 64 × $0.0180224），计入 live3 lineage**（同模型、同官方 API、任务条件与执行配置相同，后续对应作业进入 live3 fresh 结果）。
- **DeepSeek 21 笔，$0.9289728（= 21 × $0.0442368；12 笔无记录 $0.5308416 + 9 笔 live2 failed 记录 $0.3981312），归属 live2**（旧官方 API 路径，不是 live3 的反代实验臂），列入 live2 自身成本缺口，不计入 live3。
- 另 1 笔 live2 内已完成作业的 a1 $0.0442368 仍不计入（R4 已披露）。

**live3 费用情景（R5 口径，全文以此为准）：下界 $12.1531821；条件情景上界 $14.7016561**（= 12.1531821 + 0.4398532 + 0.9551872 + 1.1534336）；**严格结构上界 $22.8509746**（= 14.7016561 − 0.4398532 + 8.5891717）；**无假设上界 $26.3923396**（= 12.1531821 + 12.1305367 + 0.9551872 + 1.1534336；交叉核对：R4 严格结构 $23.7799474 + (12.1305367 − 8.5891717) − 0.9289728 = 26.3923396）。**R4 的 $15.6306289 / $23.7799474 / $27.3213124 已取代**，不得再作为 live3 口径使用；**$13.5482225 / $21.6975410 只在“G3 归属被推翻”的回退说明里出现**（回退时条件情景 $13.5482225、严格结构 $21.6975410）。

措辞统一（全文）：**$0.4398532 只写“条件性时间窗上界”；$8.5891717 只写“依赖 A1/A2 的结构性上界”，绝不写“无条件严格硬上界”；$12.1305367 写“G1 无时间窗假设参考上界”。**

### R5-02 live2 自身 43 笔 DeepSeek 重跑同价缺口（GPT 点名的新缺口，已评估）

live2 账本/JSONL 磁盘重算（见 `artifacts/R5/cost_interval_r5.md` §2）：live2 已检测重跑 62 笔（DeepSeek 43 笔 + OpenAI 19 笔，全部 r1、末轮全部落在 2026-11-28 14:57:49–57Z）；43 笔 DeepSeek 账本（首轮）$0.098064828、JSONL（末轮）$0.059862933；live2 已知对账总额 $18.508653714（JSONL priced $18.406596886 + 首轮 $0.102056828）。未检测同价重跑：下界 $0；**条件性时间窗上界 $0.063661417**（14:57:49–57Z 窗内全部 64 笔 priced 之和）；**最佳估计约 $0.0007**（约 3.3 笔：OpenAI 约 1.5 笔约 $0.00014 + DeepSeek 约 1.8 笔约 $0.00060；同价概率取自 live2 自身 repeat 对：OpenAI 0.0720、DeepSeek 0.0404）；结构性上界 $13.696800095（resume1 之后全部 r1 末轮，极松、仅作参照）；无假设上界 $18.406596886。另：live2 自身未知首轮缺口 86 笔、上界 $2.1266432（85 笔 G3 + 1 笔已完成作业 a1；均为 live2 账本持有预留，不是支出）。

### R5-03 P2-R4-01 (a)：harness-error 表述已修正（报告侧）

`artifacts/W13/report.json` 与 `relaypatch/examples/report.html` 的 `strict_reading_note` 已改为正确表述（S0：263 条计入分母作失败；S2a：从分母排除后重算，变化 ≤0.025pp），与 failures note 一致；全文不再出现旧说法“harness-error runs excluded and listed”（`cpao_unit` 里的“unknown-cost runs excluded”是费用口径的另一回事，未动）。来源定位：旧字符串出自 `artifacts/W12/make_live3_results.py:957-960`，写入冻结文件 `artifacts/W12/results/live3_run.json:280836`，经 `relaypatch/relaypatch/report.py:541` 原样复制进报告；R5 在报告构建器内以修正文本替代（见 `report.py` 的 `CORRECTED_STRICT_READING_NOTE`）。冻结文件 `live3_run.json` 与生成器 `make_live3_results.py` 不在 R5 文件归属内，未改写，仍保留旧文作为冻结记录——详见 `artifacts/R5/p2_r4_01_fix.md`。
