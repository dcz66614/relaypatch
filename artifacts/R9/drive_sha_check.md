# RelayPatch R9 — Drive SHA 最终核对表（drive_sha_check.md）

- 核对员：Worker E（同步 + R9 发送稿），RelayPatch R9。
- 核对时间：2026-11-29 14:2x–14:4x GMT。全部离线、零模型调用；未重跑 244,980 次调用。
- 方法：磁盘 SHA256/MD5/大小全部从原始文件重算（基线为 `artifacts/R8/r8_final_compare.json` 的 149 行 + 本轮改动/新文件按当前磁盘重算）；Drive 一侧取连接器 `files get` 逐文件复核的 `md5Checksum` + `size`（每文件单独取元数据，未用批量列表文件）。MD5 与大小同时一致即判定字节一致。上传后逐项核对；最后全量重核一次。
- Drive 归档目录：**RelayPatch-R1-R2-evidence** — https://drive.google.com/drive/folders/1O3wiWVKj9RhyGD19lyElv6quroHVuL0j
- 底表：`artifacts/R9/r9_final_compare.json`（最终全量核对机器可读底表，160 文件）。

## 1. 结论

- 本轮操作：**5 个原位更新（§2.1）+ 4 个同步文件原位更新（§2.1：review_package、progress、NEXT_ACTION、总清单）+ 11 个新上传（§2.2，含本文件）= 20 项，逐项核对全部一致（20/20）**。
- 最终全量重核：Drive 目录 **160 个文件，160 个 MATCH，0 个 MISMATCH，0 个缺失，0 个多余文件**。本文件上传前快照为 159 文件（159/159 MATCH，见附录）；本文件上传后为 160 个文件（本文件自身的上传核对记录在 `artifacts/R5/r5_evidence_index.md` §10 附录与 `r9_final_compare.json` 中）。
- 新 wheel（`artifacts/R9/release_candidate/relaypatch-0.0.1-py3-none-any.whl`，139,415 B）上传后核对 SHA256 `d33cf1b0834678b08f066360bd599d8d4ca14dfa97ce30c8ff94866ead25dee8`，与磁盘一致。
- R8 的 149 文件中未改动的 144 个文件本轮未重传，逐项核对仍为 MATCH（含 4 个约 1.18 GB 原始文件：`live2_runs.jsonl`、`live3_runs.jsonl`、`live2_costs.sqlite3`、`live3_costs.sqlite3`）。
- 冻结未动（磁盘重算确认）：`artifacts/W12/results/live3_run.json` SHA256 `2c47f9b3ae4937cac25ff5290c355d86798423ae7009026e10b93ee8bf5409aa`；`artifacts/W12/make_live3_results.py` SHA256 `77f48658d4e42651a8f7e2e6be97cab5d2dac0f5947c06918a0525094e14a180`；根 `MANIFEST.sha256` SHA256 `d03676156393ae2829108402209f328672046ca079a685bd9b3da087c6a58645`。旧 wheel 未动：W14 两份 `a0c54013…`（103,662 B）、R5 一份 `6e1f579a…`（124,292 B，现 SUPERSEDED）、R6 一份 `f6cb106a…`（125,927 B，现 SUPERSEDED）、R7 一份 `2887c253…`（127,932 B，现 SUPERSEDED）、R8 一份 `6e865d4d…`（133,312 B，现 SUPERSEDED）。

## 2. 本轮操作逐项结果

### 2.1 原位更新（`files update`，ID/链接不变）——9 个，全部 MATCH

| 磁盘路径 | Drive 文件名 | Drive 文件 ID | 磁盘 SHA256 | 核对 |
|---|---|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | `verifiers.py` | `1RTm8NrRnZFzKwzbDgc7WJjS9IziQP1J6` | `ee516f51326ada71ce6aa5066b80b128124629c96af5b63670cd3513c3f24328` | MATCH |
| `relaypatch/tests/test_recovery.py` | `test_recovery.py` | `1xtg_z_V2p5dQbC-QYGV-DY3pMXoyyvRG` | `dfe6b63f11b8f2397887c04bb70e119a1f2d96a5cf048d4c4d23b30d87e764ca` | MATCH |
| `artifacts/R8/doc_cleanup_r8.md` | `doc_cleanup_r8.md` | `1ZlxNGiAbu-bDFZ2ZjjdP8C1Ym3cDjKUa` | `9a4d0e1e7001def2faa45ef6b2c78933a8baa2bc4c8efbd96631fd3699f6f97c` | MATCH |
| `artifacts/W14/release_decision.md` | `release_decision.md` | `1vkvmRPpJon7zhD3danjIfQMje54dmdN0` | `d50bb5807ece5c104da991d66008a8b7403aeec41ea383b53b399432d2adcce7` | MATCH |
| `relaypatch/validation/package-check.json` | `package-check.json` | `1ajFpHUfj87E1RfeKrpx0mYODpY5P_Z_S` | `0342e583180edb6117783a579fae777786a98ce916de8b4e8b7c66718bddf48d` | MATCH |
| `artifacts/R1/review_package.md` | `review_package.md` | `1NSXkUo4DWJjwS20kFKCQBkF6CPOk4i2C` | `b51549e1ce586a643ed90a9cf03936f8a907d433b39060bf265a0901a34cc921` | MATCH |
| `tasks/progress.json` | `progress.json` | `1CjK5tU6r1RxrHoh7obkVkjbgMvpJtV5w` | `c40399d7f001bc5d4bfb9ae5eef514df08b770a58c1f9cbdbc163e6af3cf69ff` | MATCH |
| `tasks/NEXT_ACTION.md` | `NEXT_ACTION.md` | `1Sj2FiukF5LoxffkK1lVlMFRdOojrtrQQ` | `080fb3160aea0579de879627297997bcbdb4d7028d152320f121f0ed33402332` | MATCH |
| `artifacts/R5/r5_evidence_index.md` | `r5_evidence_index.md` | `1aEg9-jI1Vtel5-SZ_pDKcKtkPGmcqWq7` | `67ee636eea99219dde930bd9d482c0f0dbc39226138e4518d586658c41f25ad7` | MATCH |

注：`artifacts/R5/r5_evidence_index.md`（§10 新增后的版本，补链前）已原位更新到同一 Drive 文件 ID `1aEg9-jI1Vtel5-SZ_pDKcKtkPGmcqWq7` 并核对一致（Drive MD5 `2f76af7d72f1455def4b318c650caa95`，52,597 B，SHA256 `67ee636eea99219dde930bd9d482c0f0dbc39226138e4518d586658c41f25ad7`）。上传本文件后，`r5_evidence_index.md` §10 的 `drive_sha_check.md` 行补链，该文件再原位重传一次（补链后重传版，Drive MD5 已核对，见 `r5_evidence_index.md` §10 与 `r9_final_compare.json`）；本文件正文不因总清单的补链重传而改变。

### 2.2 新上传（`+upload`）——11 个（含本文件），全部 MATCH

