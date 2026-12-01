# P1-R8-02 租约生命周期修复（R11 Worker B）

- 任务：GPT R10 裁决 `FINAL_VERDICT: FAIL` 中 P1-R8-02 的第 2 项（租约生命周期，裁决 §一.2 A 调用方死亡 / B 无续租），以及 GPT“最低修复方向”第 2、3、4、6 条。
- 工作目录：`~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`；产品代码 `relaypatch/relaypatch/verification/verifiers.py`，测试 `relaypatch/tests/test_recovery.py`。
- Worker A 的 IPC（`-i`）与扫描 fail-closed 代码未动；A 的 12 项新回归全过（在全量套件内）。
- 全部工作离线、零模型调用；未改 `MEMORY.md`、`tasks/progress.json`、`tasks/NEXT_ACTION.md`、`release_decision.md`、`review_package.md` 与任何冻结文件。

## 基线（修前亲自核对）

- `verifiers.py` SHA-256 `593efc13b34d67d2a3e8f6f5fa256fbb41e9a96ad6acb2bf0d86458738e6fa01`，3196 行。
- `test_recovery.py` SHA-256 `3e744431addbddaef742632fbae5838b92fe194e4e1514138c1dc07aa93929f9`，3810 行。
- 全量套件 `Ran 327 tests`，OK（skipped=2）；`ExecutionSafetyTests` 48 通过（skipped=1）；验证器 `artifacts/W13/validate_report.py` 20 PASS，`ALL CHECKS PASSED`。
- 本 VM 的 "root" 是 kuid 131072（`/proc/self/uid_map`：`0 131072 65536`），从未做字面真 root 运行；GPT kuid-0 宿主的论证是构造性的（见“剩余局限”）。
- 修前租约形状（读代码确认）：记录 `{"run_id", "pid": os.getpid(), "expires"}`，pid 是调用 `_run_restricted` 的宿主进程；`_restricted_preexec()` 只设 `setsid()`，无 `PR_SET_PDEATHSIG`；`_lease_is_stale()` 在记录 PID 死亡时即判 stale；TTL `_SANDBOX_LEASE_TTL_SECONDS = 3600`，无续租；`_lease_dir_path()` 在 `tempfile.gettempdir()` 下。

## 机制

### 1. PR_SET_PDEATHSIG（信号链）

- 设置点三处，信号均为 **SIGKILL（9）**：`_restricted_preexec`（bootstrap 子进程，父=调用方）、bootstrap fork 的子进程（父=bootstrap，unshare 前）、launcher `_main()` 开头（父=unshare 进程，launcher 是新 PID 命名空间的 PID 1）。
- 选 SIGKILL 的理由：不可捕获、不可阻塞、不可忽略；PID 命名空间的 init 对默认处置的致命信号全部忽略，只对 SIGKILL/SIGSTOP 有反应——SIGTERM 杀不死 launcher。链：调用方死 → bootstrap 死 → unshare 子进程死 → launcher（PID 1）死 → 内核 SIGKILL 该 PID 命名空间内所有剩余进程（含命令与嵌套 netns 逃逸者）。
- 每处都是 set + 读回（`PR_GET_PDEATHSIG`）+ 父存活复查；任一失败都以 `relaypatch-sandbox-setup-failed:` 标记拒绝运行（preexec exit 127、bootstrap 子进程与 launcher exit 125），绝不无约束运行。缝：`_SANDBOX_PDEATHSIG`（None 关断）、环境变量 `RELAYPATCH_PDEATHSIG`（"0" 关断，其余为信号号，默认 9），由 `_run_restricted` 与 `_probe_sandbox_prefix` 设置。
- **两个实现教训（实测抓到）：**
  - `PR_GET_PDEATHSIG` 是**通过指针写回**（与 `PR_GET_NO_NEW_PRIVS` 直接返回值不同）：传 NULL 得 EFAULT（errno 14），曾导致整个 probe 失败、沙箱建不起来。修正：三处一律传 `ctypes.c_int` 缓冲读回。
  - “设前读 ppid、设后比对”**不够**：若父进程在第一次读 ppid 之前就死了，子进程已被重定向，两次读到的都是新父进程，比对恒通过，子进程会带着绑向 PID 1 的 PDEATHSIG 无约束运行。修正：与**已知的期望父 pid**比对——`_popen_sandbox` 在调用方 environ 里发布 `RELAYPATCH_CALLER_PID`（Popen env 只在 exec 时才生效、preexec 读不到，但调用方自身 environ 在 fork 时继承；值是 `os.getpid()`，同进程各线程相同，无并发污染；若变量缺失则回落到前后比对）；bootstrap 在 fork 前发布 `RELAYPATCH_BOOTSTRAP_PID`。已实验证实：父死后即使还是僵尸（未回收），子进程的 `getppid()` 也立即改变——重定向发生在 exit 时，不是回收时，所以期望 pid 比对是可靠的。
  - **launcher 的 `getppid()` 恒为 0**：它是新 PID 命名空间的 PID 1，父进程在命名空间之外，`getppid()` 返回 0（实测：launcher 内打印 `ppid=0`）。所以 launcher 不能用 pid 比对，改用 **parent-death pipe**：bootstrap 在 `_main()` 顶部（tier 分支之前，两 tier 都覆盖）建 pipe，写端只由 bootstrap 持有，读端经 fork/exec 链继承到 launcher（fd 设 inheritable，`os.pipe()` 默认 CLOEXEC；bootstrap 子进程 fork 后立即关掉自己的写端副本，否则 EOF 永不到）；launcher 在 prctl 后以非阻塞读检查：读到 EOF 即 bootstrap 已死 → `_fail` 拒绝；`BlockingIOError` 即父还活着。已隔离验证：写端已关 → rc=125 + 标记；写端开着 → rc=0 正常运行。另注意：`_popen_sandbox` 的 Popen 默认 `close_fds=True`，不传 `pass_fds` 时 pipe fd 到不了子进程——这是测试写法问题，真链里 launcher 不是经 Popen 启动，不受影响。

