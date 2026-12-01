## R15 补记（2026-11-30，Worker A，纯文档）：R15 终审 PASS——P1-R8-02 CLOSED，W11 CLOSED，GitHub 公开上传已获准

- **R15 终审 PASS**（同一新对话第 5/5 轮，本对话最后一轮，2026-11-30 20:05 GMT 发出，GPT-6.2 Extra High，工作 14 分 45 秒，约 20:20 GMT 回复完成；裁决原文 `artifacts/R15/gpt_r15_verdict.md`）：**FINAL_VERDICT: PASS**。**P1-R8-02 CLOSED。W11 整体执行安全合同 CLOSED**（限定的受限执行环境范围，见下）。
- **R15 wheel 正式接受为发行候选**：SHA256 `e0fe7905d60b2512320e820d0b08a44949f1bde90ef264f460e110c436eb8194`，170,474 B，41 条目，不再是 provisional release candidate。
- **GitHub 公开上传已获准**：终审 PASS 即批准公开上传；上传本身由主 agent 另行执行，本文件只记录批准状态。
- **GPT 独立核验**：wheel 身份 / RECORD 40/40 / 打包文件逐字节一致；干净环境安装后 R15 新测试 5/5、R14 测试 13/13；Worker D 全量 390 OK、standalone 111 OK、验证器 20/20、离线 12/12、第 13 步 EXEMPTED — NOT RUN；R14 与 R15 wheel 仅 verifiers.py 与 RECORD 两项不同；Drive 265 文件 264 MATCH + 1 自指行，0 MISMATCH。
- **W11 边界（CLOSED 的范围，不扩大宣称）**：本项目提供的是具有内核网络隔离的受限执行环境，绝不写成“完整 OS 沙箱”。非阻断保留：正式 live3 结论仍 **INCONCLUSIVE**；Python 3.11 / Windows 未测；OOM / kill-asap 边界未证实。
- **本轮改动（Worker A，R15，纯文档）**：本文件顶部加本节；未改源码与测试，未重建 wheel，未改根 `MANIFEST.sha256`，未改冻结的 live3_run.json 与 make_live3_results.py，未改 MEMORY.md。R14 及更早章节原文不动。
- **当前状态：R15 PASS，已批准公开发行。**R15 wheel 为正式发行候选；GitHub 公开上传已获准，待主 agent 执行上传。

# W14 发行决定（R1 发行候选验收，2026-11-28 ~20:5x GMT）

## R14 补记（2026-11-30，Worker B，纯文档）：R13 终审 FAIL 的同步记录

- **R13 终审 FAIL**（同一新对话第 3/5 轮，2026-11-30 16:57 GMT 发出，GPT-6.2 Extra High，工作 11 分 52 秒，~17:09 GMT 回复完成；裁决原文 `artifacts/R13/gpt_r13_verdict.md`，12,339 B，SHA256 `7ae437a6…`）：不批准公开发行。**P1-R8-02 仍 OPEN，不关闭。**
- **R13 各项裁定**：R13-01 部分接受、R13-02 接受、R13-03 部分接受、R13-04/05 覆盖不完整、R13-06 接受；IPC 与残留扫描沿用 CLOSED；R13 wheel（`0cd64558…`，168,941 B，SHA256 `0cd6455883ccc677b1d79a9f00145eb5ea27398f084a73f8109bcf5c5c766b9d`）接受为 provisional RC，不是公开发行批准。
- **决定性问题①——分配入口仍用 best-effort 扫描**：R13 修好了 strict 扫描（`_live_ids_in_proc_strict()`，单条目读取失败返 None），但实际分配仍用 best-effort 扫描（`_live_ids_in_proc()`，单条目读取失败 continue、整个 /proc 不可列出则返空集合），`_uid_in_use()` / `_gid_in_use()` 与 `_id_usable()` 仍走该路径，真实 `_acquire_one_id()` 先调 `_id_usable()` 再查租约过期。GPT 用最终 wheel 实际复现：真实 UID 60000 存活进程、其 /proc/PID/status 注入 EACCES 后，`strict_scan_after_injection=None`、`uid_in_use_after_injection=False`、`id_usable_after_injection=True`，真实 `_acquire_one_id()` 仍取得 (60000, 'forced-test-candidate')，`IDENTITY_REUSED_WHILE_LIVE_UID_HOLDER_EXISTS=True`，存活 holder 仍在运行。
- **决定性问题②——R13-01 漏了 caller-alive 分支**：`_lease_is_stale()` 3522–3523 行 caller 存活时只看 `now > data["expires"] + _SANDBOX_LEASE_GRACE_SECONDS`，而 bound 只依据 pidns/netns 判断（`bound = bool(data.get("pidns") or data.get("netns"))`）。R11 旧格式租约（有 `sandbox_pid`、无 namespace）仍被当作从未绑定的租约。GPT 实际复现：R11 旧格式租约、caller 存活、bootstrap 已死、expires + grace 已过期、另有真实 UID 60000 存活进程且 strict 扫描可见该进程，结果仍为 `tree_alive=None`、`lease_stale=True`。两处缺陷组合后，UID 60000 已被实际重新分配。
- **R14 返工范围（R14-01–R14-08，只修分配路径 fail-open，不重做已通过模块）**：R14-01 旧格式租约有 `sandbox_pid` 即视为已绑定；R14-02 caller 存活 + 旧租约过期须考虑遗留树与实际 holder；R14-03 `_uid_in_use()` / `_gid_in_use()` 分配检查 fail-closed；R14-04 单 PID status EACCES/EPERM/EIO 时真实 `_acquire_one_id()` 不得取得该身份；R14-05 /proc 整体无法列出时不得解释为无人持有；R14-06 所有 stale 回收路径不得重分配仍被使用的身份；R14-07 caller-alive、过期 R11 租约及存活孤儿的端到端回归；R14-08 更新 manifest、`release_decision.md` 与相关索引（本节为其中 (b) 项）。
- **不改变的结论**：正式 live3 结论仍 **INCONCLUSIVE**；本节只同步 R13 裁决状态，不改变 R13 `FINAL_VERDICT: FAIL`，不改变 GitHub 公开上传 **NOT APPROVED**，不关闭 P1-R8-02。R12 补记及以前章节原文不动。
- **本轮改动（Worker B，R14-08(b)，纯文档）**：本文件顶部加本节；未改源码与测试，未改 `tasks/progress.json` 与 `tasks/NEXT_ACTION.md`，未改根 `MANIFEST.sha256` 与任何冻结文件。
- **当前状态：待 R14。**R13 终审 FAIL，不批准公开发行；R13 wheel 仍为 provisional release candidate。GitHub 公开上传仍只在明确的 `FINAL_VERDICT: PASS` 时进行。

## R12 补记（2026-11-29，Worker C，纯文档）：R11 更新中 R10 时代旧事实的同步更正

