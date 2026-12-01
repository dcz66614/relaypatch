# RelayPatch R14 — 同一新对话发送稿（只存磁盘，不上传 Drive）

- 工作员：Worker E2（同步 + R14 发送稿），2026-11-30。
- 这是同一新 ChatGPT 对话的第 4 轮（共 5 轮；R11 用第 1 轮，R12 用第 2 轮，R13 用第 3 轮）。对话：https://chatgpt.com/g/g-p-6ade5013e8ec8191b55dca46c27772e1-agent-project-automatic/c/6b0c8314-98dc-83ed-846e-89dd9392708e
- 模型：GPT-6.2；档位当场核对 "6 Extra High"（由主聊定夺，发送前在模型菜单上看文字确认）。
- 每条消息末尾加：请使用谷歌云盘以及任何需要的插件，如果有了的话就算了。
- 发送方式：一次粘贴，正文只写要点与 Drive 链接、附件为主；主聊须在云端浏览器逐个点开核对以下 30 条 Drive 链接（含归档目录链接 1 条）。
- 只有 FINAL_VERDICT: PASS 才上传 GitHub 公开库。FAIL 则不上传，按裁决返工。这是同一新对话第 4 轮（共 5 轮）。
- 终审发送走新建的 factory-reviews profile（p294313e2e0e7），不再用默认 profile。

## 给 GPT 的消息正文（一次粘贴，含 Drive 链接）

RelayPatch R14 终审提交（同一新对话第 4 轮，共 5 轮；R13 在第 3 轮 FAIL）。

R13 裁决 FINAL_VERDICT: FAIL（2026-11-30 16:57 GMT 发送，同一新对话第 3/5 轮，GPT 工作 11 分 52 秒，约 17:09 GMT 回复完成；裁决原文见链接 8）。接受的：R13-02 namespace symlink 错误处理、R13-06 wheel 与发行验收；部分接受：R13-01 无 namespace 时返回未知、R13-03 strict UID/GID 扫描；R13-04、R13-05 覆盖不完整；IPC 与残留扫描沿用 CLOSED；R13 wheel 为 provisional release candidate；正式 live3 结论仍 INCONCLUSIVE；P0 0。阻断仍是 P1-R8-02，两处 fail-open 由 GPT 用最终 wheel（`0cd64558…`，168,941 B）实际复现：(1) 严格扫描修好了，但实际分配仍用 best-effort 扫描，单 PID status 注入 EACCES 后真实 `_acquire_one_id()` 仍取得 (60000, 'forced-test-candidate')，`IDENTITY_REUSED_WHILE_LIVE_UID_HOLDER_EXISTS=True`；(2) R13-01 漏了 caller-alive 分支，R11 旧格式租约（有 `sandbox_pid`、无 namespace）仍被当作从未绑定，复现中 `lease_stale=True`。R13 发送时 30 条链接 29/30 打开，链接 16 package-check.json 的直接链接两次 Page Not Found，本轮已修正，见链接 16 的注记。R14 返工只修分配路径 fail-open（R14-01 到 R14-08），不重做已通过模块（R13-02、R13-06、IPC、残留扫描不重做；不加 TTL、不加轮询代替逻辑修复），全部离线完成、零模型调用：

1. R14-01 旧格式租约有 `sandbox_pid` 即视为已绑定：`_lease_is_stale()` 把原来的 `bound` 拆成 `has_namespaces` 与 `has_sandbox_pid` 两项。树未知、caller 存活时，有 `sandbox_pid` 的租约返 LIVE；只有真正从未绑定（无 `sandbox_pid`、无 pidns、无 netns）的租约，才可在过期加宽限后进入 stale 判定。`_lease_is_stale` 的 docstring 已重写，写明 never-bound 的定义。证据：链接 2 R14-01 一节；修复前后笔录：链接 3、4。

2. R14-02 caller-alive 分支须确认遗留树与实际 holder：无 namespace 的树永远无法被证明死亡（`_sandbox_tree_alive()` 对这种租约返 `None`，永不返 `False`），回收条件（树可证死加严格扫描确认无活 holder）在此分支下永远无法满足，所以租约在 caller 存活时返 LIVE。修前：R11 租约、caller 存活、bootstrap 已死、已过期、UID 60000 holder 存活，判 STALE；修后：同一组合判 LIVE。证据：链接 2 R14-01 与 R14-02 一节；修复前后笔录：链接 3、4。

