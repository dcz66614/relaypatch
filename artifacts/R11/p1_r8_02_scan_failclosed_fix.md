# R11 — P1-R8-02 (3): 残留扫描严格 fail-closed

- 任务：Worker A，任务 3（fail-closed 扫描）。
- 裁决依据：`artifacts/R10/gpt_r10_verdict.md` §一.3（残留扫描不是严格 fail-closed：`os.listxattr()` 失败时返回空 ACL、`os.getxattr()` 失败时跳过该 ACL、不可读目录被跳过；R10 的 ACL 测试只证明了 parser 与指定代码路径）与“最低修复方向”第 5 条（ACL、目录遍历和文件元数据读取失败必须 fail-closed）。
- 基线（修复前）：`relaypatch/relaypatch/verification/verifiers.py` SHA-256 `8df19bf1ad4809294a8421dec1326ffc286a18a02fcf922e616b49477562ad23`，3067 行；`relaypatch/tests/test_recovery.py` 2867 行；全量套件 `Ran 315`（skipped=2）；ExecutionSafetyTests `Ran 36`（skipped=1）；验证器 20/20。
- 工作方式：全部离线、零模型调用、不碰 ChatGPT、不派浏览器任务、不读 API 密钥、不做 live 调用、不上传 GitHub、不改 MEMORY.md、不改 `tasks/progress.json` 与 `tasks/NEXT_ACTION.md`。未动租约代码、未动冻结文件、未动 `release_decision.md` / `review_package.md`。扫描 10 万条目上限超限 fail-closed 保持不变。

## §1 失败点清单（修复前，逐项读代码确认）

`_scan_residual_owners`（修复前 :2157 起）与 `_acl_ids_for`（修复前 :2115 起）中的静默跳过：

| # | 位置（修复前） | 旧行为 | 后果 |
|---|---|---|---|
| 1 | `_acl_ids_for`：注入 reader（`_SANDBOX_ACL_READER`）抛异常 | `except Exception: return set(), set()` | 注入的 ACL 读取失败被当成“无 ACL” |
| 2 | `_acl_ids_for`：真实 reader，`os.listxattr()` 抛 `OSError` | `except OSError: return set(), set()` | xattr 列表读失败被当成“无 ACL” |
| 3 | `_acl_ids_for`：真实 reader，`os.getxattr()` 抛 `OSError` | `except OSError: continue` | 已列出的 ACL 属性读失败被跳过，该 ACL 当不存在 |
| 4 | `_scan_residual_owners._check`：`os.lstat()` 抛 `OSError` | `except OSError: return` | 无法 stat 的条目被当成干净 |
| 5 | `_scan_residual_owners`：`os.walk(root, followlinks=False)` 无 `onerror` | 默认行为：不可读目录静默跳过 | 无法列出的目录子树被当成干净 |
| 6 | `_scan_residual_owners`：`if not os.path.isdir(root): continue` | 根不存在、根不可 stat、根不是目录全部跳过 | 无法区分“无此路径”与“根不可读” |
| 7 | `_acl_ids_for` docstring | “A path without ACLs, on a filesystem without xattr support, or unreadable, names nobody — never an error.” | 旧表述本身就是非 fail-closed 合同 |
| 8 | `_scan_residual_owners` docstring | “Unreadable directories are skipped; a root that does not exist is skipped.” | 同上 |

另确认：10 万条目上限超限时原已抛 `RelayError`（fail-closed），本次保持不变；`_SANDBOX_SCAN_ENABLED False` 的 mutation seam（整个扫描跳过）保持不变（回归测试证明其 load-bearing）。

## §2 修复内容（代码变更清单）

`relaypatch/relaypatch/verification/verifiers.py`（修复前 3067 行 → 修复后 3196 行，与 IPC 修复合计 +129 行；本任务部分行号如下）：

| 位置 | 变更 |
|---|---|
| `_acl_ids_for`（:2169–2227） | 三处失败全部改为抛 `RelayError("isolation_violation: ...")`：注入 reader 异常（`from exc` 链式）、`listxattr` 失败、已列出属性的 `getxattr` 失败。docstring 改写：只有“成功读到且无 ACL 属性”才算 nobody；读失败一律拒绝。 |
| `_scan_residual_owners` docstring（:2229 起） | 删除“Unreadable directories are skipped”旧表述；改写为严格 fail-closed，并写明唯一例外（不存在的根，见 §3）。 |
| `_check` 内 `os.lstat`（:2250 起） | `except OSError: return` → 抛 `RelayError`（`isolation_violation: ... cannot stat ...`）。 |
| `_on_walk_error`（新增）+ `os.walk(..., onerror=_on_walk_error)` | walk 遇不可读目录时抛 `RelayError`，替代默认静默跳过。 |
| 扫描根处理（:2276 起） | `os.path.isdir` 一刀切改为三段：`os.lstat(root)` 抛 `FileNotFoundError` → 跳过（不存在）；抛其它 `OSError` → 抛 `RelayError`（根存在但不可 stat）；存在但不是目录 → `_check(root)` 单条目检查而非跳过。 |
| `_SANDBOX_ACL_READER` 注释（:846 起） | 注明读失败 fail-closed。 |
| `_run_restricted` / `_select_sandbox_outer_ids` / `_acquire_sandbox_outer_ids` | 未改——`RelayError` 从扫描自然向上传播：`_acquire` → `_run_restricted` 拒绝 run（修复前任何执行）；`_probe_sandbox_prefix` 捕获 `RelayError` 后 full tier 判 None → 同样拒绝。 |

