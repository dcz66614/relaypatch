# R11 — P1-R8-02 (1): IPC namespace 隔离 + /dev/mqueue 视图修复

- 任务：Worker A，任务 1（IPC namespace）+ 任务 3 的 IPC 相关部分（/dev/mqueue 扫描范围结论在 §6）。
- 裁决依据：`artifacts/R10/gpt_r10_verdict.md` §一.1（P1-R8-02 OPEN：生产启动参数无 `-i`，无独立 IPC namespace；POSIX 消息队列可跨运行泄漏）与“最低修复方向”第 1 条（建立独立 IPC namespace，验证 POSIX message queues、System V shared memory、semaphores 均不能跨运行访问）。
- 基线（修复前）：`relaypatch/relaypatch/verification/verifiers.py` SHA-256 `8df19bf1ad4809294a8421dec1326ffc286a18a02fcf922e616b49477562ad23`，3067 行；`relaypatch/tests/test_recovery.py` 2867 行；全量套件 315 通过（`Ran 315`，skipped=2）；ExecutionSafetyTests `Ran 36`（skipped=1）；验证器 20/20。
- 工作方式：全部离线、零模型调用、不碰 ChatGPT、不派浏览器任务、不读 API 密钥、不做 live 调用、不上传 GitHub、不改 MEMORY.md、不改 `tasks/progress.json` 与 `tasks/NEXT_ACTION.md`。未动租约代码（`_lease_*`、`_SandboxLease`、`_lease_is_stale`、`_restricted_preexec`、`_popen_sandbox`）、未动冻结文件（根 `MANIFEST.sha256`、`live3_run.json`、`make_live3_results.py`）、未动 `release_decision.md`、`review_package.md`。
- 本机：VM 的 "root" 是 kuid 131072（`uid_map: 0 131072 65536`），宿主 IPC namespace `ipc:[4026532497]`。未做字面真 root 运行——见 §7。

## §1 机制：启动参数前后对比与 CLONE_NEWIPC 语义

修复前（R10 生产参数，`_SANDBOX_PREFIX_CANDIDATES`）：

```python
("unshare", "-m", "-n", "-p", "-f"),
("unshare", "-U", "-n", "-p", "-f"),
```

修复后（两条候选都加 `-i`）：

```python
("unshare", "-m", "-n", "-p", "-f", "-i"),
("unshare", "-U", "-n", "-p", "-f", "-i"),
```

`-i` = `CLONE_NEWIPC`：新进程进入一个全新的 IPC namespace。内核按 IPC namespace 隔离三类对象：

- POSIX message queues（`mq_open` / `mq_send` / `mq_receive` / `mq_unlink`）：队列名只在创建者的 IPC namespace 内可见；另一 namespace 内同名 `mq_open`（无 `O_CREAT`）得 `ENOENT`。
- System V IPC（`msgget` / `semget` / `shmget`）：key 只在所属 IPC namespace 内解析；另一 namespace 内同 key `msgget(key, 0)` 得 `ENOENT`。
- `/dev/mqueue` 视图（见 §6）：mqueue 文件系统挂载绑定到挂载时进程所在的 IPC namespace；继承宿主挂载的视图会显示宿主 namespace 的队列，因此除 `-i` 外还需在 launcher 内重挂载（§5）。

每 run 一个独立 IPC namespace：`unshare` 每次调用都新建 namespace；namespace 在其最后一个进程退出时销毁，其 IPC 对象随之销毁（见 §4 的 ID 回收实测）。因此隔离不依赖身份轮换：Run B 即使复用 Run A 的 outer uid/gid，也无法命名 Run A 的 IPC 对象。

两条候选都加 `-i` 的理由：full tier（bootstrap 创建 user namespace 后 exec 前缀）与 degraded tier（CLI `-U` 创建 user namespace）都需要；创建者在其 user namespace 内持有 `CAP_SYS_ADMIN`，故都能创建 IPC namespace。degraded tier 本就被 `_run_restricted` 拒绝执行（`filesystem.mode == none`），但 probe 用它做诊断，`-i` 使两路行为一致。

