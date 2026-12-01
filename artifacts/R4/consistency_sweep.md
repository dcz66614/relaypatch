# RelayPatch R4 — 证据一致性横扫（consistency_sweep.md，草稿版）

- 横扫员：第 1/6 号工作员（证据同步员），RelayPatch R4。
- 状态：**定稿**（2026-11-29 01:39 GMT，阶段 2 完成后定稿；草稿版为 00:51）。
- 方法：全部离线、零模型调用；未重跑 244,980 次调用。所有数字以磁盘为准，从原始文件重算；报告文字与磁盘不符时以磁盘为准。
- 底表：`artifacts/R4/drive_audit_r3.md`（R3 漏传审计全文，含 00:30/00:45 两次快照与 73 行全量核对表）、`artifacts/R4/drive_compare.json`（机器可读核对底表，00:45 快照）、`artifacts/R4/drive_list_raw.json`（Drive 原始返回，00:45 快照）、`artifacts/R4/phase2_inventory.json`（阶段 2 开始时磁盘现状重算）、`artifacts/R4/phase2_upload_log.jsonl`（阶段 2 逐项上传与核对日志）、`artifacts/R4/drive_sha_check.md`（阶段 2 最终核对表）。

## 1. Drive 与磁盘逐文件核对（R3 全部 30 个文件 + 本轮全部改动）

### 1.1 基准快照（2026-11-29 00:30 GMT，R3 终态）

Drive 目录 `RelayPatch-R1-R2-evidence` 共 70 个文件（R2 的 40 个 + R3 的 30 个），逐个比对 MD5 + 大小：**64 个 MATCH，6 个 MISMATCH**。

6 个不一致（Drive 副本均为旧版；磁盘 SHA256 已重算）：

| 文件 | Drive（旧版） | 磁盘（修后版） | 修复（阶段 2） |
|---|---|---|---|
| `make_live3_results.py` | 63,512 B，MD5 `665d780d…`，SHA256 `275ef98a04d2…`（= 修前 `.bak`；与 GPT 实测一致） | 66,967 B，SHA256 `77f48658d4e42651a8f7e2e6be97cab5d2dac0f5947c06918a0525094e14a180` | 原位更新 |
| `live3_run.json` | 5,743,514 B，MD5 `12ba40d8…`（= 修前 `.bak`），verdict PASS | 5,743,812 B，SHA256 `2c47f9b3ae4937cac25ff5290c355d86798423ae7009026e10b93ee8bf5409aa`，verdict INCONCLUSIVE | 原位更新 |
| `live3_verdict.json` | 3,278 B，MD5 `3187e8cb…`（= 修前 `.bak`），verdict PASS | 3,694 B，SHA256 `8957569f7138ea55d11d894d120175564c1e6e816a480ca213761d0eaa4ce447`，verdict INCONCLUSIVE | 原位更新 |
| `capability_matrix.json` | 5,685 B（R2 版） | 5,715 B，SHA256 `5f1df9bd930cb043e6eb95c1aaf5b6b5e63acef098d3e877e8794020d3f4d7e4` | 原位更新 |
| `release_decision.md` | 5,189 B（R2 版） | 6,248 B，SHA256 `1b89cc4cf06223fb3f791d8f3d9521af326508eff1c32881046d72e51732f126` | 原位更新 |
| `report_validation.json` | 1,937 B（R2 版） | 1,953 B，SHA256 `d7514498d7cd9e1eaec274468d8bacd1706298665d94dbab1532b7f36ca7b124` | 原位更新 |

其余 64 个文件在 00:30 时全部 MATCH，包括 R3 的全部 28 个新证据文件、4 个原位更新文件（`live3.md`、`review_package.md`、`report.json`、`report.html`）、全部 R2 文件。

### 1.2 磁盘在审计中移动：00:45 第二快照（R4 编辑进行中）

00:45 重核时，R4 报告编辑员正在改动共享文件，5 个文件磁盘已变、Drive 未变，新增 5 个 MISMATCH：`live3.md`（→17,916 B，00:47 再变为 29,566 B）、`report.json`（→34,160 B）、`report.html`（→27,116 B）、`review_package.md`（→35,058 B）、`artifacts/R3/scope_authorization.md`（→29,404 B；R3 冻结证据文件被改动，需协调员定夺是否属于冻结证据修订）。**阶段 2 必须以通知后的磁盘为准重新核对全部文件，不得用 00:30/00:45 的数字代替重核。**

### 1.3 漏传的磁盘文件（R3 改动、从未上 Drive）

