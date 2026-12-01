# R3：W11 非隔离执行路径修复（子进程网络隔离）

工作员：R3-2。工作目录 `~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`。
全部工作离线、零模型调用；未重跑 244,980 次调用；未碰
`make_live3_results.py`、`live3.md`、`report.json`、`release_decision.md`。
所有数字以磁盘为准。

## 1. 复现（修复前，GPT 的发现得到复现）

### 1.1 GPT 形复现：经真实 W11 路径 `PatchVerifier.verify_code_task`

fixture 测试派生一个 Python 子进程（env 只留 `PATH`，即净化环境），
子进程只做 `socket.socket()` 构造并打印结果；fixture 测试本身恒通过。

修复前输出（复现脚本 `/tmp/w11_repro/run_gpt_shape.py`）：

```text
passed: True
network: blocked_for_python
exit_code: 0
--- stdout ---
GRANDCHILD_RC=0 OUT=GRANDCHILD_SOCKET_OK
GRANDCHILD_STDERR_TAIL=
```

即：验收器报 `passed=true` + `network="blocked_for_python"`，而子进程
成功建立了 socket。R2 终审 FAIL 的发现属实。

### 1.2 探针：逐个逃逸向量实测（修复前）

探针经 `_run_restricted` 直接跑（`/tmp/w11_repro/parent_probe.py`、
`parent_probe2.py`；判定标准只用 `socket()` 构造成功，不做任何联网）：

| 变体 | 修复前 | 说明 |
|---|---|---|
| V0 直接子进程 `socket()` | BLOCKED | 旧 blocker 唯一挡住的情形 |
| V1 默认继承 env 的子进程 | BLOCKED | PYTHONPATH 默认传给子进程 |
| V2 净化 env（无 PYTHONPATH）子进程 | **SOCKET_OK** | 测试框架净化 env 即可逃逸 |
| V3 `python -I` 子进程 | **SOCKET_OK** | 隔离模式忽略 PYTHONPATH |
| V4 `python -S` 子进程 | **SOCKET_OK** | 不加载 site，sitecustomize 不运行 |
| V14 `python -E` 子进程 | **SOCKET_OK** | 忽略全部 `PYTHON*` 环境变量 |
| V5 子进程 `importlib.reload(socket)` | **RELOAD_SOCKET_OK** | 属性补丁被重载抹掉 |
| V10 `socket.SocketType()` | **SOCKET_OK** | 补丁只改了 `socket.socket` 属性，别名未动 |
| V11 `_socket.socket()` | **SOCKET_OK** | 补丁只改了 `socket.py` 包装层，未动 C 模块 |
| V12 `ctypes` 调 libc `socket()` | **fd=3** | 绕过整个 Python socket 层 |
| V6 `socket.socketpair()` | BLOCKED | 内部走 `socket.socket` |
| V7 `sh -c 'env -i python3 …'` | **SOCKET_OK** | 非 Python 启动器 + 净化 env |
| V8 `os.system` 默认 env | BLOCKED | 默认继承 |
| V9 worktree 根 `sitecustomize.py` 遮蔽 | 不可逃逸 | 实测 blocker 仍胜（见 §2） |
| V13 `python -s` | BLOCKED | `-s` 只关 user site，不影响 sitecustomize |

另：`_is_python_command` 旧检测只认 `python`/`python3`，`python3.12`
（本机 `/usr/bin/python3.12` 真实存在）会被当成非 Python 命令，
完全得不到 blocker。

## 2. 根因（实测修正任务简述）

任务简述称“子进程不继承封禁”并不精确：**V1 证明默认继承时封禁
是传的**。真正机制是三条，全部实测：

1. **封禁是每个解释器进程内、启动时、一次性的属性补丁。**
   旧 `_SOCKET_BLOCKER` 只做 `socket.socket = _blocked` /
   `socket.create_connection = _blocked`。它只在同时满足以下条件
   的进程里存在：加载了 `site`（非 `-S`/`-I`）、在 `sys.path` 上
   找到 blocker 的 `sitecustomize.py`（PYTHONPATH 未被净化/覆盖、
   未被 `-E` 忽略）、且之后没人重载/修复 `socket` 模块。
   子进程的 env 与启动参数由直接子进程（即被验收的测试代码）控制，
   验证器控制不了，所以继承是**可选的**，不是保证。