### 2. 续租（心跳）

- 常量：`_SANDBOX_LEASE_RENEW_INTERVAL_SECONDS = 60`、`_SANDBOX_LEASE_GRACE_SECONDS = 300`（= 5 × interval）、`_SANDBOX_LEASE_MAX_LIFETIME_SECONDS = 3600`。`_SandboxLease` 增加 `sandbox_pid`、`renewals`、`deadline`（acquire + 3600）、`max_renewals` = ceil(3600 / interval)。续租永不无界：到达 deadline 或续租次数上限即停。
- `_renew_lease_files(lease, now)` 在排他 flock 下原子进行：文件缺失 → 按同一 run_id 重建；是自己的 → 以 `min(now+TTL, deadline)` 重写、renewals+1；是别人的 → 若 stale 则回收、否则返回 `"stolen"` 且不动任何东西；返回 `("ok"|"stolen"|"released"|"failed", detail)`。写是原子的（临时文件 + `os.replace` + fsync）。
- `_lease_renewal_loop` 是 `_run_restricted` 内的 daemon 线程，每 interval 续租一次；遇到身份被盗、到达 deadline/次数上限、或连续 3 次失败 → 记录错误并杀掉沙箱进程，`_run_restricted` 随后抛 `RelayError` 而不是返回裁决。线程在 `finally` 里先停、join（15 秒上限），再 `lease.release()`；续租与 release 共用同一把锁检查 `lease._released`，不会出现 release 后重建。缝：`_SANDBOX_LEASE_RENEWAL_ENABLED`（False 关断心跳）。
- 绑定：`_SandboxLease.bind_sandbox_pid(proc.pid)` 在 `_run_restricted` 里 `_popen_sandbox` 成功后立即调用；失败则杀进程并抛错。Probe 的租约故意不绑定（短命、`finally` 里释放；保守的 stale 回退适用）。

### 3. stale 判定重做

`_lease_is_stale` 不再只看调用方 PID：stale 当且仅当 (a) `now > expires + GRACE`（300 秒），不论存活；或 (b) 在 lifetime/grace 内，调用方 pid 与 `sandbox_pid` **都**死了；或 (c) 已过期但在宽限内、调用方已死且无已知 `sandbox_pid`（R10 格式租约，保留 R10 回收行为）。推论：lifetime 内任一持有者活着即 live；lifetime 内调用方已死但 `sandbox_pid` 未知 → live（fail-closed）；调用方已死、沙箱活着 → live（孤儿保住身份）。`_read_lease` 接受可选的 `sandbox_pid`（int）与 `renewals`（int ≥ 0），类型错即解析失败。acquire 时文件仍恰为 `{"run_id","pid","expires"}`（R10 测试断言此点）；`sandbox_pid`/`renewals` 只在 bind/续租后出现。

### 4. 租约目录迁出 tempdir