失败消息格式统一：`isolation_violation: sandbox identity scan <cannot ...> <path>: <exc>; refusing to run without proof the filesystem is clean`，与既有的超限消息同一措辞。

## §3 唯一保留的跳过：不存在的扫描根（及区分理由）

修复后仍跳过、且**只**跳过一种情形：**扫描根根本不存在**（`os.lstat` 报 `FileNotFoundError`）。理由：

- 不存在 ≠ 失败。不存在的路径下没有任何条目可藏残留——“无物可查”与“有物查不到”是不同命题；前者不削弱“只有证明不存在残留才允许复用身份”的合同，后者削弱。
- 与之对立的情形全部拒绝：根存在但 `lstat` 失败（权限、I/O 错误等）、根存在但不是目录（改作单条目 `_check`，不跳过）、根下任何目录不可列出、任何条目不可 stat、任何 ACL 读失败。
- 该区分由回归 `test_residual_scan_still_skips_nonexistent_root` 锁定：`_SANDBOX_SCAN_ROOTS = ("/definitely-not-here-relaypatch-r11",)` 时 `_scan_residual_owners([60000], [60000])` 返回 `(set(), set())`，不抛错。

## §4 最小复现（修复前）

修复前（基线代码）跑 7 项新扫描回归：

| 测试 | 修复前结果 |
|---|---|
| `test_residual_scan_fails_closed_on_acl_reader_error` | FAIL — `AssertionError: RelayError not raised` |
| `test_residual_scan_fails_closed_on_listxattr_error` | FAIL — `AssertionError: RelayError not raised` |
| `test_residual_scan_fails_closed_on_getxattr_error` | FAIL — `AssertionError: RelayError not raised` |
| `test_residual_scan_fails_closed_on_unreadable_directory` | FAIL — `AssertionError: RelayError not raised` |
| `test_residual_scan_fails_closed_on_lstat_error` | FAIL — `AssertionError: RelayError not raised` |
| `test_residual_scan_still_skips_nonexistent_root` | PASS（该行为修复前后一致） |
| `test_run_refuses_when_acl_read_fails` | FAIL — `AssertionError: RelayError not raised`（注入失败 reader 后 run 照常执行，未拒绝） |

即：6 处静默跳过在修复前全部复现；不存在根的跳过在修复前已是该行为且保留。

## §5 修复后证据：新回归（7 项）与注入方式

关键设计（回应 GPT 对 R10 的批评——“注入 reader 与合成 ACL 字节只证明了 parser 与指定代码路径”）：**新回归注入的是失败，不是成功值**。每一项都让真实失败路径触发，并要求拒绝：

| 测试（行号） | 注入方式（失败） | 断言 |
|---|---|---|
| `test_residual_scan_fails_closed_on_acl_reader_error`（:3000） | `_SANDBOX_ACL_READER` 注入抛 `OSError` 的 reader；scratch 扫描根内有真实文件 | `_scan_residual_owners` 抛 `RelayError`，含 `isolation_violation` |
| `test_residual_scan_fails_closed_on_listxattr_error`（:3022） |  monkeypatch `os.listxattr` 抛 `OSError`（真实 reader 路径，非 seam） | 同上 |
| `test_residual_scan_fails_closed_on_getxattr_error`（:3047） | monkeypatch `os.listxattr` 返回 `["system.posix_acl_access"]` + `os.getxattr` 抛 `OSError`（真实 reader 路径） | 同上 |
| `test_residual_scan_fails_closed_on_unreadable_directory`（:3078） | monkeypatch `os.scandir` 对指定子目录抛 `EACCES`（`os.walk` 实际调用的函数） | 同上 |
| `test_residual_scan_fails_closed_on_lstat_error`（:3109） | monkeypatch `os.lstat` 对指定文件抛 `OSError` | 同上 |
| `test_residual_scan_still_skips_nonexistent_root`（:3135） | 扫描根指向不存在路径 | 返回 `(set(), set())`，不抛错（§3 的边界锁定） |
| `test_run_refuses_when_acl_read_fails`（:3152） | 生产路径：注入失败 reader + scratch 扫描根内有真实文件，`_run_probe` 跑 `print('RAN')` | `verify_code_task` 抛 `RelayError`（`isolation_violation`），在任何执行之前拒绝 |