2. **属性补丁本身不抗篡改。** `socket.SocketType`、`_socket.socket`
   是同一类的另一引用，补丁没动它们；`importlib.reload(socket)`
   重新执行 `socket.py`，把补丁抹掉；`ctypes` 直接调 libc，连
   Python 的 socket 层都不经过。旧 blocker 对直接子进程也只挡了
   最老实的那条路。
3. **非 Python 命令根本没有封禁。** `_run_restricted` 只对 Python
   命令注入 sitecustomize，非 Python 命令只做环境净化，却用同一个
   `passed`（exit 0 即通过）与 `network="policy_only"` 记录，容易
   被读成“默认无网络”的验收证据。

补充实测：worktree 根的 `sitecustomize.py` / `usercustomize.py`
在 `-c` 与 `-m unittest` 两种形状下均**不执行**（marker 文件未生成，
blocker 仍胜），因为 `site.py` 导入启动文件时 `sys.path[0]` 尚未就位；
但仍做了 fail-closed 扫描（见 §3），不依赖这一实现细节。

## 3. 修法选择：(a) 加固的传递式 Python 级隔离

选 **(a)**，理由：

- (b) 纯拒绝（凡无法隔离一律不跑）修不了 GPT 指出的 Python 子进程
  洞——测试代码总能派生子进程，逐个拒绝等于让验证器不可用；
  而操作系统级隔离（netns/seccomp）不在本 stdlib-only 离线核心的
  可达范围内，做不出来。
- (a) 的加固版可以真正实现并测试通过：下面四层把 §1.2 的全部向量
  在回归测试里逐个封死；封不死的剩余部分（见 §6）不再谎称已隔离，
  而是如实降级为尽力而为 + `policy_only` 改措辞。
- 无法隔离的情形仍按 (b) 精神 fail-closed：`-S`/`-I`/`-E` 的派生
  与非 Python 派生在进程内直接拒绝（`OSError: isolation_violation`），
  可信命令本身带 `-S`/`-I`/`-E` 或 worktree 藏启动文件时验证器拒绝
  执行（`RelayError: isolation_violation`）。

### 3.1 新 blocker（`relaypatch/relaypatch/verification/verifiers.py`）

`_SOCKET_BLOCKER`（第 44–364 行）重写为四层，全部写在注入的
`sitecustomize.py` 里：

1. **属性补丁**（第 92–100 行）：`socket.socket`、
   `create_connection`、`socketpair`、`getaddrinfo`、`gethostbyname`、
   `gethostbyname_ex` 全部改为抛 `OSError("network disabled by
   RelayPatch verification")`（沿用旧文案，旧测试不改）。
2. **审计钩子**（第 102–114 行）：`sys.addaudithook` 拦截
   `socket.__new__` / `connect` / `bind` / `listen` / `getaddrinfo` /
   `gethostbyname(_ex)`，抛同一 OSError。钩子不可移除，`reload(socket)`
   与全部别名都挡得住（实测 `socket.__new__` 事件对 `socket()`、
   `SocketType()`、`_socket.socket()`、`socketpair()` 四路都触发）。
   事件集合意取显式白名单，不含 `gethostname`（实测仍可调用）。
   本机无 `addaudithook` 时 sitecustomize 直接抛错，拒绝无隔离运行。
3. **禁 ctypes**（第 116–133 行）：meta-path finder 对 `ctypes` /
   `_ctypes`（含子模块）抛 `ImportError: isolation_violation`，并先
   清掉 `sys.modules` 里已有的同名项。注意：只往 `sys.modules` 里放
   毒模块是不够的——import 系统先查 `sys.modules`，毒模块会让
   `import ctypes` 本身“成功”（只在取属性时才报错），已实测并改掉。
4. **派生包装**（第 135–353 行）：`_GuardedPopen`（第 208 行，
   `subprocess.Popen` 子类）、`os.spawn*`（第 235–289 行）、
   `os.exec*`（第 291–333 行）、`os.posix_spawn[p]`（第 340–353 行）、
   `os.system` / `os.popen`（第 335–338 行，一律拒绝）。包装逻辑：
   Python 子进程强制注入 blocker 目录到 `PYTHONPATH` 最前（调用方
   传什么 env 都一样）、强制 `PYTHONNOUSERSITE=1`、去掉 `PYTHONHOME`；
   含 `-S`/`-I`/`-E`（含 `-SI` 等组合形，`-W`/`-X` 的取值会被跳过）
   的 Python 调用直接拒绝；非 Python 可执行文件直接拒绝；`shell=True`
   直接拒绝。

宿主侧（同一文件）：