- **触发（GPT R11 终审裁决 P2，`artifacts/R11/gpt_r11_verdict.md` :68，R12-05）**：本文件顶部 R11 更新（下文）仍保留 R10 时代的事实，包括无 `-i`、IPC OPEN、租约目录仍在 tempdir、没有 PDEATHSIG——而 `artifacts/R11/release_acceptance.md` §4 与 `artifacts/R1/review_package.md` R11 注记已有更新解释。本节为 dated R12 更正注记，只同步本文件顶部的旧事实；R11 更新、R10 及以前章节原文不动。
- **(a) IPC 已 CLOSED（非 OPEN）**：生产启动两条候选均已加 `-i`（`CLONE_NEWIPC`），另加 launcher 内 `/dev/mqueue` 重挂载（证据 `artifacts/R11/p1_r8_02_ipc_fix.md` §1、§4.1、§5；`artifacts/R11/release_acceptance.md` §4、§3.3 打包 wheel :774–775；源码 `relaypatch/relaypatch/verification/verifiers.py` `_SANDBOX_PREFIX_CANDIDATES` :751）。Run B 复用同一 outer 身份（60000/60000）时 POSIX 队列与 SysV msg/sem/shm 全部 `ENOENT`、`/dev/mqueue` 为空；5 项 IPC/mqueue 回归通过。R11 更新中“生产启动参数仍为 `("unshare", "-m", "-n", "-p", "-f")`，无 `"-i"`，其跨运行隔离仍 OPEN”与“IPC 跨运行隔离……仍 OPEN”两句自 R11 起撤回，读作“已由 R11 修复、待终审裁定”。
- **(b) 租约目录已迁出 tempdir**：默认 `<XDG_DATA_HOME 或 ~/.local/share>/relaypatch/sandbox-leases-<uid>`（绝对路径的 `XDG_DATA_HOME` 优先；相对路径忽略），0700、调用方所有，非 tmp 清理目标（证据 `artifacts/R11/p1_r8_02_lease_fix.md` 机制 §4；`artifacts/R11/release_acceptance.md` §4；源码 `_lease_data_home()` :2678、`sandbox-leases-<uid>` :2720–2721）。旧 tempdir 租约目录不迁移、不删除（按 TTL 自然过期）。R11 更新“租约目录在 tempdir 下可被激进 /tmp 清理删除”一句自 R11 起撤回。
- **(c) `PR_SET_PDEATHSIG` 已设（三处，SIGKILL，设 + 读回 + 父存活复查）**：`_restricted_preexec`（bootstrap 子进程）、bootstrap fork 的子进程、launcher `_main()` 开头；另加 60 秒续租心跳（`_SANDBOX_LEASE_RENEW_INTERVAL_SECONDS = 60`，TTL 3600 s 上限、300 s 宽限，续租永不无界）（证据 `artifacts/R11/p1_r8_02_lease_fix.md` 机制 §1–§2；`artifacts/R11/release_acceptance.md` §4；源码三处 prctl 调用 :1182、:1474、:1865，续租常量 :846）。R11 更新“租约生命周期（无 `PR_SET_PDEATHSIG`、TTL 3600 s 无续租）”一句自 R11 起撤回。
- **(d) 残留扫描已严格 fail-closed**：`_acl_ids_for` 与 `_scan_residual_owners` 中 8 处静默跳过（注入 reader 异常、listxattr/getxattr 失败、lstat 失败、不可读目录、根处理）现全部抛 `RelayError`（`isolation_violation: ...`）；唯一保留的跳过是不存在的扫描根（证据 `artifacts/R11/p1_r8_02_scan_failclosed_fix.md` §1–§3；源码 `_on_walk_error` :2641；7 项扫描回归通过）。R11 更新“ACL/目录遍历/元数据读取失败未严格 fail-closed”一句自 R11 起撤回。
- **(e) 仍 OPEN、不过度宣称**：租约生命周期本身仍 OPEN，待 R12 R12-01–R12-04（启动窗口孤儿约 2–5%、parent-death pipe fail-open 回退、`RELAYPATCH_CALLER_PID` 经全局 environ 传递的并发回退、租约只绑 bootstrap PID 而非整个进程树、过期 + 300 s 后无条件可回收即使损坏运行仍在执行）裁定；P1-R8-02 是否关闭由 R12 终审裁定。本注记只改措辞，不关闭 P1-R8-02，不改变 R10/R11 `FINAL_VERDICT: FAIL`，不改变 GitHub 公开上传 NOT APPROVED。R11 wheel（`ab753a97…`，160,100 B）仍为 provisional release candidate。
- **本轮改动（Worker C，R12，纯文档）**：本文件顶部加本节；未改源码与测试，未改 `tasks/progress.json` 与 `tasks/NEXT_ACTION.md`，未改根 `MANIFEST.sha256` 与任何冻结文件。
- **当前状态：待 R12。**R11 终审 FAIL，不批准公开发行；R11 wheel 仍为 provisional release candidate。GitHub 公开上传仍只在明确的 `FINAL_VERDICT: PASS` 时进行。

## R11 更新（2026-11-29，Worker C，纯文档）：/tmp 措辞统一——R10 保留限制“/tmp 外部工作树可读”撤回

- **触发（GPT R10 终审裁决 §三，`artifacts/R10/gpt_r10_verdict.md`，10,965 B）**：`test_tmp_outside_worktree_isolated` 证明宿主 /tmp 哨兵不可见，而 `release_acceptance.md` 和本文件仍将 /tmp 树外可读列为保留限制——这个边界需要统一记录，不能同时保留两种未经解释的结论。本节为 dated R11 更正注记；R10 及以前章节原文不动。
- **统一结论（标准措辞见 `artifacts/R11/tmpfs_wording_canonical.md` §1，逐字引用）**：自 R10 起（仅 full tier），每 run 的 launcher 在 mount 树私有化后，于 /tmp 与 /dev/shm（/dev/shm 经 realpath 解析，若不存在则跳过）各挂一个 fresh 空 tmpfs（`size=256M,mode=1777`，`NOSUID|NODEV`，无 `NOEXEC`），只把本 run 的工作树与 run 目录（及 `_SANDBOX_TMP_BIND_BACKS` seam 额外项，生产为空）绑回；宿主 /tmp、/dev/shm 的内容在 run 内不可见。/var/tmp 由 /var 遮盖，同样不可见。因此本文件 R10 更新保留限制（下文 :9）中的“/tmp 外部工作树可读”**自 R10 起撤回**（仅指 full tier 的 /tmp、/dev/shm、/var/tmp 三处）；它不扩大为“工作树外一切皆不可读”：未被遮盖、未被 tmpfs 覆盖的路径上，world-readable 文件仍可见、可读（命令以降权非 root uid 运行、supplementary groups 已清空，故仅 world-readable 可读；0600 私有文件与 0640 group 文件仍不可读）。POSIX 消息队列、System V IPC 等 IPC 对象不在 tmpfs 与残留扫描的覆盖内（生产启动参数仍为 `("unshare", "-m", "-n", "-p", "-f")`，无 `"-i"`），其跨运行隔离仍 OPEN，待 R11 Worker A 的 IPC 修复裁定。
- **证据（源码与测试实际，均亲自核对）**：tmpfs 挂载 `relaypatch/relaypatch/verification/verifiers.py` :1320–1332；遮盖目标 `_file_cover_targets()` :880、:902–907（20 个目标，另加 `$HOME`）；扫描根 `_SANDBOX_SCAN_ROOTS` :811（`/tmp`、`/var/tmp`、`/dev/shm`）；启动参数 :747；`relaypatch/tests/test_recovery.py:2675` `test_tmp_outside_worktree_isolated`——宿主 /tmp 下 0644 world-readable 哨兵，run 内探针断言其 `is_file()` 为 False、basename 不在 `os.listdir('/tmp')` 中、`read_text` 报 `FileNotFoundError`，同时工作树文件仍可读。
- **仍成立的保留限制**：工作树外未遮盖路径（/usr、/etc 未遮盖部分、/proc、/sys、运行期 NSS 文件等，见 canonical §2b）world-readable 仍可见/可读；mount-cover 目标仍不可见/读空；/etc/crontab 未行使；degraded 宿主拒绝全部验证；具名路径遮盖非完整文件系统、无 seccomp/cgroups；每 run /tmp tmpfs 上限 256M；租约目录在 tempdir 下可被激进 /tmp 清理删除；残留扫描仅覆盖三根、10 万条目上限超限 fail-closed、live POSIX ACL 未做端到端；IPC 跨运行隔离、租约生命周期（无 `PR_SET_PDEATHSIG`、TTL 3600 s 无续租）、ACL/目录遍历/元数据读取失败未严格 fail-closed 仍 OPEN（R10 裁决 §一.1–3）。
- **不改变的结论**：本统一只改措辞，不关闭 P1-R8-02，不改变 R10 `FINAL_VERDICT: FAIL`，不改变 GitHub 公开上传 NOT APPROVED。本文件“决定”一节 W11 段落与“局限与待办”W11 条目内的 R6/R7 时代同款说法（“`/tmp` 未遮盖”、“/tmp 外部工作树可读”）为历史记录，不改写，以本节为准。`artifacts/R10/release_acceptance.md` 的同款保留限制由 Worker D 按 canonical 更正（本任务未改该文件）；`artifacts/R1/review_package.md` 的 R11 一节由 Worker E 汇总写入（本任务只提供措辞段落，未直接改该文件）；`artifacts/R11/p1_r8_02_ipc_fix.md` 由 Worker A 在写，待其完成终报后另行追加注记。
- **本轮改动（Worker C，R11，纯文档）**：本文件顶部加本节；`artifacts/R10/p1_r8_02_crossrun_fix.md` 末尾追加 `## R11 补记`；新建 `artifacts/R11/tmpfs_wording_canonical.md`（统一标准段落，供 Worker A/D/E 引用）。未改源码与测试，未改 `tasks/progress.json` 与 `tasks/NEXT_ACTION.md`，未改 MEMORY.md。
- **当前状态：待 R11。**R10 终审 FAIL，不批准公开发行；R10 wheel 仍为 provisional release candidate。GitHub 公开上传仍只在明确的 `FINAL_VERDICT: PASS` 时进行。

