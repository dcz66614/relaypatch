# RelayPatch R4 — Drive 审计报告：R3 漏传核查（drive_audit_r3.md）

- 审计员：第 1/6 号工作员（证据同步员），RelayPatch R4。
- 审计时间：2026-11-29 00:30 GMT（基准快照）；补充快照 2026-11-29 00:45 GMT。
- 方法：全部离线、零模型调用；未重跑 244,980 次调用。Drive 清单由连接器拉取（`drive files list`，文件夹 `RelayPatch-R1-R2-evidence`，ID `1O3wiWVKj9RhyGD19lyElv6quroHVuL0j`，`agent project auto` 下）；逐文件比对 Drive 的 `md5Checksum` + `size` 与磁盘重算的 MD5 + 大小；磁盘 SHA256 全部从原始文件重算。MD5 与大小同时一致即判定字节一致；任一不一致即判定旧版。机器可读底表：`artifacts/R4/drive_compare.json`（00:45 快照）、`artifacts/R4/drive_list_raw.json`（Drive 原始返回）。
- 结论先行：**R3 漏传 3 个核心修后文件 + 3 个 R3 改动文件，共 6 个 Drive 副本为旧版；另有 11 个 R3 改动文件根本不在 Drive 上。** 漏传的直接后果与任务背景一致：GPT 在 Drive 上实测 `make_live3_results.py` SHA256 `275ef98a…`（修前版），`live3_verdict.json` 仍为 PASS——因为 Drive 上的这三个文件确为修前版（见 §2 逐项证据：Drive MD5 与 `.pre-r3.bak` 逐字节相同）。

## 1. R3 改动过的所有文件（清单 a）

判定依据：`find -newermt "2026-11-28 22:58" ! -newermt "2026-11-29 00:30"`（R3 工作窗口）+ 文件内容核对。R3 证据文件本身（28 个）与总清单/发送稿（2 个）计入第 1 组；其余为 R3 各号工作员改动的文件。SQLite `-shm`/`-wal` 为瞬时文件，不计。

### 1.1 核心裁决修后文件（R3 工作的中心，恰恰漏传）

| 磁盘路径 | 修改时间 | 磁盘大小 | 磁盘 SHA256 | 改动内容 | 00:30 时 Drive 状态 |
|---|---|---|---|---|---|
| `artifacts/W12/make_live3_results.py` | 2026-11-28 23:02 | 66,967 B | `77f48658d4e42651a8f7e2e6be97cab5d2dac0f5947c06918a0525094e14a180` | 裁决器已修：成本完整性为 PASS 的必要条件；`decide_verdict` 在第 255 行 | **旧版**：Drive 63,512 B，MD5 `665d780d…` = 修前版 |
| `artifacts/W12/results/live3_run.json` | 2026-11-28 23:08 | 5,743,812 B | `2c47f9b3ae4937cac25ff5290c355d86798423ae7009026e10b93ee8bf5409aa` | verdict 由 PASS 改为 **INCONCLUSIVE**（重跑生成，23:08） | **旧版**：Drive 5,743,514 B，MD5 `12ba40d8…` = 修前版 |
| `artifacts/W12/results/live3_verdict.json` | 2026-11-28 23:08 | 3,694 B | `8957569f7138ea55d11d894d120175564c1e6e816a480ca213761d0eaa4ce447` | verdict 由 PASS 改为 **INCONCLUSIVE** | **旧版**：Drive 3,278 B，MD5 `3187e8cb…` = 修前版 |

核对：修前版 `.pre-r3.bak` 的 verdict 均实测为 PASS（`live3_verdict.json.pre-r3.bak` 与 `live3_run.json.pre-r3.bak` 的 verdict 字段）；修后磁盘版 verdict 均为 INCONCLUSIVE（`live3_verdict.json` 首行字段与 `live3_run.json` 的 verdict.reason 全文一致）。`make_live3_results.py` 磁盘 SHA256 `77f48658d4e4…` 与任务背景一致；Drive 版 SHA256 `275ef98a04d2fe4499c325725c83689b05238264d6adfdcfab338b25ee1214fe`（即 `.pre-r3.bak` 的 SHA256）与 GPT 实测的 Drive 版 `275ef98a…` 一致。

### 1.2 其他 R3 改动文件（报告/发行/能力矩阵/进度）

