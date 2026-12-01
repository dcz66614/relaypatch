# RelayPatch R13 — 同一新对话发送稿（只存磁盘，不上传 Drive）

- 工作员：Worker E（同步 + R13 发送稿），2026-11-30。
- **这是同一新 ChatGPT 对话的第 3 轮（共 5 轮；R11 用第 1 轮，R12 用第 2 轮）。对话：https://chatgpt.com/g/g-p-6ade5013e8ec8191b55dca46c27772e1-agent-project-automatic/c/6b0c8314-98dc-83ed-846e-89dd9392708e**
- 模型：**GPT-6.2**；档位当场核对 **"6 Extra High"**（由主聊定夺，发送前在模型菜单上看文字确认）。
- 每条消息末尾加：**请使用谷歌云盘以及任何需要的插件，如果有了的话就算了。**
- 发送方式：**一次粘贴**，正文只写要点与 Drive 链接、附件为主；主聊须在云端浏览器逐个点开核对以下 **30 条 Drive 链接**（含归档目录链接 1 条）。
- **只有 FINAL_VERDICT: PASS 才上传 GitHub 公开库。**FAIL 则不上传，按裁决返工。**这是同一新对话第 3 轮（共 5 轮）。**

## 给 GPT 的消息正文（一次粘贴，含 Drive 链接）

RelayPatch R13 终审提交（同一新对话第 3 轮，共 5 轮；R12 在第 2 轮 FAIL）。

R12 裁决 FINAL_VERDICT: FAIL（2026-11-30 00:47 GMT 发送，同一新对话第 2/5 轮，GPT 工作 13 分 15 秒，30 个 Drive 链接全部打开成功；裁决原文见链接 22）。接受的：R12-01 parent-death pipe 全部 fail-closed ACCEPTED、R12-02 调用方 PID 每调用闭包传递 ACCEPTED、R12-04 确定性启动窗口死亡测试 ACCEPTED、R12-05 文档同步 ACCEPTED、IPC 与残留扫描沿用 CLOSED；R12 wheel 为 provisional release candidate；正式 live3 结论仍 INCONCLUSIVE；P0 0。唯一阻断：P1-R8-02 仍 OPEN——两处 fail-open 均在 R12-03，由 GPT 用最终 wheel（`e582eb23…`，167,140 B）实际复现：(1) 旧格式 R11 租约（无 pidns/netns）+ bootstrap 已死时 `_sandbox_tree_alive()` 返 False，`_lease_is_stale()` 直接判 STALE，既不查过期也不查 UID 是否仍有人用（活着的 UID 60000 进程也没阻止回收），与修复报告自己写的“仅知已死的 sandbox_pid 算未知”矛盾；(2) namespace symlink 读取 OSError 一律 continue，UID/GID 严格扫描同样跳过单条目读取错误，注入 EACCES 后仍判 STALE（R12 的测试只注了 `os.listdir("/proc")` 失败，没覆盖单 PID 失败）。R13 返工只修租约判定（R13-01–R13-06），不重做已通过模块（R12-01、R12-02、R12-04、IPC、残留扫描不重做；不加 TTL、不加轮询代替逻辑修复），全部离线完成、零模型调用：

1. **R13-01 无 namespace 信息、bootstrap 已死时不得返回 False**：修前 `_sandbox_tree_alive()` 的无 namespace 分支返回 `_pid_alive_strict(sandbox_pid)` 即 False，随后 `_lease_is_stale()` 的 `if tree_alive is False` 分支直接判 STALE。修后：活 bootstrap → `True`；死 / 不可判定 / 缺失 → `None`（未知，永不返 False）；`_lease_is_stale()` 本身未改逻辑，只在 `if tree_alive is False:` 分支上加注释——False 现在只能来自已绑定租约的完整扫描，该分支不可能再回收 R11 格式租约。未绑定租约的未知树状态沿用已有的 fail-closed 路径：caller 死 + 未过期 → LIVE；caller 死 + 已过期 → 须经 `_lease_identity_holder_dead()`（严格 UID/GID 扫描）证明无人持有才 STALE。验证：新测试 `test_r13_no_namespace_dead_bootstrap_is_unknown_not_dead`（无 namespace + 死 bootstrap → `None`；无 `sandbox_pid` → `None`；活 bootstrap → `True`；已绑定 + 完整扫描无成员 + 死 bootstrap → `False`，回收路径必须保留；未过期 R11 租约 → LIVE；已过期且无持有者 → STALE），修前 FAIL、修后通过。证据：链接 2 §一 R13-01；修复前后笔录：链接 3、4。

