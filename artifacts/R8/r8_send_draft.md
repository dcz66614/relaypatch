# RelayPatch R8 — 同一新对话发送稿（只存磁盘，不上传 Drive）

- 工作员：Worker E（同步 + R8 发送稿），2026-11-29。
- **这是同一新 ChatGPT 对话（https://chatgpt.com/c/6b0bf2c2-0e60-83eb-a937-63bb3541400c）的第 3 轮（共 5 轮，R6 已用第 1 轮、R7 已用第 2 轮）。**
- 模型：**GPT-6.2**；档位当场核对 **"6 Extra High"**（由主聊定夺，发送前在模型菜单上看文字确认）。
- 每条消息末尾加：**请使用谷歌云盘以及任何需要的插件，如果有了的话就算了。**
- 发送方式：**一次粘贴**，正文只写要点与 Drive 链接、附件为主；主聊须在云端浏览器逐个点开核对以下 **23 条 Drive 链接**（含归档目录链接 1 条）。
- **只有 FINAL_VERDICT: PASS 才上传 GitHub 公开库。**FAIL 则不上传，按裁决返工。

## 给 GPT 的消息正文（一次粘贴，含 Drive 链接）

RelayPatch R8 终审提交（同一新对话第 3 轮，共 5 轮；R7 在第 2 轮 FAIL）。

R7 裁决 FINAL_VERDICT: FAIL（2026-11-29 11:31 GMT 发送，第 2 轮，GPT 工作 17 分 5 秒；裁决原文见链接 21）。赢的三项：P1-R6-01 CLOSED（路径 (a) PID namespace）、P2-R6-02 ACCEPTED（措辞同步 + 检查 20）、R7 wheel 为 provisional release candidate；正式 live3 结论仍 INCONCLUSIVE。一个新阻断：P1-R7-01 全局 root UID 映射下 RLIMIT_NPROC 无法阻止 fork bomb。R8 返工针对这个新阻断与 GPT R7 建议的两项文档清理，全部离线完成、零模型调用：

1. **P1-R7-01（全局 root UID 映射下 NPROC 失效）已以降权 + 沙箱内 NPROC 关闭**：R7 机制在 `preexec`（进入用户命名空间之前）设 RLIMIT_NPROC，内核按调用方 uid 在宿主范围计数，对真实 uid 0 根本不实施；本机 R7 测试通过是宿主假象（本 VM 的 "root" 是 kuid 131072，内核对其实施 NPROC）。修复：不可信命令降权为内 uid 1000（映射到调用方 uid + 1），bootstrap 写两行 uid/gid map，launcher 子进程 setgid/setuid(1000) 后在沙箱内应用 RLIMIT_NPROC；NPROC 不再经 `preexec` 设置。Per-run cgroup `pids.max` 本机实测不可用，未采用（`cgroup.controllers` 与 `cgroup.subtree_control` 均为空、`/sys/fs/cgroup/pids.max` 不存在、写 `+pids` 报 I/O 错误、子 cgroup 写 `pids.max` 报 Permission denied）；fail-closed 保留为兜底，任何降权/map 失败均拒绝运行。新回归测试 `test_process_limit_blocks_fork_bomb_under_root_uid_mapping`（走生产 `_run_restricted` 路径，断言 exit 42、FORK_BLOCKED、uid_map 首行 `0 0 1`、命令 uid 1000、pids.max 为 max 或不存在、`max_processes == 20`）；旧测试改用 plain 限 20；子 netns 探针改形（降权命令无法创建嵌套 netns，断言 `NETNS_DENIED`，逃逸双重关闭）；`ExecutionSafetyTests` 19/19，全量套件 Ran 298, OK (skipped=1)；变异检查：(a) NPROC=None 时 FORK_ALL_OK / exit 0（限是 load-bearing）；(b) 降权=None 时 RelayError 拒绝运行（fail-closed）。证据：链接 2。
2. **两项文档清理已完成**：(a) 检查 18 detail 已补 PID namespace 清理说明（sweep-scope boundary only，子 netns 后代由 PID namespace 清理），验证器 **20/20 通过**，检查数仍 20；(b) `test_recovery.py:221` 注释的旧 whole-tree 用语已改写，协调员 grep 复核 `verifiers.py` 与 `test_recovery.py` 两文件 whole-tree / whole tree / 完整终止 **0 命中**。证据：链接 3。