| 磁盘路径 | 修改时间 | 磁盘大小 | 磁盘 SHA256 | 改动内容 | 00:30 时 Drive 状态 |
|---|---|---|---|---|---|
| `artifacts/W12/live3.md` | 2026-11-28 23:54 | 15,904 B | `388dd87ea02b16edbed361e9a9ee6f5c6d4a4540d486ff7e9c531a463cf98b93` | 首行 verdict PASS→INCONCLUSIVE 等 7 项同步 | 最新（23:54 原位更新，MD5 一致） |
| `artifacts/W13/report.json` | 2026-11-28 23:37 | 30,271 B | `a3522607fd05c78e8ece25dae02c4f85309fb40c5c9c8621cad4515c194d8f19` | verdict 改 INCONCLUSIVE，重生成 | 最新（MD5 一致） |
| `relaypatch/examples/report.html` | 2026-11-28 23:37 | 23,372 B | `85a3b1d98bdfc43482c8a0d9fc09de2e3503918cd5981f6fdfcaf4f428ea94b4` | 随 report.json 重生成 | 最新（MD5 一致） |
| `artifacts/R1/review_package.md` | 2026-11-28 23:54 | 34,614 B | `d47a2d55fadcad250c32dd1b9f91da25a918cf6f8860a130bccdc7a232be1a41` | 新增 R3 一节，顶栏 R3 补审待发 | 最新（23:54 原位更新，MD5 一致） |
| `artifacts/W14/capability_matrix.json` | 2026-11-28 23:39 | 5,715 B | `5f1df9bd930cb043e6eb95c1aaf5b6b5e63acef098d3e877e8794020d3f4d7e4` | “PASS”改已探针事实；负例 9/9→10/10；测试数→260 | **旧版**：Drive 5,685 B（R2 版，改于 21:47） |
| `artifacts/W14/make_capability_matrix.py` | 2026-11-28 23:39 | 5,474 B | `0cb1f52137c34bcb4d8cad64b2a9c8fd24bf297ac0e648809b1a8d87adba96f4` | 能力矩阵生成脚本同步改动 | **缺失**：Drive 上无此文件 |
| `artifacts/W14/release_decision.md` | 2026-11-28 23:39 | 6,248 B | `1b89cc4cf06223fb3f791d8f3d9521af326508eff1c32881046d72e51732f126` | 新增 R3 一节；旧 wheel 标注不可作发行候选 | **旧版**：Drive 5,189 B（R2 版，改于 21:47） |
| `relaypatch/README.md` | 2026-11-28 23:37 | 9,766 B | `76f42c41f75af7dca60fa944cd3f55ecf3db6941465a2ba3838ca9489d1627db` | 新增 R3 状态注 | **缺失**：Drive 上无此文件 |
| `relaypatch/relaypatch/report.py` | 2026-11-28 23:36 | 44,303 B | `a6a6880686ac2e4b2cf7d3832c431a7ad66af2fa121a12d80e79e672f9e665f2` | limitations/failures note 同步 R3 | **缺失**：Drive 上无此文件 |
| `artifacts/W13/report_validation.json` | 2026-11-28 23:37 | 1,953 B | `d7514498d7cd9e1eaec274468d8bacd1706298665d94dbab1532b7f36ca7b124` | 随验证刷新：15/15 通过，INCONCLUSIVE | **旧版**：Drive 1,937 B（R2 版，改于 21:47） |
| `tasks/progress.json` | 2026-11-28 23:43 | 32,165 B | `2d153c1a32a93ac3a6af1121c52133ef97f496d3bb66d79f96a5398380d92299` | overall_status 改 `R2_FAIL_R3_PENDING` | **缺失**：Drive 上无此文件 |
| `tasks/NEXT_ACTION.md` | 2026-11-28 23:44 | 33,578 B | `d902cbda24bf960ff19f201f09d8abbe390ee63cd9dee8a75f7000f09835f076` | 顶栏改 R3 补审发送，新增 R3 同步一节 | **缺失**：Drive 上无此文件 |
| `artifacts/W11/verification.md` | 2026-11-28 23:35 | 4,604 B | `842e0acb6689d5ec7e8b23989fc27824b37d97dba5b09aa98f9c492afbe053fe` | 隔离修复（2 号）改动 | **缺失**：Drive 上无此文件 |
| `relaypatch/relaypatch/verification/verifiers.py` | 2026-11-28 23:34 | 28,636 B | `b852a57b799b2559884e827b45fb3299cb6c67a776de608abfe588444b50371d` | 隔离修复（2 号）改动 | **缺失**：Drive 上无此文件 |
| `relaypatch/tests/test_live3_adjudicator.py` | 2026-11-28 23:03 | 5,780 B | `4814baffb714a7063ca89946d1177c5e57786bba96c8ae926a01703499b0cb53` | 裁决器回归测试 | **缺失**：Drive 上无此文件 |
| `relaypatch/tests/test_recovery.py` | 2026-11-28 23:33 | 28,315 B | `8f09e2208076a6d8ca8b1bef9d2f34fe8bca8a8d2c93d8e3d53903d973629bd0` | 隔离修复回归测试 | **缺失**：Drive 上无此文件 |

### 1.3 R3 新增证据文件（28 个 + 总清单与发送稿）

全部位于 `artifacts/R3/`：`adjudicator_fix.md`、`attempt_ledger.csv`、`attempt_reconciliation.md`、`attempt_reconciliation_summary.json`、`build_attempt_ledger.py`、`cluster_bootstrap.json`、`cluster_bootstrap.py`、`isolation_fix.md`、`live3.md.pre-r3.bak`、`live3_run.json.pre-r3.bak`、`live3_verdict.json.pre-r3.bak`、`make_live3_results.py.pre-r3.bak`、`recompute_stratified.py`、`recompute_supplement.py`、`required_material.md`、`rerun_r3.stderr`、`rerun_r3.stdout`、`scope_authorization.md`、`seed_sensitivity.py`、`stratified_recompute.json`、`stratified_supplement.json`、`template_split.md`、`template_stats.py`、`template_table.json`、`tests_adjudicator.log`、`tests_python3.12.log`、`tests_python3.log`、`verify_rerun.py`，加 `r3_evidence_index.md` 与 `r3_send_draft.md`。30 个文件在 00:30 时 Drive 上全部最新（MD5 + 大小逐个一致；SHA256 见附录 A）。其中 4 个 `.pre-r3.bak` 是修前版备份——它们已上传，而对应的修后版（§1.1）未上传（见 §3）。

### 1.4 不在 R3 清单内、但与 R3 终审相关的磁盘新增文件

| 磁盘路径 | 修改时间 | 磁盘大小 | 磁盘 SHA256 | 说明 | 00:30 时 Drive 状态 |
|---|---|---|---|---|---|
| `artifacts/R2/gpt_r2_verdict.md` | 2026-11-29 00:22 | 7,027 B | `28e15b2aa2a19b79062acb2d7c0125c741fc47de4940eab586d5e353cfb1c2c8` | R2 终审裁决原文，主聊 00:20 补档（R3 包曾注明“R2 裁决原文未在磁盘上找到”，该缺口现已关闭）；含 `FINAL_VERDICT: FAIL` | **缺失** |
| `artifacts/R2/gpt_r3_verdict.md` | 2026-11-29 00:27 | 17,745 B | `27dfc0039368df7966c0ac4980e636f1bf6b2adbc30fbba82acbff2b41bc82bb` | R3 终审裁决原文，主聊 00:26 存档（云端浏览器任务 70c10411，R3 消息 00:10 发出，GPT 回复 00:22–00:25 取回）；第 479 行 `FINAL_VERDICT: FAIL` | **缺失** |