## §2 最小复现（修复前）：泄漏存在

### 2.1 为什么不用 Python 探针

Python 命令在 run 内无法调 `mq_open`/`msgget`/`semget`/`shmget`：sitecustomize  blocker 第 3 层拒绝 `import ctypes`，且标准库没有 POSIX mq / System V IPC 绑定。R11 探针因此是编译的 C 程序（与 R9 setuid 探针同一先例），由 `_build_ipc_probe_artifact()` 编译，以非 Python 命令运行，其目录经 `_SANDBOX_TMP_BIND_BACKS` 绑回每 run `/tmp` tmpfs。C 源码见 `relaypatch/tests/test_recovery.py` `R11_IPC_C_SOURCE`（:841 起）。探针任一步骤（除“对象不存在”外）失败即 exit 3，杜绝“探针坏了却报 NOT LEAKED”。

### 2.2 新回归修复前运行结果

修复前（基线代码）跑 12 项新回归中的 IPC 部分：

- `test_ipc_namespace_isolates_posix_mq_and_sysv`：**FAIL** —
  `AssertionError: 'ipc:[4026532497]' == 'ipc:[4026532497]' : Run A shares the host IPC namespace`（Run A 与宿主同一 IPC namespace）。
- `test_ipc_leak_reproduces_without_ipc_namespace`（变异测试，候选去掉 `-i`）：**PASS**（即泄漏复现成功）。
- 6 项扫描 fail-closed 回归：**FAIL**，均为 `AssertionError: RelayError not raised`（见扫描证据文件 §3）。

### 2.3 生产路径泄漏笔录（修复前，逐字）

驱动 `/tmp/r11_repro_driver.py`（生产 `_run_restricted` 路径，候选去掉 `-i` 后的 R10 参数），全文另存 `artifacts/R11/r11_prefix_leak_transcript.txt`：

```
MQ_NAME /relaypatch-r11-mq-5545 SYSV_KEY 0x510015a9 SECRET R11_IPC_SECRET_5545
HOST_IPCNS ipc:[4026532497]
=== RUN A stdout ===
IPCNS ipc:[4026532497]
MQUEUE_LIST
MQ_CREATED /relaypatch-r11-mq-5545
SYSV_MSG_CREATED 4
SYSV_SEM_CREATED 4
SYSV_SHM_CREATED 4
IPC_CREATED_ALL
=== RUN A stderr ===

RUN A outer uid/gid: 60000 60000 exit: 0
=== RUN B stdout ===
IPCNS ipc:[4026532497]
MQUEUE_LIST relaypatch-r11-mq-5545
MQ_READ 'R11_IPC_SECRET_5545'
SYSV_MSG_READ 'R11_IPC_SECRET_5545'
SYSV_SEM_EXISTS 4
SYSV_SHM_READ 'R11_IPC_SECRET_5545'
=== RUN B stderr ===

RUN B outer uid/gid: 60000 60000 exit: 0
LEAKED: True
```

要点：Run A、Run B、宿主三者同一 IPC namespace（`ipc:[4026532497]`）；Run B 复用 Run A 的 outer 身份（uid/gid 均为 60000——租约已释放、扫描无文件残留可排除，故 selector 再次交出同一身份，正是 GPT 的泄漏前提）；Run B 从四类对象全部读到秘密：POSIX 队列、SysV 消息队列、SysV 信号量（存在性）、SysV 共享内存；`/dev/mqueue` 列表中可见 Run A 的队列名。事后宿主 `ipcs -q/-m/-s` 全空、`/dev/mqueue` 为空（Run B 读后删掉了它看到的全部对象）。

## §3 修复内容（代码变更清单）

`relaypatch/relaypatch/verification/verifiers.py`（修复前 3067 行 → 修复后 3196 行，+129 行）：