2. **R13-02 namespace symlink 读取错误时 fail-closed，带 NSpid 深度规则**：修前 `except OSError: continue`，所有 OSError 都当可跳过。修后新增 `_nspid_depth()` 与 `_proc_ns_member()`：读得到 → 直接比对；读不到且 `_scan_entry_is_gone()` 证明条目已消失（ENOENT 且当下不存在，R12 fix-up round 2 原则）→ 不是成员，跳过；否则读该进程的 `NSpid:` 深度——记录的 namespace 是调用者 namespace 的子 namespace，成员比调用者多一层，深度不大于调用者的进程证明不在记录的 pidns 内 → 不是成员，跳过；嵌套的（深度更大）、或 NSpid 读不到的 → 返回 `None`（未知），调用方判 LIVE。对 netns 用同一条规则；另加退化守卫：记录的 pidns 就是调用者自己的 pidns 时直接返回 `True`。为什么不是“所有 OSError 一律返回 None”：按字面修会在本机上把已绑定租约变成永不回收——实测本机宿主运行时进程（`bash`、`hatch`、`hatch-execd`，位于祖先用户 namespace）对 root 也返回 EACCES 且常驻；字面修会使 R12 自己的对照用例（bogus namespace + 死 bootstrap 须判 STALE）与 R11 的 `test_caller_death_kills_sandbox_tree_and_frees_lease` 全部失败，本轮已用探针验证，字面修下 bogus-namespace 用例返回 `None` 而非 `False`。NSpid 深度规则是区分两者的唯一内核级依据：外来宿主进程深度为 1（与调用者同层），真正成员深度为 2；GPT 注入的成员进程深度同样为 2，会被判未知（新测试用真实子 pidns 覆盖这一点）。验证：3 个 readlink 注入测试 `test_r13_namespace_readlink_{eacces,eperm,eio}_fails_closed`（真实子 pidns，成员 NSpid 深度 2；对照：扫描报活、租约 LIVE；注入：补丁 `os.readlink`，对所有 `/proc/<pid>/ns/{pid,net}` 抛指定 errno → 须判 `None` / LIVE；EIO 用例另折叠一条“可证明已消失”守卫），修前 FAIL（逐字：`AssertionError: False is not None : namespace scan with readlink errno 13 returned a verdict instead of unknown`）、修后通过。证据：链接 2 §一 R13-02、§六.1–2；修复前后笔录：链接 3、4。

3. **R13-03 严格 UID/GID 扫描遇单条目读取失败返回未知**：修前文档字符串明写 "Unreadable per-process entries are still skipped."，实现 `except (OSError, ValueError): continue`。修后：单条目读取失败（EACCES、EPERM、EIO、格式错误的 status）→ 整个扫描返回 `None`（未知），调用方 `_lease_identity_holder_dead()` 将其读作“持有者活着”，不得放行身份重用；唯一例外仍是可证明已消失的条目（ENOENT 且当下不存在）；`ValueError` 同样返回 `None`。只改了 strict 扫描；best-effort 的 `_live_ids_in_proc()`（`_uid_in_use` / `_id_usable` 用，纵深防御门）按原契约仍跳过不可读条目，未动——它返回 `set[int]`，返回 `None` 会破坏调用方。验证：5 个 status 注入测试（Uid：EACCES / EPERM / EIO；Gid：EACCES / EPERM），每个用例 fork 真实持有者（子进程 `setgroups/setgid/setuid(60000)` 后 sleep，`/proc` 可见的真实 uid/gid 60000 持有者）；对照：strict 扫描含 60000、持有者判活、已过期 R11 租约 LIVE；注入：只补丁产品模块的 `open`，对 `/proc/<holder>/status` 抛指定 errno → strict 扫描须为 `None`、持有者须判活、租约须 LIVE。修前 5 例均在注入阶段之前就失败——已过期 R11 租约在 `_lease_is_stale` 的 `tree_alive is False` 分支直接判 STALE（逐字：`AssertionError: True is not false : expired R11 lease went stale while 60000 is held by a live process`，这是 R13-01 的 bug 在同一调用链上的表现）；注入阶段本身的区分由变异测试 C 隔离证明（只把 R13-03 改回 `continue`，其余修复保留，strict 测试在注入断言处失败，逐字：`AssertionError: {0} is not None : strict Uid scan with one status read failing (errno 13) returned a set instead of unknown`——扫描返回了只含 uid 0 的集合，60000 被悄悄漏掉，与 GPT 的观测逐字对应）。修后 5 例全部通过。证据：链接 2 §一 R13-03、§六.3；修复前后笔录：链接 3、4。

