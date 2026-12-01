# W12 live 对比结果（RP-W12-20261125）

**Verdict: INCONCLUSIVE** — live quality and live cost measured on 28 tasks; recomputed formal N is 6805 tasks (Wilson upper bound on the observed paired disagreement rate), so the formal sample is not reached。

冻结设计：28 个任务 × 6 个条件 × 3 次重复 × 2 个供应商 = 1008 次调用；
种子 20261125；每任务随机化条件顺序；冷（第 1 次）/热（第 2–3 次）分层；
提示词 v2（sha256:15f8712106715bcb…）；
OpenAI gpt-6-luna + DeepSeek deepseek-flash；只用确定性评分器，无 LLM 裁判，无 judge 调用。
运行窗口：2026-11-26T20:26:15Z – 2026-11-26T20:38:08Z。
执行分两批：8 次验证批（与正式批同一 runner、同一冻结提示词 v2、同一任务列表）+ 1000 次正式批；
正式批从已完成的 8 条记录续跑，未重复花钱。1008 条记录覆盖每个 (provider, task, condition, repeat) 恰好一次。

## 总览

- 调用：1008 次，全部 1 次尝试完成；传输错误 0；重试 0；未尝试 0；涂改记录 0；arm 停止 0。
- 通过：713 / 1008（70.7%）；失败：295。
- 定价费用（list-price estimate）：$0.180724；发票栏：unknown。
- 预留总额：$31.378637；结算后仍持有：$0.000000（全部结算，无 unknown_outcome 滞留）。
- Token：输入 373,302（其中缓存命中 90,963）、输出 254,207（其中推理 229,921）。
- 延迟：p50 1.14s，p95 4.64s，最大 78.5s（deepseek|S05_date_filter_tz|B3_rule_reference|2）。
- 模型 revision：两家供应商均 unknown（供应商未暴露 revision）。
- 费率时段：DeepSeek 504 次全部 off-peak（运行窗口 2026-11-26T20:26:15Z–2026-11-26T20:38:08Z，不在峰时 01:00–04:00 / 06:00–10:00 UTC 内），按 off-peak 价结算；OpenAI 无峰谷价。
- Pilot v1（8 次，约 20:20 UTC，$0.004346）用的是提示词 v1，不在正式样本内，只记在这里。

## 费用三栏（04 §7）

| 栏 | 金额 | 说明 |
|---|---|---|
| 供应商 raw usage | 1008 次调用的 usage 原样保存在 live_runs.jsonl 每条记录的 usage_verbatim 中 | 逐条可查 |
| 按当日明确价格计算 | $0.180724 | gpt-6-luna $0.10/$0.01/$0.50 每 1M；deepseek-flash off-peak $0.15/$0.003/$0.60 每 1M；与 ledger 结算列逐项核对一致 |
| 发票实付 | unknown | 供应商尚未出账单，绝不是 0 |

Ledger 说明：W06 报告的 provider_actual 小计是 **$31.378637**，它是结算列 + 释放列之和，
即预留总额（1008 次 × 最坏情况预留），不是花费。真实花费只看结算列：
结算列合计 $0.180724，与 live_runs.jsonl 的 priced_usd 合计 $0.180724 逐项一致；
释放列合计 $31.197913；ledger sqlite 行数 3024（= 1008 预留 + 1008 结算 + 1008 释放）。

## 每条件结果（双供应商合并）

| 条件 | 运行 | 通过率 | 费用 | CPAO | 失败费用 | 任务覆盖 | 材料字节（离线口径） | p50 / p95 |
|---|---|---|---|---|---|---|---|---|
| B0_single_agent | 168 | 78.0% | $0.018390 | $0.000140 | $0.008517 | 23/28 | 26,676 | 1.07s / 3.65s |
| B1_native_handoff | 168 | 58.9% | $0.021763 | $0.000220 | $0.014530 | 18/28 | 6,516 | 1.12s / 5.27s |
| B2_native_cache | 168 | 57.7% | $0.027003 | $0.000278 | $0.021775 | 19/28 | 2,504 | 1.04s / 5.76s |
| B3_rule_reference | 168 | 72.6% | $0.050222 | $0.000412 | $0.041019 | 21/28 | 32,760 | 1.08s / 4.47s |
| B5_relaypatch | 168 | 78.6% | $0.034504 | $0.000261 | $0.015943 | 23/28 | 348,156 | 1.16s / 6.21s |
| naive_full_history | 168 | 78.6% | $0.028842 | $0.000219 | $0.016034 | 24/28 | 42,972 | 1.28s / 5.39s |

