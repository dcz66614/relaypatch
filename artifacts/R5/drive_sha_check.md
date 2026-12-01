# RelayPatch R5 — Drive SHA 最终核对表（drive_sha_check.md）

- 核对员：WS 工作员（同步 + R5 发送稿），RelayPatch R5。
- 核对时间：2026-11-29 06:35–06:55 GMT。全部离线、零模型调用；未重跑 244,980 次调用。
- 方法：磁盘 SHA256/MD5/大小全部从原始文件重算（本轮开始时 98 文件基线 + 上传后 112 文件全量重算两遍）；Drive 一侧取连接器 `files list` 的 `md5Checksum` + `size`（与 `files get` 逐项复核一致）。MD5 与大小同时一致即判定字节一致。上传后逐项核对；最后全量重核一次。
- Drive 归档目录：**RelayPatch-R1-R2-evidence** — https://drive.google.com/drive/folders/1O3wiWVKj9RhyGD19lyElv6quroHVuL0j
- 底表：`artifacts/R5/r5_final_compare.json`（最终全量核对机器可读底表，112 文件）、`artifacts/R5/r5_drive_list_final.json`（最终 Drive 原始返回）、`artifacts/R5/r5_upload_log.json`（26 项上传逐项核对记录：12 项原位更新 + 14 项新上传的 Drive MD5 复核）。

## 1. 结论

- 本轮操作：**15 个原位更新 + 14 个新上传 = 29 项，逐项核对全部一致（29/29）**；另 `gpt_r4_verdict.md`（W0 已上传）核对一致，未重传。
- 最终全量重核：Drive 目录 **112 个文件，112 个 MATCH，0 个 MISMATCH，0 个缺失，0 个多余文件**。本文件上传后目录为 113 个文件；`r5_evidence_index.md` 上传后为 114 个文件（均已逐项核对，见 `r5_evidence_index.md` 附录与终报）。
- 新 wheel（`artifacts/R5/release_candidate/relaypatch-0.0.1-py3-none-any.whl`，124,292 B）上传后核对 SHA256 `6e1f579a63f7d2fbdb743b595b051e6e966b9c6b2f3e2e12200a36049923d1a7`，与磁盘一致。
- R4 的 97 文件中未改动的 82 个文件（含 4 个约 1.18 GB 原始文件）本轮未重传，逐项核对仍为 MATCH；唯一的两处基线不一致（见 §3）均已查明原因并修复后重核。

## 2. 本轮操作逐项结果

### 2.1 原位更新（`files update`，ID/链接不变）——15 个，全部 MATCH

| 磁盘路径 | Drive 文件名 | Drive 文件 ID | 磁盘 SHA256 | 核对 |
|---|---|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | `verifiers.py` | `1RTm8NrRnZFzKwzbDgc7WJjS9IziQP1J6` | `77535d501931530b287c82542548d91748d9a678085fef0907d026cdcc491a48` | MATCH |
| `relaypatch/tests/test_recovery.py` | `test_recovery.py` | `1xtg_z_V2p5dQbC-QYGV-DY3pMXoyyvRG` | `6a12e98a2e93770fe96e8676c5b82c96b87b06e6e77afcbda916d4d64009b676` | MATCH |
| `relaypatch/relaypatch/report.py` | `report.py` | `14iNc7GYPwyrOuqWyEU3gi0sGtosqNNMc` | `ef7624f40e943460682d14d44afb33915f68518e5ecc8e576a987552b266b5e4` | MATCH |
| `artifacts/W13/report.json` | `report.json` | `1dIxg_uinR05X46Ui3O9HweiGVWo7Xd3W` | `6b81a94a5c0110b5cc5b17a01ad9850f23da149b38d0f0829a57f454a0b1d18f` | MATCH |
| `relaypatch/examples/report.html` | `report.html` | `1bmdVyFuXn4p8dZGHHX_QpJeGce5cO_LG` | `95897106b79b0d31148b0610d28b9ca6cad9c867b7ea7deba32c004e59bb896b` | MATCH |
| `artifacts/W13/report_validation.json` | `report_validation.json` | `1Jdw9z5DuX_XdFH-j8o4JvTN7MmUmMnre` | `066b73c7f9dae3a655747e972291e90f02ed9c0916511c144f60e3ca64962a97` | MATCH |
| `artifacts/W12/live3.md` | `live3.md` | `1EtWl5dz1GWXPWL0J53ZsVuPr6rn5-xqQ` | `563a37a63e3ab14d672751f229d5c6e6f96ea61e63167a19252b0cff9db90da3` | MATCH |
| `artifacts/W14/release_decision.md` | `release_decision.md` | `1vkvmRPpJon7zhD3danjIfQMje54dmdN0` | `237a13247087fdf65c36150c0ed508cb7c25cac1f3237d01eab9afb4b0b823e9` | MATCH |
| `relaypatch/README.md` | `README.md` | `1CjNTlrBWl_TA6iG0Qc0cJttMjAAeE32C` | `7a13fa41e33cefc47b662b0f3a8159c11c0a0a91a1e35837851b10e27f5bcb63` | MATCH |
| `artifacts/R4/cost_interval.md` | `cost_interval.md` | `10qBik-Zf9gdj3OXt9V_ImrxkHsMZGCwm` | `e3820cbc7dbf289f1e4e2af440498c26973ccba94cd025384f25d614f315c16f` | MATCH |
| `artifacts/R3/attempt_reconciliation.md` | `attempt_reconciliation.md` | `1G7QfYvpbNZb-5x8u2yal14Cup-rt5O0_` | `9f9521d8dde43c93ec28365c6fae371bc7c4a78c7278533471eec54c6146c77d` | MATCH |
| `artifacts/R4/r4_evidence_index.md` | `r4_evidence_index.md` | `1SOV2qjqadJAQuntWFWrfeP46Qg31Z5NZ` | `8dfad31cc3266c976102e5795b1f733076fe9e91eaaa25dcdff8b02a5059f135` | MATCH |
| `artifacts/R1/review_package.md` | `review_package.md` | `1NSXkUo4DWJjwS20kFKCQBkF6CPOk4i2C` | `760c4fe4ded8224f2cb3c012ea505047361277881373e561707558f16b95c365` | MATCH |
| `tasks/progress.json` | `progress.json` | `1CjK5tU6r1RxrHoh7obkVkjbgMvpJtV5w` | `631a591b4b3fc4fcc29530bb36229eff18d3cda147a5454d71dec63403f46921` | MATCH |
| `tasks/NEXT_ACTION.md` | `NEXT_ACTION.md` | `1Sj2FiukF5LoxffkK1lVlMFRdOojrtrQQ` | `66f95fbfb432c5cc540a157f66e4613d550d5dcaf464ab6bc71ac829e5469c14` | MATCH |

