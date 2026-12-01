# RelayPatch R4 — 证据总清单（r4_evidence_index.md，草稿版）

- 工作员：第 1/6 号工作员（证据同步员）。
- 日期：2026-11-29（UTC）。全部工作离线、零模型调用；未重跑 244,980 次调用；所有数字以磁盘为准，从原始文件重算。
- 状态：**定稿**（2026-11-29 01:52 GMT，阶段 2 完成后定稿；草稿版为 00:51）。
- Drive 归档目录（沿用 R2/R3 的目录）：**RelayPatch-R1-R2-evidence** — https://drive.google.com/drive/folders/1O3wiWVKj9RhyGD19lyElv6quroHVuL0j
- 本文件 Drive 链接：https://docs.google.com/document/d/1SOV2qjqadJAQuntWFWrfeP46Qg31Z5NZ/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true
- 背景：R3 终审 FAIL（`artifacts/R2/gpt_r3_verdict.md` 第 479 行 `FINAL_VERDICT: FAIL`），暴露证据同步缺口——磁盘上修后版已就绪，Drive 仍是旧版。R4 的任务是补传并逐项核对 SHA，横扫证据一致性。

## 1. 阶段 1 审计结论（2026-11-29 00:30 GMT 基准快照）

- Drive 目录 70 个文件逐个比对 MD5 + 大小：**64 个 MATCH，6 个 MISMATCH**（`make_live3_results.py`、`live3_run.json`、`live3_verdict.json`、`capability_matrix.json`、`release_decision.md`、`report_validation.json`，Drive 副本均为旧版/修前版）。
- 另有 11 个 R3 改动文件根本不在 Drive 上（见 §3）。
- 漏传原因：R3 上传清单是任务指定的封闭清单，三个核心文件从未进入清单；“核对”只数了已传的文件，未把 Drive 与磁盘逐项比对；`.bak` 备份的上传制造了“已覆盖”假象；R3 无机器可读上传日志；总清单表 B 数字在 23:54 更正后过时。详见 `artifacts/R4/drive_audit_r3.md` §3。
- 00:45 第二快照：R4 报告编辑员正在改动共享文件（`live3.md`、`report.json`、`report.html`、`review_package.md`、`scope_authorization.md` 磁盘已变），阶段 2 须以通知后的磁盘为准重新核对。
- **阶段 2 完成（2026-11-29 01:33–01:52 GMT）：** 13 个原位更新 + 20 个新上传逐项核对全部一致；另 2 项重传（`live2_costs.sqlite3` 检查点合并版、`consistency_sweep.md` 定稿版）亦一致；最终全量重核 95 个文件 95/95 MATCH（本文件与 `drive_sha_check.md` 上传后目录共 97 个文件，均已逐项核对）。唯一的中途不一致（`live2_costs.sqlite3` WAL 检查点，缺 69 行）已在阶段 2 发现并修复，见 `drive_sha_check.md` §3 与 `consistency_sweep.md` §4.3。

## 2. R4 新增证据文件

| 文件 | 大小 | SHA256 | 说明 | Drive 状态 |
|---|---|---|---|---|
| `artifacts/R4/drive_audit_r3.md` | 34,745 B | `c10226af893b…`（全值见底表） | R3 漏传审计全文，含 00:30/00:45 快照与 73 行全量核对表 | 已上传（链接见附录） |
| `artifacts/R4/consistency_sweep.md` | 18,898 B | `5c2c1bc04f30…`（全值见底表） | 证据一致性横扫（定稿版；含“零命中”验收与 G3/B1′ 核对） | 已上传（链接见附录） |
| `artifacts/R4/drive_compare.json` | （见磁盘） | — | 机器可读核对底表（00:45 快照，73 文件） | 工作底表，随审计报告备查（未上传） |
| `artifacts/R4/drive_list_raw.json` | （见磁盘） | — | Drive 原始返回（00:45 快照） | 工作底表（未上传） |
| `artifacts/R4/phase2_inventory.json` | （见磁盘） | — | 阶段 2 开始时磁盘现状重算（33 文件） | 工作底表（未上传） |
| `artifacts/R4/phase2_upload_log.jsonl` | （见磁盘） | — | 阶段 2 逐项操作日志（36 行：33 项 + 2 重传 + 1 核对表） | 工作底表（未上传） |
| `artifacts/R4/phase2_final_compare3.json` | （见磁盘） | — | 最终全量核对机器可读底表（95 文件，95/95 MATCH） | 工作底表（未上传） |
| `artifacts/R4/p1_r1_01_upload_log.jsonl` | （见磁盘） | — | P1-R1-01 四个大文件上传日志（逐项 match 判定） | 工作底表（未上传） |
| `artifacts/R4/scope_quotes_excerpt.txt` | 6,680 B | `fedcc703ee3d…`（全值 `fedcc703ee3d67a6f1857fd768b34c57908e673af8ce7861a0f9ed0e0d38c9d8`） | Sam 原话逐字摘录（全文第 160–170 行） | 已上传（链接见附录） |
| `artifacts/R4/drive_sha_check.md` | 28,863 B | `3b6012579171…`（全值 `3b6012579171f05767086bd923f005fdc3d5efe70e46c8a075167aeddccdc96a`） | 阶段 2 最终核对表（95/95 MATCH） | 已上传（链接见附录） |

