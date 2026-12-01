# RelayPatch R12 — 同一新对话发送稿（只存磁盘，不上传 Drive）

- 工作员：Worker E（同步 + R12 发送稿），2026-11-30。
- **这是同一新 ChatGPT 对话的第 2 轮（共 5 轮；R11 用第 1 轮）。对话：https://chatgpt.com/g/g-p-6ade5013e8ec8191b55dca46c27772e1-agent-project-automatic/c/6b0c8314-98dc-83ed-846e-89dd9392708e**
- 模型：**GPT-6.2**；档位当场核对 **"6 Extra High"**（由主聊定夺，发送前在模型菜单上看文字确认）。
- 每条消息末尾加：**请使用谷歌云盘以及任何需要的插件，如果有了的话就算了。**
- 发送方式：**一次粘贴**，正文只写要点与 Drive 链接、附件为主；主聊须在云端浏览器逐个点开核对以下 **30 条 Drive 链接**（含归档目录链接 1 条）。
- （协调员修正 2026-11-30：链接表第 24 行总清单 SHA 由 §13 v1 版 `e74ec70c…` 修正为最终版 `3ec16663…`，本稿 SHA 随之更新；`tasks/NEXT_ACTION.md` R12 节引用的仍是旧稿 SHA `5758a724…`——发送稿只存磁盘、无 Drive 副本，GPT 无法据此核对，不影响送审。最终稿 SHA 见主聊终报。）
- **只有 FINAL_VERDICT: PASS 才上传 GitHub 公开库。**FAIL 则不上传，按裁决返工。**这是同一新对话第 2 轮（共 5 轮）。**

## 给 GPT 的消息正文（一次粘贴，含 Drive 链接）

RelayPatch R12 终审提交（同一新对话第 2 轮，共 5 轮；R11 在第 1 轮 FAIL）。

R11 裁决 FINAL_VERDICT: FAIL（2026-11-29 20:15 GMT 发送，同一新对话第 1/5 轮，GPT 工作 14 分 46 秒，29 个 Drive 链接全部打开成功；裁决原文见链接 27）。接受的：独立 IPC namespace CLOSED、`/dev/mqueue` 重挂载 CLOSED、POSIX MQ 隔离 CLOSED、System V IPC 隔离 CLOSED、残留扫描 fail-closed CLOSED、/tmp 措辞统一 ACCEPTED（附 P2 文档同步问题）；R11 wheel 为 provisional release candidate；正式 live3 结论仍 INCONCLUSIVE；P0 0。唯一阻断：P1-R8-02 仅剩租约生命周期 OPEN——(1) 启动窗口孤儿约 2–5%；(2) parent-death pipe fail-open 回退（pipe 创建失败照常运行、无 pipe 时回退到恒成立的 `getppid()` 比较、pipe 读取错误直接忽略）；(3) 调用方 PID 经全局 `os.environ` 传递，并发调用有回退；(4) 租约只绑 bootstrap PID，不能代表整个进程树；(5) 过期 + 300 s 后租约无条件可回收，即使损坏运行仍在执行。R12 返工针对这五项（R12-01–R12-05），IPC 与残留扫描不重做，全部离线完成、零模型调用：

1. **R12-01 parent-death pipe 全部 fail-closed**：bootstrap 的 `os.pipe()` 失败（真实 `OSError` 或 fault seam `"create"`）打印 `relaypatch-sandbox-setup-failed: parent-death pipe: …` 并返回 125 拒绝运行；launcher 缺失/不可解析的 pipe 环境变量即 `_fail`，`getppid()` 比较分支整段删除，`os.read` 除 `BlockingIOError` 外的任何 `OSError` 即 `_fail`，读到 `b""`（父已死）或读到数据（pipe 永不载数据）均失败；bootstrap forked 子进程的 `RELAYPATCH_BOOTSTRAP_PID` 缺失/不可解析亦拒绝（exit 125）——这是启动链上最后一个 `getppid()` 回退，`verifiers.py` 中 `RELAYPATCH_CALLER_PID` 与 `_parent_pid` 的 grep 现为 0 命中。另 launcher pipe-monitor 线程：一次检查后读端保持打开，daemon 线程终身阻塞读，任何返回（EOF / 数据）或 `OSError` 即 launcher `os._exit(137)`——PID 1 退出使内核 SIGKILL 整个 namespace；5 秒内未完成读端握手即 `_fail`。验证（生产路径）：修前 8 项测试 7 项 FAIL（run 照常进行 / launcher exit 0 而非 125），唯一通过的是控制项；修后 8 项全部通过。变异：修前运行即变异体；fault seam（`"create"` / `"badfd"` / `"readerror"`，后两者分别发布无效 FD 与目录 FD——目录 FD 读出 `OSError` EISDIR，即真实读错形状）本身即确定性故障注入；控制项修前修后均通过。证据：链接 2 §R12-01；修复前后笔录：链接 5、6。

