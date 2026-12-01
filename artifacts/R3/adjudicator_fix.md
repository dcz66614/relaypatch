# R3 证据：W12 裁决器修复（成本完整性进 PASS 必要条件）

工作员：第 1 号（修 W12 裁决器）。日期：2026-11-28。工作目录
`~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`。
全部工作离线、零模型调用；未重跑实验（244,980 次调用未重跑），只重算聚合。

## 1. 背景与裁决依据

R2 终审 FAIL，判断 (c) REJECTED：live3 正式联合 verdict 不能是 PASS，
因为成本轴未满足预注册字面要求——verdict 记录载明
`live_cost_measured: false`、`cost_complete: false`，410 次运行费用
unknown，held $0.9551872。原 `artifacts/W12/make_live3_results.py`
的问题：`coverage_complete`（质量覆盖）决定 verdict 文本
PASS/FAIL/INCONCLUSIVE，而 `cost_complete` 在 verdict 分支之后才算，
只进入标志位，不进入 verdict 文本。

## 2. 改了哪几行

文件：`artifacts/W12/make_live3_results.py`
（改前 SHA256 `275ef98a04d2fe4499c325725c83689b05238264d6adfdcfab338b25ee1214fe`，
改后 SHA256 `77f48658d4e42651a8f7e2e6be97cab5d2dac0f5947c06918a0525094e14a180`；
改前副本存档于 `artifacts/R3/make_live3_results.py.pre-r3.bak`）。

| 位置（新文件行号） | 改动 |
|---|---|
| 72–84（模块 docstring，Verdict rule 段） | 原文“cost incompleteness alone does not void the verdict”改为 R3 规则：cost completeness 是 PASS 的必要条件，成本不完整时 verdict 为 INCONCLUSIVE，无论质量比较结果如何；缺口（unknown-cost runs、held 预留、 CPAO partial、invoice unknown）写入 verdict reason |
| 255–324（新增函数 `decide_verdict`） | 从 `main()` 抽出的纯裁决函数，返回 `(verdict_text, verdict_reason)`。规则：`coverage_complete` false → INCONCLUSIVE（沿用原 coverage reasons）；`cost_complete` false → INCONCLUSIVE（成本缺口原因，见 §5）；两者皆完整时质量比较定 PASS/FAIL。PASS 与 FAIL 的 reason 字符串与原内联代码逐字相同 |
| 864–868（coverage 注释） | 成本轴不再是“side note”：`cost_complete` 是 PASS 必要条件，成本不完整时 verdict 为 INCONCLUSIVE |
| 895–901 | `cost_complete` 计算移到 verdict 决策之前（原在 verdict 分支之后）。定义不变：`unknown_cost_runs == 0 and held_nonzero == 0 and ledger settlement matches` |
| 902–935 | coverage reasons 列表改名 `coverage_reasons`；原内联 if/elif/else verdict 分支改为调用 `decide_verdict(...)` |
| 1113–1116 | `live3_verdict.json` 输出新增 4 个字段：`cost_complete`、`live_cost_measured`、`unknown_cost_runs`、`held_total_usd`（此前 verdict 记录完全不载成本轴，这正是 PASS 与 `cost_complete: false` 能并存而不被发现的原因之一） |

未改动：比较数字的计算代码（bootstrap、paired diff、Holm）、ledger
对账、per-task 聚合、strict_reading 计算与说明。

## 3. 改前改后 verdict 对照表