3. R14-03 分配入口扫描改 strict 语义：`_live_ids_in_proc()` 现在委托给 `_live_ids_in_proc_strict()`，只剩一套扫描、一个合同。`/proc` 列不出、或任一 `/proc/PID/status` 读不到（EACCES、EPERM、EIO、格式错误），整扫返 `None`；唯一例外仍是可证明已消失的条目（ENOENT 且当下不存在）。`_uid_in_use` / `_gid_in_use` 返 `bool | None`（`None` 为未知），`_id_usable` 把 `None` 当作不可用。产品内调用方已逐个核对：`_live_ids_in_proc` 只被 `_uid_in_use` 与 `_gid_in_use` 调用，二者都把 `None` 往上传；`_uid_in_use` 与 `_gid_in_use` 在产品代码里只被 `_id_usable` 调用；`_id_usable` 在 `_select_one_id` 与 `_acquire_one_id` 的两个分支里都被当作 fail-closed 门；测试 helper `_wait_until_identity_free` 也改成把 `None` 当作 blocked。证据：链接 2 R14-03 一节。

4. R14-04 单 PID status EACCES/EPERM/EIO 时真实 `_acquire_one_id()` 不得取得该身份：扫描未知时全部候选均不可用，acquire 抛 `RelayError`。`_acquire_one_id()` 本身未重构，它在租约锁下对每个候选重查 `_id_usable`，而 `_id_usable` 在扫描未知时对每个候选都返 False。回归测试直接调真实 `_acquire_one_id()` 并断言 `RelayError`，不只断言 `_uid_in_use` 或 `_lease_is_stale`。证据：链接 2 R14-04 一节、R14-07 一节。

5. R14-05 `/proc` 整体无法列出时拒绝分配：`os.listdir("/proc")` 失败，整扫为 `None`，`_uid_in_use` 与 `_gid_in_use` 为 `None`，`_id_usable` 对每个候选返 False，`_acquire_one_id()` 抛 `RelayError`。租约侧本已返 LIVE，新加的 holder 检查在扫描未知时同样返 LIVE，`/proc` 不可列在两侧都不被读作无人持有。证据：链接 2 R14-05 一节。

6. R14-06 全部 stale 回收路径须严格 holder 检查：审计了每条能释放或交出身份的路径，两处原来没有严格 holder 检查的 stale 判定各补了一处 `_lease_identity_holder_dead()`：树可证死加 caller 已死一处，真正从未绑定且已过期一处。其余路径不变。改后，每条返 STALE 的路径之前都有严格扫描确认无活进程持有该租约的身份，或扫描未知而返 LIVE。证据：链接 2 R14-06 一节（含全路径审计表）。

7. R14-07 六项端到端回归均走真实 `_acquire_one_id()`：13 项新测试（前缀均为 `test_r14_*`，全在 `ExecutionSafetyTests` 内），覆盖 GPT 要求的 6 项回归（R11 租约 caller 存活加过期加活 holder 不可回收、caller 死亡同场景不可回收、新身份无租约但 UID 60000 holder 的 status 读不到时不可分配、GID 60000 同样、`/proc` 列表读失败时拒绝分配），EACCES、EPERM、EIO 各覆盖 UID 与 GID 两侧。修前 11 FAIL / 2 pass（2 个 pin：caller 死亡一例在 R13 已成立、真正从未绑定过期仍可回收是必须保留的行为），修后 13/13 OK（3.9 秒）。变异测试：变异 A（只还原 sandbox_pid 门）1 失败、变异 B（分配扫描改回 best-effort）7 失败、变异 C（只还原从未绑定 holder 检查）1 失败、变异 D（只还原树死 holder 检查）1 失败，每处修复至少有一项测试只靠它通过。R12 的 `test_r12_expired_lease_not_reused_when_proc_scan_fails` 改成断言 `RelayError`，这是 R14-05 的合同要求（盲 `/proc` 时不得交出任何身份），不是削弱断言：它守护的安全性质（受害者身份永不重用）以更强的形式保留下来，其余设置、孤儿断言与清理均未动；该测试在 R13 产品上失败、在 R14 上通过。两处 GPT 复现均反转：复现 1 修后 `lease_stale=False`、acquire 抛 `RelayError: isolation_violation`、`IDENTITY_REUSED=False`；复现 2 修后 `lease_stale=False`。证据：链接 2 R14-07 一节、两处复现前后对照；修复前后笔录：链接 3、4。

