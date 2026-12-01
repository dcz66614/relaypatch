# RelayPatch R11 — 新对话发送稿（只存磁盘，不上传 Drive）

- 工作员：Worker E（同步 + R11 发送稿），2026-11-29。
- **这是新 ChatGPT 对话的第 1 轮（共 5 轮；旧对话 https://chatgpt.com/c/6b0bf2c2-0e60-83eb-a937-63bb3541400c 的 5/5 轮次已用完，R6 用第 1 轮、R7 用第 2 轮、R8 用第 3 轮、R9 用第 4 轮、R10 用第 5 轮）。**
- 模型：**GPT-6.2**；档位当场核对 **"6 Extra High"**（由主聊定夺，发送前在模型菜单上看文字确认）。
- 每条消息末尾加：**请使用谷歌云盘以及任何需要的插件，如果有了的话就算了。**
- 发送方式：**一次粘贴**，正文只写要点与 Drive 链接、附件为主；主聊须在云端浏览器逐个点开核对以下 **29 条 Drive 链接**（含归档目录链接 1 条）。
- **只有 FINAL_VERDICT: PASS 才上传 GitHub 公开库。**FAIL 则不上传，按裁决返工。**这是新对话第 1 轮（共 5 轮）。**

## 给 GPT 的消息正文（一次粘贴，含 Drive 链接）

RelayPatch R11 终审提交（新对话第 1 轮，共 5 轮；R10 在旧对话第 5 轮 FAIL）。

R10 裁决 FINAL_VERDICT: FAIL（2026-11-29 16:52 GMT 发送，旧对话第 5/5 轮、最后一轮，GPT 工作 10 分 04 秒，25 个 Drive 链接全部打开成功；裁决原文见链接 26）。接受的：两项额外修正 ACCEPTED（70000 测试可移植性修复、NETNS 组合标志回归）、R10 wheel 为 provisional release candidate；正式 live3 结论仍 INCONCLUSIVE。一个新阻断：P1-R8-02 仍 OPEN——(1) 生产启动参数无 `-i`，无独立 IPC namespace，POSIX 消息队列可跨运行泄漏；(2) 租约生命周期未绑定沙箱进程树（无 PR_SET_PDEATHSIG、TTL 3600 s 无续租、租约目录在 tempdir 下）；(3) 残留扫描非严格 fail-closed。另 /tmp 措辞不一致（`test_tmp_outside_worktree_isolated` 证明宿主 /tmp 哨兵不可见，而发行文件仍将 /tmp 树外可读列为保留限制）。R11 返工针对这三项 + /tmp 措辞，全部离线完成、零模型调用：

1. **IPC namespace 隔离已完成**：两条生产启动候选均加 `-i`（`CLONE_NEWIPC`），launcher 内重挂载 `/dev/mqueue`（只加 `-i` 不够——继承宿主挂载的视图会显示宿主 namespace 的队列）。复现（生产路径，C 探针）：修复前 Run A 与宿主同 namespace、泄漏存在；修复后 Run A 建 0600 POSIX 队列 + SysV msg/sem/shm 写秘密不清理，Run B 复用同一 outer 身份 (60000, 60000) 时四类对象全部 `ENOENT`、`/dev/mqueue` 为空，宿主 `mq_open`/`msgget` 亦 `ENOENT`、事后宿主 `ipcs` 全空。12 项 R11 新回归一次运行全部通过（IPC/mqueue 5 项 + 扫描 7 项）；Worker A 阶段全量套件 327 通过（skipped=2）。证据：链接 2；修复前后笔录：链接 6、7。
2. **租约生命周期绑定已完成**：三处 `PR_SET_PDEATHSIG`（均为 SIGKILL：`_restricted_preexec`、bootstrap fork 的子进程、launcher `_main()` 开头），每处 set + 读回 + 父存活复查（与已知期望父 pid 比对；launcher 的 `getppid()` 恒为 0，改用 parent-death pipe）；60 秒续租心跳（`_lease_renewal_loop` daemon 线程，排他 flock 下原子续租，`min(now+TTL, deadline)`，上限 3600 s，永不无界）；stale 判定重做（过期 + 300 秒宽限不论存活、或调用方 pid 与 `sandbox_pid` 都死、或 R10 格式租约的宽限内调用方已死）；租约目录迁出 tempdir（默认 `~/.local/share/relaypatch/sandbox-leases-<uid>`，0700，调用方所有）。修前 9 项新测试先行 `FAILED (failures=8)`，修后 9 项全部通过；变异检查：去掉 PDEATHSIG 与去掉续租各自使对应测试失败。证据：链接 3；修复前后笔录：链接 8、9。
3. **残留扫描已严格 fail-closed**：修复前 8 处静默跳过全部改为抛 `RelayError`——`_acl_ids_for` 三处（注入 reader 异常、`os.listxattr()` 失败、已列出属性的 `os.getxattr()` 失败）、`_check` 内 `os.lstat()` 失败、新增 `_on_walk_error`（不可读目录抛错而非默认跳过）、扫描根三段化（不存在的根是唯一例外）。修复前复现：6 项扫描回归 FAIL（`RelayError not raised`），其中生产路径 1 项（run 未拒绝）；正常文件不会误触发 fail-closed（`os.listxattr` 在三处生产扫描根上对普通文件、symlink、socket 均成功返回 `[]`；全量套件 327 项 0 误拒）。证据：链接 4。
4. **/tmp 措辞已统一（纯文档）**：标准段落见链接 5 §1——自 R10 起（仅 full tier）每 run 以 fresh 空 tmpfs 覆盖 `/tmp` 与 `/dev/shm`，只绑回本 run 的工作树与 run 目录，宿主内容不可见；/var/tmp 由 /var 遮盖，同样不可见；因此 R6–R10 文件中“/tmp 外部工作树可读 / /tmp 树外可读”作为保留限制的表述自 R10 起撤回（仅指 full tier 的 /tmp、/dev/shm、/var/tmp 三处），不扩大为“工作树外一切皆不可读”（未遮盖、未 tmpfs 覆盖的路径上 world-readable 文件仍可见、可读；0600 私有文件与 0640 group 文件仍不可读）。历史记录不改写：R10 及以前章节原文不动，一律以 dated R11 更正注记追加（`release_decision.md` 顶部 `## R11 更新`、跨运行修复证据末尾 `## R11 补记`、本材料包 R11 一节的 dated 注记）。时效说明：canonical §1 写于 R10 状态，其 IPC 句（“生产启动参数仍为无 `-i`，跨运行隔离仍 OPEN”）已被本轮 R11-01 取代——两条候选现均含 `"-i"` 并加 `/dev/mqueue` 重挂载，应读作“已由 Worker A 修复、待终审裁定”；/tmp 一半的表述不受影响。

