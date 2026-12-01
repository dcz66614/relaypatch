# RelayPatch R7：verifiers.py 措辞改动 patch（P2-R6-02，Worker B）

- 工作目录：`~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`（以下路径均为相对路径）
- 方法：全部离线、零模型调用、不碰 ChatGPT、不派浏览器任务、不读 API 密钥、不做 live 调用、不上传 GitHub；所有行号与原文以磁盘为准。
- 依据：GPT R6 裁决原文 `artifacts/R2/gpt_r6_verdict.md` §三（P2-R6-02）——wheel 内 verifiers.py 的说明仍用 whole-tree termination 表述；R6 实测 `test_sub_netns_escape_survives_sweep`（`artifacts/R6/w11_degraded_fix.md` §5.1/§6）。
- **本轮只写 patch，不直接改 `verifiers.py`**（那是 Worker A 的文件，正在改机制）。协调员稍后会让 Worker B 在 A 完成后自己应用这份 patch；应用时必须先按 §B 重新对账行号，不得盲贴。

## §0 锚点与现状（应用前必读）

### 0.1 本 patch 清点的 R6 快照

| 项 | 值 |
|---|---|
| 清点对象 | `relaypatch/relaypatch/verification/verifiers.py`，R6 终审时的版本 |
| SHA-256 | `25e0e21c9756537faf991fa4bddcc20f6ead37c0f380b32d1af18aa30287a8aa` |
| 大小 / 行数 | 56,251 B / 1,331 行 |
| 参照副本 | `relaypatch/build/lib/relaypatch/verification/verifiers.py`（构建产物，仍是该 SHA，本轮未动，可作 diff 基准） |
| 清点时间 | 2026-11-29 ~10:0x GMT（Worker B 本轮） |

§A 的 10 项全部锚定该快照：行号为该快照的行号，旧文本为逐字引用。

### 0.2 Worker A 并发改动（本 patch 写成时已发生）

Worker A 正在同一文件上实现 P1-R6-01 路径 (a)（PID namespace 机制）。本 patch 写成时（2026-11-29 ~10:0x GMT）该文件已变为：

| 项 | 值 |
|---|---|
| 当前 SHA-256 | `52c9bab3763ac6e646b5c87e2821ef5a83129750f824ab243a14c39dc2be418e` |
| 当前大小 / 行数 | 62,555 B / 1,452 行 |
| 当前 mtime | 2026-11-29 10:03:24 UTC |
| 机制方向 | PID namespace（`unshare -p -f`，launcher 为 PID 1，PID 1 退出时内核 SIGKILL 该 namespace 内所有剩余进程） |

因此 §A 中已有 5 项被 A 的改写取代（见 §B 对账表），其余 5 项原文未动，另有 A 的新文本引入的 2 处 whole-tree 表述（§B 的 B2、B3）。**应用本 patch 时以 §B 为准**：先对 A 的最终版重新 grep（§D 的短语表），再逐项应用；§A 是审计记录（R6 时错在哪里），不是应用清单。

### 0.3 应用方法

- 手工逐项应用（非 `patch -p1`）：按 §B 的当前行号定位旧文本，核对逐字一致后再替换为新文本；替换后重跑 `python3 artifacts/W13/validate_report.py`（检查 20 的 verifiers 腿必须变绿）与全量套件。
- 新文本的准确性口径：§A 的新文本按 **R6 实际机制**（killpg + 本 run netns sweep，子 netns 缺口如实写出）措辞；§B 的新文本按 **路径 (a) 的 PID-namespace 机制**（以 A 的最终代码为准）措辞。若 A 最终落地的是路径 (b)，§B 的新文本须改用 §A 的 R6 口径（即不写 PID namespace 的保证），§B 的 B2、B3 两项（A 的新文本）须按 (b) 改写——见各条目的“若 (b)”注。
- 不改动：函数名与常量名见 §C（仅作说明，不在本 patch 的替换范围内）。