8. R14-08 文档同步：`release_decision.md` 顶部加 `## R14 补记`（51,238 B，SHA256 `0bcefb44…`，链接 17）；`review_package.md` 补 R13 FAIL 记注并新增 R14 一节，最终 SHA256 `2c884a5c…`（212,816 B，链接 18；总清单 §15 与 NEXT_ACTION.md R14 一节所引的 `f1b0d8d2…`（212,792 B）是标题修正前快照，见底表 verification 小节）；新 manifest（链接 7，`217c2e11…`，6,244 B）freeze 表中 `review_package.md` 一项已是最终值 `2c884a5c…`；总清单 §15（链接 19）；`tasks/progress.json` 改为 `R13_FAIL_R14_PENDING` / `R14`（链接 20）。

全量套件 Ran 385 tests in 207.561s，OK (skipped=2)（Worker A；385 = R13 的 372 加新增 13，10 项 R13 测试全部通过）；Worker D 独立重跑核对一致：全量 Ran 385 in 205.730s，OK (skipped=2)；standalone `ExecutionSafetyTests` Ran 106 tests in 208.057s，OK (skipped=1)（Worker D；106 = 58 加 25 个 R12 加 10 个 R13 加 13 个 R14，Worker A 摘要写的 "102 ok" 是笔误，D 用 loader 计数与 `def test_*` 正则计数双重核实 106 为准，无测试缺失）。验证器 20/20 通过。R13-02、R13-06、IPC、残留扫描已有的通过区域全部保留。

新发行候选 wheel（170,146 B，SHA256 `6aa1d0128cb99dca179f350385bf1c6f7accbc1eac85212047ea9d093e0ebb72`，41 条目）：干净环境验收 12/12 离线步骤通过，第 13 步免除（未跑）；核心负例 10/10；secrets 重扫 0 真命中；验证器 20/20；打包文件与磁盘逐字节一致（`verifiers.py` `e5bb00f4…`（220,097 B）、`report.py` `9463bdd5…`、`report.html` `1fd5393f…`，INCONCLUSIVE，无 `verdict PASS`）；适配器 5/5 与 R13 wheel 一致（P1-R5-02 免除链再核，R14 适配器亦与 W14 探针通过版逐字节一致）；R14 vs R13 全 wheel 仅 2 条目不同（`verifiers.py` + `RECORD`）。验收报告：链接 5；候选 wheel：链接 6；新 manifest：链接 7。验收 run 1 为 11/12，原因是验收脚本自身的改编 bug（`ROOT` 取值错），已如实记在验收 §0 并修复后整轮重跑为 run 2，12/12 的结论只立在 run 2 上；run 1 构建的 wheel（`f95c708a…`）已被 run 2 覆盖，从未成为候选。R13 wheel（`0cd64558…`）现标注 SUPERSEDED；W14 两份 `a0c54013…` 未动。正式 live3 结论仍为 INCONCLUSIVE。

两处如实说明，请勿按新旧混淆：(1) （Worker E3 补记，2026-11-30）v2 稿写成时，Drive 上 `verifiers.py` 与 `test_recovery.py` 仍为 R13 版（`36d19af7…` / `94b6d9b7…`），因 E2 上传清单遗漏、未含二者；E3 已将二者的 R14 版原位更新到 Drive（同一文件 ID），Drive MD5 与大小现与磁盘一致（`e5bb00f4…`，220,097 B；`8869fab0…`，378,794 B），全量核对现为 251 MATCH + 0 MISMATCH + 1 自指行。二者的 R14 版也在新 wheel 内，与磁盘逐字节一致（验收 §3.3），修复证据（链接 2）与验收（链接 5）引的都是 R14 版 SHA。本稿链接表仍不另列它俩的 Drive 链接（30 条表已定稿；两文件可经链接 1 的归档目录与链接 21 的核对表到达）。(2) R14 的 `install_matrix.json` 未上传 Drive（内容与 R13 版不同），故不列链接；`negative_cases.json`、`config_check.json`、`savings_sweep.json` 三文件内容与 R13 版逐字节一致，链接 13 到 15 列的是 R13 的 Drive 副本并注明这一点。