`relaypatch/README.md`、`relaypatch/relaypatch/report.py`、`artifacts/W14/make_capability_matrix.py`、`tasks/progress.json`、`tasks/NEXT_ACTION.md`、`artifacts/W11/verification.md`、`relaypatch/relaypatch/verification/verifiers.py`、`relaypatch/tests/test_live3_adjudicator.py`、`relaypatch/tests/test_recovery.py`（SHA256 见 `drive_audit_r3.md` §1.2）；`artifacts/R2/gpt_r2_verdict.md`（7,027 B）、`artifacts/R2/gpt_r3_verdict.md`（17,745 B，含第 479 行 `FINAL_VERDICT: FAIL`）。以上 11 个文件列入阶段 2 新上传清单。

### 1.4 本轮不一致清单（阶段 2 已全部修复并重核，见 `drive_sha_check.md`）

- [x] 6 个旧版文件原位更新并重核 MD5 一致（§1.1；阶段 2 已完成，Drive 文件 ID 不变）。
- [x] 11 个缺失文件新上传并核对 SHA（§1.3；阶段 2 已完成）。
- [x] 5 个 R4 编辑中文件以改后版本原位更新并重核（§1.2；阶段 2 已完成，其中 `scope_authorization.md` 以 R4 更正版为准，见 §2）。
- [x] `scope_quotes_excerpt.txt` 新上传并核对 SHA（§3；阶段 2 已完成）。
- [x] P1-R1-01 的 4 个大文件复核 MD5 未变（§4；阶段 2 全量重核已确认）。
- [x] `r3_evidence_index.md` 表 B 的陈旧数字不得照抄进 R4 文件（已执行：`drive_sha_check.md` 以重核数字为准）。

### 1.5 阶段 2 补充核对：G3 / B1′ 后续修正（协调员 01:31–01:32 落盘）

- `report.json` 已重建：磁盘 SHA256 `2bb37a1da7ed…`（与协调员给出的新 SHA `2bb37a1d…` 一致，已原位更新并重核 MD5 一致）；`report.html` 已重建：磁盘 SHA256 `10d28317a8a7…`（与协调员给出的 `10d28317…` 一致，已原位更新并重核 MD5 一致）。validator 15/15 PASS 为协调员/`tasks/progress.json` 记录（本工作员未重跑验证器，只核对了重建产物的 SHA 与 Drive 一致性）。
- `live3.md`（31,147 B，SHA256 `ca326291cae2…`）第 184 行：G3 live2 系未知首轮缺口 85 笔、上界 $2.0824064；第 186 行：条件情景上界 $15.6306289、严格结构上界 $23.7799474；第 182 行：$0.0226454 = 重跑首轮 $0.0196632 + 孤儿单次 $0.0029822。`review_package.md`（49,678 B）第 322、470 行同口径已订正。以上数字以磁盘文件原文为准，本工作员未重算费用（费用重算属费用核算员的工作，见 `artifacts/R4/verify_g3.py` 与 `cost_interval.md`）。
- `live3_verdict.json` 的 `verdict.reason` 仍保留冻结记录原文（含 "first-attempt costs of re-attempted jobs 0.0226454"），属冻结裁决记录原文，正确做法是保留原文、由 `live3.md:188`“冻结记录原文残留的处理”一节说明口径差异，不得改写冻结记录本身。

## 2. “零命中”残留横扫（新增项）

背景：R3“两句 Sam 原话逐字检索零命中”的结论是错的——两句原话已在磁盘上找到（见 §3）。报告编辑员负责改文字；本横扫负责确认改后版本已同步到 Drive。以下为改前磁盘状态（2026-11-29 00:44 全树 grep `零命中`，`artifacts/`、`tasks/`、`relaypatch/` 范围内）：

| 文件 | 行号 | 残留表述（改前原文） | 归属 | Drive 状态（00:30） |
|---|---|---|---|---|
| `artifacts/R3/scope_authorization.md` | 72、100、125、135 | §3 第 1 项“两句原话……零命中”；§4（a）“逐字检索零命中”；§5 第 1 项同上；附录“Sam 原话检索……零命中” | R3 冻结证据文件；是否修订由协调员定夺（直接改 R3 证据 vs 在 R4 总清单中记更正） | 与磁盘一致（22,842 B）；R4 磁盘已变为 29,404 B，疑似正在修订，阶段 2 以通知后版本为准 |
| `artifacts/W12/live3.md` | 131 | “不得把‘openai 和 dsh吧 试一下’‘codex和dsh’当作 Sam 原文引用——逐字检索零命中。” | 报告编辑员改 | 00:30 时与磁盘一致；R4 编辑中，阶段 2 传改后版并重核 |
| `artifacts/R1/review_package.md` | 55 | 同上措辞 | 报告编辑员改（本文件我不直接改，避免冲突） | 00:30 时与磁盘一致；R4 编辑中，阶段 2 传改后版并重核 |
| `tasks/NEXT_ACTION.md` | 12 | “（逐字检索零命中）” | 报告编辑员改 | 不在 Drive 上；阶段 2 新上传改后版 |

