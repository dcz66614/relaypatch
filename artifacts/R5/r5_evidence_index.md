# RelayPatch R5 — 证据总清单（r5_evidence_index.md）

- 工作员：WS 工作员（同步 + R5 发送稿）。
- 日期：2026-11-29（UTC）。全部工作离线、零模型调用；未重跑 244,980 次调用；所有数字以磁盘为准，从原始文件重算。
- 状态：**定稿**（2026-11-29 ~06:5x GMT，全量核对完成后定稿）。
- 收尾补记：2026-11-29 ~07:40 GMT，R5 终审 FAIL 后补记（见 §6）；R5 正文（§1–§5）未改写。
- Drive 归档目录（沿用 R2/R3/R4 的目录）：**RelayPatch-R1-R2-evidence** — https://drive.google.com/drive/folders/1O3wiWVKj9RhyGD19lyElv6quroHVuL0j
- 本文件 Drive 链接：https://docs.google.com/document/d/1aEg9-jI1Vtel5-SZ_pDKcKtkPGmcqWq7/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true
- 背景：R4 终审 FAIL（`artifacts/R2/gpt_r4_verdict.md`，2026-11-29 04:36 GMT，同一对话第 4/5 轮，`FINAL_VERDICT: FAIL`）。R5 返工三项：费用按 GPT R4 §2 分拆 G3、P2-R4-01 三处修复、W11 三项实现 + 新发行候选验收。R5 是同一对话第 5/5 轮、最后一轮。

## 1. R5 返工概览

- **费用（WCD）**：G3 按 GPT R4 §2 分拆——OpenAI 64 笔 $1.1534336 计入 live3 lineage，DeepSeek 21 笔 $0.9289728 归属 live2；live3 三组上界：条件 $14.7016561、严格结构 $22.8509746、无假设 $26.3923396（回退口径条件 $13.5482225、严格结构 $21.6975410）；R4 数字 $15.6306289 / $23.7799474 / $27.3213124 已取代；live2 自身 43 笔 DeepSeek 重跑同价缺口已评估（最佳估计约 $0.0007，条件性时间窗上界 $0.063661417）。Canonical 文件 `artifacts/R5/cost_interval_r5.md`。
- **P2-R4-01（WCD）**：(a) 报告 `strict_reading_note` 改为正确表述（S0 计入分母作失败；S2a 排除重算）；(b) `release_decision.md` 改为 R5 上界口径；(c) 核心负例 9/9 → 10/10。验证器 18/18 通过（新增检查 16–18）；全量套件 276 测试通过（265 + 11 个 W11 新测试）。冻结的 `make_live3_results.py` 与 `live3_run.json` 仍保留 harness-error 旧 note（冻结记录，报告侧已修正）。
- **W11（WB + WF）**：文件访问 mount cover、资源限制（CPU 120 s / 地址空间 2 GiB / 进程数 256 / 文件描述符 256）、进程树终止三项均已实现并实测；证据 `artifacts/R5/w11_execution_safety.md`。剩余局限：具名路径遮盖非完整文件系统（`/tmp` 未遮盖）、非 root degraded 档只有网络隔离、无 seccomp/cgroups。按 GPT R4 §3.3 定性为“具有内核网络隔离的受限执行环境”，不是完整操作系统沙箱。
- **新发行候选（WE）**：新 wheel `artifacts/R5/release_candidate/relaypatch-0.0.1-py3-none-any.whl`（124,292 B，SHA256 `6e1f579a63f7d2fbdb743b595b051e6e966b9c6b2f3e2e12200a36049923d1a7`）；干净环境验收 12/13 步通过（第 13 步双供应商 live 探针未跑，离线范围；验收脚本为仅改路径的改编副本）；核心负例 10/10；最终 secrets 重扫 0 真命中。旧 wheel 两份副本未动，仍标注 NOT A CANDIDATE。是否发行仍待 R5 终审（只有 FINAL_VERDICT: PASS 才上传 GitHub 公开库）。
- **证据同步（WS，本文件）**：R5 改动/新文件 29 项全部上传 Drive 并逐项核对 MD5；Drive 与磁盘全量核对 112/112 MATCH（见 `artifacts/R5/drive_sha_check.md` 附录全量表）。

## 2. R5 文件总表（磁盘路径、大小、SHA256、Drive ID/链接、核对状态）

| 磁盘路径 | 大小 | SHA256 | Drive 文件 ID | 核对 | 说明 |
|---|---|---|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | 53517 | `77535d501931530b287c82542548d91748d9a678085fef0907d026cdcc491a48` | `1RTm8NrRnZFzKwzbDgc7WJjS9IziQP1J6` | **MATCH** | WB：W11 三项实现（mount cover / 资源限制 / 进程树终止） |
| `relaypatch/tests/test_recovery.py` | 47972 | `6a12e98a2e93770fe96e8676c5b82c96b87b06e6e77afcbda916d4d64009b676` | `1xtg_z_V2p5dQbC-QYGV-DY3pMXoyyvRG` | **MATCH** | WB：11 个 W11 新测试；全量套件 276 |
| `artifacts/R5/w11_execution_safety.md` | 23958 | `95f62c111166c3282f068005a33f1739841ff67ed97ffd16d4dec71417520308` | `1ZNTxF35i0V01Wu80lLS1uchgJ4Ivzc27` | **MATCH** | WB：W11 三项实测证据（新） |
| `artifacts/R5/cost_interval_r5.md` | 25140 | `164ab0678ef59c2c79d9441ffef56ee88f0c893d019aa6ff15668f0a6b2d226c` | `1xF7Xxd6HdurfKjYrgfhV2lExR6lCpv66` | **MATCH** | WCD：R5 费用 canonical 文件（新） |
| `artifacts/R5/p2_r4_01_fix.md` | 18586 | `fd27e5326e7aa7a22c40040ba804cecf663125204b9bafd971a8a515c073d935` | `165y-yprDVlqwG1AqME54TkmxVdLbzR9G` | **MATCH** | WCD：P2-R4-01 三处修复对照（新） |
| `artifacts/R4/cost_interval.md` | 47011 | `e3820cbc7dbf289f1e4e2af440498c26973ccba94cd025384f25d614f315c16f` | `10qBik-Zf9gdj3OXt9V_ImrxkHsMZGCwm` | **MATCH** | WCD：顶部加 dated “R5 更正”小节 |
| `artifacts/R3/attempt_reconciliation.md` | 30247 | `9f9521d8dde43c93ec28365c6fae371bc7c4a78c7278533471eec54c6146c77d` | `1G7QfYvpbNZb-5x8u2yal14Cup-rt5O0_` | **MATCH** | WCD：顶部加 dated “R5 更正”小节 |
| `artifacts/W12/live3.md` | 36245 | `563a37a63e3ab14d672751f229d5c6e6f96ea61e63167a19252b0cff9db90da3` | `1EtWl5dz1GWXPWL0J53ZsVuPr6rn5-xqQ` | **MATCH** | WCD：费用节改为 R5 口径；末尾新增 R5 一节 |
| `artifacts/W13/report.json` | 36226 | `6b81a94a5c0110b5cc5b17a01ad9850f23da149b38d0f0829a57f454a0b1d18f` | `1dIxg_uinR05X46Ui3O9HweiGVWo7Xd3W` | **MATCH** | WCD：经构建器重建（strict_reading_note 已正 + R5 费用口径） |
| `relaypatch/examples/report.html` | 29187 | `95897106b79b0d31148b0610d28b9ca6cad9c867b7ea7deba32c004e59bb896b` | `1bmdVyFuXn4p8dZGHHX_QpJeGce5cO_LG` | **MATCH** | WCD：经构建器重建（同 report.json） |
| `relaypatch/relaypatch/report.py` | 54039 | `ef7624f40e943460682d14d44afb33915f68518e5ecc8e576a987552b266b5e4` | `14iNc7GYPwyrOuqWyEU3gi0sGtosqNNMc` | **MATCH** | WCD：新增 CORRECTED_STRICT_READING_NOTE；limitations 改 R5 口径 |
| `artifacts/W14/release_decision.md` | 16925 | `237a13247087fdf65c36150c0ed508cb7c25cac1f3237d01eab9afb4b0b823e9` | `1vkvmRPpJon7zhD3danjIfQMje54dmdN0` | **MATCH** | WCD+WF：R5 上界口径 + 核心负例 10/10 + W11 三项已实现 |
| `relaypatch/README.md` | 10734 | `7a13fa41e33cefc47b662b0f3a8159c11c0a0a91a1e35837851b10e27f5bcb63` | `1CjNTlrBWl_TA6iG0Qc0cJttMjAAeE32C` | **MATCH** | WCD：费用措辞 R4 → R5 |
| `artifacts/W13/validate_report.py` | 14611 | `97a61fcb5fa41eb3b281d609426078127a278caab4f76921af6ac421cbf6b7df` | `1TjXLczxQw15AGWDffNZkoNTIQ30cdxWL` | **MATCH** | WCD+WF：新增检查 16–18；检查 18 已同步为 W11 三项已实现 |
| `relaypatch/tests/test_report.py` | 14611 | `6dec47c80e9cad4a8a628bb235ed9c294b6eaaa087e9e4be5059dd1839381248` | `15dxMy-CaRvEQjnnTlOjV0BiXjsQzw35c` | **MATCH** | WCD：新增 TestR5Fixes（2 个测试） |
| `artifacts/W13/report_validation.json` | 2508 | `066b73c7f9dae3a655747e972291e90f02ed9c0916511c144f60e3ca64962a97` | `1Jdw9z5DuX_XdFH-j8o4JvTN7MmUmMnre` | **MATCH** | WCD：验证器输出（18/18 通过） |
| `artifacts/R5/w11_status_update.md` | 14118 | `a17870e8a4fcf92c1be6c37e98a5dd8b2c01707e5212fc3132885d62fb5fa94e` | `1dZM8c4AF2Bfkiq5nycwBqG4Ahm3vt7-5` | **MATCH** | WF：W11 状态同步更新（新） |
| `artifacts/R5/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | 124292 | `6e1f579a63f7d2fbdb743b595b051e6e966b9c6b2f3e2e12200a36049923d1a7` | `1DfxnTmjawRtwoAuuPpM8tfYmaAmhkyqG` | **MATCH** | WE：新 wheel，R5 唯一发行候选（新） |
| `artifacts/R5/release_candidate/manifest.json` | 1451 | `cd1cb0b3d5ef770ae24e9f069acf5a425ede765ff3e0701204bbd8d202b2876d` | `1lOEZi20iuzYuDBLF8Ef03SCpGipgKJ1c` | **MATCH** | WE：新候选 manifest（新） |
| `artifacts/R5/release_candidate/install_matrix.json` | 2398 | `83a7490d08fd91151bbe757a58f77d0e6494b5cdadb3f262cc0f7ebdc43f959f` | `1vFKCmKLeq2EIdH_BIjdB_thHwgqgFsFa` | **MATCH** | WE：验收运行记录（新） |
| `artifacts/R5/release_candidate/negative_cases.json` | 1267 | `e16172717a9e8d39687ff44e7860776409329e614df8cd38320cbe1af5da2fa1` | `13IfUf4MtwOR4gUNHCzssEEIuobXmjoEb` | **MATCH** | WE：核心负例 10/10（新） |
| `artifacts/R5/release_candidate/config_check.json` | 305 | `3ed9fe4cc1e380c6c165ef46a2ada083e3512343d81df75b96d8c4002cc916d3` | `10Al8DDkiUw1GX4hppefA4TLqF9ItgLqw` | **MATCH** | WE：示例配置验证（新） |
| `artifacts/R5/release_candidate/savings_sweep.json` | 2152 | `c7f1099f243a8ffa1d11ff65dd821dd442d51cb63a2ca6403d07023c92e66203` | `1LGtLcKy70BuLEgixL8G1RTuKiGoj1Z75` | **MATCH** | WE：节省扫描（新） |
| `relaypatch/validation/package-check.json` | 1152 | `da891482bd4b5057159f65331443db6203ed5b06b0d10a1698d922c1788d90c7` | `1ajFpHUfj87E1RfeKrpx0mYODpY5P_Z_S` | **MATCH** | WE：验收 package-check（新 wheel hash/size） |
| `artifacts/R5/release_acceptance.md` | 13909 | `46c0796ade638fa6dae5047a3fce88e3b361681992ed3a35b46330af955dc256` | `1aRWNpoIf60zcqzVxpCLeYjkCiRUkwstq` | **MATCH** | WE：新候选验收报告（新） |
| `artifacts/R1/review_package.md` | 55481 | `760c4fe4ded8224f2cb3c012ea505047361277881373e561707558f16b95c365` | `1NSXkUo4DWJjwS20kFKCQBkF6CPOk4i2C` | **MATCH** | WS：新增 R5 一节；R5-1–R5-5 修正 |
| `tasks/progress.json` | 40826 | `fd4bfaf57880643ac60411d5f22361a22b35d70d01c5acb98c9d7ac7b2c086fc` | `1CjK5tU6r1RxrHoh7obkVkjbgMvpJtV5w` | **MATCH** | 收尾更新：overall_status R5_FAIL，current_task CLOSED；新增 R5 FAIL 记注 |
| `tasks/NEXT_ACTION.md` | 41300 | `1f37d6774470eaf900efa5cb23447adbf2df6afcf94fea49ac1a9870ad128b40` | `1Sj2FiukF5LoxffkK1lVlMFRdOojrtrQQ` | **MATCH** | 收尾更新：顶栏 R5 FAIL / 等 Sam 决定；原 R5 发送指示已失效 |
| `artifacts/R2/gpt_r4_verdict.md` | 16343 | `71f7769fa7e79fb82ce31c08c2e67ac4164fd28f6ca8242363fef3f8c8c542e0` | `1kS0C9pL0bw_xe-eoafpJbv-aL5DJZyLS` | **MATCH** | W0 已上传：GPT R4 裁决原文（FINAL_VERDICT: FAIL），本轮核对一致，未重传 |
| `artifacts/R2/gpt_r5_verdict.md` | 11632 | `85039e1ce96c6d6cada5136bcb52f60e28d76e6d1604098a8e7f2c3c5bebac1a` | `1XJKhJlk2wiqiBONDhJpEE1KhXvhDSXDP` | **MATCH** | 收尾已上传：GPT R5 裁决原文（FINAL_VERDICT: FAIL），MD5 已核对 |
| `artifacts/R5/drive_sha_check.md` | 31925 | `a38b2c63a1dbadccdcfbf4f9fbcb08c380366f627c49365bdd0f8c088d0e987f` | `1Q0DiSAxiW7d1HTsj0mSKepvy-0t1Iouj` | **MATCH** | WS：本轮全量核对表（新；112/112 MATCH） |
| `artifacts/R5/r5_evidence_index.md` | （本文件） | （自指，不在表内列出最终 SHA；最终版大小与 SHA256 见 WS 终报） | `1aEg9-jI1Vtel5-SZ_pDKcKtkPGmcqWq7` | **MATCH（补链后重传版，Drive MD5 已核对）** | WS：本文件 |

## 3. 全量核对结果

- 最终全量重核（2026-11-29 06:5x GMT）：Drive 目录 **112 个文件，112 个 MATCH，0 个 MISMATCH，0 个缺失，0 个多余文件**（R4 的 97 文件 + W0 的 `gpt_r4_verdict.md` + 本轮 14 个新上传）。本文件上传后目录为 114 个文件（+ 本核对表与本清单，均已逐项核对，见附录）。
- R4 的 97 文件中未改动的 82 个文件本轮未重传，逐项核对仍为 MATCH（含 4 个约 1.18 GB 原始文件：`live2_runs.jsonl`、`live3_runs.jsonl`、`live2_costs.sqlite3`、`live3_costs.sqlite3`）。
- 全量核对表见 `artifacts/R5/drive_sha_check.md`（Drive 链接见附录）；机器可读底表 `artifacts/R5/r5_final_compare.json`。

## 4. 未上传项（有意排除）

- `artifacts/R5/r5_send_draft.md`：发送稿，只存磁盘（与 R4 做法一致）；发送时以磁盘版为准。稿中 16+ 条 Drive 链接已逐条核对（与核对表逐字比对 + Drive 连接器当场复核文件 ID；发送时由主聊在云端浏览器逐个点开复核，见发送稿检查清单）。
- `artifacts/R5/r5_final_compare.json` / `r5_drive_list_final.json` / `r5_upload_log.json`：机器可读工作底表，随核对表备查（未上传）。
- `relaypatch/build/lib/relaypatch/report.py`：陈旧构建产物（R4 已排除），本轮亦不上传。
- 完整 transcript 全文：R4 定夺只传摘录（`artifacts/R4/scope_quotes_excerpt.txt`），不传全文。
- SQLite `-wal`/`-shm` 伴生文件：瞬时文件，不属于证据。

## 5. 未解决的缺口（R5 结束时）

1. **P1-R1-03 完整成本核算仍 OPEN**（GPT R4 裁决）：live3 真实总费用 UNKNOWN，发票 UNKNOWN；R5 三组上界是依赖假设的口径，不是已证实总额。
2. **G3 归属待 R5 裁决确认**：R4 已裁 OpenAI 64 笔计入 live3（ACCEPTED WITH LIMITATIONS）、DeepSeek 21 笔归属 live2（REJECTED）；若 R5 推翻分拆，回退为条件 $13.5482225、严格结构 $21.6975410。
3. **冻结记录残留**：冻结的 `make_live3_results.py`（:957–960）与 `live3_run.json`（`strict_reading_note`）仍保留 harness-error 旧文（冻结记录，报告侧已修正）。
4. **W11 剩余局限**：非 root degraded 档只有网络隔离、无文件隔离；具名路径遮盖非完整文件系统；无 seccomp/cgroups。W11 完整合同是否就此关闭，待 GPT R5 裁决。
5. **正式结论不变**：live3 正式 verdict 仍为 INCONCLUSIVE；P1-R1-04 仍 INCONCLUSIVE；W09 仍走路径 (b)（合同缺口保留）。

## 6. R5 收尾（2026-11-29 ~07:40 GMT，离线；主 agent 执行）

- R5 终审 FAIL（发送 2026-11-29 07:24 GMT，同一对话第 5/5 轮、最后一轮，GPT-6.2 Extra High，GPT 工作 6 分 56 秒，回复完整取回）。本对话终审到此结束，无剩余轮次；不上传 GitHub。
- 接受的：G3 分拆、P2-R4-01 三项指定修复、证据同步 112/112、新 wheel 为 provisional release candidate（12/12 离线验收）、诊断库收缩主张；P1-R1-01 / P1-R2-01 / P1-R2-03 网络逃逸已关闭；正式 live3 结论仍 INCONCLUSIVE；P0 0。
- 三个新阻断（均阻止公开发行）：P1-R5-01 非 root degraded tier 无文件隔离；P2-R5-01 report.json verdict.reason 与 report.html 顶部摘要仍写 0.0226454（实际 $0.0196632 + $0.0029822）；P1-R5-02 新 wheel 双供应商 live probe（W14 第 13 步）未执行。
- 本节登记：`artifacts/R2/gpt_r5_verdict.md`（11,632 B，SHA256 `85039e1ce96c6d6cada5136bcb52f60e28d76e6d1604098a8e7f2c3c5bebac1a`）已上传 Drive（ID `1XJKhJlk2wiqiBONDhJpEE1KhXvhDSXDP`，MD5 `8ad8bfbfcad97f16915604422116d58d` 已核对）；`tasks/progress.json` 已改为 R5_FAIL / current_task CLOSED；`tasks/NEXT_ACTION.md` 顶栏已更新为 R5 FAIL / 等 Sam 决定（原 R5 发送指示已失效）。三文件均已原位更新到 Drive 并逐项核对 MD5（见 §2 更新行）。
- 收尾后目录共 115 个文件（R5 的 114 + 本裁决原文 1 个）。不做代码改动、不重建 wheel；下一步等 Sam 决定（是否开新对话继续终审、或先修三个阻断、或就此收尾）。

## 7. R6 同步（2026-11-29，Worker E，离线；R5 正文 §1–§6 未改写）

- R5 终审 FAIL（发送 2026-11-29 07:24 GMT，同一对话第 5/5 轮、最后一轮；裁决原文 `artifacts/R2/gpt_r5_verdict.md`，11,632 B，SHA256 `85039e1ce96c6d6cada5136bcb52f60e28d76e6d1604098a8e7f2c3c5bebac1a`，Drive ID `1XJKhJlk2wiqiBONDhJpEE1KhXvhDSXDP`，本轮核对仍 MATCH，未重传）。R6 返工三项：P1-R5-01 degraded tier 改为拒绝执行 + full-tier 遮盖扩至 20 目标 + 6 个新测试；P2-R5-01 报告 reason 改为正确拆分 + 验证器新增检查 19；P1-R5-02 live probe 免除证据 ESTABLISHED（适配器 5/5 逐字节一致）。新 wheel `f6cb106a…`（125,927 B）；干净环境验收 12/12 离线步骤、第 13 步免除（未跑）；验证器 19/19 通过；全量套件 Ran 284, OK (skipped=1)。R5 wheel `6e1f579a…` 现标注 SUPERSEDED；W14 两份 `a0c54013…` 未动。冻结的 `live3_run.json`（`2c47f9b3…`）与 `make_live3_results.py`（`77f48658…`）未动；根 `MANIFEST.sha256`（`d0367615…`）未动。
- 本轮操作：**14 个原位更新 + 10 个新上传 = 24 项，逐项核对全部一致（24/24）**；另 `gpt_r5_verdict.md` 核对一致，未重传。本文件（§7 新增后）与 `artifacts/R6/drive_sha_check.md` 的上传核对见本节末与附录 R6 链接总表（`drive_sha_check.md` 行上传后补链，本文件为补链后重传版）。
- 全量核对：Drive 目录 **126 个文件，126 个 MATCH，0 个 MISMATCH，0 个缺失，0 个多余文件**（R5 收尾的 115 文件 + 本轮 11 个新上传）。全量核对表见 `artifacts/R6/drive_sha_check.md`；机器可读底表 `artifacts/R6/r6_final_compare.json`。

| 磁盘路径 | 大小 | SHA256 | Drive 文件 ID | 核对 | 说明 |
|---|---|---|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | 56251 | `25e0e21c9756537faf991fa4bddcc20f6ead37c0f380b32d1af18aa30287a8aa` | `1RTm8NrRnZFzKwzbDgc7WJjS9IziQP1J6` | **MATCH** | A2：degraded 拒绝 + 遮盖 5→20 目标 |
| `relaypatch/tests/test_recovery.py` | 64463 | `1b22ab148334225595e320857f4b3dca508947fb2e6cb1195846faab9aadc7d7` | `1xtg_z_V2p5dQbC-QYGV-DY3pMXoyyvRG` | **MATCH** | A2：6 个新测试；全量套件 284 |
| `relaypatch/relaypatch/report.py` | 56763 | `9463bdd51c952f7595a69d0f03b7be42a206341ae83813df8cad407778f49d2a` | `14iNc7GYPwyrOuqWyEU3gi0sGtosqNNMc` | **MATCH** | P2：新增 CORRECTED_VERDICT_REASON |
| `artifacts/W13/report.json` | 36310 | `8a8114d3f687e4ffb9932d56a6eb9fbc58149182f00ac82056a03fd4bf46250c` | `1dIxg_uinR05X46Ui3O9HweiGVWo7Xd3W` | **MATCH** | P2：reason 已修正（249 + 51 拆分） |
| `relaypatch/examples/report.html` | 29271 | `1fd5393f5eb18335999a35084d66da2146b59d112b8ec1339c08f11876fcd609` | `1bmdVyFuXn4p8dZGHHX_QpJeGce5cO_LG` | **MATCH** | P2：顶部摘要已修正 |
| `artifacts/W13/validate_report.py` | 16801 | `9fca094cfd4c249ef5b97402aeefd2364e1e01570c4640628324ef615178d640` | `1TjXLczxQw15AGWDffNZkoNTIQ30cdxWL` | **MATCH** | P2：新增检查 19 |
| `relaypatch/tests/test_report.py` | 17628 | `d55c952de1f2b91670647096ba7c65a2fde1031869d5233342eba9c3d4d95e46` | `15dxMy-CaRvEQjnnTlOjV0BiXjsQzw35c` | **MATCH** | P2：新增 TestR6Fixes（2 个测试） |
| `artifacts/W13/report_validation.json` | 2789 | `459e4ddc2f8c9b24fab47d9adf8c0012d48d2ef0a78702874de34ffb423a7734` | `1Jdw9z5DuX_XdFH-j8o4JvTN7MmUmMnre` | **MATCH** | P2：验证器输出（19/19 通过） |
| `relaypatch/validation/package-check.json` | 1365 | `29a8feac4b6bf1c675ee80bfebbbfebcaf94370649cf6c5eca5fe9a9ee5b816a` | `1ajFpHUfj87E1RfeKrpx0mYODpY5P_Z_S` | **MATCH** | WE：新 wheel hash/size + 免除 limitation |
| `artifacts/W12/live3.md` | 36528 | `019b3ea6b3e3ce93fa38981c050eeb40200baa98b156a5d1771195dd079912ee` | `1EtWl5dz1GWXPWL0J53ZsVuPr6rn5-xqQ` | **MATCH** | WS：:188 dated R6 更正 |
| `artifacts/R4/cost_interval.md` | 47212 | `bf525fb2d546fc245aa30c1ac76f1462748012dea9dfa3118f403620d89a8082` | `10qBik-Zf9gdj3OXt9V_ImrxkHsMZGCwm` | **MATCH** | WS：:177 J-3 行 dated R6 更正 |
| `artifacts/R1/review_package.md` | 66935 | `e75fd0cf8124f21d8653ec1a2a74e41de58a93dd9293cb09b8cb115aa82a0838` | `1NSXkUo4DWJjwS20kFKCQBkF6CPOk4i2C` | **MATCH** | WS：新增 R6 一节；:129 dated R6 更正；标题/状态改为 R6 |
| `tasks/progress.json` | 42800 | `fb5ab9d89a2eab46646a04451ab60557d03c1223977ac3fe8da4c02823211539` | `1CjK5tU6r1RxrHoh7obkVkjbgMvpJtV5w` | **MATCH** | WS：overall_status R5_FAIL_R6_PENDING，current_task R6 |
| `tasks/NEXT_ACTION.md` | 45025 | `3f12233ae38266b2e3d7dc564cdd9fe3ef13bf3d948e5d69d9dacc134417daf4` | `1Sj2FiukF5LoxffkK1lVlMFRdOojrtrQQ` | **MATCH** | WS：顶栏改为 R6 待发；新增 R6 同步一节 |
| `artifacts/R6/w11_degraded_fix.md` | 17516 | `d41fb97c02153f804c6a0f6683a2151adec3438a19e09475507e9e047b198a81` | `1FuIyfeu_cRuxbYa_jqSKMEc4dEVOfcqe` | **MATCH** | A2：P1-R5-01 修复证据（新） |
| `artifacts/R6/p2_r5_01_fix.md` | 17907 | `1b53eb6ace03f15f841795d66a809e7da0746423e8b8f4a5c8f7a7c7d9f79aca` | `1fDOHJQ-YFilQQD3T29HzTlV-Rzm_yvAi` | **MATCH** | P2：P2-R5-01 修复对照（新） |
| `artifacts/R6/live_probe_exemption.md` | 12817 | `5a7f0dd2f701b7e2a037fdc2390da559d4c5610e63395eb122240dd2f9db6438` | `1SS-0xXIo0yadUzODjtkP5MPK5wrFu5s7` | **MATCH** | C：P1-R5-02 免除证据链（新） |
| `artifacts/R6/release_acceptance.md` | 16670 | `5fc712e61075fb2dcd3ccc8b74c8754552eb95357e7dbe82aefcf2360fc69743` | `12nsXPg1xjT28ysGSTI1d2bvr3CLy1UxP` | **MATCH** | WE：R6 新候选验收报告（新；freeze 表 live3.md 已更正为 R6 哈希） |
| `artifacts/R6/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | 125927 | `f6cb106ad092c75fb5f46455d73e5ff06e30353fd625fa2871c89a190fb376aa` | `19gPt5Rxr4Y2FEAOh6ZUNSJ2J-g-Gy8AK` | **MATCH** | WE：新 wheel，R6 唯一发行候选（新） |
| `artifacts/R6/release_candidate/install_matrix.json` | 2687 | `73ad926a0313872ab6a6823498fc47a244f853528cd707cb730f09e39c1daa64` | `1CcWxJQrVUBIO83yuySUtrgsuh5ZQiLpq` | **MATCH** | WE：验收运行记录（新） |
| `artifacts/R6/release_candidate/negative_cases.json` | 1267 | `e16172717a9e8d39687ff44e7860776409329e614df8cd38320cbe1af5da2fa1` | `1e4XwW1xnoxzPMigxSgGdAVx4CIsih_gu` | **MATCH** | WE：核心负例 10/10（新；内容与 R5 相同） |
| `artifacts/R6/release_candidate/config_check.json` | 305 | `3ed9fe4cc1e380c6c165ef46a2ada083e3512343d81df75b96d8c4002cc916d3` | `1aSGxI-LVi_C5mjOjm3DQk6gX3wCFjiy-` | **MATCH** | WE：示例配置验证（新；内容与 R5 相同） |
| `artifacts/R6/release_candidate/savings_sweep.json` | 2152 | `5a000668d8b2d8abfe240d4c428fc095c432329622888cc88ccdbdcf236fb143` | `1hVcqqbK_o2TR20tteOxAhY6WW1WxB_Wb` | **MATCH** | WE：节省扫描（新） |
| `artifacts/R6/release_candidate/manifest.json` | 2332 | `226f2012fab4cbdf0ff2b837364259025bda887a631a3f042022e83de3def73c` | `1idgFS0BWlM745KOqnCjkSQz3Z2JbLkWP` | **MATCH** | WE：新候选 manifest（新；freeze 表 live3.md 已更正为 R6 哈希） |
| `artifacts/R2/gpt_r5_verdict.md` | 11632 | `85039e1ce96c6d6cada5136bcb52f60e28d76e6d1604098a8e7f2c3c5bebac1a` | `1XJKhJlk2wiqiBONDhJpEE1KhXvhDSXDP` | **MATCH** | 收尾已上传：GPT R5 裁决原文，本轮核对一致，未重传 |
| `artifacts/R6/drive_sha_check.md` | 35401 | `212bac1352498b91b98ddb289fbcb8f3c2601698200fe22f22232bab574e773f` | `1PiUFMX8aplU9llayMSd67ken7uM3CwLL` | **MATCH** | WS：本轮全量核对表（新；126/126 MATCH；§8 收尾补记） |
| `artifacts/R5/r5_evidence_index.md` | （本文件） | （自指，不在表内列出最终 SHA；最终版大小与 SHA256 见 WS 终报） | `1aEg9-jI1Vtel5-SZ_pDKcKtkPGmcqWq7` | **MATCH（补链后重传版，Drive MD5 已核对）** | WS：本文件（§7 新增） |

