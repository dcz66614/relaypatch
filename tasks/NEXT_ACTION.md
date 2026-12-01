# 下一步：R15 PASS / GitHub 公开上传已完成（2026-12-01）

## GitHub 公开上传已完成（2026-12-01，主 agent，SSH 推送，零模型调用）

- **仓库**：https://github.com/dcz66614/relaypatch（公开，Apache-2.0，默认分支 main，HEAD `26446f7`）。Sam 把本 VM 的 SSH 公钥（指纹 SHA256:ydW2FR3S…）加进 dcz66614 账号并新建空公开库；推送走 SSH（ssh.github.com:443，经 CONNECT 隧道）。
- **上传集**：排除方案，861 文件、52,878,692 B，按 `artifacts/R15/upload_file_manifest_exclude.txt`（SHA256 `0d1be06a…`，含 test_report 修复后版本）。5 个 W12 大日志未推（Drive 仍是完整归档）。分 4 批提交：`84d9720`（90 文件）、`30fb9df`（58 文件）、`c24be40`（138 文件）、`26446f7`（577 文件），每批 fetch 后 diff 为空。
- **推送后验证**：全新目录干净克隆逐文件 SHA256 与清单比对 861/861 一致，0 缺失/不符/多余；wheel `e0fe7905…` 一致；干净 venv 装 wheel 成功，demo-full status OFFLINE_VERIFIED（model_calls 0），verify PASS；登出视角 Public + Apache-2.0 + HEAD `26446f7…`；克隆树无密钥文件。推送记录 `artifacts/R15/github_push_record.md`。
- **本文件与 progress.json 同步**：`tasks/progress.json` current_task 改为上传已完成，notes 21 → 22 条；两文件随第 5 批提交推入，Drive 上的副本落后一版，是否同步由主聊定。

**当前状态（2026-11-30 收尾时，历史记录，见上节更新）：R15 PASS / GitHub 公开上传待发。**

**当前状态：R15 PASS / GitHub 公开上传待发（2026-11-30，R15 收尾同步完成，零模型调用）。R15 终审 PASS（2026-11-30 20:05 GMT 发送，同一新对话第 5/5 轮、本对话最后一轮，GPT-6.2 Extra High，菜单确认 "6.2 极高"，GPT 工作 14 分 45 秒，约 20:20 GMT 回复完成；裁决原文 `artifacts/R15/gpt_r15_verdict.md`，9,991 B，SHA256 `c27f6f7a…`）。FINAL_VERDICT: PASS。P1-R8-02 CLOSED；W11 CLOSED（受限执行环境范围）；R15 wheel（`e0fe7905…`，170,474 B，41 条目）正式接受为发行候选；GitHub 公开上传已获准，待执行。GPT 独立核验：wheel 身份 / RECORD 40/40 / 打包文件逐字节一致；干净环境 R15 新测试 5/5、R14 测试 13/13；全量套件 390 OK、standalone 111 OK、验证器 20/20、离线验收 12/12、第 13 步 EXEMPTED — NOT RUN；R14 与 R15 wheel 仅 verifiers.py 与 RECORD 两项不同；Drive 265 文件 264 MATCH + 1 自指行 0 MISMATCH。正式 live3 结论仍 INCONCLUSIVE；P0 0。非阻断：live3 仍 INCONCLUSIVE；Python 3.11 / Windows 未测；OOM / kill-asap 边界未证实。`tasks/progress.json` 已改为 R15_PASS / current_task GitHub 公开上传待执行。**

## R15 PASS 收尾同步（2026-11-30，离线完成，零模型调用）

- **R15 裁决**：FINAL_VERDICT: PASS（2026-11-30 20:05 GMT 发送，同一新对话第 5/5 轮、本对话最后一轮；GPT-6.2 Extra High，菜单确认 "6.2 极高"；GPT 工作 14 分 45 秒，约 20:20 GMT 回复完成；裁决原文 `artifacts/R15/gpt_r15_verdict.md`，9,991 B，SHA256 `c27f6f7adac73686cdfef57b3fdf3d0917ae1e39b8db813775ffa6f130e2d9a1`）。P1-R8-02 CLOSED；W11 CLOSED（受限执行环境范围）；R15 wheel（`e0fe7905…`，170,474 B，41 条目）正式接受为发行候选；GitHub 公开上传已获准。GPT 独立核验：wheel 身份 / RECORD 40/40 / 打包文件逐字节一致；干净环境 R15 新测试 5/5、R14 测试 13/13；全量套件 390 OK、standalone 111 OK、验证器 20/20、离线验收 12/12、第 13 步 EXEMPTED — NOT RUN；R14 与 R15 wheel 仅 verifiers.py 与 RECORD 两项不同；Drive 265 文件 264 MATCH + 1 自指行 0 MISMATCH。正式 live3 结论仍 INCONCLUSIVE；P0 0。非阻断：live3 仍 INCONCLUSIVE；Python 3.11 / Windows 未测；OOM / kill-asap 边界未证实。
- **待办：GitHub 公开上传**：R15 wheel 为正式发行候选且上传已获准，上传待执行；上传本身不在本轮 Worker C 任务内（本轮只做状态文件同步，不做上传、不做 Drive 操作、不改 manifest）。
- **release_decision 与验证器同步由另两名 worker 执行**：`artifacts/W14/release_decision.md` 仍为 R14 版（SHA256 `0bcefb44…`，51,238 B），R15 补记待另 worker 补；验证器同步亦由另 worker 执行；本轮不碰这两项。
- **状态文件同步（Worker C，本工作员）**：`tasks/progress.json` 已改为 `R15_PASS` / current_task GitHub 公开上传待执行（notes 20 → 21 条，追加 R15 裁决记注，旧条目一字未动）；本文件顶栏已改为 R15 PASS / 上传待发并新增本节；`artifacts/R1/review_package.md` preamble 顶部已加 R15 PASS 记注（标题与状态行同步改为 R15 PASS，R1–R15 历史一字未动）；总清单 `artifacts/R5/r5_evidence_index.md` 新增 §17 收尾节（R5–R16 正文不改写）。
- **manifest 与 Drive 重核**：由后续 worker 在所有文件定稿后统一做；本轮不做 Drive 同步，不改 `artifacts/R15/release_candidate/manifest.json`，不动根 `MANIFEST.sha256`（`d0367615…`），不动冻结的 `live3_run.json` 与 `make_live3_results.py`，不重建 wheel。

## R15 同步（2026-11-30，离线完成，零模型调用）

- **R14 裁决**：FINAL_VERDICT: FAIL（2026-11-30 18:41 GMT 发送，同一新对话第 4/5 轮；GPT 工作 12 分 53 秒，~19:01 GMT 回复完成；裁决原文 `artifacts/R14/gpt_r14_verdict.md`，10,501 B，SHA256 `590a5f4bab6c6e06eee3cfb54f11a3f8823c181e2244ac3523990799e7dcfb05`；30 条 Drive 链接全部打开）。接受的：R14-01、R14-02、R14-03、R14-04、R14-05、R14-08 ACCEPTED，R14-07 ACCEPTED 但覆盖不完整，R14-06 NOT ACCEPTED，R14 wheel 为 provisional release candidate（GPT 独立下载核验身份 SHA `6aa1d012…`、170,146 B、41 条目，离线验收 12/12 + 第 13 步免除）；正式 live3 结论仍 INCONCLUSIVE；P0 0。一个新阻断（阻止公开发行）：P1-R8-02 仍 OPEN——`_lease_is_stale()` 的 caller-dead、无 namespace 旧格式租约分支没有做 sandbox_pid liveness 的三态判断，`_pid_alive_strict()` 在 /proc/PID/stat 读不到时返 None，代码却只看它是否为真就继续走过期检查和 holder 扫描，GPT 用最终 wheel 实际复现：caller 已死亡、R11 租约已过期、sandbox_pid 对应进程仍存活、/proc/sandbox_pid/stat 注入 EACCES、sandbox_pid liveness None、当前尚无 UID 60000 holder、`_sandbox_tree_alive()` None → lease_stale=True，真实 `_acquire_one_id()` 成功取得 UID 60000（`IDENTITY_REUSED_WHILE_SANDBOX_PID_LIVENESS_UNKNOWN=True`）。另：GPT 在干净虚拟环境独立运行 R14 新增 13 项测试 13/13 通过；R12 sandbox 端到端测试在审查容器未能启动 sandbox 进程，不记为通过。
- **P1-R8-02 已修一项（Worker A，只修该分支）**：R15-01 sandbox_pid liveness 未知态 fail-closed——`_lease_is_stale()` 的 caller-dead、无 namespace 旧格式租约分支现为 `sandbox_alive = _pid_alive_strict(sandbox_pid)` 后 `if sandbox_alive is not False: return False`（`verifiers.py` :3604–3605；分支 :3592–3609；注释与 docstring 注记同改）；三态：True = 存活 → LIVE（与修前相同）、False = 已证明死亡 → 继续过期检查 + holder 扫描（与修前相同）、None = 无法判断 → LIVE（修前误继续，修后修正）；`_pid_alive_strict()`（:2646）本身未动；IPC、R13 namespace 扫描、R14 分配扫描、残留扫描未动。5 项新测试（前缀 `test_r15_*`，全在 `ExecutionSafetyTests` 内，全部走真实 `_acquire_one_id()`，候选强制为单条 `[(60000, "forced-test-candidate")]`）：EACCES / EPERM / EIO 各一 + 端到端不得回收 + 明确死亡保留回收；修前 4 FAIL / 1 ok（(5) 必须保留的回收行为，修前通过）、修后 5/5 OK（0.029 秒）；变异 M1（只把新分支改回 R14 代码）4 失败，逐项与修前一致；恢复后 `verifiers.py` SHA256 回到 `d83a566b…`。两处 GPT 复现检查点均反转：修后 `lease_stale=False`、真实 acquire 抛 `RelayError: isolation_violation`、`IDENTITY_REUSED_WHILE_SANDBOX_PID_LIVENESS_UNKNOWN=False`、victim 租约 run_id 仍为 `r15-victim`。证据 `artifacts/R15/p1_r8_02_sandbox_pid_unknown_fix.md`；修复前后笔录 `r15_prefix_transcript.txt`、`r15_postfix_transcript.txt`。
- **新发行候选验收（Worker D，2026-11-30 ~19:20–19:29 UTC，离线）**：新 wheel `artifacts/R15/release_candidate/relaypatch-0.0.1-py3-none-any.whl`（170,474 B，SHA256 `e0fe7905…`，41 条目）；干净环境验收 **12/12 离线步骤通过，第 13 步 EXEMPTED — NOT RUN**（验收 run 1，首次即通过；本轮无失败的验收 run）；核心负例 10/10；最终 secrets 重扫 0 真命中；验证器 20/20；全量套件 **Ran 390 in 205.819s, OK (skipped=2)**，standalone **Ran 111 in 197.462s, OK (skipped=1)**（D 独立重跑，与 Worker A 数字完全一致：全量 220.296 秒、standalone 207.226 秒；111 = 58 + 25 R12 + 10 R13 + 13 R14 + 5 R15；本轮无 R14 式摘要笔误）；打包文件与磁盘逐字节一致（`verifiers.py` `d83a566b…`、`report.py` `9463bdd5…`、`report.html` `1fd5393f…`）；适配器 5/5 与 R14 wheel 一致（P1-R5-02 免除链再核，R15 适配器亦与 W14 探针通过版逐字节一致）；R15 vs R14 全 wheel 仅 2 条目不同（`verifiers.py` + `RECORD`）。旧 wheel 未动：W14 两份 `a0c54013…`、R5 一份 `6e1f579a…`（SUPERSEDED）、R6 一份 `f6cb106a…`（SUPERSEDED）、R7 一份 `2887c253…`（SUPERSEDED）、R8 一份 `6e865d4d…`（SUPERSEDED）、R9 一份 `d33cf1b0…`（SUPERSEDED）、R10 一份 `51d5f394…`（SUPERSEDED）、R11 一份 `ab753a97…`（SUPERSEDED）、R12 一份 `e582eb23…`（SUPERSEDED）、R13 一份 `0cd64558…`（SUPERSEDED）、R14 一份 `6aa1d012…`（现 SUPERSEDED）。证据 `artifacts/R15/release_acceptance.md`。
- **诚实局限**：wheel 构建哈希不唯一（候选为验收构建 hash）；Python 3.11 与 Windows 仍未测；W11 整体仍 NOT CLOSED；live3 仍 INCONCLUSIVE；kill-asap 15 s bound 仍是判断值、OOM 机制仍未证实；R15-01 liveness 未知时租约一直 LIVE 的可用性代价（持续的 /proc/<pid>/stat 读取故障会把该身份无限期锁住）；覆盖缺口（/proc/<pid>/stat 内容损坏无单独测试；`sandbox_pid` 字段缺失或非 int 走原有路径）；12/12 离线验收 + 第 13 步免除（未跑）；R14-05 与 R14-02 的可用性代价沿用；R13-02 netns 跳过依据比 pidns 弱一档（沿用）；`release_decision.md` 本轮未同步（仍为 R14 版，待协调员定夺是否补 R15 补记）。
- **证据同步（Worker E2，本工作员）**：R15 改动/新文件已全部上传 Drive 并逐项核对 MD5；Drive 与磁盘全量核对见 `artifacts/R15/drive_sha_check.md` 与 `artifacts/R15/r15_final_compare.json`；总清单 `artifacts/R5/r5_evidence_index.md` §16；发送稿 `artifacts/R15/r15_send_draft.md`（只存磁盘）。**发送稿 SHA：`8b321f6d24f2d8ac94cb104674c98a6397da91c7916abac6173bcbd2ff20efa6`（`artifacts/R15/r15_send_draft.md`，20,392 B，30 条 Drive 链接逐项核对；只存磁盘，不上传）**。
- **`tasks/progress.json`**：已改为 `R14_FAIL_R15_PENDING`，current_task `R15`，generated_on 2026-11-30T19:36:34Z，notes 追加 R14 裁决记注（20 条）。
- **发送**：同一新 ChatGPT 对话第 5 轮（共 5 轮，本对话最后一轮；R11 用第 1 轮，R12 用第 2 轮，R13 用第 3 轮，R14 用第 4 轮），模型 GPT-6.2，档位当场核对 "6 Extra High"（由主聊定夺），每条消息末尾加“请使用谷歌云盘以及任何需要的插件，如果有了的话就算了。”，正文只写要点与 Drive 链接、附件为主、一次粘贴；终审发送走新建的 factory-reviews profile（p294313e2e0e7），不再用默认 profile；只有 FINAL_VERDICT: PASS 才上传 GitHub 公开库。


## R14 同步（2026-11-30，离线完成，零模型调用）