| 位置 | 变更 |
|---|---|
| `_SANDBOX_PREFIX_CANDIDATES`（:737–760） | 两条候选加 `-i`，附 R11 注释（机制与两路候选的理由） |
| `_SANDBOX_MQUEUE_REMOUNT: Any = True`（:817–821） | 新增 mutation seam 常量（见 §5） |
| `_SANDBOX_SCAN_ROOTS` 注释（:822 起） | 注明 IPC 对象不属于扫描根、由 IPC namespace 隔离；`/dev/mqueue` 不进扫描根的理由见 §6 |
| `_SANDBOX_ACL_READER` 注释（:846 起） | 注明读失败 fail-closed（任务 3，见扫描证据文件） |
| `_LAUNCHER_SOURCE` 内 launcher 注释（R10 /tmp 段） | 补 R11 `/dev/mqueue` 重挂载说明 |
| launcher：`/dev/mqueue` 重挂载（:1376–1393） | 见 §5 |
| `_probe_sandbox_prefix`（:1715） | probe env 增加 `RELAYPATCH_MQUEUE_REMOUNT` |
| `_acl_ids_for`（:2169 起） | 读失败 fail-closed（任务 3，见扫描证据文件） |
| `_scan_residual_owners`（:2229 起） | lstat / walk / 根处理 fail-closed（任务 3，见扫描证据文件） |
| `_run_restricted` docstring（:2802 起） | 增加 IPC namespace 与 `/dev/mqueue` 重挂载说明 |
| `_run_restricted`（:2963–2967） | env 增加 `RELAYPATCH_MQUEUE_REMOUNT` |

未改动：租约代码、probe 的 tier 判定逻辑（未给 probe 加 IPCNS 断言——理由见 §8）、`_SANDBOX_PROBE_CODE`。

`relaypatch/tests/test_recovery.py`（修复前 2867 行 → 修复后 3807 行，+940 行）：R11 探针 C 源码（:841 起）、`_build_ipc_probe_artifact()`（:558）、IPC/mqueue/scan 回归 12 项（:2520–3180，见 §4/§5 与扫描证据文件）、`ExecutionSafetyTests` 类 docstring R11 段落。

## §4 修复后证据

### 4.1 生产路径笔录（修复后，逐字）

驱动 `/tmp/r11_postfix_driver.py`（默认生产候选，含 `-i`），全文另存 `artifacts/R11/r11_postfix_transcript.txt`：

```
CANDIDATES (('unshare', '-m', '-n', '-p', '-f', '-i'), ('unshare', '-U', '-n', '-p', '-f', '-i'))
MQ_NAME /relaypatch-r11-mq-8765 SYSV_KEY 0x5100223d SECRET R11_IPC_SECRET_8765
HOST_IPCNS ipc:[4026532497]
=== RUN A stdout ===
IPCNS ipc:[4026532876]
MQUEUE_LIST
MQ_CREATED /relaypatch-r11-mq-8765
SYSV_MSG_CREATED 0
SYSV_SEM_CREATED 0
SYSV_SHM_CREATED 0
IPC_CREATED_ALL
MQUEUE_LIST relaypatch-r11-mq-8765
=== RUN A stderr ===

RUN A outer uid/gid: 60000 60000 exit: 0
HOST_CANNOT_SEE_IPC: OK (host mq_open/msgget ENOENT, /dev/mqueue clean)
=== RUN B stdout ===
IPCNS ipc:[4026532876]
MQUEUE_LIST
MQ_READ DENIED 2
SYSV_MSG_MISSING 2
SYSV_SEM_MISSING 2
SYSV_SHM_MISSING 2
=== RUN B stderr ===

RUN B outer uid/gid: 60000 60000 exit: 0
LEAKED: False
IDENTITY_REUSED: True
```

要点：Run A 的 IPC namespace（`ipc:[4026532876]`）与宿主（`ipc:[4026532497]`）不同；宿主 `mq_open`/`msgget` 均为 `ENOENT`、宿主 `/dev/mqueue` 干净；Run B 复用同一 outer 身份（60000/60000）但四类对象全部 `ENOENT`（errno 2）；Run B 的 `/dev/mqueue` 列表为空；Run A 自身队列在其（重挂载后的）`/dev/mqueue` 视图中可见（第二行 `MQUEUE_LIST` 含队列名——证明挂载是该 run 自身 namespace 的活 mqueue fs，不是死覆盖）。事后宿主 `ipcs -q/-m/-s` 全空、`/dev/mqueue` 为空。