## R10 更新（2026-11-29）：R9 终审 FAIL，P1-R8-02 跨运行泄漏已修，NETNS 表述已更正——最后一轮

- **R9 终审 FAIL**（2026-11-29 发出、取回；裁决原文 `artifacts/R2/gpt_r9_verdict.md`，9,366 B，SHA256 `c7a7ab10…`）：不批准公开发行。R9 轮处理结果：P1-R8-01 CLOSED（PR_SET_NO_NEW_PRIVS + 读回确认）；R9 wheel 接受为 provisional release candidate；正式实验维持 **INCONCLUSIVE**，不变。新确认一项阻断：**P1-R8-02 跨运行泄漏（OPEN）**——GPT 经生产路径实测复现：Run A 以 UID 60000 创建 0600 私有文件，Run B 再次选中同一 (60000, 60000) 并读出 RUN_A_SECRET；无原子身份租约、未检查文件系统/ACL 所有权。另两项非决定性测试/文档问题：test_no_safe_identity_refuses_run 的 70000 硬编码假设（真实 root 宿主上 70000 可映射）、NETNS_DENIED 表述不完整（组合 CLONE_NEWUSER|CLONE_NEWNET 可成功创建嵌套 netns）。
- **P1-R8-02 W11 结果（Worker A 已修，待 R10 终审裁定）**：每运行租约身份、残留扫描、每运行 tmpfs 隔离三层（证据 `artifacts/R10/p1_r8_02_crossrun_fix.md`）：(a) `_acquire_sandbox_outer_ids()` 在调用方所有的 0700 租约目录下以 flock + O_EXCL 原子租约 (uid, gid)，run 结束释放，TTL 3600 s、过期或 pid 已死可回收；(b) 残留扫描：候选 id 在 /tmp、/var/tmp、/dev/shm 下拥有任一文件或被 POSIX ACL 点名即拒绝（10 万条目上限，超限 fail-closed）；(c) 每运行 fresh tmpfs 覆盖 /tmp 与 /dev/shm，只绑回本 run 的工作树与 run 目录。身份仅在无 live 租约且扫描证明无残留时复用。新增回归测试 6 项（跨运行 0600/0040 不可读、并发 run 身份不同、租约禁用时并发共享身份、tmpfs+扫描双禁时泄漏、残留扫描 uid/gid/ACL、租约阻塞 live 与回收 stale）全部通过；test_no_safe_identity_refuses_run 的 70000 硬编码已改为 patch `_mappable_ranges` seam 使仅内层 id 0 可映射；R6 /tmp 哨兵测试替换为 test_tmp_outside_worktree_isolated；子 netns 测试的 proof file 移进工作树。**W11 全部执行安全性质 NOT CLOSED**（待 R10 终审裁定）。
- **NETNS 表述更正（Worker B，GPT R9 §三第二项，待 R10 终审裁定）**：旧表述“降权后无法创建嵌套网络命名空间”不准确，已更正（证据 `artifacts/R10/extra_fixes_r10.md`）。实测：降权命令单独 `os.unshare(CLONE_NEWNET)` 仍被拒绝（EPERM，NETNS_DENIED 断言保留、仍成立），但组合 `os.unshare(CLONE_NEWUSER | CLONE_NEWNET)` 成功并真实创建嵌套 netns——新 userns 赋予创建者其内的 CAP_SYS_ADMIN，同一调用内建 netns 不需要写 uid_map（本机生产路径实测：netns id 在调用前后变化、uid 变 65534；GPT 在真实 root 宿主上亦验证成功）。因此不存在 R8 所说的“双重关闭”（netns 原语不可用 + PID namespace 清理）；关闭逃逸的只有 PID namespace 一层：launcher 退出作 PID 1 时内核杀掉 namespace 内全部后代，包括进入真实嵌套 netns 并 setsid 的后代；网络隔离仍由外层 netns + PID-ns 清理保证，未证明网络逃逸。新增组合标志回归测试 2 项（`test_combined_user_netns_escape_is_killed_on_normal_exit`、`test_combined_user_netns_escape_is_killed_on_timeout`，走生产 `_run_restricted` 路径）：探针先建真实嵌套 netns（断言 BEFORE/AFTER netns id 不同、COMBINED_NETNS_OK），再建 setsid 逃逸孙进程（proof 文件写进工作树、内容含孙进程的 netns id，与 AFTER 一致），run 正常结束与超时后均断言无残留后代。变异检查：去掉 PID-namespace 清理后两项回归均失败（孙进程存活），见证据 §4。
- **R10 更正清单（旧表述，逐字）**：(1) `test_recovery.py` R8 注释“it can no longer create a nested network namespace at all”与“the netns primitive is unavailable to the command”（“closed twice”）；(2) `ExecutionSafetyTests` 文档字符串 R8 段“it cannot create a nested network namespace any more”；(3) 两项子 netns 测试注释中“the netns half of the escape is now closed at creation”；(4) 本文件 R8 更新“子 netns 逃逸的创建现已被降权直接拒绝”与 R8 保留限制“命令无法再创建嵌套网络命名空间（降权所致的强化，非回归）”。(1)–(3) 已在现行文件中按 R10 实测改写；(4) 为 R8 历史章节，不改写，更正记于本节与下文“决定”“局限与待办”的 R10 更正。冻结的历史证据（`artifacts/R8/*`、`artifacts/R1/review_package.md` R8 一节等）中的同一表述不改写，见证据 §2 的清单（`tasks/NEXT_ACTION.md` 与 `artifacts/R1/review_package.md` 中的同款表述属其他 worker 文件，亦列入清单、未改动）。
- **保留限制（与路径无关，R10 仍保留）**：/tmp 外部工作树可读；/etc/crontab 未行使；degraded 宿主拒绝全部验证。另：具名路径遮盖非完整文件系统、无 seccomp/cgroups（见下文“局限与待办”）。
- **本轮改动（Worker A + Worker B，R10）**：`relaypatch/relaypatch/verification/verifiers.py`（Worker A：租约、残留扫描、tmpfs；Worker B：仅 `_run_restricted` 文档字符串加 R10 说明一句）与 `relaypatch/tests/test_recovery.py`（Worker A：6 项跨运行回归；Worker B：2 项组合标志回归 + NETNS 注释/文档字符串更正）已改；本文件顶部加本节，“决定”一节的 W11 段落与“局限与待办” W11 条目各加 dated R10 更正；R9/R8/R7/R5 历史章节保留不动。证据 `artifacts/R10/p1_r8_02_crossrun_fix.md` 与 `artifacts/R10/extra_fixes_r10.md`。
- **当前状态：待 R10（pending R10）。R10 为最后一轮。**R9 终审 FAIL，不批准公开发行；R9 wheel 仍为 provisional release candidate。GitHub 公开上传仍只在明确的 `FINAL_VERDICT: PASS` 时进行。