- **R13 裁决**：FINAL_VERDICT: FAIL（2026-11-30 16:57 GMT 发送，同一新对话第 3/5 轮；GPT 工作 11 分 52 秒，~17:09 GMT 回复完成；裁决原文 `artifacts/R13/gpt_r13_verdict.md`，12,339 B，SHA256 `7ae437a640780d72507bd99dad54ad62e2d28d6b0757145ef4ad7be311b6919d`；30 条 Drive 链接 29/30 打开，链接 16 package-check.json 的直接链接两次 Page Not Found）。接受的：R13-01 部分接受、R13-02 接受、R13-03 部分接受、R13-06 接受、IPC 与残留扫描沿用 CLOSED，R13 wheel 为 provisional release candidate（GPT 独立下载核验身份 SHA `0cd64558…`、168,941 B、41 条目，离线验收 12/12 + 第 13 步免除）；正式 live3 结论仍 INCONCLUSIVE；P0 0。一个新阻断（阻止公开发行）：P1-R8-02 仍 OPEN——两处 fail-open 均在分配路径，由 GPT 用最终 wheel 实际复现：① 严格扫描已修好，但实际分配仍用 best-effort 扫描（`_uid_in_use` / `_gid_in_use` / `_id_usable`），单 PID status 注入 EACCES 后真实 `_acquire_one_id()` 仍取得 (60000, 'forced-test-candidate')，`IDENTITY_REUSED_WHILE_LIVE_UID_HOLDER_EXISTS=True`；② R13-01 漏了 caller-alive 分支：`_lease_is_stale()` caller 存活时只看过期 + 宽限，R11 旧格式租约（有 `sandbox_pid`、无 namespace）仍被当作从未绑定，复现中 `lease_stale=True`。另两项非阻断问题：manifest 中 `review_package.md` 冻结哈希仍是旧值 `4fd76bad…`（实际最新为 `ea20cf0d…`）；`release_decision.md` 仍是 R12 版本，未同步 R13 裁决状态。
- **P1-R8-02 已修八项（Worker A，只修分配路径 fail-open）**：(a) R14-01 旧格式租约有 `sandbox_pid` 即视为已绑定——`_lease_is_stale()` 拆为 `has_namespaces` 与 `has_sandbox_pid` 两项，树未知且 caller 存活时有 `sandbox_pid` 的租约返 LIVE；只有真正从未绑定（无 `sandbox_pid`、无 pidns、无 netns）的租约才可在过期 + 宽限后进入 stale 判定；(b) R14-02 caller-alive 分支须确认遗留树与实际 holder——无 namespace 的树永远无法被证明死亡，回收条件（树可证死 + 严格扫描确认无活 holder）在此分支下永远无法满足；(c) R14-03 分配入口扫描改 strict 语义——`_live_ids_in_proc()` 委托给 `_live_ids_in_proc_strict()`，只剩一套扫描、一个合同，`_uid_in_use` / `_gid_in_use` 返 `bool | None`，`_id_usable` 把 `None` 当作不可用；(d) R14-04 单 PID status EACCES/EPERM/EIO 时真实 `_acquire_one_id()` 不得取得该身份——扫描未知时全部候选均不可用，抛 `RelayError`；(e) R14-05 `/proc` 整体无法列出时拒绝分配——`os.listdir("/proc")` 失败 → 整扫 `None` → 全部候选不可用 → `RelayError`，租约侧本已返 LIVE；(f) R14-06 全部 stale 回收路径须严格 holder 检查——树可证死 + caller 已死、真正从未绑定过期两处各补 `_lease_identity_holder_dead()`，其余路径不变；(g) R14-07 六项端到端回归均走真实 `_acquire_one_id()`——13 项新测试（EACCES / EPERM / EIO 各覆盖 UID 与 GID 两侧），修前 11 FAIL / 2 pass（2 个 pin）、修后 13/13 OK；变异 A 1 失败、变异 B 7 失败、变异 C 1 失败、变异 D 1 失败；R12 proc-fail 测试改为断言 `RelayError`（R14-05 合同要求，非削弱）；两处 GPT 复现均反转（复现 1：修后 `lease_stale=False`、acquire 抛 `RelayError: isolation_violation`、`IDENTITY_REUSED=False`；复现 2：修后 `lease_stale=False`）；(h) R14-08 文档同步——Worker B 已同步 `release_decision.md`（顶部 `## R14 补记`，51,238 B，SHA256 `0bcefb44…`）；Worker E1 同步 `review_package.md`（R13 FAIL 记注 + R14 一节，新 SHA256 `f1b0d8d2d4d88c797871c67cf43cd2c4c61c6cd6b280b8f1bed636f84de2b027`，212,792 B）、总清单 §15、`tasks/progress.json` 与本文件。证据 `artifacts/R14/p1_r8_02_allocation_failclosed_fix.md`；修复前后笔录 `r14_prefix_transcript.txt`、`r14_postfix_transcript.txt`。
- **新发行候选验收（Worker D，2026-11-30 ~17:43–18:00 UTC，离线）**：新 wheel `artifacts/R14/release_candidate/relaypatch-0.0.1-py3-none-any.whl`（170,146 B，SHA256 `6aa1d012…`，41 条目）；干净环境验收 **12/12 离线步骤通过，第 13 步免除（未跑）**（run 2；run 1 因本轮改编脚本 bug 11/12，已如实记录在验收 §0 并重跑通过）；核心负例 10/10；最终 secrets 重扫 0 真命中；验证器 20/20；全量套件 **Ran 385 in 205.730s, OK (skipped=2)**，standalone **Ran 106 in 208.057s, OK (skipped=1)**（D 独立重跑，与 Worker A 全量数字一致；standalone 与 Worker A 摘要的“102 ok”差 4——D 用 loader 计数核实 106 = 58 + 25 R12 + 10 R13 + 13 R14，106 为准，A 的 102 是摘要笔误，无测试缺失）；打包文件与磁盘逐字节一致（`verifiers.py` `e5bb00f4…`、`report.py` `9463bdd5…`、`report.html` `1fd5393f…`）；适配器 5/5 与 R13 wheel 一致（P1-R5-02 免除链再核，R14 适配器亦与 W14 探针通过版逐字节一致）；R14 vs R13 全 wheel 仅 2 条目不同（`verifiers.py` + `RECORD`）。旧 wheel 未动：W14 两份 `a0c54013…`、R5 一份 `6e1f579a…`（SUPERSEDED）、R6 一份 `f6cb106a…`（SUPERSEDED）、R7 一份 `2887c253…`（SUPERSEDED）、R8 一份 `6e865d4d…`（SUPERSEDED）、R9 一份 `d33cf1b0…`（SUPERSEDED）、R10 一份 `51d5f394…`（SUPERSEDED）、R11 一份 `ab753a97…`（SUPERSEDED）、R12 一份 `e582eb23…`（SUPERSEDED）、R13 一份 `0cd64558…`（现 SUPERSEDED）。证据 `artifacts/R14/release_acceptance.md`。
- **诚实局限**：wheel 构建哈希不唯一（候选为验收构建 hash；本轮 run 1 与 run 2 同树同大小、哈希不同）；run 1 失败已记录重跑（改编脚本 `ROOT` bug，非产品失败）；Python 3.11 与 Windows 仍未测；W11 整体仍 NOT CLOSED；live3 仍 INCONCLUSIVE；kill-asap 15 s bound 仍是判断值、OOM 机制仍未证实；R14-05 盲 `/proc` 拒绝整个分配的可用性代价；R14-02 caller 存活租约永不 stale 的可用性代价；R13-02 netns 跳过依据比 pidns 弱一档（沿用）；12/12 离线验收 + 第 13 步免除（未跑）；manifest `review_package.md` 项为 pending 值 `ea20cf0d…`，待 Worker D2 改写最终值。
- **证据同步（Worker E1，本工作员，第一遍）**：R14 磁盘侧记录见总清单 `artifacts/R5/r5_evidence_index.md` §15；本轮第一遍不含 Drive 上传（Drive 文件 ID 与 MATCH 核对由 Worker E2 在上传后补入 `artifacts/R14/drive_sha_check.md` 与 `r14_final_compare.json`）；发送稿待 Worker E2 写（只存磁盘）。**发送稿 SHA：cbd4cdd29339d6b84cfef325680b26cb6f2c73a0af7580286599626a70b3a449**。
- **`tasks/progress.json`**：已改为 `R13_FAIL_R14_PENDING`，current_task `R14`，generated_on 2026-11-30T18:06:23Z，notes 追加 R13 裁决记注（19 条）。
- **发送**：同一新 ChatGPT 对话第 4 轮（共 5 轮；R11 用第 1 轮，R12 用第 2 轮，R13 用第 3 轮），模型 GPT-6.2，档位当场核对 "6 Extra High"（由主聊定夺），每条消息末尾加“请使用谷歌云盘以及任何需要的插件，如果有了的话就算了。”，正文只写要点与 Drive 链接、附件为主、一次粘贴；终审发送走新建的 factory-reviews profile（p294313e2e0e7），不再用默认 profile；只有 FINAL_VERDICT: PASS 才上传 GitHub 公开库。

## R13 同步（2026-11-30，离线完成，零模型调用）

- **R12 裁决**：FINAL_VERDICT: FAIL（2026-11-30 00:47 GMT 发送，同一新对话第 2/5 轮；GPT 工作 13 分 15 秒；裁决原文 `artifacts/R12/gpt_r12_verdict.md`，12,821 B，SHA256 `e564f49b44c2963a591c16e3cba66bf9070df5976edcdd056ed567363611d541`，Drive ID `1FCaVattqcDYVTayD56dzAniqEW5WDg1B`，本轮新上传并核对）。接受的：R12-01/02/04/05 ACCEPTED，IPC 与残留扫描沿用 CLOSED，R12 wheel 为 provisional release candidate（GPT 独立下载核验身份 SHA `e582eb23…`、167,140 B、41 条目，离线验收 12/12 + 第 13 步免除）；正式 live3 结论仍 INCONCLUSIVE；P0 0。一个新阻断（阻止公开发行）：P1-R8-02 仍 OPEN——两处 fail-open 均在 R12-03，由 GPT 用最终 wheel 实际复现：① 旧格式 R11 租约（无 pidns/netns）+ bootstrap 已死时 `_sandbox_tree_alive()` 返 False，`_lease_is_stale()` 直接判 STALE，既不查过期也不查 UID 是否仍有人用（活着的 UID 60000 进程也没阻止回收），与修复报告自己写的“仅知已死的 sandbox_pid 算未知”矛盾；② namespace symlink 读取 OSError 一律 continue，UID/GID 严格扫描同样跳过单条目读取错误，注入 EACCES 后仍判 STALE（R12 的测试只注了 `os.listdir("/proc")` 失败，没覆盖单 PID 失败）。
- **P1-R8-02 已修五项（Worker A，只修租约判定）**：(a) R13-01 无 namespace + 死 bootstrap 时为未知、永不返 False——活 bootstrap → `True`，死 / 不可判定 / 缺失 → `None`；`_lease_is_stale()` 本身未改逻辑，只加注释（False 现在只能来自已绑定租约的完整扫描）；(b) R13-02 namespace symlink 读取错误 fail-closed，带 NSpid 深度规则——新增 `_nspid_depth()` 与 `_proc_ns_member()`：读得到直接比对、可证明已消失（ENOENT 且当下不存在）跳过、深度不大于调用者证明不在记录的 pidns 内跳过、嵌套或 NSpid 读不到返 `None` 判 LIVE；对 netns 用同一条规则；字面“一律返 None”已被探针证伪（本机常驻宿主进程对 root 也返 EACCES，字面修会使 R12 对照用例与 R11 回收测试全部失败）；(c) R13-03 严格 UID/GID 扫描单条目读取失败返回未知——EACCES / EPERM / EIO / 格式错误 status 一律整扫返 `None`，调用方读作持有者活着；唯一例外仍是可证明已消失的条目；best-effort 扫描未改；(d) R13-04 R11 旧格式租约 + 存活 UID holder 生产路径回归——真实沙箱孤儿 uid 60000、真实 R11 格式租约（逐份核对无 `pidns`/`netns` 键），直接断言 `_sandbox_tree_alive() is None` 与两份租约 `_lease_is_stale() is False`，再经真实 `_acquire_sandbox_outer_ids()` 与第二轮 `_run_restricted` 各断言一次不得取得 uid 60000；修前失败点逐字 `False is not None`，与 GPT 复现一致；(e) R13-05 per-PID readlink / status EACCES、EPERM（及 EIO）故障注入测试——3 个 readlink + 5 个 status，共 8 个新测试（真实子 pidns，成员 NSpid 深度 2；真实 `setuid(60000)` 持有者）。10 项 R13 新测试修前 `Ran 10 FAILED (failures=10)`、修后 `Ran 10 OK`；变异 A 7 失败、变异 B 3 失败（恰好 3 个 readlink 测试）、变异 C 5 失败（恰好 5 个 strict 测试），三处修复各自独立承载。证据 `artifacts/R13/p1_r8_02_lease_judgment_fix.md`；修复前后笔录 `r13_prefix_transcript.txt`、`r13_postfix_transcript.txt`。
- **新发行候选验收（Worker D，2026-11-30 ~01:39–01:47 UTC，离线）**：新 wheel `artifacts/R13/release_candidate/relaypatch-0.0.1-py3-none-any.whl`（168,941 B，SHA256 `0cd64558…`，41 条目）；干净环境验收 **12/12 离线步骤通过，第 13 步免除（未跑）**；核心负例 10/10；最终 secrets 重扫 0 真命中；验证器 20/20；全量套件 **Ran 372 in 209.182s, OK (skipped=2)**，standalone **Ran 93 in 192.456s, OK (skipped=1)**（D 独立重跑，与 Worker A 数字一致，非抄录；D 各跑一次）；打包文件与磁盘逐字节一致（`verifiers.py` `36d19af7…`、`report.py` `9463bdd5…`、`report.html` `1fd5393f…`）；适配器 5/5 与 R12 wheel 一致（P1-R5-02 免除链再核，R13 适配器亦与 W14 探针通过版逐字节一致）；R13 vs R12 全 wheel 仅 2 条目不同（`verifiers.py` + `RECORD`）。旧 wheel 未动：W14 两份 `a0c54013…`、R5 一份 `6e1f579a…`（SUPERSEDED）、R6 一份 `f6cb106a…`（SUPERSEDED）、R7 一份 `2887c253…`（SUPERSEDED）、R8 一份 `6e865d4d…`（SUPERSEDED）、R9 一份 `d33cf1b0…`（SUPERSEDED）、R10 一份 `51d5f394…`（SUPERSEDED）、R11 一份 `ab753a97…`（SUPERSEDED）、R12 一份 `e582eb23…`（现 SUPERSEDED）。证据 `artifacts/R13/release_acceptance.md`。
- **诚实局限**：wheel 构建哈希不唯一（候选为验收构建 hash）；R13-02 netns 跳过依据比 pidns 弱一档（依赖产品不变量 + 可读性论证，若未来有路径单独进 netns 可能漏判；netns-only 租约不存在，读取失败仍严格返未知）；NSpid 深度规则假设记录的 pidns 是调用者 pidns 的严格子 namespace（退化情形由提前返 `True` 守卫，多层嵌套 pidns 下未实测）；best-effort 扫描未改（从未立租约、持有者 status 恰好不可读的新身份理论上可能被 acquire 选中，立租约后 strict 门接管）；`/proc` 持续不可读的可用性代价（相关身份一直 LIVE 直到宿主重启或 `/proc` 恢复）；单次绿跑不证明 R12 flake 模式已消除（D 全量 + standalone 各跑一次；本轮跑时空闲内存 142–229 MB；已知既存 OOM flake `test_r12_concurrent_runs_never_publish_caller_pid_env` 本轮通过但峰值上限未消失）；kill-asap 15 s bound 仍是判断值、OOM 机制仍未证实；`verifiers.py` 中 "whole tree" 共 3 处（空格分隔），均为 R12-03 设计注释原样保留，不是问题；12/12 离线验收 + 第 13 步免除（未跑）；Python 3.11 与 Windows 仍未测；live3 仍 INCONCLUSIVE；W11 整体仍 NOT CLOSED。
- **证据同步（Worker E，本工作员）**：R13 改动/新文件已全部上传 Drive 并逐项核对 MD5；Drive 与磁盘全量核对 **243 行 = 242 MATCH + 1 自指行**（`r13_final_compare.json` 自身；见 `artifacts/R13/drive_sha_check.md`，附录 241/241 快照 + 二核对文件逐项核对）；总清单 `artifacts/R5/r5_evidence_index.md` §14；发送稿 `artifacts/R13/r13_send_draft.md`（只存磁盘，25,135 B，SHA256 `d4794114d3484b03198c68e4590d0531b818dfe807cc526af597d481c7d3bf08`，30 条 Drive 链接逐项核对；链接表不含 `tasks/NEXT_ACTION.md` 与 `r13_final_compare.json`——二者与发送稿互为引用、无法同批定稿，不留快照版 SHA 与脚注补救，二者的最终 SHA 见总清单 §14 与底表 verification 小节）。
- **`tasks/progress.json`**：已改为 `R12_FAIL_R13_PENDING`，current_task `R13`，generated_on 2026-11-30T01:52:00Z，notes 追加 R12 裁决记注（18 条）。
- **发送**：同一新 ChatGPT 对话第 3 轮（共 5 轮；R11 用第 1 轮，R12 用第 2 轮），模型 GPT-6.2，档位当场核对 "6 Extra High"（由主聊定夺），每条消息末尾加“请使用谷歌云盘以及任何需要的插件，如果有了的话就算了。”，正文只写要点与 Drive 链接、附件为主、一次粘贴；终审发送走新建的 factory-reviews profile（p294313e2e0e7），不再用默认 profile；只有 FINAL_VERDICT: PASS 才上传 GitHub 公开库。