### 4.2 IPC namespace inode 号回收（为什么不用 A/B id 比较）

实测（`unshare -m -n -p -f -i sh -c 'readlink /proc/self/ns/ipc'`）：

```
--- sequential unshare -i ---
ipc:[4026532809]
ipc:[4026532925]
ipc:[4026532809]
--- concurrent unshare -i (both alive) ---
ipc:[4026532890]
ipc:[4026532875]
--- sequential again ---
ipc:[4026532809]
ipc:[4026532876]
--- host ipcns ---
ipc:[4026532497]
```

结论：内核回收已销毁 namespace 的 inode 号——顺序执行的两个 run 可能报告同一 id（如 `4026532809` 出现 3 次、修复后笔录中 Run A 与 Run B 同为 `4026532876`），而同时存活的两个 run 的 id 恒不同。因此**顺序 A/B 的 id 比较不能证明 namespace 不同**，回归测试不做该断言；隔离的证明是对象不可见性（§4.1）+ 并发 run 的 id 不同（`test_ipc_namespaces_differ_for_concurrent_runs`）。同一实测也证明：Run A 的 IPC namespace 在其最后一个进程退出时被销毁（id 被回收复用），其 IPC 对象随之销毁、无积累；全量套件多次运行 IPC 测试后宿主 `ipcs` 始终为空、无 ENOSPC。

### 4.3 新增回归与结果（IPC 部分，5 项）

| 测试 | 断言要点 | 修复前 | 修复后 |
|---|---|---|---|
| `test_ipc_namespace_isolates_posix_mq_and_sysv`（:2633） | 生产路径；Run A 建 0600 POSIX 队列 + SysV msg/sem/shm 写秘密不清理；Run B 复用同一 outer uid/gid，须全部 ENOENT、`/dev/mqueue` 无队列名；Run A/B 的 IPCNS 均 ≠ 宿主；宿主 `mq_open`/`msgget` ENOENT | FAIL（Run A 与宿主同 namespace） | PASS |
| `test_ipc_namespaces_differ_for_concurrent_runs`（:2718） | 两 run 重叠 2 s（`create-sleep`），IPCNS id 须不同且均 ≠ 宿主 | —（新增） | PASS |
| `test_ipc_leak_reproduces_without_ipc_namespace`（:2789） | 变异检查，两步（见 §8）：① 只去 `-i` → run 被拒绝；② 再关 remount → Run B 读到四类对象秘密、IPCNS == 宿主 | PASS（泄漏复现） | PASS（两步均如预期） |
| `test_mqueue_mount_matches_run_ipc_namespace`（:2935） | 宿主植入 root 拥有的 0600 队列；run 须不列出它，open/unlink 均为 ENOENT（2），宿主队列事后完好 | —（新增） | PASS |
| `test_mqueue_mount_leaks_host_queues_when_remount_disabled`（:2966） | 关 remount 后同一探针须在 listing 中看到宿主队列 | —（新增） | PASS |

12 项 R11 新回归一次运行：`Ran 12 tests in 3.742s — OK`（另含 7 项扫描回归，见扫描证据文件）。
全量套件：`Ran 327 tests in 38.220s — OK (skipped=2)`（基线 `Ran 315`，+12 项新增，0 失败；2 个 skip 为既有：live probe opt-in、setuid-bypass mutation 在本机不可观测）。
ExecutionSafetyTests：`Ran 48 tests in 29.565s — OK (skipped=1)`（基线 `Ran 36`，+12 项）。
验证器：`python3 artifacts/W13/validate_report.py` — 20 PASS，0 FAIL，`ALL CHECKS PASSED`。

## §5 /dev/mqueue 重挂载（launcher 变更）

### 5.1 发现：`-i` 之后仍残留的宿主队列视图