如实说明的局限（未淡化）：(1) R14-05 的可用性代价：`/proc` 一盲就整个拒绝分配、抛 `RelayError`，不再交出另一个身份；任一 status 读不到也会堵住全部候选，因为扫描无法说明读不到的进程持有的身份。(2) R14-02 的可用性代价：已绑定租约在 caller 存活时永不 stale，哪怕已过期且无活 holder；回收要等 caller 死掉；实际中 caller 在 finally 里释放租约，被杀掉的 caller 即为已死，走 caller 死亡路径。(3) 严格扫描仍留一个可证明已消失的例外（ENOENT 且当下不存在），沿用 R12/R13；列表与读取之间退出的进程不持有任何身份。(4) `_uid_in_use` 与 `_gid_in_use` 返 `None` 是新合同，产品内调用方已逐个核对，未来的调用方须把 `None` 当作可能在用、永不当作空闲。(5) R14-06 的 holder 检查给两条 stale 路径各加一次严格 `/proc` 扫描，量级与 `_lease_is_stale` 已有的扫描相同。(6) wheel 构建不保证字节一致：同树重建不保证逐字节一致（R13 的教训，沿用）；候选以验收脚本实际构建并安装的 `6aa1d012…` 为准，不以重建比对定义；本轮 run 1 与 run 2 同树同大小、哈希不同。(7) R13-02 netns 跳过的依据比 pidns 弱一档（沿用）。(8) live3 仍 INCONCLUSIVE：成本完整性为 PASS 的必要条件，未满足（410 次未知费用运行）；本轮验收不改变它。(9) W11 整体仍 NOT CLOSED：P1-R8-02 八项返工已做（待本轮裁定），但 W11 全部执行安全性质仍待本轮裁定。(10) Python 3.11 与 Windows 仍未测：验收只在 Linux x86_64 + Python 3.12.3 上跑。(11) 单次绿跑不证明 R12 flake 模式已消除：本轮 D 的两次绿跑（全量 + standalone 各一次）与 flake 不存在一致，不是证明。(12) kill-asap 15 s bound 仍是判断值；OOM 机制仍未证实（R12 遗留，未动）。(13) 12/12 离线验收 + 第 13 步免除（未跑）：R14 未跑任何 live probe；第 13 步的覆盖来自适配器逐字节一致性免除（R6-03，R14 再核 5/5 一致），不是一次新的 live 运行。若终审要求新 wheel 本身的一次 fresh live run，仍需授权与密钥，属主聊 / Sam 定夺。

送审问题：
1. P1-R8-02 是否关闭（分配路径 fail-open 两项 R14-01 到 R14-07：旧格式租约有 `sandbox_pid` 即视为已绑定、caller-alive 分支须确认遗留树与实际 holder、分配入口扫描改 strict 语义、单 PID status 失败时真实 acquire 不得取得该身份、`/proc` 不可列出时拒绝分配、全部 stale 回收路径须严格 holder 检查、六项端到端回归均走真实 `_acquire_one_id()`；R14-08 文档同步；13 项新测试修复前后笔录如上；剩余局限如上，是否足以关闭该阻断）？
2. 新 wheel（`6aa1d012…`，170,146 B）是否可作发行候选（12/12 离线 + 第 13 步免除）？

请裁决：FINAL_VERDICT: PASS 或 FAIL，并逐项回答上述两个问题。这是同一新对话第 4 轮（共 5 轮）；只有 FINAL_VERDICT: PASS 才上传 GitHub 公开库。

请使用谷歌云盘以及任何需要的插件，如果有了的话就算了。

## Drive 链接（30 条，发送前主聊在云端浏览器逐个点开核对）

