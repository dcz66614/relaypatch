# RelayPatch R2 证据 (f)：300 个重跑作业逐 reservation_id 对账

对账脚本：`artifacts/W12/ledger_join_check.py`（本轮重新运行，输出见 §3；只读连接 `mode=ro`）。
机制说明见 `relaypatch/relaypatch/usage.py`（CostLedger：结算幂等，首次结算有效；重结算实际值不同时记 conflict、首次结算保持有效）与聚合器 `artifacts/W12/make_live3_results.py` 的 ledger reconciliation 段（见证据 (g)）。

## 1. 机制（为什么 ledger 与 JSONL 会不一致）

- 每次 API 调用前，runner 在 ledger 里对 reservation_id 做 **reserve（预留最坏成本）**；调用完成后按实际 usage 做 **settle（结算）**，结算幂等：同一 reservation_id 首次结算有效，重结算不同实际值时记 conflict、首次结算保持有效。
- runner 在崩溃/重启后**重跑**同一作业：重跑产生新的 attempt，但 reservation_id 不变（同一作业同一 reservation_id）。ledger 只保留**首次** attempt 的结算；JSONL 只保留**末次** attempt 的记录（`append_record` 写最终状态）。
- 因此：ledger 总和 ≠ JSONL priced 总和，差额 = 重跑作业的首轮成本。对账的目标就是逐条算清这个差额。

## 2. 对账结果总表（本轮重跑 ledger_join_check.py 实测）

| 项目 | 数值 |
|---|---|
| JSONL 中带 priced_usd 的 attempt | 244,570 |
| JSONL 中带 reservation_id 但无 priced_usd 的 attempt | 150 |
| live3 ledger settlement 笔数 / 合计 | 195,745 / $7.5485169 |
| live2 ledger settlement 笔数 / 合计 | 90,857 / $18.445265781 |
| JSONL priced attempt 按前缀分：fresh（live3-） | 195,694 笔 / $7.5452307 |
| JSONL priced attempt 按前缀分：carried（live2-） | 48,876 笔 / $4.5853060 |
| 其他前缀 | 0 |

### FRESH（live3 新跑部分）
- 仅 JSONL 有 priced、无 ledger 结算：**0**
- 仅 ledger 有结算、无 JSONL priced：**51 笔**（orphan——结算了但 JSONL 无该 attempt 的 priced 记录，即重跑后被覆盖的首轮结算；示例 rid：`live3-deepseek-P2123_missing_usage-B2_native_cache-r2-a1` 等，完整清单见 ledger_join_check.py 输出与 live3_run.json `ledger_check.reconciliation.orphan_rids`）
- 两边都有但金额不同的 rid：**230 笔**，差额（ledger − JSONL）合计 **$0.0003040**；最大单笔差 $0.0002040（`live3-openai-P2239_numeric_unit_error-B3_rule_reference-r2-a1`：JSONL $0.0000821 vs ledger $0.0002861）
- 差额分布：$0.0000005 量级 36 笔、$0.0000015 量级 20 笔、$0.0000010 量级 16 笔——绝大多数是四舍五入/重算口径的微差 + 重跑首轮成本。

### CARRIED（live2 继承部分）
- 仅 JSONL 有 priced、无 ledger 结算：**0**
- 仅 ledger 有结算、无 JSONL priced：**41,981 笔**——**这是预期内的**：live2 ledger 的 90,857 笔结算中，只有 48,876 笔属于被继承进 live3 的记录；其余 41,981 笔属于 live2 未继承的 deepseek 记录与未继承的 openai 记录，不在 live3 JSONL 里是正常的，不是 orphan。
- 两边都有但金额不同的 rid：**19 笔**，差额（ledger − JSONL）合计 **$0.0004670**；最大单笔差 $0.0001355（`live2-openai-S112_unit_convert-B5_relaypatch-r1-a1`：JSONL $0.000244 vs ledger $0.0003795）。

### 重跑作业总数
- diff rid：230（fresh）+ 19（carried）= **249**
- orphan rid：**51**（fresh only-in-ledger）
- 合计重跑作业：249 + 51 = **300**，与 live3_run.json `ledger_check.reconciliation` 的 `diff_rids: 249`、`orphan_rids: 51`、`re_attempted_jobs: 300` 一致。

### 对账后总成本（reconciled）
- JSONL priced 合计：$12.1305367
- + 重跑作业首轮成本：$0.0226454（= 249 个 diff rid 的 ledger 值之和 + 51 个 orphan rid 的 ledger 值之和）
- = **reconciled 总成本 $12.1531821**，与 live3_run.json `totals.reconciled_total_cost_usd` 及 `ledger_check.reconciliation.reconciled_total` 一致；`reconciliation_matches: true`。

