# R4：W11 真实操作系统沙箱（P1-R2-03 关闭）

工作员：R4-W11 隔离工程师。工作目录
`~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`。
全部工作离线、零模型调用；未重跑 244,980 次调用；未碰
`make_live3_results.py`、`live3.md`、`report.json`、`release_decision.md`。
所有数字以磁盘实测为准；本文件文字与磁盘不符时以磁盘为准。

## 0. 结论先行

选 **(a) 真实操作系统沙箱**，已实施。`_run_restricted` 现把每一条
可信命令放进一个全新的 user+network namespace
（`unshare -U -r -n`）再执行：命名空间里没有任何网络接口，
loopback 是 DOWN 的，所以运行内的任何进程——Python 或原生、不论
经哪条派生路径——都连不上任何网络。R3 的 Python 层加固全部保留，
降格为纵深防御，不再是隔离的执行者。

全量套件：**263 测试，三解释器全部 OK（各 1 跳过）**，基线 260 + 3
个新测试。变异验证：去掉沙箱后 3 个新沙箱测试全部失败（其中
sh 探针在无沙箱时真的连上了 8.8.8.8，即 R2 反例被复现）。

## 1. 两条路径的可行性评估（实测）

### 1.1 (a) 真实操作系统沙箱 —— 可行，已采用

本 VM 实测（2026-11-29，root，Python 3.12.3）：

| 探针 | 结果 |
|---|---|
| `unshare -n python3 probe`（外连 8.8.8.8:53、loopback、DNS） | socket() 可建（仅分配 fd），connect 全部 `Network is unreachable`，DNS `Temporary failure in name resolution` |
| `unshare -U -r -n python3 probe` | 同上；`ip link` 显示仅 `lo` 且 state DOWN |
| 沙箱内把 lo 拉起（`ip link set lo up`）后再探 | loopback `Connection refused`（无监听者），外网仍 `Network is unreachable`——拉起 lo 也出不去 |
| 沙箱内逃逸尝试：`ctypes` 打开 `/proc/1/ns/net` 后 `setns` | `PermissionError`——新 user namespace 内没有宿主 namespace 的 `CAP_SYS_ADMIN` |
| 沙箱内子进程的 netns id 与宿主对比 | `net:[4026532932]` vs 宿主 `net:[4026532499]`，不同 |
| 非 root（nobody）`unshare -U -r -n` | **失败**：`write failed /proc/self/uid_map: Operation not permitted`（`apparmor_restrict_unprivileged_userns=1`） |
| 非 root（nobody）`unshare -U -n` | **成功**，网络全断；worktree 读写正常（内核按真实 kuid 比对属主） |
| root 下 `unshare -U -n`（无 `-r`） | 进程变 nobody，root 拥有的 0700 worktree 不可读——不能单独用 |
| `bwrap --unshare-net ...` | **失败**：`bwrap: loopback: Failed RTM_NEWADDR: No child processes`，未跑任何命令 |
| firejail / seccomp 工具 | firejail 未安装；seccomp 无现成 stdlib 接口，未采用 |

结论：`unshare -U -r -n`（root）与回退 `unshare -U -n`
（非 root）两档覆盖本 VM 的两种运行身份；bwrap 在此 VM 上不可用，
不采用。沙箱只隔离网络，不隔离文件系统——文件隔离仍靠现有的
worktree 拷贝 + 补丁目录限制（不在本次阻断项内）。

### 1.2 (b) 默认禁用不可信代码执行 —— 不可行（会删掉验证器本身）

论证来自代码本身，不是偏好：

- `PatchVerifier` 的全部用途就是执行模型提供的补丁：补丁在可信
  测试命令的进程内运行（`verifiers.py`，`verify_code_task`）。
  “不可信代码”与“可信命令”是同一进程里的两层，命令白名单
  （`TrustedConfig`）早已存在且与补丁内容无关——白名单拦不住
  补丁代码。
- (b) 唯一自洽的读法是“拒绝执行任何会跑补丁的命令”，即停用
  `PatchVerifier`；那不是修复，是删除功能。
- (b) 即便实施也修不了 R2 反例：白名单里的
  `python3 -m unittest` 照样运行补丁，补丁的孙进程照样建 socket。
  (b) 对 P1-R2-03 的修复力为零。

因此选 (a)。(b) 的精神以 fail-closed 形式保留：沙箱建不出来时
拒绝运行，而不是无隔离运行（见 §2）。

## 2. 实施细节

### 2.1 改动文件