## §A R6 快照逐项（审计记录；行号与旧文本锚定 §0.1 快照）

### A1 模块 docstring：超时杀死整个进程树（:24–25）

旧文本（逐字）：

> `plus network-namespace termination, so a timeout kills the whole process tree and no detached daemon outlives its run.`

新文本（R6 口径）：

> `plus network-namespace termination, so a timeout kills the run's process group and a sweep kills stragglers left in the run's own network namespace; a descendant that unshares into a nested network namespace and detaches with setsid is outside both and may outlive its run.`

理由：R6 实测证明“no detached daemon outlives its run”不成立（子 netns 孙进程存活，`stragglers_killed == 0`）。

### A2 模块 docstring：sweep 在 run 结束时杀死分离守护进程（:32–34）

旧文本（逐字，:33–34）：

> `detached daemons (they stay in the dead namespace, and the sweep kills them when the run ends).`

新文本（R6 口径）：

> `detached daemons (they stay in the dead namespace, and the sweep kills those still in the run's own network namespace when the run ends).`

理由：sweep 只覆盖本 run 的 netns；进入子 netns 的守护进程不在其中。

### A3 sitecustomize docstring：后代始终留在 host 侧的 netns 内（:92–95）

旧文本（逐字）：

> `A descendant can still escape this Python-level layer by removing the spawn wrappers or the ctypes block from inside the process, by loading native code, or by outliving this run as a detached daemon — but it stays inside the network namespace the host side puts the whole run in (see _run_restricted), so escaping the Python layer no longer buys network access. This layer is defense in depth; the namespace is the enforcement.`

新文本（R6 口径）：

> `A descendant can still escape this Python-level layer by removing the spawn wrappers or the ctypes block from inside the process, by loading native code, or by outliving this run as a detached daemon — but it stays inside the network namespace the host side puts the whole run in, or in a nested network namespace it creates itself (which likewise has no interfaces; either way it may outlive the run — see _run_restricted), so escaping the Python layer no longer buys network access. This layer is defense in depth; the namespace is the enforcement.`

理由：后代可 `unshare(CLONE_NEWNET)` 离开本 run 的 netns（R6 实测）；结论（买不到网络访问）仍成立，须写出前提的边界。

### A4 注释块：Process-tree termination（:619–625）

旧文本（逐字）：

> `# Process-tree termination: the child runs in a new session (setsid in`
> `# preexec_fn), so a timeout kills the whole process group with SIGKILL,`
> `# and a sweep then kills anything left in the run's network namespace`
> `# (found by scanning /proc for the namespace id the launcher records),`
> `# which also catches processes that escaped the group with setsid and`
> `# detached daemons that outlived a normally completed run. If anything`
> `# is still in the namespace after the sweep, the run is refused.`

新文本（R6 口径）：

> `# Process-group and own-netns termination: the child runs in a new`
> `# session (setsid in preexec_fn), so a timeout kills the process group`
> `# with SIGKILL, and a sweep then kills anything left in the run's own`
> `# network namespace (found by scanning /proc for the namespace id the`
> `# launcher records), which also catches processes that escaped the`
> `# group with setsid and detached daemons that outlived a normally`
> `# completed run — except a descendant that unshared into a nested`
> `# network namespace, which is outside the swept namespace and may`
> `# survive. If anything is still in the namespace after the sweep, the`
> `# run is refused.`

理由：原文 "which also catches processes that escaped the group with setsid" 在子 netns + setsid 组合下不成立（R6 实测）。

### A5 `_PROCESS_TREE_KILL` 注释：Kill the whole process tree（:642–644）

旧文本（逐字）：

> `# Kill the whole process tree on timeout (and sweep stragglers after a`
> `# completed run). A test seam: setting it False restores the old`
> `# kill-the-direct-child-only behaviour, which the regression tests`
> `# must then fail on.`

新文本（R6 口径）：