## 2. Drive 全量核对（清单 b）：70 个文件逐名

- Drive 目录在 00:30 时共 **70 个文件**（R2 的 40 个 + R3 的 30 个：28 证据 + 总清单 + 发送稿），与任务背景及 `r3_evidence_index.md` 的“核对”一节一致。无 `nextPageToken`，即一次拉取已取全。
- 核对方法：Drive `md5Checksum` + `size` 对磁盘重算 MD5 + 大小。**64 个 MATCH，6 个 MISMATCH，0 个缺失**（70 个 Drive 文件在磁盘上全部找得到对应路径；反向缺失见 §1.2/§1.4 的 11 个文件）。
- 6 个 MISMATCH（全部是 R3 改动过的文件；Drive 副本均为 R2 版或修前版）：

| Drive 文件名 | Drive 大小 / MD5（修改时间） | 磁盘大小 / MD5 / SHA256 | 定性 |
|---|---|---|---|
| `make_live3_results.py` | 63,512 B / `665d780d2b3cf238b197afbbc9eb5272`（2026-11-28 21:47） | 66,967 B / `b7b22a594f0672faac3258547e33bf44` / `77f48658d4e42651a8f7e2e6be97cab5d2dac0f5947c06918a0525094e14a180` | **旧版（修前）**：Drive MD5 与 `make_live3_results.py.pre-r3.bak` 的 MD5 `665d780d…` 完全相同；Drive SHA256 `275ef98a04d2…` = `.bak` 的 SHA256，与 GPT 实测一致 |
| `live3_run.json` | 5,743,514 B / `12ba40d8dc8f016947f51fc896850bef`（2026-11-28 21:46） | 5,743,812 B / `7e1726a1846b81d6f4279274b87da853` / `2c47f9b3ae4937cac25ff5290c355d86798423ae7009026e10b93ee8bf5409aa` | **旧版（修前）**：Drive MD5 与 `live3_run.json.pre-r3.bak` 的 MD5 完全相同；其 verdict 为 PASS |
| `live3_verdict.json` | 3,278 B / `3187e8cbda5eefd3f249723e584ddc57`（2026-11-28 21:46） | 3,694 B / `8d06f0fa210333a1260484584c856fd7` / `8957569f7138ea55d11d894d120175564c1e6e816a480ca213761d0eaa4ce447` | **旧版（修前）**：Drive MD5 与 `live3_verdict.json.pre-r3.bak` 的 MD5 完全相同；其 verdict 为 PASS |
| `capability_matrix.json` | 5,685 B / `9c94f53620e21daa51e2240c2c9ae0a9`（2026-11-28 21:47） | 5,715 B / `530b037b9813167d7e3b0b57822ff342` / `5f1df9bd930cb043e6eb95c1aaf5b6b5e63acef098d3e877e8794020d3f4d7e4` | **旧版（R2 版）**：Drive 仍为 R2 内容（“PASS”表述、负例 9/9、测试数 247） |
| `release_decision.md` | 5,189 B / `b9e1efd1c2892e9bd5b1fb06dbbdc482`（2026-11-28 21:47） | 6,248 B / `a6fe222197ed9fb8333639c336311946` / `1b89cc4cf06223fb3f791d8f3d9521af326508eff1c32881046d72e51732f126` | **旧版（R2 版）**：Drive 仍为 R2 内容（无 R3 一节、未标注旧 wheel 不可作发行候选） |
| `report_validation.json` | 1,937 B / `7d85208b904e7ff750eca8c7e01253b6`（2026-11-28 21:47） | 1,953 B / `4008de6dabd838001a82cd158bdb8142` / `d7514498d7cd9e1eaec274468d8bacd1706298665d94dbab1532b7f36ca7b124` | **旧版（R2 版）**：Drive 仍为 R2 验证结果 |

- 其余 64 个文件全部 MATCH，包括：4 个原位更新文件（`live3.md`、`review_package.md`、`report.json`、`report.html`，其中前两者为 23:54 协调员更正后的版本，见 §4）、28 个 R3 证据文件（含 4 个 `.bak`）、全部 R2 文件、4 个冻结文档、MANIFEST、源码 zip（`relaypatch-r1-source.zip`，磁盘路径在交接目录外 `~/workspace/relaypatch-r1-review/relaypatch-r1-source.zip`，MD5 一致）。
- 完整 70 行核对表见附录 A（00:45 快照，73 行——含 P1-R1-01 新传的 3 个大文件，见 §5 与 `consistency_sweep.md` §4；00:30 的 70 行是其子集，6 个 MISMATCH 与本节完全相同）。

## 3. 漏传原因分析（清单 c）

R3 上传清单漏掉 `make_live3_results.py` 与 `live3_verdict.json`（以及 `live3_run.json`，三者同因）的原因，按证据逐条认定如下：

