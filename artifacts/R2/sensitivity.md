# RelayPatch R2 — 敏感性分析（全部从 live3 原始 JSONL 重算）

重算脚本：`artifacts/R2/sensitivity.py`；输出：`artifacts/R2/sensitivity.json`。
原始文件：`artifacts/W12/results/live3_runs.jsonl`（244,980 行，sha256 `3da20852700f7842b8d6583789b702727c4b8f4896edd32b7603569f04da0f08`）。
方法：与冻结聚合器 `artifacts/W12/make_live3_results.py` 相同的配对 bootstrap——任务为重采样单位，每任务每条件先聚合为通过率，10,000 次重采样，种子 20261129，Holm 校正三组主比较；非劣界限 −2pp，单侧 95% 下界。
p 值说明：`p_value_holm_adjusted` 在全部场景均为 0.0——bootstrap p 定义为重采样差值 ≤ −2pp 的比例；在全部场景中 10,000 次重采样无一次触及界限（有效 p < 0.0001，打印为 0）。

## S0：冻结口径精确复现（对照）

独立重实现从原始 JSONL 重算，与已发表聚合值**逐位一致**（三组均值差与单侧下界差均为 0.000000pp）：

| 比较 | 均值差 | 单侧 95% 下界 | 通过 −2pp 界限 |
|---|---|---|---|
| B5 vs B1 | +18.822pp | +18.070pp | 是 |
| B2 vs B1 | −0.020pp | −0.196pp | 是 |
| B3 vs B1 | +11.349pp | +10.774pp | 是 |

结论：已发表的 live3 三组比较数字可由原始记录精确复现；数字本身无误。

## 各口径结果总表

| 口径 | B5 vs B1（均值 / 下界） | B2 vs B1（均值 / 下界） | B3 vs B1（均值 / 下界） | 裁决是否改变 |
|---|---|---|---|---|
| S0 冻结口径 | +18.822 / +18.070 | −0.020 / −0.196 | +11.349 / +10.774 | —（基准 PASS） |
| S2a harness-error 从分母排除 | +18.810 / +18.049 | −0.044 / −0.214 | +11.324 / +10.731 | 否，仍全过 |
| S2b harness-error 计为失败 | 与 S0 完全相同 | 与 S0 完全相同 | 与 S0 完全相同 | 否 |
| S3 不利填补（B1 全部 69 条失败翻为通过） | +18.653 / +17.881 | −0.189 / −0.367 | +11.181 / +10.576 | 否，仍全过 |
| S4 openai-only | +20.828 / +19.971 | −0.059 / −0.206 | +12.902 / +12.221 | 否，仍全过 |
| S4 deepseek-only | +16.816 / +16.052 | +0.020 / −0.284 | +9.797 / +9.219 | 否，仍全过 |
| S5 holdout（1,944 任务） | +21.168 / +19.719 | −0.009 / −0.343 | +12.740 / +11.583 | 否，仍全过 |
| S5 calibration（4,861 任务） | +17.884 / +17.009 | −0.024 / −0.226 | +10.793 / +10.104 | 否，仍全过 |
| 已发表 transport-excluded 敏感性（live3_run.json） | +18.855 / +18.085（排除 48 条） | +0.003 / −0.170（排除 45 条） | +11.368 / +10.776（排除 44 条） | 否，仍全过 |

**结论：数值层面，全部口径下三组比较均通过 −2pp 非劣界限；裁决的数字基础是稳健的。** 任何口径都不改变“质量非劣通过”这一数值结论。剩余争议是规则问题（见下），不是数字问题。

## S2a / S2b 诚实说明（harness-error 处理）

此处必须纠正 live3.md 与 W13 report.json 的措辞：

- **冻结代码的实际行为**：`make_live3_results.py` 的 per-task 聚合把 263 条 harness-error 运行**计入分母并计为失败**（它们带 `task_passed=False`，见证据 (g) §4.3）。S2b 证实：把 harness-error“计为失败”与 S0 的差值**完全相同**（identical_diffs: true）——因为它们本来就已经是失败。
- **live3.md / report.json 的说法不准确**：两处写“harness-error 的运行不计入质量分析 / 被排除并列出”。准确表述应为：harness-error 运行**列在 excluded_samples 中并逐条列出 key，但数值上仍计入分母作失败**；只有 transport-failed 运行才有“从分母排除”的敏感性重算（见上表最后一行）。
- **S2a 的意义**：按字面“排除”口径重算（263 条 harness-error 运行从每任务分母中剔除），三组均值差变化 ≤ 0.025pp，下界变化 ≤ 0.022pp，**裁决不变**。也就是说，无论采用“计为失败”还是“从分母排除”，数字结论相同——争议只在规则文字，不在结果。

## S1：严格口径（harness-error 任一条即 INCONCLUSIVE）

- 这不是数值重算，而是规则判定：live2 聚合脚本 `make_live2_results.py` 第 589–599 行的字面代码 `coverage_complete = (… and unscored_n == 0 and not harness_errors …)` 要求 harness-error 为 0；live3 有 263 条，故按此字面读法 verdict 为 **INCONCLUSIVE**。live3 verdict 记录本身已载明 `strict_reading_verdict: INCONCLUSIVE` 及其说明（见证据 (a) §4）。
- R2 不替审阅者决定这一条；两种读法的原文、代码行号与数字均已附上，请 GPT 裁决。

## S3：不利缺失填补

把 B1 的全部 69 条失败运行（50 harness + 18 transport + 1 parse）翻为通过——即对 B5 最不利的方向填补未评分/失败——三组下界仍为 +17.881 / −0.367 / +10.576pp，全部通过 −2pp 界限。注：此填补只动 B1 一侧；若同时把 B5 的失败翻为通过，B5 的优势只会更大，故 S3 已是最不利情形。

## S4 / S5：分供应商与分 split

- openai-only 与 deepseek-only 各自重算均全过；deepseek-only 的 B5 优势较小（+16.816pp，下界 +16.052pp）但仍远高于界限。两供应商结果方向一致，无供应商依赖性翻转。
- holdout（1,944 任务，未参与任何阈值/策略选择）与 calibration（4,861 任务）各自重算均全过；holdout 的 B5 优势反而更大（+21.168pp）。

## 成本侧（非质量口径，但与裁决相关）

本敏感性分析只覆盖质量比较。成本侧事实（见证据 (f)）： reconciled 总成本 $12.1531821（JSONL priced $12.1305367 + 重跑首轮成本 $0.0226454）；410 条运行费用未知，held 预留 $0.9551872 框住缺口；CPAO partial $0.000073；invoice 未知。verdict 记录本身载明 `live_cost_measured: false`、`live_cost_on_formal_sample: false`、`cost_complete: false`——即按预注册字面规则（"INCONCLUSIVE unless live quality AND live cost are both measured"），成本轴未满足字面要求。这是第三项待裁决的判断问题，与质量数字无关；R2 如实披露，不作辩解。