注意区分：`scope_authorization.md` 第 154 行的“03/04 零命中”指的是冻结文档检索（`Anthropic|Gemini|DeepSeek|两家` 在 03/04 中无命中），是另一项仍成立的陈述，不得与 Sam 原话的“零命中”混同清理。另两处旧措辞残留（主 agent 补充通知）亦已在改后版中处理：`$0.0226454` 构成现于 `live3.md:182` 与 `review_package.md:322,470` 订正为重跑首轮 $0.0196632 + 孤儿单次 $0.0029822，冻结记录原文引文（`live3.md:3`、`live3_verdict.json:5`）保留原文、由 `live3.md:188`“冻结记录原文残留的处理”一节说明口径差异；harness-error 排除说明已按 S0/S2a 订正（`live3.md` 相关各节）。以上均为 01:33 磁盘实测行号。

**阶段 2 验收结果（2026-11-29 01:33 GMT，磁盘改后版 grep 全文核对）：**

- `live3.md:131` 与 `:211`：已更正为“两句原话已找到、可引用”，并注明 R3“逐字检索零命中”的说法因检索范围漏了 `~/workspace/agents/*/tool-output/` 而已作废，出处与 message ID 齐全。
- `review_package.md:56`、`:155`、`:160`：已更正，同上口径；`:160` 另注明 transcript 文件的来源性质（context-fetch transcript，非聊天原生 transcript 存档）。
- `scope_authorization.md`：文件头新增 R4 更正一节（第 9、18 行）；§3/§4/§5 中旧说法以删除线标示并注明作废（第 90、118、145 行）；附录检索说明已补查（第 155 行）。**第 154 行“03/04 零命中”完整保留**——它是冻结文档检索（`Anthropic|Gemini|DeepSeek|两家` 在 03/04 中无命中）的仍成立陈述，未被误删。
- `tasks/NEXT_ACTION.md:11`、`:23`：已更正（第 23 行旧措辞以删除线标示并注明作废）。
- **结论：磁盘上已无任何一处把“逐字检索零命中”当作当前真实结论来主张。** 剩余的“零命中”字样全部出现在明确的更正/作废语境中（引用旧错结论以作废之，或第 154 行冻结文档检索）。改后版的四个文件（`live3.md`、`review_package.md`、`scope_authorization.md`、`NEXT_ACTION.md`）已在阶段 2 原位更新/新上传并逐项核对 MD5 一致（`drive_sha_check.md`），Drive 副本与磁盘一致。

**阶段 2 验收标准（本项）执行情况：** 磁盘与 Drive 副本的“零命中”表述已按上述口径核对完毕；`drive_sha_check.md` 中逐项记录改后文件的 MD5。

## 3. Sam 原话 transcript 与摘录（新增项）

- **全文 transcript（磁盘证据，不上传全文）：** `~/workspace/agents/c993f9ae-da76-4077-9dc2-4b8985e96530/tool-output/context_fetch-call_01a20e25ec43741294bacf396a5a309a.txt`，86,021 B，199 行，SHA256 `53f7e4f03192ebfeb11d95dfb13f0f9d5ffe0aadc8ffc18a2a66141e7920b881`。两句原话在第 164–165 行：2026-11-24T12:44:50 GMT（message ID `31776980-ee16-46a6-8de0-78d32e85fd44`）“openai 和 dsh吧 试一下”；2026-11-24T12:44:57 GMT（message ID `0b4d0837-3cb1-45db-8a0e-4bf13fbd2cfe`）“codex和dsh”。R3 检索漏了 `~/workspace/agents/*/tool-output/`，故误判零命中。
- **摘录文件（阶段 2 上传）：** `artifacts/R4/scope_quotes_excerpt.txt`，6,680 B，SHA256 `fedcc703ee3d67a6f1857fd768b34c57908e673af8ce7861a0f9ed0e0d38c9d8`。内容为全文第 160–170 行（11 行）逐字复制（`sed -n '160,170p'` 提取，已用 diff 核对逐字一致），文件头注明来源完整路径、全文 SHA256、行号与摘录方法。Secret 扫描：摘录范围（160–170 行）无密钥值、无 token、无私钥块；第 164 行仅含两个密钥文件路径引用（`workspace/user/files/openai_apikey.txt`、`workspace/user/files/deepseek_apikey.txt`），无密钥内容本身。
- **全文未上传、只传摘录及理由（主 agent 定夺）：** 全文 86,021 B 是一份 agent context-fetch transcript，除两句原话外还含 P032、SpiderQuant 等无关对话内容，全文上传会把无关内容暴露给审阅者；故只传摘录文件。本条已同时写入 `artifacts/R4/r4_evidence_index.md`（草稿版）。