- `_is_python_command`（第 377–395 行）：认版本化名字
  （`python3.12` 等），修掉“`python3.12` 命令得不到 blocker”的洞。
- `_has_isolation_defeating_flag`（第 397–425 行）：与 sitecustomize
  内同一扫描逻辑；`_run_restricted`（第 543–610 行）对带
  `-S`/`-I`/`-E` 的可信命令直接抛 `RelayError: isolation_violation`，
  不跑。另：直接子进程 env 强制 `PYTHONNOUSERSITE=1`、去掉
  `PYTHONHOME`。
- `_find_startup_files`（第 428–443 行）+ `verify_code_task`
  （第 664–697 行，第 686–690 行）：打补丁后、运行前扫描 worktree，
  含 `sitecustomize.py` / `usercustomize.py` 即拒绝执行。
- 运行记录新增 `network_note`（第 534–541 行定义，第 602–605 行
  返回）：Python 为“python-level socket blocking, transitive for
  descendant Python processes (best effort; not kernel isolation)”；
  非 Python 为“unisolated: policy declaration only, not evidence of
  no network”。`network` 取值本身不变（兼容旧记录与端到端脚本）。

### 3.2 措辞（任务第 4 项）

- `verifiers.py` 模块 docstring（第 1–33 行）与 `_run_restricted`
  docstring（第 544–556 行）：`blocked_for_python` 明确为 Python 级、
  尽力而为、非内核隔离；`policy_only` 统一为“未隔离，仅策略声明，
  不可作为无网络证据”。
- `artifacts/W11/verification.md`：实现段与“限制”段同步改写（同上
  措辞，另加 R3 回归指向本文件）。历史数字（如 W11 时的 181 测试）
  未动，那是 W11 当时的记录。

### 3.3 修复中抓到的两个附带 bug（回归测试抓到，非臆测）

- `spawnlp`/`spawnvp` 是 `(mode, file, …)`（mode 在前），
  `spawnl`/`spawnv` 是 `(path, mode, …)`；初版包装器混用签名，把
  mode 整数当程序名传进检测。已拆分为 `_wrap_spawnlp` /
  `_wrap_spawnvp`（第 249–289 行）。
- 无 env 参数的 `spawnv`/`spawnl` 包装初版丢弃了修正后的 env；
  已改为先 `_ensure_os_environ()` 再调原函数（第 235–264 行）。

## 4. 修复后复现（同一探针、同一 fixture）

- GPT 形复现（`/tmp/w11_repro/gpt_shape_postfix.log`）：
  `passed: True`，`network: blocked_for_python`，但 stdout 变成
  `GRANDCHILD_RC=1 OUT=` + `GRANDCHILD_STDERR_TAIL=OSError: network
  disabled by RelayPatch verification`——子进程建 socket 已失败，
  fixture 测试本身仍通过是因为它只打印、不把“子进程能联网”当
  通过条件；真正的断言在回归测试里（§5）。
- 全探针修复后：V0/V1/V2/V5/V6/V10/V11/V12/V12b/V13/V15 均为
  BLOCKED（`OSError: network disabled…`；ctypes 为 `ImportError:
  isolation_violation`）；V3/V4/V14（`-I`/`-S`/`-E`）与 V7（`sh`）
  、V8（`os.system`）均为父进程抛 `OSError: isolation_violation`
  拒绝；V16 `socket.gethostname()` 仍正常；multiprocessing `spawn`
  子进程实测 BLOCKED（文件版探针；`-c` 下的 spawn 失败是 `-c`
  自身限制，与修复无关）。

## 5. 回归测试与全量结果

新增（`relaypatch/tests/test_recovery.py`，共 643 行）：

- fixture `TEST_GRANDCHILD`（第 71–175 行）：11 个 fixture 测试，
  覆盖默认继承、净化 env、`-I`/`-E`/`-S` 拒绝、reload、4 个 socket
  别名（`SocketType` / `_socket.socket` / `socketpair` /
  `getaddrinfo`）、ctypes / `_ctypes`、非 Python 派生与 `os.system`
  拒绝、`spawnlp` / `posix_spawn` / `execv` 子进程（以 exit code
  0=blocked、42=socket 建成断言）、直接子进程别名与 ctypes。
- 宿主侧 `SubprocessIsolationTests`（第 373–483 行），6 个新测试：
  `test_grandchild_socket_is_blocked`、
  `test_startup_file_in_worktree_is_refused`、
  `test_python_flag_in_trusted_command_is_refused`、
  `test_versioned_python_command_is_recognised`、
  `test_versioned_python_command_gets_blocker`（`python3.12`）、
  `test_non_python_command_is_policy_only_not_evidence`。