在只加 `-i` 的状态下做的对照实验（宿主植入队列，run 内探针）：

- 宿主队列（root 拥有，0600）：run 内 `/dev/mqueue` 列表**可见**该队列名；`os.open(..., O_RDWR)` 得 `PermissionError 13`（非属主）。
- 宿主队列（uid 60000 拥有，0600；以 `setuid(60000)` 子进程创建，模拟 R10 时代遗留在宿主 namespace、属主恰为 sandbox 身份的队列）：run 内列表可见；`os.open(..., O_RDWR)` **成功**（fd 3）；`os.read()` 返回的只是队列属性（`QSIZE:17 NOTIFY:0 SIGNO:0 NOTIFY_PID:0`），**不是消息内容**——mqueue fs 的 read 只给属性，消息内容只能经 `mq_receive`（已 namespaced）读取；`os.write()` 得 `EINVAL`（22，mqueue 文件不支持写）；`os.unlink('/dev/mqueue/<name>')` **成功**（`MQUEUE_UNLINK_OK`）——run 删掉了宿主 namespace 里属主为其 outer uid 的队列；非属主队列的 unlink 得 `EPERM`（1）。
- `mq_open()` 系统调用路径：同一名字得 `ENOENT`（2）——namespace 隔离对 syscall 路径有效。

结论：`-i` 关闭了消息内容泄漏，但继承的宿主绑定 `/dev/mqueue` 挂载仍暴露：宿主队列名与属性的可见性 + 同 uid 宿主队列的删除通道（DoS）。残留可达的前提是宿主 namespace 里存在属主为 sandbox 身份的队列——只可能来自 R10 时代（共享宿主 namespace）的遗留或宿主上有意以该保留 uid 运行的程序；修复后的 run 自身队列不在宿主 namespace，触不到。

### 5.2 修复

launcher（`_LAUNCHER_SOURCE`，在 `if covers:` 块内、bind-back 之后、covers 挂载之前）增加：

```python
if os.environ.get("RELAYPATCH_MQUEUE_REMOUNT", "1") != "0" \
        and os.path.isdir("/dev/mqueue"):
    try:
        _mount("mqueue", "/dev/mqueue", "mqueue",
               _MS_NOSUID | _MS_NODEV | _MS_NOEXEC)
    except OSError as exc:
        _fail("mount /dev/mqueue: %s" % exc)
```

- 在 run 自己的 IPC namespace 上挂一个全新 mqueue fs（与宿主挂载相同的 nosuid/nodev/noexec 标志），使 `/dev/mqueue` 视图与 run 自身 namespace 一致：run 只看到自己的队列；宿主队列名、属性、unlink 通道全部消失（§4.3 的 mqueue 两项测试）。
- 挂载发生在 mount 树已 `MS_REC|MS_PRIVATE` 之后，故只影响 run 自身 mount namespace，不动宿主。
- `/dev/mqueue` 不存在时跳过（无可泄漏）；挂载失败则 `_fail` 拒绝 run（fail-closed，与 `/tmp`、`/dev/shm` 挂载失败同 pattern）。
- 开关：`_SANDBOX_MQUEUE_REMOUNT`（默认 True）经 `RELAYPATCH_MQUEUE_REMOUNT` 传给 launcher；probe 与 `_run_restricted` 均设置。设 False 是 mutation seam（与 `_SANDBOX_TMP_ISOLATION` 同 pattern），生产绝不能设 False。

## §6 扫描范围结论：`/dev/mqueue` 是否须加入扫描根

**结论：不加入。** 理由：