1. **上传清单是任务指定的封闭清单，三个核心文件从未进入清单。** `r3_evidence_index.md` §6 原文：“新上传：`artifacts/R3/` 下 28 个文件” + “原位更新（ID 与链接不变）：`review_package.md`、`live3.md`、`report.json`、`report.html`” + “未上传说明（按任务指定清单）”。三个核心文件不在新上传的 28 个之内（它们不在 `artifacts/R3/` 下），也不在 4 个原位更新之内。7 号工作员执行的是清单，不是全盘同步；清单本身没有“R3 改动过的所有文件”这一项。`capability_matrix.json`、`release_decision.md`、`report_validation.json` 等 7 个文件同样因“不在任务指定的上传清单内”而未传（该文件 §C 表格自述），属同一机制、同一次遗漏。
2. **“核对”只数了已传的文件，从未把 Drive 与磁盘逐项比对。** 该文件“核对”一节原文：“R3 的 28 个文件：磁盘大小与 Drive 大小逐个核对一致……归档目录列出 70 个文件……R3 文件无缺失。” 70 = 40 + 30 的算术成立，但它只验证了“传了的东西都在”，没有验证“磁盘上改了的东西都传了”。`live3_run.json`、`live3_verdict.json`、`make_live3_results.py` 在 R2 时已在 Drive 上（同名文件早已存在），只数名字必然通过；内容新旧无人比对——直到 GPT 在 Drive 上实测出旧 SHA 才暴露。
3. **`.bak` 备份的上传制造了“已覆盖”的假象。** R3 把修前版以 `.pre-r3.bak` 之名上传了 4 份（`make_live3_results.py.pre-r3.bak` 等），而修后版原文件未动。上传记录里同时出现新旧两份同名近似文件时，若只看名字不看内容，极易误认“live3 相关的文件已同步”。Drive 上 `make_live3_results.py` 与其 `.bak` 的 MD5 完全相同（`665d780d…`），是这一机制留下的直接物证。
4. **R3 没有留下机器可读的上传日志，事后无法对账。** 全 workspace 只有 `artifacts/R2/drive_upload_log.jsonl`（R2 的 37 行）；`artifacts/R3/` 下无任何 `drive_upload_log.jsonl`。R3 的上传记录只存在于 `r3_evidence_index.md` 的叙述表格里，无法用脚本与磁盘文件清单做差集。附带发现：R2 的日志也只有 37 行，而 R2 实际上传了 40 个文件——`p2_corrections.md`、`r2_evidence_index.md`、`reconciliation_check.py` 三个文件在 Drive 上存在（修改时间 21:50–21:54）却无日志行，应为协调员事后补传未记入日志；同一类“日志不全”问题在 R2 已有先例。
5. **总清单自身的数字在最后一刻过时，未被重新核实。** `r3_evidence_index.md` 表 B 称 `live3.md` 15,840 B / SHA256 `ac553e5f…`、`review_package.md` 34,569 B / `77073cea…`，但磁盘与 Drive 在 23:54 协调员更正后均为 15,904 B / `388dd87e…` 与 34,614 B / `d47a2d55…`（两处 MD5 一致，内容为同一版本）；“核对”一节称 4 个更新文件“修改时间 2026-11-28T23:40–23:41Z”，实际 `live3.md` 与 `review_package.md` 的 Drive 修改时间为 23:54:26–27Z。说明总清单写成后文件又被改动并重新上传，但清单文字未同步更新。清单文字与磁盘不符时以磁盘为准——此处磁盘与 Drive 一致，错的是清单文字（阶段 2 的 `drive_sha_check.md` 须以重核数字为准，不得照抄表 B）。

以上 5 条中，第 1 条是直接原因，第 2 条是未能发现的机制原因，第 3 条是混淆因素，第 4、5 条是记录层面的次生问题。R4 的纠正：阶段 2 按本审计的 §6 清单逐项上传/原位更新并逐项重核 MD5，写出 `drive_sha_check.md`；此后任何一轮的上传清单必须以“磁盘改动文件全集与 Drive 的差集”生成，不得只凭任务指定的文件名清单。

## 4. 审计中磁盘仍在移动：00:45 第二快照（R4 编辑进行中）

00:45 的第二次全量核对（Drive 73 个文件：70 + P1-R1-01 新传的 3 个大文件）显示，R4 其他工作员正在改动共享文件，磁盘在审计过程中持续变化：

| 文件 | 00:30 磁盘 | 00:45 磁盘（SHA256） | Drive（未变） | 说明 |
|---|---|---|---|---|
| `artifacts/W12/live3.md` | 15,904 B（与 Drive 一致） | 17,916 B / `6acd139861bc0fe568cdbf43ed311151d9cda0b63c863e77d20655a8eec4bf5d` | 15,904 B | R4 报告编辑进行中；00:47 再变为 29,566 B，仍在改 |
| `artifacts/W13/report.json` | 30,271 B（与 Drive 一致） | 34,160 B / `5bba7b38129efab6d9facfadfb1f2c25d949171b676d55f0d2131c0e494a724b` | 30,271 B | R4 重生成进行中（00:39） |
| `relaypatch/examples/report.html` | 23,372 B（与 Drive 一致） | 27,116 B / `f71ebb34b2f3c14fa0241147f997380192e24d5db24775e739cd44a89c6a28b5` | 23,372 B | 同上（00:39） |
| `artifacts/R1/review_package.md` | 34,614 B（与 Drive 一致） | 35,058 B / `f689ce1f69ab28f71d15a1e4fc27a39b5be6fecf38e6dab0dc8dae96b8e17f3c` | 34,614 B | R4 报告编辑进行中（00:45） |
| `artifacts/R3/scope_authorization.md` | 22,842 B（与 Drive 一致） | 29,404 B / `c92e330d846753770d25f42f9fba2a2c885468bcbd8cec138299dae0fe8fada8` | 22,842 B | R3 冻结证据文件在 R4 被改动（00:45，+6,562 B）；是否属于冻结证据修订，需协调员定夺，本审计只记录事实 |

结论：**00:30 快照是本次审计对 R3 漏传的权威结论**（审计时磁盘处于 R3 终态）；00:45 快照仅证明 R4 编辑正在进行。阶段 2 必须在收到“各文件编辑已完成”通知后，以彼时磁盘为准重新核对全部文件，不得用本审计的 00:30/00:45 数字代替阶段 2 的重核。

## 5. 阶段 2 补传清单（初步，待“编辑已完成”通知后以最终磁盘为准执行）

**在通知到达前，绝对不要上传其中任何一项。**

### 5.1 原位更新（`files update`，保持 Drive 文件 ID/链接不变）——6 个