## 3. 阶段 2 补传清单（收到“各文件编辑已完成”通知后执行；通知前绝对不要上传）

### 3.1 原位更新（保持 Drive 文件 ID/链接不变）

`make_live3_results.py`、`live3_run.json`、`live3_verdict.json`、`capability_matrix.json`、`release_decision.md`、`report_validation.json`（6 个旧版）；另 `live3.md`、`report.json`、`report.html`、`review_package.md`、`scope_authorization.md` 以 R4 改后版本原位更新（`scope_authorization.md` 的修订性质待协调员定夺）。

### 3.2 新上传

`relaypatch/README.md`、`relaypatch/relaypatch/report.py`、`artifacts/W14/make_capability_matrix.py`、`tasks/progress.json`、`tasks/NEXT_ACTION.md`、`artifacts/W11/verification.md`、`relaypatch/relaypatch/verification/verifiers.py`、`relaypatch/tests/test_live3_adjudicator.py`、`relaypatch/tests/test_recovery.py`、`artifacts/R2/gpt_r2_verdict.md`、`artifacts/R2/gpt_r3_verdict.md`、`artifacts/R4/scope_quotes_excerpt.txt`。

### 3.3 Sam 原话 transcript：全文未上传、只传摘录及理由

- 全文：`~/workspace/agents/c993f9ae-da76-4077-9dc2-4b8985e96530/tool-output/context_fetch-call_01a20e25ec43741294bacf396a5a309a.txt`，86,021 B，199 行，SHA256 `53f7e4f03192ebfeb11d95dfb13f0f9d5ffe0aadc8ffc18a2a66141e7920b881`。两句原话在第 164–165 行（2026-11-24T12:44:50/57 GMT，message ID `31776980-ee16-46a6-8de0-78d32e85fd44` 与 `0b4d0837-3cb1-45db-8a0e-4bf13fbd2cfe`）。R3 检索漏了 `~/workspace/agents/*/tool-output/`，故误判“逐字检索零命中”。
- **全文不上传 Drive**（主 agent 定夺）：全文是一份 agent context-fetch transcript，除两句原话外还含 P032、SpiderQuant 等无关对话内容，全文上传会把无关内容暴露给审阅者。改为只传摘录文件 `artifacts/R4/scope_quotes_excerpt.txt`（全文第 160–170 行逐字复制，含两句原话及前后上下文；已扫无密钥内容，第 164 行仅含两个密钥文件路径引用）。
- “零命中”残留横扫见 `consistency_sweep.md` §2：`scope_authorization.md`（72、100、125、135 行）、`live3.md:131`、`review_package.md:55`、`tasks/NEXT_ACTION.md:12`；`scope_authorization.md:134` 的“03/04 零命中”是冻结文档检索的仍成立陈述，不得混同清理。

## 4. P1-R1-01 大文件（已上传并核对）

| 文件 | 大小 | SHA256 | Drive 文件 ID | 核对 |
|---|---|---|---|---|
| `artifacts/W12/results/live2_runs.jsonl` | 218,968,874 B（90,866 行） | `924d6fa91a00d36502ed09b3168a1cc3a3544434440f8838a0a3163a853dbf0d` | `1V-4AHr5Ui2QM7jWH_64Bk2Lmh9CCPOVP` | MATCH |
| `artifacts/W12/results/live3_runs.jsonl` | 636,399,015 B（244,980 行） | `3da20852700f7842b8d6583789b702727c4b8f4896edd32b7603569f04da0f08` | `1lAnNgNnaFIoZRZdg69JBZXqkxBG1kvmJ` | MATCH |
| `artifacts/W12/live2_costs.sqlite3` | 121,647,104 B（检查点合并后；初传 121,614,336 B 缺 WAL 中 69 行，阶段 2 已重传完整版） | `4b98473826cc43043ae1ba56af2f85a9e4483bceebf01f09d6f551814d48c966` | `1rfkpx5BmJ9yVB3a0siWaDh0_k1giHeFF` | MATCH |
| `artifacts/W12/live3_costs.sqlite3` | 206,761,984 B | `a0708d046a98649dc27a3c03e71f5ae7e86fb06feff6fd72cefd544fe8c4c993` | `1FaOX1oyvtHsW4gxImsqd3SH3-KmI5m9Y` | MATCH |