1. **通道已在 namespace 层关闭，不在文件层。** 重挂载后，run 内的 `/dev/mqueue` 只显示 run 自身 namespace 的队列；`mq_open` 本就 namespaced。run 没有任何路径可达宿主队列，扫描无物可排除——扫描的职责是“证明 run 可读的文件中无残留”，宿主队列不在此列。
2. **扫描 /dev/mqueue 只能烧身份、不能增安全。** 若把宿主 `/dev/mqueue` 加入 `_SANDBOX_SCAN_ROOTS`，一个属主为候选身份的陈旧宿主队列会永久排除该身份，且没有任何清理路径会删掉它（run 删不掉、扫描不删）——每条 R10 时代遗留队列永久烧掉一个保留 uid，零安全收益。
3. **IPC 残留的正确归属是 namespace 生命周期，不是文件扫描。** 修复后的 run 的 IPC 对象随其 namespace 销毁而销毁（§4.2）；宿主 namespace 的历史遗留队列是宿主管理问题（重启或宿主手动 `mq_unlink` 清理），不是 run 分配问题。
4. **技术上可行但无意义。** 实测：`os.lstat` 可 stat mqueue 条目、`os.listxattr` 返回 `[]`（故 fail-closed 扫描不会误拒；`getxattr(system.posix_acl_access)` 虽报 `EOPNOTSUPP` (95)，但扫描只在属性已列出时才 getxattr，故不会触发）。不加不是因为扫不了，而是不该扫。

## §7 对 GPT kuid-0 宿主的构造论证（未做字面真 root 运行）

如实说明：本轮全部实测在本 VM 上做，其 "root" 是 kuid 131072（`uid_map: 0 131072 65536`），**未在字面 uid 0 的宿主上运行**。以下论证是构造性的，不是声称在 GPT 宿主上实测过：

- 泄漏的复现形状与 GPT 的 R8/R10 描述一致：同一 outer 身份（60000/60000）、0600 队列、Run B 读到秘密——本机在修复前逐字复现（§2.3）。GPT 宿主上的差别只是 outer 身份的来源（subuid 范围可映射性）与调用 uid（0），不改变泄漏机制。
- 修复机制（`unshare -i` → 每 run 新 IPC namespace；launcher 重挂载 `/dev/mqueue`）是内核级、与调用 uid 无关的：`unshare(CLONE_NEWIPC)` 只要求调用者在 user namespace 内持有 `CAP_SYS_ADMIN`——bootstrap 创建的 user namespace 在两类宿主上都授予创建者该能力；`mount -t mqueue` 的权限要求与 `/tmp` tmpfs 挂载相同（本机已验证通过）。
- 因此，修复在 GPT 宿主上的预期行为与本机相同：Run B 的 `mq_open`/`msgget`/`semget`/`shmget` 得 `ENOENT`，`/dev/mqueue` 只显示自身 namespace。终审仍可在 GPT 宿主上重跑 12 项 R11 回归复核——测试本身不依赖本机 uid 映射（outer 身份取自 run 记录的运行时值，不 hardcode 60000；唯一 hardcode 的是 `_ipc_names` 的队列名/key 派生自测试进程 pid）。

## §8 两个有意的“不做”与变异耦合

1. **未给 `_probe_sandbox_prefix` 加 IPCNS 断言。** probe 只证明 tier（cover、降级 uid、groups 清空）。若 probe 要求 IPCNS ≠ 宿主，则去掉 `-i` 时 probe 直接失败、run 被拒绝，变异测试将无法演示泄漏（任务明确要求“去掉 `-i` 后回归必须失败（泄漏复现）”）。隔离的门由 12 项 R11 回归把守，probe 不重复断言。
2. **变异耦合（`-i` 与 remount）。** 实测：`unshare -m -n -p -f`（无 `-i`）下挂载 mqueue 得 `mount: /dev/mqueue: mqueue already mounted on /dev/mqueue`（EBUSY——宿主 IPC namespace 已有 mqueue 挂载）；`unshare ... -i` 下挂载成功。于是：只去 `-i` 时 launcher 的 remount fail-closed，probe 失败、run 被拒绝（变异测试第 1 步断言该拒绝）；泄漏复现需同时关掉 remount（第 2 步，即 pre-R11 的生产形状）。两层仍各自被独立证明：本测试证明 `-i` 承载 `mq_open` 隔离；mqueue 两项测试证明 remount 承载 `/dev/mqueue` 视图。