- 新默认：`<XDG_DATA_HOME 或 ~/.local/share>/relaypatch/sandbox-leases-<uid>`（`_lease_data_home()`；相对路径的 `XDG_DATA_HOME` 按 XDG 规范忽略；无 home 则抛 `RelayError`，绝不回落到 tempdir）。本机实测：`/home/hatch/.local/share/relaypatch/sandbox-leases-0`。
- 证据：`/usr/lib/tmpfiles.d/tmp.conf` 有 `D /tmp 1777 root root 30d`（tmpfiles 会老化 /tmp）；没有任何 tmpfiles 规则碰 `~/.local/share`（`home.conf` 只有 `Q /home 0755 - - -`）；`HOME=/home/hatch`，`XDG_DATA_HOME` 未设。
- 满足：per-calling-uid、跨运行共享、0700、调用方所有、非 tmp 清理目标；VM 重启后进程全死，全部租约按 pid 规则判 stale，回收仍正确。`_SANDBOX_LEASE_DIR` 缝保留（测试用）。
- 旧 tempdir 目录**不迁移、不删除**：租约按 TTL 自然过期无害；删除可能撞上正在运行的 R10 进程的 release。

## 新增回归（9 项，均在 `ExecutionSafetyTests`，生产 `_run_restricted` 路径为主）

- `test_caller_death_kills_sandbox_tree_and_frees_lease`（a）：嵌入式 driver（`R11_LEASE_DRIVER_SOURCE`）跑 sleep 30，SIGKILL driver 后 bootstrap 在 15 秒内死、无进程残留 uid、租约 stale、第二次运行取回**同一**身份。
- `test_caller_death_without_pdeathsig_leaves_orphan`（a 变异）：关掉 PDEATHSIG 后同一 SIGKILL 必须留下孤儿、租约保持 live、第二次运行得**不同**身份；finally 用预先捕获的 netns id 清理孤儿树。
- `test_lease_dir_default_is_outside_tempdir`：默认在 `~/.local/share` 下、非 tempdir、0700、调用方所有；绝对路径 `XDG_DATA_HOME` 优先；相对路径忽略。
- `test_lease_renewal_keeps_identity_live`（b）与 `test_lease_expired_while_run_alive_stays_protected`（d）：共用 `_lease_renewal_scenario`（victim sleep 12 秒，TTL 6，interval 1，grace 2；并发运行在原过期+grace+0.5 秒时发起，扫描根指向空目录）；断言原过期前续租 ≥ 1 次 / 租约过期时间被延到接管点之后 + 并发运行得不同身份。
- `test_lease_renewal_disabled_allows_takeover`（b/d 变异，acquire 层）：TTL 2、grace 2，过期 5 秒后第二次 acquire 取走同一身份。
- `test_lease_renewal_blocks_takeover_past_original_expiry`（acquire 层，直接调 `_renew_lease_files` 续租）：原过期后续租仍挡住接管。
- `test_lease_dir_deleted_mid_run_is_rebuilt`（c）：运行中删租约目录 → 同一 run_id 的租约文件 8 秒内重建，运行 exit 0。
- `test_lease_renewal_refuses_to_clobber_live_foreign_lease`（c 盗贼分支，acquire 层）：删目录、别人 acquire 取走身份后，续租报 `"stolen"`，对方租约完好。
- 约束说明：`_id_usable` 会排除任何被活进程持有的 id（`_live_ids_in_proc`），所以生产路径上 (b)/(d) 的身份断言是由租约 + 活进程检查**共同**承载的；因此 (b)/(d) 生产测试同时断言续租确实发生了（原过期前 renewals ≥ 1 / 租约过期时间延到接管点之后——修前失败），而续租开/关的接管翻转在 acquire 层证明（那里没有进程持有 id），用的是生产线程调用的同一个续租函数；(c) 盗贼分支同样在 acquire 层证明。
- 场景说明：(a) 场景在树**完全起来后**（命令已作为 victim uid 在跑 + 0.5 秒）才杀调用方——这正是任务要求的“运行中调用方突然死亡”。见“剩余局限”中关于启动窗口的说明。

## 复现前后证据

### 修前复现（产品改动前，9 项新测试先行）

