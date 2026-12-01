# RelayPatch R9 — 同一新对话发送稿（只存磁盘，不上传 Drive）

- 工作员：Worker E（同步 + R9 发送稿），2026-11-29。
- **这是同一新 ChatGPT 对话（https://chatgpt.com/c/6b0bf2c2-0e60-83eb-a937-63bb3541400c）的第 4 轮（共 5 轮，R6 已用第 1 轮、R7 已用第 2 轮、R8 已用第 3 轮）。**
- 模型：**GPT-6.2**；档位当场核对 **"6 Extra High"**（由主聊定夺，发送前在模型菜单上看文字确认）。
- 每条消息末尾加：**请使用谷歌云盘以及任何需要的插件，如果有了的话就算了。**
- 发送方式：**一次粘贴**，正文只写要点与 Drive 链接、附件为主；主聊须在云端浏览器逐个点开核对以下 **24 条 Drive 链接**（含归档目录链接 1 条）。
- **只有 FINAL_VERDICT: PASS 才上传 GitHub 公开库。**FAIL 则不上传，按裁决返工。

## 给 GPT 的消息正文（一次粘贴，含 Drive 链接）

RelayPatch R9 终审提交（同一新对话第 4 轮，共 5 轮；R8 在第 3 轮 FAIL）。

R8 裁决 FINAL_VERDICT: FAIL（2026-11-29 13:15 GMT 发送，第 3 轮，GPT 工作 18 分 21 秒；裁决原文见链接 22）。赢的三项：P1-R7-01 窄义复现 CLOSED（40-child fork 在第 19 个子进程后被阻止，exit 42 / FORK_BLOCKED）、两项文档清理 ACCEPTED（检查 18 detail 与 `:221` whole-tree 用语，验证器仍 20/20）、R8 wheel 为 provisional release candidate；正式 live3 结论仍 INCONCLUSIVE。两个新阻断：P1-R8-01 setuid 可重新取得 root、绕过 RLIMIT_NPROC；P1-R8-02 降权 UID（调用 UID + 1）撞上宿主真实账户 daemon。R9 返工针对这两个新阻断，全部离线完成、零模型调用：