`make_live3_results.py`（Drive ID `1JenbTxsLkz5HwIGjMk0P2EVaVV5LLNdU`）、`live3_run.json`（`1FAw_acBpoVA_4HQoJ1tXr1s6M8z9lTmU`）、`live3_verdict.json`（`1yaCjkFTCSud3RqhijnRWV3pWO_vmZ45-`）、`capability_matrix.json`（`1DxZViBlZsDnY3sYRg6uIzXoQf3D2hj7t`）、`release_decision.md`（`1vkvmRPpJon7zhD3danjIfQMje54dmdN0`）、`report_validation.json`（`1Jdw9z5DuX_XdFH-j8o4JvTN7MmUmMnre`）。另：`live3.md`、`report.json`、`report.html`、`review_package.md`、`scope_authorization.md` 在 00:30 时与 Drive 一致，但 R4 编辑后已与 Drive 不一致，阶段 2 须以改后版本原位更新并重核（以前述通知后的磁盘为准）。

### 5.2 新上传（`+upload`，放入同一 Drive 目录）——11 个 + 1 个

- `relaypatch/README.md`、`relaypatch/relaypatch/report.py`、`artifacts/W14/make_capability_matrix.py`、`tasks/progress.json`、`tasks/NEXT_ACTION.md`、`artifacts/W11/verification.md`、`relaypatch/relaypatch/verification/verifiers.py`、`relaypatch/tests/test_live3_adjudicator.py`、`relaypatch/tests/test_recovery.py`（R3 改动、从未上 Drive；SHA256 见 §1.2）。
- `artifacts/R2/gpt_r2_verdict.md`、`artifacts/R2/gpt_r3_verdict.md`（R2/R3 裁决原文，见 §1.4；其中 `gpt_r3_verdict.md` 为主聊补充任务明确指定纳入）。
- `artifacts/R4/scope_quotes_excerpt.txt`（6,680 B，SHA256 `fedcc703ee3d67a6f1857fd768b34c57908e673af8ce7861a0f9ed0e0d38c9d8；Sam 原话逐字摘录，见 `consistency_sweep.md` §3；全文 transcript 不上传，理由同前）。
- 本审计报告 `artifacts/R4/drive_audit_r3.md`、横扫报告 `artifacts/R4/consistency_sweep.md`、阶段 2 核对表 `artifacts/R4/drive_sha_check.md`、R4 总清单 `artifacts/R4/r4_evidence_index.md`（草稿版已建，阶段 2 定稿）是否上传，由协调员定夺；若上传，同样逐项核对 SHA。

### 5.3 P1-R1-01 大文件

`live2_runs.jsonl`、`live3_runs.jsonl`、`live2_costs.sqlite3`、`live3_costs.sqlite3` 已于 00:39–00:51 全部上传并逐项核对 MD5 一致（四文件合计约 12.8 分钟；见 `consistency_sweep.md` §4 与 `artifacts/R4/p1_r1_01_upload_log.jsonl`）；阶段 2 须复核这 4 个文件的 Drive 副本 MD5 未变（它们是冻结的原始记录，磁盘不再改动）。

## 附录 A：Drive 全量核对表（00:45 快照，73 个文件）

> 00:30 的 70 文件快照是其子集：00:45 比 00:30 多 3 个 P1-R1-01 文件（`live2_runs.jsonl`、`live3_runs.jsonl`、`live2_costs.sqlite3`，均为 MATCH）；其余 70 个文件的 Drive 一侧（大小/MD5/修改时间）与 00:30 完全相同，变化只在磁盘一侧（§4 的 5 个文件）。00:30 的 6 个 MISMATCH 在 00:45 仍为 MISMATCH，另新增 5 个 MISMATCH（§4 的 5 个文件，磁盘在 R4 编辑中）。

| # | Drive 文件名 | Drive 大小 | Drive MD5 | Drive 修改时间 (UTC) | 磁盘路径 | 磁盘大小 | 磁盘 MD5 | 磁盘 SHA256 | 结论 |
|---:|---|---|---|---|---|---|---|---|---|
| 1 | 02_EXECUTION_PLAN.md | 26751 | `b999d7f59b5a…` | 2026-11-28T21:47:14.722Z | `02_EXECUTION_PLAN.md` | 26751 | `b999d7f59b5a…` | `eb4439f0c0b6…` | **MATCH** |
| 2 | 03_TECHNICAL_SPEC.md | 16747 | `99aa72418413…` | 2026-11-28T21:47:16.322Z | `03_TECHNICAL_SPEC.md` | 16747 | `99aa72418413…` | `64b2766eba76…` | **MATCH** |
| 3 | 04_EVALUATION_PROTOCOL.md | 12851 | `f799c5e51cd2…` | 2026-11-28T21:47:18.110Z | `04_EVALUATION_PROTOCOL.md` | 12851 | `f799c5e51cd2…` | `347cd46d0ae5…` | **MATCH** |
| 4 | 07_NATIVE_RESEARCH_PLAN.md | 20423 | `cfb5b4634275…` | 2026-11-28T21:47:19.813Z | `07_NATIVE_RESEARCH_PLAN.md` | 20423 | `cfb5b4634275…` | `31f3c2f2b9a0…` | **MATCH** |
| 5 | MANIFEST.sha256 | 9604 | `a8a9ab2f1478…` | 2026-11-28T21:47:23.591Z | `MANIFEST.sha256` | 9604 | `a8a9ab2f1478…` | `d03676156393…` | **MATCH** |
| 6 | adjudicator_fix.md | 10589 | `0aade3097c38…` | 2026-11-28T23:41:29.201Z | `artifacts/R3/adjudicator_fix.md` | 10589 | `0aade3097c38…` | `0087e17cb6d8…` | **MATCH** |
| 7 | attempt_ledger.csv | 311074 | `46ca9133b563…` | 2026-11-28T23:41:31.171Z | `artifacts/R3/attempt_ledger.csv` | 311074 | `46ca9133b563…` | `31da4916e58a…` | **MATCH** |
| 8 | attempt_reconciliation.md | 24264 | `83fabcbc7fb0…` | 2026-11-28T23:41:33.196Z | `artifacts/R3/attempt_reconciliation.md` | 24264 | `83fabcbc7fb0…` | `0f66936616b4…` | **MATCH** |
| 9 | attempt_reconciliation_summary.json | 4147 | `1ee79a239114…` | 2026-11-28T23:41:35.209Z | `artifacts/R3/attempt_reconciliation_summary.json` | 4147 | `1ee79a239114…` | `0ed852b10e18…` | **MATCH** |
| 10 | build_attempt_ledger.py | 18341 | `5fabbc608bcc…` | 2026-11-28T23:41:37.158Z | `artifacts/R3/build_attempt_ledger.py` | 18341 | `5fabbc608bcc…` | `c4f423a5ff4b…` | **MATCH** |
| 11 | capability_matrix.json | 5685 | `9c94f53620e2…` | 2026-11-28T21:47:12.674Z | `artifacts/W14/capability_matrix.json` | 5715 | `530b037b9813…` | `5f1df9bd930c…` | **MISMATCH** |
| 12 | cluster_bootstrap.json | 7732 | `3c203f458fe0…` | 2026-11-28T23:41:38.715Z | `artifacts/R3/cluster_bootstrap.json` | 7732 | `3c203f458fe0…` | `2336f8d91f0f…` | **MATCH** |
| 13 | cluster_bootstrap.py | 8455 | `4a48311df12b…` | 2026-11-28T23:41:40.218Z | `artifacts/R3/cluster_bootstrap.py` | 8455 | `4a48311df12b…` | `9aa579fe65e5…` | **MATCH** |
| 14 | evidence_a_frozen_docs.md | 8706 | `200d4e775a7e…` | 2026-11-28T21:46:24.390Z | `artifacts/R2/evidence_a_frozen_docs.md` | 8706 | `200d4e775a7e…` | `ee0b4f152bb9…` | **MATCH** |
| 15 | evidence_b_manifest.md | 26118 | `96e3f36061ff…` | 2026-11-28T21:46:26.136Z | `artifacts/R2/evidence_b_manifest.md` | 26118 | `96e3f36061ff…` | `d4e500654f01…` | **MATCH** |
| 16 | evidence_c_prereg_timeline.md | 27912 | `e6755a85cc61…` | 2026-11-28T21:46:27.988Z | `artifacts/R2/evidence_c_prereg_timeline.md` | 27912 | `e6755a85cc61…` | `11008ad11871…` | **MATCH** |
| 17 | evidence_d_raw_records.md | 3707 | `a7cfbd627c03…` | 2026-11-28T21:46:29.882Z | `artifacts/R2/evidence_d_raw_records.md` | 3707 | `a7cfbd627c03…` | `bd6c11fb4972…` | **MATCH** |
| 18 | evidence_f_reconciliation.md | 7999 | `28f0dc729780…` | 2026-11-28T21:50:59.781Z | `artifacts/R2/evidence_f_reconciliation.md` | 7999 | `28f0dc729780…` | `d1eefaa865b1…` | **MATCH** |
| 19 | evidence_g_source_map.md | 41967 | `5c1710524fdd…` | 2026-11-28T21:46:33.479Z | `artifacts/R2/evidence_g_source_map.md` | 41967 | `5c1710524fdd…` | `f9bda72b76bf…` | **MATCH** |
| 20 | evidence_h_w13.md | 17148 | `55948e0744b5…` | 2026-11-28T21:46:35.157Z | `artifacts/R2/evidence_h_w13.md` | 17148 | `55948e0744b5…` | `b09464daa7d7…` | **MATCH** |
| 21 | evidence_i_w14_secrets.md | 24461 | `7f8f4f7f3d84…` | 2026-11-28T21:46:36.859Z | `artifacts/R2/evidence_i_w14_secrets.md` | 24461 | `7f8f4f7f3d84…` | `c8b17a2d82aa…` | **MATCH** |
| 22 | isolation_fix.md | 15534 | `8e2beef9c330…` | 2026-11-28T23:50:54.464Z | `artifacts/R3/isolation_fix.md` | 15534 | `8e2beef9c330…` | `715365e85d9f…` | **MATCH** |
| 23 | ledger_join_check.py | 2974 | `8cf0f564fe6e…` | 2026-11-28T21:47:30.948Z | `artifacts/W12/ledger_join_check.py` | 2974 | `8cf0f564fe6e…` | `c94da57d8a75…` | **MATCH** |
| 24 | live2_cost_note.md | 9399 | `c4ea70d5ff76…` | 2026-11-28T21:47:34.646Z | `artifacts/W12/live2_cost_note.md` | 9399 | `c4ea70d5ff76…` | `60d30530d686…` | **MATCH** |
| 25 | live2_costs.sqlite3 | 121614336 | `7b95fca4f08f…` | 2026-11-29T00:43:48.186Z | `artifacts/W12/live2_costs.sqlite3` | 121614336 | `7b95fca4f08f…` | `c39512d4e781…` | **MATCH** |
| 26 | live2_preregistration.json | 8274 | `6e852dbf6884…` | 2026-11-28T21:47:03.002Z | `artifacts/W12/live2_preregistration.json` | 8274 | `6e852dbf6884…` | `7cf4326cb4a8…` | **MATCH** |
| 27 | live2_run.json | 15823120 | `6aa0936e79f8…` | 2026-11-28T21:46:55.986Z | `artifacts/W12/results/live2_run.json` | 15823120 | `6aa0936e79f8…` | `38837b3be33f…` | **MATCH** |
| 28 | live2_runs.jsonl | 218968874 | `cfb4b792ef61…` | 2026-11-29T00:39:47.665Z | `artifacts/W12/results/live2_runs.jsonl` | 218968874 | `cfb4b792ef61…` | `924d6fa91a00…` | **MATCH** |
| 29 | live2_tasks.json | 6177232 | `f0ac377482ad…` | 2026-11-28T21:47:01.016Z | `artifacts/W12/live2_tasks.json` | 6177232 | `f0ac377482ad…` | `01a2b15ec51c…` | **MATCH** |
| 30 | live2_verdict.json | 2199 | `f5bf47042db6…` | 2026-11-28T21:46:47.620Z | `artifacts/W12/results/live2_verdict.json` | 2199 | `f5bf47042db6…` | `c95b688a543e…` | **MATCH** |
| 31 | live3.md | 15904 | `cbbd9ca26e00…` | 2026-11-28T23:54:26.682Z | `artifacts/W12/live3.md` | 17916 | `ff74a52d001e…` | `6acd139861bc…` | **MISMATCH** |
| 32 | live3.md.pre-r3.bak | 6871 | `9602c39f25e2…` | 2026-11-28T23:41:41.992Z | `artifacts/R3/live3.md.pre-r3.bak` | 6871 | `9602c39f25e2…` | `3c342ddbc8c4…` | **MATCH** |
| 33 | live3_cost_note.md | 16482 | `9c27e2edfd76…` | 2026-11-28T21:47:32.681Z | `artifacts/W12/live3_cost_note.md` | 16482 | `9c27e2edfd76…` | `573f711edb6c…` | **MATCH** |
| 34 | live3_preregistration.json | 13823 | `3e1c9a6e8d99…` | 2026-11-28T21:47:04.858Z | `artifacts/W12/live3_preregistration.json` | 13823 | `3e1c9a6e8d99…` | `24821d821c0b…` | **MATCH** |
| 35 | live3_run.json | 5743514 | `12ba40d8dc8f…` | 2026-11-28T21:46:45.814Z | `artifacts/W12/results/live3_run.json` | 5743812 | `7e1726a1846b…` | `2c47f9b3ae49…` | **MISMATCH** |
| 36 | live3_run.json.pre-r3.bak | 5743514 | `12ba40d8dc8f…` | 2026-11-28T23:41:45.161Z | `artifacts/R3/live3_run.json.pre-r3.bak` | 5743514 | `12ba40d8dc8f…` | `60e8716f515b…` | **MATCH** |
| 37 | live3_runs.jsonl | 636399015 | `d6e7c74bcceb…` | 2026-11-29T00:42:09.596Z | `artifacts/W12/results/live3_runs.jsonl` | 636399015 | `d6e7c74bcceb…` | `3da20852700f…` | **MATCH** |
| 38 | live3_verdict.json | 3278 | `3187e8cbda5e…` | 2026-11-28T21:46:42.093Z | `artifacts/W12/results/live3_verdict.json` | 3694 | `8d06f0fa2103…` | `8957569f7138…` | **MISMATCH** |
| 39 | live3_verdict.json.pre-r3.bak | 3278 | `3187e8cbda5e…` | 2026-11-28T23:41:46.910Z | `artifacts/R3/live3_verdict.json.pre-r3.bak` | 3278 | `3187e8cbda5e…` | `b89257fa90a1…` | **MATCH** |
| 40 | make_live2_results.py | 44898 | `492c59fb80f1…` | 2026-11-28T21:47:29.240Z | `artifacts/W12/make_live2_results.py` | 44898 | `492c59fb80f1…` | `550e9bda5bab…` | **MATCH** |
| 41 | make_live3_results.py | 63512 | `665d780d2b3c…` | 2026-11-28T21:47:27.349Z | `artifacts/W12/make_live3_results.py` | 66967 | `b7b22a594f06…` | `77f48658d4e4…` | **MISMATCH** |
| 42 | make_live3_results.py.pre-r3.bak | 63512 | `665d780d2b3c…` | 2026-11-28T23:41:49.257Z | `artifacts/R3/make_live3_results.py.pre-r3.bak` | 63512 | `665d780d2b3c…` | `275ef98a04d2…` | **MATCH** |
| 43 | p2_corrections.md | 6933 | `27d3243aa0d2…` | 2026-11-28T21:54:17.081Z | `artifacts/R2/p2_corrections.md` | 6933 | `27d3243aa0d2…` | `238d92388167…` | **MATCH** |
| 44 | p2_recheck.json | 6306 | `ce12f981d297…` | 2026-11-28T21:46:22.772Z | `artifacts/R2/p2_recheck.json` | 6306 | `ce12f981d297…` | `befb294c9c7c…` | **MATCH** |
| 45 | r2_evidence_index.md | 16501 | `34737df5dbe8…` | 2026-11-28T21:54:20.477Z | `artifacts/R2/r2_evidence_index.md` | 16501 | `34737df5dbe8…` | `09eeee07fb5b…` | **MATCH** |
| 46 | r3_evidence_index.md | 16922 | `29ba7ff76876…` | 2026-11-28T23:54:26.617Z | `artifacts/R3/r3_evidence_index.md` | 16922 | `29ba7ff76876…` | `d858819912f9…` | **MATCH** |
| 47 | r3_send_draft.md | 7720 | `e1dbc6ca072b…` | 2026-11-28T23:45:50.512Z | `artifacts/R3/r3_send_draft.md` | 7720 | `e1dbc6ca072b…` | `cec2cdb54129…` | **MATCH** |
| 48 | recompute_stratified.py | 20892 | `06baa0f39565…` | 2026-11-28T23:41:51.397Z | `artifacts/R3/recompute_stratified.py` | 20892 | `06baa0f39565…` | `1a8d52b210e5…` | **MATCH** |
| 49 | recompute_supplement.py | 6336 | `3c3660ee5d44…` | 2026-11-28T23:41:53.547Z | `artifacts/R3/recompute_supplement.py` | 6336 | `3c3660ee5d44…` | `c1dc20516d18…` | **MATCH** |
| 50 | reconciliation_check.py | 3168 | `9dd251a860ca…` | 2026-11-28T21:50:49.300Z | `artifacts/W12/reconciliation_check.py` | 3168 | `9dd251a860ca…` | `21f1ec229cbb…` | **MATCH** |
| 51 | relaypatch-r1-source.zip | 8918219 | `eb1679fcc1c7…` | 2026-11-28T21:47:38.249Z | `/home/hatch/workspace/relaypatch-r1-review/relaypatch-r1-source.zip` | 8918219 | `eb1679fcc1c7…` | `04aacb10364b…` | **MATCH** |
| 52 | release_decision.md | 5189 | `b9e1efd1c289…` | 2026-11-28T21:47:10.709Z | `artifacts/W14/release_decision.md` | 6248 | `a6fe222197ed…` | `1b89cc4cf062…` | **MISMATCH** |
| 53 | report.html | 23372 | `0bbdd8c57cc7…` | 2026-11-28T23:41:11.832Z | `relaypatch/examples/report.html` | 27116 | `38f491d556ee…` | `f71ebb34b2f3…` | **MISMATCH** |
| 54 | report.json | 30271 | `7f2c6c51eaad…` | 2026-11-28T23:41:08.021Z | `artifacts/W13/report.json` | 34160 | `618397f104cb…` | `5bba7b38129e…` | **MISMATCH** |
| 55 | report_validation.json | 1937 | `7d85208b904e…` | 2026-11-28T21:47:08.806Z | `artifacts/W13/report_validation.json` | 1953 | `4008de6dabd8…` | `d7514498d7cd…` | **MISMATCH** |
| 56 | required_material.md | 36388 | `1ccf9dbdb6d3…` | 2026-11-28T23:41:55.578Z | `artifacts/R3/required_material.md` | 36388 | `1ccf9dbdb6d3…` | `88522fd8a628…` | **MATCH** |
| 57 | rerun_r3.stderr | 0 | `d41d8cd98f00…` | 2026-11-28T23:41:57.689Z | `artifacts/R3/rerun_r3.stderr` | 0 | `d41d8cd98f00…` | `e3b0c44298fc…` | **MATCH** |
| 58 | rerun_r3.stdout | 182 | `d5119130cbfc…` | 2026-11-28T23:41:59.463Z | `artifacts/R3/rerun_r3.stdout` | 182 | `d5119130cbfc…` | `f321f5e6ecf8…` | **MATCH** |
| 59 | review_package.md | 34614 | `f3cbda7b4e16…` | 2026-11-28T23:54:27.336Z | `artifacts/R1/review_package.md` | 35058 | `544af298526c…` | `f689ce1f69ab…` | **MISMATCH** |
| 60 | scope_authorization.md | 22842 | `31938004152e…` | 2026-11-28T23:42:01.214Z | `artifacts/R3/scope_authorization.md` | 29404 | `bfe2fdc895a4…` | `c92e330d8467…` | **MISMATCH** |
| 61 | seed_sensitivity.py | 1855 | `4e5623612d02…` | 2026-11-28T23:42:03.027Z | `artifacts/R3/seed_sensitivity.py` | 1855 | `4e5623612d02…` | `0728f67f2239…` | **MATCH** |
| 62 | sensitivity.json | 8728 | `b26498904ae4…` | 2026-11-28T21:46:20.865Z | `artifacts/R2/sensitivity.json` | 8728 | `b26498904ae4…` | `b774a0f844a2…` | **MATCH** |
| 63 | sensitivity.md | 6160 | `8d53bcda696f…` | 2026-11-28T21:46:18.931Z | `artifacts/R2/sensitivity.md` | 6160 | `8d53bcda696f…` | `cfc62c52aa55…` | **MATCH** |
| 64 | stratified_recompute.json | 30134 | `762bdaa4cfa5…` | 2026-11-28T23:42:04.733Z | `artifacts/R3/stratified_recompute.json` | 30134 | `762bdaa4cfa5…` | `e4755c00bbbd…` | **MATCH** |
| 65 | stratified_supplement.json | 3650 | `1e5a61e93402…` | 2026-11-28T23:42:06.175Z | `artifacts/R3/stratified_supplement.json` | 3650 | `1e5a61e93402…` | `8d457efa79c0…` | **MATCH** |
| 66 | template_split.md | 27044 | `b25ac260e2ec…` | 2026-11-28T23:42:08.075Z | `artifacts/R3/template_split.md` | 27044 | `b25ac260e2ec…` | `54b3f75872b3…` | **MATCH** |
| 67 | template_stats.py | 3665 | `21a1cb9cf5b8…` | 2026-11-28T23:42:09.829Z | `artifacts/R3/template_stats.py` | 3665 | `21a1cb9cf5b8…` | `3bd2a5d85496…` | **MATCH** |
| 68 | template_table.json | 4862 | `e0115010d633…` | 2026-11-28T23:42:11.696Z | `artifacts/R3/template_table.json` | 4862 | `e0115010d633…` | `42d60a905c2c…` | **MATCH** |
| 69 | tests_adjudicator.log | 1128 | `caebe503e436…` | 2026-11-28T23:42:13.552Z | `artifacts/R3/tests_adjudicator.log` | 1128 | `caebe503e436…` | `6add9503f77c…` | **MATCH** |
| 70 | tests_python3.12.log | 14114 | `58f1f6833f31…` | 2026-11-28T23:42:15.229Z | `artifacts/R3/tests_python3.12.log` | 14114 | `58f1f6833f31…` | `d8c2394dc381…` | **MATCH** |
| 71 | tests_python3.log | 14112 | `af58554d2a01…` | 2026-11-28T23:42:16.916Z | `artifacts/R3/tests_python3.log` | 14112 | `af58554d2a01…` | `585623c26ee8…` | **MATCH** |
| 72 | verify_rerun.py | 4692 | `3c9ec0b17029…` | 2026-11-28T23:42:18.761Z | `artifacts/R3/verify_rerun.py` | 4692 | `3c9ec0b17029…` | `be03bdb1d357…` | **MATCH** |
| 73 | work_packages.json | 53596 | `7e622bc81ddd…` | 2026-11-28T21:47:25.588Z | `tasks/work_packages.json` | 53596 | `7e622bc81ddd…` | `7616705584b6…` | **MATCH** |
