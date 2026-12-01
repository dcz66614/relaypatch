# RelayPatch R6 — Drive SHA 最终核对表（drive_sha_check.md）

- 核对员：Worker E（同步 + R6 发送稿），RelayPatch R6。
- 核对时间：2026-11-29 09:21–09:3x GMT。全部离线、零模型调用；未重跑 244,980 次调用。
- 方法：磁盘 SHA256/MD5/大小全部从原始文件重算（基线为 `artifacts/R5/r5_final_compare.json` 的 112 行 + `gpt_r5_verdict.md` + R5 核对表 + 本文件清单自身，共 115 文件基线；R6 改动文件按当前磁盘重算）；Drive 一侧取连接器 `files list` 的 `md5Checksum` + `size`（与 `files get` 逐项复核一致）。MD5 与大小同时一致即判定字节一致。上传后逐项核对；最后全量重核一次。
- Drive 归档目录：**RelayPatch-R1-R2-evidence** — https://drive.google.com/drive/folders/1O3wiWVKj9RhyGD19lyElv6quroHVuL0j
- 底表：`artifacts/R6/r6_final_compare.json`（最终全量核对机器可读底表，126 文件）、`artifacts/R6/r6_drive_list_final.json`（最终 Drive 原始返回，备查，未上传）、`artifacts/R6/r6_upload_log.json`（26 项上传逐项核对记录，备查，未上传）。

## 1. 结论

- 本轮操作：**14 个原位更新（§2.1）+ 总清单原位更新 1 个（`r5_evidence_index.md`，见 §2.1 注）+ 11 个新上传 = 26 项，逐项核对全部一致（26/26）**；另 `gpt_r5_verdict.md`（收尾已上传）核对一致，未重传。
- 最终全量重核：Drive 目录 **126 个文件，126 个 MATCH，0 个 MISMATCH，0 个缺失，0 个多余文件**。本文件上传前快照为 125 文件（125/125 MATCH，见附录）；本文件上传后为 126 个文件（本文件自身的上传核对记录在 `artifacts/R5/r5_evidence_index.md` §7 附录与 `r6_final_compare.json` 中）。
- 新 wheel（`artifacts/R6/release_candidate/relaypatch-0.0.1-py3-none-any.whl`，125,927 B）上传后核对 SHA256 `f6cb106ad092c75fb5f46455d73e5ff06e30353fd625fa2871c89a190fb376aa`，与磁盘一致。
- R5 收尾的 115 文件中未改动的 100 个文件本轮未重传，逐项核对仍为 MATCH（含 4 个约 1.18 GB 原始文件：`live2_runs.jsonl`、`live3_runs.jsonl`、`live2_costs.sqlite3`、`live3_costs.sqlite3`）。
- 冻结未动（磁盘重算确认）：`artifacts/W12/results/live3_run.json` SHA256 `2c47f9b3ae4937cac25ff5290c355d86798423ae7009026e10b93ee8bf5409aa`；`artifacts/W12/make_live3_results.py` SHA256 `77f48658d4e42651a8f7e2e6be97cab5d2dac0f5947c06918a0525094e14a180`；根 `MANIFEST.sha256` SHA256 `d03676156393ae2829108402209f328672046ca079a685bd9b3da087c6a58645`。旧 wheel 未动：W14 两份 `a0c54013…`（103,662 B）、R5 一份 `6e1f579a…`（124,292 B，现 SUPERSEDED）。

## 2. 本轮操作逐项结果

### 2.1 原位更新（`files update`，ID/链接不变）——14 个，全部 MATCH

| 磁盘路径 | Drive 文件名 | Drive 文件 ID | 磁盘 SHA256 | 核对 |
|---|---|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | `verifiers.py` | `1RTm8NrRnZFzKwzbDgc7WJjS9IziQP1J6` | `25e0e21c9756537faf991fa4bddcc20f6ead37c0f380b32d1af18aa30287a8aa` | MATCH |
| `relaypatch/tests/test_recovery.py` | `test_recovery.py` | `1xtg_z_V2p5dQbC-QYGV-DY3pMXoyyvRG` | `1b22ab148334225595e320857f4b3dca508947fb2e6cb1195846faab9aadc7d7` | MATCH |
| `relaypatch/relaypatch/report.py` | `report.py` | `14iNc7GYPwyrOuqWyEU3gi0sGtosqNNMc` | `9463bdd51c952f7595a69d0f03b7be42a206341ae83813df8cad407778f49d2a` | MATCH |
| `artifacts/W13/report.json` | `report.json` | `1dIxg_uinR05X46Ui3O9HweiGVWo7Xd3W` | `8a8114d3f687e4ffb9932d56a6eb9fbc58149182f00ac82056a03fd4bf46250c` | MATCH |
| `relaypatch/examples/report.html` | `report.html` | `1bmdVyFuXn4p8dZGHHX_QpJeGce5cO_LG` | `1fd5393f5eb18335999a35084d66da2146b59d112b8ec1339c08f11876fcd609` | MATCH |
| `artifacts/W13/validate_report.py` | `validate_report.py` | `1TjXLczxQw15AGWDffNZkoNTIQ30cdxWL` | `9fca094cfd4c249ef5b97402aeefd2364e1e01570c4640628324ef615178d640` | MATCH |
| `relaypatch/tests/test_report.py` | `test_report.py` | `15dxMy-CaRvEQjnnTlOjV0BiXjsQzw35c` | `d55c952de1f2b91670647096ba7c65a2fde1031869d5233342eba9c3d4d95e46` | MATCH |
| `artifacts/W13/report_validation.json` | `report_validation.json` | `1Jdw9z5DuX_XdFH-j8o4JvTN7MmUmMnre` | `459e4ddc2f8c9b24fab47d9adf8c0012d48d2ef0a78702874de34ffb423a7734` | MATCH |
| `relaypatch/validation/package-check.json` | `package-check.json` | `1ajFpHUfj87E1RfeKrpx0mYODpY5P_Z_S` | `29a8feac4b6bf1c675ee80bfebbbfebcaf94370649cf6c5eca5fe9a9ee5b816a` | MATCH |
| `artifacts/W12/live3.md` | `live3.md` | `1EtWl5dz1GWXPWL0J53ZsVuPr6rn5-xqQ` | `019b3ea6b3e3ce93fa38981c050eeb40200baa98b156a5d1771195dd079912ee` | MATCH |
| `artifacts/R4/cost_interval.md` | `cost_interval.md` | `10qBik-Zf9gdj3OXt9V_ImrxkHsMZGCwm` | `bf525fb2d546fc245aa30c1ac76f1462748012dea9dfa3118f403620d89a8082` | MATCH |
| `artifacts/R1/review_package.md` | `review_package.md` | `1NSXkUo4DWJjwS20kFKCQBkF6CPOk4i2C` | `e75fd0cf8124f21d8653ec1a2a74e41de58a93dd9293cb09b8cb115aa82a0838` | MATCH |
| `tasks/progress.json` | `progress.json` | `1CjK5tU6r1RxrHoh7obkVkjbgMvpJtV5w` | `fb5ab9d89a2eab46646a04451ab60557d03c1223977ac3fe8da4c02823211539` | MATCH |
| `tasks/NEXT_ACTION.md` | `NEXT_ACTION.md` | `1Sj2FiukF5LoxffkK1lVlMFRdOojrtrQQ` | `3f12233ae38266b2e3d7dc564cdd9fe3ef13bf3d948e5d69d9dacc134417daf4` | MATCH |