> 链接为 Drive 连接器返回的 `webViewLink` 原值。全量核对：Drive 目录 252 个文件，252 行 = 251 MATCH + 0 MISMATCH + 1 自指行（`r14_final_compare.json` 自身，其 SHA 无法写入本文，见底表 verification.self），见链接 21。表内 SHA256 前 12 位已与磁盘逐项核对一致，全部为定稿版 SHA（本表在所有文件定稿后写成，写完再逐项复核；无快照版 SHA、无脚注补救）。

| # | 文件 | Drive 链接 | 磁盘 SHA256（前 12 位） |
|---|---|---|---|
| 1 | 归档目录 RelayPatch-R1-R2-evidence | https://drive.google.com/drive/folders/1O3wiWVKj9RhyGD19lyElv6quroHVuL0j | `无` |
| 2 | p1_r8_02_allocation_failclosed_fix.md（P1-R8-02 分配路径 fail-closed 修复证据） | https://docs.google.com/document/d/1FNCRHsnywgvThOvNqC440Gy4lfEhv-z0/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `a55f7d668a06…` |
| 3 | r14_prefix_transcript.txt（R14 13 项新测试修前笔录） | https://drive.google.com/file/d/179Gl_my5RKNC7NDZCc-Vl3yMu1Q2NUK0/view?usp=drivesdk | `3c68f9a8f775…` |
| 4 | r14_postfix_transcript.txt（R14 13 项新测试修后笔录） | https://drive.google.com/file/d/145zK2G0LDQ7NB77pnLk2xIe5a2qkIp-i/view?usp=drivesdk | `1c30091a7ce8…` |
| 5 | release_acceptance.md（R14 验收） | https://docs.google.com/document/d/1gKO2UvFhh5Ke9UmgtfM7YF7YwRYtGqn3/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `71dc179ac6a7…` |
| 6 | R14 wheel（170,146 B） | https://drive.google.com/file/d/1s7CnVNROi3z3UcEDhgjFs3sbyisf_Lk7/view?usp=drivesdk | `6aa1d0128cb9…` |
| 7 | R14 manifest.json | https://drive.google.com/file/d/1NbhGFYHS8g1gU7sBLtaeaWKsH1_uHlnW/view?usp=drivesdk | `217c2e11f537…` |
| 8 | gpt_r13_verdict.md（R13 裁决原文，FINAL_VERDICT: FAIL） | https://docs.google.com/document/d/1oso-WsFtegsNydC_p178dtSwFiF4mUdB/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `7ae437a64078…` |
| 9 | R13 p1_r8_02_lease_judgment_fix.md（R13-01 到 R13-06 修复证据，对照用） | https://docs.google.com/document/d/1nJMhtFdgE91W8lmTuRWTPQ6SL0Ov7Gz2/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `8ed71609c3ae…` |
| 10 | R13 release_acceptance.md（R13 验收，对照用） | https://docs.google.com/document/d/1CbRu8FPDmkEl9qnyK5An8VzdEehFFwjw/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `125911d9e9e9…` |
| 11 | R13 wheel（SUPERSEDED，对照用） | https://drive.google.com/file/d/17b-SUeOzjMHz6OL5eyhLlbDll75QPaY6/view?usp=drivesdk | `0cd6455883cc…` |
| 12 | R13 manifest.json（对照用） | https://drive.google.com/file/d/1my256qGKo1c-GR4e3VkjecI1U4wxBhK5/view?usp=drivesdk | `0dcf5e5a0fca…` |
| 13 | R14 negative_cases.json（内容与 R13 版逐字节一致，SHA 已核对；所列为 R13 的 Drive 副本） | https://drive.google.com/file/d/1uC0_OQbYKOPeYQnJPZSL1NRxzgGk5wT6/view?usp=drivesdk | `e16172717a9e…` |
| 14 | R14 config_check.json（内容与 R13 版逐字节一致，SHA 已核对；所列为 R13 的 Drive 副本） | https://drive.google.com/file/d/1hypr0-M1WUWWZ2yt05KWDmctjootpmNB/view?usp=drivesdk | `3ed9fe4cc1e3…` |
| 15 | R14 savings_sweep.json（内容与 R13 版逐字节一致，SHA 已核对；所列为 R13 的 Drive 副本） | https://drive.google.com/file/d/1DJJr-AECw3k4NwrmKH30KeraFKzpcQ-u/view?usp=drivesdk | `5a000668d8b2…` |
| 16 | package-check.json（链接已核实修正，见注记） | https://drive.google.com/file/d/1ajFpHUfj87E1RfeKrpx0mYODpY5P_Z_S/view?usp=drivesdk | `ac018a55e045…` |
| 17 | release_decision.md（R14 补记已加） | https://docs.google.com/document/d/1vkvmRPpJon7zhD3danjIfQMje54dmdN0/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `0bcefb44d14f…` |
| 18 | review_package.md（R14 一节已加，最终值） | https://docs.google.com/document/d/1NSXkUo4DWJjwS20kFKCQBkF6CPOk4i2C/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `2c884a5c59dc…` |
| 19 | r5_evidence_index.md（总清单，§15 为 R14 一节） | https://docs.google.com/document/d/1aEg9-jI1Vtel5-SZ_pDKcKtkPGmcqWq7/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `a6d7310c9ab6…` |
| 20 | progress.json | https://drive.google.com/file/d/1CjK5tU6r1RxrHoh7obkVkjbgMvpJtV5w/view?usp=drivesdk | `7f38cd6a679c…` |
| 21 | R14 drive_sha_check.md（全量核对表，252 行 = 251 MATCH + 0 MISMATCH + 1 自指行） | https://docs.google.com/document/d/1aew-djJnNE9kkGArUrG5GJhTTQNgzb7l/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `511c9bc62f60…` |
| 22 | r13_d_full_suite.txt（D 重建后全量笔录，对照用） | https://drive.google.com/file/d/1R9cgEWAIwBkd8T-GL-VlAN6iH_LDQb6_/view?usp=drivesdk | `9ed81f08d6fb…` |
| 23 | r13_d_standalone.txt（D 重建后 standalone 笔录，对照用） | https://drive.google.com/file/d/1Az0WiWV2UPvrcZSSnjvxKEGQxvJ2mBKl/view?usp=drivesdk | `5034f913c07f…` |
| 24 | live_probe_exemption.md（R6，P1-R5-02 免除证据，R14 仍沿用） | https://docs.google.com/document/d/1SS-0xXIo0yadUzODjtkP5MPK5wrFu5s7/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `5a7f0dd2f701…` |
| 25 | validate_report.py（验证器，20/20） | https://drive.google.com/file/d/1TjXLczxQw15AGWDffNZkoNTIQ30cdxWL/view?usp=drivesdk | `3dd5bd6e780d…` |
| 26 | report_validation.json | https://drive.google.com/file/d/1Jdw9z5DuX_XdFH-j8o4JvTN7MmUmMnre/view?usp=drivesdk | `3e61b3cc2d01…` |
| 27 | gpt_r12_verdict.md（R12 裁决原文，FINAL_VERDICT: FAIL） | https://docs.google.com/document/d/1FCaVattqcDYVTayD56dzAniqEW5WDg1B/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `e564f49b44c2…` |
| 28 | R12 wheel（SUPERSEDED，对照用） | https://drive.google.com/file/d/1XTP-1gMjlcH3uZfx-WkNj_d0uZph-Vfd/view?usp=drivesdk | `e582eb23ffaf…` |
| 29 | R12 release_acceptance.md（D2 重建后验收，对照用） | https://docs.google.com/document/d/1H4Mr36SdTb-VmcOSwuB5VQRFasl19-f7/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `7f8372b12369…` |
| 30 | R12 p1_r8_02_lease_failclosed_fix.md（R12-01 到 R12-04 修复证据，对照用） | https://docs.google.com/document/d/1KpbOWNdWgGDT0luFVDXN_2kM16m1aIl3/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `e4c197b7dcf1…` |

