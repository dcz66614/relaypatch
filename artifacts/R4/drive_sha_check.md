# RelayPatch R4 — Drive SHA 最终核对表（drive_sha_check.md）

- 核对员：第 1/6 号工作员（证据同步员），RelayPatch R4。
- 核对时间：2026-11-29 01:33–01:47 GMT（阶段 2）。全部离线、零模型调用；未重跑 244,980 次调用。
- 方法：磁盘 SHA256/MD5/大小全部从原始文件重算；Drive 一侧取连接器 `files list` 的 `md5Checksum` + `size`（与 `files get` 逐项复核一致）。MD5 与大小同时一致即判定字节一致。阶段 2 开始时对全部待传文件重新算 SHA（未复用阶段 1 审计数字）；上传后逐项核对；最后全量重核一次。
- Drive 归档目录：**RelayPatch-R1-R2-evidence** — https://drive.google.com/drive/folders/1O3wiWVKj9RhyGD19lyElv6quroHVuL0j
- 底表：`artifacts/R4/phase2_inventory.json`（阶段 2 开始时磁盘现状）、`artifacts/R4/phase2_upload_log.jsonl`（阶段 2 逐项操作日志，35 行）、`artifacts/R4/phase2_final_compare3.json`（最终全量核对机器可读底表）、`artifacts/R4/phase2_drive_list_final3.json`（最终 Drive 原始返回）。

## 1. 结论

- 阶段 2 操作：**13 个原位更新 + 20 个新上传 = 33 项，逐项核对全部一致（33/33）**；另 2 项重传（`live2_costs.sqlite3` 检查点合并版、`consistency_sweep.md` 定稿版）亦逐项核对一致。
- 最终全量重核（01:47）：Drive 目录 **95 个文件，95 个 MATCH，0 个 MISMATCH，0 个缺失**。本文件上传后目录为 96 个文件；`r4_evidence_index.md` 上传后为 97 个文件（均已逐项核对，见 `r4_evidence_index.md` 附录与终报）。
- R3 漏传的 6 个旧版文件已全部原位更新为修后版（Drive 文件 ID/链接不变）；11 个缺失文件已全部新上传；R4 改后文件已全部同步。GPT 在 R3 终审中实测的旧证据（`make_live3_results.py` SHA256 `275ef98a…`、verdict PASS）已不存在于 Drive 当前副本中。

## 2. 阶段 2 操作逐项结果

### 2.1 原位更新（`files update`，ID/链接不变）——13 个，全部 MATCH

| 磁盘路径 | Drive 文件名 | Drive 文件 ID | 磁盘 SHA256（阶段 2 重算） | 核对 |
|---|---|---|---|---|
| `artifacts/W12/make_live3_results.py` | `make_live3_results.py` | `1JenbTxsLkz5HwIGjMk0P2EVaVV5LLNdU` | `77f48658d4e42651a8f7e2e6be97cab5d2dac0f5947c06918a0525094e14a180` | MATCH |
| `artifacts/W12/results/live3_run.json` | `live3_run.json` | `1FAw_acBpoVA_4HQoJ1tXr1s6M8z9lTmU` | `2c47f9b3ae4937cac25ff5290c355d86798423ae7009026e10b93ee8bf5409aa` | MATCH |
| `artifacts/W12/results/live3_verdict.json` | `live3_verdict.json` | `1yaCjkFTCSud3RqhijnRWV3pWO_vmZ45-` | `8957569f7138ea55d11d894d120175564c1e6e816a480ca213761d0eaa4ce447` | MATCH |
| `artifacts/W14/capability_matrix.json` | `capability_matrix.json` | `1DxZViBlZsDnY3sYRg6uIzXoQf3D2hj7t` | `69cc3a6e68ad…`（R4 改后版；全值见底表） | MATCH |
| `artifacts/W14/release_decision.md` | `release_decision.md` | `1vkvmRPpJon7zhD3danjIfQMje54dmdN0` | `91f92ebf3046…`（R4 改后版；全值见底表） | MATCH |
| `artifacts/W13/report_validation.json` | `report_validation.json` | `1Jdw9z5DuX_XdFH-j8o4JvTN7MmUmMnre` | `d7514498d7cd9e1eaec274468d8bacd1706298665d94dbab1532b7f36ca7b124` | MATCH |
| `artifacts/W12/live3.md` | `live3.md` | `1EtWl5dz1GWXPWL0J53ZsVuPr6rn5-xqQ` | `ca326291cae2…`（R4 改后版；全值见底表） | MATCH |
| `artifacts/W13/report.json` | `report.json` | `1dIxg_uinR05X46Ui3O9HweiGVWo7Xd3W` | `2bb37a1da7ed…`（重建；与协调员给出的 `2bb37a1d…` 一致） | MATCH |
| `relaypatch/examples/report.html` | `report.html` | `1bmdVyFuXn4p8dZGHHX_QpJeGce5cO_LG` | `10d28317a8a7…`（重建；与协调员给出的 `10d28317…` 一致） | MATCH |
| `artifacts/R1/review_package.md` | `review_package.md` | `1NSXkUo4DWJjwS20kFKCQBkF6CPOk4i2C` | `f72b4a97bfb7…`（R4 改后版；全值见底表） | MATCH |
| `artifacts/R3/attempt_reconciliation.md` | `attempt_reconciliation.md` | `1G7QfYvpbNZb-5x8u2yal14Cup-rt5O0_` | `7877c9b06d00…`（R4 改后版；全值见底表） | MATCH |
| `artifacts/R3/scope_authorization.md` | `scope_authorization.md` | `1GbunR6S9O30TRTmvWNqGX54bHNVWc0Yh` | `c92e330d8467…`（R4 更正版；全值见底表） | MATCH |
| `artifacts/W12/live3_cost_note.md` | `live3_cost_note.md` | `1cNwBZp8Xbwi8SxA9XCn-mtJVTXlcyN_J` | `f2ca4cd45507…`（R4 改后版；全值见底表） | MATCH |