| 文件 | 改动 |
|---|---|
| `relaypatch/relaypatch/verification/verifiers.py`（697 → 799 行） | 见 §2.2；R3 的 `_SOCKET_BLOCKER` 四层一字未动 |
| `relaypatch/tests/test_recovery.py`（643 → 785 行） | 见 §3；`TEST_GRANDCHILD` 等 R3 回归一字未动 |
| `artifacts/R4/w11_sandbox.md` | 本文件 |

未碰：`relaypatch/build/`（生成物，内含旧版 `verifiers.py` 副本，
与 R3 做法一致，不手动同步）、`artifacts/R2/`、`artifacts/R3/`、
`artifacts/W11/` 历史文件、端到端脚本与 live3 相关文件。

### 2.2 `verifiers.py` 改动

- 模块 docstring（第 1–33 行）：网络隔离的描述改为“真实 OS 沙箱
  为主 + Python 层为纵深防御”；删掉 `policy_only` 的旧措辞。
- `_SOCKET_BLOCKER` 内 docstring（第 ~60–66 行）：说明 Python 层
  逃逸后仍在宿主侧建的 network namespace 内，“逃逸 Python 层
  不再换来网络访问”；四层代码本身未动。
- 新增沙箱段（第 560–624 行）：
  - `_SANDBOX_PREFIX_CANDIDATES`（第 564 行）：
    `("unshare", "-U", "-r", "-n")` 优先，`("unshare", "-U", "-n")`
    回退。
  - `_probe_sandbox_prefix()`（第 577 行）：逐个候选实测——在
    沙箱内跑解释器往临时目录写 marker 文件；只有“能建命名空间
    且 worktree 仍可读写”的候选才算可用。`unshare` 不在 PATH
    上直接返回 None。
  - `_get_sandbox_prefix()`（第 607 行）：每进程缓存一次探针结果。
  - `_NETWORK_NOTES`（第 614 行）：`blocked_for_python` 改为
    “kernel network isolation … plus Python-level socket blocking
    (defense in depth)”；新增 `blocked_by_sandbox`（非 Python
    命令）；**`policy_only` 已删除，不再有任何路径产出它**。
- `_run_restricted()`（第 626–704 行）：
  - 先取沙箱前缀；取不到（None）即抛
    `RelayError: isolation_violation: OS network sandbox unavailable …
    refusing to run untrusted code unisolated`——fail-closed。
  - 运行形态改为 `unshare … -- <原 argv>`；Python 命令仍注入
    sitecustomize blocker（不变），`network` 仍为
    `blocked_for_python`；非 Python 命令的 `network` 由
    `policy_only` 改为 `blocked_by_sandbox`。
  - 若 `unshare` 自身建沙箱失败（exit 非 0 且 stderr 以
    `unshare:` 开头），抛 RelayError 而不是把失败记成测试失败。
- `verify_code_task()` docstring：说明命令在 user+net namespace
  内运行，沙箱建不出来时拒绝。

### 2.3 对合法用例的影响（实测）

- 可信命令全部仍能跑：全量 263 测试通过，包括 `python3 -m
  unittest discover` 与非 Python 的 `true`/`sh`/`curl` 命令。
- 行为变化（故意的 fail-closed，与 R3 第 6 条同类）：
  - 非 Python 命令从此也没有网络：以前能联网的非 Python 可信
    命令（如 `curl`）现在连不上。这是本次修复的目的，不是回归。
  - 隔离运行内的测试不能再依赖 loopback 服务：以前 Python 层已
    挡 socket()，现在非 Python 路径的 loopback 也断了。
  - 没有 `unshare` 或建不出 user+net namespace 的机器上，
    `PatchVerifier` 拒绝运行——不是静默降级。

## 3. 回归测试

新增 3 个测试，1 个旧测试改名更新（都在
`relaypatch/tests/test_recovery.py` 的 `SubprocessIsolationTests`）：