2. **R12-02 调用方 PID 经每调用闭包传递，不再经全局环境变量**：`_restricted_preexec(expected_parent)` 改为参数化——缺失（`None`）写 `relaypatch-sandbox-setup-failed: no known parent pid (caller pid unavailable); refusing to run` 并 `os._exit(127)`，错配写既有标记并 exit 127，前后 `getppid()` 回退删除；`_popen_sandbox` 以 `preexec_fn=lambda: _restricted_preexec(_expected_parent)` 传递每调用绑定的 `os.getpid()`，`os.environ` 中 `RELAYPATCH_CALLER_PID` 的全部改动/读取删除，grep 现为 0 命中——值活在每调用闭包里，不在共享状态里，并发调用无法互相干扰；bootstrap forked 子进程的 `RELAYPATCH_BOOTSTRAP_PID` 读取路径同法修。验证（生产路径）：修前 5 项测试 4 项 FAIL（缺失/错 pid 被接受、生产 run 未拒绝、并发 monitor 在 `os.environ` 中观测到该变量；修前并发 run 另丢 1 个 run 于 exit 137），唯一通过的是控制项；修后 5 项全部通过。变异：修前运行即变异体；错 pid（`os.getpid() + 1000000`）为错值变异体，必须拒绝且确实拒绝；并发测试的 monitor 在整个测试期间每 1 ms 采样 `os.environ`，为 load-bearing 检测器。证据：链接 2 §R12-02；修复前后笔录：链接 5、6。

3. **R12-03 租约绑定可验证的整个进程树，stale 判定 fail-closed**：launcher 将自身 PID-namespace id 写到 run 目录新文件 `pidns`（`os.readlink("/proc/self/ns/pid")`；实测探针先证：命令 pid 17789，`ns/pid → pid:[4026532458]`，`NSpid: 17789 2`，unshare 父进程在另一 pidns）；`_run_restricted` 传 `RELAYPATCH_PIDNS_FILE` 与 `RELAYPATCH_CMD_TIMEOUT_SECONDS`（沙箱侧超时，调用方死后仍生效），以新 `_wait_for_pidns_file` 等待 pidns 文件（30 s；进程活着而文件不出现、或文件指宿主 PID namespace 即抛 `RelayError` 并杀掉进程），再以新 `_SandboxLease.bind_sandbox_tree(proc.pid, pidns, netns)` 绑定；新增严格 helper：`_pid_alive_strict`（僵尸算死、意外 `OSError` 算未知、永不算死）、`_live_ids_in_proc_strict`（`/proc` 列不出即 `None`）、`_sandbox_tree_alive`（任一进程在记录的 pidns/netns 内、或 bootstrap pid 活着即活；仅当扫描完成且无发现、且有记录的 namespace 时才算死；无标识、扫描失败、或仅知已死的 `sandbox_pid` 时算未知——bootstrap pid 只能证明活、永不能证明死）；`_lease_is_stale` 重写，R11 规则“过期 + 宽限即 stale、不论存活”**已删除**，新规则按序：树可证活 → LIVE，不论过期；调用方活着 + 已绑定树 + 树可证死 → LIVE；调用方活着 + 从未绑定 + 已过 expires+grace → STALE（acquire 层回收）；调用方死 + 树可证死 → STALE；调用方死 + 树未知 + 有记录的 namespace（扫描失败）→ LIVE，不按过期回收；调用方死 + 树未知 + 无 namespace → 仅当记录的 sandbox pid 已死/缺失、且已过 expires、且严格扫描确认无活进程持有该租约身份时才 STALE；调用方存活不可判定 → LIVE。验证（生产路径）：修前 6 项测试 6 项全部 FAIL（租约无 pidns/netns、bootstrap 死而树活时判错、`/proc` 扫描失败时判错、过期而树活时判错、扫描失败时过期租约被重用——后一项初版曾修前假通过：PDEATHSIG 关闭时 bootstrap 在 driver 被杀后仍活、修前 stale 规则遂判 live，且测试进程宽限为默认 300 s 而非 2 s；测试已修正为再杀 bootstrap 及其 unshare 子进程、并将 TTL/宽限置 2 s，重跑修前才真实失败 `60000 == 60000: second acquire reused a live tree's identity on a failed /proc scan`；沙箱侧超时缺失）；修后 6 项全部通过。证据：链接 2 §R12-03；修复前后笔录：链接 5、6。