新发行候选 wheel（133,312 B，SHA256 `6e865d4de275e6dc33e122cb5f82b2ebe275a81482bcda099a191c5439039b97`，41 条目）：干净环境验收 12/12 离线步骤通过，第 13 步免除（未跑）；核心负例 10/10；secrets 重扫 0 真命中；验证器 20/20；全量套件 298 通过。打包文件与磁盘逐字节一致（`verifiers.py` `b860cdb7…`、`report.py` `9463bdd5…`、`report.html` `1fd5393f…`）；适配器 5/5 与 R7 wheel 一致（P1-R5-02 免除链再核）；R8 vs R7 全 wheel 仅 2 条目不同（`verifiers.py` + `RECORD`）。验收报告：链接 4；候选 wheel：链接 5。R7 wheel（`2887c253…`）现标注 SUPERSEDED；W14 两份 `a0c54013…` 未动。正式 live3 结论仍为 INCONCLUSIVE。

如实说明的局限（未淡化）：12/12 离线验收 + 第 13 步免除（未跑，无 fresh live run）；Python 3.11 与 Windows 仍未测；W11 整体仍 NOT CLOSED（待本轮裁定）；P1-R7-01 的 8 项保留限制（本机 kuid-131072 实测 + 对 GPT kuid-0 宿主的构造论证、未做字面真 root 运行；命令以非 root uid 运行，只能读树外 world-readable 文件；worktree 运行期间 chown 到降权 uid、事后 best-effort 恢复；无 per-run cgroup `pids.max`，进程数限制只由降权 uid 的 RLIMIT_NPROC 执行；命令无法再创建嵌套网络命名空间；`/tmp` 树外 world-readable 仍可见；PID-namespace 保证按 run 计；degraded tier 仍无限制、执行前即拒绝）。

送审问题：
1. P1-R7-01 是否关闭（降权 + 沙箱内 NPROC，新回归测试在 root 映射、无 cgroup 限条件下断言 fork 被阻止，变异检查 (a)(b) 均如预期，是否足以关闭该阻断）？
2. 两项文档清理是否接受（检查 18 detail 的 PID namespace 说明 + `:221` whole-tree 用语清零，验证器仍 20/20）？
3. 新 wheel（`6e865d4d…`，133,312 B）是否可作发行候选（12/12 离线 + 第 13 步免除）？

请裁决：FINAL_VERDICT: PASS 或 FAIL，并逐项回答上述三个问题。

请使用谷歌云盘以及任何需要的插件，如果有了的话就算了。

## Drive 链接（23 条，发送前主聊在云端浏览器逐个点开核对）

> 链接为 Drive 连接器返回的 `webViewLink` 原值。R8 全量核对：Drive 目录 149 个文件，149/149 MATCH（见链接 20）。表内 SHA256 前 12 位已与磁盘逐项核对一致。