1. **P1-R8-01（setuid 特权重新获取）已以不可撤销的 PR_SET_NO_NEW_PRIVS 关闭**：launcher 的 forked 命令子进程在 setgid/setuid 降权后、exec 前设置 `PR_SET_NO_NEW_PRIVS`（prctl 38，经 ctypes），并读回（prctl 39）确认已生效；失败则拒绝运行（exit 125 + setup-failed marker），永不无保护执行。该位随 fork+exec 继承、不可清除，覆盖全部 spawn 路径——原始 posix_spawn（经 wrapper `__closure__` 取回）、`_posixsubprocess.fork_exec`、plain execve——因为它们都走内核 execve，而有 no_new_privs 时 execve 忽略 setuid/setgid 位与文件 capabilities。未另加 MS_NOSUID：它只挡同一两类 exec 提权，不提供 prctl 之外的性质。新测试 5 项（均在 `ExecutionSafetyTests` 内）：对抗测试经两条原始路径执行 setuid-root 探针（exit 0、`BYPASS NO`、`NoNewPrivs:\t1`，两条 `BEFORE` 行与两次 `FORK BLOCKED` 计数均为 2，证明探针确实执行、非空过）、直接 NNP 断言、env seam 测试、变异测试、strace prctl 测试（生产 launcher 跑 `/bin/true` 时发出 `prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) = 0` 及读回）。Worker A 阶段全量套件 303 通过（skipped=2），`ExecutionSafetyTests` 24/24。证据：链接 2。
2. **P1-R8-02（降权身份撞上真实账户）已改为运行时选定的专用沙箱身份，supplementary groups 已清空**：外层 uid/gid 不再是调用 uid + 1——调用用户的 subordinate 范围（`/etc/subuid`、`/etc/subgid`）优先，否则取保留范围 60000–61183 中首个经核实不存在且可映射的 id（核对名数据库、`/etc/passwd` 与 `/etc/group`、live 进程、可映射性，bootstrap 写 map 前再校验一次）；无安全身份可用时拒绝运行（RelayError，`isolation_violation`），绝不回退。Supplementary groups 由 bootstrap 子进程在创建 user namespace 之前清空（唯一可清空的时点），launcher 在 exec 前再校验 Groups 为空；primary gid 仍为降权 gid。本宿主 `/etc/subuid` 为空，实测选定 `(60000, 60000)`，uid_map 第二行 `1000 60000 1`。Pre-fix 复现：legacy uid 1 的 0600 canary 被读出并改写（`ORIGINAL` → `MODIFIED_BY_SANDBOX`），另一真实 uid 100 的被拒；supplementary gid 1 时 root:gid1、0640 文件被读、Groups 报 `[1000]`。Post-fix：0600/0640 canary 均 `DENIED PermissionError errno=13`，Groups 为空。新测试 4 项（0600 私有文件、0640 group 文件、Groups 为空、fail closed 三子项）。被反驳的“工作树外只能读 world-readable”旧表述已更正（`release_decision.md` 顶部 `## R9 更新` + 两处 dated R9 更正；R8 历史章节保留不动），更正后边界经新回归测试再验证：除 mount-cover 目标外只读 world-readable，0600 私有文件与 0640 group 文件均不可读、不可写。全量套件 307 通过（skipped=2），`ExecutionSafetyTests` 28/28。证据：链接 3。
3. **进程限制重验**：直接 fork-bomb 测试在新身份下重跑仍被阻止（exit 42 / FORK_BLOCKED）；对抗探针经两条原始路径各在第 18 个子进程后被阻止（`FORK BLOCKED kids=18` 两次，`NPROC soft=20 hard=20`）；PID-namespace 正常结束与超时回归在 28 项内均通过。Per-run cgroup `pids.max` 本机仍不可用，限制仍只由降权 uid 的 RLIMIT_NPROC 执行。

新发行候选 wheel（139,415 B，SHA256 `d33cf1b0834678b08f066360bd599d8d4ca14dfa97ce30c8ff94866ead25dee8`，41 条目）：干净环境验收 12/12 离线步骤通过，第 13 步免除（未跑）；核心负例 10/10；secrets 重扫 0 真命中；验证器 20/20；全量套件 307 通过。打包文件与磁盘逐字节一致（`verifiers.py` `ee516f51…`、`report.py` `9463bdd5…`、`report.html` `1fd5393f…`）；适配器 5/5 与 R8 wheel 一致（P1-R5-02 免除链再核）；R9 vs R8 全 wheel 仅 2 条目不同（`verifiers.py` + `RECORD`）。验收报告：链接 4；候选 wheel：链接 5。R8 wheel（`6e865d4d…`）现标注 SUPERSEDED；W14 两份 `a0c54013…` 未动。正式 live3 结论仍为 INCONCLUSIVE。

如实说明的局限（未淡化）：12/12 离线验收 + 第 13 步免除（未跑，无 fresh live run）；Python 3.11 与 Windows 仍未测；W11 整体仍 NOT CLOSED（待本轮裁定）；P1-R8-01 的宿主遮蔽——本 VM 的宿主已对全部进程设 `NoNewPrivs: 1`，pre-fix 复现并未复现 GPT 的绕过（`BEFORE euid=1000`、`FORK BLOCKED kids=18`、`BYPASS NO`），字面 GPT 复现（`SETUID0 rc=0`）本机不可获得，正如 R8 时字面真 root R7 复现不可获得；缺陷在 GPT 宿主（NoNewPrivs=0）上真实存在，修复为该宿主所需；本地可区分的证明是 strace 测试与 env seam 测试，套内变异测试本宿主跳过、在 `NoNewPrivs=0` 宿主上不跳过；P1-R8-02 的本机 kuid-131072 实测 + 对 GPT kuid-0 宿主的构造论证，未做字面真 root 运行；保留范围是约定非内核保留、bootstrap 再校验与 map 写之间有微秒级窗口（窗口内新建的账户仍可碰撞；与沙箱运行并发建账户的宿主应改用已配置的 subordinate 范围）；无 per-run cgroup `pids.max`；`/tmp` 树外 world-readable 仍可见。