| 测试 | 断言 |
|---|---|
| `test_sandbox_moves_child_into_own_netns`（新） | fixture 打印自身与孙进程的 `/proc/self/ns/net`；两者与测试进程的不同，且孙进程与子进程相同（继承） |
| `test_sandbox_blocks_network_without_python_blocker`（新） | R2 形状：可信命令是 `sh -c 'python3 -c …'`，即无 sitecustomize blocker 的全新解释器；8.8.8.8 与 127.0.0.1 均须 `NET_FAIL … Network is unreachable`，无 `NET_OK`；另 `curl http://8.8.8.8/` 须失败（`Couldn't connect to server`），`network == blocked_by_sandbox` |
| `test_sandbox_unavailable_is_refused`（新） | 缓存的沙箱前缀强制为 None 时，`verify_code_task` 抛 `RelayError`，含 `isolation_violation` 与 `sandbox` |
| `test_non_python_command_is_sandboxed`（旧 `test_non_python_command_is_policy_only_not_evidence` 改名更新） | 非 Python 命令 `sh -c 'readlink /proc/self/ns/net'` 通过，`network == blocked_by_sandbox`，note 含 `kernel network isolation`，其 netns 与测试进程的不同 |

### 3.1 变异验证（新测试非空心）

把沙箱前缀置为空（模拟“沙箱悄悄缺失但代码继续跑”）后重跑 3 个
新沙箱测试：**3 个全部失败**（干净的断言失败，非报错）。其中
sh 探针在无沙箱时真的连上了 8.8.8.8（`NET_OK 8.8.8.8`）——即 R2
反例在无沙箱条件下可复现、有沙箱时被挡住。变异脚本
`/tmp/w11_mutation.py`（临时文件，未进仓库）。

注：变异中发现一个附带问题并已修：`run_argv` 原写死
`[*sandbox, "--", *argv]`，空前缀会把 `--` 当命令执行
（`FileNotFoundError: '--'`）；现改为前缀为空时直接跑原 argv。
生产路径上前缀永不为空（None 时已先拒绝），属防御性修正。

### 3.2 全量结果（磁盘实测）

从 `relaypatch/` 下 `python -m unittest discover -s tests`：

| 解释器 | 结果 |
|---|---|
| 系统 `python3` 3.12.3 | **263 测试，OK（1 跳过）** |
| `/usr/bin/python3.12` 3.12.3 | **263 测试，OK（1 跳过）** |
| `.venv-probe/bin/python` 3.12.3 | **263 测试，OK（1 跳过）** |

基线 260（R3 终报数字）+ 3 新测试 = 263，零回归。跳过的 1 个是
既有条件跳过（与本次改动无关）。

## 4. 剩余局限（诚实记录）

1. **沙箱只隔离网络，不隔离文件系统。** 沙箱内进程仍能读写
   worktree 与其他可读文件；文件隔离仍靠 worktree 拷贝与补丁
   目录白名单，不在本阻断项内。沙箱也不是完整沙箱：无 mount
   namespace、无 seccomp、无资源限制——进程仍可耗 CPU/内存、读
   `/proc`、fork 炸弹（受系统 ulimit 约束，不受本沙箱约束）。
2. **依赖外部 `unshare` 二进制与内核 user namespace。** 本 VM
   上可用；无 `unshare`、或内核禁 user namespace 的机器上验证器
   拒绝运行（fail-closed，有意为之，但确实是可用性代价）。
   非 root 用户在本 VM 上只能走回退前缀 `unshare -U -n`
   （`-r` 写 uid_map 被 AppArmor 规则拒绝）；回退路径同样隔离
   网络且 worktree 可读写，已实测，但多一层对内核行为的依赖。
3. **命名空间内的进程仍可互相通信。** 同一 run 内的进程共享该
   netns：一个进程起 loopback 服务，另一个能连上（loopback 拉起
   后）。这与“无外部网络”不矛盾，但测试代码若自带服务端/客户端
   对仍能互通——R3 Python 层对 Python 命令仍挡 socket()，非
   Python 命令无此层。
4. **分离守护进程仍可存活**（R3 局限 4 的后半部分）：守护进程出
   不了网络（它留在已死的 netns 里），但仍可继续跑、读写文件、
   占资源；本修复只堵了它的网络。
5. **抽象 UNIX socket 是按 netns 隔离的，文件系统 UNIX socket
   不是。** 沙箱内外进程可通过文件系统路径上的 UNIX socket 通信
   （若有此种服务端在跑）。验证器本身不提供此类服务端。
6. **记录值变更**：非 Python 命令的 `network` 从 `policy_only`
   改为 `blocked_by_sandbox`；读旧记录的工具若按字面值匹配
   `policy_only` 需更新。Python 命令的 `blocked_for_python` 值
   不变，含义升级为“内核隔离 + Python 层纵深防御”。
7. **`build/lib/` 副本未同步**：`relaypatch/build/lib/relaypatch/
   verification/verifiers.py` 仍是 R3 前旧版（含 `policy_only`）。
   它是生成物，按 R3 做法不手动改；重新构建会覆盖。