4. **R13-04 R11 旧格式租约与存活 UID holder 的生产路径回归**：新增 `test_r13_r11_lease_with_live_uid_holder_blocks_second_acquire`（走真实生产路径：R12 driver 起真实沙箱 run，等租约绑定 pidns 后 SIGKILL driver、再杀 bootstrap 与 unshare 子进程，留下 launcher + 命令作为 uid 60000 的孤儿；将 uid/gid 两份租约重写为真实 R11 格式——只保留 `run_id`、`pid`（已死 driver）、`expires`（now+3600）、`sandbox_pid`（已死 bootstrap）、`renewals`，重写后逐份核对无 `pidns`/`netns` 键；直接断言 `_sandbox_tree_alive() is None` 与两份租约 `_lease_is_stale() is False`；随后移走 worktree、把残留扫描根指向空目录，经真实 `_acquire_sandbox_outer_ids()` 与真实第二轮 `_run_restricted` 各断言一次“不得取得 uid 60000”）。修前失败点（逐字）：`AssertionError: False is not None : R11 lease + dead bootstrap returned dead, not unknown`——与 GPT 的复现完全一致。修后同一测试通过。诚实说明：第二轮 acquire/run 的断言是端到端结果 pin——修前它们也被独立的 `_id_usable` 存活进程检查挡住，真正区分修前/修后的是其上的直接租约判定断言；修后两道门都关着。证据：链接 2 §一 R13-04、§二 Fail-open 1；修复前后笔录：链接 3、4。

5. **R13-05 per-PID readlink / status 的 EACCES、EPERM（及 EIO）故障注入测试**：`test_recovery.py` 新增 8 个测试方法（3 个 readlink + 5 个 status，前缀均为 `test_r13_*`），见上 R13-02、R13-03。注入实现：readlink 注入补丁全局 `os.readlink`（沿用 R12 `test_r12_lease_live_when_proc_scan_fails` 补丁 `os.listdir` 的先例），status 注入只补丁产品模块的 `open` 属性；两者都在 `try/finally` 中恢复。R12 `test_r12_lease_live_when_proc_scan_fails` 只注 `os.listdir("/proc")` 失败的覆盖缺口由此补上。证据：链接 2 §一 R13-05。

10 项 R13 新测试（全在 `ExecutionSafetyTests` 内）：修前笔录 `Ran 10 tests in 32.475s — FAILED (failures=10)`，修后笔录 `Ran 10 tests in 32.643s — OK`（链接 3、4）。变异测试（每次只还原一处修复、跑全部 10 个新测试、随后从保存的修复版副本恢复并逐次核对 SHA256 `36d19af7…`；日志在 `/tmp`，因本任务只允许 artifacts/R13 内写两份笔录 + 证据文件，故变异与全量日志存于 `/tmp`，SHA 见证据 §四）：变异 A（只还原 R13-01 的无 namespace 分支）7 失败——2 个 R13-04 测试 + 5 个 strict 测试；变异 B（只把 R13-02 的 `_proc_ns_member` 改回“不可读即非成员”）3 失败——恰好 3 个 readlink 测试；变异 C（只把 R13-03 的 strict 扫描改回 `continue`）5 失败——恰好 5 个 strict 测试。三处修复各自独立承载、互不掩盖。