> 收尾补记（主 agent，2026-11-29 ~09:35 GMT）：manifest 与验收报告的 freeze 表曾把 live3.md 记为 R5 哈希 `563a37a6…`，已更正为 R6 哈希 `019b3ea6…`（见核对表 §8）；manifest 新 SHA `226f2012…`、验收报告新 SHA `5fc712e6…`、核对表新 SHA `212bac13…`，目录仍 126 个文件、126/126 MATCH。

## 8. R7 同步（2026-11-29，Worker E，离线；R5 正文 §1–§6 与 R6 正文 §7 未改写）

- R6 终审 FAIL（发送 2026-11-29 09:39 GMT，同一新对话第 1 轮；GPT 工作 12 分 6 秒；裁决原文 `artifacts/R2/gpt_r6_verdict.md`，10,970 B，SHA256 `e65f1e636f819ec7bd53c3f4a7bde613f1456a5420d9c0bbe304424df23e6da7`，Drive ID `16dwTKQbalAvvWgFLk7Im0t9ADCqg22DM`，本轮新上传）。赢的四项：P1-R5-01 CLOSED（窄义）、P2-R5-01 CLOSED、P1-R5-02 免除 ACCEPTED（仅适配器范围）、R6 wheel 为 provisional release candidate；正式 live3 结论仍 INCONCLUSIVE；P0 0。两个新阻断：P1-R6-01 子 netns 进程逃逸（OPEN）、P2-R6-02 W11 状态声明与新证据不一致（OPEN）。R7 返工两项：P1-R6-01 按路径 (a) 以 PID namespace 机制关闭（launcher 作新 PID namespace 的 PID 1；nested-netns + setsid 回归测试证明正常结束与超时后均无残留；全量套件 Ran 297 OK；验证器 20/20）；P2-R6-02 措辞同步 + 检查 20（`release_decision.md` R7 更新与占位填入、`verifiers.py` 措辞 patch 已应用、检查 18 修订；验证器 20/20）。新 wheel `2887c253…`（127,932 B，41 条目）；干净环境验收 12/12 离线步骤、第 13 步免除（未跑）；核心负例 10/10；secrets 重扫 0 真命中。R6 wheel `f6cb106a…` 现标注 SUPERSEDED；W14 两份 `a0c54013…` 未动。冻结的 `live3_run.json`（`2c47f9b3…`）与 `make_live3_results.py`（`77f48658…`）未动；根 `MANIFEST.sha256`（`d0367615…`）未动。W11 整体仍 NOT CLOSED（待 R7 裁定）；live3 仍 INCONCLUSIVE。
- 本轮操作：**10 个原位更新 + 总清单原位更新 1 个（本文件）+ 12 个新上传 = 23 项，逐项核对全部一致（23/23）**；另 `gpt_r5_verdict.md` 核对一致，未重传。本文件（§8 新增后）与 `artifacts/R7/drive_sha_check.md` 的上传核对见本节末与附录 R7 链接总表（`drive_sha_check.md` 行上传后补链，本文件为补链后重传版）。
- 全量核对：Drive 目录 **138 个文件，138 个 MATCH，0 个 MISMATCH，0 个缺失，0 个多余文件**（R6 收尾的 126 文件 + 本轮 12 个新上传）。全量核对表见 `artifacts/R7/drive_sha_check.md`；机器可读底表 `artifacts/R7/r7_final_compare.json`。

| 磁盘路径 | 大小 | SHA256 | Drive 文件 ID | 核对 | 说明 |
|---|---|---|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | 62877 | `4643abb10994a25a7fe1b3b5b09ca6942ba274d270fd0ec6db41b8d21eb585b2` | `1RTm8NrRnZFzKwzbDgc7WJjS9IziQP1J6` | **MATCH** | A：PID namespace 机制（`-p -f` + PID-1 launcher）+ 措辞 patch |
| `relaypatch/tests/test_recovery.py` | 69263 | `002b6e3600ece20c41ce167dbf6e6b081e4195b69196702171ded5eadd052097` | `1xtg_z_V2p5dQbC-QYGV-DY3pMXoyyvRG` | **MATCH** | A：子 netns 回归测试 2 项；全量套件 297 |
| `relaypatch/tests/test_report.py` | 26220 | `9477bbf97e155f041ce4347bb4f5e83a13c4564fedbfe4d043e053e01dfc8bdd` | `15dxMy-CaRvEQjnnTlOjV0BiXjsQzw35c` | **MATCH** | B：检查 20 fixture 测试 12 个 |
| `artifacts/W13/validate_report.py` | 25471 | `e18740615e7250bede0ed950ac812f4b9a5f568ca0922588d74e2ae662c97186` | `1TjXLczxQw15AGWDffNZkoNTIQ30cdxWL` | **MATCH** | B：新增检查 20；检查 18 修订 |
| `artifacts/W14/release_decision.md` | 22231 | `7fdb8af7be6c1becaab4f433d17d38051eb90e0242edb18fd1c2c5fb0ee7e261` | `1vkvmRPpJon7zhD3danjIfQMje54dmdN0` | **MATCH** | B：R7 更新 + 占位填入路径 (a)；W11 仍 NOT CLOSED |
| `relaypatch/validation/package-check.json` | 1388 | `036fb773d939ed9e70fe1d86f1f01038790a76985f8bdd31e1d4062b1f0c9bdb` | `1ajFpHUfj87E1RfeKrpx0mYODpY5P_Z_S` | **MATCH** | D：新 wheel hash/size + R7 免除措辞 |
| `artifacts/W13/report_validation.json` | 3053 | `4364dcc935c5ffc77175f4f0100d9d7489d129ecc0fed6cf2113085499fe8364` | `1Jdw9z5DuX_XdFH-j8o4JvTN7MmUmMnre` | **MATCH** | D：验证器输出（20/20 通过） |
| `tasks/progress.json` | 44228 | `3334f3d9297b9724ec117183854746d617193ccc14e76f1dee6568b683c1c34e` | `1CjK5tU6r1RxrHoh7obkVkjbgMvpJtV5w` | **MATCH** | WS：overall_status R6_FAIL_R7_PENDING，current_task R7；新增 R6 FAIL 记注 |
| `tasks/NEXT_ACTION.md` | 49002 | `bfad4da5bda4d55b55128449e287d4bafe097f2d2f2733afed5a28baa18833cf` | `1Sj2FiukF5LoxffkK1lVlMFRdOojrtrQQ` | **MATCH** | WS：顶栏改为 R7 待发；新增 R7 同步一节 |
| `artifacts/R1/review_package.md` | 74787 | `28ceb170b718fbae7bde908f76624d56df86c39bd8d4b791c4ba31c52149df8c` | `1NSXkUo4DWJjwS20kFKCQBkF6CPOk4i2C` | **MATCH** | 主 agent：新增 R7 一节；标题/状态改为 R7 |
| `artifacts/R2/gpt_r6_verdict.md` | 10970 | `e65f1e636f819ec7bd53c3f4a7bde613f1456a5420d9c0bbe304424df23e6da7` | `16dwTKQbalAvvWgFLk7Im0t9ADCqg22DM` | **MATCH** | WS：GPT R6 裁决原文（FINAL_VERDICT: FAIL），新上传 |
| `artifacts/R7/p1_r6_01_fix.md` | 18534 | `63d3ea02922dc0acf16ba3c56eb47984127b34f842492bf6c401ab01054b4eb9` | `19YmoESNw1WHWd4xcF6tk7pXSe1sOPaya` | **MATCH** | A：P1-R6-01 路径 (a) 修复证据（新） |
| `artifacts/R7/p2_r6_02_fix.md` | 36529 | `6838211e375bb0952eee7756da3bf2041d4a71a2a1e0fb952fc5b06bc2120006` | `1Pnf4EOxrj_WDdfhZ49hgfGrW4iodnker` | **MATCH** | B：P2-R6-02 修复对照 + 收尾（新） |
| `artifacts/R7/verifiers_wording_patch.md` | 19378 | `f5281afd916b8b27b1e56a66941917f2cf26dc62f293bd1a084c1e6370b107db` | `1Y0VBh_8ET2KO62o4qgiXpz9dq4cjGECg` | **MATCH** | B：措辞 patch（B4 已更正；已全部应用）（新） |
| `artifacts/R7/release_acceptance.md` | 21487 | `447cbaaec28867ceafadae5a321d21d9c54ca527c2342f3d28ed2f426e7cf8ec` | `153iCEPJaJKpwrF9b7SJ65O61frZepYEy` | **MATCH** | D：R7 新候选验收报告（新） |
| `artifacts/R7/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | 127932 | `2887c2531709b750370e068ee303e520922e23ba66a28683f515e2e721dad209` | `1JnDLcU33TGhSCGorzTFBJEKvjVeyBbPU` | **MATCH** | D：新 wheel，R7 唯一发行候选（新） |
| `artifacts/R7/release_candidate/install_matrix.json` | 2710 | `862d54cf647450bff330ee5fffdfee9d5f61e828065ceae03f10bf8956cbe50b` | `12hDgFP4WN-BYy6yVUJ6w-ksSaKue1Rte` | **MATCH** | D：验收运行记录（新） |
| `artifacts/R7/release_candidate/negative_cases.json` | 1267 | `e16172717a9e8d39687ff44e7860776409329e614df8cd38320cbe1af5da2fa1` | `1eUXKNlGUxWwFWLSZLK10l3scDd5aZYCt` | **MATCH** | D：核心负例 10/10（新；内容与 R5/R6 相同） |
| `artifacts/R7/release_candidate/config_check.json` | 305 | `3ed9fe4cc1e380c6c165ef46a2ada083e3512343d81df75b96d8c4002cc916d3` | `1o3A13NwcyGI1t5U7T4192jxzDFY7S_kq` | **MATCH** | D：示例配置验证（新；内容与 R5/R6 相同） |
| `artifacts/R7/release_candidate/savings_sweep.json` | 2152 | `5a000668d8b2d8abfe240d4c428fc095c432329622888cc88ccdbdcf236fb143` | `1FkDtcnnOdTA9DNoFFkjpmP9Tf1fbJKag` | **MATCH** | D：节省扫描（新；内容与 R6 相同） |
| `artifacts/R7/release_candidate/manifest.json` | 2375 | `fcb479c1e2224a3bc00fb6db9ed3a436a9dcbc39309d6cd5b8d0a704773b81ca` | `1ix5B1ygC9BG_Qgd2B8VTqIiGtV3m8pJp` | **MATCH** | D：新候选 manifest（新） |
| `artifacts/R2/gpt_r5_verdict.md` | 11632 | `85039e1ce96c6d6cada5136bcb52f60e28d76e6d1604098a8e7f2c3c5bebac1a` | `1XJKhJlk2wiqiBONDhJpEE1KhXvhDSXDP` | **MATCH** | 收尾已上传：GPT R5 裁决原文，本轮核对一致，未重传 |
| `artifacts/R7/drive_sha_check.md` | 37677 | `c4c48af2db3ff52be2eead7f737dbc5cab9187b73c33260320e9e7e23f250e4f` | `1zXk_nE9yl2Gxetrq7t4w4K5zmCeEObgA` | **MATCH** | WS：本轮全量核对表（新；138/138 MATCH；§8 补记：review_package.md R7 一节已加） |
| `artifacts/R5/r5_evidence_index.md` | （本文件） | （自指，不在表内列出最终 SHA；最终版大小与 SHA256 见 WS 终报） | `1aEg9-jI1Vtel5-SZ_pDKcKtkPGmcqWq7` | **MATCH（补链后重传版，Drive MD5 已核对）** | WS：本文件（§8 新增） |

> 收尾补记（主 agent，2026-11-29 ~11:4x GMT）：R7 协调员终报指出 `review_package.md` 本轮未新增 R7 一节，主 agent 按 R5/R6 纪律补写了 R7 一节（`## R7 更新` + R7-01–R7-04；标题/状态改为 R7），新 SHA `28ceb170…`（74,787 B），已原位更新到 Drive 并核对 MD5；本节操作计数同步更新为 23 项（23/23 一致）；核对表新 SHA `c4c48af2…`。