## R12 同步（2026-11-30，离线完成，零模型调用）

- **R11 裁决**：FINAL_VERDICT: FAIL（2026-11-29 20:15 GMT 发送，同一新对话第 1/5 轮；GPT 工作 14 分 46 秒；裁决原文 `artifacts/R11/gpt_r11_verdict.md`，11,352 B，SHA256 `bee94b99…`）。接受的：独立 IPC namespace CLOSED、`/dev/mqueue` 重挂载 CLOSED、POSIX MQ 隔离 CLOSED、System V IPC 隔离 CLOSED、残留扫描 fail-closed CLOSED、/tmp 措辞统一 ACCEPTED（附 P2 文档同步问题 R12-05）、R11 wheel 为 provisional release candidate（GPT 独立下载核验身份 SHA `ab753a97…`、41 条目，离线验收 COMPLETE）；正式 live3 结论仍 INCONCLUSIVE；P0 0。一个新阻断（阻止公开发行）：P1-R8-02 仅剩租约生命周期 OPEN（启动窗口孤儿约 2–5%、parent-death pipe fail-open 回退、调用方 PID 经全局 `os.environ` 传递有并发回退、租约只绑 bootstrap PID 而非整个进程树、过期 + 300 s 后无条件可回收即使损坏运行仍在执行）。
- **P1-R8-02 已修四项（Worker A）**：(a) R12-01 parent-death pipe 全部 fail-closed——bootstrap `os.pipe()` 失败返回 125、launcher 缺失 pipe 即 `_fail`、`getppid()` 比较分支整段删除、读错即 `_fail`、读到 `b""`/数据均失败，另 launcher pipe-monitor 线程终身阻塞读、任何返回即 `os._exit(137)`；修前 8 项测试 7 项 FAIL，修后 8 项全过；变异为 fault seam（`"create"` / `"badfd"` / `"readerror"`）本身；(b) R12-02 调用方 PID 经每调用闭包传递——`_restricted_preexec(expected_parent)` 参数化（缺失 exit 127、错配 exit 127），`os.environ` 中 `RELAYPATCH_CALLER_PID` 的全部改动/读取删除（grep 0 命中）；修前 5 项测试 4 项 FAIL，修后 5 项全过；并发 monitor 每 1 ms 采样 `os.environ`；(c) R12-03 租约绑定可验证的整个进程树 + stale fail-closed——launcher 写 run 目录 `pidns` 文件、`_wait_for_pidns_file`（30 s）、`bind_sandbox_tree(proc.pid, pidns, netns)`、严格 helper（`_pid_alive_strict` / `_live_ids_in_proc_strict` / `_sandbox_tree_alive`）、`_lease_is_stale` 重写（R11 规则“过期 + 宽限即 stale、不论存活”已删除；树可证活 → LIVE，不论过期；扫描失败 + 有记录的 namespace → LIVE，不按过期回收）、沙箱侧超时 `RELAYPATCH_CMD_TIMEOUT_SECONDS`；修前 6 项测试 6 项全 FAIL，修后 6 项全过；(d) R12-04 确定性启动窗口死亡测试——pause seam（bootstrap unshare 后、launcher PDEATHSIG 前；120 s 上限），R12 driver 跑真实 `_run_restricted_simple`；修前 4 项 setup 失败（无 seam），修后 6 项全过；两项 `..._without_pdeathsig_leaves_orphan` 变异体断言 PDEATHSIG 关闭时孤儿确实出现（机制 load-bearing）；kill-asap 循环（20 迭代，0/20 孤儿）仅为概率性佐证。25 项 R12 新测试修前 `Ran 25 FAILED (failures=21)`、修后 `Ran 25 OK`。证据 `artifacts/R12/p1_r8_02_lease_failclosed_fix.md`；修复前后笔录 `r12_prefix_transcript.txt`、`r12_postfix_transcript.txt`。
- **两轮 fix-up（Worker A3）**：第一轮 standalone fix-up（仅测试侧，`verifiers.py` 未动；standalone 连续两次 `Ran 82, OK (skipped=1)`；全量 `Ran 361, OK (skipped=2)`）；第二轮 fix-up round 2（Worker D 验收 run 19 全量 `Ran 361, FAILED (failures=4)` 逐项修复 + 产品改动 `_scan_entry_is_gone` + ENOENT 容忍；新回归 `test_residual_scan_tolerates_vanished_entry`；套件总数 362；最终树全量连续四次绿、standalone 连续两次绿 `Ran 83`、争用全量绿）。证据 `artifacts/R12/r12_standalone_fixup.md`、`artifacts/R12/r12_fixup2.md` + 13 份 `r12_fixup2_*.txt` transcript。
- **R12-05 文档同步（Worker B / Worker C，纯文档）**：`release_decision.md` 顶部加 `## R12 补记`，逐项同步 R11 更新中保留的 R10 时代旧事实；`release_decision.md` 现为 47,645 B，SHA256 `15f8adc8…`。
- **新发行候选验收（Worker D2，2026-11-30 ~00:01–00:12 UTC，离线）**：新 wheel `artifacts/R12/release_candidate/relaypatch-0.0.1-py3-none-any.whl`（167,140 B，SHA256 `e582eb23…`，41 条目）；干净环境验收 **12/12 离线步骤通过，第 13 步免除（未跑）**；核心负例 10/10；最终 secrets 重扫 0 真命中；验证器 20/20；全量套件 **Ran 362 in 174.518s, OK (skipped=2)**，standalone **Ran 83 in 162.036s, OK (skipped=1)**（D2 各跑一次）；打包文件与磁盘逐字节一致（`verifiers.py` `2969122b…`、`report.py` `9463bdd5…`、`report.html` `1fd5393f…`）；适配器 5/5 与 R11 wheel 一致（P1-R5-02 免除链再核）；R12 vs R11 全 wheel 仅 2 条目不同（`verifiers.py` + `RECORD`）。旧 wheel 未动：W14 两份 `a0c54013…`、R5 一份 `6e1f579a…`（SUPERSEDED）、R6 一份 `f6cb106a…`（SUPERSEDED）、R7 一份 `2887c253…`（SUPERSEDED）、R8 一份 `6e865d4d…`（SUPERSEDED）、R9 一份 `d33cf1b0…`（SUPERSEDED）、R10 一份 `51d5f394…`（SUPERSEDED）、R11 一份 `ab753a97…`（现 SUPERSEDED）；Worker D 的 R12 旧 wheel `ebf9c958…`（165,971 B）已作废（文件被重建覆盖）。Wheel 构建不保证字节一致（同树 3 建 3 哈希，候选为验收构建 hash）。证据 `artifacts/R12/release_acceptance.md`（§1–§8 一字未动，run 19 的 4 失败与“not a green-suite acceptance”完整保留；§9 为 D2 重建后的新状态）。
- **诚实局限**：kill-asap 15 s bound 仍是判断值（fix-up round 2 standalone #2 第 14 次迭代超时，D2 本轮一次绿）；Failure 4 的 OOM 机制仍未证实（`dmesg` 受限）；`verifiers.py` 中 "whole tree" 共 3 处，均为描述 R12-03 租约绑定到整个进程树的注释，是裁决本身要求的真陈述，不是已被证伪的旧主张（已核对，不是问题）；live3 仍 INCONCLUSIVE；W11 整体仍 NOT CLOSED；Python 3.11 与 Windows 仍未测。
- **证据同步（Worker E，本工作员）**：R12 改动/新文件已全部上传 Drive 并逐项核对 MD5；Drive 与磁盘全量核对 **228 行 = 227 MATCH + 1 自指行**（`r12_final_compare.json` 自身；见 `artifacts/R12/drive_sha_check.md`，附录 226/226 快照 + 二核对文件逐项核对）；总清单 `artifacts/R5/r5_evidence_index.md` §13；发送稿 `artifacts/R12/r12_send_draft.md`（只存磁盘，23,150 B，SHA256 `5758a7247ade38f2e325edc39b63b1463d18e2abf5ebe7b7a06430e885a8b52b`，30 条 Drive 链接逐项核对；链接表不含 `tasks/NEXT_ACTION.md` 与 `r12_final_compare.json`——二者与发送稿互为引用、无法同批定稿，不留快照版 SHA 与脚注补救，二者的最终 SHA 见总清单 §13 与底表 verification 小节）。
- **`tasks/progress.json`**：已改为 `R11_FAIL_R12_PENDING`，current_task `R12`，generated_on 2026-11-30T00:18:39Z，notes 追加 R11 裁决记注。
- **发送**：同一新 ChatGPT 对话第 2 轮（共 5 轮；R11 用第 1 轮），模型 GPT-6.2，档位当场核对 "6 Extra High"（由主聊定夺），每条消息末尾加“请使用谷歌云盘以及任何需要的插件，如果有了的话就算了。”，正文只写要点与 Drive 链接、附件为主、一次粘贴；只有 FINAL_VERDICT: PASS 才上传 GitHub 公开库。

## R11 同步（2026-11-29，离线完成，零模型调用）

- **R10 裁决**：FINAL_VERDICT: FAIL（2026-11-29 16:52 GMT 发送，同一新对话第 5/5 轮、最后一轮；GPT 工作 10 分 04 秒；裁决原文 `artifacts/R10/gpt_r10_verdict.md`，10,965 B，SHA256 `0a5b7cb8…`）。接受的：两项额外修正 ACCEPTED（70000 测试可移植性修复、NETNS 组合标志回归）、R10 wheel 身份 VERIFIED、离线验收 COMPLETE、provisional candidate ACCEPTED；正式 live3 结论仍 INCONCLUSIVE；P0 0。一个新阻断（阻止公开发行）：P1-R8-02 仍 OPEN（生产启动参数无 `-i`、租约生命周期未绑定沙箱进程树、残留扫描非严格 fail-closed）；另 /tmp 措辞不一致。
- **P1-R8-02 已修三项（Worker A + Worker B）**：(a) IPC namespace 隔离——两条生产启动候选均加 `-i`（`CLONE_NEWIPC`），launcher 内重挂载 `/dev/mqueue`；修复后 Run B 复用同一 outer 身份 (60000, 60000) 时 POSIX 队列与 SysV msg/sem/shm 全部 `ENOENT`、`/dev/mqueue` 为空，宿主 `ipcs` 全空；12 项 R11 新回归一次运行全部通过（IPC/mqueue 5 项 + 扫描 7 项），Worker A 阶段全量套件 **327 通过 + 2 跳过**；(b) 租约生命周期绑定——三处 `PR_SET_PDEATHSIG`（均为 SIGKILL，set + 读回 + 期望父 pid 比对；launcher 用 parent-death pipe）、60 秒续租心跳（上限 3600 s，永不无界）、stale 判定重做（过期 + 300 秒宽限不论存活、或调用方 pid 与 `sandbox_pid` 都死）、租约目录迁出 tempdir（`~/.local/share/relaypatch/sandbox-leases-<uid>`，0700）；修前 9 项新测试先行 `FAILED (failures=8)`，修后 9 项全部通过；变异检查：去掉 PDEATHSIG 与去掉续租各自使对应测试失败；(c) 残留扫描严格 fail-closed——8 处静默跳过全部改为抛 `RelayError`（注入 reader 异常、`listxattr`/`getxattr` 失败、`lstat` 失败、不可读目录、不存在的根为唯一例外）；修复前 6 项扫描回归 FAIL，其中生产路径 1 项。证据 `artifacts/R11/p1_r8_02_ipc_fix.md`、`artifacts/R11/p1_r8_02_lease_fix.md`、`artifacts/R11/p1_r8_02_scan_failclosed_fix.md`；修复前后笔录 4 份（`r11_prefix_leak_transcript.txt`、`r11_postfix_transcript.txt`、`r11_lease_prefix_transcript.txt`、`r11_lease_postfix_transcript.txt`）。
- **/tmp 措辞已统一（Worker C，纯文档）**：标准段落见 `artifacts/R11/tmpfs_wording_canonical.md` §1——自 R10 起（仅 full tier）每 run 以 fresh 空 tmpfs 覆盖 `/tmp` 与 `/dev/shm`，宿主内容不可见；/var/tmp 由 /var 遮盖，同样不可见；R6–R10 的“/tmp 外部工作树可读”保留限制自 R10 起撤回（仅指 full tier 的 /tmp、/dev/shm、/var/tmp 三处），不扩大为“工作树外一切皆不可读”。历史记录不改写：`release_decision.md` 顶部已加 `## R11 更新` 一节，跨运行修复证据末尾已加 `## R11 补记`，`review_package.md` R11 一节已加 dated 注记。时效说明：canonical §1 的 IPC 句写于 R10 状态，已被 R11-01 取代（两条候选现均含 `"-i"`，应读作“已由 Worker A 修复、待终审裁定”）。
- **新发行候选验收（Worker D，2026-11-29 ~19:05–19:18 UTC，离线；本轮无协调员补完）**：新 wheel `artifacts/R11/release_candidate/relaypatch-0.0.1-py3-none-any.whl`（160,100 B，SHA256 `ab753a97…`，41 条目）；干净环境验收 **12/12 离线步骤通过，第 13 步免除（未跑）**；核心负例 10/10；最终 secrets 重扫 0 真命中；验证器 20/20；全量套件建前与建后两次重跑一致（**336 通过 + 2 跳过**），`ExecutionSafetyTests` 57 通过（skipped=1）。打包文件与磁盘逐字节一致（`verifiers.py` `2757cb41…`、`report.py` `9463bdd5…`、`report.html` `1fd5393f…`）；适配器 5/5 与 R10 wheel 一致（P1-R5-02 免除链再核）；R11 vs R10 全 wheel 仅 2 条目不同（`verifiers.py` + `RECORD`）。旧 wheel 未动：W14 两份 `a0c54013…`、R5 一份 `6e1f579a…`（SUPERSEDED）、R6 一份 `f6cb106a…`（SUPERSEDED）、R7 一份 `2887c253…`（SUPERSEDED）、R8 一份 `6e865d4d…`（SUPERSEDED）、R9 一份 `d33cf1b0…`（SUPERSEDED）、R10 一份 `51d5f394…`（现 SUPERSEDED）。证据 `artifacts/R11/release_acceptance.md`。
- **证据同步（Worker E，本工作员）**：R11 改动/新文件已全部上传 Drive 并逐项核对 MD5；Drive 与磁盘全量核对 **190 行 = 189 MATCH + 1 自指行**（`r11_final_compare.json` 自身，其 SHA 无法写入本文；准确口径，见 `artifacts/R11/drive_sha_check.md` 与 `r11_final_compare.json` verification 小节）；总清单 `artifacts/R5/r5_evidence_index.md` §12；发送稿 `artifacts/R11/r11_send_draft.md`（只存磁盘，15,753 B，SHA256 `c28480f439daad5aaf44f54638f51d975ef4c58d9339b52efe5f65dd9ad87660`，29 条 Drive 链接逐项核对；链接表不含 `tasks/NEXT_ACTION.md` 与 `r11_final_compare.json`——二者与发送稿互为引用、无法同批定稿，不留快照版 SHA 与脚注补救，二者的最终 SHA 见总清单 §12 与底表 verification 小节）。
- **`tasks/progress.json`**：已改为 `R10_FAIL_R11_PENDING`，current_task `R11`，generated_on 2026-11-29T19:30:17Z，notes 追加 R10 裁决记注。
- **发送**：新 ChatGPT 对话第 1 轮（共 5 轮；旧对话 5/5 轮次已用完），模型 GPT-6.2，档位当场核对 "6 Extra High"（由主聊定夺），每条消息末尾加“请使用谷歌云盘以及任何需要的插件，如果有了的话就算了。”，正文只写要点与 Drive 链接、附件为主、一次粘贴；只有 FINAL_VERDICT: PASS 才上传 GitHub 公开库。