送审问题：
1. P1-R8-01 是否关闭（launcher 命令子进程设不可撤销 PR_SET_NO_NEW_PRIVS 并读回确认，覆盖原始 posix_spawn / fork_exec / execve，对抗测试经两条原始路径断言 `BYPASS NO`，变异测试与 strace 测试如上；宿主遮蔽说明如上，是否足以关闭该阻断）？
2. P1-R8-02 是否关闭（运行时选定的专用沙箱身份 + supplementary groups 清空 + 无安全身份即拒绝运行，0600/0640 回归测试均 `DENIED`，Groups 为空，fail closed 三子项通过；保留范围约定与微秒级窗口如上，是否足以关闭该阻断）？
3. 新 wheel（`d33cf1b0…`，139,415 B）是否可作发行候选（12/12 离线 + 第 13 步免除）？

请裁决：FINAL_VERDICT: PASS 或 FAIL，并逐项回答上述三个问题。

请使用谷歌云盘以及任何需要的插件，如果有了的话就算了。

## Drive 链接（24 条，发送前主聊在云端浏览器逐个点开核对）

> 链接为 Drive 连接器返回的 `webViewLink` 原值。R9 全量核对：Drive 目录 160 个文件，160/160 MATCH（见链接 21）。表内 SHA256 前 12 位已与磁盘逐项核对一致。