关于 `test_residual_scan_fails_closed_on_unreadable_directory` 的注入诚实说明：本机以 root 跑套件，root 绕过 mode 位，`chmod 000` 的目录实际仍可读——因此 EACCES 在 `os.scandir` 层注入（`os.walk` 列目录时实际调用的函数），模拟非 root 用户在 000 目录上遇到的失败；被 exercised 的生产代码路径是真实的（`os.walk` → `onerror` → `RelayError`）。该注入点与断言均在测试注释中写明，未假装做了 `chmod 000` 实测。

结果：12 项 R11 新回归一次运行 `Ran 12 tests in 3.742s — OK`（含 IPC/mqueue 5 项，见 IPC 证据文件 §4.3）。
全量套件：`Ran 327 tests in 38.220s — OK (skipped=2)`（基线 `Ran 315`，+12 项新增，0 失败）。
ExecutionSafetyTests：`Ran 48 tests in 29.565s — OK (skipped=1)`（基线 `Ran 36`，+12 项）。
验证器：`python3 artifacts/W13/validate_report.py` → 20 PASS，0 FAIL，`ALL CHECKS PASSED`。

补充实测（fail-closed 不会误拒正常 run 的前提）：`os.listxattr` 在三处生产扫描根（`/tmp`、`/var/tmp`、`/dev/shm`，均为 tmpfs）上对普通文件、symlink、socket 均成功返回 `[]`；`getxattr(system.posix_acl_access)` 只在属性不存在时报 `ENODATA`，而扫描只在属性已列出时才调用 `getxattr`——因此正常文件不会触发 fail-closed。全量套件 327 项通过（含数十次生产路径 run 的扫描）即为该前提的实证。

## §6 边界：有意未改的 `_live_ids_in_proc`

`_live_ids_in_proc`（:1980 起，扫描 `/proc/<pid>/status` 判断 id 是否被 live 进程持有）仍为 best-effort：`os.listdir("/proc")` 失败返回空集、单个条目读失败 `continue`。未改，理由：

- 它不是残留扫描（`_scan_residual_owners`），而是 `_id_usable` 的补充检查；主检查（name database、`/etc/passwd`、`/etc/group`）仍在。
- `/proc` 条目随进程退出而消失是常规竞态：fail-closed 会把“某进程在扫描瞬间退出”变成拒绝 run 的常规误拒，与残留扫描的 lstat 失败（文件系统状态不可证）性质不同。
- 该边界在 `_live_ids_in_proc` docstring 中已有明文（“Unreadable entries are skipped”），未动。

## §7 TOCTOU 说明（lstat 失败即拒的代价）

`_check` 中 `os.lstat` 失败即拒，包含一种良性竞态：某文件在 `os.walk` 列出它与 `lstat` 它之间被另一进程删除（`FileNotFoundError`）。此时 run 会被拒绝，尽管文件已不存在、并无残留。这是 fail-closed 的有意代价：扫描无法证明它不能 stat 的东西，调用方拒绝而不猜测；调用方（`_run_restricted`）不做重试。`/tmp` 等根上的常规活动极少触发（全量套件 327 项 0 误拒），触发时重试一次 run 即可（未实现自动重试，不属本次任务）。

## §8 改动文件

- `relaypatch/relaypatch/verification/verifiers.py` — 3067 行 → **3196 行**，144,563 B；SHA-256（修复后）`593efc13b34d67d2a3e8f6f5fa256fbb41e9a96ad6acb2bf0d86458738e6fa01`（修复前 `8df19bf1ad4809294a8421dec1326ffc286a18a02fcf922e616b49477562ad23`）。本任务行号范围见 §2 表。
- `relaypatch/tests/test_recovery.py` — 2867 行 → **3810 行**，185,127 B；SHA-256（修复后）`3e744431addbddaef742632fbae5838b92fe194e4e1514138c1dc07aa93929f9`。本任务新增扫描回归 7 项（:3000–3180）。
- `artifacts/R11/p1_r8_02_scan_failclosed_fix.md` — 本文件。
- `artifacts/R11/p1_r8_02_ipc_fix.md` — 任务 1 证据（另文）。
- 未改动：`MANIFEST.sha256`、`tasks/progress.json`、`tasks/NEXT_ACTION.md`、`release_decision.md`、`review_package.md`、`~/MEMORY.md`、租约代码、冻结的 `live3_run.json` / `make_live3_results.py`；10 万条目上限与 `_SANDBOX_SCAN_ENABLED` seam 保持不变。

## §9 验证汇总（均为本 worker 亲自跑的）

- 7 项新扫描回归：随 12 项 R11 回归一次运行 `Ran 12 tests in 3.742s — OK`。
- 全量套件：`cd relaypatch && python3 -m unittest discover -s tests` → `Ran 327 tests in 38.220s — OK (skipped=2)`。
- ExecutionSafetyTests：`Ran 48 tests in 29.565s — OK (skipped=1)`。
- 验证器：`python3 artifacts/W13/validate_report.py` → 20 PASS，0 FAIL，`ALL CHECKS PASSED`。
- 修复前复现：6 项扫描回归 FAIL（`RelayError not raised`），其中生产路径 1 项（run 未拒绝）；不存在根 1 项修复前后均 PASS。