全量套件 **Ran 372 tests in 205.505s — OK (skipped=2)**（Worker A；372 = R12 的 362 + 新增 10），standalone `ExecutionSafetyTests` **Ran 93 tests in 189.905s — OK (skipped=1)**（93 = R12 的 83 + 新增 10），0 个 `FAIL:` 行；Worker D 独立重跑核对一致：全量 **Ran 372 in 209.182s, OK (skipped=2)**，standalone **Ran 93 in 192.456s, OK (skipped=1)**（D 各跑一次；D 笔录：链接 5、6）。验证器 **20/20 通过**。R12-01、R12-02、R12-04、IPC、残留扫描已有的通过区域全部保留（裁决 §四验收 6 条逐条对照见验收 §6，全部满足；链接 7）。

新发行候选 wheel（168,941 B，SHA256 `0cd6455883ccc677b1d79a9f00145eb5ea27398f084a73f8109bcf5c5c766b9d`，41 条目）：干净环境验收 12/12 离线步骤通过，第 13 步免除（未跑）；核心负例 10/10；secrets 重扫 0 真命中；验证器 20/20；打包文件与磁盘逐字节一致（`verifiers.py` `36d19af7…`、`report.py` `9463bdd5…`、`report.html` `1fd5393f…`，INCONCLUSIVE，无 `verdict PASS`）；适配器 5/5 与 R12 wheel 一致（P1-R5-02 免除链再核，R13 适配器亦与 W14 探针通过版逐字节一致）；R13 vs R12 全 wheel 仅 2 条目不同（`verifiers.py` + `RECORD`）。验收报告：链接 7；候选 wheel：链接 8；新 manifest：链接 9（`0dcf5e5a…`；其 freeze 表中 `review_package.md` 一项为更新前的 `4fd76bad…`——同步工作员更新 `review_package.md` 后未改 manifest，因 manifest 为 Worker D 已定稿文件、不在同步权限内；`review_package.md` 的新哈希以磁盘与 Drive 核对为准，见链接 18 与核对表链接 21，manifest 的该项已过期、不得据此核对 `review_package.md`）。R12 wheel（`e582eb23…`）现标注 SUPERSEDED；W14 两份 `a0c54013…` 未动。正式 live3 结论仍为 INCONCLUSIVE。

如实说明的局限（未淡化）：(1) **wheel 构建不保证字节一致**：同树重建不保证逐字节一致（R12 的教训，沿用）；候选以验收脚本实际构建并安装的 `0cd64558…` 为准，不以“重建比对”定义。(2) **R13-02 netns 跳过的依据比 pidns 弱一档**：pidns 的 NSpid 深度证明是内核级事实；netns 侧对同一进程的跳过依赖产品不变量（一次 unshare 同时进入两个 namespace，没有只进其一的路径）+ 可读性论证（外来进程无本方 CAP_SYS_ADMIN，不可能 setns 进入）。若未来有产品路径把进程单独放入记录的 netns，该进程可能被漏判。缓解：R13-02 测试覆盖的是 pidns（GPT 复现的也是 pidns）；netns-only 租约在产品中不存在，其读取失败仍严格返回未知。(3) **NSpid 深度规则假设记录的 pidns 是调用者 pidns 的严格子 namespace**：对 `bind_sandbox_tree` 记录的沙箱 namespace 成立；退化情形（记录的即调用者自己的 pidns）由提前返回 `True` 守卫。若调用者本身已在多层嵌套 pidns 中运行，规则按相对深度计算，仍成立；但未在该环境下实测。(4) **best-effort 扫描未改**：`_live_ids_in_proc()`（`_uid_in_use` / `_id_usable` 用）仍跳过不可读条目——它是纵深防御门，不是租约 stale 门。后果：一个从未立过租约、且其持有者 status 恰好不可读的新身份，理论上可能被 acquire 选中；一旦立租约，strict 门会接管。属 R12 已有行为，本轮未动。(5) **fail-closed 的可用性代价**：`/proc` 持续不可读（严格扫描或 ns 扫描返回 `None`）会使相关身份一直 LIVE，直到宿主重启或 `/proc` 恢复——与 R12 的 listdir 规则同一取舍。本机实测的常驻外来进程不触发它（深度规则已覆盖），但极端 `/proc` 故障仍会。(6) **live3 仍 INCONCLUSIVE**：成本完整性为 PASS 的必要条件，未满足（410 次未知费用运行）；本轮验收不改变它。(7) **W11 整体仍 NOT CLOSED**：P1-R8-02 六项返工已做（待本轮裁定），但 W11 全部执行安全性质仍待本轮裁定；`release_decision.md` 仍写 NOT CLOSED（本轮无文档同步任务，`release_decision.md` 未动）。(8) **Python 3.11 与 Windows 仍未测**：验收只在 Linux x86_64 + Python 3.12.3 上跑。(9) **单次绿跑不证明 R12 flake 模式已消除**：R12 的表显示同一树有时过、有时失败（负载相关）；本轮 D 的两次绿跑（全量 + standalone 各一次）与 flake 不存在一致，不是证明；R12 的失败模式（uid 跳过 `60001 != 60000`、残留扫描 TOCTOU 拒绝已消失 run 目录、内存压力下受害者早死）仍是本 VM 已知的负载相关行为；本轮跑时空闲内存 142–229 MB。另已知既存 OOM flake `test_r12_concurrent_runs_never_publish_caller_pid_env`（8 个并发沙箱超本 VM 内存，1–2 个被 SIGKILL exit 137）本轮通过，但峰值上限并未消失。(10) **kill-asap 15 s bound 仍是判断值；OOM 机制仍未证实**（R12 遗留，未动）。(11) **`verifiers.py` 中 "whole tree" 共 3 处（空格分隔），均为描述 R12-03 租约绑定到整个进程树的注释**，是裁决本身要求的真陈述，不是已被证伪的旧 "whole-tree termination" 主张——已核对（`whole-tree` / `whole_tree` / `完整终止` 均为 0），不是问题，写明以免误判。`test_recovery.py` 中 0 处。(12) **12/12 离线验收 + 第 13 步免除（未跑）**：R13 未跑任何 live probe；第 13 步的覆盖来自适配器逐字节一致性免除（R6-03，R13 再核 5/5 一致），不是一次新的 live 运行。若终审要求新 wheel 本身的一次 fresh live run，仍需授权与密钥，属主聊 / Sam 定夺。