## R9 收尾（2026-11-29，离线完成，零模型调用）

- **R9 裁决**：FINAL_VERDICT: FAIL（2026-11-29 14:50 GMT 发送，同一新对话第 4/5 轮；GPT 工作 17 分 46 秒；裁决原文 `artifacts/R2/gpt_r9_verdict.md`，9,366 B，SHA256 `c7a7ab10…`）。赢的两项：P1-R8-01 CLOSED、R9 wheel 身份 VERIFIED、离线验收 ACCEPTED、provisional candidate ACCEPTED；正式 live3 结论仍 INCONCLUSIVE；P0 0。一个新阻断（阻止公开发行）：P1-R8-02 NOT CLOSED（跨运行 UID 重用致 0600 私有文件泄漏）。
- **裁决原文已上传 Drive（Worker C，本工作员）**：新文件 `gpt_r9_verdict.md` 上传至归档目录 `RelayPatch-R1-R2-evidence`，新 Drive 文件 ID `1NrSzj0lJ5mGJ5gYd2n-d3OfXY8OH5C1t`，链接 https://docs.google.com/document/d/1NrSzj0lJ5mGJ5gYd2n-d3OfXY8OH5C1t/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true ；Drive 返回 MD5 `e245f1a1b9ae6a659d9462acb7d97a07`、大小 9,366 B，与磁盘一致；下载回核 SHA256 `c7a7ab10…` 与磁盘一致、逐字节相同。
- **`tasks/progress.json`**：overall_status 已改为 `R9_FAIL_R10_PENDING`，current_task `R10`，generated_on 已更新为 2026-11-29T15:28:45Z，notes 已追加 R9 裁决记注。
- **R10 返工进行中（最后一轮）**：R10 同步细节（最终数字）未出，由后续 worker 在收尾时补。

## R10 同步（2026-11-29，离线完成，零模型调用）

- **R9 裁决**：FINAL_VERDICT: FAIL（2026-11-29 14:50 GMT 发送，同一新对话第 4/5 轮；GPT 工作 17 分 46 秒；裁决原文 `artifacts/R2/gpt_r9_verdict.md`，9,366 B，SHA256 `c7a7ab10…`）。赢的两项：P1-R8-01 CLOSED、R9 wheel 身份 VERIFIED、离线验收 ACCEPTED、provisional candidate ACCEPTED；正式 live3 结论仍 INCONCLUSIVE；P0 0。一个新阻断（阻止公开发行）：P1-R8-02 NOT CLOSED（跨运行 UID 重用致 0600 私有文件泄漏）。另两项非决定性测试/文档问题：test_no_safe_identity_refuses_run 的 70000 硬编码假设、NETNS_DENIED 表述不完整。
- **P1-R8-02 已修（Worker A，每运行租约身份 + 残留扫描 + 每运行 tmpfs 隔离）**：`_acquire_sandbox_outer_ids()` 在调用方所有的 0700 租约目录下以 flock + O_EXCL 原子租约 (uid, gid)，run 结束释放，TTL 3600 s；残留扫描拒绝在 `/tmp`、`/var/tmp`、`/dev/shm` 下拥有任一文件或被 POSIX ACL 点名的候选 id（10 万条目上限，超限 fail-closed）；每 run 以 fresh tmpfs 覆盖 `/tmp` 与 `/dev/shm`（256M，NOSUID|NODEV），只绑回本 run 的工作树与 run 目录。Post-fix 复现：Run A 自身的 `/tmp` 文件不到达宿主，植入残留后下一选择移至 `(60001, 60001)`，Run B 读出 `FileNotFoundError`，裁决 `NOT LEAKED`。新测试 6 项（跨运行 0600/0040 不可读、并发 run 身份不同、租约禁用时并发共享身份、tmpfs+扫描双禁时泄漏、残留扫描 uid/gid/ACL、租约阻塞 live 与回收 stale）；Worker A 阶段全量套件 **313 通过 + 2 跳过**。剩余局限 8 项（kuid-131072 实测 + 构造论证、保留范围为约定、租约目录在 tempdir 下、扫描只覆盖三根目录、live ACL 未端到端、tmpfs 256M 上限、`_run_probe` 工作树泄漏、degraded tier 仍拒绝、无 per-run cgroup `pids.max`）。证据 `artifacts/R10/p1_r8_02_crossrun_fix.md`。
- **两项额外修正已完成（Worker B）**：(a) 70000 硬编码已修——`test_no_safe_identity_refuses_run` (d2) 改 patch `_mappable_ranges` seam 使仅内层 id 0 可映射，按构造不可映射；(b) NETNS 表述已更正 + 组合标志回归：单独 `unshare(CLONE_NEWNET)` 仍被拒绝（EPERM，`NETNS_DENIED` 断言保留），组合 `unshare(CLONE_NEWUSER | CLONE_NEWNET)` 实际成功并真实创建嵌套 netns（`BEFORE_NETNS net:[4026532874]` → `AFTER_NETNS net:[4026532928]`，uid 变 65534），逃逸关闭只有 PID namespace 一层。新回归测试 2 项（正常结束与超时后均无残留）；变异检查：去掉 PID-namespace 清理后两项均失败、且只失败在残留断言。全量套件 **315 通过 + 2 跳过**，`ExecutionSafetyTests` 36/36（skipped=1），验证器 20/20。证据 `artifacts/R10/extra_fixes_r10.md`。
- **R10 更正注记（2026-11-29，Worker B / 协调员）**：本文件 R8 同步节的两处旧表述已被 R10 的发现取代，历史记录不改写，特此更正——“子 netns 探针改形（降权命令无法创建嵌套 netns，断言 `NETNS_DENIED`）”与剩余局限中的“嵌套 netns 不可创建”均不准确：组合 `os.unshare(os.CLONE_NEWUSER | os.CLONE_NEWNET)` 实际成功并真实创建嵌套 netns，逃逸的关闭只有 PID namespace 一层（launcher 作 PID 1 退出时内核杀掉 namespace 内全部后代，包括进入真实嵌套 netns 并 setsid 的后代）。单独 `os.unshare(CLONE_NEWNET)` 仍被拒绝（EPERM，`NETNS_DENIED` 断言保留、仍成立）。详见 `artifacts/R10/extra_fixes_r10.md`；`artifacts/R1/review_package.md` R8 一节的同款表述亦在该文件 R10 一节中另加 dated R10 更正注记。
- **进程限制重验**：直接 fork-bomb 测试在新身份下重跑仍被阻止（exit 42 / FORK_BLOCKED，含在 315 通过内）；R8 的降权 + 沙箱内 NPROC 机制未改动，per-run cgroup `pids.max` 本机仍不可用，限制仍只由降权 uid 的 RLIMIT_NPROC 执行。
- **新发行候选验收（Worker D + 协调员 §10 补完）**：新 wheel `artifacts/R10/release_candidate/relaypatch-0.0.1-py3-none-any.whl`（148,517 B，SHA256 `51d5f394…`，41 条目）；干净环境验收 **12/12 离线步骤通过，第 13 步免除（未跑）**；核心负例 10/10；最终 secrets 重扫 0 真命中；验证器 20/20；全量套件 315 通过（建前与建后两次重跑一致）。打包文件与磁盘逐字节一致（`verifiers.py` `8df19bf1…`、`report.py` `9463bdd5…`、`report.html` `1fd5393f…`）；适配器 5/5 与 R9 wheel 一致（P1-R5-02 免除链再核）；R10 vs R9 全 wheel 仅 2 条目不同（`verifiers.py` + `RECORD`）。旧 wheel 未动：W14 两份 `a0c54013…`、R5 一份 `6e1f579a…`（SUPERSEDED）、R6 一份 `f6cb106a…`（SUPERSEDED）、R7 一份 `2887c253…`（SUPERSEDED）、R8 一份 `6e865d4d…`（SUPERSEDED）、R9 一份 `d33cf1b0…`（现 SUPERSEDED）。验收过程如实记录：Worker D 在验收脚本完成后、拆包核对前收到一条执行风险提示，命令本身 exit 0、无实际拒绝；D 按提示字面停下四项拆包核对，验收当时为 PARTIAL；协调员按已有教训直接跑了续作步骤（均为本地构建 wheel 的只读核对命令，全部 exit 0），补完适配器 5/5、拆包核对、secrets 重扫与建后套件；D 的 §§1–9 原文保留，§10 取代其 PENDING 标记；验收最终状态 COMPLETE。证据 `artifacts/R10/release_acceptance.md`。
- **证据同步（Worker E，本工作员）**：R10 改动/新文件已全部上传 Drive 并逐项核对 MD5；Drive 与磁盘全量核对 **172/172 MATCH**（逐文件 `files get` 复核，2026-11-29 ~16:28 UTC；附录快照 170/170 + 二核对文件逐项核对 + 三处原位更新逐项复核，见 `r10_final_compare.json` verification 小节）；总清单 `artifacts/R5/r5_evidence_index.md` §11；发送稿 `artifacts/R10/r10_send_draft.md`（只存磁盘，14,387 B，SHA256 `ec3bb49c58adfd82625d63cf830a895981322a5cca25d23160704606b1dfbe6a`）。
- **`tasks/progress.json`**：未改动（Worker C 已置为 `R9_FAIL_R10_PENDING`，current_task `R10`）；本轮仅原位同步至 Drive（Drive 原为 R9 版，内容未改）。
- **发送**：同一新对话第 5 轮（最后一轮），模型 GPT-6.2，档位当场核对 "6 Extra High"（由主聊定夺），每条消息末尾加“请使用谷歌云盘以及任何需要的插件，如果有了的话就算了。”，正文只写要点与 Drive 链接、附件为主、一次粘贴；只有 FINAL_VERDICT: PASS 才上传 GitHub 公开库。

## R8 同步（2026-11-29，离线完成，零模型调用）

- **R7 裁决**：FINAL_VERDICT: FAIL（2026-11-29 11:31 GMT 发送，同一新对话第 2 轮；GPT 工作 17 分 5 秒；裁决原文 `artifacts/R2/gpt_r7_verdict.md`，8,166 B，SHA256 `97e54c0c…`）。赢的三项：P1-R6-01 CLOSED（路径 (a) PID namespace）、P2-R6-02 ACCEPTED（措辞同步 + 检查 20）、R7 wheel 身份 VERIFIED、离线验收 ACCEPTED、provisional candidate ACCEPTED；正式 live3 结论仍 INCONCLUSIVE；P0 0。一个新阻断（阻止公开发行）：P1-R7-01 全局 root UID 映射下 RLIMIT_NPROC 无法阻止 fork bomb。
- **P1-R7-01 已修（Worker A，降权 + 沙箱内 NPROC）**：R7 机制在 preexec 设限，内核按调用方 uid 在宿主范围计数，对真 uid 0 不实施；本机 R7 测试通过是假象（本 VM 的 "root" 为 kuid 131072）。修复：命令以内 uid 1000 运行（映射到调用方 uid + 1），bootstrap 写两行 uid/gid map，launcher 子进程 setgid/setuid(1000) 后在沙箱内应用 RLIMIT_NPROC；NPROC 不再经 preexec 设置。cgroup `pids.max` 本机实测不可用（controllers 为空、`/sys/fs/cgroup/pids.max` 不存在、写 `+pids` 报 I/O 错误、子 cgroup 写 `pids.max` 报 Permission denied），未采用；fail-closed 保留为兜底。新回归测试 `test_process_limit_blocks_fork_bomb_under_root_uid_mapping`（exit 42、FORK_BLOCKED、uid_map 首行 `0 0 1`、UID 1000、pids.max 为 max 或不存在、`max_processes == 20`）；旧测试改用 plain 限 20；子 netns 探针改形（降权命令无法创建嵌套 netns，断言 `NETNS_DENIED`）；`/tmp` 哨兵与 run 目录文件 chmod 0644（umask 0007）；`test_recovery.py:221` whole-tree 用语已改写，两文件 0 命中。变异检查：(a) NPROC=None 时 FORK_ALL_OK / exit 0；(b) 降权=None 时 RelayError 拒绝运行。`ExecutionSafetyTests` 19 个全过，全量套件 **298 通过 + 1 跳过**。剩余局限 8 项（本机 kuid-131072 实测 + 对 GPT kuid-0 宿主的构造论证、非 root uid 只能读 world-readable 树外文件、worktree chown 后 best-effort 恢复、无 cgroup 第二层限制、嵌套 netns 不可创建、`/tmp` 仍可见、保证按 run 计、degraded tier 仍拒绝）。证据 `artifacts/R8/p1_r7_01_fix.md`。
- **两项文档清理已完成（Worker B + 协调员复核）**：(a) 检查 18 detail 补 PID namespace 清理说明（sweep-scope boundary only，子 netns 后代由 PID namespace 清理），验证器 **20/20 通过**，检查数仍 20；(b) `test_recovery.py:221` 注释 whole-tree 用语已由 Worker A 改写，协调员 grep 复核两文件 0 命中。证据 `artifacts/R8/doc_cleanup_r8.md`。
- **新发行候选验收（Worker D）**：新 wheel `artifacts/R8/release_candidate/relaypatch-0.0.1-py3-none-any.whl`（133,312 B，SHA256 `6e865d4d…`，41 条目）；干净环境验收 **12/12 离线步骤通过，第 13 步免除（未跑）**；核心负例 10/10；最终 secrets 重扫 0 真命中；验证器 20/20；全量套件 298 通过。打包文件与磁盘逐字节一致（`verifiers.py` `b860cdb7…`、`report.py` `9463bdd5…`、`report.html` `1fd5393f…`）；适配器 5/5 与 R7 wheel 一致（P1-R5-02 免除链再核）；R8 vs R7 全 wheel 仅 2 条目不同（`verifiers.py` + `RECORD`）。旧 wheel 未动：W14 两份 `a0c54013…`、R5 一份 `6e1f579a…`（SUPERSEDED）、R6 一份 `f6cb106a…`（SUPERSEDED）、R7 一份 `2887c253…`（现 SUPERSEDED）。证据 `artifacts/R8/release_acceptance.md`。
- **证据同步（Worker E，本工作员）**：R8 改动/新文件已全部上传 Drive 并逐项核对 MD5；Drive 与磁盘全量核对见 `artifacts/R8/drive_sha_check.md`；总清单 `artifacts/R5/r5_evidence_index.md` §9；发送稿 `artifacts/R8/r8_send_draft.md`（只存磁盘）。
- **`tasks/progress.json`**：overall_status 已改为 `R7_FAIL_R8_PENDING`，current_task `R8`。