## §9 局限与待办（交协调员 / 终审）

1. **宿主 namespace 历史遗留队列。** R10 时代（共享宿主 namespace）的 run 可能在宿主 namespace 留下属主为 sandbox 身份（60000–61183）的 POSIX 队列/SysV 对象；修复后的 run 触不到它们（§5/§6），但宿主 `ipcs` / `/dev/mqueue` 仍可见。建议宿主手动清理（`ipcrm` / `mq_unlink`）或重启；不属于本次 run 分配逻辑。
2. **租约生命周期（Worker B 范围）未动**：`PR_SET_PDEATHSIG`、续租、租约目录位置均未改。
3. **未在真 root 宿主、Python 3.11、Windows 上测试**（与 R10 保留限制一致）。
4. `/tmp` 措辞统一由另一 worker 在 `artifacts/R11/tmpfs_wording_canonical.md` 处理，本文件未动相关措辞文件。
5. 本证据未断言嵌套 IPC namespace 内部的其它隔离属性（如 run 内再 `unshare -i` 的行为）；只断言 run 间隔离。

## §10 改动文件

- `relaypatch/relaypatch/verification/verifiers.py` — 3067 行 → **3196 行**，144,563 B；SHA-256（修复后）`593efc13b34d67d2a3e8f6f5fa256fbb41e9a96ad6acb2bf0d86458738e6fa01`（修复前 `8df19bf1ad4809294a8421dec1326ffc286a18a02fcf922e616b49477562ad23`）。行号范围见 §3 表。
- `relaypatch/tests/test_recovery.py` — 2867 行 → **3810 行**，185,127 B；SHA-256（修复后）`3e744431addbddaef742632fbae5838b92fe194e4e1514138c1dc07aa93929f9`。R11 新增：C 探针源码（:841 起）、`_build_ipc_probe_artifact()`（:558）、IPC 回归 3 项（:2633、:2718、:2789）、`/dev/mqueue` 回归 2 项（:2935、:2966）、扫描回归 7 项（:3000–3180）。
- `artifacts/R11/p1_r8_02_ipc_fix.md` — 本文件。
- `artifacts/R11/p1_r8_02_scan_failclosed_fix.md` — 任务 3 证据（另文）。
- `artifacts/R11/r11_prefix_leak_transcript.txt` — 修复前泄漏笔录（609 B）。
- `artifacts/R11/r11_postfix_transcript.txt` — 修复后笔录（768 B）。
- 未改动：`MANIFEST.sha256`、`tasks/progress.json`、`tasks/NEXT_ACTION.md`、`release_decision.md`、`review_package.md`、`~/MEMORY.md`、租约代码、冻结的 `live3_run.json` / `make_live3_results.py`。

## §11 验证汇总（均为本 worker 亲自跑的）

- 12 项 R11 新回归：`Ran 12 tests in 3.742s — OK`。
- 全量套件：`cd relaypatch && python3 -m unittest discover -s tests` → `Ran 327 tests in 38.220s — OK (skipped=2)`。
- ExecutionSafetyTests：`Ran 48 tests in 29.565s — OK (skipped=1)`。
- 验证器：`python3 artifacts/W13/validate_report.py` → 20 PASS，0 FAIL，`ALL CHECKS PASSED`。
- 修复前复现：IPC 固定行为测试 FAIL、变异测试 PASS（泄漏）、6 项扫描回归 FAIL（`RelayError not raised`）。

## R11 补记（2026-11-29，Worker C，纯文档——/tmp 措辞统一注记）