## 4. P1-R1-01：原始记录大文件能否上传 Drive（最终结论）

**结论：可行，已全部上传并逐项核对 MD5 一致。**

### 4.1 评估（探针实测）

- 连接器层面：Drive API 允许的最大文件 5,120 GB，636 MB 不构成 API 限制；`+upload` 无分块/超时参数，须实测。
- 探针：2026-11-29 00:33–00:35 上传 `live3_run.stdout` 的 128,231,382 B 副本（探针文件，Drive 根目录），耗时 **109.18 秒**（约 1.17 MB/s），Drive 返回 MD5 `a7eacdd6bf335703fe1bc0ae19293476` 与磁盘完全一致；随后已将探针文件移入回收站（`trashed: true` 已确认），未污染证据目录。
- 外推（按探针速率）：636 MB 约 9 分钟；四文件合计约 17 分钟。实测更快（见 4.2：636 MB 文件实际 141.4 秒，约 4.5 MB/s；速率有波动，但均在单次调用可完成范围内，无超时）。

### 4.2 上传结果（逐项核对）

| 文件 | 大小 | 行数/说明 | 磁盘 SHA256 | 上传耗时 | Drive 文件 ID | Drive MD5 | 核对 |
|---|---|---|---|---|---|---|---|
| `artifacts/W12/results/live2_runs.jsonl` | 218,968,874 B | 90,866 行 | `924d6fa91a00d36502ed09b3168a1cc3a3544434440f8838a0a3163a853dbf0d` | 70.2 s | `1V-4AHr5Ui2QM7jWH_64Bk2Lmh9CCPOVP` | `cfb4b792ef61696a675e50dc6df8cb97` | **MATCH**（大小+MD5） |
| `artifacts/W12/results/live3_runs.jsonl` | 636,399,015 B | 244,980 行 | `3da20852700f7842b8d6583789b702727c4b8f4896edd32b7603569f04da0f08` | 141.4 s | `1lAnNgNnaFIoZRZdg69JBZXqkxBG1kvmJ` | `d6e7c74bccebbe58ceda20c7a72c15a5` | **MATCH**（大小+MD5） |
| `artifacts/W12/live2_costs.sqlite3` | 121,647,104 B（检查点合并后；见 §4.3） | ledger 库（WAL 已合并为 0 B；上传前确认无进程持有、无 runner 在跑） | `4b98473826cc43043ae1ba56af2f85a9e4483bceebf01f09d6f551814d48c966` | 96.7 s（初传）+ 阶段 2 原位重传 | `1rfkpx5BmJ9yVB3a0siWaDh0_k1giHeFF` | `684122ac3a7401d8e3522da1c8614c05` | **MATCH**（大小+MD5；阶段 2 全量重核确认） |
| `artifacts/W12/live3_costs.sqlite3` | 206,761,984 B | ledger 库（WAL 0 B；同上） | `a0708d046a98649dc27a3c03e71f5ae7e86fb06feff6fd72cefd544fe8c4c993` | 457.7 s | `1FaOX1oyvtHsW4gxImsqd3SH3-KmI5m9Y` | `ac6f4db9f22c1c720d4a7c7c94ae53a9` | **MATCH**（大小+MD5） |

- 上传日志（机器可读）：`artifacts/R4/p1_r1_01_upload_log.jsonl`（每文件一行：磁盘 MD5/SHA256、上传返回、Drive MD5、match 判定）。四文件合计上传约 12.8 分钟（70.2 + 141.4 + 96.7 + 457.7 秒；速率波动较大，0.45–4.5 MB/s，但均一次成功、无超时、无重试）。
- 与 R2 记录一致：R2 总清单已将这四个文件记为“不上传 Drive 的大文件（以 hash 引用）”，其 SHA256 与本次重算逐位一致（`3da20852…`、`924d6fa9…`、`a0708d04…`、`c39512d4…`）；本次上传不改变这一记录，只是审阅者现可直接从 Drive 取得原文。
### 4.3 阶段 2 发现并修复：`live2_costs.sqlite3` 的 WAL 检查点问题