## R9 更新（2026-11-29）：R8 终审 FAIL，P1-R8-01 与 P1-R8-02 已修

- **R8 终审 FAIL**（2026-11-29 发出、取回；裁决原文 `artifacts/R2/gpt_r8_verdict.md`）：不批准公开发行。R8 轮处理结果：P1-R7-01 窄义 CLOSED（直接 fork-bomb 复现已修）、两项文档清理 ACCEPTED、R8 wheel 接受为 provisional release candidate，但新确认两项阻断：**P1-R8-01 setuid 提权绕过（OPEN）**、**P1-R8-02 降权身份冲突（OPEN）**。正式实验维持 **INCONCLUSIVE**，不变。
- **P1-R8-01 W11 结果（Worker A 已修，待 R9 终审裁定）**：命令执行前设置不可撤销的 PR_SET_NO_NEW_PRIVS（证据 `artifacts/R9/p1_r8_01_fix.md`）：原始 posix_spawn 与 fork_exec 路径执行 setuid-root 程序不再取得 uid 0、不再创建网络命名空间、40-child fork 仍被阻止；新增对抗回归测试与 strace 证明。**W11 全部执行安全性质 NOT CLOSED**（待 R9 终审裁定）。
- **P1-R8-02 W11 结果（Worker B 已修，待 R9 终审裁定）**：降权身份不再是调用 uid + 1（证据 `artifacts/R9/p1_r8_02_fix.md`）：外层 uid/gid 改为专用沙箱身份——调用用户的 subordinate 范围（/etc/subuid、/etc/subgid）优先，否则保留范围 60000–61183 中首个经核实不存在且可映射的 id（核对：名数据库、/etc/passwd 与 /etc/group、live 进程；bootstrap 写 map 前再校验一次）；无安全身份可用时拒绝运行，绝不回退。supplementary groups 由 bootstrap 子进程在创建 user namespace 之前清空（setgroups "deny" 写入后即不可再调，见证据 §4），launcher 在 exec 前再校验 Groups 为空；降权前后的 primary gid 仍为降权 gid。新增回归测试 4 项（0600 私有文件、0640 group 文件、Groups 为空、fail closed）全部通过；直接 fork-bomb 测试在新身份下重跑仍被阻止（退出码 42 / FORK_BLOCKED）。
- **R8 声明的更正（P1-R8-02）**：R8 `p1_r7_01_fix.md` §12 与本文件 R8 更新中“工作树外只能读 world-readable 文件”的表述已被 GPT 实测反驳（R8 终审 §一.3）：R8 身份下 sandbox 内命令读写了属主 UID 1、0600 的文件，并读了 root:gid1、0640 的文件。§12 是 R8 历史证据，不改写；更正记于此处与证据文件。修正后的准确边界（经新回归验证）：命令以专用沙箱身份运行、supplementary groups 已清空，因此工作树外除 mount-cover 目标（不可见/读空）外，仅 world-readable 文件可读；0600 私有文件（属主为旧冲突 uid 或其他真实 uid）与 0640 group 文件（属组为调用方 supplementary gid）均不可读不可写。/tmp 外部工作树可读、/etc/crontab 未行使、degraded 宿主拒绝全部验证等保留限制不变。
- **保留限制（与路径无关，R9 仍保留）**：/tmp 外部工作树可读；/etc/crontab 未行使；degraded 宿主拒绝全部验证。另：具名路径遮盖非完整文件系统、无 seccomp/cgroups（见下文“局限与待办”）。
- **本轮改动（Worker B，P1-R8-02）**：`relaypatch/relaypatch/verification/verifiers.py`（身份选择、bootstrap 群组清除与 map 前再校验、launcher Groups 复核、探针 Groups 断言）与 `relaypatch/tests/test_recovery.py`（新增 4 项 R9 回归测试）已改；本文件顶部加本节，“决定”一节的 W11 段落与“局限与待办” W11 条目各加 dated R9 更正；R8/R7/R5/R4/R3 历史章节保留不动。证据 `artifacts/R9/p1_r8_02_fix.md`。Worker A 的 P1-R8-01 改动见 `artifacts/R9/p1_r8_01_fix.md`。
- **当前状态：待 R9（pending R9）。**R8 终审 FAIL，不批准公开发行；R8 wheel 仍为 provisional release candidate。GitHub 公开上传仍只在明确的 `FINAL_VERDICT: PASS` 时进行。

## R8 更新（2026-11-29）：R7 终审 FAIL，P1-R7-01 进程数限制在全局 root 映射下失效，已修