| 字段 | 改前（备份） | 改后 |
|---|---|---|
| `live3_run.json` verdict | `PASS` | `INCONCLUSIVE` |
| `live3_verdict.json` verdict | `PASS` | `INCONCLUSIVE` |
| `live_cost_measured` | `false` | `false`（不变） |
| `cost_complete` | `false` | `false`（不变） |
| `coverage_complete` | `true` | `true`（不变） |
| `strict_reading_verdict` | `INCONCLUSIVE` | `INCONCLUSIVE`（保留，note 逐字不变） |
| `unknown_cost_runs` | 410 | 410（不变） |
| `held_total_usd` | `0.9551872` | `0.9551872`（不变） |
| B5 vs B1 均值差 | +18.821944648542736 pp | +18.821944648542736 pp（逐位一致） |
| B5 vs B1 单侧 95% 下界 | +18.070046534410974 pp | +18.070046534410974 pp（逐位一致） |
| B2 vs B1 均值差 | −0.01959343619887339 pp | −0.01959343619887339 pp（逐位一致） |
| B2 vs B1 单侧 95% 下界 | −0.19593436198873376 pp | −0.19593436198873376 pp（逐位一致） |
| B3 vs B1 均值差 | +11.349497918197404 pp | +11.349497918197404 pp（逐位一致） |
| B3 vs B1 单侧 95% 下界 | +10.7739407298555 pp | +10.7739407298555 pp（逐位一致） |

备份 SHA256：`live3_run.json.pre-r3.bak`
`60e8716f515b2a585d3ed1db5825cbb4896558c9ed84cdc8c9812de451a6208f`；
`live3_verdict.json.pre-r3.bak`
`b89257fa90a1966d6fba21693a716b1fa9c4e7897d1357053c3fb933bda66391`。
改后 SHA256：`live3_run.json`
`2c47f9b3ae4937cac25ff5290c355d86798423ae7009026e10b93ee8bf5409aa`；
`live3_verdict.json`
`8957569f7138ea55d11d894d120175564c1e6e816a480ca213761d0eaa4ce447`。

## 4. 重跑聚合

命令（仓库根目录，离线；只重算聚合，不重跑实验、不调用模型）：

```
python3 artifacts/W12/make_live3_results.py
```

输出摘要（完整 stdout/stderr 存于 `artifacts/R3/rerun_r3.stdout` /
`rerun_r3.stderr`）：

```
{"verdict": "INCONCLUSIVE", "records": 244980, "passed": 165571,
 "priced_usd": "12.1305367", "coverage_complete": true,
 "strict_reading_verdict": "INCONCLUSIVE", "carried_n": 48876}
exit=0, 耗时 3m47s
```

注意：脚本重跑时顺带重写了 `artifacts/W12/live3.md`（其首行 verdict
随之变为 INCONCLUSIVE）。按任务分工 live3.md 归第 7 号工作员，本员已将
live3.md 从备份原样恢复（SHA256
`3c342ddbc8c403f028730240ef16df78bc5f313d3ca6a55828d3d2b12319ccf9`，
与改前一致）。**因此 live3.md 现仍写 PASS，与新 verdict 不一致——属已知
待办，须由第 7 号工作员更新。** report.json / report.html / README /
release_decision.md 未碰。

核对脚本 `artifacts/R3/verify_rerun.py`（54 项检查，全部 PASS）证实：
- 两文件 verdict 均为 INCONCLUSIVE；strict_reading_verdict 与 note 保留；
- 三组主比较的均值差、下界、95% CI、Holm 校正 p 值与改前逐位一致；
- totals 全部 24 个字段不变（priced 12.1305367、reconciled 12.1531821、
  held 0.9551872、unknown_cost_runs 410 等）；
- `live3_run.json` 与备份相比仅 `verdict` 一个顶层键不同；
  `live3_verdict.json` 仅 verdict 相关 6 个字段不同（verdict、reason 及
  新增的 4 个成本字段）。

## 5. 410 条 unknown 与 held 缺口的裁决说明原文

新 verdict reason 全文（`live3_run.json` / `live3_verdict.json` 均同）：

> live quality measured on the full formal sample (6805 tasks; every
> task-condition has scored runs); every primary comparison's one-sided
> 95% lower bound exceeds the -2 pp bound; BUT live cost NOT fully
> measured on the formal sample: 410 runs never got usage so their cost
> is unknown (never $0); held reservations 0.9551872 USD bound the gap;
> reconciled total 12.1531821 USD is known-cost-only (JSONL priced
> 12.1305367 + first-attempt costs of re-attempted jobs 0.0226454); CPAO
> partial; invoice unknown. Cost completeness is a necessary condition
> for PASS (preregistration literal reading: INCONCLUSIVE unless live
> quality AND live cost are both measured); verdict INCONCLUSIVE.