送审问题：
1. P1-R8-02 是否关闭（租约判定 fail-open 两项 R13-01–R13-06：无 namespace + 死 bootstrap 为未知、namespace symlink 读取错误 fail-closed（NSpid 深度规则）、严格 UID/GID 扫描单条目读取失败返回未知、R11 旧格式租约 + 存活 UID holder 生产路径回归、per-PID readlink / status EACCES、EPERM 故障注入测试、新 wheel 与独立审查；10 项新测试修复前后笔录如上；剩余局限如上，是否足以关闭该阻断）？
2. 新 wheel（`0cd64558…`，168,941 B）是否可作发行候选（12/12 离线 + 第 13 步免除）？

请裁决：FINAL_VERDICT: PASS 或 FAIL，并逐项回答上述两个问题。这是同一新对话第 3 轮（共 5 轮）；只有 FINAL_VERDICT: PASS 才上传 GitHub 公开库。

请使用谷歌云盘以及任何需要的插件，如果有了的话就算了。

## Drive 链接（30 条，发送前主聊在云端浏览器逐个点开核对）

> 链接为 Drive 连接器返回的 `webViewLink` 原值。全量核对：Drive 目录 243 个文件，243 行 = 242 MATCH + 1 自指行（`r13_final_compare.json` 自身，其 SHA 无法写入本文，见底表 verification.self），见链接 21。表内 SHA256 前 12 位已与磁盘逐项核对一致，全部为定稿版 SHA（本表在所有文件定稿后写成，写完再逐项复核；无快照版 SHA、无脚注补救）。