- **R7 终审 FAIL**（2026-11-29 发出、取回；裁决原文 `artifacts/R2/gpt_r7_verdict.md`）：不批准公开发行。R7 轮处理结果：P1-R6-01 CLOSED（路径 (a)，PID namespace 终止机制），P2-R6-02 ACCEPTED，R7 wheel 接受为 provisional release candidate，但新确认一项阻断：**P1-R7-01 进程数限制失效（OPEN）**——全局 root UID 映射（uid_map 0 → 0、pids.max=max）下，`_RLIMIT_NPROC` 临时设为 20，40-child fork probe 预期退出码 42 / FORK_BLOCKED，实际退出码 0 / FORK_ALL_OK；运行记录仍报告 `max_processes: 20`，但 40 个子进程全部创建成功。根因：内核不对 real UID 0 实施 RLIMIT_NPROC；R7 的 `unshare -U -r` 在该映射下上限未生效。正式实验维持 **INCONCLUSIVE**，不变。
- **P1-R7-01 W11 结果（已修，待 R8 终审裁定）**：命令现以降权后的非特权 uid（内层 uid 1000，映射到调用 uid + 1）在沙箱内运行，进程数限制在降权后、沙箱内实施（证据 `artifacts/R8/p1_r7_01_fix.md`）：40-child fork probe 在 uid_map 首行 `0 0 1`、无 cgroup pids 限制的条件下仍被阻止（退出码 42 / FORK_BLOCKED）；新增回归测试 `test_process_limit_blocks_fork_bomb_under_root_uid_mapping` 覆盖该条件；旧的宿主校准（宿主线程数 + 20）已删除，fork-bomb 测试改用固定上限 20。**W11 全部执行安全性质 NOT CLOSED**（待 R8 终审裁定）；P1-R6-01 仍按路径 (a) 关闭：覆盖全部后代进程的 PID namespace 终止机制不变，nested-netns + setsid 回归测试仍证明 run 正常结束与超时后均无残留（子 netns 逃逸的创建现已被降权直接拒绝——降权后的命令无沙箱 user namespace 内的 CAP_SYS_ADMIN，`unshare(CLONE_NEWNET)` 报 EPERM——回归测试同时断言该拒绝与 setsid 分离孙进程仍被 PID namespace 杀掉）。
- **P1-R7-01 机制选择（Worker A 实测）**：per-run cgroup pids.max 在本机不可建立（`cgroup.controllers` 为空；向 `cgroup.subtree_control` 写 `+pids` 失败；新建子 cgroup 后写 `pids.max` 报 Permission denied；新建 cgroup namespace 后挂载仍无 controller），故未采用；降权为所选机制，fail-closed 为后备——降权或映射任一环节失败即拒绝运行，绝不在无有效进程限制时静默运行（证据 `artifacts/R8/p1_r7_01_fix.md` §3–§5）。
- **R7 说明的更正（P1-R7-01）**：R7 “NPROC 按 UID 统计线程数”的说明不完整——它只在限制设于 preexec（进入 user namespace 之前）时成立，且对 real UID 0 根本不实施。R8 起限制设于降权后、沙箱内，计数的 uid 从近零起算；`verifiers.py` 相关注释/docstring 已按此更正（`test_recovery.py:221` 附近的旧 whole-tree termination 用语亦已改掉，见证据 §8）。
- **保留限制（与路径无关，R8 仍保留）**：/tmp 外部工作树可读；/etc/crontab 未行使；degraded 宿主拒绝全部验证。另：具名路径遮盖非完整文件系统、无 seccomp/cgroups（见下文“局限与待办”）。
- **P1-R7-01 落地后的新增保留限制（Worker A 证据 `artifacts/R8/p1_r7_01_fix.md` §9，摘要）**：命令以非 root uid 运行，工作树外仅能读全局可读文件（/tmp 哨兵测试因此改为 0644）；工作树在运行期间 chown 给降权 uid、结束后恢复原属主；无 cgroup（pids controller 本机不可用）；命令无法再创建嵌套网络命名空间（降权所致的强化，非回归）；本修复在本机（调用 uid 为已映射 kuid）实测通过，对 GPT 的真 root 宿主按构造保证，未在本机做字面真 root 运行（本机内无法取得初始 user namespace 的 root）。
- **本轮改动（Worker A，P1-R7-01）**：`relaypatch/relaypatch/verification/verifiers.py`（降权 bootstrap、launcher 内降权与 NPROC、探针与权限修正）与 `relaypatch/tests/test_recovery.py`（fork-bomb 测试去校准、新增 R8 回归测试、子 netns 探针改形、/tmp 哨兵 0644、test_recovery.py:221 措辞修正）已改；本文件“决定”一节的 W11 段落与“局限与待办” W11 条目已按本节加注 R8 更正；R7/R5/R4/R3 历史章节保留不动。证据 `artifacts/R8/p1_r7_01_fix.md`。
- **当前状态：待 R8（pending R8）。**R7 终审 FAIL，不批准公开发行；R7 wheel 仍为 provisional release candidate。GitHub 公开上传仍只在明确的 `FINAL_VERDICT: PASS` 时进行。

## R7 更新（2026-11-29）：R6 终审 FAIL，P2-R6-02 更正 W11 状态声明

- **R6 终审 FAIL**（2026-11-29 09:39 GMT 发出、09:54 GMT 取回，新对话第 1/5 轮；裁决原文 `artifacts/R2/gpt_r6_verdict.md`）：不批准公开发行。R5 三项阻断的处理结果：P1-R5-01 CLOSED（窄义）、P2-R5-01 CLOSED、P1-R5-02 免除 ACCEPTED（仅适配器范围）；R6 wheel 接受为 provisional release candidate，但新确认两项阻断：P1-R6-01 子 netns 进程逃逸后仍然存活（OPEN）、P2-R6-02 W11 状态声明与新证据不一致（OPEN，本轮更正）。正式实验维持 **INCONCLUSIVE**，不变。
- **W11 状态更正（R7，P2-R6-02）**：R5 关于 W11 三项全部实现、不再构成发行阻断的表述已过时（旧文逐字对照见 `artifacts/R7/p2_r6_02_fix.md` §1），**W11 全部执行安全性质 NOT CLOSED**。实测成立的部分不变：网络命名空间隔离已实现（R4，`unshare -U -r -n`）；文件访问 mount cover（R6 扩至 20 目标，证据 `artifacts/R6/w11_degraded_fix.md` §4–§5）；资源限制 CPU 120 s / 地址空间 2 GiB / 进程数 256 / 文件描述符 256（证据 `artifacts/R5/w11_execution_safety.md` §2）。进程树终止在 R6 时仅在以下边界内成立：超时 killpg + 本 run netns sweep 可清除同 netns 内的 setsid 逃逸进程与分离守护进程；但进入子 netns 的后代进程不受 sweep 覆盖——R6 `test_sub_netns_escape_survives_sweep` 实测：子进程 `unshare(CLONE_NEWNET)` + `setsid` 后再生 `sleep 30` 孙进程，run 正常完成，`exit_code == 0`，`stragglers_killed == 0`，孙进程仍存活（证据 `artifacts/R6/w11_degraded_fix.md` §5.1/§6）。该缺口已按路径 (a) 以 PID namespace 机制关闭（见下条）；R6 的实测记录保留为该缺口的发现证据。
- **P1-R6-01 W11 结果（路径 (a)，已关闭）**：已建立覆盖全部后代进程的 PID namespace 终止机制（证据 `artifacts/R7/p1_r6_01_fix.md`）：nested-netns + setsid 回归测试证明 run 正常结束与超时后均无残留；原 R5 的 killpg + 本 run netns sweep 表述不再作为进程终止的保证依据。W11 进程终止项以该机制与回归测试为准；W11 整体状态待 R7 终审裁定。
- **保留限制（与路径无关，R7 明确保留）**：/tmp 外部工作树可读；/etc/crontab 未行使；degraded 宿主拒绝全部验证。另：具名路径遮盖非完整文件系统、无 seccomp/cgroups（见下文“局限与待办”）。
- **P1-R6-01 落地后的保留限制（Worker A 证据 `artifacts/R7/p1_r6_01_fix.md` §Remaining limitations，9 项，摘要）**：具名路径遮盖非完整文件系统（20 目标；/tmp 外部工作树可读）；无 seccomp；cgroup 实测后未用（本机 memory.max 缺失、non-root 创建 EPERM）；NPROC 按 uid 全宿主计线程数，沙箱自身需两次 fork（`unshare -f` + launcher），宿主线程数近上限时 run 无法启动（setup 拒绝，非静默无隔离运行）；超时路径 `stragglers_killed` 计时依赖（sweep 与内核 PID-namespace kill 竞速，仅无残留断言有意义）；PID-namespace 保证按 run 计，非按宿主计（不清理此前崩溃 run 的残留；非 fork 进入的进程不在范围内）；launcher 为每 run 多一个 Python 进程（NPROC 与地址空间 cap 下可忽略，已有上限测试覆盖）。
- **本轮改动（Worker B，P2-R6-02）**：本文件“决定”一节的 W11 段落与“局限与待办”两处 W11 条目已按本节更正；R5/R6 历史章节（下文 R5/R4/R3 更新）保留不动，其中的 R5 表述为历史记录，不代表当前状态；新增检查 20（`artifacts/W13/validate_report.py`，`w11_status_consistent_with_evidence`）交叉核对证据文件与本文件的 W11 表述；`verifiers.py` 措辞改动见 `artifacts/R7/verifiers_wording_patch.md`（收尾时已按 §B 全部应用，见 `artifacts/R7/p2_r6_02_fix.md` §9）。证据 `artifacts/R7/p2_r6_02_fix.md`。
- **当前状态：待 R7（pending R7）。**R6 终审 FAIL，不批准公开发行；R6 wheel 仍为 provisional release candidate。GitHub 公开上传仍只在明确的 `FINAL_VERDICT: PASS` 时进行。

## R5 更新（2026-11-29）：R4 终审 FAIL，费用按 G3 分拆重述，P2-R4-01 已修