## 9. R8 同步（2026-11-29，Worker E，离线；R5 正文 §1–§6、R6 正文 §7 与 R7 正文 §8 未改写）

- R7 终审 FAIL（发送 2026-11-29 11:31 GMT，同一新对话第 2 轮；GPT 工作 17 分 5 秒；裁决原文 `artifacts/R2/gpt_r7_verdict.md`，8,166 B，SHA256 `97e54c0cc96a14b86d3f54ce09addf7b564eb5c9bbaa4aafe4a8f21ad668dd12`，Drive ID `1R0rV3ld8Br-EtCiDBus2hkc7Et5svI3b`，本轮新上传）。赢的三项：P1-R6-01 CLOSED（路径 (a) PID namespace）、P2-R6-02 ACCEPTED（措辞同步 + 检查 20）、R7 wheel 为 provisional release candidate；正式 live3 结论仍 INCONCLUSIVE；P0 0。一个新阻断：P1-R7-01 全局 root UID 映射下 RLIMIT_NPROC 无法阻止 fork bomb（OPEN）。R8 返工两项：P1-R7-01 降权 + 沙箱内 NPROC（命令以内 uid 1000 运行，NPROC 在沙箱内设限；cgroup pids.max 本机实测不可用，未采用；fail-closed 兜底；新回归测试，全量套件 Ran 298 OK；验证器 20/20）；两项文档清理（检查 18 detail 补 PID namespace 说明；`test_recovery.py:221` whole-tree 用语已改写，两文件 0 命中）。新 wheel `6e865d4d…`（133,312 B，41 条目）；干净环境验收 12/12 离线步骤、第 13 步免除（未跑）；核心负例 10/10；secrets 重扫 0 真命中。R7 wheel `2887c253…` 现标注 SUPERSEDED；W14 两份 `a0c54013…` 未动。冻结的 `live3_run.json`（`2c47f9b3…`）与 `make_live3_results.py`（`77f48658…`）未动；根 `MANIFEST.sha256`（`d0367615…`）未动。W11 整体仍 NOT CLOSED（待 R8 裁定）；live3 仍 INCONCLUSIVE。
- 本轮操作：**9 个原位更新 + 总清单原位更新 1 个（本文件）+ 11 个新上传 = 21 项，逐项核对全部一致（21/21）**；另 `gpt_r6_verdict.md` 核对一致，未重传。本文件（§9 新增后）与 `artifacts/R8/drive_sha_check.md` 的上传核对见本节末与附录 R8 链接总表（`drive_sha_check.md` 行上传后补链，本文件为补链后重传版）。
- 全量核对：Drive 目录 **149 个文件，149 个 MATCH，0 个 MISMATCH，0 个缺失，0 个多余文件**（R7 收尾的 138 文件 + 本轮 11 个新上传）。全量核对表见 `artifacts/R8/drive_sha_check.md`；机器可读底表 `artifacts/R8/r8_final_compare.json`。

| 磁盘路径 | 大小 | SHA256 | Drive 文件 ID | 核对 | 说明 |
|---|---|---|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | 83864 | `b860cdb7496823aac16b976776dc4151ed83ba59e87d64141112fd56f2452fb8` | `1RTm8NrRnZFzKwzbDgc7WJjS9IziQP1J6` | **MATCH** | A：降权 + 沙箱内 NPROC（P1-R7-01） |
| `relaypatch/tests/test_recovery.py` | 75117 | `11e387c3d9e15850529bccd9005e9ea60b12bf18a12cb3bd38ce465992bc852b` | `1xtg_z_V2p5dQbC-QYGV-DY3pMXoyyvRG` | **MATCH** | A：新回归测试；:221 whole-tree 已改写；全量套件 298 |
| `artifacts/W13/validate_report.py` | 25615 | `3dd5bd6e780de63d244a57e934287ff58d412ce01f9b0fc0f01e3aa08363a360` | `1TjXLczxQw15AGWDffNZkoNTIQ30cdxWL` | **MATCH** | B：检查 18 detail 补 PID namespace 说明 |
| `artifacts/W14/release_decision.md` | 27571 | `5cfd5898d46ef1633c8c38b77582d13aa409d4f98ede9525fc068be1f6ecf70d` | `1vkvmRPpJon7zhD3danjIfQMje54dmdN0` | **MATCH** | A：R8 更新 + W11  dated 更正 |
| `relaypatch/validation/package-check.json` | 1388 | `89d039eb2854e1ccce4a48854351799357996e528272f940d2b247d77fbd0e5a` | `1ajFpHUfj87E1RfeKrpx0mYODpY5P_Z_S` | **MATCH** | D：新 wheel hash/size + R8 免除措辞 |
| `artifacts/W13/report_validation.json` | 3141 | `3e61b3cc2d015d7677ee31745bfd51ea8dc8846bf43a59bcee9dd3fc82e5e7fe` | `1Jdw9z5DuX_XdFH-j8o4JvTN7MmUmMnre` | **MATCH** | D：验证器输出（20/20 通过） |
| `tasks/progress.json` | 45392 | `ec89339b12f2260212d4a5fc4c789798a0a55b22f9fa449739907050fb48e109` | `1CjK5tU6r1RxrHoh7obkVkjbgMvpJtV5w` | **MATCH** | WS：overall_status R7_FAIL_R8_PENDING，current_task R8；新增 R7 FAIL 记注 |
| `tasks/NEXT_ACTION.md` | 52963 | `5072948774428e1d34de63e27f9d41adc779287468d0828fdab09a63a29d96fa` | `1Sj2FiukF5LoxffkK1lVlMFRdOojrtrQQ` | **MATCH** | WS：顶栏改为 R8 待发；新增 R8 同步一节 |
| `artifacts/R1/review_package.md` | 85953 | `a0f8fbca416554a35e03cc32e24d5795a089d131e531ca30216d6b477f322631` | `1NSXkUo4DWJjwS20kFKCQBkF6CPOk4i2C` | **MATCH** | WS：新增 R8 一节；标题/状态改为 R8 |
| `artifacts/R2/gpt_r7_verdict.md` | 8166 | `97e54c0cc96a14b86d3f54ce09addf7b564eb5c9bbaa4aafe4a8f21ad668dd12` | `1R0rV3ld8Br-EtCiDBus2hkc7Et5svI3b` | **MATCH** | WS：GPT R7 裁决原文（FINAL_VERDICT: FAIL），新上传 |
| `artifacts/R8/p1_r7_01_fix.md` | 26940 | `029beea9f0c40522745bdcb579556bbedd5d2b4b5e5d942509b66e414b24b126` | `1H4vKPxa_G9vt-KY7AFIWc_UxvsTUzkvz` | **MATCH** | A：P1-R7-01 降权修复证据（新） |
| `artifacts/R8/doc_cleanup_r8.md` | 8186 | `e0fe118b2f7ebce0a300813ebba52abde099189ac9e3f10ec513c7d0d118f8e3` | `1ZlxNGiAbu-bDFZ2ZjjdP8C1Ym3cDjKUa` | **MATCH** | B：两项文档清理证据（新） |
| `artifacts/R8/release_acceptance.md` | 25508 | `c599e7579ba6fe745214a7bf920727b58746e05bbaa24b83a27ec347a3bb0ecb` | `1QKfwNQR-CgGQY_7UD8UA6nYfjZMfs-t4` | **MATCH** | D：R8 新候选验收报告（新） |
| `artifacts/R8/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | 133312 | `6e865d4de275e6dc33e122cb5f82b2ebe275a81482bcda099a191c5439039b97` | `1RmawS7YDIUDw7tqKkmiMytk4hLqOuMx5` | **MATCH** | D：新 wheel，R8 唯一发行候选（新） |
| `artifacts/R8/release_candidate/install_matrix.json` | 2710 | `8ad96950e7f64c77a2341369e38f9b3120451edf84b747eba04e9215b8669308` | `1vf8sRySvlr7zrB6jJ25Gb31-1rRawU8H` | **MATCH** | D：验收运行记录（新） |
| `artifacts/R8/release_candidate/negative_cases.json` | 1267 | `e16172717a9e8d39687ff44e7860776409329e614df8cd38320cbe1af5da2fa1` | `1vp8Fbrux_8ii55J7Arut2zzybACd4IV_` | **MATCH** | D：核心负例 10/10（新；内容与 R5/R6/R7 相同） |
| `artifacts/R8/release_candidate/config_check.json` | 305 | `3ed9fe4cc1e380c6c165ef46a2ada083e3512343d81df75b96d8c4002cc916d3` | `1dzrR3lN8Oo3i44gPPDmkexn1YCHO1tLW` | **MATCH** | D：示例配置验证（新；内容与 R5/R6/R7 相同） |
| `artifacts/R8/release_candidate/savings_sweep.json` | 2152 | `5a000668d8b2d8abfe240d4c428fc095c432329622888cc88ccdbdcf236fb143` | `1aczDdzNg0z5T6cHxrrrg6jTqO8yOscnz` | **MATCH** | D：节省扫描（新；内容与 R6/R7 相同） |
| `artifacts/R8/release_candidate/manifest.json` | 3484 | `739576b86676ef218e014b0a3d9c352c58f3319ca843caf2723b1d6c946b7a4c` | `1wQ1ttaDUb5VGWiiRimdKHtFBB_RbJclu` | **MATCH** | D：新候选 manifest（新） |
| `artifacts/R2/gpt_r6_verdict.md` | 10970 | `e65f1e636f819ec7bd53c3f4a7bde613f1456a5420d9c0bbe304424df23e6da7` | `16dwTKQbalAvvWgFLk7Im0t9ADCqg22DM` | **MATCH** | 收尾已上传：GPT R6 裁决原文，本轮核对一致，未重传 |
| `artifacts/R8/drive_sha_check.md` | 38360 | `7af71815a27f94d0983493748c657d7352ffead36f9531b7cfe02e13bd688654` | `10zGt26gt8PsLVFaTN_6RfM9_GsTqc09u` | **MATCH** | WS：本轮全量核对表（新；149/149 MATCH） |
| `artifacts/R5/r5_evidence_index.md` | （本文件） | （自指，不在表内列出最终 SHA；最终版大小与 SHA256 见 WS 终报） | `1aEg9-jI1Vtel5-SZ_pDKcKtkPGmcqWq7` | **MATCH（补链后重传版，Drive MD5 已核对）** | WS：本文件（§9 新增） |

## 10. R9 同步（2026-11-29，Worker E，离线；R5 正文 §1–§6、R6 正文 §7、R7 正文 §8 与 R8 正文 §9 未改写）

- R8 终审 FAIL（发送 2026-11-29 13:15 GMT，同一新对话第 3 轮；GPT 工作 18 分 21 秒；裁决原文 `artifacts/R2/gpt_r8_verdict.md`，10,935 B，SHA256 `6daee410d431e256d64b440dc139055ed5a7fbfde687febdf86bd3698d9f5698`，Drive ID `1gVTtlfTWrG_7bJnlDhMzooJNXqkyTlGa`，本轮新上传）。赢的三项：P1-R7-01 窄义复现 CLOSED（40-child fork 在第 19 个子进程后被阻止，exit 42 / FORK_BLOCKED）、两项文档清理 ACCEPTED（检查 18 detail 与 `:221` whole-tree 用语，验证器仍 20/20）、R8 wheel 为 provisional release candidate；正式 live3 结论仍 INCONCLUSIVE；P0 0。两个新阻断：P1-R8-01 setuid 特权重新获取（OPEN）；P1-R8-02 降权 UID 撞上宿主真实账户（OPEN）。R9 返工两项：P1-R8-01 launcher 命令子进程设不可撤销 PR_SET_NO_NEW_PRIVS（读回确认，失败 exit 125 拒绝运行；新对抗回归测试 5 项；Worker A 阶段全量套件 Ran 303 OK；宿主遮蔽：本 VM 宿主已设 NoNewPrivs=1，字面 GPT 复现本机不可获得）；P1-R8-02 运行时选定专用沙箱身份（subordinate 优先，否则保留范围 60000–61183 首个核实空闲可映射 id；无安全身份即 RelayError 拒绝运行；supplementary groups 在建 user namespace 前清空；新回归测试 4 项；全量套件 Ran 307 OK；验证器 20/20）。进程限制在新身份下重验仍被阻止（exit 42 / FORK_BLOCKED）。新 wheel `d33cf1b0…`（139,415 B，41 条目）；干净环境验收 12/12 离线步骤、第 13 步免除（未跑）；核心负例 10/10；secrets 重扫 0 真命中。R8 wheel `6e865d4d…` 现标注 SUPERSEDED；W14 两份 `a0c54013…` 未动。冻结的 `live3_run.json`（`2c47f9b3…`）与 `make_live3_results.py`（`77f48658…`）未动；根 `MANIFEST.sha256`（`d0367615…`）未动。W11 整体仍 NOT CLOSED（待 R9 裁定）；live3 仍 INCONCLUSIVE。另：`doc_cleanup_r8.md` 补 §6（Worker C），§0 item (b) 已完成。
- 本轮操作：**5 个原位更新 + 4 个同步文件原位更新（review_package、progress、NEXT_ACTION、本文件）+ 11 个新上传 = 20 项，逐项核对全部一致（20/20）**；`artifacts/R9/drive_sha_check.md` 的上传核对见本节末与附录 R9 链接总表（`drive_sha_check.md` 行上传后补链，本文件为补链后重传版）。
- 全量核对：Drive 目录 **160 个文件，160 个 MATCH，0 个 MISMATCH，0 个缺失，0 个多余文件**（R8 收尾的 149 文件 + 本轮 11 个新上传）。全量核对表见 `artifacts/R9/drive_sha_check.md`（附录为上传本文件前的 159 文件快照，本文件自身的上传核对见本节末补链行）；机器可读底表 `artifacts/R9/r9_final_compare.json`。

| 磁盘路径 | 大小 | SHA256 | Drive 文件 ID | 核对 | 说明 |
|---|---|---|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | 105679 | `ee516f51326ada71ce6aa5066b80b128124629c96af5b63670cd3513c3f24328` | `1RTm8NrRnZFzKwzbDgc7WJjS9IziQP1J6` | **MATCH** | A+B：no_new_privs + 专用身份/群组清除（P1-R8-01/02） |
| `relaypatch/tests/test_recovery.py` | 106583 | `dfe6b63f11b8f2397887c04bb70e119a1f2d96a5cf048d4c4d23b30d87e764ca` | `1xtg_z_V2p5dQbC-QYGV-DY3pMXoyyvRG` | **MATCH** | A：5 新测试；B：4 新测试；全量套件 307 |
| `artifacts/R8/doc_cleanup_r8.md` | 12880 | `9a4d0e1e7001def2faa45ef6b2c78933a8baa2bc4c8efbd96631fd3699f6f97c` | `1ZlxNGiAbu-bDFZ2ZjjdP8C1Ym3cDjKUa` | **MATCH** | C：§6 补记，§0 item (b) 已完成 |
| `artifacts/W14/release_decision.md` | 32160 | `d50bb5807ece5c104da991d66008a8b7403aeec41ea383b53b399432d2adcce7` | `1vkvmRPpJon7zhD3danjIfQMje54dmdN0` | **MATCH** | B：R9 更新 + W11 dated 更正 |
| `relaypatch/validation/package-check.json` | 1388 | `0342e583180edb6117783a579fae777786a98ce916de8b4e8b7c66718bddf48d` | `1ajFpHUfj87E1RfeKrpx0mYODpY5P_Z_S` | **MATCH** | D：新 wheel hash/size + R9 免除措辞 |
| `artifacts/R1/review_package.md` | 105348 | `b51549e1ce586a643ed90a9cf03936f8a907d433b39060bf265a0901a34cc921` | `1NSXkUo4DWJjwS20kFKCQBkF6CPOk4i2C` | **MATCH** | WS：新增 R9 一节；标题/状态改为 R9 |
| `tasks/progress.json` | 46728 | `c40399d7f001bc5d4bfb9ae5eef514df08b770a58c1f9cbdbc163e6af3cf69ff` | `1CjK5tU6r1RxrHoh7obkVkjbgMvpJtV5w` | **MATCH** | WS：overall_status R8_FAIL_R9_PENDING，current_task R9；新增 R8 FAIL 记注 |
| `tasks/NEXT_ACTION.md` | 59295 | `080fb3160aea0579de879627297997bcbdb4d7028d152320f121f0ed33402332` | `1Sj2FiukF5LoxffkK1lVlMFRdOojrtrQQ` | **MATCH** | WS：顶栏改为 R9 待发；新增 R9 同步一节 |
| `artifacts/R2/gpt_r8_verdict.md` | 10935 | `6daee410d431e256d64b440dc139055ed5a7fbfde687febdf86bd3698d9f5698` | `1gVTtlfTWrG_7bJnlDhMzooJNXqkyTlGa` | **MATCH** | WS：GPT R8 裁决原文（FINAL_VERDICT: FAIL），新上传 |
| `artifacts/R9/p1_r8_01_fix.md` | 25499 | `474263baaed33acfa0458cbc092a46e2dab3f3d59e51aecd800301f8ccbfd9b7` | `1jqYeCUzdT59DB2cogw5JjgWnmABCD8PB` | **MATCH** | A：P1-R8-01 权限边界修复证据（新） |
| `artifacts/R9/p1_r8_02_fix.md` | 35693 | `59c534d363b588771a41335c6d94f4134df5634d9311b41d7a659ba4bc8fcd4e` | `1rCFIQ2QRZFPmye13ukouSLW3IOJKFxuh` | **MATCH** | B：P1-R8-02 身份映射修复证据（新） |
| `artifacts/R9/release_acceptance.md` | 26290 | `909855d53ba09dc827bc7cd0202eea67e28d967ad07273376a669db8c8df7b5e` | `11RxTm6O4LJCoB3tROSVhe2FM-CgWXOtl` | **MATCH** | D：R9 新候选验收报告（新） |
| `artifacts/R9/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | 139415 | `d33cf1b0834678b08f066360bd599d8d4ca14dfa97ce30c8ff94866ead25dee8` | `1dejbRTWkWSm9u5VNmpmJGQJ86Uo2IzAy` | **MATCH** | D：新 wheel，R9 唯一发行候选（新） |
| `artifacts/R9/release_candidate/install_matrix.json` | 2710 | `e640a11772c85a75e275747424837ceb6044729db0f95d55d0fa2459fd211810` | `1XWDAbJjcdPJjddxz43XJACCqghgmZSTJ` | **MATCH** | D：验收运行记录（新） |
| `artifacts/R9/release_candidate/negative_cases.json` | 1267 | `e16172717a9e8d39687ff44e7860776409329e614df8cd38320cbe1af5da2fa1` | `1kb5G73zN38Gg42BBEA5XLncQlNd5bT0-` | **MATCH** | D：核心负例 10/10（新；内容与 R5/R6/R7/R8 相同） |
| `artifacts/R9/release_candidate/config_check.json` | 305 | `3ed9fe4cc1e380c6c165ef46a2ada083e3512343d81df75b96d8c4002cc916d3` | `1pjBK3E403vnOcUcdtJ5cW5gd0k2YS0C3` | **MATCH** | D：示例配置验证（新；内容与 R5/R6/R7/R8 相同） |
| `artifacts/R9/release_candidate/savings_sweep.json` | 2152 | `5a000668d8b2d8abfe240d4c428fc095c432329622888cc88ccdbdcf236fb143` | `1-eBuALSfyurkGhDW1emYyrsoMyvv6fN_` | **MATCH** | D：节省扫描（新；内容与 R6/R7/R8 相同） |
| `artifacts/R9/release_candidate/manifest.json` | 3735 | `3f3990272ab8460f601b314df83d97041939b9236f9c822946f28434c4b797a8` | `1HYZ-gbIEs2HFYiihzU2CYdugBgLaWdaK` | **MATCH** | D：新候选 manifest（新） |
| `artifacts/R9/drive_sha_check.md` | 40930 | `99fa124916b50c2294a213c992d058dfbd04038f13604716e1c35091d0e48919` | `1TpqHwvUNhmWteguprijCg-B1fUbNc4Mv` | **MATCH** | WS：本轮全量核对表（新；160/160 MATCH） |
| `artifacts/R5/r5_evidence_index.md` | （本文件） | （自指，不在表内列出最终 SHA；最终版大小与 SHA256 见 WS 终报） | `1aEg9-jI1Vtel5-SZ_pDKcKtkPGmcqWq7` | **MATCH（补链后重传版，Drive MD5 已核对）** | WS：本文件（§10 新增） |