变异验证（新测试非空心）：把副本的 sitecustomize 换回旧版 blocker
后，新回归测试以 **9 处 fixture 失败**告终；修复后通过。

全量（双解释器，`python -m unittest discover -s tests`，于
`relaypatch/` 下执行）：

| 解释器 | 修复前基线 | 修复后 |
|---|---|---|
| 系统 `python3` 3.12.3 | 254 测试，OK（1 跳过） | **260 测试，OK（1 跳过）** |
| probe venv `.venv-probe/bin/python` 3.12.3 | （同基线口径） | **260 测试，OK（1 跳过）** |

即 254 基线 + 6 新测试，零回归。另注：任务书称“现 247 个”，
磁盘实测基线为 254，以磁盘为准。

环境固有问题（与本次改动无关，已实测）：本 VM 上 `os.spawnv` /
`os.spawnve` 即使在干净解释器、无 blocker 时也返回 127，而手动
`fork`+`execve`、`spawnlp`、`posix_spawn`、`subprocess` 均正常。
回归 fixture 因此用 `spawnlp`（走同一包装代码路径）而不用 `spawnv`；
注释已写进 fixture。

## 6. 仍存在的局限（诚实记录）

1. **仍是 Python 级、尽力而为的隔离，不是内核隔离。** 派生包装与
   ctypes 拦截都在进程内，可被进程内代码蓄意拆除（例如删
   `sys.meta_path` 里的 finder 后再 `import ctypes`、直接恢复
   `subprocess.Popen`）。
2. **原生代码不在隔离内。** 补丁带入的 `.so` / C 扩展可直接调
   socket；需要保证的调用方必须用内核级隔离（netns/沙箱）。
3. **直接调 `_posixsubprocess.fork_exec` 不在隔离内。** 曾尝试包装
   它，但其实测破坏了 stdlib multiprocessing（resource_tracker 经
   此路派生，包装后报 `TypeError`），已撤掉并在代码里写明原因；
   公共派生路径（`subprocess.Popen`、`os.posix_spawn`）仍有包装，
   且 `env=None` 的 `fork_exec` 子进程会经正常 env 继承拿到 blocker。
4. **分离守护进程。** 直接子进程派生的、比验证运行活得久的守护
   进程，在 blocker 临时目录被删后才派生的后代将拿不到 blocker。
5. **非 Python 顶层命令未隔离。** `policy_only` 仍按原设计运行，
   只改措辞：它是能力描述，不是无网络证据；`passed` 在此路径上
   不证明无网络。
6. **附带行为变化。** 隔离运行内的测试不能再：以 `-S`/`-I`/`-E`
   派生 Python、派生非 Python 可执行文件（含 `os.system` /
   `os.popen` / `shell=True`，例如 `uuid.getnode()` 内部的
   `os.popen`）、`import ctypes`、在 worktree 里放
   `sitecustomize.py` / `usercustomize.py`。这些都会显式失败，
   而不是静默跑在无隔离状态——这是故意的 fail-closed。

## 7. 改动清单

| 文件 | 改动 |
|---|---|
| `relaypatch/relaypatch/verification/verifiers.py`（697 行） | 模块 docstring（第 1–33 行）；`_SOCKET_BLOCKER` 重写（第 44–364 行：四层）；`_is_python_command`（第 377–395 行）、`_has_isolation_defeating_flag`（第 397–425 行）、`_find_startup_files`（第 428–443 行）新增；`_NETWORK_NOTES`（第 534–541 行）；`_run_restricted`（第 543–610 行：版本化识别、拒绝 `-S`/`-I`/`-E`、env 加固、`network_note`）；`verify_code_task`（第 664–697 行：启动文件扫描拒绝） |
| `relaypatch/tests/test_recovery.py`（643 行） | `TEST_GRANDCHILD` fixture（第 71 行起）；`SubprocessIsolationTests` 6 个测试（第 373–483 行） |
| `artifacts/W11/verification.md` | 实现段与“限制”段的网络隔离措辞（`policy_only` = 未隔离，仅策略声明，不可作为无网络证据） |
| `artifacts/R3/isolation_fix.md` | 本文件 |

未碰：`relaypatch/build/`（生成物）、端到端生成脚本与 W11 历史
记录文件、`make_live3_results.py`、`live3.md`、`report.json`、
`release_decision.md`。