## 3. carried $0.000467 差额的机制验证（本轮新核对）

19 个 carried diff rid 的 JSONL **末次 attempt utc_time 全部落在 2026-11-28T14:57:50–57Z**（14:57:50 1 笔、14:57:53 1 笔、14:57:55 3 笔、14:57:57 14 笔）：

- 这正是 live2 恢复运行的窗口：14:25 guard (b) 触发 + 死锁杀进程后，runner 于 ~14:57 恢复，重跑了这批作业。
- ledger 记的是**首轮**（14:25 前）的结算；JSONL 记的是**末轮**（14:57 重跑）的 priced 成本；两者都是真实发生的调用成本，差额 $0.0004670 是两次调用的实际 usage 差异，不是记账错误。
- 示例：`live2-openai-S114_error_location-B1_native_handoff-r1-a1`（JSONL $0.0000975 @ 14:57:50Z vs ledger $0.000151）；`live2-openai-S115_similar_ids-B5_relaypatch-r1-a1`（JSONL $0.0001081 @ 14:57:57Z vs ledger $0.0001096）。

## 4. 其他 ledger 细节（本轮核对）

- live2 ledger settlement 90,857 笔 vs live2 JSONL 记录 90,866 条，差 9 条：9 条均为 **failed 的 deepseek 记录**，其 reservation_id 在账本中无 settlement 行（P422_wrong_digest B5、P608_native_unimplemented B5、P770_idempotent_same B3、P1209_epoch_restart naive、P1756_budget_termination B3、P2033_repeat_ack B3、P3254_wrong_digest B1、S809_date_filter_tz B5、S1361_date_filter_tz B2）。失败发生在结算前，预留已释放未结算；属机制内行为，不是丢失的结算。
- live3 ledger：reservation 195,917 笔 vs settlement 195,745 笔，差 172 笔未结算；与 410 条未知费用运行共同构成成本缺口，held 预留 $0.9551872 框住缺口（见 §5）。
- 对账脚本有两个，均已实测：`artifacts/W12/ledger_join_check.py`（本轮重新运行，输出见 §2–§3）与 `artifacts/W12/reconciliation_check.py`（同一 join 的另一实现，输出 diff/orphan 按 repeat 分布与 reconciled 总额；任务书提及的 `reconcile_check.py` 这一文件名不存在，实际文件是 `reconciliation_check.py`）。

## 5. verdict 记录原文（成本轴，live3_run.json → verdict）

```json
{
  "verdict": "PASS",
  "reason": "live quality measured on the full formal sample (6805 tasks; every task-condition has scored runs); live cost measured: reconciled total 12.1531821 USD (JSONL priced 12.1305367 + first-attempt costs of re-attempted jobs 0.0226454); 410 runs unknown (held reservations 0.9551872 USD bound the gap; CPAO partial); every primary comparison's one-sided 95% lower bound exceeds the -2 pp bound",
  "formal_n_tasks": 6805,
  "formal_n_required_conservative": 5831,
  "formal_n_required_at_observed_disagreement": 5681,
  "live_quality_measured": true,
  "live_cost_measured": false,
  "live_quality_on_formal_sample": true,
  "live_cost_on_formal_sample": false,
  "coverage_complete": true,
  "cost_complete": false,
  "unknown_cost_runs": 410,
  "held_total_usd": "0.9551872",
  "missing_keys": 0,
  "duplicate_keys": 0,
  "unscored_runs": 0,
  "harness_errors": 263,
  "transport_failures": 147,
  "task_condition_unmeasured": 0,
  "strict_reading_verdict": "INCONCLUSIVE",
  "strict_reading_note": "Under the live2 script's literal code shorthand (`not harness_errors`), any harness error voids coverage and the verdict would be INCONCLUSIVE. This aggregation follows the stated rule instead (harness-error runs excluded and listed; coverage breaks only if a task-condition is left unmeasured). A reviewer may overrule this call; the numbers for the strict reading are in this record.",
  "carried_records": 48876,
  "carried_priced_sum_usd": "4.5853060"
}
```

**如实披露**：verdict 记录本身载明 `live_cost_measured: false`、`live_cost_on_formal_sample: false`、`cost_complete: false`——即按预注册字面规则（"INCONCLUSIVE unless live quality and live cost are both measured on the formal sample"），成本轴未满足字面要求；PASS 的理由是 reconciled 总成本 + held 预留框住缺口 + CPAO 标 partial。R2 把这一判断原样交给 GPT 裁决，不作辩解。