- **R4 终审 FAIL**（2026-11-29 04:16 GMT 发出、04:36 GMT 取回，同一对话第 4/5 轮；裁决原文 `artifacts/R2/gpt_r4_verdict.md`）：不批准公开发行。决定性阻断：W11 完整执行安全合同未满足、费用 G3 归属须按供应商分拆、无新发行候选。
- **费用口径（R5，按 GPT R4 §2 分拆 G3；R4 数字已取代）**：G3 85 笔分拆为 OpenAI 64 笔 $1.1534336 计入 live3 lineage、DeepSeek 21 笔 $0.9289728 归属 live2；live3 情景上界：条件 $14.7016561、严格结构 $22.8509746、无假设 $26.3923396（回退口径：若 G3 分拆被推翻，条件 $13.5482225、严格结构 $21.6975410）。R4 的 $15.6306289 / $23.7799474 / $27.3213124 不得再作为 live3 口径使用。详见 `artifacts/R5/cost_interval_r5.md`。
- **P2-R4-01 已修**：(a) `report.json` / `report.html` 的 `strict_reading_note` 已改为正确表述（S0 计入分母作失败；S2a 排除重算），旧说法已清除；(b) 本文件 R4 决定部分的旧上界已按 R5 口径改写；(c) 历史验收表核心负例由误计的 9/9 更正为磁盘实测的 **10/10**（401 与 429 是两案，原表并成一项所致）；W11 状态见下。详见 `artifacts/R5/p2_r4_01_fix.md`。
- **W11 状态（R5，WB 已完成，2026-11-29）**：网络命名空间隔离已实现（R4，`unshare -U -r -n`，网络逃逸子问题已关闭）；**文件访问限制、资源限制、进程树终止三项均已实现**（WB，证据 `artifacts/R5/w11_execution_safety.md`）：文件访问为 mount cover（`/home`、`/root`、`/etc/ssh` 盖空 tmpfs，`/etc/shadow`、`/etc/gshadow` 绑 `/dev/null`；§1.2 实测：`/home` canary 不可见、`$HOME/.ssh/id_ed25519` 不可见、`/etc/shadow` 读为空、工作树文件仍可读）；资源限制为 CPU 120 s、地址空间 2 GiB、进程数 256、文件描述符 256（§2.2–§2.5 实测：忙循环在 120 s CPU 上限被 SIGKILL、3 GiB 分配报 MemoryError、fork 在 216 子进程后 EAGAIN、open 在 253 次后 EMFILE）；超时终止整个进程树（setsid + killpg + netns sweep；§3.2–§3.3 实测：超时与已完成运行的分离守护进程均被清除）。按 GPT R4 §3.3 定性，本实现为“具有内核网络隔离的受限执行环境”，不是完整操作系统沙箱。剩余局限如实保留：具名路径遮盖非完整文件系统（`/tmp` 未遮盖）、非 root degraded 档只有网络隔离、无 seccomp/cgroups（该文件 §5）。R4 清单第 2 项（W11）就此关闭；整体发行仍待 R5 终审（无新发行候选、不上传）。
- **当前状态：待 R5（pending R5）。**旧 wheel 继续不可作为发行候选；不重建 wheel；新发行候选待 R5 终审结论后另行验收与打包。GitHub 公开上传仍只在明确的 `FINAL_VERDICT: PASS` 时进行；R4 的裁决是 FAIL，因此本轮不上传。

## R4 更新（2026-11-29）：R3 终审 FAIL，发行主张收缩，状态改为“待 R4”

- **R3 终审 FAIL**（2026-11-29 00:22–00:25 GMT，同一对话第 3/5 轮；裁决原文 `artifacts/R2/gpt_r3_verdict.md`）：不批准公开发行。决定性阻断三项：W11 安全合同尚未满足、完整费用对账不能成立、R3 修后完整代码及新发行候选尚未提交。
- **发行主张已收缩**：诊断库 + 探索性证据（见下文“决定（R4 改写）”）；正式实验维持 INCONCLUSIVE。
- **旧 wheel 继续不可作为发行候选**：`dist/relaypatch-0.0.1-py3-none-any.whl`（103,662 B，sha256 `a0c54013acdacfb751514810aa3f9ce5f278269e0ec502b60362f0366b46a825`）内含的 `report.html` 仍写错误的 PASS verdict（旧 `artifacts/W13/report.json` / `relaypatch/examples/report.html`，verdict PASS）。该 wheel **不可作为发行候选**，不得用于发布或公开上传。
- **不要重建 wheel**：重建须重新跑 install_matrix 全套验收，且 hash 会变；本轮只标注、不重建。新的发行候选须待 R4 终审结论后另行验收与打包（新 wheel、新 manifest、离线安装及回归验收、最终 secrets 扫描）。
- **当前状态：待 R4（pending R4）**。GitHub 公开上传仍只在明确的 `FINAL_VERDICT: PASS` 时进行；R3 的裁决是 FAIL，因此本轮不上传。
- **本轮改动（报告编辑员）**：B2 重新标注（B2_LIVE_CACHE_EFFECT: NOT_ESTABLISHED；B2_OFFLINE_BYTE_ACCOUNTING: MEASURED）；费用口径修正（$12.1531821 为可恢复下界，真实总额未完全测量）；范围授权更正（Sam 两句原话已找到，路径 (b) 已由 R3 采用）。详见 `artifacts/W12/live3.md` 与 `artifacts/R1/review_package.md` 的 R4 一节。

## R3 更新（2026-11-28 ~23:3x GMT）：发行候选未通过终审，状态改为“待 R3”

- **R2 终审 FAIL**：live3 正式实验被裁为 INCONCLUSIVE（成本轴未满足预注册字面要求；另见模板分割与分层限定，`artifacts/R3/`），不批准公开上传。本文件下文的 R1 验收记录保留为历史，不改写。
- **旧 wheel 不可作为发行候选**：`dist/relaypatch-0.0.1-py3-none-any.whl`（103,662 B，sha256 `a0c54013acdacfb751514810aa3f9ce5f278269e0ec502b60362f0366b46a825`）内含的 `report.html` 仍写错误的 PASS verdict（旧 `artifacts/W13/report.json` / `relaypatch/examples/report.html`，verdict PASS）。该 wheel **不可作为发行候选**，不得用于发布或公开上传。
- **不要重建 wheel**：重建须重新跑 install_matrix 全套验收，且 hash 会变；本轮只标注、不重建。新的发行候选须待 R3 终审结论后另行验收与打包。
- **当前状态：待 R3（pending R3）**。GitHub 公开上传仍只在明确的 `FINAL_VERDICT: PASS` 时进行。

## 决定（R4 改写，2026-11-29）

**当前没有发行候选。** R3 终审裁决 FAIL（2026-11-29，`artifacts/R2/gpt_r3_verdict.md`），不批准公开发行。正式实验维持 **INCONCLUSIVE**。本文件下文 R1 验收记录保留为历史，不改写，但不再构成任何发行决定。

**产品定位（仅此一项）：实验性交接诊断库（experimental handoff diagnostic library），不是省钱产品。** 该定位是 R1 验收时定的产品方向，不是实验结论：它描述这个库能用来做什么（在受控条件下检查交接的材料完整性），不宣称它在正式实验中被证明有效。

**现有数据只作探索性证据（exploratory evidence only），不得写成正式结论：**