> 链接 16 修正注记（Worker E2，2026-11-30）：R13 发送时链接 16 用的文件 ID 是 `1AJFpHUfj87E1RfeKrpx0mYODpY5P_Z_S`（大写 AJ），两次打开均 Page Not Found。本轮从归档文件夹的实际文件列表里取到 package-check.json 的正确文件 ID `1ajFpHUfj87E1RfeKrpx0mYODpY5P_Z_S`（小写 aj），更新后重新下载核对：内容 `status` 为 PASS、wheel 为 R14 的 `6aa1d012…`（170,146 B），Drive MD5 `1f463875581454a089d4acc81369c738` 与磁盘一致；链接 16 已按正确 ID 写入上表。

> Dated 注记（Worker E2，2026-11-30）：本表不含 `tasks/NEXT_ACTION.md` 与 `artifacts/R14/r14_final_compare.json`。二者与本发送稿互为引用、无法同批定稿，NEXT_ACTION.md 的 R14 同步节须引用本发送稿的 SHA（见 `tasks/NEXT_ACTION.md` R14 同步节），而底表自身的最终 SHA 无法写入其自身行内（见底表 verification.self）；故不在表内列出，不留快照版 SHA、不留脚注补救。二者的最终 SHA 见总清单 §15（链接 19）与底表 verification 小节；底表可经链接 21（核对表）所附 Drive ID 到达。NEXT_ACTION.md 的最终 SHA 亦见底表 verification 小节的 post_recheck_updates 记录。