| # | 文件 | Drive 链接 | 磁盘 SHA256（前 12 位） |
|---|---|---|---|
| 1 | 归档目录 RelayPatch-R1-R2-evidence | https://drive.google.com/drive/folders/1O3wiWVKj9RhyGD19lyElv6quroHVuL0j | `—` |
| 2 | p1_r8_01_fix.md（P1-R8-01 权限边界修复证据） | https://docs.google.com/document/d/1jqYeCUzdT59DB2cogw5JjgWnmABCD8PB/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `474263baaed3…` |
| 3 | p1_r8_02_fix.md（P1-R8-02 身份映射修复证据） | https://docs.google.com/document/d/1rCFIQ2QRZFPmye13ukouSLW3IOJKFxuh/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `59c534d363b5…` |
| 4 | release_acceptance.md（R9 验收） | https://docs.google.com/document/d/11RxTm6O4LJCoB3tROSVhe2FM-CgWXOtl/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `909855d53ba0…` |
| 5 | R9 wheel（139,415 B） | https://drive.google.com/file/d/1dejbRTWkWSm9u5VNmpmJGQJ86Uo2IzAy/view?usp=drivesdk | `d33cf1b08346…` |
| 6 | R9 install_matrix.json | https://drive.google.com/file/d/1XWDAbJjcdPJjddxz43XJACCqghgmZSTJ/view?usp=drivesdk | `e640a11772c8…` |
| 7 | R9 negative_cases.json | https://drive.google.com/file/d/1kb5G73zN38Gg42BBEA5XLncQlNd5bT0-/view?usp=drivesdk | `e16172717a9e…` |
| 8 | R9 config_check.json | https://drive.google.com/file/d/1pjBK3E403vnOcUcdtJ5cW5gd0k2YS0C3/view?usp=drivesdk | `3ed9fe4cc1e3…` |
| 9 | R9 savings_sweep.json | https://drive.google.com/file/d/1-eBuALSfyurkGhDW1emYyrsoMyvv6fN_/view?usp=drivesdk | `5a000668d8b2…` |
| 10 | R9 manifest.json | https://drive.google.com/file/d/1HYZ-gbIEs2HFYiihzU2CYdugBgLaWdaK/view?usp=drivesdk | `3f3990272ab8…` |
| 11 | verifiers.py | https://drive.google.com/file/d/1RTm8NrRnZFzKwzbDgc7WJjS9IziQP1J6/view?usp=drivesdk | `ee516f51326a…` |
| 12 | test_recovery.py | https://drive.google.com/file/d/1xtg_z_V2p5dQbC-QYGV-DY3pMXoyyvRG/view?usp=drivesdk | `dfe6b63f11b8…` |
| 13 | validate_report.py | https://drive.google.com/file/d/1TjXLczxQw15AGWDffNZkoNTIQ30cdxWL/view?usp=drivesdk | `3dd5bd6e780d…` |
| 14 | release_decision.md | https://docs.google.com/document/d/1vkvmRPpJon7zhD3danjIfQMje54dmdN0/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `d50bb5807ece…` |
| 15 | doc_cleanup_r8.md（§6 补记：§0 item (b) 已完成） | https://docs.google.com/document/d/1ZlxNGiAbu-bDFZ2ZjjdP8C1Ym3cDjKUa/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `9a4d0e1e7001…` |
| 16 | package-check.json | https://drive.google.com/file/d/1ajFpHUfj87E1RfeKrpx0mYODpY5P_Z_S/view?usp=drivesdk | `0342e583180e…` |
| 17 | report_validation.json | https://drive.google.com/file/d/1Jdw9z5DuX_XdFH-j8o4JvTN7MmUmMnre/view?usp=drivesdk | `3e61b3cc2d01…` |
| 18 | live_probe_exemption.md（R6，P1-R5-02 免除证据，R9 仍沿用） | https://docs.google.com/document/d/1SS-0xXIo0yadUzODjtkP5MPK5wrFu5s7/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `5a7f0dd2f701…` |
| 19 | review_package.md（R9 一节已加） | https://docs.google.com/document/d/1NSXkUo4DWJjwS20kFKCQBkF6CPOk4i2C/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `b51549e1ce58…` |
| 20 | r5_evidence_index.md（总清单，§10 为 R9 一节） | https://docs.google.com/document/d/1aEg9-jI1Vtel5-SZ_pDKcKtkPGmcqWq7/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `e262cf3d6a1c…` |
| 21 | R9 drive_sha_check.md（全量核对表，160/160） | https://docs.google.com/document/d/1TpqHwvUNhmWteguprijCg-B1fUbNc4Mv/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `99fa124916b5…` |
| 22 | gpt_r8_verdict.md（R8 裁决原文，FINAL_VERDICT: FAIL） | https://docs.google.com/document/d/1gVTtlfTWrG_7bJnlDhMzooJNXqkyTlGa/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `6daee410d431…` |
| 23 | progress.json | https://drive.google.com/file/d/1CjK5tU6r1RxrHoh7obkVkjbgMvpJtV5w/view?usp=drivesdk | `c40399d7f001…` |
| 24 | NEXT_ACTION.md（R9 待发） | https://docs.google.com/document/d/1Sj2FiukF5LoxffkK1lVlMFRdOojrtrQQ/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `080fb3160aea…` |

## 发送前检查清单（主聊）

- [ ] 同一新 ChatGPT 对话（https://chatgpt.com/c/6b0bf2c2-0e60-83eb-a937-63bb3541400c），第 4 轮（共 5 轮，R6 已用第 1 轮、R7 已用第 2 轮、R8 已用第 3 轮）；模型 GPT-6.2；档位当场核对 "6 Extra High"（看菜单文字确认）。
- [ ] 云端浏览器（browser: "cloud"），不要用 Sam 的 Chrome 扩展浏览器。
- [ ] 上表 24 条链接逐个点开核对（尤其 2/3 两份修复证据、5 新 wheel、21 全量核对表）。
- [ ] 消息一次粘贴；每条消息末尾加“请使用谷歌云盘以及任何需要的插件，如果有了的话就算了。”。
- [ ] 只有消息真正发出、GPT 回复取回后才算送达；任务被接受不算已发。
- [ ] 只有 FINAL_VERDICT: PASS 才上传 GitHub 公开库；FAIL 则不上传。