新发行候选 wheel（160,100 B，SHA256 `ab753a971ea52e88645e4379ee5df90de24e3f5ca1ffa50ceae5338f48351a59`，41 条目）：干净环境验收 12/12 离线步骤通过，第 13 步免除（未跑）；核心负例 10/10；secrets 重扫 0 真命中；验证器 20/20；全量套件建前与建后两次重跑一致（**Ran 336, OK (skipped=2)**），`ExecutionSafetyTests` **Ran 57, OK (skipped=1)**。打包文件与磁盘逐字节一致（`verifiers.py` `2757cb41…`、`report.py` `9463bdd5…`、`report.html` `1fd5393f…`）；适配器 5/5 与 R10 wheel 一致（P1-R5-02 免除链再核）；R11 vs R10 全 wheel 仅 2 条目不同（`verifiers.py` + `RECORD`）。验收报告：链接 10；候选 wheel：链接 11。R10 wheel（`51d5f394…`）现标注 SUPERSEDED；W14 两份 `a0c54013…` 未动。正式 live3 结论仍为 INCONCLUSIVE。

如实说明的局限（未淡化）：12/12 离线验收 + 第 13 步免除（未跑，无 fresh live run）；Python 3.11 与 Windows 仍未测；W11 整体仍 NOT CLOSED（待本轮裁定）；本机 kuid-131072 实测 + 对 GPT kuid-0 宿主的构造论证，未做字面真 root 运行；租约启动窗口孤儿（~2%，kill-asap 模式）、续租间隔窗口（目录被删后重建在下一个续租 tick 之前，默认最长 60 秒）、租约过期 + 宽限后即使一棵损坏的运行还在执行、身份仍可被另一运行取走、pipe 检查 fail-open、旧 tempdir 租约目录不迁移、不删除；扫描 `_live_ids_in_proc` 仍为 best-effort、`lstat` 失败即拒包含良性竞态（文件在 walk 列出与 lstat 之间被删时 run 会被拒绝，调用方不重试）；扫描只覆盖 `/tmp`、`/var/tmp`、`/dev/shm`（10 万条目上限，超限 fail-closed）；live POSIX ACL 未做端到端；每 run `/tmp` tmpfs 上限 256M；R10 时代（共享宿主 namespace）的 run 可能在宿主 namespace 留下属主为 sandbox 身份的 POSIX 队列/SysV 对象（修复后的 run 触不到它们，但宿主 `ipcs` 仍可见，需手动清理或重启）；无 per-run cgroup `pids.max`；`/tmp` 树外未遮盖路径 world-readable 仍可见。