## 11. R10 同步（2026-11-29，Worker E，离线；R5 正文 §1–§6、R6 正文 §7、R7 正文 §8、R8 正文 §9 与 R9 正文 §10 未改写）

- R9 终审 FAIL（发送 2026-11-29 14:50 GMT，同一新对话第 4 轮；GPT 工作 17 分 46 秒；裁决原文 `artifacts/R2/gpt_r9_verdict.md`，9,366 B，SHA256 `c7a7ab10fe138570a45b2f8e8f55df9bc0af4c0c350c25f8dc29e710de60118c`，Drive ID `1NrSzj0lJ5mGJ5gYd2n-d3OfXY8OH5C1t`，Worker C 已上传并核对）。赢的两项：P1-R8-01 CLOSED（PR_SET_NO_NEW_PRIVS + 读回确认，GPT 在真实 NoNewPrivs=0 root 宿主上经生产路径独立验证通过）、R9 wheel 为 provisional release candidate；正式 live3 结论仍 INCONCLUSIVE；P0 0。一个新阻断：P1-R8-02 跨运行泄漏 NOT CLOSED（GPT 经生产路径实测：Run A 以 UID 60000 创建 0600 文件，Run B 再次选中同一 (60000, 60000) 并读出 RUN_A_SECRET；无原子身份租约、未检查文件系统/ACL 所有权）。另两项非决定性测试/文档问题：test_no_safe_identity_refuses_run 的 70000 硬编码假设（真实 root 宿主上 70000 可映射）、NETNS_DENIED 表述不完整（组合 CLONE_NEWUSER|CLONE_NEWNET 可成功创建嵌套 netns）。R10 返工三项：P1-R8-02 每运行租约身份 + 残留扫描 + 每运行 tmpfs 隔离（Worker A；新回归测试 6 项；Worker A 阶段全量套件 Ran 313 OK）；两项额外修正（Worker B：70000 驱动修复 + 组合标志回归 2 项与 NETNS 表述更正；全量套件 Ran 315 OK）；新 wheel 验收（Worker D + 协调员补完 §10 续作：12/12 离线步骤、第 13 步免除、核心负例 10/10、secrets 重扫 0 真命中、适配器 5/5 与 R9 wheel 一致、拆包核对通过、建后套件 315 通过）。新 wheel `51d5f394…`（148,517 B，41 条目）；R9 wheel `d33cf1b0…` 现标注 SUPERSEDED；W14 两份 `a0c54013…` 未动。冻结的 `live3_run.json`（`2c47f9b3…`）与 `make_live3_results.py`（`77f48658…`）未动；根 `MANIFEST.sha256`（`d0367615…`）未动。W11 整体仍 NOT CLOSED（待 R10 裁定）；live3 仍 INCONCLUSIVE。R10 为最后一轮（同一新对话第 5/5 轮）；只有 FINAL_VERDICT: PASS 才上传 GitHub 公开库。
- 本轮操作：**8 个原位更新 + 11 个新上传 + 1 个 Worker C 已上传（gpt_r9_verdict.md，核对）+ 1 个已一致无需重传（doc_cleanup_r8.md）= 21 行，逐项核对全部一致**；`artifacts/R10/drive_sha_check.md` 与 `artifacts/R10/r10_final_compare.json` 的上传核对见本节末与附录 R10 链接总表（两文件行上传后补链，本文件为补链后重传版）。
- 全量核对：Drive 目录 **172 个文件，172 个 MATCH，0 个 MISMATCH，0 个缺失，0 个多余文件**（R9 收尾的 160 文件 + Worker C 上传的 gpt_r9_verdict.md 1 个 + 本轮 11 个新上传）。全量核对表见 `artifacts/R10/drive_sha_check.md`（附录为上传二核对文件前的 170 文件快照，二核对文件自身的上传核对见本节末补链行与 `r10_final_compare.json`）；机器可读底表 `artifacts/R10/r10_final_compare.json`（已上传 Drive，本轮新增）。