> `# Kill the run's process group on timeout (and sweep stragglers after a`
> `# completed run). A test seam: setting it False restores the old`
> `# kill-the-direct-child-only behaviour, which the regression tests`
> `# must then fail on.`

理由：该标志控制的是 killpg（进程组）+ sweep，不是整棵树。

### A6 `_restricted_preexec` docstring：整个 run 是一个进程组（:824–825）

旧文本（逐字）：

> `New session (so the whole run is one process group, killable as a unit), plus the four resource limits, inherited across exec/fork.`

新文本（R6 口径）：

> `New session (so the run starts as one process group, killable as a unit — a descendant may still leave the group with setsid; the sweep is the backup for same-netns stragglers), plus the four resource limits, inherited across exec/fork.`

理由："the whole run is one process group" 在后代 setsid 后不成立；写出 "starts as" 与备份关系。

### A7 `_terminate_process_tree` docstring（:1036–1039）

旧文本（逐字）：

> `"""Kill the whole process group, then sweep the namespace.`
>
> `Returns the number of stragglers the namespace sweep killed (the`
> `group kill itself is not counted). Used on timeout.`
> `"""`

新文本（R6 口径）：

> `"""Kill the run's process group, then sweep the run's own network namespace.`
>
> `Returns the number of stragglers the namespace sweep killed (the`
> `group kill itself is not counted). Used on timeout.`
> `"""`

理由：第一句 "whole process group" 本身对 killpg 字面成立；改为 "the run's process group … the run's own network namespace" 是为了写明 sweep 的作用域（本 run netns），与 A4 一致。函数名见 §C，不在本项替换范围内。

### A8 `_run_restricted` docstring：超时杀死整棵树（:1087–1089）

旧文本（逐字）：

> `run is one process group in a new session, so a timeout kills the whole tree, and a namespace sweep then kills anything left (setsid escapees, detached daemons). If the restricted environment`

新文本（R6 口径）：

> `run is one process group in a new session, so a timeout kills the process group, and a namespace sweep then kills anything left in the run's own network namespace (setsid escapees, detached daemons) — except a descendant in a nested network namespace, which the sweep does not cover. If the restricted environment`

理由：与 A1 同一错误表述；后半句的 "If the restricted environment cannot be built…" 保持不变。

### A9 残留错误串：could not terminate the execution process tree（:1203–1205）

旧文本（逐字）：

> `"isolation_violation: could not terminate the "`
> `"execution process tree; residual pids in the "`
> `"run's network namespace: " +`

新文本（R6 口径）：

> `"isolation_violation: could not terminate the "`
> `"run; residual pids in the "`
> `"run's network namespace: " +`

理由：残留检查本身只看本 run netns 内的 pid；"execution process tree" 暗示整棵树已被覆盖，与 R6 实测矛盾。应用时核对：无测试断言该错误串全文（Worker B 本轮 grep：`relaypatch/tests/test_recovery.py` 内 0 命中；见证据文件 §6）。

### A10 `verify_code_task` docstring：whole-tree termination on timeout（:1302）

旧文本（逐字）：

> `and whole-tree termination on timeout. Refuses with RelayError`

新文本（R6 口径）：

> `and process-group plus own-netns termination on timeout. Refuses with RelayError`

理由：该 docstring 是用户可见的保证摘要；"whole-tree termination" 是 GPT R6 点名的表述。

## §B 应用时对账（以 A 的当前文件为准；应用前重新核对）

对账时间：2026-11-29 ~10:0x GMT；A 的当前文件：SHA `52c9bab3…`、62,555 B、1,452 行。

