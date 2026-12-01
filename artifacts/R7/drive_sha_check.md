# RelayPatch R7 — Drive SHA 最终核对表（drive_sha_check.md）

- 核对员：Worker E（同步 + R7 发送稿），RelayPatch R7。
- 核对时间：2026-11-29 11:1x–11:2x GMT。全部离线、零模型调用；未重跑 244,980 次调用。
- 方法：磁盘 SHA256/MD5/大小全部从原始文件重算（基线为 `artifacts/R6/r6_final_compare.json` 的 126 行 + 本轮新文件按当前磁盘重算）；Drive 一侧取连接器 `files list` 的 `md5Checksum` + `size`（与 `files get` 逐项复核一致）。MD5 与大小同时一致即判定字节一致。上传后逐项核对；最后全量重核一次。
- Drive 归档目录：**RelayPatch-R1-R2-evidence** — https://drive.google.com/drive/folders/1O3wiWVKj9RhyGD19lyElv6quroHVuL0j
- 底表：`artifacts/R7/r7_final_compare.json`（最终全量核对机器可读底表，138 文件）、`artifacts/R7/r7_drive_list_final.json`（最终 Drive 原始返回，备查，未上传）、`artifacts/R7/r7_upload_log.json`（22 项上传逐项核对记录，备查，未上传）。

## 1. 结论

- 本轮操作：**10 个原位更新（§2.1）+ 总清单原位更新 1 个（`r5_evidence_index.md`，见 §2.1 注）+ 12 个新上传 = 23 项，逐项核对全部一致（23/23）**。
- 最终全量重核：Drive 目录 **138 个文件，138 个 MATCH，0 个 MISMATCH，0 个缺失，0 个多余文件**。本文件上传前快照为 137 文件（137/137 MATCH，见附录）；本文件上传后为 138 个文件（本文件自身的上传核对记录在 `artifacts/R5/r5_evidence_index.md` §8 附录与 `r7_final_compare.json` 中）。
- 新 wheel（`artifacts/R7/release_candidate/relaypatch-0.0.1-py3-none-any.whl`，127,932 B）上传后核对 SHA256 `2887c2531709b750370e068ee303e520922e23ba66a28683f515e2e721dad209`，与磁盘一致。
- R6 的 126 文件中未改动的 116 个文件本轮未重传，逐项核对仍为 MATCH（含 4 个约 1.18 GB 原始文件：`live2_runs.jsonl`、`live3_runs.jsonl`、`live2_costs.sqlite3`、`live3_costs.sqlite3`）。
- 冻结未动（磁盘重算确认）：`artifacts/W12/results/live3_run.json` SHA256 `2c47f9b3ae4937cac25ff5290c355d86798423ae7009026e10b93ee8bf5409aa`；`artifacts/W12/make_live3_results.py` SHA256 `77f48658d4e42651a8f7e2e6be97cab5d2dac0f5947c06918a0525094e14a180`；根 `MANIFEST.sha256` SHA256 `d03676156393ae2829108402209f328672046ca079a685bd9b3da087c6a58645`。旧 wheel 未动：W14 两份 `a0c54013…`（103,662 B）、R5 一份 `6e1f579a…`（124,292 B，现 SUPERSEDED）、R6 一份 `f6cb106a…`（125,927 B，现 SUPERSEDED）。

## 2. 本轮操作逐项结果

### 2.1 原位更新（`files update`，ID/链接不变）——10 个，全部 MATCH

| 磁盘路径 | Drive 文件名 | Drive 文件 ID | 磁盘 SHA256 | 核对 |
|---|---|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | `verifiers.py` | `1RTm8NrRnZFzKwzbDgc7WJjS9IziQP1J6` | `4643abb10994a25a7fe1b3b5b09ca6942ba274d270fd0ec6db41b8d21eb585b2` | MATCH |
| `relaypatch/tests/test_recovery.py` | `test_recovery.py` | `1xtg_z_V2p5dQbC-QYGV-DY3pMXoyyvRG` | `002b6e3600ece20c41ce167dbf6e6b081e4195b69196702171ded5eadd052097` | MATCH |
| `relaypatch/tests/test_report.py` | `test_report.py` | `15dxMy-CaRvEQjnnTlOjV0BiXjsQzw35c` | `9477bbf97e155f041ce4347bb4f5e83a13c4564fedbfe4d043e053e01dfc8bdd` | MATCH |
| `artifacts/W13/validate_report.py` | `validate_report.py` | `1TjXLczxQw15AGWDffNZkoNTIQ30cdxWL` | `e18740615e7250bede0ed950ac812f4b9a5f568ca0922588d74e2ae662c97186` | MATCH |
| `artifacts/W14/release_decision.md` | `release_decision.md` | `1vkvmRPpJon7zhD3danjIfQMje54dmdN0` | `7fdb8af7be6c1becaab4f433d17d38051eb90e0242edb18fd1c2c5fb0ee7e261` | MATCH |
| `relaypatch/validation/package-check.json` | `package-check.json` | `1ajFpHUfj87E1RfeKrpx0mYODpY5P_Z_S` | `036fb773d939ed9e70fe1d86f1f01038790a76985f8bdd31e1d4062b1f0c9bdb` | MATCH |
| `artifacts/W13/report_validation.json` | `report_validation.json` | `1Jdw9z5DuX_XdFH-j8o4JvTN7MmUmMnre` | `4364dcc935c5ffc77175f4f0100d9d7489d129ecc0fed6cf2113085499fe8364` | MATCH |
| `tasks/progress.json` | `progress.json` | `1CjK5tU6r1RxrHoh7obkVkjbgMvpJtV5w` | `3334f3d9297b9724ec117183854746d617193ccc14e76f1dee6568b683c1c34e` | MATCH |
| `tasks/NEXT_ACTION.md` | `NEXT_ACTION.md` | `1Sj2FiukF5LoxffkK1lVlMFRdOojrtrQQ` | `bfad4da5bda4d55b55128449e287d4bafe097f2d2f2733afed5a28baa18833cf` | MATCH |
| `artifacts/R1/review_package.md` | `review_package.md` | `1NSXkUo4DWJjwS20kFKCQBkF6CPOk4i2C` | `28ceb170b718fbae7bde908f76624d56df86c39bd8d4b791c4ba31c52149df8c` | MATCH |