| # | 文件 | Drive 链接 | 磁盘 SHA256（前 12 位） |
|---|---|---|---|
| 1 | 归档目录 RelayPatch-R1-R2-evidence | https://drive.google.com/drive/folders/1O3wiWVKj9RhyGD19lyElv6quroHVuL0j | `—` |
| 2 | p1_r8_02_lease_judgment_fix.md（P1-R8-02 租约判定 fail-open 修复证据） | https://docs.google.com/document/d/1nJMhtFdgE91W8lmTuRWTPQ6SL0Ov7Gz2/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `8ed71609c3ae…` |
| 3 | r13_prefix_transcript.txt（R13 10 项新测试修前笔录） | https://drive.google.com/file/d/1qrYa55TgqER_EYOByU-aaZ6AXE5ybaMB/view?usp=drivesdk | `4f5d35092fee…` |
| 4 | r13_postfix_transcript.txt（R13 10 项新测试修后笔录） | https://drive.google.com/file/d/1BB8YOxLnWC-rA24MCU23pPn7lraM8IbK/view?usp=drivesdk | `152f98d678e1…` |
| 5 | r13_d_full_suite.txt（D 重建后全量笔录） | https://drive.google.com/file/d/1R9cgEWAIwBkd8T-GL-VlAN6iH_LDQb6_/view?usp=drivesdk | `9ed81f08d6fb…` |
| 6 | r13_d_standalone.txt（D 重建后 standalone 笔录） | https://drive.google.com/file/d/1Az0WiWV2UPvrcZSSnjvxKEGQxvJ2mBKl/view?usp=drivesdk | `5034f913c07f…` |
| 7 | release_acceptance.md（R13 验收） | https://docs.google.com/document/d/1CbRu8FPDmkEl9qnyK5An8VzdEehFFwjw/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `125911d9e9e9…` |
| 8 | R13 wheel（168,941 B） | https://drive.google.com/file/d/17b-SUeOzjMHz6OL5eyhLlbDll75QPaY6/view?usp=drivesdk | `0cd6455883cc…` |
| 9 | R13 manifest.json | https://drive.google.com/file/d/1my256qGKo1c-GR4e3VkjecI1U4wxBhK5/view?usp=drivesdk | `0dcf5e5a0fca…` |
| 10 | R13 install_matrix.json | https://drive.google.com/file/d/16gIT_n0JbNJpC0Hsmhx_sySwgMbDi-AK/view?usp=drivesdk | `5aaeb356d48c…` |
| 11 | R13 negative_cases.json | https://drive.google.com/file/d/1uC0_OQbYKOPeYQnJPZSL1NRxzgGk5wT6/view?usp=drivesdk | `e16172717a9e…` |
| 12 | R13 config_check.json | https://drive.google.com/file/d/1hypr0-M1WUWWZ2yt05KWDmctjootpmNB/view?usp=drivesdk | `3ed9fe4cc1e3…` |
| 13 | R13 savings_sweep.json | https://drive.google.com/file/d/1DJJr-AECw3k4NwrmKH30KeraFKzpcQ-u/view?usp=drivesdk | `5a000668d8b2…` |
| 14 | verifiers.py | https://drive.google.com/file/d/1RTm8NrRnZFzKwzbDgc7WJjS9IziQP1J6/view?usp=drivesdk | `36d19af7acf8…` |
| 15 | test_recovery.py | https://drive.google.com/file/d/1xtg_z_V2p5dQbC-QYGV-DY3pMXoyyvRG/view?usp=drivesdk | `94b6d9b72a7a…` |
| 16 | package-check.json | https://drive.google.com/file/d/1ajFpHUfj87E1RfeKrpx0mYODpY5P_Z_S/view?usp=drivesdk | `703e70881f32…` |
| 17 | release_decision.md | https://docs.google.com/document/d/1vkvmRPpJon7zhD3danjIfQMje54dmdN0/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `15f8adc83f7c…` |
| 18 | review_package.md（R13 一节已加） | https://docs.google.com/document/d/1NSXkUo4DWJjwS20kFKCQBkF6CPOk4i2C/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `ea20cf0d47af…` |
| 19 | r5_evidence_index.md（总清单，§14 为 R13 一节） | https://docs.google.com/document/d/1aEg9-jI1Vtel5-SZ_pDKcKtkPGmcqWq7/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `9a1ad7bc9438…` |
| 20 | progress.json | https://drive.google.com/file/d/1CjK5tU6r1RxrHoh7obkVkjbgMvpJtV5w/view?usp=drivesdk | `4a606ae0f78b…` |
| 21 | R13 drive_sha_check.md（全量核对表，243 行 = 242 MATCH + 1 自指行） | https://docs.google.com/document/d/1uxLujZDa9SBbfLn98sU81GoH63aLPWw1/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `0c872827a5d9…` |
| 22 | gpt_r12_verdict.md（R12 裁决原文，FINAL_VERDICT: FAIL） | https://docs.google.com/document/d/1FCaVattqcDYVTayD56dzAniqEW5WDg1B/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `e564f49b44c2…` |
| 23 | live_probe_exemption.md（R6，P1-R5-02 免除证据，R13 仍沿用） | https://docs.google.com/document/d/1SS-0xXIo0yadUzODjtkP5MPK5wrFu5s7/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `5a7f0dd2f701…` |
| 24 | validate_report.py（验证器，20/20） | https://drive.google.com/file/d/1TjXLczxQw15AGWDffNZkoNTIQ30cdxWL/view?usp=drivesdk | `3dd5bd6e780d…` |
| 25 | report_validation.json | https://drive.google.com/file/d/1Jdw9z5DuX_XdFH-j8o4JvTN7MmUmMnre/view?usp=drivesdk | `3e61b3cc2d01…` |
| 26 | gpt_r11_verdict.md（R11 裁决原文，FINAL_VERDICT: FAIL） | https://docs.google.com/document/d/1tQryWEww30HsZXliXlXneH2aC-JxWJYh/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `bee94b99c6ac…` |
| 27 | R12 wheel（SUPERSEDED，对照用） | https://drive.google.com/file/d/1XTP-1gMjlcH3uZfx-WkNj_d0uZph-Vfd/view?usp=drivesdk | `e582eb23ffaf…` |
| 28 | R12 release_acceptance.md（D2 重建后验收，对照用） | https://docs.google.com/document/d/1H4Mr36SdTb-VmcOSwuB5VQRFasl19-f7/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `7f8372b12369…` |
| 29 | R12 p1_r8_02_lease_failclosed_fix.md（R12-01–R12-04 修复证据，对照用） | https://docs.google.com/document/d/1KpbOWNdWgGDT0luFVDXN_2kM16m1aIl3/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true | `e4c197b7dcf1…` |
| 30 | R12 r12_final_compare.json（R12 全量核对底表，对照用） | https://drive.google.com/file/d/16bstftAqpd3tiEirpxro_BBEiCQlU6bm/view?usp=drivesdk | `752f8b3b765c…` |