4. **R12-04 确定性启动窗口死亡测试及存活孤儿身份保护测试**：R11 的 `_caller_death_scenario()` 等受害者 uid 开始执行命令再加 0.5 秒后才 SIGKILL 调用方，其 9/9 通过只证明稳定建立后的调用方死亡处理，不覆盖启动窗口——本轮不用该 dodge。新增 pause seam（仅测试，120 s 上限、每 0.05 s 轮询）：bootstrap 子进程在 `os.unshare(CLONE_NEWUSER)` + setgroups 清空后、写 ready 前服从 `RELAYPATCH_BOOTSTRAP_UNSHARE_PAUSE_FILE`；launcher 在 `_main()` 最开头、PDEATHSIG 之前服从 `RELAYPATCH_LAUNCHER_PAUSE_FILE`；bootstrap 子进程暂停时已有 PDEATHSIG 绑定、调用方死仍杀它，launcher 暂停时尚未绑定 PDEATHSIG（正是测试要点——紧随其后的 parent-death pipe 检查必须拒绝它）。R12 driver 在子进程中跑真实 `_run_restricted_simple`，另 `acquire-only` 模式供 fork 前杀点用。kill-asap 循环（20 迭代，bootstrap 一出现即杀，无 wait-for-stable）仅为概率性佐证，不是证明；证明是 pause-seam 测试。验证（生产路径）：修前 6 项测试中 4 项为 setup 失败（pause seam 在 R11 产品中不存在，30 s 内无 pause 文件），kill-asap 循环修前 0/20 孤儿（~3% 单次率下 P(0 in 20) ≈ 54%，系运气、非证明），fork 前杀点修前已 fail-closed（确定性覆盖、非修复演示）；修后 6 项全部通过。变异：两项 `..._without_pdeathsig_leaves_orphan` 变异体修后 PASS 的断言是 PDEATHSIG 关闭时孤儿**确实出现**——即机制 load-bearing，去掉它、测试对象（启动窗口调用方死后仍存活的命令）即出现；修前二者因 setup 缺失而失败，故（机制测试通过 + 变异测试通过）合起来才是完整论证，缺一不可。证据：链接 2 §R12-04；修复前后笔录：链接 5、6。

25 项 R12 新测试（全在 `ExecutionSafetyTests` 内）：修前笔录 `Ran 25 tests in 295.044s — FAILED (failures=21)`，修后笔录 `Ran 25 tests in 129.708s — OK`（链接 5、6、7）。修后验证中另发现一处事故并已修：`_run_restricted` 的沙箱探针是真实 bootstrap，`_popen_sandbox` 把模块全局 `_SANDBOX_CALLER_PID_FAULT` 也用于探针，致 seam 置位时探针自身 bootstrap 拒绝（证据 §“probe poisoned by the fault seams”，有最小复现与修复记录）。