- 阶段 2 全量重核（01:41）发现唯一不一致：`live2_costs.sqlite3` 磁盘已变为 121,647,104 B（MD5 `684122ac…`），而 Drive 副本仍为初传时的 121,614,336 B（MD5 `7b95fca4…`）。
- 原因（已取证）：磁盘主文件在 2026-11-29 01:14 被改动（mtime 01:14:24）。取证方法：下载 Drive 副本与当前磁盘文件只读打开比对——Drive 副本 `costs` 表 272,588 行（29,691 页），当前磁盘 272,657 行（29,699 页），**相差 69 行**；WAL 文件由 4,140,632 B 变为 0 B（01:14:44）。结论：01:14 有进程以读写方式打开该库，SQLite 把 WAL 中未合并的 69 行检查点合并进主文件（+8 页）。初传时只传了主文件、未传 WAL，故 Drive 副本是缺 69 行的检查点前快照；R2 总清单记录的 SHA256 `c39512d4…` 指的也是检查点前的主文件，本身无误，但不含 WAL 内容。
- 修复：已将检查点合并后的当前磁盘文件原位更新到同一 Drive 文件 ID（`1rfkpx5BmJ9yVB3a0siWaDh0_k1giHeFF`，01:45:37Z），Drive MD5 `684122ac3a7401d8e3522da1c8614c05` 与磁盘一致；WAL 现为 0 B，主文件即为完整账本。`live3_costs.sqlite3` 无此问题（其 WAL 自 11 月 28 日 19:15 起即为 0 B，主文件自 19:09 未变，Drive 副本完整）。
- 教训：上传 WAL 模式的 SQLite 文件前须确认 WAL 已合并（WAL 为 0 B）或连同 WAL 一起取证；本例的 69 行差异已由 G3 核查（`verify_g3.py`）在合并后的磁盘库上完成，Drive 现持有同一完整版本。
- 替代取证方式（若大文件上传不可行时的预案，未启用）：hash 引用（SHA256 已在 R2 总清单与本文件记录）+ 抽查方法（JSONL 按行抽查：`wc -l` 行数 244,980/90,866 与调用数一致，逐行 JSON 解析抽查）+ 本地重算脚本（`artifacts/W12/make_live3_results.py`、`make_live2_results.py` 可离线重算聚合；`live3_run.json` 的聚合数字已由 R3 `verify_rerun.py` 重放核对）。因上传已成功，本预案仅作记录。

## 5. 阶段 2 完成情况（收到“各文件编辑已完成”通知后执行，2026-11-29 01:33 GMT）

1. [x] 按 `drive_audit_r3.md` §5 清单与协调员阶段 2 指令上传/原位更新全部文件（13 个原位更新 + 20 个新上传），逐项核对 Drive MD5 + 大小与磁盘一致（33/33 全过，`drive_sha_check.md`）。
2. [x] P1-R1-01 四个大文件的 Drive MD5 在阶段 2 全量重核中确认未变。
3. [x] §2 的“零命中”验收 grep 已执行（磁盘改后版），确认改后版本已同步到 Drive。
4. [x] 最终核对表 `artifacts/R4/drive_sha_check.md` 已写出并上传；本文件已定稿；`artifacts/R4/r4_evidence_index.md` 已定稿。
5. [x] R3 漏传原因与本次补传结果的准确表述已写进终报（由报告编辑员统一写入 `review_package.md`；本工作员不直接改该文件）。

**补充说明（与阶段 1 审计清单的出入，以磁盘现状 + 协调员阶段 2 指令为准）：** 阶段 2 的 13 个原位更新含审计时已是最新、后被 R4 编辑改动的 5 个文件（`live3.md`、`report.json`、`report.html`、`review_package.md`、`scope_authorization.md`）及 `attempt_reconciliation.md`、`live3_cost_note.md`（R4 改后版）；20 个新上传含审计清单的 11 个缺失文件（其中 `verifiers.py`、`test_recovery.py`、`report.py` 与 R4 新增清单重合，只传一次）及 R4 新增文件（`w11_sandbox.md`、`cost_interval.md`、`cost_recompute.json`、`cost_recompute2.json`、`verify_g3.py`、`recompute_cost_interval.py`、`recompute_cost_interval2.py`、`drive_audit_r3.md`）。`relaypatch/build/lib/relaypatch/report.py` 是陈旧构建产物，未上传（磁盘 MD5 `f0fb7c8e…`，与源码 `a6c8172c…` 不同）。另：本文件（`consistency_sweep.md`）、`r4_evidence_index.md`、`drive_sha_check.md` 三个 R4 定稿文件亦在阶段 2 上传（未在协调员枚举清单内，但属 R4 新增文件；已在 `drive_sha_check.md` 中注明）。
