# RelayPatch R2 证据 (d)：原始记录文件清单（hash 与计数）

计量方法：`sha256sum`（原始字节）；行数 `wc -l`；sqlite 行数 `SELECT COUNT(*) FROM costs`（只读连接 `mode=ro`）。全部数值均为本轮实测（2026-11-28）。

## 1. JSONL 运行记录

| 文件 | 字节 | 行数 | sha256 |
|---|---|---|---|
| `artifacts/W12/results/live2_runs.jsonl` | 218,968,874 | 90,866 | `924d6fa91a00d36502ed09b3168a1cc3a3544434440f8838a0a3163a853dbf0d` |
| `artifacts/W12/results/live3_runs.jsonl` | 636,399,015 | 244,980 | `3da20852700f7842b8d6583789b702727c4b8f4896edd32b7603569f04da0f08` |

- live2：90,866 行，无重复 key（key = provider|task_id|condition|repeat）；缺失 key 154,114（244,980 − 90,866）。
- live3：244,980 行，无重复 key；无 task_passed 为空的记录；任务-条件组合 40,830 个全部有评分运行。
- JSONL 体积过大（live3 约 607 MB），不贴全文、不上传 Drive；以 hash 与计数为准，需要时可按 key 抽查。

## 2. 成本账本（sqlite）

| 文件 | 字节 | costs 表总行数 | release | reservation | settlement | sha256 |
|---|---|---|---|---|---|---|
| `artifacts/W12/live2_costs.sqlite3` | 121,614,336 | 272,657 | 90,857 | 90,943 | 90,857 | `c39512d4e7819d2808a4768b205070e625d89345d0ed1c43047df85135061a85` |
| `artifacts/W12/live3_costs.sqlite3` | 206,761,984 | 465,057 | 73,395 | 195,917 | 195,745 | `a0708d046a98649dc27a3c03e71f5ae7e86fb06feff6fd72cefd544fe8c4c993` |

- live2 ledger settlement 合计 $18.445265781（90,857 笔）；live3 ledger settlement 合计 $7.5485169（195,745 笔）。
- live2：settlement 90,857 笔 vs JSONL 记录 90,866 条，差 9 条——9 条均为 failed 的 deepseek 记录，其 reservation_id 在账本中无 settlement 行（失败发生在结算前，预留已释放未结算；属机制内行为，见证据 (f) §4）。
- live3：reservation 195,917 笔 vs settlement 195,745 笔，差 172 笔未结算（与 410 条未知费用运行相关；held 预留 $0.9551872 框住缺口，见证据 (f)）。
- 账本文件体积过大（116 MB / 198 MB），不上传 Drive；以 hash 与行数为准。

## 3. 汇总与裁决记录

| 文件 | 字节 | sha256 |
|---|---|---|
| `artifacts/W12/results/live3_run.json` | 5,743,514 | `60e8716f515b2a585d3ed1db5825cbb4896558c9ed84cdc8c9812de451a6208f` |
| `artifacts/W12/results/live3_verdict.json` | 3,278 | `b89257fa90a1966d6fba21693a716b1fa9c4e7897d1357053c3fb933bda66391` |
| `artifacts/W12/results/live2_run.json` | —（过期快照，见注） | `38837b3be33fb1d4bde757a378d55703f03d425b7ed2b033c31ea6b3da557f06` |
| `artifacts/W12/results/live2_verdict.json` | —（过期快照，见注） | `c95b688a543ee894a2b3fff10392f072c9f15e12b5b49166660481a6d367f104` |
| `artifacts/W12/live2_tasks.json` | 6,177,232 | 原始字节 `01a2b15ec51c6ea235640ee2dfd9cdc6c80f099110ddb9f237b7e08cf03a75d6`；预注册 hash 为 canonical 紧凑序列化口径 `sha256:221045bf9907f000e6085fa3a038b925a067864ece457eaa71b02dd3262549a8`（按生成器同款代码重算逐字一致，见证据 (c) §2.1） |

注：`live2_run.json` / `live2_verdict.json` 是 50,319 条过期快照（写于 2026-11-28T14:42:44Z，窗口截至 14:25:34Z），与 live2 JSONL 最终 90,866 条不符；引用 live2 汇总数字以 JSONL 为准。

## 4. 汇总文件关键字段（磁盘原文）

live3_run.json `totals`：runs 244,980；passed 165,571；failed 79,409；pass_rate 0.6758551718507634；priced_cost_usd_list_price_estimate "12.1305367"；reconciled_total_cost_usd "12.1531821"；invoice_cost_usd "unknown"；reserved_total_usd "1323.7092352"。

live3 verdict 块原文（见证据 (f) §5 与证据 (a) §5）。