## R9 同步（2026-11-29，离线完成，零模型调用）

- **R8 裁决**：FINAL_VERDICT: FAIL（2026-11-29 13:15 GMT 发送，同一新对话第 3/5 轮；GPT 工作 18 分 21 秒；裁决原文 `artifacts/R2/gpt_r8_verdict.md`，10,935 B，SHA256 `6daee410…`）。赢的三项：P1-R7-01 窄义复现 CLOSED、两项文档清理 ACCEPTED、R8 wheel 身份 VERIFIED、离线验收 ACCEPTED、provisional candidate ACCEPTED；正式 live3 结论仍 INCONCLUSIVE；P0 0。两个新阻断（均阻止公开发行）：P1-R8-01 setuid 特权重新获取；P1-R8-02 UID/GID 身份冲突。
- **P1-R8-01 已修（Worker A，不可撤销 PR_SET_NO_NEW_PRIVS）**：launcher 的 forked 命令子进程在 setgid/setuid 降权后、exec 前设 `PR_SET_NO_NEW_PRIVS`（prctl 38，经 ctypes），读回（prctl 39）确认；失败 exit 125 拒绝运行，永不无保护执行；覆盖原始 posix_spawn（经 wrapper `__closure__` 取回）、`_posixsubprocess.fork_exec`、plain execve（有 no_new_privs 时 execve 忽略 setuid/setgid 位与文件 capabilities）。宿主遮蔽：本 VM 宿主已对全部进程设 `NoNewPrivs: 1`，pre-fix 复现未复现 GPT 绕过（`BEFORE euid=1000`、`FORK BLOCKED kids=18`、`BYPASS NO`），对照 C1（`prctl(38, 0)` 报 EINVAL，不可清除）与 C2（沙箱外 nobody 运行 setuid 二进制仍 `euid=65534`）钉死这是宿主属性；字面 GPT 复现本机不可获得，缺陷在 GPT 宿主（NoNewPrivs=0）上真实存在；修复后复现逐字节相同符合预期，差异只在 strace 轨迹（launcher 自己发 prctl）。新测试 5 项（对抗测试经两条原始路径、直接 NNP 断言、env seam、变异测试（本宿主跳过，在 NNP=0 宿主上不跳过）、strace prctl 测试）；Worker A 阶段全量套件 **303 通过 + 2 跳过**，`ExecutionSafetyTests` 24/24。剩余局限 6 项（宿主 NNP=1 验证 + 按构造论证、只管 exec 时转换、无 cgroup、合法提权被挡、`/tmp` 仍可见）。证据 `artifacts/R9/p1_r8_01_fix.md`。
- **P1-R8-02 已修（Worker B，专用沙箱身份 + 群组清空）**：外层 uid/gid 改为运行时选定——调用用户的 subordinate 范围（`/etc/subuid`、`/etc/subgid`）优先，否则保留范围 60000–61183 首个经核实不存在且可映射的 id（核对名数据库、`/etc/passwd` 与 `/etc/group`、live 进程、可映射性，bootstrap 写 map 前再校验）；无安全身份即 RelayError（`isolation_violation`）拒绝运行，绝不回退。Supplementary groups 由 bootstrap 子进程在创建 user namespace 之前清空，launcher 在 exec 前再校验 Groups 为空；primary gid 仍为降权 gid。本宿主 `/etc/subuid` 为空，实测选定 `(60000, 60000)`，uid_map 第二行 `1000 60000 1`。Pre-fix 复现：legacy uid 1 的 0600 canary 被读并改写，另一真实 uid 100 的被拒；supplementary gid 1 时 root:gid1、0640 文件被读、Groups 报 `[1000]`。Post-fix：0600/0640 canary 均 `DENIED PermissionError errno=13`，Groups 为空。被反驳的“工作树外只能读 world-readable”旧表述已更正（`release_decision.md` 顶部 `## R9 更新` + 两处 dated R9 更正；R8 历史章节保留不动）。新测试 4 项（0600 私有文件、0640 group 文件、Groups 为空、fail closed 三子项）；直接 fork-bomb 在新身份下重跑仍被阻止（exit 42 / FORK_BLOCKED）。全量套件 **307 通过 + 2 跳过**，`ExecutionSafetyTests` 28/28。剩余局限 9 项（kuid-131072 实测 + 构造论证、保留范围为约定非内核保留、bootstrap 再校验与写 map 间微秒级窗口、`/proc` 扫描 best-effort、无持久沙箱账户、worktree chown 后 best-effort 恢复、`/tmp` 仍可见、degraded tier 仍拒绝、PID-namespace 保证按 run 计、无 cgroup）。证据 `artifacts/R9/p1_r8_02_fix.md`；`release_decision.md` R9 更正。
- **进程限制重验**：直接 fork-bomb 在新身份下重跑仍被阻止（exit 42 / FORK_BLOCKED）；对抗探针经两条原始路径各在第 18 个子进程后被阻止（`FORK BLOCKED kids=18` 两次）；PID-namespace 正常结束与超时回归在 28 项内均通过。
- **新发行候选验收（Worker D）**：新 wheel `artifacts/R9/release_candidate/relaypatch-0.0.1-py3-none-any.whl`（139,415 B，SHA256 `d33cf1b0…`，41 条目）；干净环境验收 **12/12 离线步骤通过，第 13 步免除（未跑）**；核心负例 10/10；最终 secrets 重扫 0 真命中；验证器 20/20；全量套件 307 通过。打包文件与磁盘逐字节一致（`verifiers.py` `ee516f51…`、`report.py` `9463bdd5…`、`report.html` `1fd5393f…`）；适配器 5/5 与 R8 wheel 一致（P1-R5-02 免除链再核）；R9 vs R8 全 wheel 仅 2 条目不同（`verifiers.py` + `RECORD`）。旧 wheel 未动：W14 两份 `a0c54013…`、R5 一份 `6e1f579a…`（SUPERSEDED）、R6 一份 `f6cb106a…`（SUPERSEDED）、R7 一份 `2887c253…`（SUPERSEDED）、R8 一份 `6e865d4d…`（现 SUPERSEDED）。证据 `artifacts/R9/release_acceptance.md`。
- **文档补记（Worker C）**：`artifacts/R8/doc_cleanup_r8.md` 补 §6——§0 item (b)“未完成”的过期表述已修正为已完成（R8 Worker A 落地后协调员 grep 复核两文件 0 命中）；文件现为 12,880 B，SHA256 `9a4d0e1e…`。
- **证据同步（Worker E，本工作员）**：R9 改动/新文件已全部上传 Drive 并逐项核对 MD5；Drive 与磁盘全量核对见 `artifacts/R9/drive_sha_check.md`；总清单 `artifacts/R5/r5_evidence_index.md` §10；发送稿 `artifacts/R9/r9_send_draft.md`（只存磁盘）。
- **`tasks/progress.json`**：overall_status 已改为 `R8_FAIL_R9_PENDING`，current_task `R9`。

## R7 同步（2026-11-29，离线完成，零模型调用）

- **R6 裁决**：FINAL_VERDICT: FAIL（2026-11-29 09:39 GMT 发送，同一新对话第 1 轮；GPT 工作 12 分 6 秒；裁决原文 `artifacts/R2/gpt_r6_verdict.md`，10,970 B，SHA256 `e65f1e63…`）。赢的四项：P1-R5-01 CLOSED（窄义，degraded 拒绝 + 20 目标遮盖）、P2-R5-01 CLOSED（费用组成 249 笔 $0.0196632 + 51 笔 $0.0029822）、P1-R5-02 免除 ACCEPTED（仅适配器模块，5/5 逐字节一致）、R6 wheel 身份 VERIFIED、离线验收 ACCEPTED、provisional candidate ACCEPTED；正式 live3 结论仍 INCONCLUSIVE；P0 0。两个新阻断（均阻止公开发行）：P1-R6-01、P2-R6-02。
- **P1-R6-01 已修（Worker A，路径 (a) PID namespace）**：`verifiers.py` 两档沙箱前缀加 `-p -f`，launcher 在 `unshare -p -f` 后作新 PID namespace 的 PID 1（fork + wait + reap + 状态文件），PID 1 退出时内核杀掉 namespace 内全部后代（含进入子 netns 并 setsid 的后代）；命令本身作 PID 2（PID 1 会忽略内部信号）；netns sweep 保留为备份。R6 的 `test_sub_netns_escape_survives_sweep` 已替换为两项回归测试（正常结束与超时后均无残留，证明文件先证逃逸者确已启动）；`ExecutionSafetyTests` 18 个全过，全量套件 **297 通过 + 1 跳过**；变异验证 A–D 均如预期；cgroup 实测后未用（`memory.max` 缺失、non-root 创建 EPERM）。9 项保留限制（`/tmp` 工作树外仍可读、具名路径遮盖非完整文件系统、无 seccomp/cgroup、NPROC 按 uid 全宿主计线程数且沙箱自身需两次 fork、超时路径 `stragglers_killed` 计时依赖、degraded 宿主仍拒绝全部验证、`/etc/crontab` 未行使、保证按 run 计、launcher 每 run 多一个 Python 进程）。证据 `artifacts/R7/p1_r6_01_fix.md`。
- **P2-R6-02 已修（Worker B + 收尾）**：`release_decision.md` 新增 `## R7 更新` 一节、改写 3 处现行表述（R5 历史章节保留不动），收尾时占位填入路径 (a) 表述（两处同改 + 三处一致性更新，`覆盖全部后代进程` 2 命中、`撤回进程树` 0 命中）；`verifiers.py` 措辞 patch 已应用（B1–B7，whole-tree 表述 0 命中；`test_recovery.py:221` 注释残留一处，范围外）；验证器新增检查 20（证据路径标记 × 决策文件表述 × `verifiers.py` 措辞三方交叉一致）并修订检查 18（现行-section 断言），**20/20 通过**；`test_report.py` 新增 12 个检查-20 fixture 测试。W11 整体仍 NOT CLOSED（待 R7 终审裁定）；live3 仍 INCONCLUSIVE。证据 `artifacts/R7/p2_r6_02_fix.md`；措辞 patch `artifacts/R7/verifiers_wording_patch.md`。
- **新发行候选验收（Worker D）**：新 wheel `artifacts/R7/release_candidate/relaypatch-0.0.1-py3-none-any.whl`（127,932 B，SHA256 `2887c253…`，41 条目）；干净环境验收 **12/12 离线步骤通过，第 13 步免除（未跑）**；核心负例 10/10；最终 secrets 重扫 0 真命中；验证器 20/20；全量套件 297 通过。打包文件与磁盘逐字节一致（`verifiers.py` `4643abb1…`、`report.py` `9463bdd5…`、`report.html` `1fd5393f…`）；适配器 5/5 与 R6 wheel 一致（P1-R5-02 免除链再核）。旧 wheel 未动：W14 两份 `a0c54013…`、R5 一份 `6e1f579a…`（SUPERSEDED）、R6 一份 `f6cb106a…`（现 SUPERSEDED）。证据 `artifacts/R7/release_acceptance.md`。
- **证据同步（Worker E，本工作员）**：R7 改动/新文件已全部上传 Drive 并逐项核对 MD5；Drive 与磁盘全量核对见 `artifacts/R7/drive_sha_check.md`；总清单 `artifacts/R5/r5_evidence_index.md` §8；发送稿 `artifacts/R7/r7_send_draft.md`（只存磁盘）。
- **`tasks/progress.json`**：overall_status 已改为 `R6_FAIL_R7_PENDING`，current_task `R7`。

## R6 同步（2026-11-29，离线完成，零模型调用）

- **R5 裁决**：FINAL_VERDICT: FAIL（2026-11-29 07:24 GMT，同一对话第 5/5 轮、最后一轮；裁决原文 `artifacts/R2/gpt_r5_verdict.md`，11,632 B）。接受的：G3 分拆、P2-R4-01 三项指定修复、证据同步 112/112、新 wheel 为 provisional release candidate（12/12 离线验收）、诊断库收缩主张；P1-R1-01 / P1-R2-01 / P1-R2-03 网络逃逸已关闭；正式 live3 结论仍 INCONCLUSIVE；P0 0。三个新阻断（均阻止公开发行）：P1-R5-01、P2-R5-01、P1-R5-02。
- **P1-R5-01 已修（Worker A2）**：degraded tier 拒绝执行不可信补丁（`_run_restricted` 内 `filesystem.mode == "none"` raise `RelayError: isolation_violation`，不建 launcher/blocker/run 目录）；full-tier 遮盖 5 → 20 目标（新增 `/var`、`/opt`、`/srv`、`/mnt`、`/media`、`/etc/sudoers.d`、`/etc/cron.d`、`/etc/ssl/private`、`/etc/sudoers`、`/etc/shadow-`、`/etc/gshadow-`、`/etc/passwd-`、`/etc/group-`、`/etc/environment`、`/etc/crontab`）；有意不遮盖 `/usr`、`/tmp`、`/proc`、`/sys` 与运行必需的 NSS/运行时文件。6 个新测试全过（3 个 degraded 拒绝、子 netns 逃逸存活、20 目标边界遮盖、`/tmp` 哨兵仍可见），变异验证 3 组均如预期；`ExecutionSafetyTests` 17 个全过，全量套件 **284 通过 + 1 跳过**。剩余局限：子 netns 逃逸仍在扫掠之外、`/tmp` 未遮盖、degraded 宿主上验证一律拒绝。证据 `artifacts/R6/w11_degraded_fix.md`。
- **P2-R5-01 已修（Worker P2）**：`report.py` 新增 `CORRECTED_VERDICT_REASON`，`report.json:34` 与 `report.html:17` 的 reason 改为正确拆分（249 笔重跑首轮 $0.0196632 + 51 笔孤儿单次 $0.0029822，合计 $0.0226454），其余冻结句逐字保留，verdict 仍 INCONCLUSIVE；验证器新增检查 19，**19/19 通过**；冻结的 `live3_run.json`（`2c47f9b3…`）与 `make_live3_results.py`（`77f48658…`）未动。三处过时引用（`live3.md:188`、`cost_interval.md:177` J-3、本文件 `review_package.md:129`）已由同步工作员按 §7 建议措辞做 dated 更正。证据 `artifacts/R6/p2_r5_01_fix.md`。
- **P1-R5-02 免除证据（Worker C）**：适配器 5 个文件在 W14 wheel（`a0c54013…`）与 R5 wheel（`6e1f579a…`）中逐字节一致（5/5）；W14 live probe 为真实双供应商端到端探针（$0.0001198 list-price 估计，两腿均通过），linkage 经 `install_matrix.json`、验收 stdout 与探针脚本（已安装 wheel 的 venv 下、源码树外运行）建立；结论 **ESTABLISHED（仅适配器模块）**。局限：免除不及 report.py/verifiers.py 的改动、探针所用 verifier 非逐字节一致、费用为估计 invoice unknown、R6 未重跑 live probe。证据 `artifacts/R6/live_probe_exemption.md`。
- **新发行候选验收（WE）**：新 wheel `artifacts/R6/release_candidate/relaypatch-0.0.1-py3-none-any.whl`（125,927 B，SHA256 `f6cb106a…`）；干净环境验收 **12/12 离线步骤通过，第 13 步免除（未跑）**；核心负例 10/10；最终 secrets 重扫 0 真命中；验证器 19/19；全量套件 284 通过。旧 wheel 未动：W14 两份 `a0c54013…`、R5 一份 `6e1f579a…`（现 SUPERSEDED）。证据 `artifacts/R6/release_acceptance.md`。
- **证据同步（WS，本工作员）**：R6 改动/新文件已全部上传 Drive 并逐项核对 MD5；Drive 与磁盘全量核对见 `artifacts/R6/drive_sha_check.md`；总清单 `artifacts/R5/r5_evidence_index.md` §7；发送稿 `artifacts/R6/r6_send_draft.md`（只存磁盘）。
- **`tasks/progress.json`**：overall_status 已改为 `R5_FAIL_R6_PENDING`，current_task `R6`。