- 模板簇 B5 下界 +7.41pp（模板簇 bootstrap，种子 20261130，95% CI [+5.54, +33.40]pp）是探索性下界，不是正式结论。全部限定必须同时给出：既有 holdout 是已观察（observed）、非盲测 holdout；B1 存在材料不足的设计问题（2,430 个任务上 B1 未获得评分必需材料）；不能据此推广至未见模板或强基线；区间暴宽（簇级 CI 宽度约 27.9pp，任务级 CI [+17.93, +19.75]pp 宽度约 1.8pp）；+18.82pp 的任务级平均优势由 7 种模板驱动（missing_base +98.56、numeric_unit_error +98.22、negative_amount +90.53、similar_ids +81.21、tax_gross +59.47、tax_missing +52.33、error_location +41.56pp），其余 20 种模板的 B5−B1 均在 −25.45pp 至 0 之间。
- 分层限定阻断无条件“B5 优于 B1”主张：在 4,375 个 B1 材料齐全的任务上，B5 通过率 77.46%，B1 通过率 80.47%，B5 反而低 3.01pp（配对均值差 −3.013pp，95% CI [−3.30, −2.73]pp，单侧 95% 下界 −3.25pp；该区间整体低于 0，也整体低于 −2pp 非劣界限）；加权贡献分解：材料不全子集对全体差值的贡献 +20.76pp、材料齐全子集 −1.94pp，合计 +18.82pp——全体优势完全由材料不全子集产生，并被材料齐全子集的退化部分抵消。因此 live3 证明的只是“在 B1 被剥夺评分必需材料时，补齐材料大幅提高通过率”，没有证明 RelayPatch 本身优于一个获得相同信息的强基线；“双方取得充分必要材料时 B5 非劣”不成立（R3 §6.1）。
- B2 的 live 缓存效应未证实（B2_LIVE_CACHE_EFFECT: NOT_ESTABLISHED；B2_OFFLINE_BYTE_ACCOUNTING: MEASURED）。不得宣称任何 live 缓存效果。
- 无省钱结论：B5 总费用比 2.07、CPAO 比 1.55；质量高、费用也高。不得发布任何节省费用标题。
- 费用口径（R5，按 GPT R4 §2 分拆 G3）：$12.1531821 是可恢复下界（JSONL priced $12.1305367 + 重跑首轮 $0.0196632 + 孤儿单次 $0.0029822）；真实总额未完全测量（同价重跑缺口下界 $0、条件性时间窗上界 $0.4398532、依赖 A1/A2 的结构性上界 $8.5891717、最佳估计约 $0.0013；另有 410 次运行费用 unknown，持有 $0.9551872；G3 分拆：64 笔 OpenAI $1.1534336 计入 live3 lineage，21 笔 DeepSeek $0.9289728 归属 live2；情景上界：条件 $14.7016561、严格结构 $22.8509746、无假设 $26.3923396，仅在假设下成立；若 G3 分拆被推翻则回退为条件 $13.5482225、严格结构 $21.6975410）。

**范围**：W09 冻结合同缺口仍未覆盖——路径 (b) 已由 R3 终审采用（`artifacts/R2/gpt_r3_verdict.md` §7）：不宣称 W09 原合同已经满足；Anthropic/Gemini 的 portable 路径未验证。Sam 的两句原话已找到（“openai 和 dsh吧 试一下”“codex和dsh”，出处见 `artifacts/R3/scope_authorization.md` R4 更正），证明他选了 OpenAI + DeepSeek 并上传密钥；仍无正式范围变更批准文件；即使日后补批准，也只解决 W09 工程范围问题，不使 live3 恢复正式 PASS。

**发行状态：无发行候选（no release candidate）。** 旧 wheel（103,662 B，sha256 `a0c54013…`）继续标注不可作为发行候选，不得用于发布或公开上传；**不重建 wheel**。新的发行候选须待 R4 终审结论后另行验收与打包（新 wheel、新 manifest、离线安装及回归验收、最终 secrets 扫描）。GitHub 公开上传仍只在明确的 `FINAL_VERDICT: PASS` 时进行；R3 的裁决是 FAIL，因此本轮不上传。

**W11 安全合同未全部关闭（R6 终审 P1-R6-01 OPEN；见 R7 更新）**：网络命名空间隔离已实现（R4，`unshare -U -r -n`；网络逃逸子问题 P1-R2-03_NETWORK_ESCAPE 已关闭）；文件访问限制（mount cover，证据 §1）与资源限制（CPU 120 s / 地址空间 2 GiB / 进程数 256 / 文件描述符 256，证据 §2）仍按 R5 实测成立；进程树终止在 R6 时仅在以下边界内成立：超时 killpg + 本 run netns sweep 可清除同 netns 内的 setsid 逃逸进程与分离守护进程，但进入子 netns 的后代进程不受 sweep 覆盖，run 结束后仍可存活（R6 `test_sub_netns_escape_survives_sweep` 实测；证据 `artifacts/R6/w11_degraded_fix.md` §5.1/§6）。路径 (a) 落地后，进程树终止现由 PID namespace 机制提供：launcher 在 `unshare -p -f` 后作新 PID namespace 的 PID 1，PID 1 退出时内核杀掉 namespace 内全部后代，包括进入子 netns 并 setsid 的后代（nested-netns + setsid 回归测试证明 run 正常结束与超时后均无残留；证据 `artifacts/R7/p1_r6_01_fix.md`）；netns sweep 保留为同 netns 残留的备份。W11 全部执行安全性质 NOT CLOSED；P1-R6-01 已按路径 (a) 关闭：覆盖全部后代进程的 PID namespace 终止机制已建立并经 nested-netns + setsid 回归测试验证（见 R7 更新）；W11 整体状态待 R7 终审裁定。按 GPT R4 §3.3 定性，本实现为“具有内核网络隔离的受限执行环境”，不是完整操作系统沙箱。剩余局限：具名路径遮盖非完整文件系统（`/tmp` 未遮盖）、degraded 宿主拒绝全部验证（R6 P1-R5-01 fail-closed）、无 seccomp/cgroups（该文件 §5）。整体发行仍待 R7 终审；R6 终审 FAIL，不批准公开发行。R8 更正（2026-11-29，P1-R7-01）：进程数限制在全局 root 映射下失效已修——命令以降权后的非特权 uid 运行，进程数限制在降权后、沙箱内实施，40-child fork probe 在 uid_map 0 → 0、无 cgroup pids 限制的条件下仍被阻止（退出码 42 / FORK_BLOCKED；证据 `artifacts/R8/p1_r7_01_fix.md`）；W11 全部执行安全性质 NOT CLOSED；整体发行仍待 R8 终审。R9 更正（2026-11-29，P1-R8-02）：降权身份改为专用沙箱身份（subordinate 优先、否则保留范围首个空闲可映射 id），supplementary groups 在创建 user namespace 前清空、launcher 再校验 Groups 为空；“工作树外只能读 world-readable”的 R8 表述已被 GPT 实测反驳并按此机制重新验证（0600/0640 回归测试通过；证据 `artifacts/R9/p1_r8_02_fix.md`）；W11 全部执行安全性质 NOT CLOSED；整体发行仍待 R9 终审。R10 更正（2026-11-29，NETNS 表述，Worker B）：“降权后无法创建嵌套网络命名空间”不准确——单独 unshare(CLONE_NEWNET) 仍被拒，但组合 CLONE_NEWUSER|CLONE_NEWNET 成功并真实创建嵌套 netns；逃逸只由 PID namespace 一层关闭（组合标志回归测试证明 run 正常结束与超时后均无残留；证据 `artifacts/R10/extra_fixes_r10.md`）；W11 全部执行安全性质 NOT CLOSED；整体发行仍待 R10 终审。

## 验收证据（全部通过；R1 轮对旧发行候选的安装验收记录，历史）

下表证明的是旧发行候选在干净安装上可运行，不构成发行决定；发行决定见上文“决定（R4 改写）”。发行候选目录 `artifacts/W14/release_candidate/`：