两轮 fix-up（Worker A3 / 协调员 / Worker D2）：第一轮 standalone fix-up（链接 3）仅测试侧修复，`verifiers.py` 未动，standalone 连续两次 `Ran 82, OK (skipped=1)`，全量 `Ran 361 in 181.562s, OK (skipped=2)`，验证器 20/20，无 GPT 依赖的断言被削弱。第二轮 fix-up round 2（链接 4 + 13 份 `r12_fixup2_*.txt` transcript，均已上传 Drive）：Worker D 验收 run 19 全量套件 `Ran 361 tests in 182.394s, FAILED (failures=4, skipped=2)`（链接 8，历史记录保留）；四项失败逐项修复——`_acquire_expected_identity` 重试、guarded renewal wrapper、`_r12_victim_diag` + liveness pre-check、`_r12_pid_diag`，以及产品改动 `_scan_entry_is_gone` + 三处残留扫描点的 ENOENT 容忍（仅容忍可证已消失的条目：ENOENT **且** `os.access` 当下证明不存在，其余一律拒绝）；新回归一项 `test_residual_scan_tolerates_vanished_entry`（有意不用 `r12` 前缀，故 `test_r12_*` 计数仍 25）；套件总数现 **362**。最终树上全量套件连续四次绿（`Ran 362`，168.788 s / 168.836 s / 171.535 s / 170.797 s，均为 OK (skipped=2)），standalone 连续两次绿（`Ran 83`，159.868 s / 159.241 s，OK (skipped=1)）；争用全量（后台沙箱持有 uid 60000）`Ran 362 in 218.051s, OK (skipped=2)`；验证器 20/20；R12-01–R12-04 机制代码未动。

新发行候选 wheel（167,140 B，SHA256 `e582eb23ffafa9a56766ec6dfe63136068898227b5de14ab81eb8598d580f9d3`，41 条目）：干净环境验收 12/12 离线步骤通过，第 13 步免除（未跑）；核心负例 10/10；secrets 重扫 0 真命中；验证器 20/20；全量套件 **Ran 362 in 174.518s, OK (skipped=2)**，standalone `ExecutionSafetyTests` **Ran 83 in 162.036s, OK (skipped=1)**（D2 各跑一次，非四次重复证明，见下局限）；打包文件与磁盘逐字节一致（`verifiers.py` `2969122b…`、`report.py` `9463bdd5…`、`report.html` `1fd5393f…`，INCONCLUSIVE，无 `verdict PASS`）；适配器 5/5 与 R11 wheel 一致（P1-R5-02 免除链再核）；R12 vs R11 全 wheel 仅 2 条目不同（`verifiers.py` + `RECORD`）。验收报告：链接 12；候选 wheel：链接 13；新 manifest：链接 18（`017b91d0…`，freeze 表中 `review_package.md` 一项已由同步工作员更新为 R12 一节后的新哈希 `4fd76bad…`，其余 freeze 项不动）。R11 wheel（`ab753a97…`）现标注 SUPERSEDED；W14 两份 `a0c54013…` 未动。正式 live3 结论仍为 INCONCLUSIVE。

R12-05 文档同步（Worker B / Worker C，纯文档）：`release_decision.md` 顶部加 `## R12 补记`（链接 21，47,645 B，SHA256 `15f8adc83f7cd114ea7118a23771cbad146f9315a53dba700c15f3fae4762298`），逐项同步 R11 更新中保留的 R10 时代旧事实（无 `-i`、IPC OPEN、租约目录仍在 tempdir、没有 PDEATHSIG）；R11 更新、R10 及以前章节原文不动；只改措辞，不关闭 P1-R8-02，不改变 R10/R11 `FINAL_VERDICT: FAIL`，不改变 GitHub 公开上传 NOT APPROVED；R11 wheel 仍为 provisional release candidate。