探针：128 MB 文件 109.18 秒上传成功、MD5 一致，速率约 1.17 MB/s；实测 636 MB 文件 141.4 秒。Drive API 上限 5,120 GB，不构成限制。详见 `consistency_sweep.md` §4。**阶段 2 补充：** `live2_costs.sqlite3` 初传的只是检查点前主文件（缺 WAL 中 69 行，`costs` 表 272,588 行）；01:14 WAL 检查点合并后主文件为 121,647,104 B（272,657 行），已原位重传并核对一致（SHA256 `4b984738…`）。R2 总清单记录的 `c39512d4…` 指检查点前主文件，本身无误。

## 5. 未解决的缺口（阶段 2 结束时）

1. `r4_send_draft.md` 已由协调员写成（2026-11-29 ~03:5x GMT）：磁盘路径 `artifacts/R4/r4_send_draft.md`（12,453 B）；**未上传 Drive**（阶段 2 的 97/97 核对已封存，不再追加文件），发送时以磁盘版为准。稿中 16 条 Drive 链接已逐条核对：与 `phase2_final_compare4.json`（97/97 MATCH）逐字比对一致，并经 Drive 连接器当场复核 15 个文件 ID + 文件夹，MD5 与磁盘逐项一致。
2. `r3_evidence_index.md` 表 B 的陈旧数字（`live3.md` 15,840 B / `review_package.md` 34,569 B）仍留在 R3 历史文件中——它是 R3 当时的记录，不改写；R4 文件一律以重核数字为准（见 `drive_sha_check.md`）。
3. R3 漏传原因与本次补传结果的准确表述，写进终报后由报告编辑员统一写入 `review_package.md`（本工作员不直接改该文件）。
4. `relaypatch/build/lib/relaypatch/report.py`（陈旧构建产物）未上传；`live2_costs.sqlite3` 的 WAL 伴生文件（现 0 B）未上传——两者均有意排除，见 `drive_sha_check.md` §2.4。

## 附录：Drive 链接总表（96 个文件，阶段 2 结束时；本文件自身链接见顶栏）