naive_full_history 为教学对照（teaching_only），不参与主要比较。
“材料字节”为离线口径的材料大小；live 实际发送的提示词尺寸见后文“Live 提示词尺寸”表。

## 主要比较（配对 bootstrap，任务为单位，10,000 次，种子 20261125）

非劣界限 −2 个百分点（单侧 95%）。下界为 bootstrap 分布的 5% 分位；
p 值为 bootstrap 差值 ≤ −2pp 的比例；Holm 校正跨 3 个主要比较。

| 比较 | 观测差 | 95% CI | 单侧 95% 下界 | 非劣通过 | p（单侧） | Holm p | 费用比 | CPAO 比 |
|---|---|---|---|---|---|---|---|---|
| B5_relaypatch vs B1_native_handoff | +19.6pp | [+7.1, +33.9]pp | +8.9pp | 是 | <0.0001 | <0.0001 | 1.585 [1.127, 2.118] | 1.189 [0.759, 1.744] |
| B2_native_cache vs B1_native_handoff | -1.2pp | [-3.6, +1.2]pp | -3.0pp | 否 | 0.2146 | 0.2146 | 1.241 [0.829, 1.636] | 1.266 [0.860, 1.638] |
| B3_rule_reference vs B1_native_handoff | +13.7pp | [+2.4, +27.4]pp | +3.6pp | 是 | 0.0015 | 0.0030 | 2.308 [0.935, 3.820] | 1.873 [0.729, 3.266] |

注意：以上区间基于 28 个任务，宽度很大。B5/B3 在本轮 bootstrap 下界已过 −2pp，
但这不改变 INCONCLUSIVE 结论——正式样本未达到，本轮区间只作探索性参考；非劣结论以正式样本为准。

## 正式样本量重算（04 §6）

公式：N ≈ 分歧率 × (1.645 + 0.842)² / 0.02²。分歧率 = 两条件每任务通过率不等的任务占比。

| 比较 | 分歧任务 | 分歧率 | Wilson 上界 | N（观测分歧率） | N（Wilson 上界） |
|---|---|---|---|---|---|
| B5_relaypatch vs B1_native_handoff | 8/28 | 0.286 | 0.440 | 4,418 | 6,805 |
| B2_native_cache vs B1_native_handoff | 4/28 | 0.143 | 0.283 | 2,209 | 4,375 |
| B3_rule_reference vs B1_native_handoff | 6/28 | 0.214 | 0.364 | 3,314 | 5,627 |

保守正式样本量（取最大 Wilson 上界）：**6,805 个任务**；当前 28 个任务。
结论仍为 INCONCLUSIVE：live 质量与 live 费用都测到了，但不在正式样本上；标准不放宽，重复不算独立样本。

## 冷/热分层（每条件）

| 条件 | 冷（repeat 1）通过率 | 热（repeat 2–3）通过率 | 冷费用 | 热费用 |
|---|---|---|---|---|
| B0_single_agent | 76.8% (43/56) | 78.6% (88/112) | $0.006734 | $0.011656 |
| B1_native_handoff | 57.1% (32/56) | 59.8% (67/112) | $0.006786 | $0.014976 |
| B2_native_cache | 58.9% (33/56) | 57.1% (64/112) | $0.011441 | $0.015562 |
| B3_rule_reference | 73.2% (41/56) | 72.3% (81/112) | $0.015643 | $0.034579 |
| B5_relaypatch | 76.8% (43/56) | 79.5% (89/112) | $0.013560 | $0.020944 |
| naive_full_history | 76.8% (43/56) | 79.5% (89/112) | $0.008172 | $0.020670 |

冷 56 次、热 112 次；费用列为分层合计（热的分母是冷的两倍），不可直接比较大小；比较请看通过率。


| 条件 | OpenAI gpt-6-luna | DeepSeek deepseek-flash |
|---|---|---|
| B0_single_agent | 76.2% (64/84)，$0.007160 | 79.8% (67/84)，$0.011230 |
| B1_native_handoff | 60.7% (51/84)，$0.005347 | 57.1% (48/84)，$0.016416 |
| B2_native_cache | 61.9% (52/84)，$0.005442 | 53.6% (45/84)，$0.021562 |
| B3_rule_reference | 73.8% (62/84)，$0.006728 | 71.4% (60/84)，$0.043494 |
| B5_relaypatch | 76.2% (64/84)，$0.012420 | 81.0% (68/84)，$0.022084 |
| naive_full_history | 77.4% (65/84)，$0.008985 | 79.8% (67/84)，$0.019857 |