送审问题：
1. P1-R8-02 是否关闭（独立 IPC namespace + `/dev/mqueue` 重挂载、租约生命周期绑定、残留扫描严格 fail-closed、/tmp 措辞统一；12 项 IPC/扫描新回归 + 9 项租约新回归，修复前后笔录如上；剩余局限如上，是否足以关闭该阻断）？
2. 新 wheel（`ab753a97…`，160,100 B）是否可作发行候选（12/12 离线 + 第 13 步免除）？

请裁决：FINAL_VERDICT: PASS 或 FAIL，并逐项回答上述两个问题。这是新对话第 1 轮（共 5 轮）；只有 FINAL_VERDICT: PASS 才上传 GitHub 公开库。

请使用谷歌云盘以及任何需要的插件，如果有了的话就算了。

## Drive 链接（29 条，发送前主聊在云端浏览器逐个点开核对）

> 链接为 Drive 连接器返回的 `webViewLink` 原值。全量核对：Drive 目录 190 个文件，190 行 = 189 MATCH + 1 自指行（`r11_final_compare.json` 自身，其 SHA 无法写入本文，见底表 verification.self），见链接 25。表内 SHA256 前 12 位已与磁盘逐项核对一致，全部为定稿版 SHA（本表在所有文件定稿后写成，写完再逐项复核；无快照版 SHA、无脚注补救）。

| # | 文件 | Drive 链接 | 磁盘 SHA256（前 12 位） |
|---|---|---|---|
| 1 | 归档目录 RelayPatch-R1-R2-evidence | https://drive.google.com/drive/folders/1O3wiWVKj9RhyGD19lyElv6quroHVuL0j | `—` |
| 2 | p1_r8_02_ipc_fix.md（P1-R8-02 IPC 修复证据） | https://docs.google.com/document/d/1XnB7YLSexe7UPuJxE4tL0efxexheeJ0C/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `da53f96e11b4…` |
| 3 | p1_r8_02_lease_fix.md（P1-R8-02 租约生命周期修复证据） | https://docs.google.com/document/d/1gT0o1xvuhg64p5PFahZNyi5gHfs5oKaz/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `78b203ec3132…` |
| 4 | p1_r8_02_scan_failclosed_fix.md（P1-R8-02 扫描 fail-closed 修复证据） | https://docs.google.com/document/d/1dAr_Qcr3rr082wNfbFfZc5fY4dKsTeTd/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `1df3e62e5e36…` |
| 5 | tmpfs_wording_canonical.md（/tmp 措辞统一 canonical） | https://docs.google.com/document/d/1ROYoJZXM-j_M8HesfSGhQs-TpsCpjeX0/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `bb14f99066e0…` |
| 6 | r11_prefix_leak_transcript.txt（IPC 修复前泄漏笔录） | https://drive.google.com/file/d/1cStuI4JiwvkIkhjxJoAgnYS6s91Uf24f/view?usp=drivesdk | `1ffe17141455…` |
| 7 | r11_postfix_transcript.txt（IPC 修复后笔录） | https://drive.google.com/file/d/1wlJnMHKep0zYfTaLQ5gMRydO2FG-zsnH/view?usp=drivesdk | `b65cbba18f0c…` |
| 8 | r11_lease_prefix_transcript.txt（租约修复前笔录） | https://drive.google.com/file/d/1HxLTVTcsfBhecuRXCImow5pHuvFc90fl/view?usp=drivesdk | `c9124d980fd6…` |
| 9 | r11_lease_postfix_transcript.txt（租约修复后笔录） | https://drive.google.com/file/d/1LQz4nQhgqakn3yjHCqWfpSodScxB-WGL/view?usp=drivesdk | `3c76dcf16f43…` |
| 10 | release_acceptance.md（R11 验收） | https://docs.google.com/document/d/1G70cGDHOoS3n1e_SFKB_GfOTas-9LR24/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `40108a548c41…` |
| 11 | R11 wheel（160,100 B） | https://drive.google.com/file/d/1Myc29lgYODl1PfA3b-p-VcTJCURvHUx0/view?usp=drivesdk | `ab753a971ea5…` |
| 12 | R11 install_matrix.json | https://drive.google.com/file/d/1-fCfZKSu5DlcGRIyWHizos0Ck8Zefq8i/view?usp=drivesdk | `8eaaea5e7ea8…` |
| 13 | R11 negative_cases.json | https://drive.google.com/file/d/1p0XnzY33kLjZV0Whf9LW7h493sxtvXYc/view?usp=drivesdk | `e16172717a9e…` |
| 14 | R11 config_check.json | https://drive.google.com/file/d/1vShtW4dt3pGzH9M-jEHmGH6VQ2N5Q9us/view?usp=drivesdk | `3ed9fe4cc1e3…` |
| 15 | R11 savings_sweep.json | https://drive.google.com/file/d/1kdFnCkIBr_rsFNNm9Nwyd2A75BL1g1_f/view?usp=drivesdk | `5a000668d8b2…` |
| 16 | R11 manifest.json | https://drive.google.com/file/d/1qQWvHyMSYKZtb9ARC9J1xGuhSuMTPUQR/view?usp=drivesdk | `9d6346a3c615…` |
| 17 | verifiers.py | https://drive.google.com/file/d/1RTm8NrRnZFzKwzbDgc7WJjS9IziQP1J6/view?usp=drivesdk | `2757cb4191e9…` |
| 18 | test_recovery.py | https://drive.google.com/file/d/1xtg_z_V2p5dQbC-QYGV-DY3pMXoyyvRG/view?usp=drivesdk | `9c72f8fabbf6…` |
| 19 | release_decision.md | https://docs.google.com/document/d/1vkvmRPpJon7zhD3danjIfQMje54dmdN0/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `0b66813925f1…` |
| 20 | p1_r8_02_crossrun_fix.md（R10 跨运行修复证据 + R11 补记） | https://docs.google.com/document/d/1DjMLBwpg3okTLgRI4mbvQH-gdVCif1aB/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `4a3f9921d3e9…` |
| 21 | package-check.json | https://drive.google.com/file/d/1ajFpHUfj87E1RfeKrpx0mYODpY5P_Z_S/view?usp=drivesdk | `006e233d8962…` |
| 22 | review_package.md（R11 一节已加） | https://docs.google.com/document/d/1NSXkUo4DWJjwS20kFKCQBkF6CPOk4i2C/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `f54d40c2c1d9…` |
| 23 | r5_evidence_index.md（总清单，§12 为 R11 一节） | https://docs.google.com/document/d/1aEg9-jI1Vtel5-SZ_pDKcKtkPGmcqWq7/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `f8669d25023f…` |
| 24 | progress.json | https://drive.google.com/file/d/1CjK5tU6r1RxrHoh7obkVkjbgMvpJtV5w/view?usp=drivesdk | `c599480c8d64…` |
| 25 | R11 drive_sha_check.md（全量核对表，190 行 = 189 MATCH + 1 自指行） | https://docs.google.com/document/d/1m1SezYbv8vtGH43IZOvInKNwa7j182Xo/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `e920923b1ff5…` |
| 26 | gpt_r10_verdict.md（R10 裁决原文，FINAL_VERDICT: FAIL） | https://docs.google.com/document/d/1c4YQYSeUpCb0mouHbc0q64VtNTd-YdEr/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `0a5b7cb80a5d…` |
| 27 | live_probe_exemption.md（R6，P1-R5-02 免除证据，R11 仍沿用） | https://docs.google.com/document/d/1SS-0xXIo0yadUzODjtkP5MPK5wrFu5s7/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `5a7f0dd2f701…` |
| 28 | validate_report.py（验证器，20/20） | https://drive.google.com/file/d/1TjXLczxQw15AGWDffNZkoNTIQ30cdxWL/view?usp=drivesdk | `3dd5bd6e780d…` |
| 29 | report_validation.json | https://drive.google.com/file/d/1Jdw9z5DuX_XdFH-j8o4JvTN7MmUmMnre/view?usp=drivesdk | `3e61b3cc2d01…` |