## R5 同步（2026-11-29，离线完成，零模型调用）

- **R4 裁决**：FINAL_VERDICT: FAIL（2026-11-29 04:36 GMT，同一对话第 4/5 轮；裁决原文 `artifacts/R2/gpt_r4_verdict.md`，16,343 B）。决定性问题三项：W11 完整执行安全边界尚未满足、费用归属一处重要边界错误（G3 全部 85 笔归入 live3 被否决）、没有新的发行候选。P1-R1-01 / P1-R2-01 已关闭；P1-R2-03 网络逃逸子问题已关闭；P1-R1-03 完整成本核算继续 OPEN；W11 完整合同 OPEN；P1-R1-04 正式实验资格 INCONCLUSIVE。
- **W11 三项均已实现（WB）**：文件访问 mount cover（`/home`、`/root`、`/etc/ssh` 盖空 tmpfs，`/etc/shadow`、`/etc/gshadow` 绑 `/dev/null`；canary 不可见、密钥不可见、shadow 读为空）、资源限制（CPU 120 s、地址空间 2 GiB、进程数 256、文件描述符 256，均已实测）、进程树终止（setsid + killpg + netns sweep；超时与已完成运行的分离守护进程均被清除）。11 个新测试全过，全量套件 276 通过。剩余局限：具名路径遮盖非完整文件系统（`/tmp` 未遮盖）、非 root degraded 档只有网络隔离、无 seccomp/cgroups。证据 `artifacts/R5/w11_execution_safety.md`；状态同步 `artifacts/R5/w11_status_update.md`（release_decision.md、validate_report.py、p2_r4_01_fix.md 的 W11 表述已同步改写）。
- **费用按 GPT R4 §2 分拆 G3**：OpenAI 64 笔 $1.1534336 计入 live3 lineage，DeepSeek 21 笔 $0.9289728 归属 live2；live3 三组上界：条件 $14.7016561、严格结构 $22.8509746、无假设 $26.3923396（回退口径条件 $13.5482225、严格结构 $21.6975410）；R4 数字 $15.6306289 / $23.7799474 / $27.3213124 已取代。live2 自身 43 笔 DeepSeek 重跑同价缺口已评估（最佳估计约 $0.0007，条件性时间窗上界 $0.063661417）。证据 `artifacts/R5/cost_interval_r5.md`。
- **P2-R4-01 三处已修（WCD）**：报告 `strict_reading_note` 改为正确表述（S0 计入分母作失败；S2a 排除重算）；`release_decision.md` 改为 R5 上界口径；核心负例 9/9 → 10/10。验证器 18/18 通过（新增检查 16–18）；`report.json` / `report.html` 已重建（SHA `6b81a94a…` / `95897106…`）。冻结的 `make_live3_results.py` 与 `live3_run.json` 仍保留 harness-error 旧 note（冻结记录，报告侧已修正）。证据 `artifacts/R5/p2_r4_01_fix.md`。
- **新发行候选验收（WE）**：新 wheel `artifacts/R5/release_candidate/relaypatch-0.0.1-py3-none-any.whl`（124,292 B，SHA256 `6e1f579a…`）；干净环境验收 12/13 步通过（第 13 步双供应商 live 探针未跑，离线范围；验收脚本为仅改路径的改编副本）；核心负例 10/10；最终 secrets 重扫 0 真命中；全量套件 276 通过。旧 wheel 两份副本未动，仍标注 NOT A CANDIDATE。证据 `artifacts/R5/release_acceptance.md`。
- **证据同步（WS）**：R5 改动/新文件已全部上传 Drive 并逐项核对 MD5；Drive 与磁盘全量核对见 `artifacts/R5/drive_sha_check.md`；总清单 `artifacts/R5/r5_evidence_index.md`。
- **`tasks/progress.json`**：overall_status 已改为 `R4_FAIL_R5_PENDING`，current_task `R5`。

## R4 同步（2026-11-29，离线完成，零模型调用）

- **W11 真实 OS 沙箱**：`relaypatch/relaypatch/verification/verifiers.py`（`_probe_sandbox_prefix` / `_get_sandbox_prefix`）——每个可信命令包进 `unshare -U -r -n`（用户+网络命名空间）；无沙箱时拒绝执行（fail-closed）；R3 的 Python 层 `_SOCKET_BLOCKER` 保留为纵深防御。回归：3 新测试 + 1 更名（`test_recovery.py`），全量套件 **263 通过 + 1 跳过**。剩余局限：只隔离网络、不隔离文件系统；依赖外部 `unshare` 与内核用户命名空间。证据 `artifacts/R4/w11_sandbox.md`。
- **费用口径修正（清单第 2 项）**：可恢复下界 **$12.1531821** 不变；新增 **G3 live2 系未知首轮缺口：85 笔、上界 $2.0824064**（live2 账本 86 笔无结算预留 $2.1266432，减 1 笔 live2 内已完成 $0.0442368；独立核对脚本 `artifacts/R4/verify_g3.py` 已复现）；同价缺口新增**严格结构上界 B1′ $8.5891717**（122,811 候选末轮，与时间窗无关）；**条件情景上界 $15.6306289**、**严格结构上界 $23.7799474**、无假设上界 $27.3213124；R4 初版 $13.5482225 算术正确但漏计 G3。$0.0226454 = 重跑首轮 $0.0196632 + 孤儿单次 $0.0029822；“真实总额落在 [$12.1531821, $12.5930353]”已撤回。证据 `artifacts/R4/cost_interval.md`（+ `cost_recompute.json` / `cost_recompute2.json`）。G3 归属边界待 GPT 裁决（若推翻，条件情景上界退回 $13.5482225）。
- **B2 重标注**：`B2_LIVE_CACHE_EFFECT: NOT_ESTABLISHED`、`B2_OFFLINE_BYTE_ACCOUNTING: MEASURED`（B1/B2 载荷逐字节相同，cached_tokens 全 0）。`report.json` / `report.html` 已重建，验证器 **15/15 通过**（report.json SHA `2bb37a1d…`，report.html SHA `10d28317…`）。
- **发行主张收缩**：诊断库 + 探索性证据（模板簇 B5 下界 +7.41pp 附全部限定），正式实验维持 INCONCLUSIVE；旧 wheel 继续标注不可作发行候选，未重建。
- **范围授权更正**：R3“逐字检索零命中”是错的——两句 Sam 原话已找到、可引用（`~/workspace/agents/c993f9ae-da76-4077-9dc2-4b8985e96530/tool-output/context_fetch-call_01a20e25ec43741294bacf396a5a309a.txt` 第 164–165 行，2026-11-24 12:44:50/57 GMT；该文件是保存下来的 agent context-fetch transcript，非聊天原生 transcript 存档）。仍无正式范围变更批准文件；路径 (b) 已由 R3 采用。证据摘录 `artifacts/R4/scope_quotes_excerpt.txt`（SHA `fedcc703…`）。
- **证据一致性横扫**：R3 漏传原因已查实（封闭清单 + 只数已传文件 + 4 份 `.pre-r3.bak` 假象 + 无上传日志）；6 个旧版 + 11 个缺失文件补传中（阶段 2，逐项 MD5 核对后写 `artifacts/R4/drive_sha_check.md`）；**P1-R1-01 已关闭**：4 个原始文件（live2/live3 JSONL + sqlite，约 1.18 GB）已上传 Drive 并 MD5 核对。
- **R3 裁决原文**：`artifacts/R2/gpt_r3_verdict.md`（17,745 B，FINAL_VERDICT: FAIL）；R2 原文 `artifacts/R2/gpt_r2_verdict.md`。
- **`tasks/progress.json`**：overall_status 已改为 `R3_FAIL_R4_PENDING`，current_task `R4`。

## R3 同步（2026-11-28，离线完成，7 号工作员）

- **裁决器已修**：`artifacts/W12/make_live3_results.py`（成本完整性为 PASS 必要条件）；`live3_run.json` / `live3_verdict.json` verdict PASS → INCONCLUSIVE；B5 +18.82pp 等比较数字逐位不变。证据 `artifacts/R3/adjudicator_fix.md`。
- **三项判断调用新状态**：(a) ACCEPTED 已关闭；(b) 附 549 行逐尝试表与缺口上下界 [$0, $0.4398532]（最佳估计约 $0.0013），仍请 GPT 裁决缺口是否可接受；(c) 已修、verdict 已改 INCONCLUSIVE。
- **模板分割**：正式结论句“若无法仅靠既有数据满足冻结协议，正式实验维持 INCONCLUSIVE、既有数据降为探索性证据”；27 种模板 27/27 跨 split，真正新模板 0 种；B5 模板簇下界 +7.41pp。既有 holdout 一律标“已观察（observed），非盲测 holdout”。
- **分层限定**：4,375 材料齐全任务上 B5 低 3.01pp（95% CI [−3.30, −2.73]pp，单侧下界 −3.25pp），单独按 −2pp 界限判定不通过；2,430 材料不全任务上 +58.13pp；B2 live“缓存”未经证实；无独立“时区”字段。
- **对账修正**：249 真重跑 + 51 单次调用孤儿（“300 个重跑作业”作废）；$12.1531821 为可恢复范围内的对账总额（下界），真实总额 ~~[$12.1531821, $12.5930353]~~（R4 订正：该区间已撤回；条件情景上界 $15.6306289、严格结构上界 $23.7799474，见上节），最佳估计约 $12.1545（点估计，探索性）。
- **范围授权**：无正式范围变更批准，只有 Sam 口头指定；~~不得把“openai 和 dsh吧 试一下”“codex和dsh”当作 Sam 原文引用（逐字检索零命中）~~（R4 更正：两句原话已找到、可引用，见上节；R3“零命中”结论是检索范围漏了 `~/workspace/agents/*/tool-output/`，已作废）；路径 (a) 补确认 / (b) 列为缺口维持 INCONCLUSIVE——**R3 终审已采用路径 (b)**。
- **发行状态**：发行候选未通过终审，状态“待 R3”；旧 wheel（103,662 B，sha `a0c54013…`）仍含错误 PASS 的 report.html，标注不可作发行候选，未重建 wheel。
- **`tasks/progress.json`**：overall_status 已改为 `R2_FAIL_R3_PENDING`，current_task `R3`；W12/W13/W14 的 next_action 已同步。

## R2 补审包（2026-11-28 ~21:5x GMT，离线完成）

- **P2 修正**：live2 缺失 **154,114**（原 194,661 是 50,319 条旧快照）；task×condition 无评分运行 **0 / 40,830**（原 16,825 也是旧快照数）；live3 分类表 completed|通过 165,571、completed|未通过 78,984、failed|未通过 425（harness 263、transport 147、parse 15）。详见 `artifacts/R2/p2_corrections.md`。
- **敏感性分析**：全部口径（冻结复现、harness 排除/计失败、不利填补、分供应商、分 holdout/calibration）下三组比较均通过 −2pp 界限；S0 与已发表值逐位一致。详见 `artifacts/R2/sensitivity.md`。
- **9 项证据 (a)–(i)**：冻结文档原文、源码/wheel/manifest、预注册/任务清单/时间线、原始记录 hash、敏感性、对账、源码映射、W13、W14+secrets 重扫（0 命中）。总清单 `artifacts/R2/r2_evidence_index.md`。
- **Drive 归档**：`RelayPatch-R1-R2-evidence`（https://drive.google.com/drive/folders/1O3wiWVKj9RhyGD19lyElv6quroHVuL0j），40 文件，已用连接器搜索确认可搜到；此前 Drive 上无任何 RelayPatch 文件。
- **三项判断调用待 GPT 裁决**：(a) harness-error 任务单位规则 vs 字面代码；(b) 300 作业 ledger 对账；(c) 新增——成本轴未满足预注册字面要求（`live_cost_measured: false`，410 次运行费用 unknown）。
- **附带数字更正**：MANIFEST mismatch 11 文件（不是 10 个；新增 package-check.json）；W14 核心负例 10/10（不是 9/9，属误计；见证据 (i)）。

## W14 DONE（发行候选验收，2026-11-28 ~20:5x GMT）

- **决定**：实验性交接诊断库（非省钱产品），待发布——无外部发布授权；终审提交与 GitHub 上传由主 agent 执行，PASS 才公开。决定见 `artifacts/W14/release_decision.md`。
- **验收**：干净 venv 安装重建 wheel（103,662 B，sha256 `a0c54013…`）13 步全过：控制台、demo/demo-full（0 模型调用）/verify、README API hook、packaged_data（7 contracts、3 examples）、负例 10/10（R2 更正：原写 9/9 系误计）、示例配置、节省扫描 0 命中、双供应商实测（openai gpt-6-luna + deepseek deepseek-flash 各 1 次，票据均通过，$0.0001198）。
- **修掉**：`packaged_data` 藏 report.html（glob 只列 `*.json`）、pyproject 未打包 `*.html`、package-check.json 过期、探针证据存报错原文（含打码假 key，已修为只记结果码）。
- **能力表**：`artifacts/W14/capability_matrix.json`——openai/deepseek 已探针，anthropic/gemini 未探针，tools/session 全未探针，native 全 false。
- **下一步**：主 agent 刷新 `artifacts/R1/review_package.md`（补 live2/live3/W13/W14 结果）后派 R1 终审（云端浏览器、GPT-6、Extra High、每消息加 Drive 尾、每对话最多 5 轮）；上传只在 FINAL_VERDICT: PASS 时进行，上传前重扫 secrets。


## W13 DONE（本地报告与可重放导出，2026-11-28 ~20:2x GMT）