> 由最终核对底表（`phase2_final_compare3.json`，95 文件）+ `drive_sha_check.md` 上传记录生成。`r4_evidence_index.md` 本文件上传后目录共 97 个文件。
| Drive 文件名 | Drive 链接 | 磁盘路径 | 磁盘 SHA256（前 12 位） | 核对 |
|---|---|---|---|---|
| 02_EXECUTION_PLAN.md | https://docs.google.com/document/d/1VhNr-rQ1gYDzMlUNKJoqW3GHLEMBKYNh/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `02_EXECUTION_PLAN.md` | `eb4439f0c0b6…` | **MATCH** |
| 03_TECHNICAL_SPEC.md | https://docs.google.com/document/d/1oYCZyqOquVyDcaSrCZQusfRIhovfeiag/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `03_TECHNICAL_SPEC.md` | `64b2766eba76…` | **MATCH** |
| 04_EVALUATION_PROTOCOL.md | https://docs.google.com/document/d/10JsxUm2CDvVD3Dr77hwWlkm2aL1ZQzwQ/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `04_EVALUATION_PROTOCOL.md` | `347cd46d0ae5…` | **MATCH** |
| 07_NATIVE_RESEARCH_PLAN.md | https://docs.google.com/document/d/1mY7_4SrrQfTARMd3wlhJl-K5qjxswGIA/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `07_NATIVE_RESEARCH_PLAN.md` | `31f3c2f2b9a0…` | **MATCH** |
| MANIFEST.sha256 | https://drive.google.com/file/d/1ul-1zXAMjPhoLUviIHtfq0JbYozFPxHh/view?usp=drivesdk | `MANIFEST.sha256` | `d03676156393…` | **MATCH** |
| NEXT_ACTION.md | https://docs.google.com/document/d/1Sj2FiukF5LoxffkK1lVlMFRdOojrtrQQ/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `tasks/NEXT_ACTION.md` | `a90e61d02c50…` | **MATCH** |
| README.md | https://docs.google.com/document/d/1CjNTlrBWl_TA6iG0Qc0cJttMjAAeE32C/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `relaypatch/README.md` | `f9ccf8c44433…` | **MATCH** |
| adjudicator_fix.md | https://docs.google.com/document/d/1zqYqt9wM8Bbw16A-1FMBX4gX6YrZAdt-/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R3/adjudicator_fix.md` | `0087e17cb6d8…` | **MATCH** |
| attempt_ledger.csv | https://drive.google.com/file/d/1xK9sbkUsEIQNuMTDteTAc1A5QfQDf4Wh/view?usp=drivesdk | `artifacts/R3/attempt_ledger.csv` | `31da4916e58a…` | **MATCH** |
| attempt_reconciliation.md | https://docs.google.com/document/d/1G7QfYvpbNZb-5x8u2yal14Cup-rt5O0_/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R3/attempt_reconciliation.md` | `7877c9b06d00…` | **MATCH** |
| attempt_reconciliation_summary.json | https://drive.google.com/file/d/18YF2YWcu0cXe9CPHAxo7PWagJsU2hhJL/view?usp=drivesdk | `artifacts/R3/attempt_reconciliation_summary.json` | `0ed852b10e18…` | **MATCH** |
| build_attempt_ledger.py | https://drive.google.com/file/d/1AyTLBb1JdZt2RFUYI-bA6Y9hrdgt6E6_/view?usp=drivesdk | `artifacts/R3/build_attempt_ledger.py` | `c4f423a5ff4b…` | **MATCH** |
| capability_matrix.json | https://drive.google.com/file/d/1DxZViBlZsDnY3sYRg6uIzXoQf3D2hj7t/view?usp=drivesdk | `artifacts/W14/capability_matrix.json` | `69cc3a6e68ad…` | **MATCH** |
| cluster_bootstrap.json | https://drive.google.com/file/d/1NSfBA7rT78hnb9qOCgvT6GFG7VHEZBnp/view?usp=drivesdk | `artifacts/R3/cluster_bootstrap.json` | `2336f8d91f0f…` | **MATCH** |
| cluster_bootstrap.py | https://drive.google.com/file/d/1zi_U2ApuS1l0q-ml7xraHI6Kb-Aeya4F/view?usp=drivesdk | `artifacts/R3/cluster_bootstrap.py` | `9aa579fe65e5…` | **MATCH** |
| consistency_sweep.md | https://docs.google.com/document/d/1mTm6aWLyOv1lfEqmpDWp63K-44jNCMgS/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R4/consistency_sweep.md` | `5c2c1bc04f30…` | **MATCH** |
| cost_interval.md | https://docs.google.com/document/d/10qBik-Zf9gdj3OXt9V_ImrxkHsMZGCwm/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R4/cost_interval.md` | `d7244c49f5c8…` | **MATCH** |
| cost_recompute.json | https://drive.google.com/file/d/1D_J8d2Yx1HrflnugQGAsAwEb-P1UvaO_/view?usp=drivesdk | `artifacts/R4/cost_recompute.json` | `55ee002e26eb…` | **MATCH** |
| cost_recompute2.json | https://drive.google.com/file/d/1UNFaThvgIWpMtr3o8IY3ttStLO3j-pRz/view?usp=drivesdk | `artifacts/R4/cost_recompute2.json` | `f188179fc635…` | **MATCH** |
| drive_audit_r3.md | https://docs.google.com/document/d/1cA_HvYdux1aO1eIBr4_2UUsHlJzsayxo/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R4/drive_audit_r3.md` | `c10226af893b…` | **MATCH** |
| evidence_a_frozen_docs.md | https://docs.google.com/document/d/1ASyp7cd-K0pUqmlv_7L1RjgMXycZxMgw/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R2/evidence_a_frozen_docs.md` | `ee0b4f152bb9…` | **MATCH** |
| evidence_b_manifest.md | https://docs.google.com/document/d/1iE_pkfM4kl2udOcthS8HRUlLm2Q1wtXo/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R2/evidence_b_manifest.md` | `d4e500654f01…` | **MATCH** |
| evidence_c_prereg_timeline.md | https://docs.google.com/document/d/15NeRppF66ieGrrwiT-EY72obK5-dQZ-c/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R2/evidence_c_prereg_timeline.md` | `11008ad11871…` | **MATCH** |
| evidence_d_raw_records.md | https://docs.google.com/document/d/1vW-hLvegljkLYck7PDEL2upcun_2FsW0/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R2/evidence_d_raw_records.md` | `bd6c11fb4972…` | **MATCH** |
| evidence_f_reconciliation.md | https://docs.google.com/document/d/1Dx5NB986zvILZ9DIGsUdjq3HjZklL_Iy/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R2/evidence_f_reconciliation.md` | `d1eefaa865b1…` | **MATCH** |
| evidence_g_source_map.md | https://docs.google.com/document/d/1CU2WShMw5OWUNR4r4TFDI3ZszUpnMcYi/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R2/evidence_g_source_map.md` | `f9bda72b76bf…` | **MATCH** |
| evidence_h_w13.md | https://docs.google.com/document/d/1jEn8zIgvgfRs6CKnX3KZuIgoUy9s9PtC/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R2/evidence_h_w13.md` | `b09464daa7d7…` | **MATCH** |
| evidence_i_w14_secrets.md | https://docs.google.com/document/d/1ISt3SUU3GrlpZ8-_6bEoIGig54JojFot/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R2/evidence_i_w14_secrets.md` | `c8b17a2d82aa…` | **MATCH** |
| gpt_r2_verdict.md | https://docs.google.com/document/d/1i7NyEARkbUswPQJW87VKVCNDUICALGVz/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R2/gpt_r2_verdict.md` | `28e15b2aa2a1…` | **MATCH** |
| gpt_r3_verdict.md | https://docs.google.com/document/d/1KUga4K-L0WBNXHzZGwjQVHsTscstAT89/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R2/gpt_r3_verdict.md` | `27dfc0039368…` | **MATCH** |
| isolation_fix.md | https://docs.google.com/document/d/1W2gbNkqSo-KD_pUUtNrG1lNxQXw7xI4r/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R3/isolation_fix.md` | `715365e85d9f…` | **MATCH** |
| ledger_join_check.py | https://drive.google.com/file/d/1oqvxceUvzXgQMT0usk1NtTVl2gSEGdCQ/view?usp=drivesdk | `artifacts/W12/ledger_join_check.py` | `c94da57d8a75…` | **MATCH** |
| live2_cost_note.md | https://docs.google.com/document/d/1ysVszTevnAgX1a__WWfBsk16LK_Hw22g/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/W12/live2_cost_note.md` | `60d30530d686…` | **MATCH** |
| live2_costs.sqlite3 | https://drive.google.com/file/d/1rfkpx5BmJ9yVB3a0siWaDh0_k1giHeFF/view?usp=drivesdk | `artifacts/W12/live2_costs.sqlite3` | `4b98473826cc…` | **MATCH** |
| live2_preregistration.json | https://drive.google.com/file/d/1aERjbBfuaUq5yAJYKiA39NSCjcDCcjPR/view?usp=drivesdk | `artifacts/W12/live2_preregistration.json` | `7cf4326cb4a8…` | **MATCH** |
| live2_run.json | https://drive.google.com/file/d/1e1qrA_MEHVP1mRVSKCXXEVLCNXbyOnIg/view?usp=drivesdk | `artifacts/W12/results/live2_run.json` | `38837b3be33f…` | **MATCH** |
| live2_runs.jsonl | https://drive.google.com/file/d/1V-4AHr5Ui2QM7jWH_64Bk2Lmh9CCPOVP/view?usp=drivesdk | `artifacts/W12/results/live2_runs.jsonl` | `924d6fa91a00…` | **MATCH** |
| live2_tasks.json | https://drive.google.com/file/d/1nQwSrvx7M_bu8hzEPMgpVH-dqtyMOWtI/view?usp=drivesdk | `artifacts/W12/live2_tasks.json` | `01a2b15ec51c…` | **MATCH** |
| live2_verdict.json | https://drive.google.com/file/d/1DjnQPZa6DmjN_qodVm2v9BEPtJYrK2_l/view?usp=drivesdk | `artifacts/W12/results/live2_verdict.json` | `c95b688a543e…` | **MATCH** |
| live3.md | https://docs.google.com/document/d/1EtWl5dz1GWXPWL0J53ZsVuPr6rn5-xqQ/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/W12/live3.md` | `ca326291cae2…` | **MATCH** |
| live3.md.pre-r3.bak | https://drive.google.com/file/d/1UE51mBhPb5znPuay4VNf2ihrJWaWIZPB/view?usp=drivesdk | `artifacts/R3/live3.md.pre-r3.bak` | `3c342ddbc8c4…` | **MATCH** |
| live3_cost_note.md | https://docs.google.com/document/d/1cNwBZp8Xbwi8SxA9XCn-mtJVTXlcyN_J/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/W12/live3_cost_note.md` | `f2ca4cd45507…` | **MATCH** |
| live3_costs.sqlite3 | https://drive.google.com/file/d/1FaOX1oyvtHsW4gxImsqd3SH3-KmI5m9Y/view?usp=drivesdk | `artifacts/W12/live3_costs.sqlite3` | `a0708d046a98…` | **MATCH** |
| live3_preregistration.json | https://drive.google.com/file/d/1TzAVP_9R6a29Md81pVj5IGGTOEvJzach/view?usp=drivesdk | `artifacts/W12/live3_preregistration.json` | `24821d821c0b…` | **MATCH** |
| live3_run.json | https://drive.google.com/file/d/1FAw_acBpoVA_4HQoJ1tXr1s6M8z9lTmU/view?usp=drivesdk | `artifacts/W12/results/live3_run.json` | `2c47f9b3ae49…` | **MATCH** |
| live3_run.json.pre-r3.bak | https://drive.google.com/file/d/1imK4Zkx3yGWI1wCZhf8TlJOFwa8ky-1O/view?usp=drivesdk | `artifacts/R3/live3_run.json.pre-r3.bak` | `60e8716f515b…` | **MATCH** |
| live3_runs.jsonl | https://drive.google.com/file/d/1lAnNgNnaFIoZRZdg69JBZXqkxBG1kvmJ/view?usp=drivesdk | `artifacts/W12/results/live3_runs.jsonl` | `3da20852700f…` | **MATCH** |
| live3_verdict.json | https://drive.google.com/file/d/1yaCjkFTCSud3RqhijnRWV3pWO_vmZ45-/view?usp=drivesdk | `artifacts/W12/results/live3_verdict.json` | `8957569f7138…` | **MATCH** |
| live3_verdict.json.pre-r3.bak | https://drive.google.com/file/d/1crVhz2t8l7ZxiWDyLvESVsgxS4zdIYF_/view?usp=drivesdk | `artifacts/R3/live3_verdict.json.pre-r3.bak` | `b89257fa90a1…` | **MATCH** |
| make_capability_matrix.py | https://drive.google.com/file/d/1vcX5__SBoe2pkmhgiQ4uLEPsWIaYk2Oa/view?usp=drivesdk | `artifacts/W14/make_capability_matrix.py` | `4861809322da…` | **MATCH** |
| make_live2_results.py | https://drive.google.com/file/d/1k8OdlBc8-iSmZ_hODbowNvbJ3nlNsE6h/view?usp=drivesdk | `artifacts/W12/make_live2_results.py` | `550e9bda5bab…` | **MATCH** |
| make_live3_results.py | https://drive.google.com/file/d/1JenbTxsLkz5HwIGjMk0P2EVaVV5LLNdU/view?usp=drivesdk | `artifacts/W12/make_live3_results.py` | `77f48658d4e4…` | **MATCH** |
| make_live3_results.py.pre-r3.bak | https://drive.google.com/file/d/1uVFwJxGnc_AHjk-0B9wldCDAIcA7wDwZ/view?usp=drivesdk | `artifacts/R3/make_live3_results.py.pre-r3.bak` | `275ef98a04d2…` | **MATCH** |
| p2_corrections.md | https://docs.google.com/document/d/1hE6uZghKQW7-NJ75SJCwMC4z2KkCMOl-/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R2/p2_corrections.md` | `238d92388167…` | **MATCH** |
| p2_recheck.json | https://drive.google.com/file/d/1sqIp-HEY4CEiFq1PfxOkhv2I2Os0XZ1S/view?usp=drivesdk | `artifacts/R2/p2_recheck.json` | `befb294c9c7c…` | **MATCH** |
| progress.json | https://drive.google.com/file/d/1CjK5tU6r1RxrHoh7obkVkjbgMvpJtV5w/view?usp=drivesdk | `tasks/progress.json` | `b3251acd7236…` | **MATCH** |
| r2_evidence_index.md | https://docs.google.com/document/d/1RX5Qhd-IGdqjGBLXq-J0apfaVirEX-P7/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R2/r2_evidence_index.md` | `09eeee07fb5b…` | **MATCH** |
| r3_evidence_index.md | https://docs.google.com/document/d/1Kdiz1RjQO2t_DV9OcFL67H-JwqSGpye7/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R3/r3_evidence_index.md` | `d858819912f9…` | **MATCH** |
| r3_send_draft.md | https://docs.google.com/document/d/1XOqeFxMptBMLy8S-qS2RXP7x7BJhZt92/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R3/r3_send_draft.md` | `cec2cdb54129…` | **MATCH** |
| recompute_cost_interval.py | https://drive.google.com/file/d/1OivsDXWLbUYiVwHG51Ntm04Ou6gMEpbG/view?usp=drivesdk | `artifacts/R4/recompute_cost_interval.py` | `576099716e12…` | **MATCH** |
| recompute_cost_interval2.py | https://drive.google.com/file/d/18xOHiZMfMsWjDJlAn1fgl8LIuy7z4RBe/view?usp=drivesdk | `artifacts/R4/recompute_cost_interval2.py` | `e3c503ae43a1…` | **MATCH** |
| recompute_stratified.py | https://drive.google.com/file/d/1sWYcu9aFZkrJ6WXsKGb-u2W9RtaUNcMZ/view?usp=drivesdk | `artifacts/R3/recompute_stratified.py` | `1a8d52b210e5…` | **MATCH** |
| recompute_supplement.py | https://drive.google.com/file/d/1g0xtzmzLcMcYqD0QXdcY2h0-GAoQJZXV/view?usp=drivesdk | `artifacts/R3/recompute_supplement.py` | `c1dc20516d18…` | **MATCH** |
| reconciliation_check.py | https://drive.google.com/file/d/1nbep2Idq5458r1akHW_PWjOp_wEWbn-r/view?usp=drivesdk | `artifacts/W12/reconciliation_check.py` | `21f1ec229cbb…` | **MATCH** |
| relaypatch-r1-source.zip | https://drive.google.com/file/d/1I7xhzz-O9L3Mqyq9FN6kpiYXGexj8Al2/view?usp=drivesdk | `/home/hatch/workspace/relaypatch-r1-review/relaypatch-r1-source.zip` | `04aacb10364b…` | **MATCH** |
| release_decision.md | https://docs.google.com/document/d/1vkvmRPpJon7zhD3danjIfQMje54dmdN0/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/W14/release_decision.md` | `91f92ebf3046…` | **MATCH** |
| report.html | https://drive.google.com/file/d/1bmdVyFuXn4p8dZGHHX_QpJeGce5cO_LG/view?usp=drivesdk | `relaypatch/examples/report.html` | `10d28317a8a7…` | **MATCH** |
| report.json | https://drive.google.com/file/d/1dIxg_uinR05X46Ui3O9HweiGVWo7Xd3W/view?usp=drivesdk | `artifacts/W13/report.json` | `2bb37a1da7ed…` | **MATCH** |
| report.py | https://drive.google.com/file/d/14iNc7GYPwyrOuqWyEU3gi0sGtosqNNMc/view?usp=drivesdk | `relaypatch/relaypatch/report.py` | `ac76d7e916ba…` | **MATCH** |
| report_validation.json | https://drive.google.com/file/d/1Jdw9z5DuX_XdFH-j8o4JvTN7MmUmMnre/view?usp=drivesdk | `artifacts/W13/report_validation.json` | `d7514498d7cd…` | **MATCH** |
| required_material.md | https://docs.google.com/document/d/1kH5yxGLocI1oRu8uWRPu9qodsw69H30W/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R3/required_material.md` | `88522fd8a628…` | **MATCH** |
| rerun_r3.stderr | https://drive.google.com/file/d/1nf59n_j0-2yXgYj0WjAgSMS5E9TdJrWu/view?usp=drivesdk | `artifacts/R3/rerun_r3.stderr` | `e3b0c44298fc…` | **MATCH** |
| rerun_r3.stdout | https://drive.google.com/file/d/1L2EN6oZF083Ad69mVUtsRBL2b526QFPs/view?usp=drivesdk | `artifacts/R3/rerun_r3.stdout` | `f321f5e6ecf8…` | **MATCH** |
| review_package.md | https://docs.google.com/document/d/1NSXkUo4DWJjwS20kFKCQBkF6CPOk4i2C/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R1/review_package.md` | `f72b4a97bfb7…` | **MATCH** |
| scope_authorization.md | https://docs.google.com/document/d/1GbunR6S9O30TRTmvWNqGX54bHNVWc0Yh/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R3/scope_authorization.md` | `c92e330d8467…` | **MATCH** |
| scope_quotes_excerpt.txt | https://drive.google.com/file/d/1xg9OIKeBW5VjVvDufouwXWPDTuzEWqOQ/view?usp=drivesdk | `artifacts/R4/scope_quotes_excerpt.txt` | `fedcc703ee3d…` | **MATCH** |
| seed_sensitivity.py | https://drive.google.com/file/d/1ooVHPOPPt2YPczCB-GwomnwM14zDwdYK/view?usp=drivesdk | `artifacts/R3/seed_sensitivity.py` | `0728f67f2239…` | **MATCH** |
| sensitivity.json | https://drive.google.com/file/d/1U9kagqMNwZYOJq0RsiGDO73qsPP72wuc/view?usp=drivesdk | `artifacts/R2/sensitivity.json` | `b774a0f844a2…` | **MATCH** |
| sensitivity.md | https://docs.google.com/document/d/1JyDA4RcwTyA6p1Pyrg5AuDqyHUtH4JV4/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R2/sensitivity.md` | `cfc62c52aa55…` | **MATCH** |
| stratified_recompute.json | https://drive.google.com/file/d/164tlZOp-Lq8Eldu67RWcT4hnAhgpjmBL/view?usp=drivesdk | `artifacts/R3/stratified_recompute.json` | `e4755c00bbbd…` | **MATCH** |
| stratified_supplement.json | https://drive.google.com/file/d/1kVhVIAJIbAU3dQLXCdQSy263m74W9R8t/view?usp=drivesdk | `artifacts/R3/stratified_supplement.json` | `8d457efa79c0…` | **MATCH** |
| template_split.md | https://docs.google.com/document/d/1x-ctZRUe7ztvQHHRRx-wBoNosVEW-Wvr/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R3/template_split.md` | `54b3f75872b3…` | **MATCH** |
| template_stats.py | https://drive.google.com/file/d/11SREHewzJUvTH9dgWe6M4ZyamUt3pwEm/view?usp=drivesdk | `artifacts/R3/template_stats.py` | `3bd2a5d85496…` | **MATCH** |
| template_table.json | https://drive.google.com/file/d/1XNi79KTZWKPp5QnBoiGYJVyuE4H0CFlM/view?usp=drivesdk | `artifacts/R3/template_table.json` | `42d60a905c2c…` | **MATCH** |
| test_live3_adjudicator.py | https://drive.google.com/file/d/14Hp2L9YqPz6sAl5KCnn1BgfnSh52iSFx/view?usp=drivesdk | `relaypatch/tests/test_live3_adjudicator.py` | `4814baffb714…` | **MATCH** |
| test_recovery.py | https://drive.google.com/file/d/1xtg_z_V2p5dQbC-QYGV-DY3pMXoyyvRG/view?usp=drivesdk | `relaypatch/tests/test_recovery.py` | `7d65df6f1547…` | **MATCH** |
| tests_adjudicator.log | https://drive.google.com/file/d/1HRmHCKztuG2j65b2PlprwwiilnnKWtee/view?usp=drivesdk | `artifacts/R3/tests_adjudicator.log` | `6add9503f77c…` | **MATCH** |
| tests_python3.12.log | https://drive.google.com/file/d/1VPx8FJvodzdgojU3-9BDdgd1wcYBDPeq/view?usp=drivesdk | `artifacts/R3/tests_python3.12.log` | `d8c2394dc381…` | **MATCH** |
| tests_python3.log | https://drive.google.com/file/d/10YyiohvSvtK9Cm7MfbJfjuSZ-0fl4LAP/view?usp=drivesdk | `artifacts/R3/tests_python3.log` | `585623c26ee8…` | **MATCH** |
| verification.md | https://docs.google.com/document/d/1jWFl-igQt7byZKku8luOle_n6I4DqjOa/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/W11/verification.md` | `842e0acb6689…` | **MATCH** |
| verifiers.py | https://drive.google.com/file/d/1RTm8NrRnZFzKwzbDgc7WJjS9IziQP1J6/view?usp=drivesdk | `relaypatch/relaypatch/verification/verifiers.py` | `c5e0bed8176a…` | **MATCH** |
| verify_g3.py | https://drive.google.com/file/d/1tZwX9egK1Nf4-EbzYwqFsZBESn8fxj_0/view?usp=drivesdk | `artifacts/R4/verify_g3.py` | `7dd679054a8e…` | **MATCH** |
| verify_rerun.py | https://drive.google.com/file/d/11EwZW5_2HFt6zh54jdDvXpR9FJZSLUmT/view?usp=drivesdk | `artifacts/R3/verify_rerun.py` | `be03bdb1d357…` | **MATCH** |
| w11_sandbox.md | https://docs.google.com/document/d/1flsMSEtY_JGsgSHNRiuFaUlrHdnoxAUs/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R4/w11_sandbox.md` | `68aa79216459…` | **MATCH** |
| work_packages.json | https://drive.google.com/file/d/1UAySJ10xFX3-gz4Bf3z532VWd3uO1enJ/view?usp=drivesdk | `tasks/work_packages.json` | `7616705584b6…` | **MATCH** |
| drive_sha_check.md | https://docs.google.com/document/d/1eYb05616_ac7ma291o8vRjXUnL1rXaHW/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `artifacts/R4/drive_sha_check.md` | `3b6012579171…` | **MATCH** |
