# RelayPatch R2 — P2 修正说明

两项 P2 均已从原始 JSONL/ledger 磁盘文件重算核对。方法与结果如下；报告文字与磁盘不符处以磁盘为准。

生成时间：2026-11-28（R2 补审包准备，离线，零模型调用）。
重算脚本：`artifacts/R2/recompute_p2.py`（输出 `artifacts/R2/p2_recheck.json`）、`artifacts/R2/sensitivity.py`（输出 `artifacts/R2/sensitivity.json`）。
原始文件：`artifacts/W12/results/live2_runs.jsonl`（90,866 行）、`artifacts/W12/results/live3_runs.jsonl`（244,980 行）、`artifacts/W12/live2_costs.sqlite3`、`artifacts/W12/live3_costs.sqlite3`。

## P2-1：live2 缺失记录数

| 项目 | 报告文字（旧） | 磁盘重算（正确） |
|---|---|---|
| live2 最终记录数 | 50,319（首次止损快照） | **90,866** |
| 缺失记录数（244,980 − 记录数） | **194,661** | **154,114** |
| 差额 | — | 旧数多报 **40,547** 条 |

- 旧数 194,661 = 244,980 − 50,319，是 2026-11-28 ~14:25 首次 guard 止损 + 死锁杀进程时的快照；其后恢复运行续长到 90,866，但 `live2_run.json` / `live2_verdict.json`（写于 14:42:44Z）未重新生成，仍是 50,319 条快照。live2 最终窗口（JSONL 实测）：2026-11-28T13:22:03Z → 16:15:04Z。
- live2 最终通过数：**63,991**（不是 50,319 快照时的 46,234）。分供应商：openai 48,876 条（通过 35,111）、deepseek 41,990 条（通过 28,880）。每条件约 15,144 条。
- **live2 结论本身不变**：154,114 个 key 仍缺失，正式样本未跑满，live2 的 INCONCLUSIVE 裁决仍然成立；变的只是缺失数与覆盖细节，不是结论。

## P2-1b：“16,825 个任务-条件无评分运行”也是旧快照数

- 该数同样来自 50,319 条快照。从 live2 最终 90,866 条重算：
  - **task×condition 无评分运行（scored 定义：该 cell 内没有任何一条 task_passed 非空的记录）= 0 / 40,830**；
  - completed 定义（status=completed 的记录）同样 **0 / 40,830**；
  - task 级无评分运行 = **0 / 6,805**。
- 更细一层：**task×condition×provider 无评分运行 = 12 / 81,660**。12 个 cell 全部是 **0 条记录**（从未尝试，不是失败/未评分），全部是 deepseek，全部位于任务清单尾部（S2844–S2916）——即 live2 在 16:15 停止时尚未跑到的尾部作业：
  - S2844_empty_table B0 deepseek；S2861_date_filter_tz B3 deepseek；S2885_date_filter_tz B3 deepseek；S2897_date_filter_tz B5 deepseek；S2904_empty_table B0 deepseek；S2904_empty_table B5 deepseek；S2906_tax_missing B3 deepseek；S2909_date_filter_tz naive deepseek；S2910_error_location B3 deepseek；S2913_currency_mismatch B2 deepseek；S2916_empty_table B2 deepseek；S2916_empty_table B5 deepseek。
- live2 最终每 task×condition 的评分运行数分布（共 40,830 个 cell）：0 条：0 个；1 条：12 个；2 条：33,362 个；3 条：6,866 个；4 条：2 个；5 条：4 个；6 条：584 个。0 条记录的 cell 同样是 0 个。
- 结论：旧报告“16,825 个任务-条件无评分运行”在 live2 最终样本里**不成立**；正确表述是：live2 最终样本在 task×condition 层**全部有评分运行**，仅在 task×condition×provider 层缺 12 个 deepseek cell（均未尝试）。

## P2-2：live3 分类交叉表（运行状态 × 评分状态）

总计 244,980 条。无任何 task_passed 为空的记录；无 failed|通过的记录。