如实说明的局限（未淡化）：(1) **wheel 构建不保证字节一致**：同树连建 3 次得 3 个不同哈希（验收构建 `e582eb23…`、中间构建 `34ba8681…`、确定性探针 `53f7bf8f…`，均为 167,140 B / 41 条目）；候选以验收脚本实际构建并安装的 `e582eb23…` 为准，见验收 §9.2。(2) **D 的 run 19 全量套件曾 FAILED（4 失败）→ fix-up round 2 修复 → D2 重建后套件绿**：run 19（`Ran 361, FAILED (failures=4, skipped=2)`）的记录完整保留在验收 §5.2 与 §8（“not a green-suite acceptance”）；fix-up round 2 的四项修复与四次连续全绿见验收 §9 与链接 4；D2 的全量与 standalone 各跑一次（非四次重复证明）。(3) **kill-asap 15 s bound 仍是判断值**：fix-up round 2 的 standalone #2 中 `test_r12_kill_asap_loop_no_orphans` 在第 14 次迭代超时（树进程在 15 s 等待后仍活）；D2 本轮 standalone 一次绿。一次绿不是 bound 安全的证明；bound 本身未改，诊断已加（下次复现可归因）。(4) **Failure 4 的 OOM 机制仍未证实**：受害者早死现已可诊断（exit 码、stderr、失败点空闲内存），但 fix-up round 2 验证跑与 D2 跑中均无复现，诊断尚未在真实失败上触发；`dmesg` 仍受限。(5) **`verifiers.py` 中 "whole tree" 共 3 处，均为描述 R12-03 租约绑定到整个进程树的注释**（:847、:1793、:4081），是裁决本身要求的真陈述，不是已被证伪的旧 "whole-tree termination" 主张——已核对，不是问题，写明以免误判。`test_recovery.py` 中 0 处。(6) 12/12 离线验收 + 第 13 步免除（未跑，无 fresh live run）；Python 3.11 与 Windows 仍未测；W11 整体仍 NOT CLOSED（待本轮裁定）；本机 kuid-131072 实测 + 对 GPT kuid-0 宿主的构造论证，未做字面真 root 运行；无 per-run cgroup `pids.max`；租约启动窗口之外的剩余局限见验收 §9.8 与修复证据 §Limitations。

送审问题：
1. P1-R8-02 是否关闭（租约生命周期 fail-closed 四项 R12-01–R12-04：parent-death pipe 全部 fail-closed、调用方 PID 每调用闭包传递、租约绑定可验证的整个进程树 + stale fail-closed、确定性启动窗口死亡测试；R12-05 文档同步；25 项新测试修复前后笔录如上；剩余局限如上，是否足以关闭该阻断）？
2. 新 wheel（`e582eb23…`，167,140 B）是否可作发行候选（12/12 离线 + 第 13 步免除）？

请裁决：FINAL_VERDICT: PASS 或 FAIL，并逐项回答上述两个问题。这是同一新对话第 2 轮（共 5 轮）；只有 FINAL_VERDICT: PASS 才上传 GitHub 公开库。

请使用谷歌云盘以及任何需要的插件，如果有了的话就算了。

## Drive 链接（30 条，发送前主聊在云端浏览器逐个点开核对）

> 链接为 Drive 连接器返回的 `webViewLink` 原值。全量核对：Drive 目录 228 个文件，228 行 = 227 MATCH + 1 自指行（`r12_final_compare.json` 自身，其 SHA 无法写入本文，见底表 verification.self），见链接 26。表内 SHA256 前 12 位已与磁盘逐项核对一致，全部为定稿版 SHA（本表在所有文件定稿后写成，写完再逐项复核；无快照版 SHA、无脚注补救）。