| §A 项 | 在 A 当前文件中的状态 | 应用动作 |
|---|---|---|
| A1（模块 docstring :24–25） | **已取代**：A 改写为 PID-namespace 表述（"the whole run lives in a fresh PID namespace … the kernel SIGKILLs every remaining process in that namespace"） | 不应用；核对 A 的新文本无 whole-tree 表述即可 |
| A2（模块 docstring :32–34） | **已取代**：A 改写为 "the kernel kills them when the run's PID 1 exits" | 不应用；核对即可 |
| A3（sitecustomize :92–95） | **未动**，现为当前文件 :99（单行，见 B4） | 按 B4 应用 |
| A4（注释块 :619–625） | **已取代**：A 改写为 PID-namespace 注释块（现 :625–654） | 不应用；核对即可 |
| A5（`_PROCESS_TREE_KILL` 注释 :642） | **首行未动**，现为当前文件 :671（见 B1）；其后说明文字 A 已改写 | 按 B1 只换首行 |
| A6（`_restricted_preexec` :824） | **未动**，现为当前文件 :904（见 B5） | 按 B5 应用 |
| A7（`_terminate_process_tree` docstring :1036） | **首行未动**，现为当前文件 :1116（见 B6）；其下正文 A 已扩写 PID-namespace 说明 | 按 B6 只换首行 |
| A8（`_run_restricted` :1087） | **已取代**：A 改写为 PID-namespace 表述，但新文本仍含 "kills the whole tree"（现 :1194，见 B2） | 按 B2 应用 |
| A9（残留错误串 :1203） | **未动**，现为当前文件 :1321（见 B7） | 按 B7 应用 |
| A10（`verify_code_task` :1302） | **已取代**：A 改写为 PID-namespace 表述，但新文本仍含 "whole-tree termination"（现 :1421，见 B3） | 按 B3 应用 |

### B1 当前 :671——`_PROCESS_TREE_KILL` 注释首行（源自 A5）

旧文本（逐字，当前文件）：

> `# Kill the whole process tree on timeout (and sweep stragglers after a`

新文本（路径 (a) 口径；若 (b)，同此句——该标志与路径无关）：

> `# Kill the run's process group on timeout (and sweep stragglers after a`

其后各行（A 已改写的 test-seam 说明）不动。

### B2 当前 :1194——`_run_restricted` docstring（A 的新文本，源自 A8）

旧文本（逐字，当前文件 :1194–1196）：

> `namespace, so a timeout kills the whole tree (killpg, then the`
> `launcher's exit as PID 1 makes the kernel SIGKILL every remaining`
> `process in the namespace, including setsid escapees and`

新文本（路径 (a) 口径；括号内的机制说明不动）：

> `namespace, so a timeout kills every process in the run's PID`
> `namespace (killpg, then the`
> `launcher's exit as PID 1 makes the kernel SIGKILL every remaining`
> `process in the namespace, including setsid escapees and`

注：路径 (a) 下 "kills the whole tree" 事实上已成立（PID 1 退出时内核杀死 namespace 内全部进程），但仍替换为 PID-namespace 的精确表述——"whole tree" 是 GPT R6 点名的措辞，且检查 20 禁用它（见 §D）。若最终落地为路径 (b)，本条改为 §A 的 A8 新文本（R6 口径）。

### B3 当前 :1421——`verify_code_task` docstring（A 的新文本，源自 A10）

旧文本（逐字，当前文件）：

> `and whole-tree termination: the run is a fresh PID namespace`

新文本（路径 (a) 口径）：

> `and PID-namespace termination: the run is a fresh PID namespace`

其后 "and the kernel kills all descendants when the run's PID 1 exits, on normal completion and on timeout." 不动。若最终落地为路径 (b)，本条改为 §A 的 A10 新文本（R6 口径）。

### B4 当前 :99——sitecustomize docstring（源自 A3，未动）

旧文本（逐字，当前文件 :96–101）与 §A 的 A3 相同。

新文本（**路径 (a) 口径——与 §A 的 A3 不同，见注**）：