| 磁盘路径 | 大小 | SHA256 | Drive 文件 ID | 核对 | 说明 |
|---|---|---|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | 136883 | `8df19bf1ad4809294a8421dec1326ffc286a18a02fcf922e616b49477562ad23` | `1RTm8NrRnZFzKwzbDgc7WJjS9IziQP1J6` | **MATCH** | A：租约/残留扫描/tmpfs；B：docstring 一句 |
| `relaypatch/tests/test_recovery.py` | 139608 | `68e5ca7d52168da8f505b7e2588a360e397394cd1512db9ef7bb72c32a51481b` | `1xtg_z_V2p5dQbC-QYGV-DY3pMXoyyvRG` | **MATCH** | A：6 新测试；B：2 新测试 + NETNS 更正；全量套件 315 |
| `artifacts/R8/doc_cleanup_r8.md` | 12880 | `9a4d0e1e7001def2faa45ef6b2c78933a8baa2bc4c8efbd96631fd3699f6f97c` | `1ZlxNGiAbu-bDFZ2ZjjdP8C1Ym3cDjKUa` | **MATCH（已一致，无需重传）** | C：R9 补 §6；R10 未改动 |
| `artifacts/W14/release_decision.md` | 39017 | `7af6ead9f3aaaa784698cebd8284c607305ec3c92fc32cdda21b50215206e594` | `1vkvmRPpJon7zhD3danjIfQMje54dmdN0` | **MATCH** | A+B：R10 更新 + W11 dated 更正 |
| `relaypatch/validation/package-check.json` | 1520 | `d387c558e970f015311e89f80022a9651f70b489b19f40fe12de03b8ea4f4b9d` | `1ajFpHUfj87E1RfeKrpx0mYODpY5P_Z_S` | **MATCH** | D/协调员：新 wheel hash/size + R10 措辞 |
| `artifacts/R1/review_package.md` | 123114 | `c8eed7638107387cace3360185457dba70bab17d6706f19d46c5c3108d8e1586` | `1NSXkUo4DWJjwS20kFKCQBkF6CPOk4i2C` | **MATCH** | WS：新增 R10 一节 + R9 FAIL 记注 + R10 更正注记；标题/状态改为 R10 待发 |
| `tasks/progress.json` | 48020 | `df6640a11575900d999c119308ae4d571f355a665fdad8ed048f85126d74d7b4` | `1CjK5tU6r1RxrHoh7obkVkjbgMvpJtV5w` | **MATCH** | WS：Worker C 已置 R9_FAIL_R10_PENDING，current_task R10；R10 未改内容，原位同步（Drive 原为 R9 版） |
| `tasks/NEXT_ACTION.md` | 59826 | `c37c5606c19df4baa6c6f0cc82580a1db0904715a0562fc1654e3098e4134632` | `1Sj2FiukF5LoxffkK1lVlMFRdOojrtrQQ` | **MATCH（快照版；R10 同步节追加后的最终版见 `r10_final_compare.json`）** | WS：顶栏已是 R10 待发；R10 同步节待发送稿定稿后追加 |
| `artifacts/R2/gpt_r9_verdict.md` | 9366 | `c7a7ab10fe138570a45b2f8e8f55df9bc0af4c0c350c25f8dc29e710de60118c` | `1NrSzj0lJ5mGJ5gYd2n-d3OfXY8OH5C1t` | **MATCH** | WS：GPT R9 裁决原文（FINAL_VERDICT: FAIL），Worker C 新上传，已核对 |
| `artifacts/R10/p1_r8_02_crossrun_fix.md` | 30554 | `c6a875cfba9f76bdc5a7953570d6b5f46ad0ddf70fc4ea1969b2e0a6b94d56a7` | `1DjMLBwpg3okTLgRI4mbvQH-gdVCif1aB` | **MATCH** | A：P1-R8-02 跨运行泄漏修复证据（新） |
| `artifacts/R10/extra_fixes_r10.md` | 17864 | `3926f053dafc7d3f55f393a5038c28d93cc75c5116ede90859e32bd8254192ab` | `1Smi1sKo-nZJXc2xn78ulh5bOrG909BTl` | **MATCH** | B：两项额外修正证据（新） |
| `artifacts/R10/release_acceptance.md` | 29250 | `65ba5d712936b67943be0cffcff2d26cfae0270b85584cdf4dd57806345db740` | `1NGi2Da1j31iFBdfZTScnQ9cBvtICSAJD` | **MATCH** | D + 协调员 §10：R10 新候选验收报告（新；COMPLETE） |
| `artifacts/R10/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | 148517 | `51d5f394c2e3abeef08f76606e553da703bc9d03d6202d49692b3b582b42f44c` | `1Nu5S_iq71qsaGKO1B_Y6EUeUP2Zq8dz1` | **MATCH** | D：新 wheel，R10 唯一发行候选（新） |
| `artifacts/R10/release_candidate/install_matrix.json` | 2717 | `9d0d1b9367c6cb3c86d18745062e3bc3bea4e091d7ec4aa7c2a544f5ddfb426e` | `15V4a6wZUIrcrox5_gSCPelhwsiYWmYDe` | **MATCH** | D：验收运行记录（新） |
| `artifacts/R10/release_candidate/negative_cases.json` | 1267 | `e16172717a9e8d39687ff44e7860776409329e614df8cd38320cbe1af5da2fa1` | `1ULpxY5fAgNFPgjwdLXoQqJ_59kpJM7MD` | **MATCH** | D：核心负例 10/10（新；内容与 R5/R6/R7/R8/R9 相同） |
| `artifacts/R10/release_candidate/config_check.json` | 305 | `3ed9fe4cc1e380c6c165ef46a2ada083e3512343d81df75b96d8c4002cc916d3` | `1h6DtrVG9S3y9McBl-k192fBGEIKldkhp` | **MATCH** | D：示例配置验证（新；内容与 R5/R6/R7/R8/R9 相同） |
| `artifacts/R10/release_candidate/savings_sweep.json` | 2152 | `5a000668d8b2d8abfe240d4c428fc095c432329622888cc88ccdbdcf236fb143` | `1yW3yp_slVgmdsKMQDy7wOD8RidHOwiVJ` | **MATCH** | D：节省扫描（新；内容与 R6/R7/R8/R9 相同） |
| `artifacts/R10/release_candidate/manifest.json` | 3929 | `f79c991c16126a81a89aec177eeb125a609cfaad63f24e184d4d647b2b010b5e` | `16XwhjQfeAry2mAiS0fVWoppA6B8xWZtS` | **MATCH** | D/协调员：新候选 manifest（新） |
| `artifacts/R10/drive_sha_check.md` | 68176 | `45a70f9dff87f51e9b851bdfb72fe2e8845a3e2598ce2cee8ef928fd68780558` | `18EABWN11qtFYxBqd-m3FiNP3IS9hrDvK` | **MATCH** | WS：本轮全量核对表（新；170/170 附录快照 + 172/172 最终；v2 补填自身 ID 与最终复核补记） |
| `artifacts/R10/r10_final_compare.json` | 97691 | `0f873a7e567beffcc4c0102c086901f7ca1db31007450765e80d8f4b4f467745`（v1；最终 v2 的 SHA 见该文件自身 verification 小节） | `10zTcLAYCVz2KuUsUnsiaPD-66ga5_2yz` | **MATCH** | WS：本轮机器可读底表（新；已上传 Drive，172 行） |
| `artifacts/R5/r5_evidence_index.md` | （本文件） | （自指，不在表内列出最终 SHA；最终版大小与 SHA256 见 WS 终报） | `1aEg9-jI1Vtel5-SZ_pDKcKtkPGmcqWq7` | **MATCH（补链后重传版，Drive MD5 已核对）** | WS：本文件（§11 新增） |

## 12. R11 同步（2026-11-29，Worker E，离线；R5 正文 §1–§6、R6 正文 §7、R7 正文 §8、R8 正文 §9、R9 正文 §10 与 R10 正文 §11 未改写）

- R10 终审 FAIL（发送 2026-11-29 16:52 GMT，同一新对话第 5/5 轮、最后一轮；GPT 工作 10 分 04 秒；裁决原文 `artifacts/R10/gpt_r10_verdict.md`，10,965 B，SHA256 `0a5b7cb80a5d02ff5eb86eb086c576b3e01bc3687b68610a89d97a68fc8afc7c`，Drive ID `1c4YQYSeUpCb0mouHbc0q64VtNTd-YdEr`，本轮新上传并核对）。接受的：两项额外修正 ACCEPTED（70000 测试可移植性修复、NETNS 组合标志回归）、R10 wheel 为 provisional release candidate；正式 live3 结论仍 INCONCLUSIVE；P0 0。一个新阻断：P1-R8-02 仍 OPEN（生产启动参数无 `-i`、无独立 IPC namespace，POSIX 消息队列可跨运行泄漏；租约生命周期未绑定沙箱进程树——无 PR_SET_PDEATHSIG、TTL 3600 s 无续租、租约目录在 tempdir 下；残留扫描非严格 fail-closed）。另 /tmp 措辞不一致（`test_tmp_outside_worktree_isolated` 证明宿主 /tmp 哨兵不可见，而发行文件仍将 /tmp 树外可读列为保留限制）。R11 返工四项：IPC namespace 隔离（Worker A；两条候选均加 `-i` + `/dev/mqueue` 重挂载；新回归 12 项，Worker A 阶段全量套件 Ran 327 OK）；租约生命周期绑定（Worker B；三处 PR_SET_PDEATHSIG + 60 秒续租心跳 + stale 判定重做 + 租约目录迁至 `~/.local/share/relaypatch/`；新回归 9 项，全量套件 Ran 336 OK）；残留扫描严格 fail-closed（Worker A；8 处静默跳过全部改为抛 `RelayError`；7 项新扫描回归在 12 项内）；/tmp 措辞统一（Worker C；canonical 标准段落，R6–R10 的“/tmp 外部工作树可读”保留限制自 R10 起撤回，仅指 full tier 的 /tmp、/dev/shm、/var/tmp 三处）；新 wheel 验收（Worker D：12/12 离线步骤、第 13 步免除、核心负例 10/10、secrets 重扫 0 真命中、适配器 5/5 与 R10 wheel 一致、拆包核对通过、建后套件 336 通过）。新 wheel `ab753a97…`（160,100 B，41 条目）；R10 wheel `51d5f394…` 现标注 SUPERSEDED；W14 两份 `a0c54013…` 未动。冻结的 `live3_run.json`（`2c47f9b3…`）与 `make_live3_results.py`（`77f48658…`）未动；根 `MANIFEST.sha256`（`d0367615…`）未动。W11 整体仍 NOT CLOSED（待 R11 裁定）；live3 仍 INCONCLUSIVE。R11 在新 ChatGPT 对话发出（新对话第 1 轮，共 5 轮；旧对话 5/5 轮次已用完）；只有 FINAL_VERDICT: PASS 才上传 GitHub 公开库。
- 本轮操作：**7 个原位更新 + 16 个新上传 + 2 个核对文件 = 25 项，逐项核对全部一致**；`artifacts/R11/drive_sha_check.md` 与 `artifacts/R11/r11_final_compare.json` 的上传核对见本节末与附录 R11 链接总表（两文件行上传后补链，本文件为补链后重传版）。
- 全量核对：Drive 目录 **190 个文件，190 行 = 189 MATCH + 1 自指行**（`r11_final_compare.json` 自身，其 SHA 无法写入本文，见底表 verification.self），0 个 MISMATCH，0 个缺失，0 个多余文件（R10 收尾的 172 文件 + 本轮 16 个新上传 + 2 个核对文件）。准确口径：190 行 = 189 MATCH + 1 自指行；“190/190 MATCH”为简写，不得单独使用。全量核对表见 `artifacts/R11/drive_sha_check.md`（附录为上传二核对文件前的 188 文件快照，二核对文件自身的上传核对见本节末补链行与 `r11_final_compare.json`）；机器可读底表 `artifacts/R11/r11_final_compare.json`（已上传 Drive，本轮新增）。

| 磁盘路径 | 大小 | SHA256 | Drive 文件 ID | 核对 | 说明 |
|---|---|---|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | 183123 | `2757cb4191e9888c7eb3f42b83ed28315044d7d9f259b374644506457a14f3bf` | `1RTm8NrRnZFzKwzbDgc7WJjS9IziQP1J6` | **MATCH** | A+B：IPC（`-i` + mqueue 重挂载）+ 租约（PDEATHSIG + 续租 + 目录迁移）+ 扫描 fail-closed；全量套件 336 |
| `relaypatch/tests/test_recovery.py` | 221352 | `9c72f8fabbf69afc64baa60a9c150c40da819fc93dc37082b693893c1b4b199b` | `1xtg_z_V2p5dQbC-QYGV-DY3pMXoyyvRG` | **MATCH** | A+B：12 项 IPC/扫描新回归 + 9 项租约新回归；全量套件 336 |
| `artifacts/W14/release_decision.md` | 43488 | `0b66813925f11e31d3e186d70cbbe91f94358418c39886655bf5a91ae10ef222` | `1vkvmRPpJon7zhD3danjIfQMje54dmdN0` | **MATCH** | C：顶部加 `## R11 更新`（/tmp 措辞统一， dated R11 更正） |
| `artifacts/R10/p1_r8_02_crossrun_fix.md` | 33469 | `4a3f9921d3e913cb7d2f05a3dfa543cb3d55dfad5e9cb2a919067505a960e1cf` | `1DjMLBwpg3okTLgRI4mbvQH-gdVCif1aB` | **MATCH** | C：末尾追加 `## R11 补记`（/tmp 措辞统一） |
| `relaypatch/validation/package-check.json` | 1499 | `006e233d8962348d106fbe6d250465d9ce96743a8abd8e8744aa98cd1d44e61d` | `1ajFpHUfj87E1RfeKrpx0mYODpY5P_Z_S` | **MATCH** | D：新 wheel hash/size + R11 措辞 |
| `artifacts/R1/review_package.md` | 144129 | `f54d40c2c1d923b80836f2919446693a26ce9079ddaef97218cf00a4d8829831` | `1NSXkUo4DWJjwS20kFKCQBkF6CPOk4i2C` | **MATCH** | WS：新增 R11 一节（R11-01–R11-05）+ R10 FAIL 记注 + /tmp 措辞 dated 注记；标题/状态改为 R10 FAIL / R11 待发 |
| `tasks/progress.json` | 49434 | `c599480c8d64df919e6a49bb2473ccc867fe13d4ba7a53f5b185030c2faa1f23` | `1CjK5tU6r1RxrHoh7obkVkjbgMvpJtV5w` | **MATCH** | WS：改为 `R10_FAIL_R11_PENDING` / current_task `R11`，generated_on 2026-11-29T19:30:17Z，notes 追加 R10 裁决记注 |
| `tasks/NEXT_ACTION.md` | 66463 | `e92eeea7f926cb39e75d1fbb4bf7d4d1ea8a5f69bd31130a8a95b328ea5ff9af` | `1Sj2FiukF5LoxffkK1lVlMFRdOojrtrQQ` | **MATCH（快照版；R11 同步节追加后的最终版见 `r11_final_compare.json`）** | WS：顶栏已是 R10 FAIL / R11 待发；R11 同步节待发送稿定稿后追加 |
| `artifacts/R10/gpt_r10_verdict.md` | 10965 | `0a5b7cb80a5d02ff5eb86eb086c576b3e01bc3687b68610a89d97a68fc8afc7c` | `1c4YQYSeUpCb0mouHbc0q64VtNTd-YdEr` | **MATCH** | WS：GPT R10 裁决原文（FINAL_VERDICT: FAIL），本轮新上传，已核对 |
| `artifacts/R11/p1_r8_02_ipc_fix.md` | 25656 | `da53f96e11b4971ebd222e70242f93e9fb8c9a17d48fa3e3f6e81b0913ec7da4` | `1XnB7YLSexe7UPuJxE4tL0efxexheeJ0C` | **MATCH** | A：P1-R8-02 IPC 修复证据（新；12 项新回归，327 通过） |
| `artifacts/R11/p1_r8_02_lease_fix.md` | 19398 | `78b203ec313256f85f969fb189936543828735bf7ec38cd0e0af7bd2cb5eb473` | `1gT0o1xvuhg64p5PFahZNyi5gHfs5oKaz` | **MATCH** | B：P1-R8-02 租约生命周期修复证据（新；9 项新回归，336 通过） |
| `artifacts/R11/p1_r8_02_scan_failclosed_fix.md` | 13011 | `1df3e62e5e360ce3792b1420ba7697ca62411cf69f689c38db32432c8bbd69f6` | `1dAr_Qcr3rr082wNfbFfZc5fY4dKsTeTd` | **MATCH** | A：P1-R8-02 扫描 fail-closed 修复证据（新；7 项新扫描回归） |
| `artifacts/R11/tmpfs_wording_canonical.md` | 12895 | `bb14f99066e08fbd62addefa321824750722f1569c0c4a995a6a94f8a3cd1902` | `1ROYoJZXM-j_M8HesfSGhQs-TpsCpjeX0` | **MATCH** | C：/tmp 措辞统一 canonical 标准段落（新；纯文档） |
| `artifacts/R11/r11_prefix_leak_transcript.txt` | 609 | `1ffe17141455ac6a5ea2ef5d71e9ae09846154336f497bea54bd9374a79b3773` | `1cStuI4JiwvkIkhjxJoAgnYS6s91Uf24f` | **MATCH** | A：IPC 修复前泄漏笔录（新） |
| `artifacts/R11/r11_postfix_transcript.txt` | 768 | `b65cbba18f0cc66eb993ee8aadc39a6e06c36ad7ad8bdb978aae2d9d028ae855` | `1wlJnMHKep0zYfTaLQ5gMRydO2FG-zsnH` | **MATCH** | A：IPC 修复后笔录（新） |
| `artifacts/R11/r11_lease_prefix_transcript.txt` | 2644 | `c9124d980fd6ba1c0fbf87212022296d237cc4fa8e39a9a77bd95c064c25f276` | `1HxLTVTcsfBhecuRXCImow5pHuvFc90fl` | **MATCH** | B：租约修复前笔录（新） |
| `artifacts/R11/r11_lease_postfix_transcript.txt` | 1374 | `3c76dcf16f43da9b4f713851846dc6318687d3ac5b99af81f8ccfa2d4bc95e69` | `1LQz4nQhgqakn3yjHCqWfpSodScxB-WGL` | **MATCH** | B：租约修复后笔录（新） |
| `artifacts/R11/release_acceptance.md` | 34969 | `40108a548c41d03bf2bf8cccc2301743e0b61204751bf235fb7ca176ea31dc72` | `1G70cGDHOoS3n1e_SFKB_GfOTas-9LR24` | **MATCH** | D：R11 新候选验收报告（新；COMPLETE，12/12 + 第 13 步免除） |
| `artifacts/R11/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | 160100 | `ab753a971ea52e88645e4379ee5df90de24e3f5ca1ffa50ceae5338f48351a59` | `1Myc29lgYODl1PfA3b-p-VcTJCURvHUx0` | **MATCH** | D：新 wheel，R11 唯一发行候选（新） |
| `artifacts/R11/release_candidate/install_matrix.json` | 2718 | `8eaaea5e7ea84bf5033fa4df53db3365fd67e91c8aeecd631da2b2f9e022ad48` | `1-fCfZKSu5DlcGRIyWHizos0Ck8Zefq8i` | **MATCH** | D：验收运行记录（新） |
| `artifacts/R11/release_candidate/negative_cases.json` | 1267 | `e16172717a9e8d39687ff44e7860776409329e614df8cd38320cbe1af5da2fa1` | `1p0XnzY33kLjZV0Whf9LW7h493sxtvXYc` | **MATCH** | D：核心负例 10/10（新；内容与 R5/R6/R7/R8/R9/R10 相同） |
| `artifacts/R11/release_candidate/config_check.json` | 305 | `3ed9fe4cc1e380c6c165ef46a2ada083e3512343d81df75b96d8c4002cc916d3` | `1vShtW4dt3pGzH9M-jEHmGH6VQ2N5Q9us` | **MATCH** | D：示例配置验证（新；内容与 R5/R6/R7/R8/R9/R10 相同） |
| `artifacts/R11/release_candidate/savings_sweep.json` | 2152 | `5a000668d8b2d8abfe240d4c428fc095c432329622888cc88ccdbdcf236fb143` | `1kdFnCkIBr_rsFNNm9Nwyd2A75BL1g1_f` | **MATCH** | D：节省扫描（新；内容与 R6/R7/R8/R9/R10 相同） |
| `artifacts/R11/release_candidate/manifest.json` | 4595 | `9d6346a3c61568af658b9b838ca67a8943c3f4db6b5145ed5dbfd4ff4b31ced9` | `1qQWvHyMSYKZtb9ARC9J1xGuhSuMTPUQR` | **MATCH** | D：新候选 manifest（新） |
| `artifacts/R11/drive_sha_check.md` | 67591 | `e920923b1ff5119286031720a0c968c4350f0151b353424436f1c747ae6e1d20` | `1m1SezYbv8vtGH43IZOvInKNwa7j182Xo` | **MATCH** | WS：本轮全量核对表（新；188/188 附录快照 + 190 行最终；v2 补填自身 ID 与最终复核补记） |
| `artifacts/R11/r11_final_compare.json` | 110009 | `96d13fe39b5d1b12d1436b11f9a8d4358695baf48f319587abfd2afb22079f6a`（v1；最终 v2 的 SHA 见该文件自身 verification 小节） | `1rvdWEAdI8t1c9xRQk0YHXwVYQUzsjDhu` | **MATCH** | WS：本轮机器可读底表（新；已上传 Drive，190 行） |
| `artifacts/R5/r5_evidence_index.md` | （本文件） | （自指，不在表内列出最终 SHA；最终版大小与 SHA256 见 WS 终报） | `1aEg9-jI1Vtel5-SZ_pDKcKtkPGmcqWq7` | **MATCH（补链后重传版，Drive MD5 已核对）** | WS：本文件（§12 新增） |

## 13. R12 同步（2026-11-30，Worker E，离线；R5 正文 §1–§6、R6 正文 §7、R7 正文 §8、R8 正文 §9、R9 正文 §10、R10 正文 §11 与 R11 正文 §12 未改写）

- R11 终审 FAIL（发送 2026-11-29 ~19:55 GMT，同一新对话第 1/5 轮；GPT 工作 14 分 46 秒；裁决原文 `artifacts/R11/gpt_r11_verdict.md`，11,352 B，SHA256 `bee94b99c6ac89b1a9714a76855e9e9edbcae52da13fa624a64ec6e7ca2cfc6e`，Drive ID `1tQryWEww30HsZXliXlXneH2aC-JxWJYh`，本轮新上传并核对）。接受的：独立 IPC namespace CLOSED、`/dev/mqueue` 重挂载 CLOSED、POSIX MQ 隔离 CLOSED、System V IPC 隔离 CLOSED、残留扫描 fail-closed CLOSED、/tmp 措辞统一 ACCEPTED（附 P2 文档同步问题 R12-05）、R11 wheel 为 provisional release candidate；正式 live3 结论仍 INCONCLUSIVE；P0 0。一个新阻断：P1-R8-02 仅剩租约生命周期 OPEN（启动窗口孤儿约 2–5%、parent-death pipe fail-open 回退、调用方 PID 经全局 `os.environ` 传递有并发回退、租约只绑 bootstrap PID 而非整个进程树、过期 + 300 s 后无条件可回收即使损坏运行仍在执行）。R12 返工五项：parent-death pipe 全部 fail-closed（R12-01，8 项测试，修前 7 失败→修后全过）、调用方 PID 经每调用闭包传递（R12-02，5 项测试，修前 4 失败→修后全过）、租约绑定可验证的整个进程树 + stale fail-closed（R12-03，6 项测试，修前 6 失败→修后全过）、确定性启动窗口死亡测试（R12-04，6 项测试，修前 4 项 setup 失败→修后全过）、`release_decision.md` 过时 R10 状态同步（R12-05，P2 纯文档）；25 项 R12 新测试修前 `Ran 25 FAILED (failures=21)`、修后 `Ran 25 OK`；两轮 fix-up（standalone 仅测试侧 82 OK ×2、全量 361 OK；fix-up round 2 产品改动 `_scan_entry_is_gone` + ENOENT 容忍、全量 362 四次绿）；D 的 run 19 全量曾 `FAILED (failures=4)`（验收 §5.2/§8 完整保留）；D2 重建后新 wheel 验收（全量套件 Ran 362 OK、验证器 20/20、standalone Ran 83 OK、干净环境 12/12 + 第 13 步免除、适配器 5/5 与 R11 wheel 一致、secrets 重扫 0 真命中、核心负例 10/10）。新 wheel `e582eb23…`（167,140 B，41 条目）；R11 wheel `ab753a97…` 现标注 SUPERSEDED；Worker D 的 R12 旧 wheel `ebf9c958…`（165,971 B）已作废（文件被重建覆盖）；W14 两份 `a0c54013…` 未动。Wheel 构建不保证字节一致（同树 3 建 3 哈希，候选为验收构建 hash）。冻结的 `live3_run.json`（`2c47f9b3…`）与 `make_live3_results.py`（`77f48658…`）未动；根 `MANIFEST.sha256`（`d0367615…`）未动。W11 整体仍 NOT CLOSED（待 R12 裁定）；live3 仍 INCONCLUSIVE。R12 在同一新 ChatGPT 对话发出（第 2 轮，共 5 轮；R11 用第 1 轮）；只有 FINAL_VERDICT: PASS 才上传 GitHub 公开库。
- 本轮操作：**8 个原位更新 + 36 个新上传 + 2 个核对文件 = 46 项，逐项核对全部一致**；`artifacts/R12/drive_sha_check.md` 与 `artifacts/R12/r12_final_compare.json` 的上传核对见本节末与附录 R12 链接总表（两文件行上传后补链，本文件为补链后重传版）。
- 全量核对：Drive 目录 **228 个文件，228 行 = 227 MATCH + 1 自指行**（`r12_final_compare.json` 自身，其 SHA 无法写入本文，见底表 verification.self），0 个 MISMATCH，0 个缺失，0 个多余文件（R11 收尾的 190 文件 + 本轮 36 个新上传 + 2 个核对文件）。准确口径：228 行 = 227 MATCH + 1 自指行；“228/228 MATCH”为简写，不得单独使用。全量核对表见 `artifacts/R12/drive_sha_check.md`（附录为上传二核对文件前的 226 文件快照，二核对文件自身的上传核对见本节末补链行与 `r12_final_compare.json`）；机器可读底表 `artifacts/R12/r12_final_compare.json`（已上传 Drive，本轮新增）。

| 磁盘路径 | 大小 | SHA256 | Drive 文件 ID | 核对 | 说明 |
|---|---|---|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | 209827 | `2969122b21dec9746f9631c3fb00165c618d1b725d93fb4492eefd89cd02118c` | `1RTm8NrRnZFzKwzbDgc7WJjS9IziQP1J6` | **MATCH** | A+A3+D2：R12-01–R12-04 + 两轮 fix-up；全量套件 362 |
| `relaypatch/tests/test_recovery.py` | 321697 | `e2666b7cff13d7d4282814ee6e7d1313e1f964b7cc2d32205865906a1ac6f9a8` | `1xtg_z_V2p5dQbC-QYGV-DY3pMXoyyvRG` | **MATCH** | A+A3：25 项 R12 新回归 + 两轮 fix-up；全量套件 362 |
| `artifacts/W14/release_decision.md` | 47645 | `15f8adc83f7cd114ea7118a23771cbad146f9315a53dba700c15f3fae4762298` | `1vkvmRPpJon7zhD3danjIfQMje54dmdN0` | **MATCH** | B/C：顶部加 `## R12 补记`（R12-05，P2 文档同步） |
| `relaypatch/validation/package-check.json` | 1498 | `e8ac73ddd8048fcc6e4fd47a71eb0b6a78d109083c3bc7de06b30c27351d590a` | `1ajFpHUfj87E1RfeKrpx0mYODpY5P_Z_S` | **MATCH** | D2：新 wheel hash/size + R12 措辞，PASS 12/12 |
| `artifacts/R1/review_package.md` | 167492 | `4fd76bad9ce98ecc7155d52e1433c714ac3db60825bd779b003e46b9487eb350` | `1NSXkUo4DWJjwS20kFKCQBkF6CPOk4i2C` | **MATCH** | WS：新增 R12 一节 + R11 FAIL 记注；标题/状态改为 R11 FAIL / R12 待发 |
| `tasks/progress.json` | 51054 | `ed0674fd420aad240a331ed5f9d684db25bd01b620c670317de2dd82eea2ac1d` | `1CjK5tU6r1RxrHoh7obkVkjbgMvpJtV5w` | **MATCH** | WS：改为 `R11_FAIL_R12_PENDING` / current_task `R12`，generated_on 2026-11-30T00:18:39Z，notes 追加 R11 裁决记注 |
| `artifacts/R11/gpt_r11_verdict.md` | 11352 | `bee94b99c6ac89b1a9714a76855e9e9edbcae52da13fa624a64ec6e7ca2cfc6e` | `` | **MATCH** | WS：GPT R11 裁决原文（FINAL_VERDICT: FAIL），本轮新上传，已核对 |
| `artifacts/R12/p1_r8_02_lease_failclosed_fix.md` | 35237 | `e4c197b7dcf103319306d566dfe546ef173d2293741a3f45ddb035a92d24b85c` | `1KpbOWNdWgGDT0luFVDXN_2kM16m1aIl3` | **MATCH** | A：P1-R8-02 租约生命周期 fail-closed 修复证据（新；25 项新回归，修前 21 失败→修后全过） |
| `artifacts/R12/r12_standalone_fixup.md` | 18388 | `21cbc407ffac98b0a444f7620f1b3e114fd97eab42f119428868a318d5179ecb` | `15oqaanUNLvvJsE9FiRvGWzLQTzxtq9IY` | **MATCH** | A3：第一轮 standalone fix-up（新；仅测试侧，82 OK ×2，全量 361 OK） |
| `artifacts/R12/r12_fixup2.md` | 30009 | `a311512393a170071092b3ab14f8c887ff7c209125acedd6a2360ef74663606b` | `1UozHQ3Lx9IcWE7qI5Di4SxKDEFM9ZQnr` | **MATCH** | A3：第二轮 fix-up round 2（新；产品改动 + ENOENT 容忍，全量 362 四次绿） |
| `artifacts/R12/release_acceptance.md` | 76833 | `7f8372b1236992feccf8929017dafbf0baf09e1b7648d4126f1c88a02748324c` | `1H4Mr36SdTb-VmcOSwuB5VQRFasl19-f7` | **MATCH** | D+D2：R12 新候选验收报告（新；§1–§8 未动，§9 为 D2 重建后新状态） |
| `artifacts/R12/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | 167140 | `e582eb23ffafa9a56766ec6dfe63136068898227b5de14ab81eb8598d580f9d3` | `1XTP-1gMjlcH3uZfx-WkNj_d0uZph-Vfd` | **MATCH** | D2：新 wheel，R12 唯一发行候选（新；验收构建） |
| `artifacts/R12/release_candidate/manifest.json` | 5485 | `017b91d06e975117c3f8606ab7ab1e7867daa704399af18e9b9e86e9d0a9f0ca` | `1uQ3oqpVF4o_5c05wlc7O5myr8l2Yz6KY` | **MATCH** | D2：新候选 manifest（新；review_package 一项已由 WS 更新为新哈希） |
| `artifacts/R12/release_candidate/install_matrix.json` | 2780 | `0042e8ee56bd966cbbf0ca48833de54db42726b77c4f71aef4b8541ce93fa487` | `1hunmc0ifAj6Bblfo4RXY8FxawpdMVUZX` | **MATCH** | D2：验收运行记录（新；12/12 离线，第 13 步免除） |
| `artifacts/R12/release_candidate/negative_cases.json` | 1267 | `e16172717a9e8d39687ff44e7860776409329e614df8cd38320cbe1af5da2fa1` | `1pMnAXpnUw-CzoosK--BjurcqZmi3695H` | **MATCH** | D2：核心负例 10/10（新；内容与 R5/R6/R7/R8/R9/R10/R11 相同） |
| `artifacts/R12/release_candidate/config_check.json` | 305 | `3ed9fe4cc1e380c6c165ef46a2ada083e3512343d81df75b96d8c4002cc916d3` | `1VTrweck5pYQkMsswR0yTJJcD_BMk2EIi` | **MATCH** | D2：示例配置验证（新；内容与 R5/R6/R7/R8/R9/R10/R11 相同） |
| `artifacts/R12/release_candidate/savings_sweep.json` | 2152 | `5a000668d8b2d8abfe240d4c428fc095c432329622888cc88ccdbdcf236fb143` | `1Kw00hmEz_AMJUh_kGhMIPUI_ReOXIKq-` | **MATCH** | D2：节省扫描（新；内容与 R6/R7/R8/R9/R10/R11 相同） |
| `artifacts/R12/r12_fixup2_full_suite_1.txt` | 15943 | `96b86e5ffb569c02202d2406d4fac1b6808dd9cc6df07d7f5601c05b3710d05c` | `1W3I4MJy_rmAluQGcoWjDZX7Crn6nrrIr` | **MATCH** | A3：fix-up round 2 transcript（新） |
| `artifacts/R12/r12_fixup2_full_suite_2.txt` | 15947 | `1082ebb6869906b379cc90c29523c0a6d6fb70a2cf384752446309446aa54a96` | `1N3AMS6uZ0G8qACCdVD1PYxmHCgudkRn9` | **MATCH** | A3：fix-up round 2 transcript（新） |
| `artifacts/R12/r12_fixup2_full_suite_3.txt` | 15947 | `835b7d5363e1e4873b51d130215dd29369fa44e8f45b2bbc991c9a4901db5901` | `1q210P9oMwAJnrUXTmBzAAWN64uSthq7X` | **MATCH** | A3：fix-up round 2 transcript（新） |
| `artifacts/R12/r12_fixup2_full_suite_4.txt` | 15947 | `a9c34d730e1512b9e84c276bc9c5a96d3af274e387d9b0964fd24a6fbed2c655` | `10pks4qg125_iPvSWGd4YPuC4zGBrOptS` | **MATCH** | A3：fix-up round 2 transcript（新） |
| `artifacts/R12/r12_fixup2_full_suite_contention.txt` | 15949 | `7d780ccaf137d22e17dc66efd8186551791deeb21270e81f6524a60e3a687edd` | `10kfQELATV7NQvdOORxDb33kqOqFi5QFy` | **MATCH** | A3：fix-up round 2 transcript（新） |
| `artifacts/R12/r12_fixup2_repro_renewal_gap.txt` | 561 | `52fa28ce11fdf6bebae65b57078dda014a93e2e707ca1b5da7b7e9e9f78391f1` | `1_MYLkBeONeUhX6JynBbaiLTRjefpozKl` | **MATCH** | A3：fix-up round 2 transcript（新） |
| `artifacts/R12/r12_fixup2_repro_scan_toctou.txt` | 148 | `19ed4bf7a5dcc9a14267324adb34861f50ec0c161ba398f790bc09770b44f858` | `1DfZAROZroCbIYOAegrgO2JwvqfnznKux` | **MATCH** | A3：fix-up round 2 transcript（新） |
| `artifacts/R12/r12_fixup2_repro_wait_acquire_gap.txt` | 283 | `0bfce564ff31929af7eb66a19ae30cffcf408e9aea44678f2f552d1f5981509f` | `12_bjc_ojafFkMaN2_dYwCTHrb5-5yWFi` | **MATCH** | A3：fix-up round 2 transcript（新） |
| `artifacts/R12/r12_fixup2_standalone_1.txt` | 1924 | `589d3daf56e1f261cef91f3a14d306048fa23388d400f7f1cad21283dde37ff9` | `1b4Pj5TF_60_m5kuBCGNkn5MYMfJ9TB6R` | **MATCH** | A3：fix-up round 2 transcript（新） |
| `artifacts/R12/r12_fixup2_standalone_2.txt` | 2723 | `0ed38c5cdfd104fca204f1a4f6be525cdac76fc47326ee247c3921fc6b7b1092` | `1TEutMCjsC_IsV6wVA2iKxKLtxDTLxT3Y` | **MATCH** | A3：fix-up round 2 transcript（新） |
| `artifacts/R12/r12_fixup2_standalone_3.txt` | 2161 | `0d93a103532119ee8acf88c31ed691fa5be0893ef64bd15dc1010312c032fce6` | `1fUFIFRx73y6pV63p90loFzFi4FH5D1Eo` | **MATCH** | A3：fix-up round 2 transcript（新） |
| `artifacts/R12/r12_fixup2_standalone_4.txt` | 1924 | `e6428c6c438f18be38bc074eb1828ec795bede09d9c656265ce201c1e1bb00d9` | `1NBGuwnLuwFjqONTOWdaCGRye0FIo_0Ap` | **MATCH** | A3：fix-up round 2 transcript（新） |
| `artifacts/R12/r12_fixup2_targeted6.txt` | 105 | `013bc1060ef020dd3cc567fb2cfcebab3968edf775d52f1fb9801462bcb492f3` | `1lIvkTIyqH6ZCvOqoGOMAizfRCYTbyykN` | **MATCH** | A3：fix-up round 2 transcript（新） |
| `artifacts/R12/r12_acceptance_suite_final.txt` | 19722 | `051fbc8b30d75fe7bb6744a8d06abe12188496f084f205096ca5463000e86507` | `1-BqYYi67kTmnMLZtAUfuSFJ6GW9Rlw7A` | **MATCH** | D：验收 run 19 全量笔录（新；Ran 361 FAILED failures=4，历史记录） |
| `artifacts/R12/r12_acceptance_suite_run2.txt` | 18857 | `bcb9df6e92aa091ad3f8a432f24c32bf803ab8fa1f2e314bde3bf8dae62cf343` | `1fvOmW0W2JTAuJgZdjShbkE6Yrf0yj20v` | **MATCH** | D：验收全量笔录 run 2（新） |
| `artifacts/R12/r12_acceptance_suite_run3.txt` | 15927 | `e196a56b187d2aae7555fca916f27910a497a0aa7215e4e20f55967dc9ec65a4` | `16kuu6cYfqlsVTBIm3jsmMk8jrcXwnJZj` | **MATCH** | D：验收全量笔录 run 3（新） |
| `artifacts/R12/r12_acceptance_targeted4_final.txt` | 695 | `ff21e035f73f16999fa9265cc2600925dee1c0215651a1fe17361920c3a11c00` | `1p3p4q81WKtjpr_9x14FOKK-9k6wpA3XH` | **MATCH** | D：验收 targeted 笔录（新） |
| `artifacts/R12/r12_acceptance_targeted5.txt` | 2094 | `4b6a945a66d05aa885ae933e7aa0d9c4589f3658115d76a63060512c5030a416` | `1jkawp7scVDT4-qMBZHCcIUsS9_2oqfJL` | **MATCH** | D：验收 targeted 笔录（新） |
| `artifacts/R12/r12_coordinator_final_suite.txt` | 15927 | `bd2b39cb3f28cafb79285ff536dd229acaef401df98cebabefefb933da4c4c66` | `1r3k5RZOHRwTCnscKiKRlJhbFGqDCmfSw` | **MATCH** | 协调员：最终全量笔录（新） |
| `artifacts/R12/r12_coordinator_final_suite2.txt` | 15926 | `f67c53e8bba0ff4d78c6e21589c29c92a0e2f440a6b32e9ee49204ea9de640d8` | `1UFQ5WaaW0qlmNJNRQwDxzhB8cTck0gsj` | **MATCH** | 协调员：最终全量笔录 2（新） |
| `artifacts/R12/r12_d2_full_suite.txt` | 15928 | `fe8812e1e58b56b19d787334ca8574287f00f394972138b3cb1efad55fbf5ddf` | `1uI7t5-drQAL7FIRqYDNYF_OTmIoF40uC` | **MATCH** | D2：重建后全量笔录（新；Ran 362 OK） |
| `artifacts/R12/r12_d2_standalone.txt` | 1900 | `edfc2fe9ee761044186d563a8be2cf936f4bd865fe75244c057cfae82188a207` | `1ODwL3_9Y3T_0dRSY9tH_muapC7mn8WXA` | **MATCH** | D2：重建后 standalone 笔录（新；Ran 83 OK） |
| `artifacts/R12/r12_fixup2_full_suite_1.txt` | 15943 | `96b86e5ffb569c02202d2406d4fac1b6808dd9cc6df07d7f5601c05b3710d05c` | `1W3I4MJy_rmAluQGcoWjDZX7Crn6nrrIr` | **MATCH** | R12 transcript（新） |
| `artifacts/R12/r12_fixup2_full_suite_2.txt` | 15947 | `1082ebb6869906b379cc90c29523c0a6d6fb70a2cf384752446309446aa54a96` | `1N3AMS6uZ0G8qACCdVD1PYxmHCgudkRn9` | **MATCH** | R12 transcript（新） |
| `artifacts/R12/r12_fixup2_full_suite_3.txt` | 15947 | `835b7d5363e1e4873b51d130215dd29369fa44e8f45b2bbc991c9a4901db5901` | `1q210P9oMwAJnrUXTmBzAAWN64uSthq7X` | **MATCH** | R12 transcript（新） |
| `artifacts/R12/r12_fixup2_full_suite_4.txt` | 15947 | `a9c34d730e1512b9e84c276bc9c5a96d3af274e387d9b0964fd24a6fbed2c655` | `10pks4qg125_iPvSWGd4YPuC4zGBrOptS` | **MATCH** | R12 transcript（新） |
| `artifacts/R12/r12_fixup2_full_suite_contention.txt` | 15949 | `7d780ccaf137d22e17dc66efd8186551791deeb21270e81f6524a60e3a687edd` | `10kfQELATV7NQvdOORxDb33kqOqFi5QFy` | **MATCH** | R12 transcript（新） |
| `artifacts/R12/r12_fixup2_repro_renewal_gap.txt` | 561 | `52fa28ce11fdf6bebae65b57078dda014a93e2e707ca1b5da7b7e9e9f78391f1` | `1_MYLkBeONeUhX6JynBbaiLTRjefpozKl` | **MATCH** | R12 transcript（新） |
| `artifacts/R12/r12_fixup2_repro_scan_toctou.txt` | 148 | `19ed4bf7a5dcc9a14267324adb34861f50ec0c161ba398f790bc09770b44f858` | `1DfZAROZroCbIYOAegrgO2JwvqfnznKux` | **MATCH** | R12 transcript（新） |
| `artifacts/R12/r12_fixup2_repro_wait_acquire_gap.txt` | 283 | `0bfce564ff31929af7eb66a19ae30cffcf408e9aea44678f2f552d1f5981509f` | `12_bjc_ojafFkMaN2_dYwCTHrb5-5yWFi` | **MATCH** | R12 transcript（新） |
| `artifacts/R12/r12_fixup2_standalone_1.txt` | 1924 | `589d3daf56e1f261cef91f3a14d306048fa23388d400f7f1cad21283dde37ff9` | `1b4Pj5TF_60_m5kuBCGNkn5MYMfJ9TB6R` | **MATCH** | R12 transcript（新） |
| `artifacts/R12/r12_fixup2_standalone_2.txt` | 2723 | `0ed38c5cdfd104fca204f1a4f6be525cdac76fc47326ee247c3921fc6b7b1092` | `1TEutMCjsC_IsV6wVA2iKxKLtxDTLxT3Y` | **MATCH** | R12 transcript（新） |
| `artifacts/R12/r12_fixup2_standalone_3.txt` | 2161 | `0d93a103532119ee8acf88c31ed691fa5be0893ef64bd15dc1010312c032fce6` | `1fUFIFRx73y6pV63p90loFzFi4FH5D1Eo` | **MATCH** | R12 transcript（新） |
| `artifacts/R12/r12_fixup2_standalone_4.txt` | 1924 | `e6428c6c438f18be38bc074eb1828ec795bede09d9c656265ce201c1e1bb00d9` | `1NBGuwnLuwFjqONTOWdaCGRye0FIo_0Ap` | **MATCH** | R12 transcript（新） |
| `artifacts/R12/r12_fixup2_targeted6.txt` | 105 | `013bc1060ef020dd3cc567fb2cfcebab3968edf775d52f1fb9801462bcb492f3` | `1lIvkTIyqH6ZCvOqoGOMAizfRCYTbyykN` | **MATCH** | R12 transcript（新） |
| `artifacts/R12/r12_full_suite_transcript.txt` | 15927 | `8523bacbd8f1e9e646563d0942254f6407842c7919a2f15d5d2e75d08ee7e992` | `1uloh3N6MBDQXEVSlUMHMTl50Wde9OoVK` | **MATCH** | A：修后全量套件笔录（新） |
| `artifacts/R12/r12_postfix_transcript.txt` | 3931 | `daf29c82692cf86ad360b78966048584ddcf7c76876f282b90e70bed248cffee` | `1aW4AD2AM2IePi01RlJ3noHfCAEhl7b2N` | **MATCH** | A：R12 25 项新测试修后笔录（新；Ran 25 OK） |
| `artifacts/R12/r12_prefix_transcript.txt` | 19745 | `0c857d6493ad0bd1c2e9e6a5588eda5459c6e791be9567a16f080d0071a58aa8` | `1Z5NEvK0ef1SblXICziOsEZ_0UdehZQ4n` | **MATCH** | A：R12 25 项新测试修前笔录（新；Ran 25 FAILED failures=21） |
| `tasks/NEXT_ACTION.md` | 71871 | `d69e6313efa4fcd5aa9049b690129ddee620a039b961e1dad8f7755c9b2e7ce5` | `1Sj2FiukF5LoxffkK1lVlMFRdOojrtrQQ` | **MATCH（快照版；R12 同步节追加后的最终版见 `r12_final_compare.json`）** | WS：顶栏已是 R11 FAIL / R12 待发；R12 同步节待发送稿定稿后追加 |
| `artifacts/R12/drive_sha_check.md` | 83510 | `dfa16a5d8bffd12de3d19ce790ca3bbb961c361acf3fa5864a60bd9e8c85a529` | `1NXU6BeQm84yuKR1uFymGDQ2_groiFTTN` | **MATCH** | WS：本轮全量核对表（新；226/226 附录快照 + 228 行最终；v2 补填自身 ID 与最终复核补记） |
| `artifacts/R12/r12_final_compare.json` | 119777 | `06c449bd8ed0c2c0b5d62a82ddbbd07502e5d3819381bef8540e9a962837eca3`（v1；最终 v2 的 SHA 见该文件自身 verification.self） | `16bstftAqpd3tiEirpxro_BBEiCQlU6bm` | **MATCH** | WS：本轮机器可读底表（新；已上传 Drive，228 行） |
| `artifacts/R5/r5_evidence_index.md` | （本文件） | （自指，不在表内列出最终 SHA；最终版大小与 SHA256 见 WS 终报） | `1aEg9-jI1Vtel5-SZ_pDKcKtkPGmcqWq7` | **MATCH（补链后重传版，Drive MD5 已核对）** | WS：本文件（§13 新增） |

## 14. R13 同步（2026-11-30，Worker E，离线；R5 正文 §1–§6、R6 正文 §7、R7 正文 §8、R8 正文 §9、R9 正文 §10、R10 正文 §11、R11 正文 §12 与 R12 正文 §13 未改写）

- R12 终审 FAIL（发送 2026-11-30 00:47 GMT，同一新对话第 2/5 轮；GPT 工作 13 分 15 秒；裁决原文 `artifacts/R12/gpt_r12_verdict.md`，12,821 B，SHA256 `e564f49b44c2963a591c16e3cba66bf9070df5976edcdd056ed567363611d541`，Drive ID `1FCaVattqcDYVTayD56dzAniqEW5WDg1B`，本轮新上传并核对）。接受的：R12-01/02/04/05 ACCEPTED，IPC 与残留扫描沿用 CLOSED，R12 wheel 为 provisional release candidate；正式 live3 结论仍 INCONCLUSIVE；P0 0。一个新阻断：P1-R8-02 仍 OPEN——两处 fail-open 均在 R12-03，由 GPT 用最终 wheel 实际复现：① 旧格式 R11 租约（无 pidns/netns）+ bootstrap 已死时 `_sandbox_tree_alive()` 返 False，`_lease_is_stale()` 直接判 STALE；② namespace symlink 读取 OSError 一律 continue，UID/GID 严格扫描同样跳过单条目读取错误，注入 EACCES 后仍判 STALE。R13 返工六项（只修租约判定，不重做已通过模块）：无 namespace + 死 bootstrap 时为未知、永不返 False（R13-01）；namespace symlink 读取错误 fail-closed，带 NSpid 深度规则（R13-02；netns 跳过依据比 pidns 弱一档，见下）；严格 UID/GID 扫描单条目读取失败返回未知（R13-03；best-effort 扫描未改）；R11 旧格式租约 + 存活 UID holder 生产路径回归（R13-04）；per-PID readlink / status EACCES、EPERM（及 EIO）故障注入测试（R13-05）；新 wheel、manifest、SHA256、全量测试及独立审查（R13-06）。10 项 R13 新测试修前 `Ran 10 FAILED (failures=10)`、修后 `Ran 10 OK`；变异 A 7 失败、变异 B 3 失败（恰好 3 个 readlink 测试）、变异 C 5 失败（恰好 5 个 strict 测试）；D 独立重跑全量套件 Ran 372 OK、验证器 20/20、standalone Ran 93 OK、干净环境 12/12 + 第 13 步免除、适配器 5/5 与 R12 wheel 一致、secrets 重扫 0 真命中、核心负例 10/10。新 wheel `0cd64558…`（168,941 B，41 条目）；R12 wheel `e582eb23…` 现标注 SUPERSEDED；W14 两份 `a0c54013…` 未动。Wheel 构建不保证字节一致（候选为验收构建 hash）。冻结的 `live3_run.json`（`2c47f9b3…`）与 `make_live3_results.py`（`77f48658…`）未动；根 `MANIFEST.sha256`（`d0367615…`）未动。W11 整体仍 NOT CLOSED（待 R13 裁定）；live3 仍 INCONCLUSIVE。R13 在同一新 ChatGPT 对话发出（第 3 轮，共 5 轮；R11 用第 1 轮，R12 用第 2 轮）；只有 FINAL_VERDICT: PASS 才上传 GitHub 公开库。
- 本轮操作：**7 个原位更新 + 13 个新上传 + 2 个核对文件 = 22 项，逐项核对全部一致**；`artifacts/R13/drive_sha_check.md` 与 `artifacts/R13/r13_final_compare.json` 的上传核对见本节末与附录 R13 链接总表（两文件行上传后补链，本文件为补链后重传版）。
- 全量核对：Drive 目录 **243 个文件，243 行 = 242 MATCH + 1 自指行**（`r13_final_compare.json` 自身，其 SHA 无法写入本文，见底表 verification.self），0 个 MISMATCH，0 个缺失，0 个多余文件（R12 收尾的 228 文件 + 本轮 13 个新上传 + 2 个核对文件）。准确口径：243 行 = 242 MATCH + 1 自指行；“243/243 MATCH”为简写，不得单独使用。全量核对表见 `artifacts/R13/drive_sha_check.md`（附录为上传二核对文件前的 241 文件快照，二核对文件自身的上传核对见本节末补链行与 `r13_final_compare.json`）；机器可读底表 `artifacts/R13/r13_final_compare.json`（已上传 Drive，本轮新增）。
- 如实注记：R13 候选 manifest（`artifacts/R13/release_candidate/manifest.json`，SHA256 `0dcf5e5a…`）freeze 表中 `review_package.md` 一项仍为本文件更新前的 `4fd76bad…`（167,492 B）；本轮 Worker E 更新 `review_package.md` 后未改 manifest——manifest 为 Worker D 已定稿文件，不在本轮 Worker E 权限内。`review_package.md` 的新哈希以磁盘与 Drive 核对为准（本节表内行），manifest 的该项已过期，不得据此核对 `review_package.md`。

| 磁盘路径 | 大小 | SHA256 | Drive 文件 ID | 核对 | 说明 |
|---|---|---|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | 215970 | `36d19af7acf8fc69a94052e9c118c4699a8a64cfccd70adc04ac2c512d21c572` | `1RTm8NrRnZFzKwzbDgc7WJjS9IziQP1J6` | **MATCH** | A：R13-01–R13-05；全量套件 372 |
| `relaypatch/tests/test_recovery.py` | 351333 | `94b6d9b72a7ac3d5f317eb4300d0f7b97bb89e57f1843722a6e0b08228297809` | `1xtg_z_V2p5dQbC-QYGV-DY3pMXoyyvRG` | **MATCH** | A：10 项 R13 新回归；全量套件 372 |
| `relaypatch/validation/package-check.json` | 1492 | `703e70881f32f1ec6e89355af5b4b62f533bc0ee9eef8551d105aa476f5c6e44` | `1ajFpHUfj87E1RfeKrpx0mYODpY5P_Z_S` | **MATCH** | D：新 wheel hash/size + R13 措辞，PASS 12/12 |
| `artifacts/R1/review_package.md` | 190679 | `ea20cf0d47af96e1725ba01a9fb0a40ab8c9477a26a3022da229fddd7945a0cc` | `1NSXkUo4DWJjwS20kFKCQBkF6CPOk4i2C` | **MATCH** | WS：新增 R13 一节 + R12 FAIL 记注；标题/状态改为 R12 FAIL / R13 待发 |
| `tasks/progress.json` | 52637 | `4a606ae0f78b4c592f225e6d0ae7648c98b298fc4c49da60adc8075a235ad815` | `1CjK5tU6r1RxrHoh7obkVkjbgMvpJtV5w` | **MATCH** | WS：改为 `R12_FAIL_R13_PENDING` / current_task `R13`，generated_on 2026-11-30T01:52:00Z，notes 追加 R12 裁决记注（18 条） |
| `artifacts/R12/gpt_r12_verdict.md` | 12821 | `e564f49b44c2963a591c16e3cba66bf9070df5976edcdd056ed567363611d541` | `1FCaVattqcDYVTayD56dzAniqEW5WDg1B` | **MATCH** | WS：GPT R12 裁决原文（FINAL_VERDICT: FAIL），本轮新上传，已核对 |
| `artifacts/R13/p1_r8_02_lease_judgment_fix.md` | 25434 | `8ed71609c3ae50dae5755c4943864fd9896eeb08d4d168cf421d1b18271dfa0b` | `1nJMhtFdgE91W8lmTuRWTPQ6SL0Ov7Gz2` | **MATCH** | A：P1-R8-02 租约判定 fail-open 修复证据（新；R13-01–R13-05，10 项新回归，修前 10 失败→修后全过） |
| `artifacts/R13/r13_prefix_transcript.txt` | 10174 | `4f5d35092fee566a370d95a31f5718c0e046c3cca9f1d6a7ff35e43132477126` | `1qrYa55TgqER_EYOByU-aaZ6AXE5ybaMB` | **MATCH** | A：R13 10 项新测试修前笔录（新；Ran 10 FAILED failures=10） |
| `artifacts/R13/r13_postfix_transcript.txt` | 2103 | `152f98d678e1073a3fdbf0afeb442602b5542ca92dc5dd9946c5ac06213144f2` | `1BB8YOxLnWC-rA24MCU23pPn7lraM8IbK` | **MATCH** | A：R13 10 项新测试修后笔录（新；Ran 10 OK） |
| `artifacts/R13/release_acceptance.md` | 43459 | `125911d9e9e9ff8246a0a06971945a4b12c958f9fedd73eeeaba1fd10b077039` | `1CbRu8FPDmkEl9qnyK5An8VzdEehFFwjw` | **MATCH** | D：R13 新候选验收报告（新；全量 372 OK、standalone 93 OK、12/12 + 第 13 步免除） |
| `artifacts/R13/r13_d_full_suite.txt` | 15938 | `9ed81f08d6fbb27abe9f998db47da525d16d5483f6356bdb73794aa545a988fe` | `1R9cgEWAIwBkd8T-GL-VlAN6iH_LDQb6_` | **MATCH** | D：重建后全量笔录（新；Ran 372 OK） |
| `artifacts/R13/r13_d_standalone.txt` | 1910 | `5034f913c07f5d0a8ba106724264f78926a54a5ca508b99c9b272010702ac0a9` | `1Az0WiWV2UPvrcZSSnjvxKEGQxvJ2mBKl` | **MATCH** | D：重建后 standalone 笔录（新；Ran 93 OK） |
| `artifacts/R13/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | 168941 | `0cd6455883ccc677b1d79a9f00145eb5ea27398f084a73f8109bcf5c5c766b9d` | `17b-SUeOzjMHz6OL5eyhLlbDll75QPaY6` | **MATCH** | D：新 wheel，R13 唯一发行候选（新；验收构建） |
| `artifacts/R13/release_candidate/manifest.json` | 5174 | `0dcf5e5a0fca4cee9c889d1c492a36e4bde896aac2a207026baa38d81effdee2` | `1my256qGKo1c-GR4e3VkjecI1U4wxBhK5` | **MATCH** | D：新候选 manifest（新；freeze 表 review_package 一项为更新前哈希，见上注记） |
| `artifacts/R13/release_candidate/install_matrix.json` | 2718 | `5aaeb356d48c0b3e67a9a35e5af12cf74b6d5fcca8e78c881decebca4501680d` | `16gIT_n0JbNJpC0Hsmhx_sySwgMbDi-AK` | **MATCH** | D：验收运行记录（新；12/12 离线，第 13 步免除，all_passed: true） |
| `artifacts/R13/release_candidate/negative_cases.json` | 1267 | `e16172717a9e8d39687ff44e7860776409329e614df8cd38320cbe1af5da2fa1` | `1uC0_OQbYKOPeYQnJPZSL1NRxzgGk5wT6` | **MATCH** | D：核心负例 10/10（新；内容与 R5/R6/R7/R8/R9/R10/R11/R12 相同） |
| `artifacts/R13/release_candidate/config_check.json` | 305 | `3ed9fe4cc1e380c6c165ef46a2ada083e3512343d81df75b96d8c4002cc916d3` | `1hypr0-M1WUWWZ2yt05KWDmctjootpmNB` | **MATCH** | D：示例配置验证（新；内容与 R5/R6/R7/R8/R9/R10/R11/R12 相同） |
| `artifacts/R13/release_candidate/savings_sweep.json` | 2152 | `5a000668d8b2d8abfe240d4c428fc095c432329622888cc88ccdbdcf236fb143` | `1DJJr-AECw3k4NwrmKH30KeraFKzpcQ-u` | **MATCH** | D：节省扫描（新；内容与 R6/R7/R8/R9/R10/R11/R12 相同） |
| `tasks/NEXT_ACTION.md` | 79486 | `e3ee206b04d40469dbcd980074e2ca0d34526b091848e67eca192292fbec0bd9` | `1Sj2FiukF5LoxffkK1lVlMFRdOojrtrQQ` | **MATCH（快照版；R13 同步节追加后的最终版见 `r13_final_compare.json`）** | WS：顶栏已是 R12 FAIL / R13 待发；R13 同步节待发送稿定稿后追加 |
| `artifacts/R13/drive_sha_check.md` | 83938 | `0c872827a5d96e32a2df2ec544a1f4f385e5b08694345f34f537768a2c3d829b` | `1uxLujZDa9SBbfLn98sU81GoH63aLPWw1` | **MATCH** | WS：本轮全量核对表（新；241/241 附录快照 + 243 行最终；v2 补填自身 ID 与最终复核补记） |
| `artifacts/R13/r13_final_compare.json` | 127796 | `377a1217079ea0b6cb668df1fe26e3cadc676f47a1426ea57afcc305d0b020d2`（v1；最终 v2 的 SHA 见该文件自身 verification.self） | `1ddeXdltp9szXr_Zu0HXl-DS9sDrwIZxO` | **MATCH** | WS：本轮机器可读底表（新；已上传 Drive，243 行） |
| `artifacts/R5/r5_evidence_index.md` | （本文件） | （自指，不在表内列出最终 SHA；最终版大小与 SHA256 见 WS 终报） | `1aEg9-jI1Vtel5-SZ_pDKcKtkPGmcqWq7` | **MATCH（补链后重传版，Drive MD5 已核对）** | WS：本文件（§14 新增） |