### 2.2 新上传（`+upload`）——20 个，全部 MATCH

| 磁盘路径 | Drive 文件名 | Drive 文件 ID | 磁盘 SHA256（前 12 位，全值见底表） | 核对 |
|---|---|---|---|---|
| `relaypatch/README.md` | `README.md` | `1CjNTlrBWl_TA6iG0Qc0cJttMjAAeE32C` | `f9ccf8c44433…` | MATCH |
| `relaypatch/relaypatch/report.py` | `report.py` | `14iNc7GYPwyrOuqWyEU3gi0sGtosqNNMc` | `ac76d7e916ba…` | MATCH |
| `artifacts/W14/make_capability_matrix.py` | `make_capability_matrix.py` | `1vcX5__SBoe2pkmhgiQ4uLEPsWIaYk2Oa` | `4861809322da…` | MATCH |
| `tasks/progress.json` | `progress.json` | `1CjK5tU6r1RxrHoh7obkVkjbgMvpJtV5w` | `b3251acd7236…` | MATCH |
| `tasks/NEXT_ACTION.md` | `NEXT_ACTION.md` | `1Sj2FiukF5LoxffkK1lVlMFRdOojrtrQQ` | `a90e61d02c50…` | MATCH |
| `artifacts/W11/verification.md` | `verification.md` | `1jWFl-igQt7byZKku8luOle_n6I4DqjOa` | `842e0acb6689…` | MATCH |
| `relaypatch/relaypatch/verification/verifiers.py` | `verifiers.py` | `1RTm8NrRnZFzKwzbDgc7WJjS9IziQP1J6` | `c5e0bed8176a…` | MATCH |
| `relaypatch/tests/test_live3_adjudicator.py` | `test_live3_adjudicator.py` | `14Hp2L9YqPz6sAl5KCnn1BgfnSh52iSFx` | `4814baffb714…` | MATCH |
| `relaypatch/tests/test_recovery.py` | `test_recovery.py` | `1xtg_z_V2p5dQbC-QYGV-DY3pMXoyyvRG` | `7d65df6f1547…` | MATCH |
| `artifacts/R2/gpt_r2_verdict.md` | `gpt_r2_verdict.md` | `1i7NyEARkbUswPQJW87VKVCNDUICALGVz` | `28e15b2aa2a1…` | MATCH |
| `artifacts/R2/gpt_r3_verdict.md` | `gpt_r3_verdict.md` | `1KUga4K-L0WBNXHzZGwjQVHsTscstAT89` | `27dfc0039368…` | MATCH |
| `artifacts/R4/w11_sandbox.md` | `w11_sandbox.md` | `1flsMSEtY_JGsgSHNRiuFaUlrHdnoxAUs` | `68aa79216459…` | MATCH |
| `artifacts/R4/cost_interval.md` | `cost_interval.md` | `10qBik-Zf9gdj3OXt9V_ImrxkHsMZGCwm` | `d7244c49f5c8…` | MATCH |
| `artifacts/R4/cost_recompute.json` | `cost_recompute.json` | `1D_J8d2Yx1HrflnugQGAsAwEb-P1UvaO_` | `55ee002e26eb…` | MATCH |
| `artifacts/R4/cost_recompute2.json` | `cost_recompute2.json` | `1UNFaThvgIWpMtr3o8IY3ttStLO3j-pRz` | `f188179fc635…` | MATCH |
| `artifacts/R4/verify_g3.py` | `verify_g3.py` | `1tZwX9egK1Nf4-EbzYwqFsZBESn8fxj_0` | `7dd679054a8e…` | MATCH |
| `artifacts/R4/scope_quotes_excerpt.txt` | `scope_quotes_excerpt.txt` | `1xg9OIKeBW5VjVvDufouwXWPDTuzEWqOQ` | `fedcc703ee3d…` | MATCH |
| `artifacts/R4/drive_audit_r3.md` | `drive_audit_r3.md` | `1cA_HvYdux1aO1eIBr4_2UUsHlJzsayxo` | `c10226af893b…` | MATCH |
| `artifacts/R4/recompute_cost_interval.py` | `recompute_cost_interval.py` | `1OivsDXWLbUYiVwHG51Ntm04Ou6gMEpbG` | `576099716e12…` | MATCH |
| `artifacts/R4/recompute_cost_interval2.py` | `recompute_cost_interval2.py` | `18xOHiZMfMsWjDJlAn1fgl8LIuy7z4RBe` | `e3c503ae43a1…` | MATCH |