- **交付**：`relaypatch/relaypatch/report.py`、`relaypatch/examples/report.html`（离线自包含，无 `<script>`/外部引用）、`artifacts/W13/report.json`、`artifacts/W13/report_validation.json`（15/15 通过）、`relaypatch/tests/test_report.py`（6 测试）。
- **对账**：报告构建时流式重读 244,980 条原始记录，与冻结聚合逐项核对（记录/通过/费用/每条件/守卫数/prompt hash/独立 verdict 文件）；验证器再独立复核 headline、totals、verdict、3 项比较（0.01pp 内）。
- **Trace**：P07_missing_base，4 条明细运行离线重放全匹配（B5 2,206 字节过、B1 41 字节缺 revision_note 失败；prompt hash 与冻结值一致）。
- **事件**：5 个无尝试间隙（live2 暂停 2、计划切流 1、runner 停机 2：17:18–17:22 FD 致死、18:23–18:27 双臂断网）；ARM STOPPED 55 行（deepseek 27、openai 28）；失败 425 条（harness 263、transport 147、parse 15）。
- **套件**：247 测试（241 + 6 新）双解释器通过；plan/demo（0 模型调用）/verify/独立合同 5/5 PASS。日志 `artifacts/W13/verify/`。
- **下一步**：W14 发行候选验收。终审提交与 GitHub 上传仍由主 agent 在 W14 后执行。


## W12 DONE（verdict PASS，2026-11-28）

- **跑完**：244,980/244,980 次调用（19:09Z），165,571 通过（67.6%）；正式样本 6,805 任务全覆盖（0 缺失、0 重复、0 未评分任务-条件）。
- **比较**（配对 bootstrap 10,000 次，任务为单位，Holm 校正）：B5 vs B1 +18.82pp（单侧下界 +18.07pp）、B2 vs B1 −0.02pp（下界 −0.20pp）、B3 vs B1 +11.35pp（下界 +10.77pp），三项全过 −2pp 界限；正式 N 保守重算 5,831 < 6,805。
- **费用**：对账后 $12.1531821（全 OpenAI；DeepSeek 反代 $0）。B5 费用 2.07× B1、CPAO 比 1.55，无省钱结论。410 次运行费用 unknown（预留持有 $0.9551872），CPAO PARTIAL。
- **三处判断已披露**：① 263 条 harness-error 按任务单位规则不破坏完整性（严格读法应为 INCONCLUSIVE，见 strict_reading_verdict）；② ledger 对账按重跑机制（300 个作业，ledger 记首轮、JSONL 记末轮），对账后完全一致；③ R2 新增：成本轴未满足预注册字面要求（`live_cost_measured: false`，410 次运行费用 unknown，held $0.9551872 框住缺口，CPAO partial）。
- **独立复核**：verify_live3_independent.py 31/31 通过。证据：live3.md、results/live3_run.json、live3_verdict.json、live3_cost_note.md（续段）。
- **下一步**：W13（本地报告与可重放导出），再 W14（发行候选验收）。终审提交与 GitHub 上传仍由主 agent 在 W14 后执行。


## live3 FD 泄漏致死与修复（2026-11-28 ~17:21 GMT 死亡，~17:34 GMT 修复重起）

- **死因已证实，不是 OOM**：首进程 pid 3774 在 ~17:21 GMT 死亡；dmesg
  无 OOM-killer / "out of memory" / "killed process" 记录，内存紧张被杀的
  假说无证据。真因是 **FD 泄漏**：`Runner._ledger()` 每线程建一个账本
  `Store`（WAL 下 2 FD），`self.stores` 永不释放，且主循环每 chunk 新建
  一个 `ThreadPoolExecutor`（每 2,000 任务新增 64 线程、64 连接）；新进程
  pid 15509 跑 ~2 chunk 后已 416 FD（128 账本连接），按 ~128 FD/chunk，
  ~30 chunk 后撞 4096 上限——与死亡点（~108,707 任务）吻合。死亡前故障簇
  （JSONL 实数，全 repeat 2）：258 条 `Too many open files` harness
  error + 5 条 SQLite `unable to open database file`（openai P2295–P2305
  成簇）+ 106 条 `Connection error` transport error；另 5 条 deepseek
  `structured_parse_error`（repeat 1，模型输出非 JSON，无关）。失败均按
  协议记入 JSONL，断点续跑时跳过（永久失败，计入 verdict 分母）。
- **为什么主线程关不掉**：sqlite3 连接只能由创建线程关闭；主线程
  `close_stores()` 的 close() 全抛 `ProgrammingError` 被吞掉（离线复现
  确认；单线程 close 立即放 FD，跨线程 close 抛错、FD 留存）。
- **修复（只改 `artifacts/W12/run_live3.py`，预注册/模型/提示词未动）**：
  整个 run 一个 pool 复用 + `chunk_epoch`（工作线程在下个 chunk 首任务里
  从自己线程关上个 chunk 的 Store）+ 每 chunk 清 `self.stores` 列表。
  离线验证 8 线程 × 6 chunk FD 恒定；全量测试 241（240 过 + 1 跳过）
  双解释器通过。看门狗已改：重起前先把旧 stdout/stderr 拷成时间戳备份
  （~17:21 的死亡现场 stderr 正是被重起截断丢掉的）。
- **重起**：~17:34 GMT 停 pid 15509（SIGTERM，干净停），看门狗重起
  **pid 17575**（修复版代码），旧 stderr 归档为
  `live3_run.stderr.20261128-173440`。重起 2:44 时核实：FD **223**
  （账本连接恰 64 = 线程数，有界，旧进程同点 988 且在涨）、RSS 891 MB
  （旧进程 1.21 GB）、125,300 任务、失败仍 374（无新增）、已花 $5.49、
  外推 $12.10、止损无触发、两臂 ok。死亡烧掉的 ~374 条失败记录留在
  JSONL 里，不删不重跑。证据见 `live3_cost_note.md` §8。
- **继续**：每 ~30 分钟查进度 + FD；跑完 244,980 条算 verdict，过了则
  W13 → W14。终审提交与 GitHub 上传仍由主 agent 在 W14 后执行。

## W12 live3 全量运行进行中（2026-11-28 ~16:40 GMT 启动，pid 3774，64 workers）

Sam 定夺（2026-11-28 ~16:14 GMT，"换吧 最好能直接继承"，经主 agent 传达）：
**openai 臂继承 live2、deepseek 臂反代免费重跑，不充值官方 DeepSeek。**

- **继承**：live2 的 48,876 条 openai 记录已复制进
  `artifacts/W12/results/live3_runs.jsonl`（各带
  `provenance.carried_from == "live2"`；`experiment_id` 仍为 live2，
  因为调用是在 live2 下做的）。模型/接口/提示词/任务逐字相同；
  种子 20261128 → 20261129（只改任务顺序）；48,876 条 offline 字段
  在 live3 种子下逐项核对，0 不匹配（`verify_live3_carried.py`）。
- **deepseek 重跑**：live2 的 41,990 条 deepseek 记录（官方 API）不进
  live3，留在 live2 的部分样本里；live3 的 122,490 次 deepseek 调用
  全部用反代免费裸 id `deepseek-v4.1-flash` 重跑（$0；base_url 走
  3130 隧道代理到 WorkBuddy 反代；冻结前 16:22 GMT 再核实一次：
  200 OK / 1.513 秒 / credit 0 / quota 0% / reset 21:10:04Z；裸 id
  不在 81 个模型列表里，但第五次证实调得通）。官方 DeepSeek API
  在 live3 里一次也不调。
- **冻结**：`artifacts/W12/live3_preregistration.json`
  （RP-W12-20261128-live3；任务集与 live2 相同，同一 hash
  `sha256:221045bf9907…`；新种子 20261129；阈值不变；openai
  gpt-6-luna 直连；deepseek 反代裸 id + 核实结果 + 三项风险；
  继承明细 + holdout 已观测局限披露）。成本定夺见
  `artifacts/W12/live3_cost_note.md`：预期总额约 **$12.13**
  （openai）+ $0（deepseek）。
- **止损（按格混合感知）**：live2 的簇均价守卫在 live3 里会误触
  （两臂单价差两个数量级），已改为按 (family, provider) 分格：
  (a) 按格外推总额超 $100 停；(b) 滚动 1,000 次均价超该窗口实际
  格构成期望均价的 2 倍停。离线验证 `test_guard_mixaware_live3.py`
  8 项全过（真实窗口比率 1.0056；纯 openai 结构化窗口在 deepseek
  $0 调用后比率 1.00——簇均价守卫会在同一窗口上误触；合成高价
  窗口 2.54 触发 (b)；合成高价总额 $25,841.61 触发 (a)）。
- **冒烟**：openai 8/8（+$0.0005155）；deepseek 第一次 8/8 失败
  （runner 里 `import httpx`——probe venv 的 openai SDK 用改名后的
  `httpx2`，标准 `httpx` 没装；已修为 `httpx2` 优先、备选 `httpx`；
  共享 adapter 只加可选 `http_client` 参数），第二次 8/8 通过
  （返回模型均为裸 id，定价均为 "0"，结算 settled "0"）。
  第一次冒烟的 8 条伪记录（请求一次没发，attempts 为空）已清除，
  其余 48,884 条原样不动，见 `live3_cost_note.md` §7。
  全量测试双解释器各 241 个（240 通过 + 1 跳过）。
- **当前进度**：启动时 48,892 条已记录（48,876 继承 + 8 openai 新 +
  8 deepseek 新），已花 $4.5858215，外推总额 ~$12.13，无触发；
  待跑 196,088 次调用（73,606 openai + 122,482 deepseek），约 9 次/秒，
  预计约 6 小时。看门狗已改挂 live3（cron
  `relaypatch-live3-watchdog`，每 5 分钟；live2 的已删）。
  电脑关机导致反代不通时看门狗只等（先查 /health，不通不重跑）、
  不失败；裸 id 失效则停 deepseek 臂报回，不擅自换 id。
- **跑完**：按原任务书算 verdict，通过则 W13 → W14；任一止损触发、
  bare id 失效或 arm 停则停下报回。W12 保持 READY。

## W12 live2 已关闭（INCONCLUSIVE 部分样本，90,866 条记录）

## W12 live2 续跑进行中（2026-11-28 ~14:57 GMT 从断点恢复）

live2 全量运行 2026-11-28 13:40 GMT 启动，14:25 GMT 成本止损 (b) 误触后
停在 **50,319/244,980 次调用（20.5%）**，已花 $4.25（JSONL 计费；
progress 文件 $3.89 为滞后值）。主 agent 定夺（不问 Sam）：止损 (b)
改为混合感知、止损 (a) 改为混合感知外推总额，断点续跑完。**2026-11-28
~14:57 GMT 已恢复运行**（64 workers，pid 32152；看门狗 cron 已重启用）。

- **误触原因**：滚动 1,000 次单价 $0.000372/次 > $0.000358/次。这是
  **任务混合效应，不是价格失控**：运行在约第 43,000 次调用处从协议
  任务（约 $0.00007/次）进入结构化任务（约 $0.00037/次）；止损 (b)
  拿结构化任务的滚动单价去比 live1 的混合平均，必然触发。停跑窗口
  为 1 协议 / 999 结构化，混合期望均价 $0.000337/次，实际仅为期望的
  1.1034 倍。混合感知外推总额 $46.09（在 $44–59 定夺区间内），远低于
  $100。详见 `artifacts/W12/live2_guard_trip.json` 与
  `live2_cost_note.md` §5。
- **死锁**：止损触发瞬间 runner 死锁（根因：`guard_lock` 是不可重入
  `threading.Lock`，`_check_guards` 持锁调 `_trip_guard`，后者调
  `_write_progress` 又重取同一把锁；全部 65 线程 futex 等待、CPU 零
  增长、15 分钟无新记录）。协调员 ~14:40 GMT 杀掉进程（状态安全：
  JSONL 50,319 条、ledger 151,129 行一致；62 次调用已在 ledger 结算
  $0.102056828 但无 JSONL 记录——工作线程卡在 settle 与 append
  之间）。**已修**：`guard_lock` 改 `RLock`，`_write_progress` 全程持锁
  （兼修共享 .tmp 竞争），正反双向验证均无花费通过；续跑时 62 个 key
  重跑，旧结算单列 orphaned、不重复计费（`live2_cost_note.md` §6）。
- **止损修正**：`run_live2.py` 新增 `MixAwareGuard`——(b) 为滚动均价 /
  窗口混合期望均价，超 2 倍才触发；(a) 为混合感知外推总额，超 $100
  才触发；guard 状态从 JSONL 播种（累计花销、按簇均价、末 1,000 次
  窗口）。离线验证 `test_guard_mixaware.py` 6 项全过（真实停跑窗口
  重放比率 1.1034 不触发；合成高价窗口比率 3.00 触发 (b)；合成高价
  总额 $51,683.22 触发 (a)）；`--limit 8` 实跑冒烟 8/8 完成；全量测试
  双解释器各 241 个（240 通过 + 1 跳过）。首轮日志已备份为
  `live2_run.first_run.stdout/stderr`。
- **当前进度**：~14:59 GMT 时 51,200 次调用，已花 $4.57，外推 $46.82，
  比率 1.07，无触发。跑完 244,980 次调用后算 verdict，通过则 W13 →
  W14；任一止损触发或 arm 停则停下报回。W12 保持 READY；W13/W14
  仍等待 W12。

## W12 live2 deepseek 臂已停（2026-11-28 ~16:02 GMT）：账户余额不够；openai 臂继续跑

Sam 2026-11-28 ~16:01 GMT 说 DeepSeek 账户里没那么多钱，问能不能换
WorkBuddy 反代的免费 DeepSeek（去掉 -sg 的裸 id）。主 agent 已指示：
**立刻停 deepseek 臂，openai 臂继续跑，不擅自换模型**。

- **停臂**：~16:02 GMT 杀掉 runner（pid 32152），看门狗 cron
  `relaypatch-live2-watchdog` 再次**禁用**。JSONL 核实：最后 deepseek
  成功调用 16:02:33Z，此后无 deepseek 新记录；openai 继续推进。
  恢复方式：`run_live2.py` 新增 `--providers` 参数（只跑指定供应商；
  `total_by_family` 按本轮实际范围计，止损 (a) 不计入不跑的任务），
  已用 `--limit 0` 干跑（无花费）+ `--limit 8 --providers openai`
  冒烟（8/8 完成）验证；~16:06 GMT 以 `--providers openai` 全量重起
  （pid 41515），~16:10 GMT 时 86,900 次调用，已花 $18.14，外推
  openai-only 总额 $35.45，无触发。
- **余额（实查，key 只读进内存）**：DeepSeek 官方 `GET /user/balance`，
  ~16:08 GMT：`is_available: true`，**total_balance CNY 67.64**
 （全为 topped_up，granted 0.00）。live1+live2 deepseek 计费总额
  $13.956（live1 $0.1346/504 次；live2 $13.8213/41,981 次，均价
  $0.000329/次）。剩余 deepseek 臂 80,500 次调用 × 均价 ≈ **$26.50
  （≈ CNY 190.82，按 7.2）**；余额 CNY 67.64（≈ $9.39）只够 28,534
  次（35%），缺口约 $17.11（≈ CNY 123）。Sam 是对的，余额确实不够。
  （主 agent ~16:01 GMT 另查得 CNY 72.19；其后至停臂前 deepseek 又花
  $0.3529，约 CNY 2.54，余额随运行下降是一致的。）