裁决说明：质量轴完整（6,805 任务、每任务-条件均有评分运行，三组主比较
单侧 95% 下界均超 −2 pp 界），但成本轴不完整——410 次运行未收到 usage，
费用 unknown（永不填 0）；held 预留 $0.9551872 框住缺口上界；对账后
$12.1531821 只是已知成本合计；CPAO partial；发票 unknown。按预注册字面
要求（INCONCLUSIVE unless live quality AND live cost are both
measured），PASS 的必要条件未满足，故联合 verdict 为 INCONCLUSIVE。
质量不通过时同样适用：若质量比较失败且成本不完整，verdict 亦为
INCONCLUSIVE（原因中同时列出失败比较与成本缺口），因为测量本身不完整，
不能下 FAIL 结论；只有成本完整时质量失败才判 FAIL。

模板分割降级句（27 模板跨 calibration/holdout）不在本 verdict_reason
内，按分工由另一名工作员验证、第 7 号工作员写入 live3.md 与
review_package.md。

## 6. 回归测试

新文件 `relaypatch/tests/test_live3_adjudicator.py`（7 个测试，直接调用
纯函数 `decide_verdict`，无磁盘聚合、无模型调用；可 `python3 -m unittest
tests.test_live3_adjudicator` 直接跑）：

| 测试 | 断言 |
|---|---|
| quality_pass_cost_incomplete_is_not_pass | 质量通过 + cost_complete=false → INCONCLUSIVE（非 PASS）；reason 含 410、0.9551872、CPAO partial、invoice unknown、“Cost completeness is a necessary condition for PASS” |
| quality_pass_cost_complete_still_passes | 质量通过 + cost_complete=true → PASS |
| quality_fail_cost_complete_still_fails | 质量失败 + cost_complete=true → FAIL（不变，含失败比较名） |
| quality_fail_cost_incomplete_is_inconclusive | 质量失败 + cost_complete=false → INCONCLUSIVE，reason 同时列失败比较与成本缺口 |
| coverage_incomplete_is_inconclusive_regardless_of_cost | coverage 不完整 → INCONCLUSIVE（无论成本） |
| coverage_incomplete_beats_cost_complete | coverage 与成本均不完整 → INCONCLUSIVE |
| published_verdict_never_pass_with_incomplete_cost | 持久不变式：已发布 verdict 记录若载 cost_complete=false，则 verdict 不得为 PASS |

全量套件结果（基线 247 个 → 现 254 个，新增 7 个）：

- `python3 -m unittest discover -s tests`：`Ran 254 tests in 6.325s / OK (skipped=1)`，exit 0
- `/usr/bin/python3.12 -m unittest discover -s tests`：`Ran 254 tests in 8.162s / OK (skipped=1)`，exit 0
- 日志存于 `artifacts/R3/tests_python3.log`、`tests_python3.12.log`、
  `tests_adjudicator.log`

说明：本 VM 只有一个解释器二进制（`python3` 与 `/usr/bin/python3.12`
均为 Python 3.12.3，同一文件），“双解释器”按两个调用路径各跑一遍；
无独立 venv 解释器。基线（改前）同样为 247 个、OK (skipped=1)，无回归。
测试输出中的 `REFUSED` probe 与 `ERROR: demo-full requires a new
database path` 等行是基线已有的测试打印输出，非失败。

## 7. 未解决的缺口

1. **live3.md 仍写 PASS**：重跑聚合时脚本重写了 live3.md，本员按分工
   将其恢复为改前版本（仍称 PASS），与新 verdict INCONCLUSIVE 不一致。
   须第 7 号工作员更新 live3.md（及 review_package.md）。
2. **成本缺口本身未消除**：410 条 unknown、held $0.9551872、invoice
   unknown 仍在；本修复只纠正裁决器，不补成本数据。live3 联合 verdict
   在成本补齐前无法成为 PASS。
3. **严格读法仍为 INCONCLUSIVE**：263 条 harness-error 记录使
   `strict_reading_verdict` 保持 INCONCLUSIVE（已保留记录与说明，复核者
   可推翻；本次未改动该规则）。
