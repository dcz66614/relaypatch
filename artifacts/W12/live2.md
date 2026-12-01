# W12 live2 对比结果（RP-W12-20261128-live2）

**Verdict: INCONCLUSIVE** — live quality/cost NOT fully measured on the formal sample: 194661 runs missing from the formal sample; 16825 task-conditions with no scored run; 50319 records vs 244980 planned; ledger settlements do not match run records。

冻结设计：6805 个任务 × 6 个条件 × 3 次重复 × 2 个供应商 = 244980 次调用；种子 20261128；每任务随机化条件顺序；冷（第 1 次）/热（第 2–3 次）分层；提示词 v2；任务列表 hash `sha256:221045bf9907f000e6085fa3a038b925a067864ece457eaa71b02dd3262549a8`。
运行窗口：2026-11-28T13:22:03Z – 2026-11-28T14:25:34Z（UTC）。

## 执行

- 记录：50319 / 244980（缺失 194661，重复 0，多余 0）
- 状态：{'completed': 50312, 'failed': 7}；未评分 0；harness 错误 0；传输失败 7
- 尝试：50319 次调用，0 次重试，传输错误 7 次
- 通过：46234 / 50319（91.9%）

## 费用（三栏）

- 供应商 raw usage：输入 18933614 token（其中缓存命中 3301033），输出 4180332 token（其中推理 3206409）
- 按当日明确价格计算：$4.254796（list-price estimate）
- 发票栏：unknown（不是 0）
- 预留总额：$1,568.117555；结算后持有：$0.309658；ledger 结算列与 JSONL priced_usd 合计一致：False
- CPAO（全部已知成本 / 合格结果）：$0.000092（PARTIAL：有 7 次运行未收到 usage，费用 unknown，不作为省钱结论）
- 未收到 usage 的运行：7 次（费用 unknown，对应预留持有 $0.309658，不是支出）

## 条件对比

| 条件 | 通过率 | 费用 | CPAO | 字节 |
|---|---|---|---|---|
| B0_single_agent | 98.3% (8239/8384) | $0.575910 | $0.000070 | 1461250 |
| B1_native_handoff | 85.2% (7144/8389) | $0.528057 | $0.000074 | 337065 |
| B2_native_cache | 85.1% (7138/8390) | $0.519224 | $0.000073 | 322623 |
| B3_rule_reference | 87.0% (7293/8387) | $0.720088 | $0.000099 | 1697838 |
| B5_relaypatch | 98.0% (8217/8381) | $1.253926 | $0.000153 | 18453485 |
| naive_full_history | 97.8% (8203/8388) | $0.657591 | $0.000080 | 2275590 |

## 主要比较（配对 bootstrap 10,000 次，任务为单位，Holm 校正）

- B5_relaypatch_vs_B1_native_handoff：+7.5pp，95% CI [+6.8, +8.1]，单侧下界 +6.9pp，非劣界限 通过，费用比 2.37，CPAO 比 2.06
- B2_native_cache_vs_B1_native_handoff：-0.0pp，95% CI [-0.1, +0.0]，单侧下界 -0.1pp，非劣界限 通过，费用比 0.98，CPAO 比 0.98
- B3_rule_reference_vs_B1_native_handoff：+0.9pp，95% CI [+0.7, +1.2]，单侧下界 +0.7pp，非劣界限 通过，费用比 1.36，CPAO 比 1.34

## 失败原因

- verifier_missing：2517
- verifier_mismatch：1060
- structured_missing：168
- structured_missing+structured_mismatch+verifier_missing：108
- verifier_missing+verifier_mismatch：73
- structured_missing+verifier_mismatch：41
- scorer_error:verifier_error: only restricted JSON values are allowed; floats forbidden：40
- structured_missing+verifier_missing：26
- structured_missing+structured_mismatch+verifier_mismatch：19
- structured_mismatch+verifier_mismatch：14
- structured_mismatch：12
- score_failed_unspecified：7

## 成本与质量联合读数（04 §9）

B5 质量非劣通过，但费用高于 B1（费用比 2.37）：允许作为调试或诊断功能，不能默认标省钱。本轮没有省钱结论。

## 局限与说明

- 模型 revision 均为 unknown（供应商不暴露 revision）
- DeepSeek 价格按每次调用的 UTC 时段分峰/谷；预留一律按峰时价
- OpenAI SDK 在适配器内对 429/5xx 做有限重试（默认最多 2 次）；本聚合统计的是适配器级尝试，SDK 内部重试不单独记为尝试，但重试的调用无 completion、无费用，不影响费用合计
- 传输失败的运行（连接错误等）不计入质量/费用分析，以 key + 原因列在 live2_run.json 的 excluded_samples 里，永不静默丢弃；任务级样本单位是任务（04 §6/§8），一次运行失败不使该任务未测量
- 适配器把未分类的连接错误记为 error_code 'unknown'，runner 不重试该类错误（只重试 rate_limited/timeout/server_error）；这是 live1 沿用的行为，见 live2.md 执行一节的传输失败计数
- live2_run.json 不内嵌全部 244,980 条运行记录；完整记录见 results/live2_runs.jsonl
- 费用为 list-price estimate，不是发票；发票栏 unknown

## 证据文件

- results/live2_run.json（聚合 + 每任务 + 比较 + verdict）
- results/live2_runs.jsonl（全部运行记录）
- results/live2_verdict.json（verdict 记录）
- live2_costs.sqlite3（W06 ledger）
- live2_cost_note.md（成本定夺）
- live2_preregistration.json（已冻结）