## Calibration / Holdout（每条件通过率）

| 条件 | Calibration（20 任务） | Holdout（8 任务） |
|---|---|---|
| B0_single_agent | 82.5% (99/120) | 66.7% (32/48) |
| B1_native_handoff | 64.2% (77/120) | 45.8% (22/48) |
| B2_native_cache | 63.3% (76/120) | 43.8% (21/48) |
| B3_rule_reference | 80.0% (96/120) | 54.2% (26/48) |
| B5_relaypatch | 82.5% (99/120) | 68.8% (33/48) |
| naive_full_history | 83.3% (100/120) | 66.7% (32/48) |

Holdout 未用于任何调优：提示词 v2 在看到 holdout 结果后未再改动，无任何阈值、模型或选择基于 holdout 调整；本轮不以 holdout 子集作决策。

## 失败原因（确定性评分器，295 次失败）

- verifier_mismatch：143
- structured_missing：40
- verifier_missing：30
- structured_missing+structured_mismatch+verifier_missing：29
- verifier_missing+verifier_mismatch：20
- scorer_error:verifier_error: only restricted JSON values are allowed; floats forbidden：13
- structured_missing+verifier_mismatch：5
- structured_missing+verifier_missing：5
- structured_missing+structured_mismatch+verifier_mismatch：4
- structured_mismatch+verifier_mismatch：4
- structured_mismatch：2

按条件看，失败中含“字段缺失”（structured_missing 或 verifier_missing）的占比：
- B0_single_agent：6/37 次失败含字段缺失
- B1_native_handoff：47/69 次失败含字段缺失
- B2_native_cache：50/71 次失败含字段缺失
- B3_rule_reference：17/46 次失败含字段缺失
- B5_relaypatch：7/36 次失败含字段缺失
- naive_full_history：6/36 次失败含字段缺失

说明：B1/B2 约一半以上的失败涉及字段缺失（材料没送达，如 S01 B1 缺 currency）；
B5 的失败很少缺字段，主要是值算错（verifier_mismatch）；
scorer_error 的 13 次是答案里出现 JSON 浮点数、canonical() 拒收十进制字符串要求（具名错误，记为失败，不崩溃、不猜测）。

## 排除样本

- 正式样本排除：无（0 未尝试、0 传输错误、0 涂改、0 arm 停止）。
- Pilot v1 排除：8 次调用，$0.004346，提示词 v1，不可比，已丢弃，不计入正式 totals。

## Live 提示词尺寸（冻结提示词 v2 实测重建）

| 条件 | 最小 | 最大 | 平均 |
|---|---|---|---|
| B0_single_agent | 990 | 1,125 | 1076 |
| B1_native_handoff | 905 | 1,039 | 956 |
| B2_native_cache | 905 | 1,039 | 956 |
| B3_rule_reference | 1,052 | 1,189 | 1113 |
| B5_relaypatch | 2,469 | 3,137 | 2990 |
| naive_full_history | 1,087 | 1,222 | 1174 |

其中固定 system prompt 782 字符；其余为 canonical 证据。

## 这轮证明了什么、没证明什么

- 证明了：live 仪器可跑（1008 次调用零传输错误、零重试、费用可结算到分项）；
  B5 与 naive、 B0 在通过率上接近（78.6% / 78.6% / 78.0%），B1/B2 明显更低（58.9% / 57.7%）；
  B1/B2 的失败约一半以上涉及字段缺失（材料没送达），B5 的失败很少缺字段、主要是值算错。
- 费用方向与“省钱”预期相反：B5 质量高于 B1（+19.6pp），但总费用也高于 B1
  （$0.034504 vs $0.021763，费用比 1.59；
  CPAO 比 1.19，B5 每个合格结果更贵）。B5 发送的材料字节是各条件中最高的
  （348,156，约 naive 的 8 倍——W10 编译输出带逐项溯源，未针对 benchmark 精简）；
  B3 的 CPAO 最高（$0.000412）。本轮没有省钱结论，只有“质量升、费用也升”的实测。
- 没证明：2pp 非劣（正式样本未达到；本轮 bootstrap 下界过线不作数）；任何省钱结论（发票栏 unknown；CPAO 只是 list-price 口径）；
  原生通道（B6/B7 仍 unsupported）；Anthropic/Gemini（无 live 适配器）。
- W12 保持 READY，不标 DONE；W13 仍等待 W12。