## 15. R14 同步（2026-11-30，Worker E1，离线；R5 正文 §1–§6、R6 正文 §7、R7 正文 §8、R8 正文 §9、R9 正文 §10、R10 正文 §11、R11 正文 §12、R12 正文 §13 与 R13 正文 §14 未改写）

- R13 终审 FAIL（发送 2026-11-30 16:57 GMT，同一新对话第 3/5 轮；GPT 工作 11 分 52 秒，~17:09 GMT 回复完成；裁决原文 `artifacts/R13/gpt_r13_verdict.md`，12,339 B，SHA256 `7ae437a640780d72507bd99dad54ad62e2d28d6b0757145ef4ad7be311b6919d`；30 条 Drive 链接 29/30 打开，链接 16 package-check.json 的直接链接两次 Page Not Found）。接受的：R13-01 部分接受、R13-02 接受、R13-03 部分接受、R13-06 接受、IPC 与残留扫描沿用 CLOSED、R13 wheel 为 provisional release candidate；正式 live3 结论仍 INCONCLUSIVE；P0 0。一个新阻断：P1-R8-02 仍 OPEN——两处 fail-open 均在分配路径，由 GPT 用最终 wheel 实际复现：① 严格扫描已修好，但实际分配仍用 best-effort 扫描，单 PID status 注入 EACCES 后真实 `_acquire_one_id()` 仍取得 (60000, 'forced-test-candidate')，`IDENTITY_REUSED_WHILE_LIVE_UID_HOLDER_EXISTS=True`；② R13-01 漏了 caller-alive 分支，R11 旧格式租约（有 `sandbox_pid`、无 namespace）仍被当作从未绑定，复现中 `lease_stale=True`。R14 返工八项（只修分配路径 fail-open，不重做已通过模块）：旧格式租约有 `sandbox_pid` 即视为已绑定（R14-01）；caller-alive 分支须确认遗留树与实际 holder，否则判 LIVE（R14-02）；分配入口扫描改 strict 语义（R14-03）；单 PID status EACCES/EPERM/EIO 时真实 `_acquire_one_id()` 不得取得该身份（R14-04）；`/proc` 不可列出时拒绝分配（R14-05）；全部 stale 回收路径须严格 holder 检查（R14-06）；六项端到端回归均走真实 `_acquire_one_id()`（R14-07）；文档同步（R14-08）。两处复现均反转：复现 1 修后 `lease_stale=False`、acquire 抛 `RelayError: isolation_violation`、`IDENTITY_REUSED=False`；复现 2 修后 `lease_stale=False`。13 项 R14 新测试修前 11 FAIL / 2 pass（2 个 pin）、修后 13/13 OK；变异 A 1 失败、变异 B 7 失败、变异 C 1 失败、变异 D 1 失败；R12 proc-fail 测试改为断言 `RelayError`（R14-05 合同要求，非削弱）。D 验收第一遍：新 wheel `6aa1d012…`（170,146 B，41 条目）；W14 离线验收 12/12（run 2；run 1 因本轮改编脚本 bug 11/12，已如实记录在验收 §0 并重跑通过），第 13 步免除（未跑，适配器 5/5 byte-identical，R14 vs R13）；全量套件 Ran 385 OK（skipped=2）；standalone Ran 106 OK（skipped=1）——Worker A 摘要误写为“102 ok”，已由 Worker D 与协调员用 loader 计数（106 = 58 + 25 R12 + 10 R13 + 13 R14）核实，106 为准；验证器 20/20；secrets 0 真命中；核心负例 10/10。R13 wheel `0cd64558…` 现标注 SUPERSEDED；W14 两份 `a0c54013…` 未动。Wheel 构建不保证字节一致（候选为验收构建 hash；本轮 run 1 与 run 2 同树同大小、哈希不同）。冻结的 `live3_run.json`（`2c47f9b3…`）与 `make_live3_results.py`（`77f48658…`）未动；根 `MANIFEST.sha256`（`d0367615…`）未动。W11 整体仍 NOT CLOSED（待 R14 裁定）；live3 仍 INCONCLUSIVE。R14 在同一新 ChatGPT 对话发出（第 4 轮，共 5 轮；R11 用第 1 轮，R12 用第 2 轮，R13 用第 3 轮）；只有 FINAL_VERDICT: PASS 才上传 GitHub 公开库。
- 本轮操作（Worker E1 第一遍，离线文档同步）：**本节为磁盘侧记录，未含 Drive 上传**——Drive 文件 ID 与 MATCH 核对由 Worker E2 在上传后补入 `artifacts/R14/drive_sha_check.md` 与 `artifacts/R14/r14_final_compare.json`，本节不留 Drive ID 空列、不编造。`r14_final_compare.json` 由 E2 写，本节不列该文件行（E2 在其 verification 小节写最终值）；发送稿亦待 E2 写，本节不列发送稿行。
- 如实注记：R14 候选 manifest（`artifacts/R14/release_candidate/manifest.json`，SHA256 `0d348580…`）freeze 表中 `review_package.md` 一项为本文件追加 R14 一节前的 pending 值 `ea20cf0d…`（190,679 B）；本轮 Worker E1 更新 `review_package.md` 后未改 manifest——manifest 为 Worker D2 的文件，不在本轮 Worker E1 权限内。`review_package.md` 的新哈希以磁盘为准（本节表内行 `f1b0d8d2…`），manifest 的该项待 D2 改写最终值，不得据此核对 `review_package.md`。