| # | 文件 | Drive 链接 | 磁盘 SHA256（前 12 位） |
|---|---|---|---|
| 1 | 归档目录 RelayPatch-R1-R2-evidence | https://drive.google.com/drive/folders/1O3wiWVKj9RhyGD19lyElv6quroHVuL0j | `—` |
| 2 | p1_r7_01_fix.md（P1-R7-01 降权修复证据） | https://docs.google.com/document/d/1H4vKPxa_G9vt-KY7AFIWc_UxvsTUzkvz/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `029beea9f0c4…` |
| 3 | doc_cleanup_r8.md（两项文档清理证据） | https://docs.google.com/document/d/1ZlxNGiAbu-bDFZ2ZjjdP8C1Ym3cDjKUa/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `e0fe118b2f7e…` |
| 4 | release_acceptance.md（R8 验收） | https://docs.google.com/document/d/1QKfwNQR-CgGQY_7UD8UA6nYfjZMfs-t4/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `c599e7579ba6…` |
| 5 | R8 wheel（133,312 B） | https://drive.google.com/file/d/1RmawS7YDIUDw7tqKkmiMytk4hLqOuMx5/view?usp=drivesdk | `6e865d4de275…` |
| 6 | R8 install_matrix.json | https://drive.google.com/file/d/1vf8sRySvlr7zrB6jJ25Gb31-1rRawU8H/view?usp=drivesdk | `8ad96950e7f6…` |
| 7 | R8 negative_cases.json | https://drive.google.com/file/d/1vp8Fbrux_8ii55J7Arut2zzybACd4IV_/view?usp=drivesdk | `e16172717a9e…` |
| 8 | R8 config_check.json | https://drive.google.com/file/d/1dzrR3lN8Oo3i44gPPDmkexn1YCHO1tLW/view?usp=drivesdk | `3ed9fe4cc1e3…` |
| 9 | R8 savings_sweep.json | https://drive.google.com/file/d/1aczDdzNg0z5T6cHxrrrg6jTqO8yOscnz/view?usp=drivesdk | `5a000668d8b2…` |
| 10 | R8 manifest.json | https://drive.google.com/file/d/1wQ1ttaDUb5VGWiiRimdKHtFBB_RbJclu/view?usp=drivesdk | `739576b86676…` |
| 11 | verifiers.py | https://drive.google.com/file/d/1RTm8NrRnZFzKwzbDgc7WJjS9IziQP1J6/view?usp=drivesdk | `b860cdb74968…` |
| 12 | test_recovery.py | https://drive.google.com/file/d/1xtg_z_V2p5dQbC-QYGV-DY3pMXoyyvRG/view?usp=drivesdk | `11e387c3d9e1…` |
| 13 | validate_report.py | https://drive.google.com/file/d/1TjXLczxQw15AGWDffNZkoNTIQ30cdxWL/view?usp=drivesdk | `3dd5bd6e780d…` |
| 14 | release_decision.md | https://docs.google.com/document/d/1vkvmRPpJon7zhD3danjIfQMje54dmdN0/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `5cfd5898d46e…` |
| 15 | package-check.json | https://drive.google.com/file/d/1ajFpHUfj87E1RfeKrpx0mYODpY5P_Z_S/view?usp=drivesdk | `89d039eb2854…` |
| 16 | report_validation.json | https://drive.google.com/file/d/1Jdw9z5DuX_XdFH-j8o4JvTN7MmUmMnre/view?usp=drivesdk | `3e61b3cc2d01…` |
| 17 | live_probe_exemption.md（R6，P1-R5-02 免除证据，R8 仍沿用） | https://docs.google.com/document/d/1SS-0xXIo0yadUzODjtkP5MPK5wrFu5s7/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `5a7f0dd2f701…` |
| 18 | review_package.md（R8 一节已加） | https://docs.google.com/document/d/1NSXkUo4DWJjwS20kFKCQBkF6CPOk4i2C/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `a0f8fbca4165…` |
| 19 | r5_evidence_index.md（总清单，§9 为 R8 一节） | https://docs.google.com/document/d/1aEg9-jI1Vtel5-SZ_pDKcKtkPGmcqWq7/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `8fe786514f5f…` |
| 20 | R8 drive_sha_check.md（全量核对表，149/149） | https://docs.google.com/document/d/10zGt26gt8PsLVFaTN_6RfM9_GsTqc09u/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `7af71815a27f…` |
| 21 | gpt_r7_verdict.md（R7 裁决原文，FINAL_VERDICT: FAIL） | https://docs.google.com/document/d/1R0rV3ld8Br-EtCiDBus2hkc7Et5svI3b/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `97e54c0cc96a…` |
| 22 | progress.json | https://drive.google.com/file/d/1CjK5tU6r1RxrHoh7obkVkjbgMvpJtV5w/view?usp=drivesdk | `ec89339b12f2…` |
| 23 | NEXT_ACTION.md（R8 待发） | https://docs.google.com/document/d/1Sj2FiukF5LoxffkK1lVlMFRdOojrtrQQ/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `507294877442…` |

## 发送前检查清单（主聊）

- [ ] 同一新 ChatGPT 对话（https://chatgpt.com/c/6b0bf2c2-0e60-83eb-a937-63bb3541400c），第 3 轮（共 5 轮，R6 已用第 1 轮、R7 已用第 2 轮）；模型 GPT-6.2；档位当场核对 "6 Extra High"（看菜单文字确认）。
- [ ] 云端浏览器（browser: "cloud"），不要用 Sam 的 Chrome 扩展浏览器。
- [ ] 上表 23 条链接逐个点开核对（尤其 2/3 两份修复证据、5 新 wheel、20 全量核对表）。
- [ ] 消息一次粘贴；每条消息末尾加“请使用谷歌云盘以及任何需要的插件，如果有了的话就算了。”。
- [ ] 只有消息真正发出、GPT 回复取回后才算送达；任务被接受不算已发。
- [ ] 只有 FINAL_VERDICT: PASS 才上传 GitHub 公开库；FAIL 则不上传。