注：`artifacts/R5/r5_evidence_index.md`（§7 新增后的版本，SHA256 `16accbafaa855eef069ca396a97f909972148b4adace3ccd86352c0c935142fc`，29,375 B）亦已原位更新到同一 Drive 文件 ID `1aEg9-jI1Vtel5-SZ_pDKcKtkPGmcqWq7` 并核对一致（Drive MD5 `94e38effebdfae4612a86f11bc35c152`）。上传本文件后，`r5_evidence_index.md` §7 的 `drive_sha_check.md` 行补链，该文件再原位重传一次（补链后重传版，Drive MD5 已核对，见 `r5_evidence_index.md` §7 与 `r6_final_compare.json`）；本文件正文不因总清单的补链重传而改变。

### 2.2 新上传（`+upload`）——11 个（含本文件），全部 MATCH

| 磁盘路径 | Drive 文件名 | Drive 文件 ID | 磁盘 SHA256 | 核对 |
|---|---|---|---|---|
| `artifacts/R6/w11_degraded_fix.md` | `w11_degraded_fix.md` | `1FuIyfeu_cRuxbYa_jqSKMEc4dEVOfcqe` | `d41fb97c02153f804c6a0f6683a2151adec3438a19e09475507e9e047b198a81` | MATCH |
| `artifacts/R6/p2_r5_01_fix.md` | `p2_r5_01_fix.md` | `1fDOHJQ-YFilQQD3T29HzTlV-Rzm_yvAi` | `1b53eb6ace03f15f841795d66a809e7da0746423e8b8f4a5c8f7a7c7d9f79aca` | MATCH |
| `artifacts/R6/live_probe_exemption.md` | `live_probe_exemption.md` | `1SS-0xXIo0yadUzODjtkP5MPK5wrFu5s7` | `5a7f0dd2f701b7e2a037fdc2390da559d4c5610e63395eb122240dd2f9db6438` | MATCH |
| `artifacts/R6/release_acceptance.md` | `release_acceptance.md` | `12nsXPg1xjT28ysGSTI1d2bvr3CLy1UxP` | `5fc712e61075fb2dcd3ccc8b74c8754552eb95357e7dbe82aefcf2360fc69743` | MATCH |
| `artifacts/R6/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `relaypatch-0.0.1-py3-none-any.whl` | `19gPt5Rxr4Y2FEAOh6ZUNSJ2J-g-Gy8AK` | `f6cb106ad092c75fb5f46455d73e5ff06e30353fd625fa2871c89a190fb376aa` | MATCH |
| `artifacts/R6/release_candidate/install_matrix.json` | `install_matrix.json` | `1CcWxJQrVUBIO83yuySUtrgsuh5ZQiLpq` | `73ad926a0313872ab6a6823498fc47a244f853528cd707cb730f09e39c1daa64` | MATCH |
| `artifacts/R6/release_candidate/negative_cases.json` | `negative_cases.json` | `1e4XwW1xnoxzPMigxSgGdAVx4CIsih_gu` | `e16172717a9e8d39687ff44e7860776409329e614df8cd38320cbe1af5da2fa1` | MATCH |
| `artifacts/R6/release_candidate/config_check.json` | `config_check.json` | `1aSGxI-LVi_C5mjOjm3DQk6gX3wCFjiy-` | `3ed9fe4cc1e380c6c165ef46a2ada083e3512343d81df75b96d8c4002cc916d3` | MATCH |
| `artifacts/R6/release_candidate/savings_sweep.json` | `savings_sweep.json` | `1hVcqqbK_o2TR20tteOxAhY6WW1WxB_Wb` | `5a000668d8b2d8abfe240d4c428fc095c432329622888cc88ccdbdcf236fb143` | MATCH |
| `artifacts/R6/release_candidate/manifest.json` | `manifest.json` | `1idgFS0BWlM745KOqnCjkSQz3Z2JbLkWP` | `226f2012fab4cbdf0ff2b837364259025bda887a631a3f042022e83de3def73c` | MATCH |

本文件（`artifacts/R6/drive_sha_check.md`）为第 11 个新上传；其 Drive ID 与 MD5 核对记录在 `artifacts/R5/r5_evidence_index.md` §7（补链后重传版）与 `artifacts/R6/r6_final_compare.json` 中。

### 2.3 已在 Drive、无需重传（收尾已上传，本轮核对一致）——1 个

| 磁盘路径 | Drive 文件名 | Drive 文件 ID | 磁盘 SHA256 | 核对 |
|---|---|---|---|---|
| `artifacts/R2/gpt_r5_verdict.md` | `gpt_r5_verdict.md` | `1XJKhJlk2wiqiBONDhJpEE1KhXvhDSXDP` | `85039e1ce96c6d6cada5136bcb52f60e28d76e6d1604098a8e7f2c3c5bebac1a` | MATCH |

## 3. 基线核对

本轮开始时 Drive 目录 115 个文件（R5 收尾的 114 + `gpt_r5_verdict.md` 1 个），与磁盘逐项比对：100 个 MATCH（未改动文件，未重传），15 个为 R6 改动文件（见 §2.1，其中 `tasks/progress.json` 与 `tasks/NEXT_ACTION.md` 的磁盘版为 R5 收尾版，Drive 侧亦为收尾版，MD5 一致，R6 改动后原位更新）。无基线外不一致。

## 4. 未上传的文件（有意排除）

- `artifacts/R6/r6_send_draft.md`：发送稿，只存磁盘（与 R5 做法一致）；发送时以磁盘版为准。稿中 28 条 Drive 链接已逐条核对（与核对表逐字比对 + Drive 连接器当场复核文件 ID；发送时由主聊在云端浏览器逐个点开复核，见发送稿检查清单）。
- `artifacts/R6/r6_final_compare.json` / `artifacts/R6/r6_drive_list_final.json` / `artifacts/R6/r6_upload_log.json`：机器可读工作底表，随核对表备查（未上传）。
- `relaypatch/build/lib/relaypatch/report.py`：陈旧构建产物（R4 已排除），本轮亦不上传。
- 完整 transcript 全文：R4 定夺只传摘录（`artifacts/R4/scope_quotes_excerpt.txt`），不传全文。
- SQLite `-wal`/`-shm` 伴生文件：瞬时文件，不属于证据。

## 5. 说明

1. 本文件正文 §2 各行的 Drive 文件 ID 与 SHA256 全值以 `r6_final_compare.json` 与附录全量表为准（正文表格由底表逐项转录，已与底表逐行对过）。
2. 本文件上传后目录为 126 个文件；附录全量表为上传本文件前的 125 文件快照（125/125 MATCH）；本文件自身的上传核对（ID、MD5）记录在 `r5_evidence_index.md` §7 与 `r6_final_compare.json` 中。
3. R6 改动文件的磁盘 SHA 均与各工作员终报声明一致（`verifiers.py` `25e0e21c…`、`report.py` `9463bdd5…`、`report.json` `8a8114d3…`、`report.html` `1fd5393f…`、`live3.md` `019b3ea6…`（R6 更正后）、`review_package.md` `e75fd0cf…`（R6 一节后）、新 wheel `f6cb106a…`），已逐项复核。
4. 同名文件说明：Drive 目录内同名文件各为独立文件，以 Drive 文件 ID 区分——`install_matrix.json`、`negative_cases.json`、`config_check.json`、`savings_sweep.json`、`manifest.json`、`relaypatch-0.0.1-py3-none-any.whl` 各有 R5 与 R6 两个版本；`drive_sha_check.md` 有 R4、R5、R6 三个版本。本轮核对一律按 Drive 文件 ID 匹配，不按文件名匹配。

## 附录：Drive 全量核对表（最终快照，125 个文件，125/125 MATCH）

> 快照时间 2026-11-29 09:3x GMT（全量重核后）。本文件尚未计入本表（其上传核对见 §5 第 2 条与 `r5_evidence_index.md` §7）。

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
| 15 | consistency_sweep.md | 18898 | `d2c9171c4dab…` | 2026-11-29T01:47:14.446Z | `artifacts/R4/consistency_sweep.md` | 18898 | `d2c9171c4dab…` | `5c2c1bc04f30…` | **MATCH** |
| 16 | cost_interval.md | 47212 | `2e2f519790a4…` | 2026-11-29T09:23:52.849Z | `artifacts/R4/cost_interval.md` | 47212 | `2e2f519790a4…` | `bf525fb2d546…` | **MATCH** |
| 17 | cost_interval_r5.md | 25140 | `9144b835587d…` | 2026-11-29T06:42:43.927Z | `artifacts/R5/cost_interval_r5.md` | 25140 | `9144b835587d…` | `164ab0678ef5…` | **MATCH** |
| 18 | cost_recompute.json | 11007 | `0928089bcee9…` | 2026-11-29T01:37:49.494Z | `artifacts/R4/cost_recompute.json` | 11007 | `0928089bcee9…` | `55ee002e26eb…` | **MATCH** |
| 19 | cost_recompute2.json | 4544 | `9ec203aef97d…` | 2026-11-29T01:37:51.273Z | `artifacts/R4/cost_recompute2.json` | 4544 | `9ec203aef97d…` | `f188179fc635…` | **MATCH** |
| 20 | drive_audit_r3.md | 34745 | `da3b9e4ea6a9…` | 2026-11-29T01:37:57.032Z | `artifacts/R4/drive_audit_r3.md` | 34745 | `da3b9e4ea6a9…` | `c10226af893b…` | **MATCH** |
| 21 | drive_sha_check.md | 28863 | `dbdf360cf154…` | 2026-11-29T01:51:06.674Z | `artifacts/R4/drive_sha_check.md` | 28863 | `dbdf360cf154…` | `3b6012579171…` | **MATCH** |
| 22 | drive_sha_check.md | 31925 | `45161e7ef313…` | 2026-11-29T06:56:10.865Z | `artifacts/R5/drive_sha_check.md` | 31925 | `45161e7ef313…` | `a38b2c63a1db…` | **MATCH** |
| 23 | evidence_a_frozen_docs.md | 8706 | `200d4e775a7e…` | 2026-11-28T21:46:24.390Z | `artifacts/R2/evidence_a_frozen_docs.md` | 8706 | `200d4e775a7e…` | `ee0b4f152bb9…` | **MATCH** |
| 24 | evidence_b_manifest.md | 26118 | `96e3f36061ff…` | 2026-11-28T21:46:26.136Z | `artifacts/R2/evidence_b_manifest.md` | 26118 | `96e3f36061ff…` | `d4e500654f01…` | **MATCH** |
| 25 | evidence_c_prereg_timeline.md | 27912 | `e6755a85cc61…` | 2026-11-28T21:46:27.988Z | `artifacts/R2/evidence_c_prereg_timeline.md` | 27912 | `e6755a85cc61…` | `11008ad11871…` | **MATCH** |
| 26 | evidence_d_raw_records.md | 3707 | `a7cfbd627c03…` | 2026-11-28T21:46:29.882Z | `artifacts/R2/evidence_d_raw_records.md` | 3707 | `a7cfbd627c03…` | `bd6c11fb4972…` | **MATCH** |
| 27 | evidence_f_reconciliation.md | 7999 | `28f0dc729780…` | 2026-11-28T21:50:59.781Z | `artifacts/R2/evidence_f_reconciliation.md` | 7999 | `28f0dc729780…` | `d1eefaa865b1…` | **MATCH** |
| 28 | evidence_g_source_map.md | 41967 | `5c1710524fdd…` | 2026-11-28T21:46:33.479Z | `artifacts/R2/evidence_g_source_map.md` | 41967 | `5c1710524fdd…` | `f9bda72b76bf…` | **MATCH** |
| 29 | evidence_h_w13.md | 17148 | `55948e0744b5…` | 2026-11-28T21:46:35.157Z | `artifacts/R2/evidence_h_w13.md` | 17148 | `55948e0744b5…` | `b09464daa7d7…` | **MATCH** |
| 30 | evidence_i_w14_secrets.md | 24461 | `7f8f4f7f3d84…` | 2026-11-28T21:46:36.859Z | `artifacts/R2/evidence_i_w14_secrets.md` | 24461 | `7f8f4f7f3d84…` | `c8b17a2d82aa…` | **MATCH** |
| 31 | gpt_r2_verdict.md | 7027 | `d43862becf88…` | 2026-11-29T01:37:41.994Z | `artifacts/R2/gpt_r2_verdict.md` | 7027 | `d43862becf88…` | `28e15b2aa2a1…` | **MATCH** |
| 32 | gpt_r3_verdict.md | 17745 | `f509c7f28927…` | 2026-11-29T01:37:43.931Z | `artifacts/R2/gpt_r3_verdict.md` | 17745 | `f509c7f28927…` | `27dfc0039368…` | **MATCH** |
| 33 | gpt_r4_verdict.md | 16343 | `5357f175a247…` | 2026-11-29T04:45:17.467Z | `artifacts/R2/gpt_r4_verdict.md` | 16343 | `5357f175a247…` | `71f7769fa7e7…` | **MATCH** |
| 34 | gpt_r5_verdict.md | 11632 | `8ad8bfbfcad9…` | 2026-11-29T07:39:32.190Z | `artifacts/R2/gpt_r5_verdict.md` | 11632 | `8ad8bfbfcad9…` | `85039e1ce96c…` | **MATCH** |
| 35 | install_matrix.json | 2398 | `cd71d02d5688…` | 2026-11-29T06:42:53.517Z | `artifacts/R5/release_candidate/install_matrix.json` | 2398 | `cd71d02d5688…` | `83a7490d08fd…` | **MATCH** |
| 36 | install_matrix.json | 2687 | `e81bb2ae4857…` | 2026-11-29T09:24:16.708Z | `artifacts/R6/release_candidate/install_matrix.json` | 2687 | `e81bb2ae4857…` | `73ad926a0313…` | **MATCH** |
| 37 | isolation_fix.md | 15534 | `8e2beef9c330…` | 2026-11-28T23:50:54.464Z | `artifacts/R3/isolation_fix.md` | 15534 | `8e2beef9c330…` | `715365e85d9f…` | **MATCH** |
| 38 | ledger_join_check.py | 2974 | `8cf0f564fe6e…` | 2026-11-28T21:47:30.948Z | `artifacts/W12/ledger_join_check.py` | 2974 | `8cf0f564fe6e…` | `c94da57d8a75…` | **MATCH** |
| 39 | live2_cost_note.md | 9399 | `c4ea70d5ff76…` | 2026-11-28T21:47:34.646Z | `artifacts/W12/live2_cost_note.md` | 9399 | `c4ea70d5ff76…` | `60d30530d686…` | **MATCH** |
| 40 | live2_costs.sqlite3 | 121647104 | `684122ac3a74…` | 2026-11-29T01:45:37.608Z | `artifacts/W12/live2_costs.sqlite3` | 121647104 | `684122ac3a74…` | `4b98473826cc…` | **MATCH** |
| 41 | live2_preregistration.json | 8274 | `6e852dbf6884…` | 2026-11-28T21:47:03.002Z | `artifacts/W12/live2_preregistration.json` | 8274 | `6e852dbf6884…` | `7cf4326cb4a8…` | **MATCH** |
| 42 | live2_run.json | 15823120 | `6aa0936e79f8…` | 2026-11-28T21:46:55.986Z | `artifacts/W12/results/live2_run.json` | 15823120 | `6aa0936e79f8…` | `38837b3be33f…` | **MATCH** |
| 43 | live2_runs.jsonl | 218968874 | `cfb4b792ef61…` | 2026-11-29T00:39:47.665Z | `artifacts/W12/results/live2_runs.jsonl` | 218968874 | `cfb4b792ef61…` | `924d6fa91a00…` | **MATCH** |
| 44 | live2_tasks.json | 6177232 | `f0ac377482ad…` | 2026-11-28T21:47:01.016Z | `artifacts/W12/live2_tasks.json` | 6177232 | `f0ac377482ad…` | `01a2b15ec51c…` | **MATCH** |
| 45 | live2_verdict.json | 2199 | `f5bf47042db6…` | 2026-11-28T21:46:47.620Z | `artifacts/W12/results/live2_verdict.json` | 2199 | `f5bf47042db6…` | `c95b688a543e…` | **MATCH** |
| 46 | live3.md | 36528 | `b09486f57b5f…` | 2026-11-29T09:23:48.736Z | `artifacts/W12/live3.md` | 36528 | `b09486f57b5f…` | `019b3ea6b3e3…` | **MATCH** |
| 47 | live3.md.pre-r3.bak | 6871 | `9602c39f25e2…` | 2026-11-28T23:41:41.992Z | `artifacts/R3/live3.md.pre-r3.bak` | 6871 | `9602c39f25e2…` | `3c342ddbc8c4…` | **MATCH** |
| 48 | live3_cost_note.md | 17553 | `660008b98708…` | 2026-11-29T01:37:20.885Z | `artifacts/W12/live3_cost_note.md` | 17553 | `660008b98708…` | `f2ca4cd45507…` | **MATCH** |
| 49 | live3_costs.sqlite3 | 206761984 | `ac6f4db9f22c…` | 2026-11-29T00:51:26.814Z | `artifacts/W12/live3_costs.sqlite3` | 206761984 | `ac6f4db9f22c…` | `a0708d046a98…` | **MATCH** |
| 50 | live3_preregistration.json | 13823 | `3e1c9a6e8d99…` | 2026-11-28T21:47:04.858Z | `artifacts/W12/live3_preregistration.json` | 13823 | `3e1c9a6e8d99…` | `24821d821c0b…` | **MATCH** |
| 51 | live3_run.json | 5743812 | `7e1726a1846b…` | 2026-11-29T01:36:35.251Z | `artifacts/W12/results/live3_run.json` | 5743812 | `7e1726a1846b…` | `2c47f9b3ae49…` | **MATCH** |
| 52 | live3_run.json.pre-r3.bak | 5743514 | `12ba40d8dc8f…` | 2026-11-28T23:41:45.161Z | `artifacts/R3/live3_run.json.pre-r3.bak` | 5743514 | `12ba40d8dc8f…` | `60e8716f515b…` | **MATCH** |
| 53 | live3_runs.jsonl | 636399015 | `d6e7c74bcceb…` | 2026-11-29T00:42:09.596Z | `artifacts/W12/results/live3_runs.jsonl` | 636399015 | `d6e7c74bcceb…` | `3da20852700f…` | **MATCH** |
| 54 | live3_verdict.json | 3694 | `8d06f0fa2103…` | 2026-11-29T01:36:39.842Z | `artifacts/W12/results/live3_verdict.json` | 3694 | `8d06f0fa2103…` | `8957569f7138…` | **MATCH** |
| 55 | live3_verdict.json.pre-r3.bak | 3278 | `3187e8cbda5e…` | 2026-11-28T23:41:46.910Z | `artifacts/R3/live3_verdict.json.pre-r3.bak` | 3278 | `3187e8cbda5e…` | `b89257fa90a1…` | **MATCH** |
| 56 | live_probe_exemption.md | 12817 | `352266c512eb…` | 2026-11-29T09:24:11.087Z | `artifacts/R6/live_probe_exemption.md` | 12817 | `352266c512eb…` | `5a7f0dd2f701…` | **MATCH** |
| 57 | make_capability_matrix.py | 6312 | `3a05b091561a…` | 2026-11-29T01:37:27.510Z | `artifacts/W14/make_capability_matrix.py` | 6312 | `3a05b091561a…` | `4861809322da…` | **MATCH** |
| 58 | make_live2_results.py | 44898 | `492c59fb80f1…` | 2026-11-28T21:47:29.240Z | `artifacts/W12/make_live2_results.py` | 44898 | `492c59fb80f1…` | `550e9bda5bab…` | **MATCH** |
| 59 | make_live3_results.py | 66967 | `b7b22a594f06…` | 2026-11-29T01:36:28.666Z | `artifacts/W12/make_live3_results.py` | 66967 | `b7b22a594f06…` | `77f48658d4e4…` | **MATCH** |
| 60 | make_live3_results.py.pre-r3.bak | 63512 | `665d780d2b3c…` | 2026-11-28T23:41:49.257Z | `artifacts/R3/make_live3_results.py.pre-r3.bak` | 63512 | `665d780d2b3c…` | `275ef98a04d2…` | **MATCH** |
| 61 | manifest.json | 1451 | `c90973232c6f…` | 2026-11-29T06:42:52.071Z | `artifacts/R5/release_candidate/manifest.json` | 1451 | `c90973232c6f…` | `cd1cb0b3d5ef…` | **MATCH** |
| 62 | manifest.json | 2332 | `81169e99dc44…` | 2026-11-29T09:24:24.282Z | `artifacts/R6/release_candidate/manifest.json` | 2332 | `81169e99dc44…` | `226f2012fab4…` | **MATCH** |
| 63 | MANIFEST.sha256 | 9604 | `a8a9ab2f1478…` | 2026-11-28T21:47:23.591Z | `MANIFEST.sha256` | 9604 | `a8a9ab2f1478…` | `d03676156393…` | **MATCH** |
| 64 | negative_cases.json | 1267 | `6eeae1569503…` | 2026-11-29T06:42:54.776Z | `artifacts/R5/release_candidate/negative_cases.json` | 1267 | `6eeae1569503…` | `e16172717a9e…` | **MATCH** |
| 65 | negative_cases.json | 1267 | `6eeae1569503…` | 2026-11-29T09:24:18.489Z | `artifacts/R6/release_candidate/negative_cases.json` | 1267 | `6eeae1569503…` | `e16172717a9e…` | **MATCH** |
| 66 | NEXT_ACTION.md | 45025 | `27af3696b42f…` | 2026-11-29T09:24:05.885Z | `tasks/NEXT_ACTION.md` | 45025 | `27af3696b42f…` | `3f12233ae382…` | **MATCH** |
| 67 | p2_corrections.md | 6933 | `27d3243aa0d2…` | 2026-11-28T21:54:17.081Z | `artifacts/R2/p2_corrections.md` | 6933 | `27d3243aa0d2…` | `238d92388167…` | **MATCH** |
| 68 | p2_r4_01_fix.md | 18586 | `a02016acb2f0…` | 2026-11-29T06:42:45.476Z | `artifacts/R5/p2_r4_01_fix.md` | 18586 | `a02016acb2f0…` | `fd27e5326e7a…` | **MATCH** |
| 69 | p2_r5_01_fix.md | 17907 | `7f3f73e842cf…` | 2026-11-29T09:24:09.202Z | `artifacts/R6/p2_r5_01_fix.md` | 17907 | `7f3f73e842cf…` | `1b53eb6ace03…` | **MATCH** |
| 70 | p2_recheck.json | 6306 | `ce12f981d297…` | 2026-11-28T21:46:22.772Z | `artifacts/R2/p2_recheck.json` | 6306 | `ce12f981d297…` | `befb294c9c7c…` | **MATCH** |
| 71 | package-check.json | 1365 | `a1fc3d472c96…` | 2026-11-29T09:23:44.771Z | `relaypatch/validation/package-check.json` | 1365 | `a1fc3d472c96…` | `29a8feac4b6b…` | **MATCH** |
| 72 | progress.json | 42800 | `4bff91144096…` | 2026-11-29T09:24:01.942Z | `tasks/progress.json` | 42800 | `4bff91144096…` | `fb5ab9d89a2e…` | **MATCH** |
| 73 | r2_evidence_index.md | 16501 | `34737df5dbe8…` | 2026-11-28T21:54:20.477Z | `artifacts/R2/r2_evidence_index.md` | 16501 | `34737df5dbe8…` | `09eeee07fb5b…` | **MATCH** |
| 74 | r3_evidence_index.md | 16922 | `29ba7ff76876…` | 2026-11-28T23:54:26.617Z | `artifacts/R3/r3_evidence_index.md` | 16922 | `29ba7ff76876…` | `d858819912f9…` | **MATCH** |
| 75 | r3_send_draft.md | 7720 | `e1dbc6ca072b…` | 2026-11-28T23:45:50.512Z | `artifacts/R3/r3_send_draft.md` | 7720 | `e1dbc6ca072b…` | `cec2cdb54129…` | **MATCH** |
| 76 | r4_evidence_index.md | 28987 | `d9a03fda6f41…` | 2026-11-29T06:42:20.664Z | `artifacts/R4/r4_evidence_index.md` | 28987 | `d9a03fda6f41…` | `8dfad31cc326…` | **MATCH** |
| 77 | r5_evidence_index.md | 29375 | `94e38effebdf…` | 2026-11-29T09:25:06.850Z | `artifacts/R5/r5_evidence_index.md` | 29375 | `94e38effebdf…` | `16accbafaa85…` | **MATCH** |
| 78 | README.md | 10734 | `866a3f8da39c…` | 2026-11-29T06:42:09.021Z | `relaypatch/README.md` | 10734 | `866a3f8da39c…` | `7a13fa41e33c…` | **MATCH** |
| 79 | recompute_cost_interval.py | 19932 | `ffcc13ca9cb5…` | 2026-11-29T01:37:58.894Z | `artifacts/R4/recompute_cost_interval.py` | 19932 | `ffcc13ca9cb5…` | `576099716e12…` | **MATCH** |
| 80 | recompute_cost_interval2.py | 9719 | `073d7b4a6435…` | 2026-11-29T01:38:01.047Z | `artifacts/R4/recompute_cost_interval2.py` | 9719 | `073d7b4a6435…` | `e3c503ae43a1…` | **MATCH** |
| 81 | recompute_stratified.py | 20892 | `06baa0f39565…` | 2026-11-28T23:41:51.397Z | `artifacts/R3/recompute_stratified.py` | 20892 | `06baa0f39565…` | `1a8d52b210e5…` | **MATCH** |
| 82 | recompute_supplement.py | 6336 | `3c3660ee5d44…` | 2026-11-28T23:41:53.547Z | `artifacts/R3/recompute_supplement.py` | 6336 | `3c3660ee5d44…` | `c1dc20516d18…` | **MATCH** |
| 83 | reconciliation_check.py | 3168 | `9dd251a860ca…` | 2026-11-28T21:50:49.300Z | `artifacts/W12/reconciliation_check.py` | 3168 | `9dd251a860ca…` | `21f1ec229cbb…` | **MATCH** |
| 84 | relaypatch-0.0.1-py3-none-any.whl | 124292 | `ecaf9c945525…` | 2026-11-29T06:42:50.800Z | `artifacts/R5/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | 124292 | `ecaf9c945525…` | `6e1f579a63f7…` | **MATCH** |
| 85 | relaypatch-0.0.1-py3-none-any.whl | 125927 | `8942eae2d10f…` | 2026-11-29T09:24:14.813Z | `artifacts/R6/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | 125927 | `8942eae2d10f…` | `f6cb106ad092…` | **MATCH** |
| 86 | relaypatch-r1-source.zip | 8918219 | `eb1679fcc1c7…` | 2026-11-28T21:47:38.249Z | `/home/hatch/workspace/relaypatch-r1-review/relaypatch-r1-source.zip` | 8918219 | `eb1679fcc1c7…` | `04aacb10364b…` | **MATCH** |
| 87 | release_acceptance.md | 13909 | `b1128578a631…` | 2026-11-29T06:42:49.501Z | `artifacts/R5/release_acceptance.md` | 13909 | `b1128578a631…` | `46c0796ade63…` | **MATCH** |
| 88 | release_acceptance.md | 16670 | `8c7f64c94ee6…` | 2026-11-29T09:24:12.870Z | `artifacts/R6/release_acceptance.md` | 16670 | `8c7f64c94ee6…` | `5fc712e61075…` | **MATCH** |
| 89 | release_decision.md | 16925 | `1829c1100d6b…` | 2026-11-29T06:42:04.972Z | `artifacts/W14/release_decision.md` | 16925 | `1829c1100d6b…` | `237a13247087…` | **MATCH** |
| 90 | report.html | 29271 | `e755951fe048…` | 2026-11-29T09:23:29.303Z | `relaypatch/examples/report.html` | 29271 | `e755951fe048…` | `1fd5393f5eb1…` | **MATCH** |
| 91 | report.json | 36310 | `4e9c31d7d3ee…` | 2026-11-29T09:23:25.703Z | `artifacts/W13/report.json` | 36310 | `4e9c31d7d3ee…` | `8a8114d3f687…` | **MATCH** |
| 92 | report.py | 56763 | `f517b5718b8e…` | 2026-11-29T09:23:21.856Z | `relaypatch/relaypatch/report.py` | 56763 | `f517b5718b8e…` | `9463bdd51c95…` | **MATCH** |
| 93 | report_validation.json | 2789 | `81f0dbafaebb…` | 2026-11-29T09:23:40.785Z | `artifacts/W13/report_validation.json` | 2789 | `81f0dbafaebb…` | `459e4ddc2f8c…` | **MATCH** |
| 94 | required_material.md | 36388 | `1ccf9dbdb6d3…` | 2026-11-28T23:41:55.578Z | `artifacts/R3/required_material.md` | 36388 | `1ccf9dbdb6d3…` | `88522fd8a628…` | **MATCH** |
| 95 | rerun_r3.stderr | 0 | `d41d8cd98f00…` | 2026-11-28T23:41:57.689Z | `artifacts/R3/rerun_r3.stderr` | 0 | `d41d8cd98f00…` | `e3b0c44298fc…` | **MATCH** |
| 96 | rerun_r3.stdout | 182 | `d5119130cbfc…` | 2026-11-28T23:41:59.463Z | `artifacts/R3/rerun_r3.stdout` | 182 | `d5119130cbfc…` | `f321f5e6ecf8…` | **MATCH** |
| 97 | review_package.md | 66935 | `8d5bfd0a0d8d…` | 2026-11-29T09:23:57.597Z | `artifacts/R1/review_package.md` | 66935 | `8d5bfd0a0d8d…` | `e75fd0cf8124…` | **MATCH** |
| 98 | savings_sweep.json | 2152 | `bcd51281ea38…` | 2026-11-29T06:42:57.550Z | `artifacts/R5/release_candidate/savings_sweep.json` | 2152 | `bcd51281ea38…` | `c7f1099f243a…` | **MATCH** |
| 99 | savings_sweep.json | 2152 | `c78c3aceb1c0…` | 2026-11-29T09:24:22.241Z | `artifacts/R6/release_candidate/savings_sweep.json` | 2152 | `c78c3aceb1c0…` | `5a000668d8b2…` | **MATCH** |
| 100 | scope_authorization.md | 29404 | `bfe2fdc895a4…` | 2026-11-29T01:37:16.422Z | `artifacts/R3/scope_authorization.md` | 29404 | `bfe2fdc895a4…` | `c92e330d8467…` | **MATCH** |
| 101 | scope_quotes_excerpt.txt | 6680 | `2cae91c0895b…` | 2026-11-29T01:37:55.018Z | `artifacts/R4/scope_quotes_excerpt.txt` | 6680 | `2cae91c0895b…` | `fedcc703ee3d…` | **MATCH** |
| 102 | seed_sensitivity.py | 1855 | `4e5623612d02…` | 2026-11-28T23:42:03.027Z | `artifacts/R3/seed_sensitivity.py` | 1855 | `4e5623612d02…` | `0728f67f2239…` | **MATCH** |
| 103 | sensitivity.json | 8728 | `b26498904ae4…` | 2026-11-28T21:46:20.865Z | `artifacts/R2/sensitivity.json` | 8728 | `b26498904ae4…` | `b774a0f844a2…` | **MATCH** |
| 104 | sensitivity.md | 6160 | `8d53bcda696f…` | 2026-11-28T21:46:18.931Z | `artifacts/R2/sensitivity.md` | 6160 | `8d53bcda696f…` | `cfc62c52aa55…` | **MATCH** |
| 105 | stratified_recompute.json | 30134 | `762bdaa4cfa5…` | 2026-11-28T23:42:04.733Z | `artifacts/R3/stratified_recompute.json` | 30134 | `762bdaa4cfa5…` | `e4755c00bbbd…` | **MATCH** |
| 106 | stratified_supplement.json | 3650 | `1e5a61e93402…` | 2026-11-28T23:42:06.175Z | `artifacts/R3/stratified_supplement.json` | 3650 | `1e5a61e93402…` | `8d457efa79c0…` | **MATCH** |
| 107 | template_split.md | 27044 | `b25ac260e2ec…` | 2026-11-28T23:42:08.075Z | `artifacts/R3/template_split.md` | 27044 | `b25ac260e2ec…` | `54b3f75872b3…` | **MATCH** |
| 108 | template_stats.py | 3665 | `21a1cb9cf5b8…` | 2026-11-28T23:42:09.829Z | `artifacts/R3/template_stats.py` | 3665 | `21a1cb9cf5b8…` | `3bd2a5d85496…` | **MATCH** |
| 109 | template_table.json | 4862 | `e0115010d633…` | 2026-11-28T23:42:11.696Z | `artifacts/R3/template_table.json` | 4862 | `e0115010d633…` | `42d60a905c2c…` | **MATCH** |
| 110 | test_live3_adjudicator.py | 5780 | `bb26affef749…` | 2026-11-29T01:37:38.174Z | `relaypatch/tests/test_live3_adjudicator.py` | 5780 | `bb26affef749…` | `4814baffb714…` | **MATCH** |
| 111 | test_recovery.py | 64463 | `5f9d7d358c3d…` | 2026-11-29T09:23:18.342Z | `relaypatch/tests/test_recovery.py` | 64463 | `5f9d7d358c3d…` | `1b22ab148334…` | **MATCH** |
| 112 | test_report.py | 17628 | `0acf6ef15b63…` | 2026-11-29T09:23:37.253Z | `relaypatch/tests/test_report.py` | 17628 | `0acf6ef15b63…` | `d55c952de1f2…` | **MATCH** |
| 113 | tests_adjudicator.log | 1128 | `caebe503e436…` | 2026-11-28T23:42:13.552Z | `artifacts/R3/tests_adjudicator.log` | 1128 | `caebe503e436…` | `6add9503f77c…` | **MATCH** |
| 114 | tests_python3.12.log | 14114 | `58f1f6833f31…` | 2026-11-28T23:42:15.229Z | `artifacts/R3/tests_python3.12.log` | 14114 | `58f1f6833f31…` | `d8c2394dc381…` | **MATCH** |
| 115 | tests_python3.log | 14112 | `af58554d2a01…` | 2026-11-28T23:42:16.916Z | `artifacts/R3/tests_python3.log` | 14112 | `af58554d2a01…` | `585623c26ee8…` | **MATCH** |
| 116 | validate_report.py | 16801 | `efd8aa8b0f8c…` | 2026-11-29T09:23:33.110Z | `artifacts/W13/validate_report.py` | 16801 | `efd8aa8b0f8c…` | `9fca094cfd4c…` | **MATCH** |
| 117 | verification.md | 4604 | `e6e0207fa436…` | 2026-11-29T01:37:33.874Z | `artifacts/W11/verification.md` | 4604 | `e6e0207fa436…` | `842e0acb6689…` | **MATCH** |
| 118 | verifiers.py | 56251 | `d1b0a910c01f…` | 2026-11-29T09:23:03.132Z | `relaypatch/relaypatch/verification/verifiers.py` | 56251 | `d1b0a910c01f…` | `25e0e21c9756…` | **MATCH** |
| 119 | verify_g3.py | 3996 | `467adb7caf29…` | 2026-11-29T01:37:53.082Z | `artifacts/R4/verify_g3.py` | 3996 | `467adb7caf29…` | `7dd679054a8e…` | **MATCH** |
| 120 | verify_rerun.py | 4692 | `3c9ec0b17029…` | 2026-11-28T23:42:18.761Z | `artifacts/R3/verify_rerun.py` | 4692 | `3c9ec0b17029…` | `be03bdb1d357…` | **MATCH** |
| 121 | w11_degraded_fix.md | 17516 | `2fd4afefbe20…` | 2026-11-29T09:24:07.608Z | `artifacts/R6/w11_degraded_fix.md` | 17516 | `2fd4afefbe20…` | `d41fb97c0215…` | **MATCH** |
| 122 | w11_execution_safety.md | 23958 | `7eaf6c592b29…` | 2026-11-29T06:42:46.844Z | `artifacts/R5/w11_execution_safety.md` | 23958 | `7eaf6c592b29…` | `95f62c111166…` | **MATCH** |
| 123 | w11_sandbox.md | 11996 | `25526bd9b942…` | 2026-11-29T01:37:45.657Z | `artifacts/R4/w11_sandbox.md` | 11996 | `25526bd9b942…` | `68aa79216459…` | **MATCH** |
| 124 | w11_status_update.md | 14118 | `bb0f0af10147…` | 2026-11-29T06:42:48.382Z | `artifacts/R5/w11_status_update.md` | 14118 | `bb0f0af10147…` | `a17870e8a4fc…` | **MATCH** |
| 125 | work_packages.json | 53596 | `7e622bc81ddd…` | 2026-11-28T21:47:25.588Z | `tasks/work_packages.json` | 53596 | `7e622bc81ddd…` | `7616705584b6…` | **MATCH** |

## 8. 主 agent 收尾补记（2026-11-29 ~09:35 GMT，离线核对时发现并修正）

- 发现：R6 候选 manifest（`artifacts/R6/release_candidate/manifest.json`）与验收报告（`artifacts/R6/release_acceptance.md`）的 freeze 表把 `artifacts/W12/live3.md` 记为 R5 哈希 `563a37a6…`，而磁盘 live3.md 经 R6 dated 更正（:188）后为 `019b3ea6…`（本表 §2.1 与附录第 46 行已记正确值）。两处 freeze 条目已更正为 `019b3ea6…`；manifest 新 SHA256 `226f2012…`、验收报告新 SHA256 `5fc712e6…`，大小不变（2,332 B / 16,670 B）。
- 本表上述 4 行（§2.2 两行 + 附录第 62、88 行）已同步更新；总清单 §7 两行与发送稿链接 18、24 同步更新。4 个文件（manifest、验收报告、本表、总清单）已原位更新到 Drive 并逐项核对 MD5。目录仍为 126 个文件，126/126 MATCH 不变。
- R5 文件中的 `563a37a6…` 均为 R5 时期记录，不动。