| 磁盘路径 | 大小 | SHA256 | 说明 |
|---|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | 220097 | `e5bb00f4bcd34f70a055a8bd06302a44037067953cde6c0ae17ad45b0c0ed618` | A：R14-01–R14-07；全量套件 385 |
| `relaypatch/tests/test_recovery.py` | 378794 | `8869fab060f6e5430d3a62aba31dcda67ff00e70772de8e582ca084cc3159149` | A：13 项 R14 新回归 + R12 proc-fail 测试改断言 RelayError；全量套件 385 |
| `artifacts/W14/release_decision.md` | 51238 | `0bcefb44d14fd45b9939477d9c5da337c99eaafc7abe9d589ee406d13d5dacad` | B：顶部加 `## R14 补记`（R14-08，P2 文档同步），162 行 |
| `relaypatch/validation/package-check.json` | 1492 | `ac018a55e0452c3e609a0fb3e5321603a48ee184e8963d24d26c4e2051d4cd10` | D：新 wheel hash/size + R14 措辞，PASS 12/12 |
| `artifacts/R1/review_package.md` | 212792 | `f1b0d8d2d4d88c797871c67cf43cd2c4c61c6cd6b280b8f1bed636f84de2b027` | E1：补 R13 FAIL 记注（preamble 第 20 行，原本缺失）+ 新增 R14 一节（§872 起）；R1–R13 历史记录一字未动 |
| `artifacts/R13/gpt_r13_verdict.md` | 12339 | `7ae437a640780d72507bd99dad54ad62e2d28d6b0757145ef4ad7be311b6919d` | GPT R13 裁决原文（FINAL_VERDICT: FAIL），本轮归档 |
| `artifacts/R14/p1_r8_02_allocation_failclosed_fix.md` | 19471 | `a55f7d668a06311c3891e8c3d8ee35a873f05309103e5f44b12bbd306d3c7189` | A：P1-R8-02 分配路径 fail-closed 修复证据（新；R14-01–R14-07，两处复现反转，13 项新回归，变异 A/B/C/D 各 1/7/1/1 失败） |
| `artifacts/R14/r14_prefix_transcript.txt` | 13683 | `3c68f9a8f7752e9529bb0c4e87e48c26bacb7b8be9d94c43bfb3c67e603add3d` | A：R14 13 项新测试修前笔录（新；11 FAIL / 2 pass；两处 GPT 复现修前重现） |
| `artifacts/R14/r14_postfix_transcript.txt` | 4800 | `1c30091a7ce813bba4350706160250bf1faa3f524fb2edc56249a54518601c08` | A：R14 13 项新测试修后笔录（新；13/13 OK；两处复现均反转） |
| `artifacts/R14/release_acceptance.md` | 49256 | `71dc179ac6a793fc55cb2806f03b4eed2bfdfd7b4c33fa23eb6d4ead07fda5c2` | D：R14 新候选验收报告（新；全量 385 OK、standalone 106 OK、12/12 + 第 13 步免除；run 1 11/12 已记录重跑） |
| `artifacts/R14/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | 170146 | `6aa1d0128cb99dca179f350385bf1c6f7accbc1eac85212047ea9d093e0ebb72` | D：新 wheel，R14 唯一发行候选（新；验收构建，41 条目） |
| `artifacts/R14/release_candidate/manifest.json` | 6282 | `0d3485804885e28c907921c6e9ad5ac5c830afdea4fb140b7a2fa8adc6eaed43` | D：新候选 manifest 草稿（新；freeze 表 review_package.md 一项为 pending 值 `ea20cf0d…`，待 D2 改写最终值，见上注记） |
| `tasks/NEXT_ACTION.md` | 87251 | `c9f2883fa4b072d66d708d48bc821d9d0ac8da990e8a39faad4d95f91b9b5d1f` | **快照版；R14 同步节追加后的最终版见 `r14_final_compare.json`**（E1：R14 同步前快照，顶栏仍为 R12 FAIL / R13 待发） |
| `tasks/progress.json` | 52637 | `4a606ae0f78b4c592f225e6d0ae7648c98b298fc4c49da60adc8075a235ad815` | **快照版；R14 同步后最终版见 `r14_final_compare.json`**（E1：R14 同步前快照，仍为 `R12_FAIL_R13_PENDING` / current_task `R13`） |
| `artifacts/R5/r5_evidence_index.md` | （本文件） | （自指，不在表内列出最终 SHA；最终版大小与 SHA256 见 WS 终报） | E1：本文件（§15 新增） |

## 16. R15 同步（2026-11-30，Worker E2，离线；R5 正文 §1–§6、R6 正文 §7、R7 正文 §8、R8 正文 §9、R9 正文 §10、R10 正文 §11、R11 正文 §12、R12 正文 §13、R13 正文 §14 与 R14 正文 §15 未改写）

- R14 终审 FAIL（发送 2026-11-30 18:41 GMT，同一新对话第 4/5 轮；GPT 工作 12 分 53 秒，~19:01 GMT 回复完成；裁决原文 `artifacts/R14/gpt_r14_verdict.md`，10,501 B，SHA256 `590a5f4bab6c6e06eee3cfb54f11a3f8823c181e2244ac3523990799e7dcfb05`；30 条 Drive 链接全部打开）。接受的：R14-01、R14-02、R14-03、R14-04、R14-05、R14-08 ACCEPTED，R14-07 ACCEPTED 但覆盖不完整，R14-06 NOT ACCEPTED；R14 wheel 为 provisional release candidate；正式 live3 结论仍 INCONCLUSIVE；P0 0。一个新阻断：P1-R8-02 仍 OPEN——`_lease_is_stale()` 的 caller-dead、无 namespace 旧格式租约分支没有做 sandbox_pid liveness 的三态判断，`_pid_alive_strict()` 在 /proc/PID/stat 读不到时返 None，代码却只看它是否为真就继续走过期检查和 holder 扫描，GPT 用最终 wheel 实际复现：caller 已死亡、R11 租约已过期、sandbox_pid 对应进程仍存活、/proc/sandbox_pid/stat 注入 EACCES、sandbox_pid liveness None、当前尚无 UID 60000 holder、`_sandbox_tree_alive()` None → lease_stale=True，真实 `_acquire_one_id()` 成功取得 UID 60000（`IDENTITY_REUSED_WHILE_SANDBOX_PID_LIVENESS_UNKNOWN=True`）。另：GPT 在干净虚拟环境独立运行 R14 新增 13 项测试 13/13 通过；R12 sandbox 端到端测试在审查容器未能启动 sandbox 进程，不记为通过。R15 返工只有一项（R15-01），只修该分支，不重做已通过模块：sandbox_pid liveness 三态——True = 活 → LIVE、False = 已证死 → 继续、None = 未知 → LIVE；只改 `_lease_is_stale()` 该分支（`verifiers.py` :3604–3605），`_pid_alive_strict()` 本身未动。5 项新测试（EACCES / EPERM / EIO 各一 + 端到端不得回收 + 明确死亡保留回收），全部走真实 `_acquire_one_id()`；修前 4 FAIL / 1 ok、修后 5/5 OK；变异 M1 4 失败。两处 GPT 复现检查点均反转：修后 `lease_stale=False`、真实 acquire 抛 `RelayError`、`IDENTITY_REUSED_WHILE_SANDBOX_PID_LIVENESS_UNKNOWN=False`、victim 租约 run_id 仍为 `r15-victim`。D 验收：新 wheel `e0fe7905…`（170,474 B，41 条目）；W14 离线验收 12/12（run 1，首次即通过；本轮无失败的验收 run），第 13 步免除（未跑，适配器 5/5 byte-identical，R15 vs R14）；全量套件 Ran 390 OK（skipped=2）；standalone Ran 111 OK（skipped=1）——Worker A 与 Worker D 两处数字完全一致，无 R14 式摘要笔误；验证器 20/20；secrets 0 真命中；核心负例 10/10。R14 wheel `6aa1d012…` 现标注 SUPERSEDED；W14 两份 `a0c54013…` 未动。Wheel 构建不保证字节一致（候选为验收构建 hash）。冻结的 `live3_run.json`（`2c47f9b3…`）与 `make_live3_results.py`（`77f48658…`）未动；根 `MANIFEST.sha256`（`d0367615…`）未动。W11 整体仍 NOT CLOSED（待 R15 裁定）；live3 仍 INCONCLUSIVE。R15 在同一新 ChatGPT 对话发出（第 5 轮，共 5 轮，本对话最后一轮；R11 用第 1 轮，R12 用第 2 轮，R13 用第 3 轮，R14 用第 4 轮）；只有 FINAL_VERDICT: PASS 才上传 GitHub 公开库。
- 本轮操作（Worker E2，离线）：**7 个原位更新 + 10 个新上传 + 2 个核对文件 = 19 项，逐项核对全部一致**（Drive 文件 ID 与 MATCH 核对见 `artifacts/R15/drive_sha_check.md` 与 `artifacts/R15/r15_final_compare.json`；`r15_final_compare.json` 由 E2 写，本节不列该文件行，E2 在其 verification 小节写最终值）。Drive 目录最终 265 个文件，265 行 = 264 MATCH + 0 MISMATCH + 1 自指行（`r15_final_compare.json` 自身）。
- 如实注记：R15 候选 manifest（`artifacts/R15/release_candidate/manifest.json`，SHA256 `3f1b585a…`，6,466 B）freeze 表中 `review_package.md` 一项已由本工作员直接改写为本节追加后的最终值 `48df1efc…`（231,089 B，附 dated 注记；本轮明确授权；R14 轮 E 未改导致过期的教训不再重复）。manifest 其他项不动；其余 freeze 项已逐项对磁盘核对一致（`MANIFEST.sha256` 一项 SHA 一致，manifest 内该项本无 bytes 字段，属既有格式，非不一致）。
- 发送稿：`artifacts/R15/r15_send_draft.md`（只存磁盘，不上传；SHA256 `8b321f6d24f2d8ac94cb104674c98a6397da91c7916abac6173bcbd2ff20efa6`，20,392 B，30 条 Drive 链接逐项核对；humanizer 自查已核对，见发送稿末尾）。
- 未上传（有意排除）：`artifacts/R15/r15_accept.py`、`r15_negative_cases.py`、`r15_d_accept_run1.txt`（改编验收脚本与 run 1 输出，磁盘留存，不进 Drive）；`artifacts/R15/release_candidate/{negative_cases.json, config_check.json, savings_sweep.json}`（内容与 R13 版逐字节一致，SHA 已核对，R13 的 Drive 副本即代表其内容，见发送稿链接 13–15）。

| 磁盘路径 | 大小 | SHA256 | 说明 |
|---|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | 221115 | `d83a566b96ed9ee162f9f53cf348a7dac75f28cf00acef5c1c16b27871aef08f` | A：R15-01；全量套件 390 |
| `relaypatch/tests/test_recovery.py` | 391016 | `b509437f67b912a57a26e16ce93fbaad85976c4d7994b58a41a2c41b8b37bdec` | A：5 项 R15 新测试；全量套件 390 |
| `relaypatch/validation/package-check.json` | 1492 | `5c09c374843687d0d4444414426348801847bddc5495e483362068317dae0bff` | D：新 wheel hash/size + R15 措辞，PASS 12/12 |
| `artifacts/R1/review_package.md` | 231089 | `48df1efc01e8b8d69e46e5661b1ce46fd04fca0f7a46a7e60387c99f15bd3407` | E2：补 R14 FAIL 记注（preamble 第 20 行）+ 新增 R15 一节（§930 起）；R1–R14 历史记录一字未动 |
| `artifacts/R14/gpt_r14_verdict.md` | 10501 | `590a5f4bab6c6e06eee3cfb54f11a3f8823c181e2244ac3523990799e7dcfb05` | GPT R14 裁决原文（FINAL_VERDICT: FAIL），E1 已上传归档（Drive ID `1Y4MX04NDaDYCOBZwYQJ8zdmZsVMGXXvF`）；本轮核对 MD5 一致，未重传 |
| `artifacts/R15/p1_r8_02_sandbox_pid_unknown_fix.md` | 13651 | `c2461c918a5516dfdc946959fc8f7d1f73dcd68294fee2e676d2d2e79926c80b` | A：R15-01 修复证据（新；三态 fail-closed，5 项新测试，变异 M1 4 失败） |
| `artifacts/R15/r15_prefix_transcript.txt` | 5916 | `7dfeab0897282cc0cace23e695e6fe565a5d95b339803ee5b7baff0a3853bd8d` | A：R15 5 项新测试修前笔录（新；4 FAIL / 1 ok；GPT 复现修前重现） |
| `artifacts/R15/r15_postfix_transcript.txt` | 2671 | `7551135a81a99826e2822616ffd244732db1e7094f9c80cb74f099972e909650` | A：R15 5 项新测试修后笔录（新；5/5 OK；两处复现检查点均反转） |
| `artifacts/R15/r15_d_full_suite.txt` | 16378 | `9964234a7454760bc66c511e9a0580bd5a4371997f0c5f56545c0d9e97f30e77` | D：全量笔录（新；Ran 390 OK） |
| `artifacts/R15/r15_d_standalone.txt` | 2389 | `1998895a1f98e4bc843bf2e4fa164962d97e51eed8bb210db6cee29d523fa78b` | D：standalone 笔录（新；Ran 111 OK） |
| `artifacts/R15/r15_d_validator.txt` | 1973 | `c82480eead46e1d12d3a15ef6ed5e2dfe4be93d5aefad08f542fa96faf7eeb98` | D：验证器笔录（新；20/20） |
| `artifacts/R15/release_acceptance.md` | 48158 | `15c5a12e9c46b02e1274002196b5cbf63425be0d7022ffa8be36437e3d946941` | D：R15 新候选验收报告（新；全量 390 OK、standalone 111 OK、12/12 run 1 + 第 13 步免除） |
| `artifacts/R15/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | 170474 | `e0fe7905d60b2512320e820d0b08a44949f1bde90ef264f460e110c436eb8194` | D：新 wheel，R15 唯一发行候选（新；验收构建，41 条目） |
| `artifacts/R15/release_candidate/manifest.json` | 6466 | `3f1b585a262ff727fea06e28564bf1d1a5a7f3f4f4426fdc56936589504d7167` | D 草稿 + E2 改写 review_package.md 项为最终值（新；freeze 表 review_package.md 一项已为最终值 `48df1efc…`，见上注记） |
| `artifacts/R15/release_candidate/install_matrix.json` | 2718 | `1e82077cb0e52d406ac547c31c25668296790371dc7157877b8992ba44d758dd` | D：干净环境验收 12/12 + 第 13 步免除（新；本轮上传，R14 的未上传） |
| `tasks/NEXT_ACTION.md` | 101745 | `1ec31a3a6dad4940a7e8df5d9f85af294f19756f5598ffce5ae72c23057cb9e6` | E2：最终版（R15 同步节已填入发送稿 SHA `8b321f6d…`）；已上传 Drive 并核对 MD5 |
| `tasks/progress.json` | 56707 | `94bcca6dda092dbb50b6704aafc5df2a3cb29f1e012ea6abd1341d17e84da2ff` | E2：已改为 `R14_FAIL_R15_PENDING` / current_task `R15`，generated_on 2026-11-30T19:36:34Z，notes 20 条（最终版；发送稿 SHA 不写入 progress.json） |
| `artifacts/R5/r5_evidence_index.md` | （本文件） | （自指，不在表内列出最终 SHA；最终版大小与 SHA256 见 WS 终报） | E2：本文件（§16 新增；发送稿 SHA 已填入，见上） |