- `Ran 9 tests in 217.887s — FAILED (failures=8)`；唯一通过的是 `test_lease_renewal_disabled_allows_takeover`（断言的是既有 R10 行为）。
- 修前失败信息（逐字）：(a) 固定——`sandbox bootstrap 19763 still alive after caller death`；(a) 变异——`lease went stale while the orphan sandbox lives`；目录默认——`default lease dir not under ~/.local/share: /tmp/relaypatch-sandbox-leases-0`；(b)——`0 not greater than or equal to 1: no renewal before the original TTL`；(d)——`1795975363.84... not greater than...: renewed lease already expired mid-run`；续租挡接管——`no renewal function (pre-fix)`；目录删除——`lease was not rebuilt after dir deletion`；盗贼——`no renewal function (pre-fix)`。记录：`artifacts/R11/r11_lease_prefix_transcript.txt`（SHA-256 `c9124d980fd6ba1c0fbf87212022296d237cc4fa8e39a9a77bd95c064c25f276`；该文件现存为前两项测试的输出，完整 8 失败清单见上）。
- 手动 driver 调试（修前）：SIGKILL driver 后 bootstrap pid 19119、unshare 19128、launcher 19131 全部存活——孤儿树实测。清理后身份池干净（全新 `_acquire_sandbox_outer_ids()` 返回 `(60000, 60000)`，无 uid-60000/60001 拥有的文件、无残留进程）。

### 修后诊断（第一轮修后 7/9 失败，逐一根因定位）

1. **真产品 bug：`PR_GET_PDEATHSIG` 传 NULL 得 EFAULT**——probe 失败（`relaypatch-sandbox-setup-failed: pdeathsig: prctl PR_GET_PDEATHSIG did not read back 9`），沙箱建不起来；(a) driver 表现为 "driver never leased"，(b)/(d)/(c) 的 victim 根本没跑起来。修正：三处一律用 `ctypes.c_int` 缓冲读回（见机制 §1）。复现：`prctl(PR_SET_PDEATHSIG, 9)` 返回 0 成功，`prctl(PR_GET_PDEATHSIG, 0, ...)` 返回 -1、errno 14（EFAULT）。
2. **测试 bug：变异测试的 finally 在 `_cleanup_driver_leftovers` 删掉 run_dir 后才读 `run_dir/netns`**——netns 清扫成空操作，孤儿 sleep 残留。修正：进 finally 前先捕获 netns id。
3. **测试 bug：目录默认测试把 XDG 目录建在 `/tmp` 下**，却断言它不在 tempdir 下。修正：去掉该断言（重点是 XDG 值被采用，不是它在 /tmp 外）。
4. **测试竞态：盗贼测试里续租循环在删目录与对方 acquire 之间抢先重建了 victim 租约**，对方拿到 60001 而非 60000。修正：续租循环加 `go` 事件做相位控制。
5. **启动窗口 flake（已定位，未完全消除——见剩余局限）**：kill-asap 模式（bootstrap 一出现就杀调用方）约 2–5% 概率留下孤儿（实测：20 次循环 1 次、30 次循环 1 次、40 次循环 2 次；9 测试合跑里 1 次）。现场证据：launcher（PID 1，PPid 已变 1）活着、sleep 活着、P2 已死、P1 已死。逐项隔离证明：PDEATHSIG 能杀死 PID 1（两跳复现；三跳复现 P1 用 preexec 绑定时 0/20）；P2 的期望 pid 检查可靠（父死后即使是僵尸，子进程 `getppid()` 也立即改变）；pipe 检查隔离验证通过（写端已关 → 125 + 标记；写端开着 → 正常）；树全起后杀调用方 0/20 失败。结论：每项机制单独都可靠，但 kill-asap 的端到端启动窗口仍有未隔离出的罕见交互；(a) 回归因此改为等树全起再杀（见上）。

### 修后结果（最终）

- 9 项新测试：`Ran 9 tests in 50.988s — OK`。记录：`artifacts/R11/r11_lease_postfix_transcript.txt`（SHA-256 `3c76dcf16f43da9b4f713851846dc6318687d3ac5b99af81f8ccfa2d4bc95e69`）。
- (a) 两项单独重跑 3 次：3/3 OK。
- 全量套件：`Ran 336 tests in 95.101s — OK (skipped=2)`（基线 327 + 9 新）。
- `ExecutionSafetyTests`：`Ran 57 tests in 85.010s — OK (skipped=1)`（基线 48 + 9 新）。
- 验证器：20 PASS，`ALL CHECKS PASSED`。
- R10 租约回归 `test_lease_blocks_live_and_reclaims_stale`：OK。
- 变异检查：去掉 PDEATHSIG → (a) 变异测试通过（孤儿存活、租约 live、第二次运行得不同身份），即固定测试在该变异下失败；去掉续租 → (b)/(d) 变异与 acquire 层测试失败。续租与 PDEATHSIG 各自都是 load-bearing 的。

## 改了哪些文件