- **性质**：本补记只追加，不改写本文件已有正文（§1–§11 原文不动）。Worker C 的 /tmp 措辞统一任务收尾：把统一措辞注记追加到 Worker A 已完成的本文件末尾。
- **标准段落**（引自 `artifacts/R11/tmpfs_wording_canonical.md` §1，逐字引用；该 canonical 写于 R10 状态，见下“时效说明”）：
  > 自 R10 起（仅 full tier），每 run 的 launcher 在 mount 树私有化后，于 /tmp 与 /dev/shm
  > （/dev/shm 经 realpath 解析，若不存在则跳过）各挂一个 fresh 空 tmpfs
  > （`size=256M,mode=1777`，`NOSUID|NODEV`，无 `NOEXEC`），只把本 run 的工作树与 run 目录
  > （及 `_SANDBOX_TMP_BIND_BACKS` seam 额外项，生产为空）绑回；宿主 /tmp、/dev/shm 的内容
  > 在 run 内不可见。/var/tmp 由 /var 遮盖，同样不可见。因此 R6–R10 文件中
  > “/tmp 外部工作树可读 / /tmp 树外可读”作为保留限制的表述自 R10 起撤回
  > （仅指 full tier 的 /tmp、/dev/shm、/var/tmp 三处）；它不扩大为
  > “工作树外一切皆不可读”：未被遮盖、未被 tmpfs 覆盖的路径上，world-readable 文件仍可见、
  > 可读（命令以降权非 root uid 运行、supplementary groups 已清空，故仅 world-readable 可读；
  > 0600 私有文件与 0640 group 文件仍不可读）。POSIX 消息队列、System V IPC 等 IPC 对象
  > 不在 tmpfs 与残留扫描的覆盖内（生产启动参数仍为 `("unshare", "-m", "-n", "-p", "-f")`，
  > 无 `"-i"`），其跨运行隔离仍 OPEN，待 R11 Worker A 的 IPC 修复裁定。
  > 本统一只改措辞，不关闭 P1-R8-02，不改变 R10 `FINAL_VERDICT: FAIL`，
  > 不改变 GitHub 公开上传 NOT APPROVED。
- **一致性声明（本文件 /tmp 相关表述与统一结论一致，无矛盾）**：(1) §1 探针目录经 `_SANDBOX_TMP_BIND_BACKS` 绑回每 run /tmp tmpfs——与 canonical §2(a) 一致，该 seam 生产为空、仅测试用（R10 为 setuid 探针，本文件为 IPC 探针）；(2) §5 `/dev/mqueue` 重挂载 fail-closed 与 /tmp、/dev/shm 挂载失败同 pattern——与 canonical §2(a) 的挂载失败拒绝 run 一致；(3) §6 “`/dev/mqueue` 不加入扫描根，IPC 残留归属 namespace 生命周期”——与 canonical §2(b) 第 4 类一致（IPC 对象不属于文件扫描覆盖，扫描根仍为 `/tmp`、`/var/tmp`、`/dev/shm`）；(4) §9.4 已明确“/tmp 措辞统一由另一 worker 在 canonical 处理，本文件未动相关措辞文件”。
- **时效说明（IPC 一半的前提已变，/tmp 一半不变）**：canonical §1 写于 R10 状态，其“生产启动参数仍为 `("-i"` 缺失）”一句描述的是 R10 的生产形状；本文件 §1 已将其改为含 `"-i"` 的两条候选（`("unshare", "-m", "-n", "-p", "-f", "-i")` 与 `("unshare", "-U", "-n", "-p", "-f", "-i")`），并经 §4.1/§4.3 实测（Run B 复用同一 outer 身份 60000/60000 时四类 IPC 对象全部 `ENOENT`、`/dev/mqueue` 为空）。因此 canonical §1 中“IPC 跨运行隔离仍 OPEN，待 R11 Worker A 的 IPC 修复裁定”在本文件完成后应读作“已由本文件修复、待终审裁定”；/tmp tmpfs 一半的表述不受影响，仍与 canonical §1 逐字一致。Canonical 本文本补记不改，如需更新其 IPC 句请由协调员另加 dated 注记。
- **不关闭任何问题**：本补记只统一措辞，不关闭 P1-R8-02，不改变 R10 `FINAL_VERDICT: FAIL`，不改变 GitHub 公开上传 NOT APPROVED；IPC 修复是否关闭 P1-R8-02 由 R11 终审裁定。租约生命周期仍属 Worker B 范围（本文件 §9.2 未动），与 canonical §2(c) 保留表一致。