注：`artifacts/R5/r5_evidence_index.md`（§8 新增后的版本）亦已原位更新到同一 Drive 文件 ID `1aEg9-jI1Vtel5-SZ_pDKcKtkPGmcqWq7` 并核对一致（Drive MD5 见 §8 与 `r7_final_compare.json`）。上传本文件后，`r5_evidence_index.md` §8 的 `drive_sha_check.md` 行补链，该文件再原位重传一次（补链后重传版，Drive MD5 已核对，见 `r5_evidence_index.md` §8 与 `r7_final_compare.json`）；本文件正文不因总清单的补链重传而改变。

### 2.2 新上传（`+upload`）——12 个（含本文件），全部 MATCH

| 磁盘路径 | Drive 文件名 | Drive 文件 ID | 磁盘 SHA256 | 核对 |
|---|---|---|---|---|
| `artifacts/R2/gpt_r6_verdict.md` | `gpt_r6_verdict.md` | `16dwTKQbalAvvWgFLk7Im0t9ADCqg22DM` | `e65f1e636f819ec7bd53c3f4a7bde613f1456a5420d9c0bbe304424df23e6da7` | MATCH |
| `artifacts/R7/p1_r6_01_fix.md` | `p1_r6_01_fix.md` | `19YmoESNw1WHWd4xcF6tk7pXSe1sOPaya` | `63d3ea02922dc0acf16ba3c56eb47984127b34f842492bf6c401ab01054b4eb9` | MATCH |
| `artifacts/R7/p2_r6_02_fix.md` | `p2_r6_02_fix.md` | `1Pnf4EOxrj_WDdfhZ49hgfGrW4iodnker` | `6838211e375bb0952eee7756da3bf2041d4a71a2a1e0fb952fc5b06bc2120006` | MATCH |
| `artifacts/R7/verifiers_wording_patch.md` | `verifiers_wording_patch.md` | `1Y0VBh_8ET2KO62o4qgiXpz9dq4cjGECg` | `f5281afd916b8b27b1e56a66941917f2cf26dc62f293bd1a084c1e6370b107db` | MATCH |
| `artifacts/R7/release_acceptance.md` | `release_acceptance.md` | `153iCEPJaJKpwrF9b7SJ65O61frZepYEy` | `447cbaaec28867ceafadae5a321d21d9c54ca527c2342f3d28ed2f426e7cf8ec` | MATCH |
| `artifacts/R7/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `relaypatch-0.0.1-py3-none-any.whl` | `1JnDLcU33TGhSCGorzTFBJEKvjVeyBbPU` | `2887c2531709b750370e068ee303e520922e23ba66a28683f515e2e721dad209` | MATCH |
| `artifacts/R7/release_candidate/install_matrix.json` | `install_matrix.json` | `12hDgFP4WN-BYy6yVUJ6w-ksSaKue1Rte` | `862d54cf647450bff330ee5fffdfee9d5f61e828065ceae03f10bf8956cbe50b` | MATCH |
| `artifacts/R7/release_candidate/negative_cases.json` | `negative_cases.json` | `1eUXKNlGUxWwFWLSZLK10l3scDd5aZYCt` | `e16172717a9e8d39687ff44e7860776409329e614df8cd38320cbe1af5da2fa1` | MATCH |
| `artifacts/R7/release_candidate/config_check.json` | `config_check.json` | `1o3A13NwcyGI1t5U7T4192jxzDFY7S_kq` | `3ed9fe4cc1e380c6c165ef46a2ada083e3512343d81df75b96d8c4002cc916d3` | MATCH |
| `artifacts/R7/release_candidate/savings_sweep.json` | `savings_sweep.json` | `1FkDtcnnOdTA9DNoFFkjpmP9Tf1fbJKag` | `5a000668d8b2d8abfe240d4c428fc095c432329622888cc88ccdbdcf236fb143` | MATCH |
| `artifacts/R7/release_candidate/manifest.json` | `manifest.json` | `1ix5B1ygC9BG_Qgd2B8VTqIiGtV3m8pJp` | `fcb479c1e2224a3bc00fb6db9ed3a436a9dcbc39309d6cd5b8d0a704773b81ca` | MATCH |

本文件（`artifacts/R7/drive_sha_check.md`）为第 12 个新上传；其 Drive ID 与 MD5 核对记录在 `artifacts/R5/r5_evidence_index.md` §8（补链后重传版）与 `artifacts/R7/r7_final_compare.json` 中。

### 2.3 已在 Drive、无需重传（本轮核对一致）——1 个

| 磁盘路径 | Drive 文件名 | Drive 文件 ID | 磁盘 SHA256 | 核对 |
|---|---|---|---|---|
| `artifacts/R2/gpt_r5_verdict.md` | `gpt_r5_verdict.md` | `1XJKhJlk2wiqiBONDhJpEE1KhXvhDSXDP` | `85039e1ce96c6d6cada5136bcb52f60e28d76e6d1604098a8e7f2c3c5bebac1a` | MATCH |

## 3. 基线核对

本轮开始时 Drive 目录 126 个文件（R6 收尾的 126 个），与磁盘逐项比对：119 个 MATCH（未改动文件，未重传），7 个为 R7 改动文件（见 §2.1，其中 `tasks/progress.json` 与 `tasks/NEXT_ACTION.md` 的磁盘版为 R6 收尾版，Drive 侧亦为收尾版，MD5 一致，R7 收尾改动后原位更新；`artifacts/R5/r5_evidence_index.md` 同理，§8 新增后原位更新）。无基线外不一致。

## 4. 未上传的文件（有意排除）

- `artifacts/R7/r7_send_draft.md`：发送稿，只存磁盘（与 R5/R6 做法一致）；发送时以磁盘版为准。稿中 25 条 Drive 链接已逐条核对（与核对表逐字比对 + Drive 连接器当场复核文件 ID；发送时由主聊在云端浏览器逐个点开复核，见发送稿检查清单）。
- `artifacts/R7/r7_final_compare.json` / `artifacts/R7/r7_drive_list_final.json` / `artifacts/R7/r7_upload_log.json`：机器可读工作底表，随核对表备查（未上传）。
- `relaypatch/build/lib/relaypatch/report.py`：陈旧构建产物（R4 已排除），本轮亦不上传。
- 完整 transcript 全文：R4 定夺只传摘录（`artifacts/R4/scope_quotes_excerpt.txt`），不传全文。
- SQLite `-wal`/`-shm` 伴生文件：瞬时文件，不属于证据。

## 5. 说明

1. 本文件正文 §2 各行的 Drive 文件 ID 与 SHA256 全值以 `r7_final_compare.json` 与附录全量表为准（正文表格由底表逐项转录，已与底表逐行对过）。
2. 本文件上传后目录为 138 个文件；附录全量表为上传本文件前的 137 文件快照（137/137 MATCH）；本文件自身的上传核对（ID、MD5）记录在 `r5_evidence_index.md` §8 与 `r7_final_compare.json` 中。附录中 `r5_evidence_index.md` 一行为 §8 新增前的版本（29,793 B，SHA256 `a3c060a174a76bd8b4bddfd225ad25fff3693f52a97f5511dd2d9e557f59f486`）；§8 新增后（含本文件补链）的最终版见总清单自身与 `r7_final_compare.json`。
3. R7 改动文件的磁盘 SHA 均与各工作员终报声明一致（`verifiers.py` `4643abb1…`、`test_recovery.py` `002b6e36…`、`test_report.py` `9477bbf9…`、`validate_report.py` `e1874061…`、`release_decision.md` `7fdb8af7…`、`report_validation.json` `4364dcc9…`（验证器 20/20 输出）、新 wheel `2887c253…`），已逐项复核。
4. `artifacts/W13/report_validation.json`（验证器 20/20 输出，2,789 B → 3,053 B）不在协调员给出的 R7 改动清单内，但磁盘上确已改动，故本轮一并原位更新并核对一致，特此说明。
5. 同名文件说明：Drive 目录内同名文件各为独立文件，以 Drive 文件 ID 区分——`install_matrix.json`、`negative_cases.json`、`config_check.json`、`savings_sweep.json`、`manifest.json`、`relaypatch-0.0.1-py3-none-any.whl` 各有 R5、R6、R7 三个版本；`drive_sha_check.md` 有 R4、R5、R6、R7 四个版本。本轮核对一律按 Drive 文件 ID 匹配，不按文件名匹配。

## 附录：Drive 全量核对表（最终快照，137 个文件，137/137 MATCH）

> 快照时间 2026-11-29 11:2x GMT（全量重核后）。本文件尚未计入本表（其上传核对见 §5 第 2 条与 `r5_evidence_index.md` §8）。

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
| 14 | config_check.json | 305 | `54f47a4c36e9…` | 2026-11-29T09:24:20.467Z | `artifacts/R6/release_candidate/config_check.json` | 305 | `54f47a4c36e9…` | `3ed9fe4cc1e3…` | **MATCH** |
| 15 | config_check.json | 305 | `54f47a4c36e9…` | 2026-11-29T11:17:15.566Z | `artifacts/R7/release_candidate/config_check.json` | 305 | `54f47a4c36e9…` | `3ed9fe4cc1e3…` | **MATCH** |
| 16 | consistency_sweep.md | 18898 | `d2c9171c4dab…` | 2026-11-29T01:47:14.446Z | `artifacts/R4/consistency_sweep.md` | 18898 | `d2c9171c4dab…` | `5c2c1bc04f30…` | **MATCH** |
| 17 | cost_interval.md | 47212 | `2e2f519790a4…` | 2026-11-29T09:23:52.849Z | `artifacts/R4/cost_interval.md` | 47212 | `2e2f519790a4…` | `bf525fb2d546…` | **MATCH** |
| 18 | cost_interval_r5.md | 25140 | `9144b835587d…` | 2026-11-29T06:42:43.927Z | `artifacts/R5/cost_interval_r5.md` | 25140 | `9144b835587d…` | `164ab0678ef5…` | **MATCH** |
| 19 | cost_recompute.json | 11007 | `0928089bcee9…` | 2026-11-29T01:37:49.494Z | `artifacts/R4/cost_recompute.json` | 11007 | `0928089bcee9…` | `55ee002e26eb…` | **MATCH** |
| 20 | cost_recompute2.json | 4544 | `9ec203aef97d…` | 2026-11-29T01:37:51.273Z | `artifacts/R4/cost_recompute2.json` | 4544 | `9ec203aef97d…` | `f188179fc635…` | **MATCH** |
| 21 | drive_audit_r3.md | 34745 | `da3b9e4ea6a9…` | 2026-11-29T01:37:57.032Z | `artifacts/R4/drive_audit_r3.md` | 34745 | `da3b9e4ea6a9…` | `c10226af893b…` | **MATCH** |
| 22 | drive_sha_check.md | 28863 | `dbdf360cf154…` | 2026-11-29T01:51:06.674Z | `artifacts/R4/drive_sha_check.md` | 28863 | `dbdf360cf154…` | `3b6012579171…` | **MATCH** |
| 23 | drive_sha_check.md | 31925 | `45161e7ef313…` | 2026-11-29T06:56:10.865Z | `artifacts/R5/drive_sha_check.md` | 31925 | `45161e7ef313…` | `a38b2c63a1db…` | **MATCH** |
| 24 | drive_sha_check.md | 35401 | `726add1c7cd4…` | 2026-11-29T09:32:03.105Z | `artifacts/R6/drive_sha_check.md` | 35401 | `726add1c7cd4…` | `212bac135249…` | **MATCH** |
| 25 | evidence_a_frozen_docs.md | 8706 | `200d4e775a7e…` | 2026-11-28T21:46:24.390Z | `artifacts/R2/evidence_a_frozen_docs.md` | 8706 | `200d4e775a7e…` | `ee0b4f152bb9…` | **MATCH** |
| 26 | evidence_b_manifest.md | 26118 | `96e3f36061ff…` | 2026-11-28T21:46:26.136Z | `artifacts/R2/evidence_b_manifest.md` | 26118 | `96e3f36061ff…` | `d4e500654f01…` | **MATCH** |
| 27 | evidence_c_prereg_timeline.md | 27912 | `e6755a85cc61…` | 2026-11-28T21:46:27.988Z | `artifacts/R2/evidence_c_prereg_timeline.md` | 27912 | `e6755a85cc61…` | `11008ad11871…` | **MATCH** |
| 28 | evidence_d_raw_records.md | 3707 | `a7cfbd627c03…` | 2026-11-28T21:46:29.882Z | `artifacts/R2/evidence_d_raw_records.md` | 3707 | `a7cfbd627c03…` | `bd6c11fb4972…` | **MATCH** |
| 29 | evidence_f_reconciliation.md | 7999 | `28f0dc729780…` | 2026-11-28T21:50:59.781Z | `artifacts/R2/evidence_f_reconciliation.md` | 7999 | `28f0dc729780…` | `d1eefaa865b1…` | **MATCH** |
| 30 | evidence_g_source_map.md | 41967 | `5c1710524fdd…` | 2026-11-28T21:46:33.479Z | `artifacts/R2/evidence_g_source_map.md` | 41967 | `5c1710524fdd…` | `f9bda72b76bf…` | **MATCH** |
| 31 | evidence_h_w13.md | 17148 | `55948e0744b5…` | 2026-11-28T21:46:35.157Z | `artifacts/R2/evidence_h_w13.md` | 17148 | `55948e0744b5…` | `b09464daa7d7…` | **MATCH** |
| 32 | evidence_i_w14_secrets.md | 24461 | `7f8f4f7f3d84…` | 2026-11-28T21:46:36.859Z | `artifacts/R2/evidence_i_w14_secrets.md` | 24461 | `7f8f4f7f3d84…` | `c8b17a2d82aa…` | **MATCH** |
| 33 | gpt_r2_verdict.md | 7027 | `d43862becf88…` | 2026-11-29T01:37:41.994Z | `artifacts/R2/gpt_r2_verdict.md` | 7027 | `d43862becf88…` | `28e15b2aa2a1…` | **MATCH** |
| 34 | gpt_r3_verdict.md | 17745 | `f509c7f28927…` | 2026-11-29T01:37:43.931Z | `artifacts/R2/gpt_r3_verdict.md` | 17745 | `f509c7f28927…` | `27dfc0039368…` | **MATCH** |
| 35 | gpt_r4_verdict.md | 16343 | `5357f175a247…` | 2026-11-29T04:45:17.467Z | `artifacts/R2/gpt_r4_verdict.md` | 16343 | `5357f175a247…` | `71f7769fa7e7…` | **MATCH** |
| 36 | gpt_r5_verdict.md | 11632 | `8ad8bfbfcad9…` | 2026-11-29T07:39:32.190Z | `artifacts/R2/gpt_r5_verdict.md` | 11632 | `8ad8bfbfcad9…` | `85039e1ce96c…` | **MATCH** |
| 37 | gpt_r6_verdict.md | 10970 | `1ad03e6fdfab…` | 2026-11-29T11:16:22.734Z | `artifacts/R2/gpt_r6_verdict.md` | 10970 | `1ad03e6fdfab…` | `e65f1e636f81…` | **MATCH** |
| 38 | install_matrix.json | 2398 | `cd71d02d5688…` | 2026-11-29T06:42:53.517Z | `artifacts/R5/release_candidate/install_matrix.json` | 2398 | `cd71d02d5688…` | `83a7490d08fd…` | **MATCH** |
| 39 | install_matrix.json | 2687 | `e81bb2ae4857…` | 2026-11-29T09:24:16.708Z | `artifacts/R6/release_candidate/install_matrix.json` | 2687 | `e81bb2ae4857…` | `73ad926a0313…` | **MATCH** |
| 40 | install_matrix.json | 2710 | `32f0a08cf7ae…` | 2026-11-29T11:17:11.947Z | `artifacts/R7/release_candidate/install_matrix.json` | 2710 | `32f0a08cf7ae…` | `862d54cf6474…` | **MATCH** |
| 41 | isolation_fix.md | 15534 | `8e2beef9c330…` | 2026-11-28T23:50:54.464Z | `artifacts/R3/isolation_fix.md` | 15534 | `8e2beef9c330…` | `715365e85d9f…` | **MATCH** |
| 42 | ledger_join_check.py | 2974 | `8cf0f564fe6e…` | 2026-11-28T21:47:30.948Z | `artifacts/W12/ledger_join_check.py` | 2974 | `8cf0f564fe6e…` | `c94da57d8a75…` | **MATCH** |
| 43 | live2_cost_note.md | 9399 | `c4ea70d5ff76…` | 2026-11-28T21:47:34.646Z | `artifacts/W12/live2_cost_note.md` | 9399 | `c4ea70d5ff76…` | `60d30530d686…` | **MATCH** |
| 44 | live2_costs.sqlite3 | 121647104 | `684122ac3a74…` | 2026-11-29T01:45:37.608Z | `artifacts/W12/live2_costs.sqlite3` | 121647104 | `684122ac3a74…` | `4b98473826cc…` | **MATCH** |
| 45 | live2_preregistration.json | 8274 | `6e852dbf6884…` | 2026-11-28T21:47:03.002Z | `artifacts/W12/live2_preregistration.json` | 8274 | `6e852dbf6884…` | `7cf4326cb4a8…` | **MATCH** |
| 46 | live2_run.json | 15823120 | `6aa0936e79f8…` | 2026-11-28T21:46:55.986Z | `artifacts/W12/results/live2_run.json` | 15823120 | `6aa0936e79f8…` | `38837b3be33f…` | **MATCH** |
| 47 | live2_runs.jsonl | 218968874 | `cfb4b792ef61…` | 2026-11-29T00:39:47.665Z | `artifacts/W12/results/live2_runs.jsonl` | 218968874 | `cfb4b792ef61…` | `924d6fa91a00…` | **MATCH** |
| 48 | live2_tasks.json | 6177232 | `f0ac377482ad…` | 2026-11-28T21:47:01.016Z | `artifacts/W12/live2_tasks.json` | 6177232 | `f0ac377482ad…` | `01a2b15ec51c…` | **MATCH** |
| 49 | live2_verdict.json | 2199 | `f5bf47042db6…` | 2026-11-28T21:46:47.620Z | `artifacts/W12/results/live2_verdict.json` | 2199 | `f5bf47042db6…` | `c95b688a543e…` | **MATCH** |
| 50 | live3.md | 36528 | `b09486f57b5f…` | 2026-11-29T09:23:48.736Z | `artifacts/W12/live3.md` | 36528 | `b09486f57b5f…` | `019b3ea6b3e3…` | **MATCH** |
| 51 | live3.md.pre-r3.bak | 6871 | `9602c39f25e2…` | 2026-11-28T23:41:41.992Z | `artifacts/R3/live3.md.pre-r3.bak` | 6871 | `9602c39f25e2…` | `3c342ddbc8c4…` | **MATCH** |
| 52 | live3_cost_note.md | 17553 | `660008b98708…` | 2026-11-29T01:37:20.885Z | `artifacts/W12/live3_cost_note.md` | 17553 | `660008b98708…` | `f2ca4cd45507…` | **MATCH** |
| 53 | live3_costs.sqlite3 | 206761984 | `ac6f4db9f22c…` | 2026-11-29T00:51:26.814Z | `artifacts/W12/live3_costs.sqlite3` | 206761984 | `ac6f4db9f22c…` | `a0708d046a98…` | **MATCH** |
| 54 | live3_preregistration.json | 13823 | `3e1c9a6e8d99…` | 2026-11-28T21:47:04.858Z | `artifacts/W12/live3_preregistration.json` | 13823 | `3e1c9a6e8d99…` | `24821d821c0b…` | **MATCH** |
| 55 | live3_run.json | 5743812 | `7e1726a1846b…` | 2026-11-29T01:36:35.251Z | `artifacts/W12/results/live3_run.json` | 5743812 | `7e1726a1846b…` | `2c47f9b3ae49…` | **MATCH** |
| 56 | live3_run.json.pre-r3.bak | 5743514 | `12ba40d8dc8f…` | 2026-11-28T23:41:45.161Z | `artifacts/R3/live3_run.json.pre-r3.bak` | 5743514 | `12ba40d8dc8f…` | `60e8716f515b…` | **MATCH** |
| 57 | live3_runs.jsonl | 636399015 | `d6e7c74bcceb…` | 2026-11-29T00:42:09.596Z | `artifacts/W12/results/live3_runs.jsonl` | 636399015 | `d6e7c74bcceb…` | `3da20852700f…` | **MATCH** |
| 58 | live3_verdict.json | 3694 | `8d06f0fa2103…` | 2026-11-29T01:36:39.842Z | `artifacts/W12/results/live3_verdict.json` | 3694 | `8d06f0fa2103…` | `8957569f7138…` | **MATCH** |
| 59 | live3_verdict.json.pre-r3.bak | 3278 | `3187e8cbda5e…` | 2026-11-28T23:41:46.910Z | `artifacts/R3/live3_verdict.json.pre-r3.bak` | 3278 | `3187e8cbda5e…` | `b89257fa90a1…` | **MATCH** |
| 60 | live_probe_exemption.md | 12817 | `352266c512eb…` | 2026-11-29T09:24:11.087Z | `artifacts/R6/live_probe_exemption.md` | 12817 | `352266c512eb…` | `5a7f0dd2f701…` | **MATCH** |
| 61 | make_capability_matrix.py | 6312 | `3a05b091561a…` | 2026-11-29T01:37:27.510Z | `artifacts/W14/make_capability_matrix.py` | 6312 | `3a05b091561a…` | `4861809322da…` | **MATCH** |
| 62 | make_live2_results.py | 44898 | `492c59fb80f1…` | 2026-11-28T21:47:29.240Z | `artifacts/W12/make_live2_results.py` | 44898 | `492c59fb80f1…` | `550e9bda5bab…` | **MATCH** |
| 63 | make_live3_results.py | 66967 | `b7b22a594f06…` | 2026-11-29T01:36:28.666Z | `artifacts/W12/make_live3_results.py` | 66967 | `b7b22a594f06…` | `77f48658d4e4…` | **MATCH** |
| 64 | make_live3_results.py.pre-r3.bak | 63512 | `665d780d2b3c…` | 2026-11-28T23:41:49.257Z | `artifacts/R3/make_live3_results.py.pre-r3.bak` | 63512 | `665d780d2b3c…` | `275ef98a04d2…` | **MATCH** |
| 65 | manifest.json | 1451 | `c90973232c6f…` | 2026-11-29T06:42:52.071Z | `artifacts/R5/release_candidate/manifest.json` | 1451 | `c90973232c6f…` | `cd1cb0b3d5ef…` | **MATCH** |
| 66 | manifest.json | 2332 | `81169e99dc44…` | 2026-11-29T09:31:56.504Z | `artifacts/R6/release_candidate/manifest.json` | 2332 | `81169e99dc44…` | `226f2012fab4…` | **MATCH** |
| 67 | manifest.json | 2375 | `83d3c42f75f7…` | 2026-11-29T11:17:19.061Z | `artifacts/R7/release_candidate/manifest.json` | 2375 | `83d3c42f75f7…` | `fcb479c1e222…` | **MATCH** |
| 68 | MANIFEST.sha256 | 9604 | `a8a9ab2f1478…` | 2026-11-28T21:47:23.591Z | `MANIFEST.sha256` | 9604 | `a8a9ab2f1478…` | `d03676156393…` | **MATCH** |
| 69 | negative_cases.json | 1267 | `6eeae1569503…` | 2026-11-29T06:42:54.776Z | `artifacts/R5/release_candidate/negative_cases.json` | 1267 | `6eeae1569503…` | `e16172717a9e…` | **MATCH** |
| 70 | negative_cases.json | 1267 | `6eeae1569503…` | 2026-11-29T09:24:18.489Z | `artifacts/R6/release_candidate/negative_cases.json` | 1267 | `6eeae1569503…` | `e16172717a9e…` | **MATCH** |
| 71 | negative_cases.json | 1267 | `6eeae1569503…` | 2026-11-29T11:17:13.801Z | `artifacts/R7/release_candidate/negative_cases.json` | 1267 | `6eeae1569503…` | `e16172717a9e…` | **MATCH** |
| 72 | NEXT_ACTION.md | 49002 | `b4b1872e6b42…` | 2026-11-29T11:18:11.697Z | `tasks/NEXT_ACTION.md` | 49002 | `b4b1872e6b42…` | `bfad4da5bda4…` | **MATCH** |
| 73 | p1_r6_01_fix.md | 18534 | `d8120be2a5f0…` | 2026-11-29T11:17:02.874Z | `artifacts/R7/p1_r6_01_fix.md` | 18534 | `d8120be2a5f0…` | `63d3ea02922d…` | **MATCH** |
| 74 | p2_corrections.md | 6933 | `27d3243aa0d2…` | 2026-11-28T21:54:17.081Z | `artifacts/R2/p2_corrections.md` | 6933 | `27d3243aa0d2…` | `238d92388167…` | **MATCH** |
| 75 | p2_r4_01_fix.md | 18586 | `a02016acb2f0…` | 2026-11-29T06:42:45.476Z | `artifacts/R5/p2_r4_01_fix.md` | 18586 | `a02016acb2f0…` | `fd27e5326e7a…` | **MATCH** |
| 76 | p2_r5_01_fix.md | 17907 | `7f3f73e842cf…` | 2026-11-29T09:24:09.202Z | `artifacts/R6/p2_r5_01_fix.md` | 17907 | `7f3f73e842cf…` | `1b53eb6ace03…` | **MATCH** |
| 77 | p2_r6_02_fix.md | 36529 | `582862c5d518…` | 2026-11-29T11:17:04.695Z | `artifacts/R7/p2_r6_02_fix.md` | 36529 | `582862c5d518…` | `6838211e375b…` | **MATCH** |
| 78 | p2_recheck.json | 6306 | `ce12f981d297…` | 2026-11-28T21:46:22.772Z | `artifacts/R2/p2_recheck.json` | 6306 | `ce12f981d297…` | `befb294c9c7c…` | **MATCH** |
| 79 | package-check.json | 1388 | `af1077b2d5b6…` | 2026-11-29T11:16:48.323Z | `relaypatch/validation/package-check.json` | 1388 | `af1077b2d5b6…` | `036fb773d939…` | **MATCH** |
| 80 | progress.json | 44228 | `29c79d581b1f…` | 2026-11-29T11:18:07.981Z | `tasks/progress.json` | 44228 | `29c79d581b1f…` | `3334f3d9297b…` | **MATCH** |
| 81 | r2_evidence_index.md | 16501 | `34737df5dbe8…` | 2026-11-28T21:54:20.477Z | `artifacts/R2/r2_evidence_index.md` | 16501 | `34737df5dbe8…` | `09eeee07fb5b…` | **MATCH** |
| 82 | r3_evidence_index.md | 16922 | `29ba7ff76876…` | 2026-11-28T23:54:26.617Z | `artifacts/R3/r3_evidence_index.md` | 16922 | `29ba7ff76876…` | `d858819912f9…` | **MATCH** |
| 83 | r3_send_draft.md | 7720 | `e1dbc6ca072b…` | 2026-11-28T23:45:50.512Z | `artifacts/R3/r3_send_draft.md` | 7720 | `e1dbc6ca072b…` | `cec2cdb54129…` | **MATCH** |
| 84 | r4_evidence_index.md | 28987 | `d9a03fda6f41…` | 2026-11-29T06:42:20.664Z | `artifacts/R4/r4_evidence_index.md` | 28987 | `d9a03fda6f41…` | `8dfad31cc326…` | **MATCH** |
| 85 | r5_evidence_index.md | 29793 | `a14c41e06740…` | 2026-11-29T09:32:07.299Z | `artifacts/R5/r5_evidence_index.md` | 29793 | `a14c41e06740…` | `a3c060a174a7…` | **MATCH** |
| 86 | README.md | 10734 | `866a3f8da39c…` | 2026-11-29T06:42:09.021Z | `relaypatch/README.md` | 10734 | `866a3f8da39c…` | `7a13fa41e33c…` | **MATCH** |
| 87 | recompute_cost_interval.py | 19932 | `ffcc13ca9cb5…` | 2026-11-29T01:37:58.894Z | `artifacts/R4/recompute_cost_interval.py` | 19932 | `ffcc13ca9cb5…` | `576099716e12…` | **MATCH** |
| 88 | recompute_cost_interval2.py | 9719 | `073d7b4a6435…` | 2026-11-29T01:38:01.047Z | `artifacts/R4/recompute_cost_interval2.py` | 9719 | `073d7b4a6435…` | `e3c503ae43a1…` | **MATCH** |
| 89 | recompute_stratified.py | 20892 | `06baa0f39565…` | 2026-11-28T23:41:51.397Z | `artifacts/R3/recompute_stratified.py` | 20892 | `06baa0f39565…` | `1a8d52b210e5…` | **MATCH** |
| 90 | recompute_supplement.py | 6336 | `3c3660ee5d44…` | 2026-11-28T23:41:53.547Z | `artifacts/R3/recompute_supplement.py` | 6336 | `3c3660ee5d44…` | `c1dc20516d18…` | **MATCH** |
| 91 | reconciliation_check.py | 3168 | `9dd251a860ca…` | 2026-11-28T21:50:49.300Z | `artifacts/W12/reconciliation_check.py` | 3168 | `9dd251a860ca…` | `21f1ec229cbb…` | **MATCH** |
| 92 | relaypatch-0.0.1-py3-none-any.whl | 124292 | `ecaf9c945525…` | 2026-11-29T06:42:50.800Z | `artifacts/R5/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | 124292 | `ecaf9c945525…` | `6e1f579a63f7…` | **MATCH** |
| 93 | relaypatch-0.0.1-py3-none-any.whl | 125927 | `8942eae2d10f…` | 2026-11-29T09:24:14.813Z | `artifacts/R6/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | 125927 | `8942eae2d10f…` | `f6cb106ad092…` | **MATCH** |
| 94 | relaypatch-0.0.1-py3-none-any.whl | 127932 | `70645bf243ce…` | 2026-11-29T11:17:10.393Z | `artifacts/R7/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | 127932 | `70645bf243ce…` | `2887c2531709…` | **MATCH** |
| 95 | relaypatch-r1-source.zip | 8918219 | `eb1679fcc1c7…` | 2026-11-28T21:47:38.249Z | `/home/hatch/workspace/relaypatch-r1-review/relaypatch-r1-source.zip` | 8918219 | `eb1679fcc1c7…` | `04aacb10364b…` | **MATCH** |
| 96 | release_acceptance.md | 13909 | `b1128578a631…` | 2026-11-29T06:42:49.501Z | `artifacts/R5/release_acceptance.md` | 13909 | `b1128578a631…` | `46c0796ade63…` | **MATCH** |
| 97 | release_acceptance.md | 16670 | `8c7f64c94ee6…` | 2026-11-29T09:31:59.679Z | `artifacts/R6/release_acceptance.md` | 16670 | `8c7f64c94ee6…` | `5fc712e61075…` | **MATCH** |
| 98 | release_acceptance.md | 21487 | `b62c4e674850…` | 2026-11-29T11:17:08.658Z | `artifacts/R7/release_acceptance.md` | 21487 | `b62c4e674850…` | `447cbaaec288…` | **MATCH** |
| 99 | release_decision.md | 22231 | `ba9bc300b31d…` | 2026-11-29T11:16:44.801Z | `artifacts/W14/release_decision.md` | 22231 | `ba9bc300b31d…` | `7fdb8af7be6c…` | **MATCH** |
| 100 | report.html | 29271 | `e755951fe048…` | 2026-11-29T09:23:29.303Z | `relaypatch/examples/report.html` | 29271 | `e755951fe048…` | `1fd5393f5eb1…` | **MATCH** |
| 101 | report.json | 36310 | `4e9c31d7d3ee…` | 2026-11-29T09:23:25.703Z | `artifacts/W13/report.json` | 36310 | `4e9c31d7d3ee…` | `8a8114d3f687…` | **MATCH** |
| 102 | report.py | 56763 | `f517b5718b8e…` | 2026-11-29T09:23:21.856Z | `relaypatch/relaypatch/report.py` | 56763 | `f517b5718b8e…` | `9463bdd51c95…` | **MATCH** |
| 103 | report_validation.json | 3053 | `a7c2ffd01c21…` | 2026-11-29T11:16:51.295Z | `artifacts/W13/report_validation.json` | 3053 | `a7c2ffd01c21…` | `4364dcc935c5…` | **MATCH** |
| 104 | required_material.md | 36388 | `1ccf9dbdb6d3…` | 2026-11-28T23:41:55.578Z | `artifacts/R3/required_material.md` | 36388 | `1ccf9dbdb6d3…` | `88522fd8a628…` | **MATCH** |
| 105 | rerun_r3.stderr | 0 | `d41d8cd98f00…` | 2026-11-28T23:41:57.689Z | `artifacts/R3/rerun_r3.stderr` | 0 | `d41d8cd98f00…` | `e3b0c44298fc…` | **MATCH** |
| 106 | rerun_r3.stdout | 182 | `d5119130cbfc…` | 2026-11-28T23:41:59.463Z | `artifacts/R3/rerun_r3.stdout` | 182 | `d5119130cbfc…` | `f321f5e6ecf8…` | **MATCH** |
| 107 | review_package.md | 74787 | `aca336d50579…` | 2026-11-29T09:23:57.597Z | `artifacts/R1/review_package.md` | 74787 | `aca336d50579…` | `28ceb170b718…` | **MATCH** |
| 108 | savings_sweep.json | 2152 | `bcd51281ea38…` | 2026-11-29T06:42:57.550Z | `artifacts/R5/release_candidate/savings_sweep.json` | 2152 | `bcd51281ea38…` | `c7f1099f243a…` | **MATCH** |
| 109 | savings_sweep.json | 2152 | `c78c3aceb1c0…` | 2026-11-29T09:24:22.241Z | `artifacts/R6/release_candidate/savings_sweep.json` | 2152 | `c78c3aceb1c0…` | `5a000668d8b2…` | **MATCH** |
| 110 | savings_sweep.json | 2152 | `c78c3aceb1c0…` | 2026-11-29T11:17:17.348Z | `artifacts/R7/release_candidate/savings_sweep.json` | 2152 | `c78c3aceb1c0…` | `5a000668d8b2…` | **MATCH** |
| 111 | scope_authorization.md | 29404 | `bfe2fdc895a4…` | 2026-11-29T01:37:16.422Z | `artifacts/R3/scope_authorization.md` | 29404 | `bfe2fdc895a4…` | `c92e330d8467…` | **MATCH** |
| 112 | scope_quotes_excerpt.txt | 6680 | `2cae91c0895b…` | 2026-11-29T01:37:55.018Z | `artifacts/R4/scope_quotes_excerpt.txt` | 6680 | `2cae91c0895b…` | `fedcc703ee3d…` | **MATCH** |
| 113 | seed_sensitivity.py | 1855 | `4e5623612d02…` | 2026-11-28T23:42:03.027Z | `artifacts/R3/seed_sensitivity.py` | 1855 | `4e5623612d02…` | `0728f67f2239…` | **MATCH** |
| 114 | sensitivity.json | 8728 | `b26498904ae4…` | 2026-11-28T21:46:20.865Z | `artifacts/R2/sensitivity.json` | 8728 | `b26498904ae4…` | `b774a0f844a2…` | **MATCH** |
| 115 | sensitivity.md | 6160 | `8d53bcda696f…` | 2026-11-28T21:46:18.931Z | `artifacts/R2/sensitivity.md` | 6160 | `8d53bcda696f…` | `cfc62c52aa55…` | **MATCH** |
| 116 | stratified_recompute.json | 30134 | `762bdaa4cfa5…` | 2026-11-28T23:42:04.733Z | `artifacts/R3/stratified_recompute.json` | 30134 | `762bdaa4cfa5…` | `e4755c00bbbd…` | **MATCH** |
| 117 | stratified_supplement.json | 3650 | `1e5a61e93402…` | 2026-11-28T23:42:06.175Z | `artifacts/R3/stratified_supplement.json` | 3650 | `1e5a61e93402…` | `8d457efa79c0…` | **MATCH** |
| 118 | template_split.md | 27044 | `b25ac260e2ec…` | 2026-11-28T23:42:08.075Z | `artifacts/R3/template_split.md` | 27044 | `b25ac260e2ec…` | `54b3f75872b3…` | **MATCH** |
| 119 | template_stats.py | 3665 | `21a1cb9cf5b8…` | 2026-11-28T23:42:09.829Z | `artifacts/R3/template_stats.py` | 3665 | `21a1cb9cf5b8…` | `3bd2a5d85496…` | **MATCH** |
| 120 | template_table.json | 4862 | `e0115010d633…` | 2026-11-28T23:42:11.696Z | `artifacts/R3/template_table.json` | 4862 | `e0115010d633…` | `42d60a905c2c…` | **MATCH** |
| 121 | test_live3_adjudicator.py | 5780 | `bb26affef749…` | 2026-11-29T01:37:38.174Z | `relaypatch/tests/test_live3_adjudicator.py` | 5780 | `bb26affef749…` | `4814baffb714…` | **MATCH** |
| 122 | test_recovery.py | 69263 | `65188f2ba2c8…` | 2026-11-29T11:16:34.612Z | `relaypatch/tests/test_recovery.py` | 69263 | `65188f2ba2c8…` | `002b6e3600ec…` | **MATCH** |
| 123 | test_report.py | 26220 | `2408b6f441b6…` | 2026-11-29T11:16:37.748Z | `relaypatch/tests/test_report.py` | 26220 | `2408b6f441b6…` | `9477bbf97e15…` | **MATCH** |
| 124 | tests_adjudicator.log | 1128 | `caebe503e436…` | 2026-11-28T23:42:13.552Z | `artifacts/R3/tests_adjudicator.log` | 1128 | `caebe503e436…` | `6add9503f77c…` | **MATCH** |
| 125 | tests_python3.12.log | 14114 | `58f1f6833f31…` | 2026-11-28T23:42:15.229Z | `artifacts/R3/tests_python3.12.log` | 14114 | `58f1f6833f31…` | `d8c2394dc381…` | **MATCH** |
| 126 | tests_python3.log | 14112 | `af58554d2a01…` | 2026-11-28T23:42:16.916Z | `artifacts/R3/tests_python3.log` | 14112 | `af58554d2a01…` | `585623c26ee8…` | **MATCH** |
| 127 | validate_report.py | 25471 | `ebc2dd69cea0…` | 2026-11-29T11:16:41.414Z | `artifacts/W13/validate_report.py` | 25471 | `ebc2dd69cea0…` | `e18740615e72…` | **MATCH** |
| 128 | verification.md | 4604 | `e6e0207fa436…` | 2026-11-29T01:37:33.874Z | `artifacts/W11/verification.md` | 4604 | `e6e0207fa436…` | `842e0acb6689…` | **MATCH** |
| 129 | verifiers.py | 62877 | `b9d1a35b02e4…` | 2026-11-29T11:16:31.201Z | `relaypatch/relaypatch/verification/verifiers.py` | 62877 | `b9d1a35b02e4…` | `4643abb10994…` | **MATCH** |
| 130 | verifiers_wording_patch.md | 19378 | `c585258f4e0a…` | 2026-11-29T11:17:06.699Z | `artifacts/R7/verifiers_wording_patch.md` | 19378 | `c585258f4e0a…` | `f5281afd916b…` | **MATCH** |
| 131 | verify_g3.py | 3996 | `467adb7caf29…` | 2026-11-29T01:37:53.082Z | `artifacts/R4/verify_g3.py` | 3996 | `467adb7caf29…` | `7dd679054a8e…` | **MATCH** |
| 132 | verify_rerun.py | 4692 | `3c9ec0b17029…` | 2026-11-28T23:42:18.761Z | `artifacts/R3/verify_rerun.py` | 4692 | `3c9ec0b17029…` | `be03bdb1d357…` | **MATCH** |
| 133 | w11_degraded_fix.md | 17516 | `2fd4afefbe20…` | 2026-11-29T09:24:07.608Z | `artifacts/R6/w11_degraded_fix.md` | 17516 | `2fd4afefbe20…` | `d41fb97c0215…` | **MATCH** |
| 134 | w11_execution_safety.md | 23958 | `7eaf6c592b29…` | 2026-11-29T06:42:46.844Z | `artifacts/R5/w11_execution_safety.md` | 23958 | `7eaf6c592b29…` | `95f62c111166…` | **MATCH** |
| 135 | w11_sandbox.md | 11996 | `25526bd9b942…` | 2026-11-29T01:37:45.657Z | `artifacts/R4/w11_sandbox.md` | 11996 | `25526bd9b942…` | `68aa79216459…` | **MATCH** |
| 136 | w11_status_update.md | 14118 | `bb0f0af10147…` | 2026-11-29T06:42:48.382Z | `artifacts/R5/w11_status_update.md` | 14118 | `bb0f0af10147…` | `a17870e8a4fc…` | **MATCH** |
| 137 | work_packages.json | 53596 | `7e622bc81ddd…` | 2026-11-28T21:47:25.588Z | `tasks/work_packages.json` | 53596 | `7e622bc81ddd…` | `7616705584b6…` | **MATCH** |

## 8. 主 agent 收尾补记（2026-11-29 ~11:4x GMT，离线核对时补做）

- R7 协调员终报指出 `review_package.md` 本轮未新增 R7 一节（仍为 R6 版），发送稿链接 20 已如实注明。按 R5/R6 纪律（终审材料包 carry 当轮一节并作主附件），主 agent 补写了 R7 一节（`## R7 更新` + R7-01–R7-04，数字全部取自已核对的磁盘值；R1–R6 历史记录不删除、不改写），并更新标题与状态行（R6 FAIL → R7 同一新对话第 2 轮待发）。
- `review_package.md` 新 SHA256 `28ceb170b718…`（74,787 B，原 66,935 B / `e75fd0cf…`），已原位更新到 Drive（ID `1NSXkUo4DWJjwS20kFKCQBkF6CPOk4i2C` 不变）并核对 MD5。本表 §1 计数同步更新（原位更新 9 → 10 个，总操作 22 → 23 项，23/23 一致），§2.1 增补一行，附录第 107 行同步更新（其 `drive_modified` 列保留首次上传时间，准确的重传时间见 `r7_final_compare.json` 对应行；MD5/SHA256/大小为准）。
- 目录仍为 138 个文件，138/138 MATCH 不变。