## 发送前检查清单（主聊）

- [ ] 同一新 ChatGPT 对话，第 4 轮（共 5 轮；R11 用第 1 轮，R12 用第 2 轮，R13 用第 3 轮，不得另开对话）；模型 GPT-6.2；档位当场核对 "6 Extra High"（看菜单文字确认）。
- [ ] 终审发送走新建的 factory-reviews profile（p294313e2e0e7），不再用默认 profile（默认 profile 里 ChatGPT 会话今晚掉了两次，疑似与赏金线 GPT 任务并发顶掉有关）。
- [ ] 云端浏览器（browser: "cloud"），不要用 Sam 的 Chrome 扩展浏览器。
- [ ] 上表 30 条链接逐个点开核对（尤其 2 修复证据、3、4 两份笔录、5 验收、6 新 wheel、16 修正后的 package-check.json、21 全量核对表）。
- [ ] 消息一次粘贴；每条消息末尾加“请使用谷歌云盘以及任何需要的插件，如果有了的话就算了。”。
- [ ] 只有消息真正发出、GPT 回复取回后才算送达；任务被接受不算已发。
- [ ] 只有 FINAL_VERDICT: PASS 才上传 GitHub 公开库；FAIL 则不上传。这是同一新对话第 4 轮。

## Humanizer 自查（Worker E2，humanizer v4.0.0，2026-11-30；Worker E3 复核，2026-11-30）

- 已读 `~/workspace/custom-skills/humanizer/SKILL.md` 全文再改稿。
- 自查结果：正文无 em dash、无 en dash（标题沿用 R13 的写法，保留一个 em dash；链接表第 1 行的占位符已改为“无”）、无 not X but Y 式对比、无 "rather than"、无三联排比、无一句话收尾段、无 staged 开场、无加粗（全文加粗计数为 0，已核对）、无 "crucial"、"pivotal"、"robust"、"key"、"showcase"、"delve" 类 AI 高频词、无 "Additionally"、无聊天残留。数字、SHA、文件名、测试名、轮次、模型、档位均与磁盘/Drive 实测一致，未改动任何事实。
- （Worker E3 复核，2026-11-30T18:29:14Z）本轮三处改动（链接表前言计数、链接 21 的 SHA 与计数、如实说明第 (1) 条改写为 dated 补记）全文重过 humanizer v4.0.0 自查：GPT 消息正文仍无 em dash、无 en dash、无加粗（全文加粗计数为 0），无 not X but Y 式对比、无 "rather than"、无三联排比、无一句话收尾段、无 staged 开场、无 "crucial"、"pivotal"、"robust"、"key"、"showcase"、"delve" 类 AI 高频词、无 "Additionally"、无聊天残留；文件标题沿用 R13 的写法，保留一个 em dash（在消息正文之外）。数字、SHA 与计数均与磁盘/Drive 实测一致，未改动任何事实。