注：`r4_evidence_index.md` 本工作员未改内容（见 §3）；`review_package.md` / `tasks/progress.json` / `tasks/NEXT_ACTION.md` 为本轮同步工作员的改动（R5 一节、R4_FAIL_R5_PENDING 状态），一并原位更新。

### 2.2 新上传（`+upload`）——14 个，全部 MATCH

| 磁盘路径 | Drive 文件名 | Drive 文件 ID | 磁盘 SHA256 | 核对 |
|---|---|---|---|---|
| `artifacts/R5/cost_interval_r5.md` | `cost_interval_r5.md` | `1xF7Xxd6HdurfKjYrgfhV2lExR6lCpv66` | `164ab0678ef59c2c79d9441ffef56ee88f0c893d019aa6ff15668f0a6b2d226c` | MATCH |
| `artifacts/R5/p2_r4_01_fix.md` | `p2_r4_01_fix.md` | `165y-yprDVlqwG1AqME54TkmxVdLbzR9G` | `fd27e5326e7aa7a22c40040ba804cecf663125204b9bafd971a8a515c073d935` | MATCH |
| `artifacts/R5/w11_execution_safety.md` | `w11_execution_safety.md` | `1ZNTxF35i0V01Wu80lLS1uchgJ4Ivzc27` | `95f62c111166c3282f068005a33f1739841ff67ed97ffd16d4dec71417520308` | MATCH |
| `artifacts/R5/w11_status_update.md` | `w11_status_update.md` | `1dZM8c4AF2Bfkiq5nycwBqG4Ahm3vt7-5` | `a17870e8a4fcf92c1be6c37e98a5dd8b2c01707e5212fc3132885d62fb5fa94e` | MATCH |
| `artifacts/R5/release_acceptance.md` | `release_acceptance.md` | `1aRWNpoIf60zcqzVxpCLeYjkCiRUkwstq` | `46c0796ade638fa6dae5047a3fce88e3b361681992ed3a35b46330af955dc256` | MATCH |
| `artifacts/R5/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `relaypatch-0.0.1-py3-none-any.whl` | `1DfxnTmjawRtwoAuuPpM8tfYmaAmhkyqG` | `6e1f579a63f7d2fbdb743b595b051e6e966b9c6b2f3e2e12200a36049923d1a7` | MATCH |
| `artifacts/R5/release_candidate/manifest.json` | `manifest.json` | `1lOEZi20iuzYuDBLF8Ef03SCpGipgKJ1c` | `cd1cb0b3d5ef770ae24e9f069acf5a425ede765ff3e0701204bbd8d202b2876d` | MATCH |
| `artifacts/R5/release_candidate/install_matrix.json` | `install_matrix.json` | `1vFKCmKLeq2EIdH_BIjdB_thHwgqgFsFa` | `83a7490d08fd91151bbe757a58f77d0e6494b5cdadb3f262cc0f7ebdc43f959f` | MATCH |
| `artifacts/R5/release_candidate/negative_cases.json` | `negative_cases.json` | `13IfUf4MtwOR4gUNHCzssEEIuobXmjoEb` | `e16172717a9e8d39687ff44e7860776409329e614df8cd38320cbe1af5da2fa1` | MATCH |
| `artifacts/R5/release_candidate/config_check.json` | `config_check.json` | `10Al8DDkiUw1GX4hppefA4TLqF9ItgLqw` | `3ed9fe4cc1e380c6c165ef46a2ada083e3512343d81df75b96d8c4002cc916d3` | MATCH |
| `artifacts/R5/release_candidate/savings_sweep.json` | `savings_sweep.json` | `1LGtLcKy70BuLEgixL8G1RTuKiGoj1Z75` | `c7f1099f243a8ffa1d11ff65dd821dd442d51cb63a2ca6403d07023c92e66203` | MATCH |
| `relaypatch/validation/package-check.json` | `package-check.json` | `1ajFpHUfj87E1RfeKrpx0mYODpY5P_Z_S` | `da891482bd4b5057159f65331443db6203ed5b06b0d10a1698d922c1788d90c7` | MATCH |
| `artifacts/W13/validate_report.py` | `validate_report.py` | `1TjXLczxQw15AGWDffNZkoNTIQ30cdxWL` | `97a61fcb5fa41eb3b281d609426078127a278caab4f76921af6ac421cbf6b7df` | MATCH |
| `relaypatch/tests/test_report.py` | `test_report.py` | `15dxMy-CaRvEQjnnTlOjV0BiXjsQzw35c` | `6dec47c80e9cad4a8a628bb235ed9c294b6eaaa087e9e4be5059dd1839381248` | MATCH |

### 2.3 已在 Drive、无需重传（W0 上传，本轮核对一致）——1 个

| 磁盘路径 | Drive 文件名 | Drive 文件 ID | 磁盘 SHA256 | 核对 |
|---|---|---|---|---|
| `artifacts/R2/gpt_r4_verdict.md` | `gpt_r4_verdict.md` | `1kS0C9pL0bw_xe-eoafpJbv-aL5DJZyLS` | `71f7769fa7e79fb82ce31c08c2e67ac4164fd28f6ca8242363fef3f8c8c542e0` | MATCH |

## 3. 基线核对发现的两处不一致（已查明并修复）

本轮开始时 Drive（98 文件）与磁盘逐项比对：85 个 MATCH，13 个 MISMATCH。其中 11 个为 R5 改动文件（见 §2.1 前 11 行），其余 2 个为 R4 上传后、R5 开始前的磁盘改动：

1. **`artifacts/R4/r4_evidence_index.md`**（磁盘 28,987 B，Drive 28,612 B）：磁盘版 mtime 2026-11-29 04:01:02（R4 上传 01:53 之后），内容增加了 §5 第 1 项——协调员记录 `r4_send_draft.md` 已于 ~03:5x 写成。文件本身是 R4 历史文件，本工作员未改其内容；已将当前磁盘版原位同步到同一 Drive 文件 ID 并核对一致。
2. **`tasks/NEXT_ACTION.md`**（磁盘 37,522 B，Drive 37,443 B）：磁盘版 mtime 2026-11-29 04:01:13，同样为 R4 发送前的协调员编辑。本轮任务 5 已将其顶栏改写为 R4 FAIL / R5 待发（40,825 B），改后版已原位更新并核对一致。

另记一处本轮操作中的修复：`tasks/progress.json` 在追加 R5 notes 条目时一度写成无效 JSON（多余引号与行末逗号），当场以 `json.load` 查出并逐行修复，上传前已验证为有效 JSON（`overall_status: R4_FAIL_R5_PENDING`，`current_task: R5`，notes 9 条）。上传的最终版 SHA256 `631a591b4b3fc4fcc29530bb36229eff18d3cda147a5454d71dec63403f46921` 与 Drive 一致。

## 4. 未上传的文件（有意排除）

- `artifacts/R5/r5_send_draft.md`：发送稿，只存磁盘（与 R4 做法一致，`r4_send_draft.md` 亦未上传）；发送时以磁盘版为准。
- `artifacts/R5/r5_final_compare.json` / `r5_drive_list_final.json` / `r5_upload_log.json`：机器可读工作底表，随核对表备查（未上传）。
- `relaypatch/build/lib/relaypatch/report.py`：陈旧构建产物（R4 已排除），本轮亦不上传。
- 完整 transcript 全文（`~/workspace/agents/c993f9ae-…/context_fetch-call_01a20e25ec43741294bacf396a5a309a.txt`）：R4 定夺只传摘录，不传全文。
- SQLite `-wal`/`-shm` 伴生文件：瞬时文件，不属于证据。

## 5. 说明

1. 本文件正文 §2 各行的 Drive 文件 ID 与 SHA256 全值以 `r5_final_compare.json` 与附录全量表为准（正文表格由底表逐项转录，已与底表逐行对过）。
2. 本文件上传后目录为 113 个文件；`r5_evidence_index.md` 上传后为 114 个文件。附录全量表为上传本文件前的 112 文件快照（112/112 MATCH）；本文件自身的上传核对（ID、MD5）记录在 `r5_evidence_index.md` 附录中。
3. R5 改动文件的磁盘 SHA 均与各工作员终报声明一致（`verifiers.py` `77535d50…`、`report.py` `ef7624f4…`、`report.json` `6b81a94a…`、`report.html` `95897106…`、`live3.md` `563a37a6…`、`release_decision.md` `237a1324…`、新 wheel `6e1f579a…`），已逐项复核。

## 附录：Drive 全量核对表（最终快照，112 个文件，112/112 MATCH）

> 快照时间 2026-11-29 06:5x GMT（全量重核后）。本文件与 `r5_evidence_index.md` 尚未计入本表（其上传核对见 §5 第 2 条与 `r5_evidence_index.md`）。

| # | Drive 文件名 | Drive 大小 | Drive MD5 | Drive 修改时间 (UTC) | 磁盘路径 | 磁盘大小 | 磁盘 MD5 | 磁盘 SHA256 | 结论 |
|---:|---|---|---|---|---|---|---|---|---|
| 1 | 02_EXECUTION_PLAN.md | 26751 | `b999d7f59b5a…` | 2026-11-28T21:47:14.722Z | `02_EXECUTION_PLAN.md` | 26751 | `b999d7f59b5a…` | `eb4439f0c0b6…` | **MATCH** |
| 2 | 03_TECHNICAL_SPEC.md | 16747 | `99aa72418413…` | 2026-11-28T21:47:16.322Z | `03_TECHNICAL_SPEC.md` | 16747 | `99aa72418413…` | `64b2766eba76…` | **MATCH** |
| 3 | 04_EVALUATION_PROTOCOL.md | 12851 | `f799c5e51cd2…` | 2026-11-28T21:47:18.110Z | `04_EVALUATION_PROTOCOL.md` | 12851 | `f799c5e51cd2…` | `347cd46d0ae5…` | **MATCH** |
| 4 | 07_NATIVE_RESEARCH_PLAN.md | 20423 | `cfb5b4634275…` | 2026-11-28T21:47:19.813Z | `07_NATIVE_RESEARCH_PLAN.md` | 20423 | `cfb5b4634275…` | `31f3c2f2b9a0…` | **MATCH** |
| 5 | adjudicator_fix.md | 10589 | `0aade3097c38…` | 2026-11-28T23:41:29.201Z | `artifacts/R3/adjudicator_fix.md` | 10589 | `0aade3097c38…` | `0087e17cb6d8…` | **MATCH** |
| 6 | attempt_ledger.csv | 311074 | `46ca9133b563…` | 2026-11-28T23:41:31.171Z | `artifacts/R3/attempt_ledger.csv` | 311074 | `46ca9133b563…` | `31da4916e58a…` | **MATCH** |
| 7 | attempt_reconciliation.md | 30247 | `1747da4e83b3…` | 2026-11-29T06:42:16.987Z | `artifacts/R3/attempt_reconciliation.md` | 30247 | `1747da4e83b3…` | `9f9521d8dde4…` | **MATCH** |
| 8 | attempt_reconciliation_summary.json | 4147 | `1ee79a239114…` | 2026-11-28T23:41:35.209Z | `artifacts/R3/attempt_reconciliation_summary.json` | 4147 | `1ee79a239114…` | `0ed852b10e18…` | **MATCH** |
| 9 | build_attempt_ledger.py | 18341 | `5fabbc608bcc…` | 2026-11-28T23:41:37.158Z | `artifacts/R3/build_attempt_ledger.py` | 18341 | `5fabbc608bcc…` | `c4f423a5ff4b…` | **MATCH** |
| 10 | capability_matrix.json | 6332 | `da80d0a2b60f…` | 2026-11-29T01:36:43.847Z | `artifacts/W14/capability_matrix.json` | 6332 | `da80d0a2b60f…` | `69cc3a6e68ad…` | **MATCH** |
| 11 | cluster_bootstrap.json | 7732 | `3c203f458fe0…` | 2026-11-28T23:41:38.715Z | `artifacts/R3/cluster_bootstrap.json` | 7732 | `3c203f458fe0…` | `2336f8d91f0f…` | **MATCH** |
| 12 | cluster_bootstrap.py | 8455 | `4a48311df12b…` | 2026-11-28T23:41:40.218Z | `artifacts/R3/cluster_bootstrap.py` | 8455 | `4a48311df12b…` | `9aa579fe65e5…` | **MATCH** |
| 13 | config_check.json | 305 | `54f47a4c36e9…` | 2026-11-29T06:42:56.106Z | `artifacts/R5/release_candidate/config_check.json` | 305 | `54f47a4c36e9…` | `3ed9fe4cc1e3…` | **MATCH** |
| 14 | consistency_sweep.md | 18898 | `d2c9171c4dab…` | 2026-11-29T01:47:14.446Z | `artifacts/R4/consistency_sweep.md` | 18898 | `d2c9171c4dab…` | `5c2c1bc04f30…` | **MATCH** |
| 15 | cost_interval.md | 47011 | `bae587336b20…` | 2026-11-29T06:42:12.972Z | `artifacts/R4/cost_interval.md` | 47011 | `bae587336b20…` | `e3820cbc7dbf…` | **MATCH** |
| 16 | cost_interval_r5.md | 25140 | `9144b835587d…` | 2026-11-29T06:42:43.927Z | `artifacts/R5/cost_interval_r5.md` | 25140 | `9144b835587d…` | `164ab0678ef5…` | **MATCH** |
| 17 | cost_recompute.json | 11007 | `0928089bcee9…` | 2026-11-29T01:37:49.494Z | `artifacts/R4/cost_recompute.json` | 11007 | `0928089bcee9…` | `55ee002e26eb…` | **MATCH** |
| 18 | cost_recompute2.json | 4544 | `9ec203aef97d…` | 2026-11-29T01:37:51.273Z | `artifacts/R4/cost_recompute2.json` | 4544 | `9ec203aef97d…` | `f188179fc635…` | **MATCH** |
| 19 | drive_audit_r3.md | 34745 | `da3b9e4ea6a9…` | 2026-11-29T01:37:57.032Z | `artifacts/R4/drive_audit_r3.md` | 34745 | `da3b9e4ea6a9…` | `c10226af893b…` | **MATCH** |
| 20 | drive_sha_check.md | 28863 | `dbdf360cf154…` | 2026-11-29T01:51:06.674Z | `artifacts/R4/drive_sha_check.md` | 28863 | `dbdf360cf154…` | `3b6012579171…` | **MATCH** |
| 21 | evidence_a_frozen_docs.md | 8706 | `200d4e775a7e…` | 2026-11-28T21:46:24.390Z | `artifacts/R2/evidence_a_frozen_docs.md` | 8706 | `200d4e775a7e…` | `ee0b4f152bb9…` | **MATCH** |
| 22 | evidence_b_manifest.md | 26118 | `96e3f36061ff…` | 2026-11-28T21:46:26.136Z | `artifacts/R2/evidence_b_manifest.md` | 26118 | `96e3f36061ff…` | `d4e500654f01…` | **MATCH** |
| 23 | evidence_c_prereg_timeline.md | 27912 | `e6755a85cc61…` | 2026-11-28T21:46:27.988Z | `artifacts/R2/evidence_c_prereg_timeline.md` | 27912 | `e6755a85cc61…` | `11008ad11871…` | **MATCH** |
| 24 | evidence_d_raw_records.md | 3707 | `a7cfbd627c03…` | 2026-11-28T21:46:29.882Z | `artifacts/R2/evidence_d_raw_records.md` | 3707 | `a7cfbd627c03…` | `bd6c11fb4972…` | **MATCH** |
| 25 | evidence_f_reconciliation.md | 7999 | `28f0dc729780…` | 2026-11-28T21:50:59.781Z | `artifacts/R2/evidence_f_reconciliation.md` | 7999 | `28f0dc729780…` | `d1eefaa865b1…` | **MATCH** |
| 26 | evidence_g_source_map.md | 41967 | `5c1710524fdd…` | 2026-11-28T21:46:33.479Z | `artifacts/R2/evidence_g_source_map.md` | 41967 | `5c1710524fdd…` | `f9bda72b76bf…` | **MATCH** |
| 27 | evidence_h_w13.md | 17148 | `55948e0744b5…` | 2026-11-28T21:46:35.157Z | `artifacts/R2/evidence_h_w13.md` | 17148 | `55948e0744b5…` | `b09464daa7d7…` | **MATCH** |
| 28 | evidence_i_w14_secrets.md | 24461 | `7f8f4f7f3d84…` | 2026-11-28T21:46:36.859Z | `artifacts/R2/evidence_i_w14_secrets.md` | 24461 | `7f8f4f7f3d84…` | `c8b17a2d82aa…` | **MATCH** |
| 29 | gpt_r2_verdict.md | 7027 | `d43862becf88…` | 2026-11-29T01:37:41.994Z | `artifacts/R2/gpt_r2_verdict.md` | 7027 | `d43862becf88…` | `28e15b2aa2a1…` | **MATCH** |
| 30 | gpt_r3_verdict.md | 17745 | `f509c7f28927…` | 2026-11-29T01:37:43.931Z | `artifacts/R2/gpt_r3_verdict.md` | 17745 | `f509c7f28927…` | `27dfc0039368…` | **MATCH** |
| 31 | gpt_r4_verdict.md | 16343 | `5357f175a247…` | 2026-11-29T04:45:17.467Z | `artifacts/R2/gpt_r4_verdict.md` | 16343 | `5357f175a247…` | `71f7769fa7e7…` | **MATCH** |
| 32 | install_matrix.json | 2398 | `cd71d02d5688…` | 2026-11-29T06:42:53.517Z | `artifacts/R5/release_candidate/install_matrix.json` | 2398 | `cd71d02d5688…` | `83a7490d08fd…` | **MATCH** |
| 33 | isolation_fix.md | 15534 | `8e2beef9c330…` | 2026-11-28T23:50:54.464Z | `artifacts/R3/isolation_fix.md` | 15534 | `8e2beef9c330…` | `715365e85d9f…` | **MATCH** |
| 34 | ledger_join_check.py | 2974 | `8cf0f564fe6e…` | 2026-11-28T21:47:30.948Z | `artifacts/W12/ledger_join_check.py` | 2974 | `8cf0f564fe6e…` | `c94da57d8a75…` | **MATCH** |
| 35 | live2_cost_note.md | 9399 | `c4ea70d5ff76…` | 2026-11-28T21:47:34.646Z | `artifacts/W12/live2_cost_note.md` | 9399 | `c4ea70d5ff76…` | `60d30530d686…` | **MATCH** |
| 36 | live2_costs.sqlite3 | 121647104 | `684122ac3a74…` | 2026-11-29T01:45:37.608Z | `artifacts/W12/live2_costs.sqlite3` | 121647104 | `684122ac3a74…` | `4b98473826cc…` | **MATCH** |
| 37 | live2_preregistration.json | 8274 | `6e852dbf6884…` | 2026-11-28T21:47:03.002Z | `artifacts/W12/live2_preregistration.json` | 8274 | `6e852dbf6884…` | `7cf4326cb4a8…` | **MATCH** |
| 38 | live2_run.json | 15823120 | `6aa0936e79f8…` | 2026-11-28T21:46:55.986Z | `artifacts/W12/results/live2_run.json` | 15823120 | `6aa0936e79f8…` | `38837b3be33f…` | **MATCH** |
| 39 | live2_runs.jsonl | 218968874 | `cfb4b792ef61…` | 2026-11-29T00:39:47.665Z | `artifacts/W12/results/live2_runs.jsonl` | 218968874 | `cfb4b792ef61…` | `924d6fa91a00…` | **MATCH** |
| 40 | live2_tasks.json | 6177232 | `f0ac377482ad…` | 2026-11-28T21:47:01.016Z | `artifacts/W12/live2_tasks.json` | 6177232 | `f0ac377482ad…` | `01a2b15ec51c…` | **MATCH** |
| 41 | live2_verdict.json | 2199 | `f5bf47042db6…` | 2026-11-28T21:46:47.620Z | `artifacts/W12/results/live2_verdict.json` | 2199 | `f5bf47042db6…` | `c95b688a543e…` | **MATCH** |
| 42 | live3.md | 36245 | `2a882ddb4fad…` | 2026-11-29T06:42:00.645Z | `artifacts/W12/live3.md` | 36245 | `2a882ddb4fad…` | `563a37a63e3a…` | **MATCH** |
| 43 | live3.md.pre-r3.bak | 6871 | `9602c39f25e2…` | 2026-11-28T23:41:41.992Z | `artifacts/R3/live3.md.pre-r3.bak` | 6871 | `9602c39f25e2…` | `3c342ddbc8c4…` | **MATCH** |
| 44 | live3_cost_note.md | 17553 | `660008b98708…` | 2026-11-29T01:37:20.885Z | `artifacts/W12/live3_cost_note.md` | 17553 | `660008b98708…` | `f2ca4cd45507…` | **MATCH** |
| 45 | live3_costs.sqlite3 | 206761984 | `ac6f4db9f22c…` | 2026-11-29T00:51:26.814Z | `artifacts/W12/live3_costs.sqlite3` | 206761984 | `ac6f4db9f22c…` | `a0708d046a98…` | **MATCH** |
| 46 | live3_preregistration.json | 13823 | `3e1c9a6e8d99…` | 2026-11-28T21:47:04.858Z | `artifacts/W12/live3_preregistration.json` | 13823 | `3e1c9a6e8d99…` | `24821d821c0b…` | **MATCH** |
| 47 | live3_run.json | 5743812 | `7e1726a1846b…` | 2026-11-29T01:36:35.251Z | `artifacts/W12/results/live3_run.json` | 5743812 | `7e1726a1846b…` | `2c47f9b3ae49…` | **MATCH** |
| 48 | live3_run.json.pre-r3.bak | 5743514 | `12ba40d8dc8f…` | 2026-11-28T23:41:45.161Z | `artifacts/R3/live3_run.json.pre-r3.bak` | 5743514 | `12ba40d8dc8f…` | `60e8716f515b…` | **MATCH** |
| 49 | live3_runs.jsonl | 636399015 | `d6e7c74bcceb…` | 2026-11-29T00:42:09.596Z | `artifacts/W12/results/live3_runs.jsonl` | 636399015 | `d6e7c74bcceb…` | `3da20852700f…` | **MATCH** |
| 50 | live3_verdict.json | 3694 | `8d06f0fa2103…` | 2026-11-29T01:36:39.842Z | `artifacts/W12/results/live3_verdict.json` | 3694 | `8d06f0fa2103…` | `8957569f7138…` | **MATCH** |
| 51 | live3_verdict.json.pre-r3.bak | 3278 | `3187e8cbda5e…` | 2026-11-28T23:41:46.910Z | `artifacts/R3/live3_verdict.json.pre-r3.bak` | 3278 | `3187e8cbda5e…` | `b89257fa90a1…` | **MATCH** |
| 52 | make_capability_matrix.py | 6312 | `3a05b091561a…` | 2026-11-29T01:37:27.510Z | `artifacts/W14/make_capability_matrix.py` | 6312 | `3a05b091561a…` | `4861809322da…` | **MATCH** |
| 53 | make_live2_results.py | 44898 | `492c59fb80f1…` | 2026-11-28T21:47:29.240Z | `artifacts/W12/make_live2_results.py` | 44898 | `492c59fb80f1…` | `550e9bda5bab…` | **MATCH** |
| 54 | make_live3_results.py | 66967 | `b7b22a594f06…` | 2026-11-29T01:36:28.666Z | `artifacts/W12/make_live3_results.py` | 66967 | `b7b22a594f06…` | `77f48658d4e4…` | **MATCH** |
| 55 | make_live3_results.py.pre-r3.bak | 63512 | `665d780d2b3c…` | 2026-11-28T23:41:49.257Z | `artifacts/R3/make_live3_results.py.pre-r3.bak` | 63512 | `665d780d2b3c…` | `275ef98a04d2…` | **MATCH** |
| 56 | manifest.json | 1451 | `c90973232c6f…` | 2026-11-29T06:42:52.071Z | `artifacts/R5/release_candidate/manifest.json` | 1451 | `c90973232c6f…` | `cd1cb0b3d5ef…` | **MATCH** |
| 57 | MANIFEST.sha256 | 9604 | `a8a9ab2f1478…` | 2026-11-28T21:47:23.591Z | `MANIFEST.sha256` | 9604 | `a8a9ab2f1478…` | `d03676156393…` | **MATCH** |
| 58 | negative_cases.json | 1267 | `6eeae1569503…` | 2026-11-29T06:42:54.776Z | `artifacts/R5/release_candidate/negative_cases.json` | 1267 | `6eeae1569503…` | `e16172717a9e…` | **MATCH** |
| 59 | NEXT_ACTION.md | 40825 | `c0d33789bb53…` | 2026-11-29T06:51:45.620Z | `tasks/NEXT_ACTION.md` | 40825 | `c0d33789bb53…` | `66f95fbfb432…` | **MATCH** |
| 60 | p2_corrections.md | 6933 | `27d3243aa0d2…` | 2026-11-28T21:54:17.081Z | `artifacts/R2/p2_corrections.md` | 6933 | `27d3243aa0d2…` | `238d92388167…` | **MATCH** |
| 61 | p2_r4_01_fix.md | 18586 | `a02016acb2f0…` | 2026-11-29T06:42:45.476Z | `artifacts/R5/p2_r4_01_fix.md` | 18586 | `a02016acb2f0…` | `fd27e5326e7a…` | **MATCH** |
| 62 | p2_recheck.json | 6306 | `ce12f981d297…` | 2026-11-28T21:46:22.772Z | `artifacts/R2/p2_recheck.json` | 6306 | `ce12f981d297…` | `befb294c9c7c…` | **MATCH** |
| 63 | package-check.json | 1152 | `3d500465bad0…` | 2026-11-29T06:42:59.129Z | `relaypatch/validation/package-check.json` | 1152 | `3d500465bad0…` | `da891482bd4b…` | **MATCH** |
| 64 | progress.json | 39121 | `85bc8901704a…` | 2026-11-29T06:51:42.238Z | `tasks/progress.json` | 39121 | `85bc8901704a…` | `631a591b4b3f…` | **MATCH** |
| 65 | r2_evidence_index.md | 16501 | `34737df5dbe8…` | 2026-11-28T21:54:20.477Z | `artifacts/R2/r2_evidence_index.md` | 16501 | `34737df5dbe8…` | `09eeee07fb5b…` | **MATCH** |
| 66 | r3_evidence_index.md | 16922 | `29ba7ff76876…` | 2026-11-28T23:54:26.617Z | `artifacts/R3/r3_evidence_index.md` | 16922 | `29ba7ff76876…` | `d858819912f9…` | **MATCH** |
| 67 | r3_send_draft.md | 7720 | `e1dbc6ca072b…` | 2026-11-28T23:45:50.512Z | `artifacts/R3/r3_send_draft.md` | 7720 | `e1dbc6ca072b…` | `cec2cdb54129…` | **MATCH** |
| 68 | r4_evidence_index.md | 28987 | `d9a03fda6f41…` | 2026-11-29T06:42:20.664Z | `artifacts/R4/r4_evidence_index.md` | 28987 | `d9a03fda6f41…` | `8dfad31cc326…` | **MATCH** |
| 69 | README.md | 10734 | `866a3f8da39c…` | 2026-11-29T06:42:09.021Z | `relaypatch/README.md` | 10734 | `866a3f8da39c…` | `7a13fa41e33c…` | **MATCH** |
| 70 | recompute_cost_interval.py | 19932 | `ffcc13ca9cb5…` | 2026-11-29T01:37:58.894Z | `artifacts/R4/recompute_cost_interval.py` | 19932 | `ffcc13ca9cb5…` | `576099716e12…` | **MATCH** |
| 71 | recompute_cost_interval2.py | 9719 | `073d7b4a6435…` | 2026-11-29T01:38:01.047Z | `artifacts/R4/recompute_cost_interval2.py` | 9719 | `073d7b4a6435…` | `e3c503ae43a1…` | **MATCH** |
| 72 | recompute_stratified.py | 20892 | `06baa0f39565…` | 2026-11-28T23:41:51.397Z | `artifacts/R3/recompute_stratified.py` | 20892 | `06baa0f39565…` | `1a8d52b210e5…` | **MATCH** |
| 73 | recompute_supplement.py | 6336 | `3c3660ee5d44…` | 2026-11-28T23:41:53.547Z | `artifacts/R3/recompute_supplement.py` | 6336 | `3c3660ee5d44…` | `c1dc20516d18…` | **MATCH** |
| 74 | reconciliation_check.py | 3168 | `9dd251a860ca…` | 2026-11-28T21:50:49.300Z | `artifacts/W12/reconciliation_check.py` | 3168 | `9dd251a860ca…` | `21f1ec229cbb…` | **MATCH** |
| 75 | relaypatch-0.0.1-py3-none-any.whl | 124292 | `ecaf9c945525…` | 2026-11-29T06:42:50.800Z | `artifacts/R5/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | 124292 | `ecaf9c945525…` | `6e1f579a63f7…` | **MATCH** |
| 76 | relaypatch-r1-source.zip | 8918219 | `eb1679fcc1c7…` | 2026-11-28T21:47:38.249Z | `/home/hatch/workspace/relaypatch-r1-review/relaypatch-r1-source.zip` | 8918219 | `eb1679fcc1c7…` | `04aacb10364b…` | **MATCH** |
| 77 | release_acceptance.md | 13909 | `b1128578a631…` | 2026-11-29T06:42:49.501Z | `artifacts/R5/release_acceptance.md` | 13909 | `b1128578a631…` | `46c0796ade63…` | **MATCH** |
| 78 | release_decision.md | 16925 | `1829c1100d6b…` | 2026-11-29T06:42:04.972Z | `artifacts/W14/release_decision.md` | 16925 | `1829c1100d6b…` | `237a13247087…` | **MATCH** |
| 79 | report.html | 29187 | `e77a417e2e22…` | 2026-11-29T06:41:53.264Z | `relaypatch/examples/report.html` | 29187 | `e77a417e2e22…` | `95897106b79b…` | **MATCH** |
| 80 | report.json | 36226 | `e0e38526b1c3…` | 2026-11-29T06:41:49.832Z | `artifacts/W13/report.json` | 36226 | `e0e38526b1c3…` | `6b81a94a5c01…` | **MATCH** |
| 81 | report.py | 54039 | `ba2a6ca3c04f…` | 2026-11-29T06:41:46.573Z | `relaypatch/relaypatch/report.py` | 54039 | `ba2a6ca3c04f…` | `ef7624f40e94…` | **MATCH** |
| 82 | report_validation.json | 2508 | `81d1fc8b5584…` | 2026-11-29T06:41:57.050Z | `artifacts/W13/report_validation.json` | 2508 | `81d1fc8b5584…` | `066b73c7f9da…` | **MATCH** |
| 83 | required_material.md | 36388 | `1ccf9dbdb6d3…` | 2026-11-28T23:41:55.578Z | `artifacts/R3/required_material.md` | 36388 | `1ccf9dbdb6d3…` | `88522fd8a628…` | **MATCH** |
| 84 | rerun_r3.stderr | 0 | `d41d8cd98f00…` | 2026-11-28T23:41:57.689Z | `artifacts/R3/rerun_r3.stderr` | 0 | `d41d8cd98f00…` | `e3b0c44298fc…` | **MATCH** |
| 85 | rerun_r3.stdout | 182 | `d5119130cbfc…` | 2026-11-28T23:41:59.463Z | `artifacts/R3/rerun_r3.stdout` | 182 | `d5119130cbfc…` | `f321f5e6ecf8…` | **MATCH** |
| 86 | review_package.md | 55481 | `f7acdd342062…` | 2026-11-29T06:51:38.226Z | `artifacts/R1/review_package.md` | 55481 | `f7acdd342062…` | `760c4fe4ded8…` | **MATCH** |
| 87 | savings_sweep.json | 2152 | `bcd51281ea38…` | 2026-11-29T06:42:57.550Z | `artifacts/R5/release_candidate/savings_sweep.json` | 2152 | `bcd51281ea38…` | `c7f1099f243a…` | **MATCH** |
| 88 | scope_authorization.md | 29404 | `bfe2fdc895a4…` | 2026-11-29T01:37:16.422Z | `artifacts/R3/scope_authorization.md` | 29404 | `bfe2fdc895a4…` | `c92e330d8467…` | **MATCH** |
| 89 | scope_quotes_excerpt.txt | 6680 | `2cae91c0895b…` | 2026-11-29T01:37:55.018Z | `artifacts/R4/scope_quotes_excerpt.txt` | 6680 | `2cae91c0895b…` | `fedcc703ee3d…` | **MATCH** |
| 90 | seed_sensitivity.py | 1855 | `4e5623612d02…` | 2026-11-28T23:42:03.027Z | `artifacts/R3/seed_sensitivity.py` | 1855 | `4e5623612d02…` | `0728f67f2239…` | **MATCH** |
| 91 | sensitivity.json | 8728 | `b26498904ae4…` | 2026-11-28T21:46:20.865Z | `artifacts/R2/sensitivity.json` | 8728 | `b26498904ae4…` | `b774a0f844a2…` | **MATCH** |
| 92 | sensitivity.md | 6160 | `8d53bcda696f…` | 2026-11-28T21:46:18.931Z | `artifacts/R2/sensitivity.md` | 6160 | `8d53bcda696f…` | `cfc62c52aa55…` | **MATCH** |
| 93 | stratified_recompute.json | 30134 | `762bdaa4cfa5…` | 2026-11-28T23:42:04.733Z | `artifacts/R3/stratified_recompute.json` | 30134 | `762bdaa4cfa5…` | `e4755c00bbbd…` | **MATCH** |
| 94 | stratified_supplement.json | 3650 | `1e5a61e93402…` | 2026-11-28T23:42:06.175Z | `artifacts/R3/stratified_supplement.json` | 3650 | `1e5a61e93402…` | `8d457efa79c0…` | **MATCH** |
| 95 | template_split.md | 27044 | `b25ac260e2ec…` | 2026-11-28T23:42:08.075Z | `artifacts/R3/template_split.md` | 27044 | `b25ac260e2ec…` | `54b3f75872b3…` | **MATCH** |
| 96 | template_stats.py | 3665 | `21a1cb9cf5b8…` | 2026-11-28T23:42:09.829Z | `artifacts/R3/template_stats.py` | 3665 | `21a1cb9cf5b8…` | `3bd2a5d85496…` | **MATCH** |
| 97 | template_table.json | 4862 | `e0115010d633…` | 2026-11-28T23:42:11.696Z | `artifacts/R3/template_table.json` | 4862 | `e0115010d633…` | `42d60a905c2c…` | **MATCH** |
| 98 | test_live3_adjudicator.py | 5780 | `bb26affef749…` | 2026-11-29T01:37:38.174Z | `relaypatch/tests/test_live3_adjudicator.py` | 5780 | `bb26affef749…` | `4814baffb714…` | **MATCH** |
| 99 | test_recovery.py | 47972 | `4416a787956a…` | 2026-11-29T06:41:42.626Z | `relaypatch/tests/test_recovery.py` | 47972 | `4416a787956a…` | `6a12e98a2e93…` | **MATCH** |
| 100 | test_report.py | 14611 | `281044bc2fb8…` | 2026-11-29T06:43:01.618Z | `relaypatch/tests/test_report.py` | 14611 | `281044bc2fb8…` | `6dec47c80e9c…` | **MATCH** |
| 101 | tests_adjudicator.log | 1128 | `caebe503e436…` | 2026-11-28T23:42:13.552Z | `artifacts/R3/tests_adjudicator.log` | 1128 | `caebe503e436…` | `6add9503f77c…` | **MATCH** |
| 102 | tests_python3.12.log | 14114 | `58f1f6833f31…` | 2026-11-28T23:42:15.229Z | `artifacts/R3/tests_python3.12.log` | 14114 | `58f1f6833f31…` | `d8c2394dc381…` | **MATCH** |
| 103 | tests_python3.log | 14112 | `af58554d2a01…` | 2026-11-28T23:42:16.916Z | `artifacts/R3/tests_python3.log` | 14112 | `af58554d2a01…` | `585623c26ee8…` | **MATCH** |
| 104 | validate_report.py | 14611 | `932b2f5e0e85…` | 2026-11-29T06:43:00.388Z | `artifacts/W13/validate_report.py` | 14611 | `932b2f5e0e85…` | `97a61fcb5fa4…` | **MATCH** |
| 105 | verification.md | 4604 | `e6e0207fa436…` | 2026-11-29T01:37:33.874Z | `artifacts/W11/verification.md` | 4604 | `e6e0207fa436…` | `842e0acb6689…` | **MATCH** |
| 106 | verifiers.py | 53517 | `28597c496664…` | 2026-11-29T06:41:16.370Z | `relaypatch/relaypatch/verification/verifiers.py` | 53517 | `28597c496664…` | `77535d501931…` | **MATCH** |
| 107 | verify_g3.py | 3996 | `467adb7caf29…` | 2026-11-29T01:37:53.082Z | `artifacts/R4/verify_g3.py` | 3996 | `467adb7caf29…` | `7dd679054a8e…` | **MATCH** |
| 108 | verify_rerun.py | 4692 | `3c9ec0b17029…` | 2026-11-28T23:42:18.761Z | `artifacts/R3/verify_rerun.py` | 4692 | `3c9ec0b17029…` | `be03bdb1d357…` | **MATCH** |
| 109 | w11_execution_safety.md | 23958 | `7eaf6c592b29…` | 2026-11-29T06:42:46.844Z | `artifacts/R5/w11_execution_safety.md` | 23958 | `7eaf6c592b29…` | `95f62c111166…` | **MATCH** |
| 110 | w11_sandbox.md | 11996 | `25526bd9b942…` | 2026-11-29T01:37:45.657Z | `artifacts/R4/w11_sandbox.md` | 11996 | `25526bd9b942…` | `68aa79216459…` | **MATCH** |
| 111 | w11_status_update.md | 14118 | `bb0f0af10147…` | 2026-11-29T06:42:48.382Z | `artifacts/R5/w11_status_update.md` | 14118 | `bb0f0af10147…` | `a17870e8a4fc…` | **MATCH** |
| 112 | work_packages.json | 53596 | `7e622bc81ddd…` | 2026-11-28T21:47:25.588Z | `tasks/work_packages.json` | 53596 | `7e622bc81ddd…` | `7616705584b6…` | **MATCH** |