| 运行状态 \ 评分状态 | 通过（True） | 未通过（False） | 行合计 |
|---|---|---|---|
| completed | **165,571** | 78,984 | 244,555 |
| failed | 0 | **425** | 425 |
| 列合计 | 165,571 | 79,409 | **244,980** |

- 通过率 165,571 / 244,980 = 67.5855%。
- 425 条 failed 的划分（从原始记录逐条核对，reason 字段原文）：
  - **harness_error：263 条**——全部是 runner 层失败（FD 泄漏簇 258 条 "Too many open files" + 5 条 SQLite "unable to open database file"，均在 repeat 2），attempts 为空，task_passed=False。按条件：B0 49、B1 50、B2 42、B3 36、B5 39、naive 47。
  - **transport_error：147 条**——供应商/网络传输失败（连接错误为主，含 18:23–18:27 双 arm 断网期的 40 条），task_passed=False。按条件：B0 22、B1 18、B2 27、B3 26、B5 30、naive 24。
  - **parse 失败（other）：15 条**——reason 全部是 `structured_parse_error: structured result is not valid JSON: …`，**全部是 DeepSeek**，attempt outcome 为 success、score 为 null、task_passed=False。按条件：B0 4、B1 1、B2 2、B3 7、B5 0、naive 1。具体 key（15 条）：
    - S071_duplicate_rows naive r1；S648_empty_table B1 r1；S816_empty_table B0 r1；S1308_empty_table B0 r1；S2530_tax_gross B2 r1；S515_duplicate_rows B3 r2；S1199_duplicate_rows B3 r2；S1228_unit_convert B2 r2；S1895_duplicate_rows B3 r2；P1271_missing_base B3 r3；S102_error_location B3 r3；S423_version_delta B0 r3；S1152_empty_table B0 r3；S1427_duplicate_rows B3 r3；S1811_duplicate_rows B3 r3。
  - 校验：263 + 147 + 15 = 425；425 + 244,555 = 244,980。
- 另：live3_run.json 的 `totals.failed` = 79,409 = 78,984（completed 未通过）+ 425（failed），与本表一致。

## 附：本次核对同时发现的其他数字出入（以磁盘为准）

1. **MANIFEST.sha256 mismatch 是 11 个文件，不是 10 个。** coordinators 自行运行 `python3 tools/verify_bundle.py` 核实：除原 10 个外，新增 `relaypatch/validation/package-check.json`（W14 修复 packaged_data 时更新了该文件）。构成仍属 W01 起的预期演进；MANIFEST 仍为交付冻结快照，不得改写。详见证据 (b)。
2. **W14 negative cases 是 10/10，不是 9/9。** `artifacts/W14/release_candidate/negative_cases.json` 磁盘实测含 10 个 case、全部通过；"9/9" 出现在 release_decision.md、release_candidate.md、capability_matrix.json 三处，属误计。详见证据 (i)。
3. **live2_progress.json 的 jobs_done（90,800）与 JSONL 行数（90,866）差 66。** 进度文件 mtime 16:15:04Z，JSONL mtime 16:15:09Z，相差 5 秒，最可能是末尾记录在最后一次进度快照后写入；文件本身未证明，仅作观察记录。
4. **live2_run.json / live2_verdict.json 是 50,319 条过期快照**（见 P2-1）；引用 live2 汇总数字时应以 JSONL 实测为准。
5. **D-I2（release_candidate.md 旧轮次数字误标）**：`artifacts/W14/release_candidate.md` 第 23 行称第三次探针 deepseek 为“116 输入 / 36 输出（23 reasoning）、$0.000078”；磁盘证据 `live_probe_evidence.json` 实为 116 输入 / **48 输出（35 reasoning）、$0.0000924**，0.952 秒。$0.0000274 + $0.000078 = $0.0001054 恰为第二轮总额，即旧轮次数字被误标为第三次探针。正确值以证据文件为准（openai $0.0000274 + deepseek $0.0000924 = 总额 $0.0001198）。详见证据 (i) §4 D-I2。