> `A descendant can still escape this Python-level layer by removing the spawn wrappers or the ctypes block from inside the process, by loading native code, or by outliving this run as a detached daemon — but it stays inside the run's PID namespace (and inside the network namespace the host side puts the whole run in, or in a nested network namespace it creates itself, which likewise has no interfaces), so escaping the Python layer no longer buys network access, and the kernel kills it when the run's PID 1 exits. This layer is defense in depth; the namespace is the enforcement.`

注（应用时修正）：§A 的 A3 新文本含 "(which likewise has no interfaces; either way it may outlive the run — see _run_restricted)"，该句在路径 (a) 下已不成立——PID 1 退出时内核杀死 namespace 内全部后代，分离守护进程不再能 outlive the run。应用时改用上文 (a) 口径；若最终落地为路径 (b)，则用 §A 的 A3 原文。

### B5 当前 :904——`_restricted_preexec` docstring（源自 A6，未动）

旧文本（逐字，当前文件）：

> `New session (so the whole run is one process group, killable as a unit), plus the four resource limits, inherited across exec/fork.`

新文本（路径 (a) 口径；若 (b)，用 §A 的 A6 新文本）：

> `New session (so the run starts as one process group, killable as a unit — a descendant may still leave the group with setsid; the run's PID namespace is the guarantee that nothing outlives the run), plus the four resource limits, inherited across exec/fork.`

### B6 当前 :1116——`_terminate_process_tree` docstring 首行（源自 A7，未动）

旧文本（逐字，当前文件）：

> `"""Kill the whole process group, then sweep the namespace.`

新文本（两种路径均适用；其下 A 已扩写的 PID-namespace 正文不动，若 (b) 则该正文须由 A 另行改写）：

> `"""Kill the run's process group, then sweep the run's own network namespace.`

### B7 当前 :1321——残留错误串（源自 A9，未动）

旧文本与新文本同 §A 的 A9（两种路径均适用）。应用时再核对一次无测试断言该错误串全文。

## §C 命名与范围外残留（不替换，仅记录）

- **标识符名不改**：`_terminate_process_tree`（定义，现 :1114）、`_PROCESS_TREE_KILL`（现 :676）两个名字本身含有 "process tree"，但它们是内部标识符，不是保证表述；检查 20 也不禁它们（见 §D）。是否重命名（如 `_terminate_process_group_and_sweep`）由 Worker A 在机制定稿时决定；若重命名，须同步改两处调用点与 `test_recovery.py` 的引用（`_PROCESS_TREE_KILL` 在测试的变异检查中被引用）。
- **`relaypatch/tests/test_recovery.py:221` 注释**（Worker A 的文件，不碰）：`# limits, and whole-tree termination. The canary path in`——该注释仍含 whole-tree 表述；A 在定稿测试文件时应同步改写，本 patch 不覆盖测试文件。
- **已检查、不改**：R6 快照 :577 `# covers sensitive host paths — the whole /home tree, /root, /etc/ssh`——"the whole /home tree" 指文件系统路径，与进程树无关，不在本次清点范围内；检查 20 的短语表也不含它。

## §D 与检查 20 的关系

- 检查 20（`artifacts/W13/validate_report.py`，`w11_status_consistent_with_evidence`）在 verifiers.py 中禁用的短语（大小写不敏感，空白折叠后匹配）：`whole process tree`、`whole-tree termination`、`whole-tree`、`kills the whole tree`、`kill the whole process tree`。
- 本 patch 是检查 20 的**超集**：§A/B 除了上述 5 条短语，还改写了无 "whole" 字样但同样越界的表述（A2 的 sweep 全覆盖、A3 的 netns 恒在、A4 的 setsid 全捕捉、A6 的整 run 单进程组、A9 的 "execution process tree" 错误串）。
- 本 patch 写成时检查 20 的 verifiers 腿仍为 FAIL：当前文件仍含 3 处禁用短语（现 :671、:1194、:1421，即 B1、B2、B3）。应用本 patch 后该腿变绿；检查 20 整体仍须待 Worker A 证据文件落地 + release_decision.md 占位段落填入后才变绿。