| 检查 | 结果 |
|---|---|
| pyproject 打包 W13 报告页 | 通过（examples/*.html 已加入 data-files） |
| Wheel 重建 | `dist/relaypatch-0.0.1-py3-none-any.whl`，103,662 B，sha256 `a0c54013acdacfb7…` |
| 干净 venv 安装（--no-index） | 通过，Python 3.12.3，openai SDK 3.57.0 |
| 控制台入口 --help | 通过 |
| 已安装 demo（0 模型调用） | 通过 |
| 已安装 demo-full（OFFLINE_VERIFIED，0 模型调用） | 通过 |
| 已安装 verify | 通过 |
| README API hook 示例真实运行 | 通过（从 README 提取的原样代码） |
| packaged_data 带 contracts 与报告页 | 通过（7 contracts、3 examples，含 report.html） |
| 核心负例 | 10/10 通过（缺失请求键、未知供应商、401 不重试、429 限流重试、stale delta、重复 offer/ack 幂等、错误答案 fail-closed、旧 epoch 收据、未知 revision、invoke_native Unsupported） |
| 示例配置验证 | 通过（live 预算 $0、publish/send/telemetry 全关） |
| 节省主张扫描 | 通过（0 条意外命中，9 行诚实表述已复核） |
| 双供应商真实端到端（live） | 通过（openai gpt-6-luna + deepseek deepseek-flash 各 1 次真实调用，票据均通过；坏 key 认证探针均按预期 authentication_error；合计 $0.0001198，预算 $0.01） |

另：W14 期间 live 探针共跑 3 次（第一次 $0.0001388、第二次 $0.0001054、第三次 $0.0001198，合计约 $0.00036，均为 list-price 估计，invoice unknown）；前两次证据因探针脚本把供应商报错原文（含已打码的假测试 key）写进证据文件而被废弃，脚本已修（只记结果码），第三次证据干净（无 sk- 字串）。

## 验收中修掉的问题

1. `packaged_data()` 只列 `*.json`，导致 wheel 里已有的 `report.html` 在干净安装上不可见。已修（`cli.py`：examples 同时列 `*.json` 与 `*.html`），加回归测试（`test_cli.py`），全量套件 247 测试双解释器通过。
2. `pyproject.toml` 的 data-files 未含 `*.html`（W13 新增的报告页不会进 wheel）。已修。
3. `relaypatch/validation/package-check.json` 已过期（记的是 20,841 B / sha `6de67301…`，与实际 dist 文件 62,563 B / `fc596fac…` 不符）。已用重建 wheel 的新 hash 与范围刷新。
4. 探针证据不再存报错原文（见上）。

## 局限与待办（Blockers，如实列出）

- R6 终审 FAIL（2026-11-29）；R7 返工进行中（P1-R6-01 子 netns 进程残留 OPEN、P2-R6-02 W11 状态更正本轮进行，见 R7 更新；费用范围已修正、正式实验维持 INCONCLUSIVE、W09 范围路径 (b) 已采用、主张已同步、发行候选待 R7 终审后重建）。GitHub 上传只在 `FINAL_VERDICT: PASS` 时进行；R6 为 FAIL，本轮不上传。
- 只在 Linux x86_64 + Python 3.12.3 上测过；Python 3.11 与 Windows 均为 NOT_RUN（未猜测兼容）。
- 费用口径（R5）：$12.1531821 为可恢复下界；真实总额未完全测量（同价重跑缺口下界 $0、条件性时间窗上界 $0.4398532、依赖 A1/A2 的结构性上界 $8.5891717、最佳估计约 $0.0013；410 次 live3 运行费用 unknown，持有 $0.9551872；G3 分拆：OpenAI 64 笔 $1.1534336 计入 live3，DeepSeek 21 笔 $0.9289728 归属 live2；情景上界：条件 $14.7016561、严格结构 $22.8509746、无假设 $26.3923396，仅在假设下成立；CPAO 部分值）；费用均为 list-price 估计，invoice unknown。
- live3 的 DeepSeek 反代臂（免费裸 id）约 2026-11-30 免费窗口结束后不可复现；发行候选的 DeepSeek 实测走的是官方 API（deepseek-flash），不受此限。
- 三项判断调用的 R3 裁决：(a) harness-error 覆盖规则 ACCEPTED，已关闭（263 条 harness-error 运行计作失败；符合排除口径的是 S2a）；(b) 已知费用恢复 ACCEPTED，完整区间 NOT ACCEPTED AS COMPLETE；(c) 成本完整性为 PASS 的必要条件 ACCEPTED，裁决器已修、verdict 已改 INCONCLUSIVE，但 R3 Drive 侧为旧版、GPT 未取得验证（R4 已补传，SHA 见 `artifacts/R1/review_package.md` R4-05）。
- W11 安全合同未全部关闭（R6 终审 P1-R6-01 OPEN；P2-R6-02 更正见 R7 更新）：网络命名空间隔离 + 文件访问 mount cover（R6 扩至 20 目标）+ 资源限制 CPU 120 s / 地址空间 2 GiB / 进程数 256 / 文件描述符 256 按 R5/R6 实测成立；进程树终止有边界——进入子 netns 的后代进程不受 sweep 覆盖，run 结束后可存活；剩余局限：具名路径遮盖非完整文件系统（/tmp 外部工作树可读）、degraded 宿主拒绝全部验证、/etc/crontab 未行使、无 seccomp/cgroups。整体发行仍待 R7 终审；R6 终审 FAIL，不批准公开发行。R8 更正（2026-11-29，P1-R7-01）：进程数限制在全局 root 映射下失效已修（降权 + 沙箱内 NPROC，证据 `artifacts/R8/p1_r7_01_fix.md`）；子 netns 逃逸的创建现已被降权直接拒绝（见 R8 更新）；W11 全部执行安全性质 NOT CLOSED，整体发行仍待 R8 终审。R9 更正（2026-11-29，P1-R8-02）：降权身份改为专用沙箱身份（subordinate 优先、否则保留范围首个空闲可映射 id），supplementary groups 在创建 user namespace 前清空；W11 全部执行安全性质 NOT CLOSED，整体发行仍待 R9 终审。R10 更正（2026-11-29，NETNS 表述，Worker B）：“命令无法再创建嵌套网络命名空间”不准确——组合 CLONE_NEWUSER|CLONE_NEWNET 可成功创建真实嵌套 netns；PID-namespace 清理仍覆盖其后代（组合标志回归测试通过，证据 `artifacts/R10/extra_fixes_r10.md`）；W11 全部执行安全性质 NOT CLOSED，整体发行仍待 R10 终审。
- Wheel 跨构建不保证逐字节相同：同一树两次重建大小相同（103,662 B）但 hash 不同；发行候选以实际安装测试的那个 wheel（sha `a0c54013…`）为准，不以重建 hash 为准。
- 工具（tools）与会话（session）能力已声明但未探针；Anthropic 与 Gemini 无 live 适配器；原生通道（token IDs / KV / latent）一律 Unsupported；MCP/LangGraph/A2A 属计划中的 R2（W15–W17）。

## 能力表

`artifacts/W14/capability_matrix.json`（由 `make_capability_matrix.py` 从 W08 表 + W09/live3/RC 证据派生）：openai 与 deepseek 的 text/usage/timeout/model_id 已探针（证据：RC 探针 sha `cb32ed5f…`，另有 W09 与 live3 先证）；anthropic/gemini 未探针；tools/session 全未探针；native 三项全 false。B2 标注与费用口径见该文件的 `experiment_conditions`（B2_LIVE_CACHE_EFFECT: NOT_ESTABLISHED；B2_OFFLINE_BYTE_ACCOUNTING: MEASURED）与本文件上文“决定（R4 改写）”。