| # | 文件 | Drive 链接 | 磁盘 SHA256（前 12 位） |
|---|---|---|---|
| 1 | 归档目录 RelayPatch-R1-R2-evidence | https://drive.google.com/drive/folders/1O3wiWVKj9RhyGD19lyElv6quroHVuL0j | `—` |
| 2 | p1_r8_02_lease_failclosed_fix.md（P1-R8-02 租约生命周期 fail-closed 修复证据） | https://docs.google.com/document/d/1KpbOWNdWgGDT0luFVDXN_2kM16m1aIl3/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `e4c197b7dcf1…` |
| 3 | r12_standalone_fixup.md（第一轮 standalone fix-up） | https://docs.google.com/document/d/15oqaanUNLvvJsE9FiRvGWzLQTzxtq9IY/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `21cbc407ffac…` |
| 4 | r12_fixup2.md（第二轮 fix-up round 2） | https://docs.google.com/document/d/1UozHQ3Lx9IcWE7qI5Di4SxKDEFM9ZQnr/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `a311512393a1…` |
| 5 | r12_prefix_transcript.txt（R12 25 项新测试修前笔录） | https://drive.google.com/file/d/1Z5NEvK0ef1SblXICziOsEZ_0UdehZQ4n/view?usp=drivesdk | `0c857d6493ad…` |
| 6 | r12_postfix_transcript.txt（R12 25 项新测试修后笔录） | https://drive.google.com/file/d/1aW4AD2AM2IePi01RlJ3noHfCAEhl7b2N/view?usp=drivesdk | `daf29c82692c…` |
| 7 | r12_full_suite_transcript.txt（修后全量套件笔录） | https://drive.google.com/file/d/1uloh3N6MBDQXEVSlUMHMTl50Wde9OoVK/view?usp=drivesdk | `8523bacbd8f1…` |
| 8 | r12_acceptance_suite_final.txt（验收 run 19 全量笔录，4 失败） | https://drive.google.com/file/d/1-BqYYi67kTmnMLZtAUfuSFJ6GW9Rlw7A/view?usp=drivesdk | `051fbc8b30d7…` |
| 9 | r12_d2_full_suite.txt（D2 重建后全量笔录） | https://drive.google.com/file/d/1uI7t5-drQAL7FIRqYDNYF_OTmIoF40uC/view?usp=drivesdk | `fe8812e1e58b…` |
| 10 | r12_d2_standalone.txt（D2 重建后 standalone 笔录） | https://drive.google.com/file/d/1ODwL3_9Y3T_0dRSY9tH_muapC7mn8WXA/view?usp=drivesdk | `edfc2fe9ee76…` |
| 11 | r12_coordinator_final_suite2.txt（协调员最终全量笔录） | https://drive.google.com/file/d/1UFQ5WaaW0qlmNJNRQwDxzhB8cTck0gsj/view?usp=drivesdk | `f67c53e8bba0…` |
| 12 | release_acceptance.md（R12 验收） | https://docs.google.com/document/d/1H4Mr36SdTb-VmcOSwuB5VQRFasl19-f7/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `7f8372b12369…` |
| 13 | R12 wheel（167,140 B） | https://drive.google.com/file/d/1XTP-1gMjlcH3uZfx-WkNj_d0uZph-Vfd/view?usp=drivesdk | `e582eb23ffaf…` |
| 14 | R12 install_matrix.json | https://drive.google.com/file/d/1hunmc0ifAj6Bblfo4RXY8FxawpdMVUZX/view?usp=drivesdk | `0042e8ee56bd…` |
| 15 | R12 negative_cases.json | https://drive.google.com/file/d/1pMnAXpnUw-CzoosK--BjurcqZmi3695H/view?usp=drivesdk | `e16172717a9e…` |
| 16 | R12 config_check.json | https://drive.google.com/file/d/1VTrweck5pYQkMsswR0yTJJcD_BMk2EIi/view?usp=drivesdk | `3ed9fe4cc1e3…` |
| 17 | R12 savings_sweep.json | https://drive.google.com/file/d/1Kw00hmEz_AMJUh_kGhMIPUI_ReOXIKq-/view?usp=drivesdk | `5a000668d8b2…` |
| 18 | R12 manifest.json | https://drive.google.com/file/d/1uQ3oqpVF4o_5c05wlc7O5myr8l2Yz6KY/view?usp=drivesdk | `017b91d06e97…` |
| 19 | verifiers.py | https://drive.google.com/file/d/1RTm8NrRnZFzKwzbDgc7WJjS9IziQP1J6/view?usp=drivesdk | `2969122b21de…` |
| 20 | test_recovery.py | https://drive.google.com/file/d/1xtg_z_V2p5dQbC-QYGV-DY3pMXoyyvRG/view?usp=drivesdk | `e2666b7cff13…` |
| 21 | release_decision.md | https://docs.google.com/document/d/1vkvmRPpJon7zhD3danjIfQMje54dmdN0/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `15f8adc83f7c…` |
| 22 | package-check.json | https://drive.google.com/file/d/1ajFpHUfj87E1RfeKrpx0mYODpY5P_Z_S/view?usp=drivesdk | `e8ac73ddd804…` |
| 23 | review_package.md（R12 一节已加） | https://docs.google.com/document/d/1NSXkUo4DWJjwS20kFKCQBkF6CPOk4i2C/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `4fd76bad9ce9…` |
| 24 | r5_evidence_index.md（总清单，§13 为 R12 一节） | https://docs.google.com/document/d/1aEg9-jI1Vtel5-SZ_pDKcKtkPGmcqWq7/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `3ec1666388c2…` |
| 25 | progress.json | https://drive.google.com/file/d/1CjK5tU6r1RxrHoh7obkVkjbgMvpJtV5w/view?usp=drivesdk | `ed0674fd420a…` |
| 26 | R12 drive_sha_check.md（全量核对表，228 行 = 227 MATCH + 1 自指行） | https://docs.google.com/document/d/1NXU6BeQm84yuKR1uFymGDQ2_groiFTTN/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `dfa16a5d8bff…` |
| 27 | gpt_r11_verdict.md（R11 裁决原文，FINAL_VERDICT: FAIL） | https://docs.google.com/document/d/1tQryWEww30HsZXliXlXneH2aC-JxWJYh/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `bee94b99c6ac…` |
| 28 | live_probe_exemption.md（R6，P1-R5-02 免除证据，R12 仍沿用） | https://docs.google.com/document/d/1SS-0xXIo0yadUzODjtkP5MPK5wrFu5s7/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `5a7f0dd2f701…` |
| 29 | validate_report.py（验证器，20/20） | https://drive.google.com/file/d/1TjXLczxQw15AGWDffNZkoNTIQ30cdxWL/view?usp=drivesdk | `3dd5bd6e780d…` |
| 30 | report_validation.json | https://drive.google.com/file/d/1Jdw9z5DuX_XdFH-j8o4JvTN7MmUmMnre/view?usp=drivesdk | `3e61b3cc2d01…` |