## 17. R15 PASS 收尾（2026-11-30，Worker C，离线；R5 正文 §1–§6、R6 正文 §7、R7 正文 §8、R8 正文 §9、R9 正文 §10、R10 正文 §11、R11 正文 §12、R12 正文 §13、R13 正文 §14、R14 正文 §15 与 R15 正文 §16 未改写）

- R15 终审 PASS（发送 2026-11-30 20:05 GMT，同一新对话第 5/5 轮、本对话最后一轮；GPT-6.2 Extra High，菜单确认 "6.2 极高"；GPT 工作 14 分 45 秒，约 20:20 GMT 回复完成；裁决原文 `artifacts/R15/gpt_r15_verdict.md`，9,991 B，SHA256 `c27f6f7adac73686cdfef57b3fdf3d0917ae1e39b8db813775ffa6f130e2d9a1`）。FINAL_VERDICT: PASS。P1-R8-02 CLOSED；W11 CLOSED（受限执行环境范围）；R15 wheel（`e0fe7905…`，170,474 B，41 条目）正式接受为发行候选；GitHub 公开上传已获准，待执行。GPT 独立核验：wheel 身份 / RECORD 40/40 / 打包文件逐字节一致；干净环境 R15 新测试 5/5、R14 测试 13/13；全量套件 390 OK、standalone 111 OK、验证器 20/20、离线验收 12/12、第 13 步 EXEMPTED — NOT RUN；R14 与 R15 wheel 仅 verifiers.py 与 RECORD 两项不同；Drive 265 文件 264 MATCH + 1 自指行 0 MISMATCH。正式 live3 结论仍 INCONCLUSIVE；P0 0。非阻断：live3 仍 INCONCLUSIVE；Python 3.11 / Windows 未测；OOM / kill-asap 边界未证实。
- 裁决归档：`artifacts/R15/gpt_r15_verdict.md` 已落盘（9,991 B，SHA256 `c27f6f7adac73686cdfef57b3fdf3d0917ae1e39b8db813775ffa6f130e2d9a1`，含 FINAL_VERDICT: PASS 全文；本轮任务书称其“尚未落地、由主 agent 另行取回”，本工作员作业时已在磁盘上核实存在，大小与 SHA 以磁盘实测为准）。Drive 归档与重核由后续 worker 在所有文件定稿后统一做，本轮不做 Drive 操作。
- release_decision R15 补记（Worker A，2026-11-30）：已完成；`artifacts/W14/release_decision.md` 顶部加 R15 补记 10 行（第 11 行起与 R14 原文逐字节一致），53,162 B，SHA256 `c300be83408004656741ff44b265be64bb89b8f11b769e0985c5148f4df8e5f7`（旧 R14 版 51,238 B，`0bcefb44…`）。R15 终审 PASS、P1-R8-02 CLOSED、W11 CLOSED（受限执行环境范围）、wheel 正式接受为发行候选、GitHub 公开上传已获准。
- 验证器同步（Worker B，2026-11-30）：已完成；`artifacts/W13/validate_report.py` 31,217 B，SHA256 `bdd2169bf7bb1c3c45f41d4181893227d40c44385378cc76e02f9e5466b44b7d`（旧 `3dd5bd6e…`/25,615 B）；`artifacts/W13/report_validation.json` 3,261 B，SHA256 `9595d20aba10dee5e4d53891bab9066155f833881816d719cb27eb80fda7d239`（旧 `3e61b3cc…`/3,141 B）；验证器重跑 20/20 ALL CHECKS PASSED，输出 `artifacts/R15/r15_validator_after_pass.txt` 2,093 B，SHA256 `a305e9992707b397c05c1af71e11b1e6d7154f09b83050344cac942096c7918f`。验证器不在 wheel 内（wheel 41 条目无 validate_report/W13），wheel 仍冻结为 `e0fe7905…`（170,474 B）。
- 状态文件同步（Worker C，本工作员）：四文件已更新（见下表；本文件 §17 新增后自指行不列最终 SHA，最终版大小与 SHA256 见 Worker C 终报）。
- manifest 与 Drive 重核（Worker E，2026-11-30，R15 PASS 收尾）：本工作员执行；`artifacts/R15/release_candidate/manifest.json` freeze 表按本轮收尾后磁盘实测更新（见 manifest 内 dated 注记；wheel 项不动，`e0fe7905…`/170,474 B/41 条目）；裁决原文新上传、全部改动文件原位更新到 Drive 并全量重核，见 `artifacts/R15/drive_sha_check.md`（新版 v5）与 `artifacts/R15/r15_final_compare.json`（新版 v6）。不动根 `MANIFEST.sha256`（`d0367615…`），不动冻结的 `live3_run.json` 与 `make_live3_results.py`，不重建 wheel。
- Drive 收尾重核（Worker E，2026-11-30）：本轮 4 个新上传（裁决原文、`r15_validator_after_pass.txt`、上传执行单、上传清单）+ 10 个原位更新，Drive 目录最终 269 个文件，269 行 = 268 MATCH + 0 MISMATCH + 1 自指行（`r15_final_compare.json` 自身）；§17 首条所记“265 文件 264 MATCH + 1 自指行”为 Worker C 轮时点快照，见核对表 v5 与底表 v6。
- GitHub 上传准备：R15 wheel 为正式发行候选且上传已获准，上传待执行；上传本身不在本轮任务内。

| 磁盘路径 | 大小 | SHA256 | 说明 |
|---|---|---|---|
| `tasks/progress.json` | 58223 | `98000d35ce1de911047474f2c390af6507cb143ee0b442dbe0fb8f601b6e2159` | C：overall_status R15_PASS，current_task GitHub 公开上传待执行，generated_on 2026-11-30T20:26:47Z，notes 20 → 21 条（追加 R15 裁决记注，旧条目一字未动） |
| `tasks/NEXT_ACTION.md` | 103163 | `3d4a0e66756a370d0ad8f29b1c78daf70917d65f5557fc502fabaae3acfb5f0c` | C：顶栏改为 R15 PASS / 上传待发；新增 R15 PASS 收尾同步节；R15 同步节及以下历史一字未动 |
| `artifacts/R1/review_package.md` | 232143 | `0cda15058ac716aeda6a08b9d710bdd6d1a6c12d6b36d23c150407b85309ced4` | C：preamble 顶部加 R15 PASS 记注（第 4 行）；标题与状态行同步改为 R15 PASS；R1–R15 历史一字未动 |
| `artifacts/W14/release_decision.md` | 53162 | `c300be83408004656741ff44b265be64bb89b8f11b769e0985c5148f4df8e5f7` | A：顶部加 R15 补记 10 行（R15 PASS、P1-R8-02 CLOSED、W11 CLOSED、上传已获准）；第 11 行起与 R14 原文逐字节一致 |
| `artifacts/W13/validate_report.py` | 31217 | `bdd2169bf7bb1c3c45f41d4181893227d40c44385378cc76e02f9e5466b44b7d` | B：验证器同步（R15 措辞，W11 CLOSED）；重跑 20/20 ALL CHECKS PASSED |
| `artifacts/W13/report_validation.json` | 3261 | `9595d20aba10dee5e4d53891bab9066155f833881816d719cb27eb80fda7d239` | B：验证器输出（20/20 通过；all_checks_passed true） |
| `artifacts/R15/r15_validator_after_pass.txt` | 2093 | `a305e9992707b397c05c1af71e11b1e6d7154f09b83050344cac942096c7918f` | B：验证器重跑笔录（新；20/20 ALL CHECKS PASSED） |
| `artifacts/R5/r5_evidence_index.md` | （本文件） | （自指，不在表内列出最终 SHA；最终版大小与 SHA256 见 Worker E 终报） | C：本文件（§17 新增） |

## 附录：R5 文件 Drive 链接总表

> 链接为 Drive 连接器返回的 `webViewLink` 原值。`r5_evidence_index.md` 本文件上传后目录共 114 个文件。

| Drive 文件名 | Drive 链接 | 磁盘路径 | 磁盘 SHA256（前 12 位） | 核对 |
|---|---|---|---|---|
| verifiers.py | https://drive.google.com/file/d/1RTm8NrRnZFzKwzbDgc7WJjS9IziQP1J6/view?usp=drivesdk | `relaypatch/relaypatch/verification/verifiers.py` | `77535d501931…` | **MATCH** |
| test_recovery.py | https://drive.google.com/file/d/1xtg_z_V2p5dQbC-QYGV-DY3pMXoyyvRG/view?usp=drivesdk | `relaypatch/tests/test_recovery.py` | `6a12e98a2e93…` | **MATCH** |
| w11_execution_safety.md | https://docs.google.com/document/d/1ZNTxF35i0V01Wu80lLS1uchgJ4Ivzc27/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R5/w11_execution_safety.md` | `95f62c111166…` | **MATCH** |
| cost_interval_r5.md | https://docs.google.com/document/d/1xF7Xxd6HdurfKjYrgfhV2lExR6lCpv66/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R5/cost_interval_r5.md` | `164ab0678ef5…` | **MATCH** |
| p2_r4_01_fix.md | https://docs.google.com/document/d/165y-yprDVlqwG1AqME54TkmxVdLbzR9G/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R5/p2_r4_01_fix.md` | `fd27e5326e7a…` | **MATCH** |
| cost_interval.md | https://docs.google.com/document/d/10qBik-Zf9gdj3OXt9V_ImrxkHsMZGCwm/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R4/cost_interval.md` | `e3820cbc7dbf…` | **MATCH** |
| attempt_reconciliation.md | https://docs.google.com/document/d/1G7QfYvpbNZb-5x8u2yal14Cup-rt5O0_/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R3/attempt_reconciliation.md` | `9f9521d8dde4…` | **MATCH** |
| live3.md | https://docs.google.com/document/d/1EtWl5dz1GWXPWL0J53ZsVuPr6rn5-xqQ/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/W12/live3.md` | `563a37a63e3a…` | **MATCH** |
| report.json | https://drive.google.com/file/d/1dIxg_uinR05X46Ui3O9HweiGVWo7Xd3W/view?usp=drivesdk | `artifacts/W13/report.json` | `6b81a94a5c01…` | **MATCH** |
| report.html | https://drive.google.com/file/d/1bmdVyFuXn4p8dZGHHX_QpJeGce5cO_LG/view?usp=drivesdk | `relaypatch/examples/report.html` | `95897106b79b…` | **MATCH** |
| report.py | https://drive.google.com/file/d/14iNc7GYPwyrOuqWyEU3gi0sGtosqNNMc/view?usp=drivesdk | `relaypatch/relaypatch/report.py` | `ef7624f40e94…` | **MATCH** |
| release_decision.md | https://docs.google.com/document/d/1vkvmRPpJon7zhD3danjIfQMje54dmdN0/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/W14/release_decision.md` | `237a13247087…` | **MATCH** |
| README.md | https://docs.google.com/document/d/1CjNTlrBWl_TA6iG0Qc0cJttMjAAeE32C/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `relaypatch/README.md` | `7a13fa41e33c…` | **MATCH** |
| validate_report.py | https://drive.google.com/file/d/1TjXLczxQw15AGWDffNZkoNTIQ30cdxWL/view?usp=drivesdk | `artifacts/W13/validate_report.py` | `97a61fcb5fa4…` | **MATCH** |
| test_report.py | https://drive.google.com/file/d/15dxMy-CaRvEQjnnTlOjV0BiXjsQzw35c/view?usp=drivesdk | `relaypatch/tests/test_report.py` | `6dec47c80e9c…` | **MATCH** |
| report_validation.json | https://drive.google.com/file/d/1Jdw9z5DuX_XdFH-j8o4JvTN7MmUmMnre/view?usp=drivesdk | `artifacts/W13/report_validation.json` | `066b73c7f9da…` | **MATCH** |
| w11_status_update.md | https://docs.google.com/document/d/1dZM8c4AF2Bfkiq5nycwBqG4Ahm3vt7-5/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R5/w11_status_update.md` | `a17870e8a4fc…` | **MATCH** |
| relaypatch-0.0.1-py3-none-any.whl | https://drive.google.com/file/d/1DfxnTmjawRtwoAuuPpM8tfYmaAmhkyqG/view?usp=drivesdk | `artifacts/R5/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `6e1f579a63f7…` | **MATCH** |
| manifest.json | https://drive.google.com/file/d/1lOEZi20iuzYuDBLF8Ef03SCpGipgKJ1c/view?usp=drivesdk | `artifacts/R5/release_candidate/manifest.json` | `cd1cb0b3d5ef…` | **MATCH** |
| install_matrix.json | https://drive.google.com/file/d/1vFKCmKLeq2EIdH_BIjdB_thHwgqgFsFa/view?usp=drivesdk | `artifacts/R5/release_candidate/install_matrix.json` | `83a7490d08fd…` | **MATCH** |
| negative_cases.json | https://drive.google.com/file/d/13IfUf4MtwOR4gUNHCzssEEIuobXmjoEb/view?usp=drivesdk | `artifacts/R5/release_candidate/negative_cases.json` | `e16172717a9e…` | **MATCH** |
| config_check.json | https://drive.google.com/file/d/10Al8DDkiUw1GX4hppefA4TLqF9ItgLqw/view?usp=drivesdk | `artifacts/R5/release_candidate/config_check.json` | `3ed9fe4cc1e3…` | **MATCH** |
| savings_sweep.json | https://drive.google.com/file/d/1LGtLcKy70BuLEgixL8G1RTuKiGoj1Z75/view?usp=drivesdk | `artifacts/R5/release_candidate/savings_sweep.json` | `c7f1099f243a…` | **MATCH** |
| package-check.json | https://drive.google.com/file/d/1ajFpHUfj87E1RfeKrpx0mYODpY5P_Z_S/view?usp=drivesdk | `relaypatch/validation/package-check.json` | `da891482bd4b…` | **MATCH** |
| release_acceptance.md | https://docs.google.com/document/d/1aRWNpoIf60zcqzVxpCLeYjkCiRUkwstq/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R5/release_acceptance.md` | `46c0796ade63…` | **MATCH** |
| review_package.md | https://docs.google.com/document/d/1NSXkUo4DWJjwS20kFKCQBkF6CPOk4i2C/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R1/review_package.md` | `760c4fe4ded8…` | **MATCH** |
| progress.json | https://drive.google.com/file/d/1CjK5tU6r1RxrHoh7obkVkjbgMvpJtV5w/view?usp=drivesdk | `tasks/progress.json` | `631a591b4b3f…` | **MATCH** |
| NEXT_ACTION.md | https://docs.google.com/document/d/1Sj2FiukF5LoxffkK1lVlMFRdOojrtrQQ/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `tasks/NEXT_ACTION.md` | `66f95fbfb432…` | **MATCH** |
| gpt_r4_verdict.md | https://docs.google.com/document/d/1kS0C9pL0bw_xe-eoafpJbv-aL5DJZyLS/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R2/gpt_r4_verdict.md` | `71f7769fa7e7…` | **MATCH** |
| gpt_r5_verdict.md | https://docs.google.com/document/d/1XJKhJlk2wiqiBONDhJpEE1KhXvhDSXDP/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R2/gpt_r5_verdict.md` | `85039e1ce96c…` | **MATCH** |
| drive_sha_check.md | https://docs.google.com/document/d/1Q0DiSAxiW7d1HTsj0mSKepvy-0t1Iouj/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R5/drive_sha_check.md` | `a38b2c63a1db…` | **MATCH** |
| r5_evidence_index.md | https://docs.google.com/document/d/1aEg9-jI1Vtel5-SZ_pDKcKtkPGmcqWq7/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R5/r5_evidence_index.md` | （自指，见 §2 本文件行） | **MATCH（补链后重传版）** |