> Dated 注记（Worker E，2026-11-30）：本表不含 `tasks/NEXT_ACTION.md` 与 `artifacts/R13/r13_final_compare.json`。二者与本发送稿互为引用、无法同批定稿——NEXT_ACTION.md 的 R13 同步节须引用本发送稿的 SHA（见 `tasks/NEXT_ACTION.md` R13 同步节），而底表自身的最终 SHA 无法写入其自身行内（见底表 verification.self）；故不在表内列出，不留快照版 SHA、不留脚注补救。二者的最终 SHA 见总清单 §14（链接 19）与底表 verification 小节；底表可经链接 21（核对表）所附 Drive ID 到达。NEXT_ACTION.md 的最终 SHA 亦见底表 verification 小节的 post_recheck_updates 记录。

## 发送前检查清单（主聊）

- [ ] 同一新 ChatGPT 对话，第 3 轮（共 5 轮；R11 用第 1 轮，R12 用第 2 轮，不得另开对话）；模型 GPT-6.2；档位当场核对 "6 Extra High"（看菜单文字确认）。
- [ ] 终审发送走新建的 factory-reviews profile（p294313e2e0e7），不再用默认 profile（默认 profile 里 ChatGPT 会话今晚掉了两次，疑似与赏金线 GPT 任务并发顶掉有关）。
- [ ] 云端浏览器（browser: "cloud"），不要用 Sam 的 Chrome 扩展浏览器。
- [ ] 上表 30 条链接逐个点开核对（尤其 2 修复证据、3–6 四份笔录、8 新 wheel、21 全量核对表）。
- [ ] 消息一次粘贴；每条消息末尾加“请使用谷歌云盘以及任何需要的插件，如果有了的话就算了。”。
- [ ] 只有消息真正发出、GPT 回复取回后才算送达；任务被接受不算已发。
- [ ] 只有 FINAL_VERDICT: PASS 才上传 GitHub 公开库；FAIL 则不上传。这是同一新对话第 3 轮。