注：正文 §2.1/§2.2 各行的 Drive 文件 ID 与 SHA256 均已与 `phase2_upload_log.jsonl` 逐行对过，与附录全量表一致。

### 2.3 重传——2 个，全部 MATCH

| 文件 | 原因 | Drive 文件 ID（不变） | 磁盘 SHA256（重传时） | 核对 |
|---|---|---|---|---|
| `live2_costs.sqlite3` | WAL 检查点合并（见 §3） | `1rfkpx5BmJ9yVB3a0siWaDh0_k1giHeFF` | `4b98473826cc43043ae1ba56af2f85a9e4483bceebf01f09d6f551814d48c966` | MATCH |
| `consistency_sweep.md` | 定稿编辑后重传 | `1mTm6aWLyOv1lfEqmpDWp63K-44jNCMgS` | `5c2c1bc04f30d911a3f7f4e26c57643d1eadbc6885b88eb5f5b579550965eacf` | MATCH |

### 2.4 未上传的文件（有意排除）

- `relaypatch/build/lib/relaypatch/report.py`：陈旧构建产物（磁盘 MD5 `f0fb7c8e…`，与源码 `a6c8172c…` 不同），协调员明确指示不得上传。
- 完整 transcript 全文（`~/workspace/agents/c993f9ae-…/context_fetch-call_01a20e25ec43741294bacf396a5a309a.txt`，86,021 B）：主 agent 定夺只传摘录，不传全文（见 `consistency_sweep.md` §3）。
- SQLite `-wal`/`-shm` 伴生文件：瞬时文件，不属于证据；两库 WAL 在上传时均为 0 B。

## 3. 阶段 2 发现并修复的唯一不一致：`live2_costs.sqlite3` WAL 检查点

阶段 2 全量重核初版（01:41）发现唯一 MISMATCH：`live2_costs.sqlite3` 磁盘已变为 121,647,104 B，而 Drive 副本仍为初传时的 121,614,336 B。取证：下载 Drive 副本只读打开比对——Drive 副本 `costs` 表 272,588 行（29,691 页），当前磁盘 272,657 行（29,699 页），相差 69 行；WAL 文件由 4,140,632 B 变为 0 B。结论：2026-11-29 01:14 有进程以读写方式打开该库，SQLite 把 WAL 中未合并的 69 行检查点合并进主文件（+8 页）。初传时只传了主文件、未传 WAL，故 Drive 副本是缺 69 行的检查点前快照；R2 总清单记录的 SHA256 `c39512d4…` 指检查点前主文件，本身无误。修复：已将检查点合并后的当前磁盘文件原位更新到同一 Drive 文件 ID（01:45:37Z），Drive MD5 与磁盘一致；WAL 现为 0 B，主文件即为完整账本。`live3_costs.sqlite3` 无此问题（其 WAL 自 11 月 28 日 19:15 起即为 0 B，主文件自 19:09 未变）。教训：上传 WAL 模式 SQLite 文件前须确认 WAL 已合并（为 0 B）或连同 WAL 一起取证。

## 4. “零命中”与 G3/B1′ 核对（阶段 2 验收）

- “零命中”：磁盘改后版 grep 已确认——`live3.md:131,211`、`review_package.md:56,155,160`、`scope_authorization.md`（文件头 R4 更正 + 删除线作废旧说法）、`tasks/NEXT_ACTION.md:11,23` 均已更正为“两句原话已找到、可引用”；剩余“零命中”字样全部处于明确的更正/作废语境。`scope_authorization.md` 第 154 行“03/04 零命中”（冻结文档检索）完整保留，未误删。改后版四个文件已在阶段 2 同步到 Drive 并核对一致。详见 `consistency_sweep.md` §2。
- G3/B1′：`live3.md:184`（G3 85 笔、上界 $2.0824064）、`:186`（条件情景上界 $15.6306289、严格结构上界 $23.7799474）、`:182`（$0.0226454 = $0.0196632 + $0.0029822）均已就位；`report.json`/`report.html` 重建 SHA 与协调员给出的 `2bb37a1d…`/`10d28317…` 一致，已同步。详见 `consistency_sweep.md` §1.5。