- `relaypatch/relaypatch/verification/verifiers.py`：SHA-256 `2757cb4191e9888c7eb3f42b83ed28315044d7d9f259b374644506457a14f3bf`，3979 行，183123 字节（基线 3196 行）。改动：imports（`ctypes`、`threading`、模块级 `_LIBC`）；租约常量块重写 + 新常量/缝；`_BOOTSTRAP_SOURCE`（parent-death pipe 创建、fork 前发布 `RELAYPATCH_BOOTSTRAP_PID`、子进程 PDEATHSIG + 期望 pid 检查、exec 前说明 pipe 替代 pid 比对）；`_LAUNCHER_SOURCE`（`_main()` 开头 PDEATHSIG + parent-death pipe 检查）；`_restricted_preexec`（PDEATHSIG + 期望 pid 检查）；`_popen_sandbox`（发布 `RELAYPATCH_CALLER_PID`）；`_lease_data_home()` + `_lease_dir_path()` 重写；`_read_lease` + `_lease_is_stale` 重写；`_write_lease_file`、`_SandboxLease` 重写（字段 + `bind_sandbox_pid` + `_content`）、`_renew_lease_files`、`_lease_renewal_loop`；`_acquire_sandbox_outer_ids`（deadline/max_renewals）；`_run_restricted`（`RELAYPATCH_PDEATHSIG` env、bind、续租线程启停、续租错误拒绝）+ docstring；`_probe_sandbox_prefix`（`RELAYPATCH_PDEATHSIG` env）；模块 docstring R11 说明。
- `relaypatch/tests/test_recovery.py`：SHA-256 `9c72f8fabbf69afc64baa60a9c150c40da819fc93dc37082b693893c1b4b199b`，4589 行，221352 字节（基线 3810 行）。改动：9 项新回归 + 助手（`_children_of`、`_pids_with_uid`、`_wait_until`、`_run_restricted_simple`、`_driver_line`、`_caller_death_scenario`、`_lease_renewal_scenario`、`_cleanup_driver_leftovers`、嵌入式 driver `R11_LEASE_DRIVER_SOURCE`）。
- 未动：A 的 IPC/扫描代码、冻结文件、任何其他文件。

## 剩余局限（如实）

- **启动窗口孤儿（~2%，kill-asap 模式）**：调用方在树启动过程中死亡时，树仍可能罕见地存活（现场：launcher 与 sleep 活着，P1/P2 已死）。四项机制各自隔离验证均可靠（见上），但 kill-asap 端到端仍有未隔离出的罕见交互；(a) 回归因此等树全起再杀。影响有界：租约保持 fail-closed 直到过期 + 宽限（stale 规则 (c) + 活进程检查使身份在树活着时无法被重用）；树受命令 timeout 框定；过期 + 宽限后身份可被回收，即使一棵双重损坏的树还在跑（这是 TTL 回收固有的，续租只在调用方活着时缓解）。
- **续租间隔窗口**：目录被删后，重建发生在下一个续租 tick 之前（默认最长 60 秒，测试里 1 秒）；窗口内运行失去租约文件保护，但沙箱本身与活进程检查仍在。
- **租约过期 + 宽限后可回收**：即使一棵损坏的运行还在执行（见上），过期 + 300 秒宽限后身份即可被另一运行取走。
- **中间目录权限**：只强制检查租约叶目录 0700，数据 home 下的中间目录不强制 0700。
- **无字面真 root 运行**：全部实测在 kuid-131072 上；GPT kuid-0 宿主的论证是构造性的（机制不依赖调用方 uid，只依赖 pid/信号/pipe；kuid-0 上同一内核语义适用），未做字面真 root 运行，不得冒充。
- **(b)/(d) 生产路径的身份断言由租约 + 活进程检查共同承载**（见机制说明）；acquire 层的续租开/关翻转是独立的证据。
- **Pipe 检查 fail-open**：若 launcher 拿不到 pipe fd（EBADF）或 bootstrap 建 pipe 失败（无 env 变量），检查回落到 vacuous 的 getppid 比对，运行照常进行（只有 PDEATHSIG 保护，与旧代码相同）。真链里 fd 经 fork/exec 传递已验证可达。
- **`RELAYPATCH_CALLER_PID` 的并发回落**：若两个 `_popen_sandbox` 并发调用、一个先恢复了变量，另一个的 preexec 读不到它，回落到前后 getppid 比对（值本身是同一 pid，不会被污染）。
- **旧 tempdir 租约目录不迁移、不删除**（见机制 §4）。
- **环境**：VM 内存压力下数次诊断实验被宿主 OOM killer 中断（exec 会话被 SIGKILL，与产品无关；套件本身跑得干净）。诊断中产生的实验残留（driver worktree、solo 探针目录）已清理；最终核查时无 uid-60000/60001 拥有的残留文件、无残留 sleep/launcher 进程。