> Dated 注记（Worker E，2026-11-30）：本表不含 `tasks/NEXT_ACTION.md` 与 `artifacts/R12/r12_final_compare.json`。二者与本发送稿互为引用、无法同批定稿——NEXT_ACTION.md 的 R12 同步节须引用本发送稿的 SHA（见 `tasks/NEXT_ACTION.md` R12 同步节），而底表自身的最终 SHA 无法写入其自身行内（见底表 verification.self）；故不在表内列出，不留快照版 SHA、不留脚注补救。二者的最终 SHA 见总清单 §13（链接 24）与底表 verification 小节；底表可经链接 26（核对表）所附 Drive ID 到达。NEXT_ACTION.md 的最终 SHA 亦见底表 verification 小节的 post_recheck_updates 记录。

## 发送前检查清单（主聊）

- [ ] 同一新 ChatGPT 对话，第 2 轮（共 5 轮；R11 用第 1 轮，不得另开对话）；模型 GPT-6.2；档位当场核对 "6 Extra High"（看菜单文字确认）。
- [ ] 云端浏览器（browser: "cloud"），不要用 Sam 的 Chrome 扩展浏览器。
- [ ] 上表 30 条链接逐个点开核对（尤其 2/3/4 三份修复证据、5–7 三份笔录、13 新 wheel、26 全量核对表）。
- [ ] 消息一次粘贴；每条消息末尾加“请使用谷歌云盘以及任何需要的插件，如果有了的话就算了。”。
- [ ] 只有消息真正发出、GPT 回复取回后才算送达；任务被接受不算已发。
- [ ] 只有 FINAL_VERDICT: PASS 才上传 GitHub 公开库；FAIL 则不上传。这是同一新对话第 2 轮。