| 磁盘路径 | Drive 文件名 | Drive 文件 ID | 磁盘 SHA256 | 核对 |
|---|---|---|---|---|
| `artifacts/R2/gpt_r8_verdict.md` | `gpt_r8_verdict.md` | `1gVTtlfTWrG_7bJnlDhMzooJNXqkyTlGa` | `6daee410d431e256d64b440dc139055ed5a7fbfde687febdf86bd3698d9f5698` | MATCH |
| `artifacts/R9/p1_r8_01_fix.md` | `p1_r8_01_fix.md` | `1jqYeCUzdT59DB2cogw5JjgWnmABCD8PB` | `474263baaed33acfa0458cbc092a46e2dab3f3d59e51aecd800301f8ccbfd9b7` | MATCH |
| `artifacts/R9/p1_r8_02_fix.md` | `p1_r8_02_fix.md` | `1rCFIQ2QRZFPmye13ukouSLW3IOJKFxuh` | `59c534d363b588771a41335c6d94f4134df5634d9311b41d7a659ba4bc8fcd4e` | MATCH |
| `artifacts/R9/release_acceptance.md` | `release_acceptance.md` | `11RxTm6O4LJCoB3tROSVhe2FM-CgWXOtl` | `909855d53ba09dc827bc7cd0202eea67e28d967ad07273376a669db8c8df7b5e` | MATCH |
| `artifacts/R9/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `relaypatch-0.0.1-py3-none-any.whl` | `1dejbRTWkWSm9u5VNmpmJGQJ86Uo2IzAy` | `d33cf1b0834678b08f066360bd599d8d4ca14dfa97ce30c8ff94866ead25dee8` | MATCH |
| `artifacts/R9/release_candidate/manifest.json` | `manifest.json` | `1HYZ-gbIEs2HFYiihzU2CYdugBgLaWdaK` | `3f3990272ab8460f601b314df83d97041939b9236f9c822946f28434c4b797a8` | MATCH |
| `artifacts/R9/release_candidate/install_matrix.json` | `install_matrix.json` | `1XWDAbJjcdPJjddxz43XJACCqghgmZSTJ` | `e640a11772c85a75e275747424837ceb6044729db0f95d55d0fa2459fd211810` | MATCH |
| `artifacts/R9/release_candidate/negative_cases.json` | `negative_cases.json` | `1kb5G73zN38Gg42BBEA5XLncQlNd5bT0-` | `e16172717a9e8d39687ff44e7860776409329e614df8cd38320cbe1af5da2fa1` | MATCH |
| `artifacts/R9/release_candidate/config_check.json` | `config_check.json` | `1pjBK3E403vnOcUcdtJ5cW5gd0k2YS0C3` | `3ed9fe4cc1e380c6c165ef46a2ada083e3512343d81df75b96d8c4002cc916d3` | MATCH |
| `artifacts/R9/release_candidate/savings_sweep.json` | `savings_sweep.json` | `1-eBuALSfyurkGhDW1emYyrsoMyvv6fN_` | `5a000668d8b2d8abfe240d4c428fc095c432329622888cc88ccdbdcf236fb143` | MATCH |

本文件（`artifacts/R9/drive_sha_check.md`）为第 11 个新上传；其 Drive ID 与 MD5 核对记录在 `artifacts/R5/r5_evidence_index.md` §10（补链后重传版）与 `artifacts/R9/r9_final_compare.json` 中。

## 3. 基线核对

本轮开始时 Drive 目录 149 个文件（R8 收尾的 149 个），与磁盘逐项比对：144 个 MATCH（未改动文件，未重传），5 个为 R9 改动文件（见 §2.1，其中 `relaypatch/relaypatch/verification/verifiers.py`、`relaypatch/tests/test_recovery.py`、`artifacts/R8/doc_cleanup_r8.md`、`artifacts/W14/release_decision.md`、`relaypatch/validation/package-check.json` 的磁盘版为 R9 新版，Drive 侧在基线时仍为 R8 版，MD5 不同为预期差异；R9 收尾改动后原位更新，见 §2.1；`artifacts/R1/review_package.md`、`tasks/progress.json`、`tasks/NEXT_ACTION.md` 与 `artifacts/R5/r5_evidence_index.md` 的磁盘版在基线时为 R8 收尾版，Drive 侧亦为收尾版，MD5 一致，R9 收尾改动后原位更新）。无基线外不一致。

## 4. 未上传的文件（有意排除）

- `artifacts/R9/r9_send_draft.md`：发送稿，只存磁盘（与 R5/R6/R7/R8 做法一致）；发送时以磁盘版为准。稿中 24 条 Drive 链接已逐条核对（与核对表逐字比对 + Drive 连接器当场复核文件 ID；发送时由主聊在云端浏览器逐个点开复核，见发送稿检查清单）。
- `artifacts/R9/r9_final_compare.json`：机器可读工作底表，随核对表备查（未上传）。
- `relaypatch/build/lib/relaypatch/report.py`：陈旧构建产物（R4 已排除），本轮亦不上传。
- 完整 transcript 全文：R4 定夺只传摘录（`artifacts/R4/scope_quotes_excerpt.txt`），不传全文。
- SQLite `-wal`/`-shm` 伴生文件：瞬时文件，不属于证据。

## 5. 说明

1. 本文件正文 §2 各行的 Drive 文件 ID 与 SHA256 全值以 `r9_final_compare.json` 与附录全量表为准（正文表格由底表逐项转录，已与底表逐行对过）。
2. 本文件上传后目录为 160 个文件；附录全量表为上传本文件前的 159 文件快照（159/159 MATCH）；本文件自身的上传核对（ID、MD5）记录在 `r5_evidence_index.md` §10 与 `r9_final_compare.json` 中。附录中 `r5_evidence_index.md` 一行为 §10 新增、补链前的版本（52,597 B，SHA256 `67ee636eea99219dde930bd9d482c0f0dbc39226138e4518d586658c41f25ad7`）；§10 新增后（含本文件补链）的最终版见总清单自身与 `r9_final_compare.json`。
3. R9 改动文件的磁盘 SHA 均与各工作员终报声明一致（`verifiers.py` `ee516f51…`、`test_recovery.py` `dfe6b63f…`、`release_decision.md` `d50bb580…`、`package-check.json` `0342e583…`、`doc_cleanup_r8.md` `9a4d0e1e…`、新 wheel `d33cf1b0…`），已逐项复核。
4. `artifacts/R9/release_candidate/negative_cases.json`、`config_check.json`、`savings_sweep.json` 三文件内容与 R5/R6/R7/R8 相同（SHA256 相同），但仍作为 R9 候选目录的独立文件新上传（Drive 文件 ID 不同），核对按 Drive 文件 ID 匹配，不按文件名匹配。
5. 同名文件说明：Drive 目录内同名文件各为独立文件，以 Drive 文件 ID 区分——`install_matrix.json`、`negative_cases.json`、`config_check.json`、`savings_sweep.json`、`manifest.json`、`relaypatch-0.0.1-py3-none-any.whl` 各有 R5、R6、R7、R8、R9 五个版本；`drive_sha_check.md` 有 R4、R5、R6、R7、R8、R9 六个版本。本轮核对一律按 Drive 文件 ID 匹配，不按文件名匹配。
6. 方法说明：本轮 Drive 一侧未用批量列表文件——基线与终核均逐文件 `files get` 取元数据（`id/name/md5Checksum/size/modifiedTime/webViewLink`），逐项与磁盘重算值比对；批量列表在中途因一次执行风险检查提示被弃用（相关输出文件已删除，未解析、未加载），核对改走逐文件路径完成，结论不受影响。

## 附录：Drive 全量核对表（最终快照，159 个文件，159/159 MATCH）

> 快照时间 2026-11-29 14:3x–14:4x GMT（全量重核后）。本文件尚未计入本表（其上传核对见 §5 第 2 条与 `r5_evidence_index.md` §10）。

| # | Drive 文件名 | Drive 大小 | Drive MD5 | Drive 修改时间 (UTC) | 磁盘路径 | 磁盘大小 | 磁盘 MD5 | 磁盘 SHA256 | 结论 |
|---:|---|---|---|---|---|---|---|---|---|
| 1 | 02_EXECUTION_PLAN.md | 26751 | `b999d7f59b5a…` | 2026-11-28T21:47:14.722Z | `02_EXECUTION_PLAN.md` | 26751 | `b999d7f59b5a…` | `eb4439f0c0b6…` | **MATCH** |
| 2 | 03_TECHNICAL_SPEC.md | 16747 | `99aa72418413…` | 2026-11-28T21:47:16.322Z | `03_TECHNICAL_SPEC.md` | 16747 | `99aa72418413…` | `64b2766eba76…` | **MATCH** |
| 3 | 04_EVALUATION_PROTOCOL.md | 12851 | `f799c5e51cd2…` | 2026-11-28T21:47:18.110Z | `04_EVALUATION_PROTOCOL.md` | 12851 | `f799c5e51cd2…` | `347cd46d0ae5…` | **MATCH** |
| 4 | 07_NATIVE_RESEARCH_PLAN.md | 20423 | `cfb5b4634275…` | 2026-11-28T21:47:19.813Z | `07_NATIVE_RESEARCH_PLAN.md` | 20423 | `cfb5b4634275…` | `31f3c2f2b9a0…` | **MATCH** |
| 5 | MANIFEST.sha256 | 9604 | `a8a9ab2f1478…` | 2026-11-28T21:47:23.591Z | `MANIFEST.sha256` | 9604 | `a8a9ab2f1478…` | `d03676156393…` | **MATCH** |
| 6 | NEXT_ACTION.md | 59295 | `2eb136ab9de6…` | 2026-11-29T14:32:07.783Z | `tasks/NEXT_ACTION.md` | 59295 | `2eb136ab9de6…` | `080fb3160aea…` | **MATCH** |
| 7 | README.md | 10734 | `866a3f8da39c…` | 2026-11-29T06:42:09.021Z | `relaypatch/README.md` | 10734 | `866a3f8da39c…` | `7a13fa41e33c…` | **MATCH** |
| 8 | adjudicator_fix.md | 10589 | `0aade3097c38…` | 2026-11-28T23:41:29.201Z | `artifacts/R3/adjudicator_fix.md` | 10589 | `0aade3097c38…` | `0087e17cb6d8…` | **MATCH** |
| 9 | attempt_ledger.csv | 311074 | `46ca9133b563…` | 2026-11-28T23:41:31.171Z | `artifacts/R3/attempt_ledger.csv` | 311074 | `46ca9133b563…` | `31da4916e58a…` | **MATCH** |
| 10 | attempt_reconciliation.md | 30247 | `1747da4e83b3…` | 2026-11-29T06:42:16.987Z | `artifacts/R3/attempt_reconciliation.md` | 30247 | `1747da4e83b3…` | `9f9521d8dde4…` | **MATCH** |
| 11 | attempt_reconciliation_summary.json | 4147 | `1ee79a239114…` | 2026-11-28T23:41:35.209Z | `artifacts/R3/attempt_reconciliation_summary.json` | 4147 | `1ee79a239114…` | `0ed852b10e18…` | **MATCH** |
| 12 | build_attempt_ledger.py | 18341 | `5fabbc608bcc…` | 2026-11-28T23:41:37.158Z | `artifacts/R3/build_attempt_ledger.py` | 18341 | `5fabbc608bcc…` | `c4f423a5ff4b…` | **MATCH** |
| 13 | capability_matrix.json | 6332 | `da80d0a2b60f…` | 2026-11-29T01:36:43.847Z | `artifacts/W14/capability_matrix.json` | 6332 | `da80d0a2b60f…` | `69cc3a6e68ad…` | **MATCH** |
| 14 | cluster_bootstrap.json | 7732 | `3c203f458fe0…` | 2026-11-28T23:41:38.715Z | `artifacts/R3/cluster_bootstrap.json` | 7732 | `3c203f458fe0…` | `2336f8d91f0f…` | **MATCH** |
| 15 | cluster_bootstrap.py | 8455 | `4a48311df12b…` | 2026-11-28T23:41:40.218Z | `artifacts/R3/cluster_bootstrap.py` | 8455 | `4a48311df12b…` | `9aa579fe65e5…` | **MATCH** |
| 16 | config_check.json | 305 | `54f47a4c36e9…` | 2026-11-29T06:42:56.106Z | `artifacts/R5/release_candidate/config_check.json` | 305 | `54f47a4c36e9…` | `3ed9fe4cc1e3…` | **MATCH** |
| 17 | config_check.json | 305 | `54f47a4c36e9…` | 2026-11-29T09:24:20.467Z | `artifacts/R6/release_candidate/config_check.json` | 305 | `54f47a4c36e9…` | `3ed9fe4cc1e3…` | **MATCH** |
| 18 | config_check.json | 305 | `54f47a4c36e9…` | 2026-11-29T11:17:15.566Z | `artifacts/R7/release_candidate/config_check.json` | 305 | `54f47a4c36e9…` | `3ed9fe4cc1e3…` | **MATCH** |
| 19 | config_check.json | 305 | `54f47a4c36e9…` | 2026-11-29T12:40:44.101Z | `artifacts/R8/release_candidate/config_check.json` | 305 | `54f47a4c36e9…` | `3ed9fe4cc1e3…` | **MATCH** |
| 20 | config_check.json | 305 | `54f47a4c36e9…` | 2026-11-29T14:26:48.816Z | `artifacts/R9/release_candidate/config_check.json` | 305 | `54f47a4c36e9…` | `3ed9fe4cc1e3…` | **MATCH** |
| 21 | consistency_sweep.md | 18898 | `d2c9171c4dab…` | 2026-11-29T01:47:14.446Z | `artifacts/R4/consistency_sweep.md` | 18898 | `d2c9171c4dab…` | `5c2c1bc04f30…` | **MATCH** |
| 22 | cost_interval.md | 47212 | `2e2f519790a4…` | 2026-11-29T09:23:52.849Z | `artifacts/R4/cost_interval.md` | 47212 | `2e2f519790a4…` | `bf525fb2d546…` | **MATCH** |
| 23 | cost_interval_r5.md | 25140 | `9144b835587d…` | 2026-11-29T06:42:43.927Z | `artifacts/R5/cost_interval_r5.md` | 25140 | `9144b835587d…` | `164ab0678ef5…` | **MATCH** |
| 24 | cost_recompute.json | 11007 | `0928089bcee9…` | 2026-11-29T01:37:49.494Z | `artifacts/R4/cost_recompute.json` | 11007 | `0928089bcee9…` | `55ee002e26eb…` | **MATCH** |
| 25 | cost_recompute2.json | 4544 | `9ec203aef97d…` | 2026-11-29T01:37:51.273Z | `artifacts/R4/cost_recompute2.json` | 4544 | `9ec203aef97d…` | `f188179fc635…` | **MATCH** |
| 26 | doc_cleanup_r8.md | 12880 | `9c07e1b32999…` | 2026-11-29T14:27:50.627Z | `artifacts/R8/doc_cleanup_r8.md` | 12880 | `9c07e1b32999…` | `9a4d0e1e7001…` | **MATCH** |
| 27 | drive_audit_r3.md | 34745 | `da3b9e4ea6a9…` | 2026-11-29T01:37:57.032Z | `artifacts/R4/drive_audit_r3.md` | 34745 | `da3b9e4ea6a9…` | `c10226af893b…` | **MATCH** |
| 28 | drive_sha_check.md | 28863 | `dbdf360cf154…` | 2026-11-29T01:51:06.674Z | `artifacts/R4/drive_sha_check.md` | 28863 | `dbdf360cf154…` | `3b6012579171…` | **MATCH** |
| 29 | drive_sha_check.md | 31925 | `45161e7ef313…` | 2026-11-29T06:56:10.865Z | `artifacts/R5/drive_sha_check.md` | 31925 | `45161e7ef313…` | `a38b2c63a1db…` | **MATCH** |
| 30 | drive_sha_check.md | 35401 | `726add1c7cd4…` | 2026-11-29T09:32:03.105Z | `artifacts/R6/drive_sha_check.md` | 35401 | `726add1c7cd4…` | `212bac135249…` | **MATCH** |
| 31 | drive_sha_check.md | 37677 | `7910b154cf17…` | 2026-11-29T11:25:56.144Z | `artifacts/R7/drive_sha_check.md` | 37677 | `7910b154cf17…` | `c4c48af2db3f…` | **MATCH** |
| 32 | drive_sha_check.md | 38360 | `38b60bcd9817…` | 2026-11-29T12:42:11.538Z | `artifacts/R8/drive_sha_check.md` | 38360 | `38b60bcd9817…` | `7af71815a27f…` | **MATCH** |
| 33 | evidence_a_frozen_docs.md | 8706 | `200d4e775a7e…` | 2026-11-28T21:46:24.390Z | `artifacts/R2/evidence_a_frozen_docs.md` | 8706 | `200d4e775a7e…` | `ee0b4f152bb9…` | **MATCH** |
| 34 | evidence_b_manifest.md | 26118 | `96e3f36061ff…` | 2026-11-28T21:46:26.136Z | `artifacts/R2/evidence_b_manifest.md` | 26118 | `96e3f36061ff…` | `d4e500654f01…` | **MATCH** |
| 35 | evidence_c_prereg_timeline.md | 27912 | `e6755a85cc61…` | 2026-11-28T21:46:27.988Z | `artifacts/R2/evidence_c_prereg_timeline.md` | 27912 | `e6755a85cc61…` | `11008ad11871…` | **MATCH** |
| 36 | evidence_d_raw_records.md | 3707 | `a7cfbd627c03…` | 2026-11-28T21:46:29.882Z | `artifacts/R2/evidence_d_raw_records.md` | 3707 | `a7cfbd627c03…` | `bd6c11fb4972…` | **MATCH** |
| 37 | evidence_f_reconciliation.md | 7999 | `28f0dc729780…` | 2026-11-28T21:50:59.781Z | `artifacts/R2/evidence_f_reconciliation.md` | 7999 | `28f0dc729780…` | `d1eefaa865b1…` | **MATCH** |
| 38 | evidence_g_source_map.md | 41967 | `5c1710524fdd…` | 2026-11-28T21:46:33.479Z | `artifacts/R2/evidence_g_source_map.md` | 41967 | `5c1710524fdd…` | `f9bda72b76bf…` | **MATCH** |
| 39 | evidence_h_w13.md | 17148 | `55948e0744b5…` | 2026-11-28T21:46:35.157Z | `artifacts/R2/evidence_h_w13.md` | 17148 | `55948e0744b5…` | `b09464daa7d7…` | **MATCH** |
| 40 | evidence_i_w14_secrets.md | 24461 | `7f8f4f7f3d84…` | 2026-11-28T21:46:36.859Z | `artifacts/R2/evidence_i_w14_secrets.md` | 24461 | `7f8f4f7f3d84…` | `c8b17a2d82aa…` | **MATCH** |
| 41 | gpt_r2_verdict.md | 7027 | `d43862becf88…` | 2026-11-29T01:37:41.994Z | `artifacts/R2/gpt_r2_verdict.md` | 7027 | `d43862becf88…` | `28e15b2aa2a1…` | **MATCH** |
| 42 | gpt_r3_verdict.md | 17745 | `f509c7f28927…` | 2026-11-29T01:37:43.931Z | `artifacts/R2/gpt_r3_verdict.md` | 17745 | `f509c7f28927…` | `27dfc0039368…` | **MATCH** |
| 43 | gpt_r4_verdict.md | 16343 | `5357f175a247…` | 2026-11-29T04:45:17.467Z | `artifacts/R2/gpt_r4_verdict.md` | 16343 | `5357f175a247…` | `71f7769fa7e7…` | **MATCH** |
| 44 | gpt_r5_verdict.md | 11632 | `8ad8bfbfcad9…` | 2026-11-29T07:39:32.190Z | `artifacts/R2/gpt_r5_verdict.md` | 11632 | `8ad8bfbfcad9…` | `85039e1ce96c…` | **MATCH** |
| 45 | gpt_r6_verdict.md | 10970 | `1ad03e6fdfab…` | 2026-11-29T11:16:22.734Z | `artifacts/R2/gpt_r6_verdict.md` | 10970 | `1ad03e6fdfab…` | `e65f1e636f81…` | **MATCH** |
| 46 | gpt_r7_verdict.md | 8166 | `3c6dcdcfe425…` | 2026-11-29T12:38:32.634Z | `artifacts/R2/gpt_r7_verdict.md` | 8166 | `3c6dcdcfe425…` | `97e54c0cc96a…` | **MATCH** |
| 47 | gpt_r8_verdict.md | 10935 | `9c4c185ef96a…` | 2026-11-29T14:26:58.986Z | `artifacts/R2/gpt_r8_verdict.md` | 10935 | `9c4c185ef96a…` | `6daee410d431…` | **MATCH** |
| 48 | install_matrix.json | 2398 | `cd71d02d5688…` | 2026-11-29T06:42:53.517Z | `artifacts/R5/release_candidate/install_matrix.json` | 2398 | `cd71d02d5688…` | `83a7490d08fd…` | **MATCH** |
| 49 | install_matrix.json | 2687 | `e81bb2ae4857…` | 2026-11-29T09:24:16.708Z | `artifacts/R6/release_candidate/install_matrix.json` | 2687 | `e81bb2ae4857…` | `73ad926a0313…` | **MATCH** |
| 50 | install_matrix.json | 2710 | `32f0a08cf7ae…` | 2026-11-29T11:17:11.947Z | `artifacts/R7/release_candidate/install_matrix.json` | 2710 | `32f0a08cf7ae…` | `862d54cf6474…` | **MATCH** |
| 51 | install_matrix.json | 2710 | `1b132ebae361…` | 2026-11-29T12:40:40.358Z | `artifacts/R8/release_candidate/install_matrix.json` | 2710 | `1b132ebae361…` | `8ad96950e7f6…` | **MATCH** |
| 52 | install_matrix.json | 2710 | `66a220cbf8ed…` | 2026-11-29T14:27:13.436Z | `artifacts/R9/release_candidate/install_matrix.json` | 2710 | `66a220cbf8ed…` | `e640a11772c8…` | **MATCH** |
| 53 | isolation_fix.md | 15534 | `8e2beef9c330…` | 2026-11-28T23:50:54.464Z | `artifacts/R3/isolation_fix.md` | 15534 | `8e2beef9c330…` | `715365e85d9f…` | **MATCH** |
| 54 | ledger_join_check.py | 2974 | `8cf0f564fe6e…` | 2026-11-28T21:47:30.948Z | `artifacts/W12/ledger_join_check.py` | 2974 | `8cf0f564fe6e…` | `c94da57d8a75…` | **MATCH** |
| 55 | live2_cost_note.md | 9399 | `c4ea70d5ff76…` | 2026-11-28T21:47:34.646Z | `artifacts/W12/live2_cost_note.md` | 9399 | `c4ea70d5ff76…` | `60d30530d686…` | **MATCH** |
| 56 | live2_costs.sqlite3 | 121647104 | `684122ac3a74…` | 2026-11-29T01:45:37.608Z | `artifacts/W12/live2_costs.sqlite3` | 121647104 | `684122ac3a74…` | `4b98473826cc…` | **MATCH** |
| 57 | live2_preregistration.json | 8274 | `6e852dbf6884…` | 2026-11-28T21:47:03.002Z | `artifacts/W12/live2_preregistration.json` | 8274 | `6e852dbf6884…` | `7cf4326cb4a8…` | **MATCH** |
| 58 | live2_run.json | 15823120 | `6aa0936e79f8…` | 2026-11-28T21:46:55.986Z | `artifacts/W12/results/live2_run.json` | 15823120 | `6aa0936e79f8…` | `38837b3be33f…` | **MATCH** |
| 59 | live2_runs.jsonl | 218968874 | `cfb4b792ef61…` | 2026-11-29T00:39:47.665Z | `artifacts/W12/results/live2_runs.jsonl` | 218968874 | `cfb4b792ef61…` | `924d6fa91a00…` | **MATCH** |
| 60 | live2_tasks.json | 6177232 | `f0ac377482ad…` | 2026-11-28T21:47:01.016Z | `artifacts/W12/live2_tasks.json` | 6177232 | `f0ac377482ad…` | `01a2b15ec51c…` | **MATCH** |
| 61 | live2_verdict.json | 2199 | `f5bf47042db6…` | 2026-11-28T21:46:47.620Z | `artifacts/W12/results/live2_verdict.json` | 2199 | `f5bf47042db6…` | `c95b688a543e…` | **MATCH** |
| 62 | live3.md | 36528 | `b09486f57b5f…` | 2026-11-29T09:23:48.736Z | `artifacts/W12/live3.md` | 36528 | `b09486f57b5f…` | `019b3ea6b3e3…` | **MATCH** |
| 63 | live3.md.pre-r3.bak | 6871 | `9602c39f25e2…` | 2026-11-28T23:41:41.992Z | `artifacts/R3/live3.md.pre-r3.bak` | 6871 | `9602c39f25e2…` | `3c342ddbc8c4…` | **MATCH** |
| 64 | live3_cost_note.md | 17553 | `660008b98708…` | 2026-11-29T01:37:20.885Z | `artifacts/W12/live3_cost_note.md` | 17553 | `660008b98708…` | `f2ca4cd45507…` | **MATCH** |
| 65 | live3_costs.sqlite3 | 206761984 | `ac6f4db9f22c…` | 2026-11-29T00:51:26.814Z | `artifacts/W12/live3_costs.sqlite3` | 206761984 | `ac6f4db9f22c…` | `a0708d046a98…` | **MATCH** |
| 66 | live3_preregistration.json | 13823 | `3e1c9a6e8d99…` | 2026-11-28T21:47:04.858Z | `artifacts/W12/live3_preregistration.json` | 13823 | `3e1c9a6e8d99…` | `24821d821c0b…` | **MATCH** |
| 67 | live3_run.json | 5743812 | `7e1726a1846b…` | 2026-11-29T01:36:35.251Z | `artifacts/W12/results/live3_run.json` | 5743812 | `7e1726a1846b…` | `2c47f9b3ae49…` | **MATCH** |
| 68 | live3_run.json.pre-r3.bak | 5743514 | `12ba40d8dc8f…` | 2026-11-28T23:41:45.161Z | `artifacts/R3/live3_run.json.pre-r3.bak` | 5743514 | `12ba40d8dc8f…` | `60e8716f515b…` | **MATCH** |
| 69 | live3_runs.jsonl | 636399015 | `d6e7c74bcceb…` | 2026-11-29T00:42:09.596Z | `artifacts/W12/results/live3_runs.jsonl` | 636399015 | `d6e7c74bcceb…` | `3da20852700f…` | **MATCH** |
| 70 | live3_verdict.json | 3694 | `8d06f0fa2103…` | 2026-11-29T01:36:39.842Z | `artifacts/W12/results/live3_verdict.json` | 3694 | `8d06f0fa2103…` | `8957569f7138…` | **MATCH** |
| 71 | live3_verdict.json.pre-r3.bak | 3278 | `3187e8cbda5e…` | 2026-11-28T23:41:46.910Z | `artifacts/R3/live3_verdict.json.pre-r3.bak` | 3278 | `3187e8cbda5e…` | `b89257fa90a1…` | **MATCH** |
| 72 | live_probe_exemption.md | 12817 | `352266c512eb…` | 2026-11-29T09:24:11.087Z | `artifacts/R6/live_probe_exemption.md` | 12817 | `352266c512eb…` | `5a7f0dd2f701…` | **MATCH** |
| 73 | make_capability_matrix.py | 6312 | `3a05b091561a…` | 2026-11-29T01:37:27.510Z | `artifacts/W14/make_capability_matrix.py` | 6312 | `3a05b091561a…` | `4861809322da…` | **MATCH** |
| 74 | make_live2_results.py | 44898 | `492c59fb80f1…` | 2026-11-28T21:47:29.240Z | `artifacts/W12/make_live2_results.py` | 44898 | `492c59fb80f1…` | `550e9bda5bab…` | **MATCH** |
| 75 | make_live3_results.py | 66967 | `b7b22a594f06…` | 2026-11-29T01:36:28.666Z | `artifacts/W12/make_live3_results.py` | 66967 | `b7b22a594f06…` | `77f48658d4e4…` | **MATCH** |
| 76 | make_live3_results.py.pre-r3.bak | 63512 | `665d780d2b3c…` | 2026-11-28T23:41:49.257Z | `artifacts/R3/make_live3_results.py.pre-r3.bak` | 63512 | `665d780d2b3c…` | `275ef98a04d2…` | **MATCH** |
| 77 | manifest.json | 1451 | `c90973232c6f…` | 2026-11-29T06:42:52.071Z | `artifacts/R5/release_candidate/manifest.json` | 1451 | `c90973232c6f…` | `cd1cb0b3d5ef…` | **MATCH** |
| 78 | manifest.json | 2332 | `81169e99dc44…` | 2026-11-29T09:31:56.504Z | `artifacts/R6/release_candidate/manifest.json` | 2332 | `81169e99dc44…` | `226f2012fab4…` | **MATCH** |
| 79 | manifest.json | 2375 | `83d3c42f75f7…` | 2026-11-29T11:17:19.061Z | `artifacts/R7/release_candidate/manifest.json` | 2375 | `83d3c42f75f7…` | `fcb479c1e222…` | **MATCH** |
| 80 | manifest.json | 3484 | `2a61138e3a49…` | 2026-11-29T12:40:47.782Z | `artifacts/R8/release_candidate/manifest.json` | 3484 | `2a61138e3a49…` | `739576b86676…` | **MATCH** |
| 81 | manifest.json | 3735 | `92c79e5def10…` | 2026-11-29T14:27:10.395Z | `artifacts/R9/release_candidate/manifest.json` | 3735 | `92c79e5def10…` | `3f3990272ab8…` | **MATCH** |
| 82 | negative_cases.json | 1267 | `6eeae1569503…` | 2026-11-29T06:42:54.776Z | `artifacts/R5/release_candidate/negative_cases.json` | 1267 | `6eeae1569503…` | `e16172717a9e…` | **MATCH** |
| 83 | negative_cases.json | 1267 | `6eeae1569503…` | 2026-11-29T09:24:18.489Z | `artifacts/R6/release_candidate/negative_cases.json` | 1267 | `6eeae1569503…` | `e16172717a9e…` | **MATCH** |
| 84 | negative_cases.json | 1267 | `6eeae1569503…` | 2026-11-29T11:17:13.801Z | `artifacts/R7/release_candidate/negative_cases.json` | 1267 | `6eeae1569503…` | `e16172717a9e…` | **MATCH** |
| 85 | negative_cases.json | 1267 | `6eeae1569503…` | 2026-11-29T12:40:42.421Z | `artifacts/R8/release_candidate/negative_cases.json` | 1267 | `6eeae1569503…` | `e16172717a9e…` | **MATCH** |
| 86 | negative_cases.json | 1267 | `6eeae1569503…` | 2026-11-29T14:27:16.811Z | `artifacts/R9/release_candidate/negative_cases.json` | 1267 | `6eeae1569503…` | `e16172717a9e…` | **MATCH** |
| 87 | p1_r6_01_fix.md | 18534 | `d8120be2a5f0…` | 2026-11-29T11:17:02.874Z | `artifacts/R7/p1_r6_01_fix.md` | 18534 | `d8120be2a5f0…` | `63d3ea02922d…` | **MATCH** |
| 88 | p1_r7_01_fix.md | 26940 | `8f07b97ba52e…` | 2026-11-29T12:40:32.948Z | `artifacts/R8/p1_r7_01_fix.md` | 26940 | `8f07b97ba52e…` | `029beea9f0c4…` | **MATCH** |
| 89 | p1_r8_01_fix.md | 25499 | `312c699d8006…` | 2026-11-29T14:27:01.856Z | `artifacts/R9/p1_r8_01_fix.md` | 25499 | `312c699d8006…` | `474263baaed3…` | **MATCH** |
| 90 | p1_r8_02_fix.md | 35693 | `6c03e947a976…` | 2026-11-29T14:27:04.799Z | `artifacts/R9/p1_r8_02_fix.md` | 35693 | `6c03e947a976…` | `59c534d363b5…` | **MATCH** |
| 91 | p2_corrections.md | 6933 | `27d3243aa0d2…` | 2026-11-28T21:54:17.081Z | `artifacts/R2/p2_corrections.md` | 6933 | `27d3243aa0d2…` | `238d92388167…` | **MATCH** |
| 92 | p2_r4_01_fix.md | 18586 | `a02016acb2f0…` | 2026-11-29T06:42:45.476Z | `artifacts/R5/p2_r4_01_fix.md` | 18586 | `a02016acb2f0…` | `fd27e5326e7a…` | **MATCH** |
| 93 | p2_r5_01_fix.md | 17907 | `7f3f73e842cf…` | 2026-11-29T09:24:09.202Z | `artifacts/R6/p2_r5_01_fix.md` | 17907 | `7f3f73e842cf…` | `1b53eb6ace03…` | **MATCH** |
| 94 | p2_r6_02_fix.md | 36529 | `582862c5d518…` | 2026-11-29T11:17:04.695Z | `artifacts/R7/p2_r6_02_fix.md` | 36529 | `582862c5d518…` | `6838211e375b…` | **MATCH** |
| 95 | p2_recheck.json | 6306 | `ce12f981d297…` | 2026-11-28T21:46:22.772Z | `artifacts/R2/p2_recheck.json` | 6306 | `ce12f981d297…` | `befb294c9c7c…` | **MATCH** |
| 96 | package-check.json | 1388 | `320d1a153476…` | 2026-11-29T14:27:33.304Z | `relaypatch/validation/package-check.json` | 1388 | `320d1a153476…` | `0342e583180e…` | **MATCH** |
| 97 | progress.json | 46728 | `e2afbd7a2d51…` | 2026-11-29T14:32:02.368Z | `tasks/progress.json` | 46728 | `e2afbd7a2d51…` | `c40399d7f001…` | **MATCH** |
| 98 | r2_evidence_index.md | 16501 | `34737df5dbe8…` | 2026-11-28T21:54:20.477Z | `artifacts/R2/r2_evidence_index.md` | 16501 | `34737df5dbe8…` | `09eeee07fb5b…` | **MATCH** |
| 99 | r3_evidence_index.md | 16922 | `29ba7ff76876…` | 2026-11-28T23:54:26.617Z | `artifacts/R3/r3_evidence_index.md` | 16922 | `29ba7ff76876…` | `d858819912f9…` | **MATCH** |
| 100 | r3_send_draft.md | 7720 | `e1dbc6ca072b…` | 2026-11-28T23:45:50.512Z | `artifacts/R3/r3_send_draft.md` | 7720 | `e1dbc6ca072b…` | `cec2cdb54129…` | **MATCH** |
| 101 | r4_evidence_index.md | 28987 | `d9a03fda6f41…` | 2026-11-29T06:42:20.664Z | `artifacts/R4/r4_evidence_index.md` | 28987 | `d9a03fda6f41…` | `8dfad31cc326…` | **MATCH** |
| 102 | r5_evidence_index.md | 52597 | `2f76af7d72f1…` | 2026-11-29T14:32:13.326Z | `artifacts/R5/r5_evidence_index.md` | 52597 | `2f76af7d72f1…` | `67ee636eea99…` | **MATCH** |
| 103 | recompute_cost_interval.py | 19932 | `ffcc13ca9cb5…` | 2026-11-29T01:37:58.894Z | `artifacts/R4/recompute_cost_interval.py` | 19932 | `ffcc13ca9cb5…` | `576099716e12…` | **MATCH** |
| 104 | recompute_cost_interval2.py | 9719 | `073d7b4a6435…` | 2026-11-29T01:38:01.047Z | `artifacts/R4/recompute_cost_interval2.py` | 9719 | `073d7b4a6435…` | `e3c503ae43a1…` | **MATCH** |
| 105 | recompute_stratified.py | 20892 | `06baa0f39565…` | 2026-11-28T23:41:51.397Z | `artifacts/R3/recompute_stratified.py` | 20892 | `06baa0f39565…` | `1a8d52b210e5…` | **MATCH** |
| 106 | recompute_supplement.py | 6336 | `3c3660ee5d44…` | 2026-11-28T23:41:53.547Z | `artifacts/R3/recompute_supplement.py` | 6336 | `3c3660ee5d44…` | `c1dc20516d18…` | **MATCH** |
| 107 | reconciliation_check.py | 3168 | `9dd251a860ca…` | 2026-11-28T21:50:49.300Z | `artifacts/W12/reconciliation_check.py` | 3168 | `9dd251a860ca…` | `21f1ec229cbb…` | **MATCH** |
| 108 | relaypatch-0.0.1-py3-none-any.whl | 124292 | `ecaf9c945525…` | 2026-11-29T06:42:50.800Z | `artifacts/R5/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | 124292 | `ecaf9c945525…` | `6e1f579a63f7…` | **MATCH** |
| 109 | relaypatch-0.0.1-py3-none-any.whl | 125927 | `8942eae2d10f…` | 2026-11-29T09:24:14.813Z | `artifacts/R6/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | 125927 | `8942eae2d10f…` | `f6cb106ad092…` | **MATCH** |
| 110 | relaypatch-0.0.1-py3-none-any.whl | 127932 | `70645bf243ce…` | 2026-11-29T11:17:10.393Z | `artifacts/R7/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | 127932 | `70645bf243ce…` | `2887c2531709…` | **MATCH** |
| 111 | relaypatch-0.0.1-py3-none-any.whl | 133312 | `c162f9d9cea5…` | 2026-11-29T12:40:38.746Z | `artifacts/R8/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | 133312 | `c162f9d9cea5…` | `6e865d4de275…` | **MATCH** |
| 112 | relaypatch-0.0.1-py3-none-any.whl | 139415 | `464f3d4c2dfd…` | 2026-11-29T14:27:22.829Z | `artifacts/R9/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | 139415 | `464f3d4c2dfd…` | `d33cf1b08346…` | **MATCH** |
| 113 | relaypatch-r1-source.zip | 8918219 | `eb1679fcc1c7…` | 2026-11-28T21:47:38.249Z | `/home/hatch/workspace/relaypatch-r1-review/relaypatch-r1-source.zip` | 8918219 | `eb1679fcc1c7…` | `04aacb10364b…` | **MATCH** |
| 114 | release_acceptance.md | 13909 | `b1128578a631…` | 2026-11-29T06:42:49.501Z | `artifacts/R5/release_acceptance.md` | 13909 | `b1128578a631…` | `46c0796ade63…` | **MATCH** |
| 115 | release_acceptance.md | 16670 | `8c7f64c94ee6…` | 2026-11-29T09:31:59.679Z | `artifacts/R6/release_acceptance.md` | 16670 | `8c7f64c94ee6…` | `5fc712e61075…` | **MATCH** |
| 116 | release_acceptance.md | 21487 | `b62c4e674850…` | 2026-11-29T11:17:08.658Z | `artifacts/R7/release_acceptance.md` | 21487 | `b62c4e674850…` | `447cbaaec288…` | **MATCH** |
| 117 | release_acceptance.md | 25508 | `2b31f8e9bd19…` | 2026-11-29T12:40:36.801Z | `artifacts/R8/release_acceptance.md` | 25508 | `2b31f8e9bd19…` | `c599e7579ba6…` | **MATCH** |
| 118 | release_acceptance.md | 26290 | `121c1caac550…` | 2026-11-29T14:27:07.603Z | `artifacts/R9/release_acceptance.md` | 26290 | `121c1caac550…` | `909855d53ba0…` | **MATCH** |
| 119 | release_decision.md | 32160 | `0ade10ba5743…` | 2026-11-29T14:27:56.037Z | `artifacts/W14/release_decision.md` | 32160 | `0ade10ba5743…` | `d50bb5807ece…` | **MATCH** |
| 120 | report.html | 29271 | `e755951fe048…` | 2026-11-29T09:23:29.303Z | `relaypatch/examples/report.html` | 29271 | `e755951fe048…` | `1fd5393f5eb1…` | **MATCH** |
| 121 | report.json | 36310 | `4e9c31d7d3ee…` | 2026-11-29T09:23:25.703Z | `artifacts/W13/report.json` | 36310 | `4e9c31d7d3ee…` | `8a8114d3f687…` | **MATCH** |
| 122 | report.py | 56763 | `f517b5718b8e…` | 2026-11-29T09:23:21.856Z | `relaypatch/relaypatch/report.py` | 56763 | `f517b5718b8e…` | `9463bdd51c95…` | **MATCH** |
| 123 | report_validation.json | 3141 | `4fff12f42be4…` | 2026-11-29T12:40:18.173Z | `artifacts/W13/report_validation.json` | 3141 | `4fff12f42be4…` | `3e61b3cc2d01…` | **MATCH** |
| 124 | required_material.md | 36388 | `1ccf9dbdb6d3…` | 2026-11-28T23:41:55.578Z | `artifacts/R3/required_material.md` | 36388 | `1ccf9dbdb6d3…` | `88522fd8a628…` | **MATCH** |
| 125 | rerun_r3.stderr | 0 | `d41d8cd98f00…` | 2026-11-28T23:41:57.689Z | `artifacts/R3/rerun_r3.stderr` | 0 | `d41d8cd98f00…` | `e3b0c44298fc…` | **MATCH** |
| 126 | rerun_r3.stdout | 182 | `d5119130cbfc…` | 2026-11-28T23:41:59.463Z | `artifacts/R3/rerun_r3.stdout` | 182 | `d5119130cbfc…` | `f321f5e6ecf8…` | **MATCH** |
| 127 | review_package.md | 105348 | `bf1106ffe6b9…` | 2026-11-29T14:31:56.660Z | `artifacts/R1/review_package.md` | 105348 | `bf1106ffe6b9…` | `b51549e1ce58…` | **MATCH** |
| 128 | savings_sweep.json | 2152 | `bcd51281ea38…` | 2026-11-29T06:42:57.550Z | `artifacts/R5/release_candidate/savings_sweep.json` | 2152 | `bcd51281ea38…` | `c7f1099f243a…` | **MATCH** |
| 129 | savings_sweep.json | 2152 | `c78c3aceb1c0…` | 2026-11-29T09:24:22.241Z | `artifacts/R6/release_candidate/savings_sweep.json` | 2152 | `c78c3aceb1c0…` | `5a000668d8b2…` | **MATCH** |
| 130 | savings_sweep.json | 2152 | `c78c3aceb1c0…` | 2026-11-29T11:17:17.348Z | `artifacts/R7/release_candidate/savings_sweep.json` | 2152 | `c78c3aceb1c0…` | `5a000668d8b2…` | **MATCH** |
| 131 | savings_sweep.json | 2152 | `c78c3aceb1c0…` | 2026-11-29T12:40:45.987Z | `artifacts/R8/release_candidate/savings_sweep.json` | 2152 | `c78c3aceb1c0…` | `5a000668d8b2…` | **MATCH** |
| 132 | savings_sweep.json | 2152 | `c78c3aceb1c0…` | 2026-11-29T14:27:19.883Z | `artifacts/R9/release_candidate/savings_sweep.json` | 2152 | `c78c3aceb1c0…` | `5a000668d8b2…` | **MATCH** |
| 133 | scope_authorization.md | 29404 | `bfe2fdc895a4…` | 2026-11-29T01:37:16.422Z | `artifacts/R3/scope_authorization.md` | 29404 | `bfe2fdc895a4…` | `c92e330d8467…` | **MATCH** |
| 134 | scope_quotes_excerpt.txt | 6680 | `2cae91c0895b…` | 2026-11-29T01:37:55.018Z | `artifacts/R4/scope_quotes_excerpt.txt` | 6680 | `2cae91c0895b…` | `fedcc703ee3d…` | **MATCH** |
| 135 | seed_sensitivity.py | 1855 | `4e5623612d02…` | 2026-11-28T23:42:03.027Z | `artifacts/R3/seed_sensitivity.py` | 1855 | `4e5623612d02…` | `0728f67f2239…` | **MATCH** |
| 136 | sensitivity.json | 8728 | `b26498904ae4…` | 2026-11-28T21:46:20.865Z | `artifacts/R2/sensitivity.json` | 8728 | `b26498904ae4…` | `b774a0f844a2…` | **MATCH** |
| 137 | sensitivity.md | 6160 | `8d53bcda696f…` | 2026-11-28T21:46:18.931Z | `artifacts/R2/sensitivity.md` | 6160 | `8d53bcda696f…` | `cfc62c52aa55…` | **MATCH** |
| 138 | stratified_recompute.json | 30134 | `762bdaa4cfa5…` | 2026-11-28T23:42:04.733Z | `artifacts/R3/stratified_recompute.json` | 30134 | `762bdaa4cfa5…` | `e4755c00bbbd…` | **MATCH** |
| 139 | stratified_supplement.json | 3650 | `1e5a61e93402…` | 2026-11-28T23:42:06.175Z | `artifacts/R3/stratified_supplement.json` | 3650 | `1e5a61e93402…` | `8d457efa79c0…` | **MATCH** |
| 140 | template_split.md | 27044 | `b25ac260e2ec…` | 2026-11-28T23:42:08.075Z | `artifacts/R3/template_split.md` | 27044 | `b25ac260e2ec…` | `54b3f75872b3…` | **MATCH** |
| 141 | template_stats.py | 3665 | `21a1cb9cf5b8…` | 2026-11-28T23:42:09.829Z | `artifacts/R3/template_stats.py` | 3665 | `21a1cb9cf5b8…` | `3bd2a5d85496…` | **MATCH** |
| 142 | template_table.json | 4862 | `e0115010d633…` | 2026-11-28T23:42:11.696Z | `artifacts/R3/template_table.json` | 4862 | `e0115010d633…` | `42d60a905c2c…` | **MATCH** |
| 143 | test_live3_adjudicator.py | 5780 | `bb26affef749…` | 2026-11-29T01:37:38.174Z | `relaypatch/tests/test_live3_adjudicator.py` | 5780 | `bb26affef749…` | `4814baffb714…` | **MATCH** |
| 144 | test_recovery.py | 106583 | `2d72441edec2…` | 2026-11-29T14:27:45.514Z | `relaypatch/tests/test_recovery.py` | 106583 | `2d72441edec2…` | `dfe6b63f11b8…` | **MATCH** |
| 145 | test_report.py | 26220 | `2408b6f441b6…` | 2026-11-29T11:16:37.748Z | `relaypatch/tests/test_report.py` | 26220 | `2408b6f441b6…` | `9477bbf97e15…` | **MATCH** |
| 146 | tests_adjudicator.log | 1128 | `caebe503e436…` | 2026-11-28T23:42:13.552Z | `artifacts/R3/tests_adjudicator.log` | 1128 | `caebe503e436…` | `6add9503f77c…` | **MATCH** |
| 147 | tests_python3.12.log | 14114 | `58f1f6833f31…` | 2026-11-28T23:42:15.229Z | `artifacts/R3/tests_python3.12.log` | 14114 | `58f1f6833f31…` | `d8c2394dc381…` | **MATCH** |
| 148 | tests_python3.log | 14112 | `af58554d2a01…` | 2026-11-28T23:42:16.916Z | `artifacts/R3/tests_python3.log` | 14112 | `af58554d2a01…` | `585623c26ee8…` | **MATCH** |
| 149 | validate_report.py | 25615 | `d0acc5cc2a90…` | 2026-11-29T12:40:05.852Z | `artifacts/W13/validate_report.py` | 25615 | `d0acc5cc2a90…` | `3dd5bd6e780d…` | **MATCH** |
| 150 | verification.md | 4604 | `e6e0207fa436…` | 2026-11-29T01:37:33.874Z | `artifacts/W11/verification.md` | 4604 | `e6e0207fa436…` | `842e0acb6689…` | **MATCH** |
| 151 | verifiers.py | 105679 | `5b7933a8d13c…` | 2026-11-29T14:27:40.463Z | `relaypatch/relaypatch/verification/verifiers.py` | 105679 | `5b7933a8d13c…` | `ee516f51326a…` | **MATCH** |
| 152 | verifiers_wording_patch.md | 19378 | `c585258f4e0a…` | 2026-11-29T11:17:06.699Z | `artifacts/R7/verifiers_wording_patch.md` | 19378 | `c585258f4e0a…` | `f5281afd916b…` | **MATCH** |
| 153 | verify_g3.py | 3996 | `467adb7caf29…` | 2026-11-29T01:37:53.082Z | `artifacts/R4/verify_g3.py` | 3996 | `467adb7caf29…` | `7dd679054a8e…` | **MATCH** |
| 154 | verify_rerun.py | 4692 | `3c9ec0b17029…` | 2026-11-28T23:42:18.761Z | `artifacts/R3/verify_rerun.py` | 4692 | `3c9ec0b17029…` | `be03bdb1d357…` | **MATCH** |
| 155 | w11_degraded_fix.md | 17516 | `2fd4afefbe20…` | 2026-11-29T09:24:07.608Z | `artifacts/R6/w11_degraded_fix.md` | 17516 | `2fd4afefbe20…` | `d41fb97c0215…` | **MATCH** |
| 156 | w11_execution_safety.md | 23958 | `7eaf6c592b29…` | 2026-11-29T06:42:46.844Z | `artifacts/R5/w11_execution_safety.md` | 23958 | `7eaf6c592b29…` | `95f62c111166…` | **MATCH** |
| 157 | w11_sandbox.md | 11996 | `25526bd9b942…` | 2026-11-29T01:37:45.657Z | `artifacts/R4/w11_sandbox.md` | 11996 | `25526bd9b942…` | `68aa79216459…` | **MATCH** |
| 158 | w11_status_update.md | 14118 | `bb0f0af10147…` | 2026-11-29T06:42:48.382Z | `artifacts/R5/w11_status_update.md` | 14118 | `bb0f0af10147…` | `a17870e8a4fc…` | **MATCH** |
| 159 | work_packages.json | 53596 | `7e622bc81ddd…` | 2026-11-28T21:47:25.588Z | `tasks/work_packages.json` | 53596 | `7e622bc81ddd…` | `7616705584b6…` | **MATCH** |