## 5. 说明

1. 本文件正文 §2.1/§2.2 中以 `…` 缩写的 SHA256 全值，见 `phase2_final_compare3.json` 与附录全量表；Drive 文件 ID 以 `phase2_upload_log.jsonl` 与附录表为准（正文表格由日志逐项转录，已与日志逐行对过）。
2. 本文件上传后目录为 96 个文件；`r4_evidence_index.md` 上传后为 97 个文件。附录全量表为上传本文件前的 95 文件快照（95/95 MATCH）；本文件自身的上传核对（ID、MD5）记录在 `phase2_upload_log.jsonl` 与 `r4_evidence_index.md` 附录中。

## 附录：Drive 全量核对表（最终快照，95 个文件，95/95 MATCH）

> 快照时间 2026-11-29 01:47 GMT（`consistency_sweep.md` 重传后）。本文件与 `r4_evidence_index.md` 尚未计入本表（其上传核对见 §5 第 3 条与 `r4_evidence_index.md`）。

| # | Drive 文件名 | Drive 大小 | Drive MD5 | Drive 修改时间 (UTC) | 磁盘路径 | 磁盘大小 | 磁盘 MD5 | 磁盘 SHA256 | 结论 |
|---:|---|---|---|---|---|---|---|---|---|
| 1 | 02_EXECUTION_PLAN.md | 26751 | `b999d7f59b5a…` | 2026-11-28T21:47:14.722Z | `02_EXECUTION_PLAN.md` | 26751 | `b999d7f59b5a…` | `eb4439f0c0b6…` | **MATCH** |
| 2 | 03_TECHNICAL_SPEC.md | 16747 | `99aa72418413…` | 2026-11-28T21:47:16.322Z | `03_TECHNICAL_SPEC.md` | 16747 | `99aa72418413…` | `64b2766eba76…` | **MATCH** |
| 3 | 04_EVALUATION_PROTOCOL.md | 12851 | `f799c5e51cd2…` | 2026-11-28T21:47:18.110Z | `04_EVALUATION_PROTOCOL.md` | 12851 | `f799c5e51cd2…` | `347cd46d0ae5…` | **MATCH** |
| 4 | 07_NATIVE_RESEARCH_PLAN.md | 20423 | `cfb5b4634275…` | 2026-11-28T21:47:19.813Z | `07_NATIVE_RESEARCH_PLAN.md` | 20423 | `cfb5b4634275…` | `31f3c2f2b9a0…` | **MATCH** |
| 5 | MANIFEST.sha256 | 9604 | `a8a9ab2f1478…` | 2026-11-28T21:47:23.591Z | `MANIFEST.sha256` | 9604 | `a8a9ab2f1478…` | `d03676156393…` | **MATCH** |
| 6 | NEXT_ACTION.md | 37443 | `d68152a113a4…` | 2026-11-29T01:37:31.897Z | `tasks/NEXT_ACTION.md` | 37443 | `d68152a113a4…` | `a90e61d02c50…` | **MATCH** |
| 7 | README.md | 10399 | `103f6c885c9b…` | 2026-11-29T01:37:23.130Z | `relaypatch/README.md` | 10399 | `103f6c885c9b…` | `f9ccf8c44433…` | **MATCH** |
| 8 | adjudicator_fix.md | 10589 | `0aade3097c38…` | 2026-11-28T23:41:29.201Z | `artifacts/R3/adjudicator_fix.md` | 10589 | `0aade3097c38…` | `0087e17cb6d8…` | **MATCH** |
| 9 | attempt_ledger.csv | 311074 | `46ca9133b563…` | 2026-11-28T23:41:31.171Z | `artifacts/R3/attempt_ledger.csv` | 311074 | `46ca9133b563…` | `31da4916e58a…` | **MATCH** |
| 10 | attempt_reconciliation.md | 28901 | `784b508818c7…` | 2026-11-29T01:37:11.929Z | `artifacts/R3/attempt_reconciliation.md` | 28901 | `784b508818c7…` | `7877c9b06d00…` | **MATCH** |
| 11 | attempt_reconciliation_summary.json | 4147 | `1ee79a239114…` | 2026-11-28T23:41:35.209Z | `artifacts/R3/attempt_reconciliation_summary.json` | 4147 | `1ee79a239114…` | `0ed852b10e18…` | **MATCH** |
| 12 | build_attempt_ledger.py | 18341 | `5fabbc608bcc…` | 2026-11-28T23:41:37.158Z | `artifacts/R3/build_attempt_ledger.py` | 18341 | `5fabbc608bcc…` | `c4f423a5ff4b…` | **MATCH** |
| 13 | capability_matrix.json | 6332 | `da80d0a2b60f…` | 2026-11-29T01:36:43.847Z | `artifacts/W14/capability_matrix.json` | 6332 | `da80d0a2b60f…` | `69cc3a6e68ad…` | **MATCH** |
| 14 | cluster_bootstrap.json | 7732 | `3c203f458fe0…` | 2026-11-28T23:41:38.715Z | `artifacts/R3/cluster_bootstrap.json` | 7732 | `3c203f458fe0…` | `2336f8d91f0f…` | **MATCH** |
| 15 | cluster_bootstrap.py | 8455 | `4a48311df12b…` | 2026-11-28T23:41:40.218Z | `artifacts/R3/cluster_bootstrap.py` | 8455 | `4a48311df12b…` | `9aa579fe65e5…` | **MATCH** |
| 16 | consistency_sweep.md | 18898 | `d2c9171c4dab…` | 2026-11-29T01:47:14.446Z | `artifacts/R4/consistency_sweep.md` | 18898 | `d2c9171c4dab…` | `5c2c1bc04f30…` | **MATCH** |
| 17 | cost_interval.md | 45650 | `711e73056f50…` | 2026-11-29T01:37:47.462Z | `artifacts/R4/cost_interval.md` | 45650 | `711e73056f50…` | `d7244c49f5c8…` | **MATCH** |
| 18 | cost_recompute.json | 11007 | `0928089bcee9…` | 2026-11-29T01:37:49.494Z | `artifacts/R4/cost_recompute.json` | 11007 | `0928089bcee9…` | `55ee002e26eb…` | **MATCH** |
| 19 | cost_recompute2.json | 4544 | `9ec203aef97d…` | 2026-11-29T01:37:51.273Z | `artifacts/R4/cost_recompute2.json` | 4544 | `9ec203aef97d…` | `f188179fc635…` | **MATCH** |
| 20 | drive_audit_r3.md | 34745 | `da3b9e4ea6a9…` | 2026-11-29T01:37:57.032Z | `artifacts/R4/drive_audit_r3.md` | 34745 | `da3b9e4ea6a9…` | `c10226af893b…` | **MATCH** |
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
| 31 | isolation_fix.md | 15534 | `8e2beef9c330…` | 2026-11-28T23:50:54.464Z | `artifacts/R3/isolation_fix.md` | 15534 | `8e2beef9c330…` | `715365e85d9f…` | **MATCH** |
| 32 | ledger_join_check.py | 2974 | `8cf0f564fe6e…` | 2026-11-28T21:47:30.948Z | `artifacts/W12/ledger_join_check.py` | 2974 | `8cf0f564fe6e…` | `c94da57d8a75…` | **MATCH** |
| 33 | live2_cost_note.md | 9399 | `c4ea70d5ff76…` | 2026-11-28T21:47:34.646Z | `artifacts/W12/live2_cost_note.md` | 9399 | `c4ea70d5ff76…` | `60d30530d686…` | **MATCH** |
| 34 | live2_costs.sqlite3 | 121647104 | `684122ac3a74…` | 2026-11-29T01:45:37.608Z | `artifacts/W12/live2_costs.sqlite3` | 121647104 | `684122ac3a74…` | `4b98473826cc…` | **MATCH** |
| 35 | live2_preregistration.json | 8274 | `6e852dbf6884…` | 2026-11-28T21:47:03.002Z | `artifacts/W12/live2_preregistration.json` | 8274 | `6e852dbf6884…` | `7cf4326cb4a8…` | **MATCH** |
| 36 | live2_run.json | 15823120 | `6aa0936e79f8…` | 2026-11-28T21:46:55.986Z | `artifacts/W12/results/live2_run.json` | 15823120 | `6aa0936e79f8…` | `38837b3be33f…` | **MATCH** |
| 37 | live2_runs.jsonl | 218968874 | `cfb4b792ef61…` | 2026-11-29T00:39:47.665Z | `artifacts/W12/results/live2_runs.jsonl` | 218968874 | `cfb4b792ef61…` | `924d6fa91a00…` | **MATCH** |
| 38 | live2_tasks.json | 6177232 | `f0ac377482ad…` | 2026-11-28T21:47:01.016Z | `artifacts/W12/live2_tasks.json` | 6177232 | `f0ac377482ad…` | `01a2b15ec51c…` | **MATCH** |
| 39 | live2_verdict.json | 2199 | `f5bf47042db6…` | 2026-11-28T21:46:47.620Z | `artifacts/W12/results/live2_verdict.json` | 2199 | `f5bf47042db6…` | `c95b688a543e…` | **MATCH** |
| 40 | live3.md | 31147 | `7e91d0ef142a…` | 2026-11-29T01:36:55.925Z | `artifacts/W12/live3.md` | 31147 | `7e91d0ef142a…` | `ca326291cae2…` | **MATCH** |
| 41 | live3.md.pre-r3.bak | 6871 | `9602c39f25e2…` | 2026-11-28T23:41:41.992Z | `artifacts/R3/live3.md.pre-r3.bak` | 6871 | `9602c39f25e2…` | `3c342ddbc8c4…` | **MATCH** |
| 42 | live3_cost_note.md | 17553 | `660008b98708…` | 2026-11-29T01:37:20.885Z | `artifacts/W12/live3_cost_note.md` | 17553 | `660008b98708…` | `f2ca4cd45507…` | **MATCH** |
| 43 | live3_costs.sqlite3 | 206761984 | `ac6f4db9f22c…` | 2026-11-29T00:51:26.814Z | `artifacts/W12/live3_costs.sqlite3` | 206761984 | `ac6f4db9f22c…` | `a0708d046a98…` | **MATCH** |
| 44 | live3_preregistration.json | 13823 | `3e1c9a6e8d99…` | 2026-11-28T21:47:04.858Z | `artifacts/W12/live3_preregistration.json` | 13823 | `3e1c9a6e8d99…` | `24821d821c0b…` | **MATCH** |
| 45 | live3_run.json | 5743812 | `7e1726a1846b…` | 2026-11-29T01:36:35.251Z | `artifacts/W12/results/live3_run.json` | 5743812 | `7e1726a1846b…` | `2c47f9b3ae49…` | **MATCH** |
| 46 | live3_run.json.pre-r3.bak | 5743514 | `12ba40d8dc8f…` | 2026-11-28T23:41:45.161Z | `artifacts/R3/live3_run.json.pre-r3.bak` | 5743514 | `12ba40d8dc8f…` | `60e8716f515b…` | **MATCH** |
| 47 | live3_runs.jsonl | 636399015 | `d6e7c74bcceb…` | 2026-11-29T00:42:09.596Z | `artifacts/W12/results/live3_runs.jsonl` | 636399015 | `d6e7c74bcceb…` | `3da20852700f…` | **MATCH** |
| 48 | live3_verdict.json | 3694 | `8d06f0fa2103…` | 2026-11-29T01:36:39.842Z | `artifacts/W12/results/live3_verdict.json` | 3694 | `8d06f0fa2103…` | `8957569f7138…` | **MATCH** |
| 49 | live3_verdict.json.pre-r3.bak | 3278 | `3187e8cbda5e…` | 2026-11-28T23:41:46.910Z | `artifacts/R3/live3_verdict.json.pre-r3.bak` | 3278 | `3187e8cbda5e…` | `b89257fa90a1…` | **MATCH** |
| 50 | make_capability_matrix.py | 6312 | `3a05b091561a…` | 2026-11-29T01:37:27.510Z | `artifacts/W14/make_capability_matrix.py` | 6312 | `3a05b091561a…` | `4861809322da…` | **MATCH** |
| 51 | make_live2_results.py | 44898 | `492c59fb80f1…` | 2026-11-28T21:47:29.240Z | `artifacts/W12/make_live2_results.py` | 44898 | `492c59fb80f1…` | `550e9bda5bab…` | **MATCH** |
| 52 | make_live3_results.py | 66967 | `b7b22a594f06…` | 2026-11-29T01:36:28.666Z | `artifacts/W12/make_live3_results.py` | 66967 | `b7b22a594f06…` | `77f48658d4e4…` | **MATCH** |
| 53 | make_live3_results.py.pre-r3.bak | 63512 | `665d780d2b3c…` | 2026-11-28T23:41:49.257Z | `artifacts/R3/make_live3_results.py.pre-r3.bak` | 63512 | `665d780d2b3c…` | `275ef98a04d2…` | **MATCH** |
| 54 | p2_corrections.md | 6933 | `27d3243aa0d2…` | 2026-11-28T21:54:17.081Z | `artifacts/R2/p2_corrections.md` | 6933 | `27d3243aa0d2…` | `238d92388167…` | **MATCH** |
| 55 | p2_recheck.json | 6306 | `ce12f981d297…` | 2026-11-28T21:46:22.772Z | `artifacts/R2/p2_recheck.json` | 6306 | `ce12f981d297…` | `befb294c9c7c…` | **MATCH** |
| 56 | progress.json | 37175 | `5c499d28c044…` | 2026-11-29T01:37:29.723Z | `tasks/progress.json` | 37175 | `5c499d28c044…` | `b3251acd7236…` | **MATCH** |
| 57 | r2_evidence_index.md | 16501 | `34737df5dbe8…` | 2026-11-28T21:54:20.477Z | `artifacts/R2/r2_evidence_index.md` | 16501 | `34737df5dbe8…` | `09eeee07fb5b…` | **MATCH** |
| 58 | r3_evidence_index.md | 16922 | `29ba7ff76876…` | 2026-11-28T23:54:26.617Z | `artifacts/R3/r3_evidence_index.md` | 16922 | `29ba7ff76876…` | `d858819912f9…` | **MATCH** |
| 59 | r3_send_draft.md | 7720 | `e1dbc6ca072b…` | 2026-11-28T23:45:50.512Z | `artifacts/R3/r3_send_draft.md` | 7720 | `e1dbc6ca072b…` | `cec2cdb54129…` | **MATCH** |
| 60 | recompute_cost_interval.py | 19932 | `ffcc13ca9cb5…` | 2026-11-29T01:37:58.894Z | `artifacts/R4/recompute_cost_interval.py` | 19932 | `ffcc13ca9cb5…` | `576099716e12…` | **MATCH** |
| 61 | recompute_cost_interval2.py | 9719 | `073d7b4a6435…` | 2026-11-29T01:38:01.047Z | `artifacts/R4/recompute_cost_interval2.py` | 9719 | `073d7b4a6435…` | `e3c503ae43a1…` | **MATCH** |
| 62 | recompute_stratified.py | 20892 | `06baa0f39565…` | 2026-11-28T23:41:51.397Z | `artifacts/R3/recompute_stratified.py` | 20892 | `06baa0f39565…` | `1a8d52b210e5…` | **MATCH** |
| 63 | recompute_supplement.py | 6336 | `3c3660ee5d44…` | 2026-11-28T23:41:53.547Z | `artifacts/R3/recompute_supplement.py` | 6336 | `3c3660ee5d44…` | `c1dc20516d18…` | **MATCH** |
| 64 | reconciliation_check.py | 3168 | `9dd251a860ca…` | 2026-11-28T21:50:49.300Z | `artifacts/W12/reconciliation_check.py` | 3168 | `9dd251a860ca…` | `21f1ec229cbb…` | **MATCH** |
| 65 | relaypatch-r1-source.zip | 8918219 | `eb1679fcc1c7…` | 2026-11-28T21:47:38.249Z | `/home/hatch/workspace/relaypatch-r1-review/relaypatch-r1-source.zip` | 8918219 | `eb1679fcc1c7…` | `04aacb10364b…` | **MATCH** |
| 66 | release_decision.md | 12472 | `33b5a1fc7c9c…` | 2026-11-29T01:36:47.678Z | `artifacts/W14/release_decision.md` | 12472 | `33b5a1fc7c9c…` | `91f92ebf3046…` | **MATCH** |
| 67 | report.html | 27853 | `f5f56d416ed7…` | 2026-11-29T01:37:04.039Z | `relaypatch/examples/report.html` | 27853 | `f5f56d416ed7…` | `10d28317a8a7…` | **MATCH** |
| 68 | report.json | 34897 | `afb9706f53b2…` | 2026-11-29T01:37:00.195Z | `artifacts/W13/report.json` | 34897 | `afb9706f53b2…` | `2bb37a1da7ed…` | **MATCH** |
| 69 | report.py | 50942 | `a6c8172c4c04…` | 2026-11-29T01:37:25.321Z | `relaypatch/relaypatch/report.py` | 50942 | `a6c8172c4c04…` | `ac76d7e916ba…` | **MATCH** |
| 70 | report_validation.json | 1953 | `4008de6dabd8…` | 2026-11-29T01:36:51.760Z | `artifacts/W13/report_validation.json` | 1953 | `4008de6dabd8…` | `d7514498d7cd…` | **MATCH** |
| 71 | required_material.md | 36388 | `1ccf9dbdb6d3…` | 2026-11-28T23:41:55.578Z | `artifacts/R3/required_material.md` | 36388 | `1ccf9dbdb6d3…` | `88522fd8a628…` | **MATCH** |
| 72 | rerun_r3.stderr | 0 | `d41d8cd98f00…` | 2026-11-28T23:41:57.689Z | `artifacts/R3/rerun_r3.stderr` | 0 | `d41d8cd98f00…` | `e3b0c44298fc…` | **MATCH** |
| 73 | rerun_r3.stdout | 182 | `d5119130cbfc…` | 2026-11-28T23:41:59.463Z | `artifacts/R3/rerun_r3.stdout` | 182 | `d5119130cbfc…` | `f321f5e6ecf8…` | **MATCH** |
| 74 | review_package.md | 49678 | `6aba5ae609e1…` | 2026-11-29T01:37:07.812Z | `artifacts/R1/review_package.md` | 49678 | `6aba5ae609e1…` | `f72b4a97bfb7…` | **MATCH** |
| 75 | scope_authorization.md | 29404 | `bfe2fdc895a4…` | 2026-11-29T01:37:16.422Z | `artifacts/R3/scope_authorization.md` | 29404 | `bfe2fdc895a4…` | `c92e330d8467…` | **MATCH** |
| 76 | scope_quotes_excerpt.txt | 6680 | `2cae91c0895b…` | 2026-11-29T01:37:55.018Z | `artifacts/R4/scope_quotes_excerpt.txt` | 6680 | `2cae91c0895b…` | `fedcc703ee3d…` | **MATCH** |
| 77 | seed_sensitivity.py | 1855 | `4e5623612d02…` | 2026-11-28T23:42:03.027Z | `artifacts/R3/seed_sensitivity.py` | 1855 | `4e5623612d02…` | `0728f67f2239…` | **MATCH** |
| 78 | sensitivity.json | 8728 | `b26498904ae4…` | 2026-11-28T21:46:20.865Z | `artifacts/R2/sensitivity.json` | 8728 | `b26498904ae4…` | `b774a0f844a2…` | **MATCH** |
| 79 | sensitivity.md | 6160 | `8d53bcda696f…` | 2026-11-28T21:46:18.931Z | `artifacts/R2/sensitivity.md` | 6160 | `8d53bcda696f…` | `cfc62c52aa55…` | **MATCH** |
| 80 | stratified_recompute.json | 30134 | `762bdaa4cfa5…` | 2026-11-28T23:42:04.733Z | `artifacts/R3/stratified_recompute.json` | 30134 | `762bdaa4cfa5…` | `e4755c00bbbd…` | **MATCH** |
| 81 | stratified_supplement.json | 3650 | `1e5a61e93402…` | 2026-11-28T23:42:06.175Z | `artifacts/R3/stratified_supplement.json` | 3650 | `1e5a61e93402…` | `8d457efa79c0…` | **MATCH** |
| 82 | template_split.md | 27044 | `b25ac260e2ec…` | 2026-11-28T23:42:08.075Z | `artifacts/R3/template_split.md` | 27044 | `b25ac260e2ec…` | `54b3f75872b3…` | **MATCH** |
| 83 | template_stats.py | 3665 | `21a1cb9cf5b8…` | 2026-11-28T23:42:09.829Z | `artifacts/R3/template_stats.py` | 3665 | `21a1cb9cf5b8…` | `3bd2a5d85496…` | **MATCH** |
| 84 | template_table.json | 4862 | `e0115010d633…` | 2026-11-28T23:42:11.696Z | `artifacts/R3/template_table.json` | 4862 | `e0115010d633…` | `42d60a905c2c…` | **MATCH** |
| 85 | test_live3_adjudicator.py | 5780 | `bb26affef749…` | 2026-11-29T01:37:38.174Z | `relaypatch/tests/test_live3_adjudicator.py` | 5780 | `bb26affef749…` | `4814baffb714…` | **MATCH** |
| 86 | test_recovery.py | 35624 | `2e1e325723fb…` | 2026-11-29T01:37:40.302Z | `relaypatch/tests/test_recovery.py` | 35624 | `2e1e325723fb…` | `7d65df6f1547…` | **MATCH** |
| 87 | tests_adjudicator.log | 1128 | `caebe503e436…` | 2026-11-28T23:42:13.552Z | `artifacts/R3/tests_adjudicator.log` | 1128 | `caebe503e436…` | `6add9503f77c…` | **MATCH** |
| 88 | tests_python3.12.log | 14114 | `58f1f6833f31…` | 2026-11-28T23:42:15.229Z | `artifacts/R3/tests_python3.12.log` | 14114 | `58f1f6833f31…` | `d8c2394dc381…` | **MATCH** |
| 89 | tests_python3.log | 14112 | `af58554d2a01…` | 2026-11-28T23:42:16.916Z | `artifacts/R3/tests_python3.log` | 14112 | `af58554d2a01…` | `585623c26ee8…` | **MATCH** |
| 90 | verification.md | 4604 | `e6e0207fa436…` | 2026-11-29T01:37:33.874Z | `artifacts/W11/verification.md` | 4604 | `e6e0207fa436…` | `842e0acb6689…` | **MATCH** |
| 91 | verifiers.py | 33632 | `59d74e4aa04b…` | 2026-11-29T01:37:35.865Z | `relaypatch/relaypatch/verification/verifiers.py` | 33632 | `59d74e4aa04b…` | `c5e0bed8176a…` | **MATCH** |
| 92 | verify_g3.py | 3996 | `467adb7caf29…` | 2026-11-29T01:37:53.082Z | `artifacts/R4/verify_g3.py` | 3996 | `467adb7caf29…` | `7dd679054a8e…` | **MATCH** |
| 93 | verify_rerun.py | 4692 | `3c9ec0b17029…` | 2026-11-28T23:42:18.761Z | `artifacts/R3/verify_rerun.py` | 4692 | `3c9ec0b17029…` | `be03bdb1d357…` | **MATCH** |
| 94 | w11_sandbox.md | 11996 | `25526bd9b942…` | 2026-11-29T01:37:45.657Z | `artifacts/R4/w11_sandbox.md` | 11996 | `25526bd9b942…` | `68aa79216459…` | **MATCH** |
| 95 | work_packages.json | 53596 | `7e622bc81ddd…` | 2026-11-28T21:47:25.588Z | `tasks/work_packages.json` | 53596 | `7e622bc81ddd…` | `7616705584b6…` | **MATCH** |