- **免费反代核实（`artifacts/W12/proxy_check.json`，脚本
  `check_proxy_free_deepseek.py`）**：~16:09 GMT，3130 隧道代理：
  `/health` 200 ok、signed_in（电脑开着）；`/v1/models` 200、81 个模型
  （12:54 GMT 的 34 个已恢复满额）；裸 id `deepseek-v4.1-flash` **不在
  列表里**，但真实调用 **200 OK、2.636 秒**，返回模型正是裸 id、内容
  "OK"，16 输入 / 1 输出 / 17 tokens，**credit 0**，quota percent 0、
  reset 约 21:12 GMT。结论：**免费路线现在可用**，且与 11-07、11-25、
  11-28 01:26 三次实测一致（目录不列 ≠ 后端拒绝）。
- **定夺（等主 agent，执行员不擅自换）**：冻结的 live2 预注册 pin 的是
  官方 API deepseek-flash，中途换模型/换端点会破坏实验，只能走新实验
  版本。三条路：(A) Sam 充值约 CNY 130，deepseek 臂续跑官方 API
  （冻结设计不动，最干净）；(B) 新实验版本、反代免费裸 id 重跑
  deepseek 臂（免费，但需整臂重跑才干净、且电脑须一直开着；与 openai
  臂分属两版本，汇总分析须声明跨版本）；(C) 接受 live2 deepseek 部分
  样本（41,990 条）、只取 openai 臂的完整正式样本结论，deepseek 层
  INCONCLUSIVE。定夺前不得换模型、不得重启 deepseek 臂。

## W11 验收结果

可信验收与有限修复 `relaypatch/relaypatch/verification/`：
`TrustedConfig`（只跑预注册命令，无任何接口接受模型提供的原始
argv）、`StructuredVerifier`（canonical 逐字段比较，缺失报点分路
径）、`PatchVerifier`（隔离 worktree 打补丁 + 跑可信测试命令；补丁
无删除操作、old 块恰好出现一次、不得进 protected 目录 tests；
Python 测试命令经 sitecustomize 封掉 socket，实测联网测试被拦下）、
`RecoveryRunner`（按 03 §10：缺失证据最多 2 次定向补齐 + 最多 1 次
授权完整回退，每次补齐向 W04 根修复预算领票；401/403/超预算/隔离
违规/schema 哈希不符立即阻断；429/超时/5xx 有界重试，尊重
Retry-After、deadline 与预算；副作用未知先核对，核对不上阻断）。
端到端 `artifacts/W11/end_to_end_recovery.json`（真实合流路径 5
场景）：结构化修复 1 次补齐后 COMPLETED 且校验通过（根修复预算用
1 张）；代码补丁 exit 0、network blocked_for_python；401 一次即阻
断、修复零次调用；429 重试一次通过；无进展窗口三次尝试第三次阻
断、恰好一条 block 记录。**全量测试 181 个：180 通过 + 1 跳过**
（149 旧 + 32 个 W11 新测试），plan、demo（模型调用 0）、verify、
独立合同 5/5 全部通过，日志见 `artifacts/W11/`。记录见
`artifacts/W11/verification.md`（含限制：非 Python 命令的网络隔离
需调用方内核级隔离；传输错误场景为边界注入）。

`live_verified` 仍为 true——仅指 W09 两家 portable 适配器的 live
探测，不等于全产品 live 验证、不等于节省或原生通道。
`bootstrap.py` 的 `bundle_manifest` 一步仍为 W01 记录的预期内
FAIL（`MANIFEST.sha256` 是交付冻结快照），其余五步逐条跑过全过。
**不要改写 MANIFEST.sha256**，详见 `artifacts/W01/schema_mapping.md` §6。

## W12 验收结果（离线部分，2026-11-25 ~22:47 GMT）

强基线与完整交接实验 `relaypatch/bench/`：冻结任务 28 个（16 协议
+ 12 结构化，calibration 20 + holdout 8，任务列表 hash
`sha256:08518282b2609…`，预注册 `artifacts/W12/preregistration.json`
在 holdout 跑之前冻结）；六个可跑条件 B0/B1/B2/B3/B5/naive（教学），
B6/B7 报 unsupported、B4 记 not_run；harness 随机化条件顺序、冷/热
分层、配对 bootstrap（10,000 次）。离线运行 504 次（28 任务 × 6
条件 × 3 重复），种子相同可重现：B0 84/84 通过、13,338 字节；
B1 54/84、3,258 字节；B2 54/84、1,252 字节（热运行只重发 166 字节）；
B3 54/84、16,380 字节；B5 84/84、174,078 字节（编译输出带逐项来源
记录，小任务上元数据主导体积——实测事实，不改编译器迎合基准）；
naive 84/84、21,486 字节。B1/B2/B3 在 10 个任务上确定性失败（丢了
币种、时区、审计注、来源等字段）。费用已知 $0、未知项全列出不填零；
CPAO undefined。**全量测试 207 个：206 通过 + 1 跳过**（181 旧 +
26 个 W12 新测试），plan、demo（模型调用 0）、verify、独立合同
5/5 全部通过，日志见 `artifacts/W12/`。记录见
`artifacts/W12/bench.md`（含修 harness 时抓到的三个真实缺陷：
delivery/receipt digest 混用、Decimal 指数未归一、B2 缓存计量多计
括号）。

## 2026-11-26 准备工作（无需 live 预算，已做完）

- **W12 离线结果整理**（`artifacts/W12/offline_check.md`）：VM 重启后
  复核——预注册任务 hash 与离线结果一致；全量测试重跑 207 个
  （206 通过 + 1 跳过，双解释器）；W12 输出齐全。结论不变：
  INCONCLUSIVE。
- **R1 终审材料包草稿**（`artifacts/R1/review_package.md`）：各包状态、
  已证实主张、六项已知缺口、终审问题、派发程序一次备齐。**不得直接
  提交**——终审只能在 W14 完成后派发，现在送审必为 FAIL。
- **Secrets sweep**（`artifacts/R1/secrets_sweep.md`）：CLEAN。AKIA/
  ghp_/github_pat_/xoxb_/私钥头均为 0；树内无长度 35（DeepSeek 真密钥）
  或 164（OpenAI 真密钥）的 `sk-` token；两份明文密钥文件在
  `~/workspace/user/files/`，不在上传集内。上传集 3,304 文件、2.9 MB。
  上传当时须重扫一次。
- **上传清单**（`artifacts/R1/upload_checklist.md`）：仓库拟用名
  `dcz66614/relaypatch`、公开、Apache-2.0、云端浏览器路线、上传集定义、
  执行步骤、live 预算卡点与接续路径。执行条件：W14 DONE +
  FINAL_VERDICT: PASS。

## W12 live 对比已跑完（2026-11-26 20:26:15Z–20:38:08Z）

Sam 授权（2026-11-26 20:11 GMT，本侧聊天）：“没有预算 跑就完了 gpt还是用6luna”——
live 预算不设上限，OpenAI 用 gpt-6-luna；DeepSeek 沿用 deepseek-flash。
冻结设计：28 任务 × 6 条件 × 3 重复 × 2 供应商 = 1008 次调用，种子 20261125，
提示词 v2（`sha256:15f8712106715bcb7baf4c5d583caa36bbc02f60f8bb6876c0158fbfbf40dace`），
只用确定性评分器，无 LLM 裁判，无 judge 调用。

结果（`artifacts/W12/live.md`、`results/live_run.json`、`results/live_runs.jsonl`）：
1008 次调用全部 1 次尝试完成，713 通过 / 295 失败（70.7%）；传输错误 0、重试 0、
未尝试 0、涂改 0、arm 停止 0。定价费用 $0.180724（list-price estimate，ledger 结算列
逐项核对一致；预留总额 $31.378637，结算后持有 $0）；发票栏 unknown。
通过率：B0 78.0%、B1 58.9%、B2 57.7%、B3 72.6%、B5 78.6%、naive 78.6%。
主要比较（配对 bootstrap 10,000 次，任务为单位，Holm 校正）：B5 vs B1 +19.6pp
（95% CI [+7.1, +33.9]，单侧下界 +8.9pp）；B2 vs B1 −1.2pp（下界 −3.0pp，未过 −2pp 界）；
B3 vs B1 +13.7pp（下界 +3.6pp）。费用方向与省钱预期相反：B5 总费用与 CPAO 均高于 B1
（费用比 1.59、CPAO 比 1.19），B5 材料字节为各条件最高（348,156，约 naive 的 8 倍），
无省钱结论。正式样本量按 04 §6 重算：保守（Wilson 上界）6,805 个任务，当前 28 个。
**结论 INCONCLUSIVE（冻结规则）：live 质量与 live 费用都测到了，但不在正式样本上；
本轮 bootstrap 下界过线不作数，标准不放宽，重复不算独立样本。** W12 保持 READY。
Pilot v1（8 次，$0.004346，提示词 v1）已丢弃，不计入正式 totals。
live 后全量验证（`artifacts/W12/verify_live.md`）：全量测试双解释器各 229 个
（228 通过 + 1 跳过），plan、demo（模型调用 0）、verify、独立合同 5/5 全过；
bundle_manifest 仍为预期 FAIL——纠正旧记录：不匹配是 10 个文件（此前记为 3 个），
全部在 live 授权前最后修改，live 臂未新增不匹配；MANIFEST.sha256 绝不重写。

## W12 live2 正式样本已扩充并冻结（2026-11-28 ~13:05–14:xx GMT），live 运行被成本预估拦下

Sam 授权（2026-11-28 13:01 GMT，RelayPatch 侧聊天）：“继续跑测试 没问题了就提交”；
2026-11-26 “没有预算 跑就完了”仍有效。本段只做样本扩充与冻结，不跑 live。

- **任务列表**：`artifacts/W12/live2_tasks.json`，6,805 个任务（协议 3,889：16 冻结 + 3,873 新；
  结构化 2,916：12 冻结 + 2,904 新；holdout 1,944 / calibration 4,861；原 28 个 split 不动），
  hash `sha256:221045bf9907f000e6085fa3a038b925a067864ece457eaa71b02dd3262549a8`。
  生成器 `artifacts/W12/generate_live2_tasks.py`（种子 20261128，固定；重跑得同一列表，
  两次运行文件 sha256 相同）。多余材料混合：协议新任务 12.50%、结构化新任务 66.67%、
  全体 35.71%（与原 28 个的 35.7% 一致）；去重 digest 全集唯一（生成期重抽 11 次，全是
  empty_table 小取值空间碰撞，最终列表剔除 0 个）。
- **评分器**：`relaypatch/bench/compare.py` 的 `score_structured` 由 task_id 硬编码改为
  template 分发（冻结 28 个经 `_FROZEN_TEMPLATE` 映射，分支体逐字未动）；推广前后原 28 个
  逐项比对（B0/B1 材料各 28 项）全部相同。`tasks.py` 未改，冻结 hash 仍为
  `sha256:08518282b2609…`；`live.py` 的 SYSTEM_PROMPT 未改。
- **离线校验**（`artifacts/W12/live2_tasks_validation.md`、`live2_validation.json`）：
  40,830 次 `run_baseline`（6,805 任务 × 6 条件）：B0 / naive / B5 各 6,805/6,805 全过；
  B1/B2/B3 各失败恰好 2,430 个（35.71%），失败集与多余材料任务集逐项相等。
  全量测试双解释器各 **241 个（240 通过 + 1 跳过）**，plan、demo（模型调用 0）、verify、
  独立合同 5/5 全过，日志见 `artifacts/W12/verify_live2/`。
- **冻结**：`artifacts/W12/live2_preregistration.json`（实验 ID RP-W12-20261128-live2；
  模型 gpt-6-luna + deepseek-flash；prompt v2 hash `sha256:15f87121…`；种子 20261128；
  每任务 3 次重复；244,980 次调用；非劣 2pp；alpha 0.05；功效 0.80）。
- **成本定夺与运行（已发生）**：主 agent 2026-11-28 定夺——$172.68 是按
  800 输出 token/次算的最坏上限，期望成本按 live1 实测外推约 $44（区间
  $44–59）；$100 估计止损线改为实际支出监控（(a) 线性外推总额 > $100；
  (b) 滚动 1,000 次单价 > $0.000358/次）。定夺见
  `artifacts/W12/live2_cost_note.md`。live2 运行 2026-11-28 13:40 GMT
  启动，14:25 GMT 止损 (b) 触发后停下（见上节），50,319/244,980 次调用。
- **遗留注意**：`bench.compare.run_comparison` 内部用 `digest(tasks)` 求任务列表 hash，
  在 6,805 个任务上会触发 canonical() 的 1MB/4,096 项上限；live2 正式运行时不要直接对全量
  任务调它，须先改用 `list_sha256` 口径或只对离线抽样调它（`job_list` 与 `run_baseline`
  不受此限，逐任务处理）。

## 立即执行：W12 正式样本缺口（6,805 个任务）

**结论 INCONCLUSIVE（04 §6、§9）：正式样本未达到（28 任务，保守重算约 6,805）。**
是否继续扩大样本、按什么预算与任务来源扩，是 Sam 的决策——W09 的 $1 探测预算与本次
Sam 的“无预算上限”授权覆盖的是已跑的 1008 次调用，不自动延伸为正式样本的授权。
在 Sam 决定前：W12 保持 READY；W13（本地报告）依赖 W12 未满足，保持等待；
不要在 W12 未 DONE 时启动 W13。R1 终审材料仍为草稿（`artifacts/R1/review_package.md`），
终审只能在 W14 完成后派发，现在送审必为 FAIL。

## 资源边界

默认 live API 金额为 0、GPU 小时为 0、不外发；已有明确授权继续沿用并记录出处。发现 key 不等于获得消费权限。缺资源时完成各包的 preparatory_actions 并记录阻塞，禁止拿 mock 作为真实验收。没有剩余授权可达工作后结束本轮，不无限轮询。

**GitHub 上传：Sam 2026-11-25 ~00:57 主聊天“公开 都公开”——RelayPatch 通过后传公开库（PASS-gated，FAIL 绝不传），取代此前“传私有库”的说法；2026-11-25 ~01:02 主聊天“你的虚拟机登录过 GitHub，走你虚拟机就行”——上传走云端浏览器（VM GitHub 会话 01:01 已在 RelayLint 那边验证在传文件），不用等他回电脑用 Chrome。上传前扫一遍待传文件，不得带密钥（两份明文密钥文件在 `~/workspace/user/files/`，不在本仓库内；仓库内也不得有 token/key/secret 类文件）。**

## 原始证据入口

- `artifacts/W10/compiler.md`
- `artifacts/W10/coverage_cases.json`
- `artifacts/W09/live_probe.md`
- `artifacts/W09/live_request_evidence.json`
- `artifacts/W09/live_request_evidence_openai_6luna.json`
- `artifacts/W08/capability_matrix.json`
- `artifacts/W08/capability_probe_prep.md`
- `artifacts/W07/offline_package.md`
- `artifacts/W07/install_matrix.json`
- `artifacts/W06/usage_mapping_contract.json`
- `artifacts/W06/usage_ledger.md`
- `artifacts/W05/session_delivery.md`
- `artifacts/W05/lifecycle_matrix.json`
- `artifacts/W04/control_lineage.md`
- `artifacts/W04/lineage_budget_trace.json`
- `artifacts/W03/delta_contract.md`
- `artifacts/W03/cas_results.json`
- `artifacts/W01/schema_mapping.md`
- `artifacts/W00/baseline_gap.md`
- `artifacts/bootstrap/20261122T112800Z-aa255269/manifest.json`
- `reviews/code_review.md`
- `reviews/technical_review.md`
- `reviews/evidence/code_snapshot_after_fix.json`

本文件应在每个工作包结束或上下文交接时更新，保留一条具体可执行的下一步。