> Dated 注记（Worker E，2026-11-29）：本表不含 `tasks/NEXT_ACTION.md` 与 `artifacts/R11/r11_final_compare.json`。二者与本发送稿互为引用、无法同批定稿——NEXT_ACTION.md 的 R11 同步节须引用本发送稿的 SHA（见 `tasks/NEXT_ACTION.md` R11 同步节），而底表自身的最终 SHA 无法写入其自身行内（见底表 verification.self）；故不在表内列出，不留快照版 SHA、不留脚注补救。二者的最终 SHA 见总清单 §12（链接 23）与底表 verification 小节；底表可经链接 25（核对表）所附 Drive ID 到达。NEXT_ACTION.md 的最终 SHA 亦见底表 verification 小节的 post_recheck_updates 记录。

## 发送前检查清单（主聊）

- [ ] 新 ChatGPT 对话，第 1 轮（共 5 轮；旧对话 5/5 轮次已用完，不得再用）；模型 GPT-6.2；档位当场核对 "6 Extra High"（看菜单文字确认）。
- [ ] 云端浏览器（browser: "cloud"），不要用 Sam 的 Chrome 扩展浏览器。
- [ ] 上表 29 条链接逐个点开核对（尤其 2/3/4 三份修复证据、6–9 四份笔录、11 新 wheel、25 全量核对表）。
- [ ] 消息一次粘贴；每条消息末尾加“请使用谷歌云盘以及任何需要的插件，如果有了的话就算了。”。
- [ ] 只有消息真正发出、GPT 回复取回后才算送达；任务被接受不算已发。
- [ ] 只有 FINAL_VERDICT: PASS 才上传 GitHub 公开库；FAIL 则不上传。这是新对话第 1 轮。
