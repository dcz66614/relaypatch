# R15-01 — sandbox_pid liveness UNKNOWN 修复（P1-R8-02）

- 任务：R15-01 Sandbox PID Unknown-State Fail-Closed（GPT R14 终审新发现，`artifacts/R14/gpt_r14_verdict.md` §一/§三，裁决 FINAL_VERDICT: FAIL，P1-R8-02 仍 OPEN）
- 修复范围：只改 `relaypatch/relaypatch/verification/verifiers.py` 与 `relaypatch/tests/test_recovery.py`；未动 IPC、R13 namespace 扫描、R14 分配扫描、残留扫描。
- 起始产品（R14）：`verifiers.py` SHA256 `e5bb00f4bcd34f70a055a8bd06302a44037067953cde6c0ae17ad45b0c0ed618`（220,097 B）；`test_recovery.py` SHA256 `8869fab060f6e5430d3a62aba31dcda67ff00e70772de8e582ca084cc3159149`（378,794 B）；裁决原文 `artifacts/R14/gpt_r14_verdict.md`（10,501 B，SHA256 `590a5f4bab6c6e06eee3cfb54f11a3f8823c181e2244ac3523990799e7dcfb05`）。
- 修复后产品：`verifiers.py` SHA256 `d83a566b96ed9ee162f9f53cf348a7dac75f28cf00acef5c1c16b27871aef08f`（221,115 B，+1,018 B）；`test_recovery.py` SHA256 `b509437f67b912a57a26e16ce93fbaad85976c4d7994b58a41a2c41b8b37bdec`（391,016 B，R14 + 5 项新 `test_r15_*` 测试）。
- 日期：2026-11-30（UTC）；Python 3.12.3；全程离线，零模型调用。

## 1. 问题复现（GPT 条件 + 修前复现输出逐字）

GPT 在最终 R14 wheel 上故障注入复现的条件（裁决原文 §一）：

| 条件 | 实际结果 |
| --- | --- |
| caller 已死亡 | 确认 |
| R11 租约已过期 | 是 |
| sandbox_pid 对应进程仍存活 | 是 |
| /proc/sandbox_pid/stat 注入 EACCES | 是 |
| sandbox_pid liveness | None |
| 当前 UID 60000 holder | 尚未出现 |
| _sandbox_tree_alive() | None |
| _lease_is_stale() | True |
| 真实 _acquire_one_id() | 成功取得 UID 60000 |

本 worker 在 R14 产品（`verifiers.py` SHA256 `e5bb00f4…`）上用复现脚本（`/tmp/r15_repro.py`，临时脚本，不进 wheel、不进证据包正文；注入方式沿用 R13/R14 先例：只在产品模块内补丁 `verifiers_module.open`，使 `/proc/<sandbox_pid>/stat` 的打开抛 `OSError(EACCES)`，try/finally 恢复；候选 id 强制为单条 `[(60000, "forced-test-candidate")]`，与 GPT 复现相同的 seam，使结果非此即彼：取走 60000 或拒绝）重跑，输出逐字如下（另见 `artifacts/R15/r15_prefix_transcript.txt` 第一部分）：

```
verifiers_sha256: e5bb00f4bcd34f70a055a8bd06302a44037067953cde6c0ae17ad45b0c0ed618 (R14)
caller_pid_dead=True
sandbox_pid_still_running=True
sandbox_pid_liveness=None
tree_alive=None
strict_scan_sees_candidate_uid=False
lease_stale=True
second_acquire=(60000, 'forced-test-candidate')
victim_lease_run_id_after=second-run
IDENTITY_REUSED_WHILE_SANDBOX_PID_LIVENESS_UNKNOWN=True
```

与裁决逐字一致的 9 行关键行全部复现。复现走真实 `_acquire_one_id()`，不是 mock，也不是只调内部判断函数。

## 2. 根因（附行号）

`_pid_alive_strict()`（`verifiers.py` 第 2646 行）是三态函数，docstring 明文规定：

- `True`：pid 是活进程；
- `False`：已证明死亡（`/proc/<pid>/stat` 不存在 → `FileNotFoundError`，或状态为 `Z`）；
- `None`：无法判断——`/proc/<pid>/stat` 读取抛 `OSError`（EACCES/EPERM/EIO 等）时返 `None`，“never False — an undeterminable pid must never be reported dead”。

`_lease_is_stale()`（第 3462 行）caller-dead、无 namespace 的旧格式租约分支，R14 代码（裁决引第 3587–3593 行）：

```python
sandbox_pid = data.get("sandbox_pid")
if isinstance(sandbox_pid, int):
    if _pid_alive_strict(sandbox_pid):
        return False
if now <= data["expires"]:
    return False
return _lease_identity_holder_dead(path)
```

错配：`if _pid_alive_strict(sandbox_pid):` 只测真值。`True` → LIVE（对），`False` → 继续（对），但 `None` 也被当作假值继续走过期检查与 holder 扫描（错）。holder 扫描只能看到已经使用该身份的进程，不能证明一个仍在启动、尚未降权到该身份的 bootstrap 已死；租约过期 + 尚无 holder 时 `_lease_identity_holder_dead()` 返真，租约判 STALE，`_acquire_one_id()` 随即把 UID 60000 交给第二个 run，覆盖原租约。

同一函数的其余分支没有这个问题：`_sandbox_tree_alive()` 返 `None` 时 caller-dead 路径直接 LIVE（第 3566 行附近注释）；caller-alive 的 bound-lease 分支（R14-02）同样直接 LIVE。只有这条 caller-dead、无 namespace、有 `sandbox_pid` 的分支漏了三态判断。

## 3. 修复

最小改动，只改该分支（修复后文件第 3592–3609 行，改动行为第 3604–3605 行）+ 该分支注释 + `_lease_is_stale` docstring 中对应规则句的 R15 注记。`_pid_alive_strict()` 本身的返回值语义未动（返 `None` 的规定是对的）。

R14 代码：

```python
        sandbox_pid = data.get("sandbox_pid")
        if isinstance(sandbox_pid, int):
            if _pid_alive_strict(sandbox_pid):
                return False
```

R15 代码：

```python
        sandbox_pid = data.get("sandbox_pid")
        if isinstance(sandbox_pid, int):
            # R15 (GPT R14 §一/§三 R15-01): _pid_alive_strict()
            # is tri-state -- True = alive -> LIVE, False =
            # provably dead -> continue to the expiry/holder
            # checks below, None = undeterminable -> LIVE. The
            # old code only tested truthiness, so None fell
            # through exactly like False and the lease went STALE
            # while its bootstrap might still be alive (a
            # bootstrap that has not dropped to the identity yet
            # is invisible to the holder scan). Only a
            # proven-dead bootstrap may continue.
            sandbox_alive = _pid_alive_strict(sandbox_pid)
            if sandbox_alive is not False:
                return False
```

三态表（该分支）：

| `_pid_alive_strict(sandbox_pid)` | 含义 | 分支结果 |
| --- | --- | --- |
| `True` | bootstrap 存活 | LIVE（`return False`），与修前相同 |
| `False` | 已证明 bootstrap 死亡 | 继续：过期检查 + `_lease_identity_holder_dead()`，与修前相同 |
| `None` | 无法判断（`/proc/<pid>/stat` 不可读） | LIVE（`return False`），**修前误继续，修后修正** |

docstring 补记：`_lease_is_stale` 规则句“the caller is dead and tree liveness is undeterminable … unless the recorded bootstrap pid is dead or absent AND now is past expiry AND no live process holds the lease's identity”后加 R15 注记——“dead”指 `_pid_alive_strict()` 返 `False`；返 `None` 是 undeterminable，永不视为死亡。

## 4. 新增测试清单（5 项，全在 `ExecutionSafetyTests` 内，全部走真实 `_acquire_one_id()`）

候选 id 强制为单条 `[(60000, "forced-test-candidate")]`（`_r15_patch_candidates_60000`，try/finally 恢复；与 GPT 复现同一 seam），使每次 acquire 非取走 60000 即抛 `RelayError`。注入方式沿用 R13/R14 先例：`_r13_patch_verifiers_open(target, err_no)` 只在产品模块内让 `open("/proc/<sandbox_pid>/stat")` 抛指定 `OSError`，try/finally 恢复；注入点即 `_pid_alive_strict()` 实际读的那个调用。sandbox_pid 用 `_r15_spawn_sandbox_sleeper()` fork 的真实活进程（root 身份，不持有 uid 60000）；死亡 pid 用 `_r13_dead_pid()`（fork 后退出并回收）。

| # | 测试 | 注入 / 设置 | 断言 |
| --- | --- | --- | --- |
| (1) | `test_r15_sandbox_pid_stat_eacces_stays_live` | caller 死、R11 租约过期、无 holder、sandbox_pid 活、`/proc/<pid>/stat` 注入 EACCES | `kill(pid,0)` 存活；`_pid_alive_strict` 为 `None`；`_sandbox_tree_alive` 为 `None`；`_lease_is_stale` 为 False；真实 acquire 抛 `RelayError`；victim 租约 run_id 仍为 `r15-victim` |
| (2) | `test_r15_sandbox_pid_stat_eperm_stays_live` | 同 (1)，注入 EPERM | 同 (1)，errno 1 |
| (3) | `test_r15_sandbox_pid_stat_eio_stays_live` | 同 (1)，注入 EIO | 同 (1)，errno 5 |
| (4) | `test_r15_caller_dead_no_holder_expired_not_reclaimed` | GPT 复现原样端到端：caller 死、过期、无 holder、sandbox_pid 活、stat 注入 EACCES | `caller_pid_dead=True`；`sandbox_pid_still_running=True`；liveness `None`；tree `None`；strict 扫描不见 60000；`lease_stale=False`；真实 acquire 抛 `RelayError`；victim run_id 仍为 `r15-victim`（即 `IDENTITY_REUSED_WHILE_SANDBOX_PID_LIVENESS_UNKNOWN=False`）。注：无注入时本例修前即通过（活 sandbox_pid 本来就证活），注入才是复现条件，不是 pin——见测试注释 |
| (5) | `test_r15_sandbox_pid_dead_expired_still_reclaimed` | caller 死、sandbox_pid **明确死亡**、无 holder、租约过期，无注入 | `_pid_alive_strict` 为 `False`；`_lease_is_stale` 为 True；真实 acquire 取 `(60000, "forced-test-candidate")`；租约 run_id 变为 `r15-second-run`。这是必须保留的行为，不是 pin |

## 5. 修前 / 修后笔录摘要

- 修前笔录：`artifacts/R15/r15_prefix_transcript.txt`（5,916 B，SHA256 `7dfeab0897282cc0cace23e695e6fe565a5d95b339803ee5b7baff0a3853bd8d`）。R14 产品（`verifiers.py` `e5bb00f4…`，220,097 B）、测试文件 `b509437f…`（391,016 B，R14 + 5 项新测试）、2026-11-30 19:07 UTC。
  - 第 1 步复现：9 行关键输出与裁决逐字一致（见 §1），`IDENTITY_REUSED_WHILE_SANDBOX_PID_LIVENESS_UNKNOWN=True`。
  - 第 2 步 5 项新测试：`Ran 5 tests in 0.057s`，`FAILED (failures=4)`——(1) FAIL（`AssertionError: True is not false : R11 lease went STALE … (errno 13)`）、(2) FAIL（errno 1）、(3) FAIL（errno 5）、(4) FAIL（`lease_stale is not False`）、(5) ok（修前通过，符合要求；若修前失败则说明脚手架有问题）。
- 修后笔录：`artifacts/R15/r15_postfix_transcript.txt`（2,671 B，SHA256 `7551135a81a99826e2822616ffd244732db1e7094f9c80cb74f099972e909650`）。修复后产品（`verifiers.py` `d83a566b…`，221,115 B）、同一测试文件 `b509437f…`。
  - 同条件复现逐字输出：`lease_stale=False`；`second_acquire=RelayError: isolation_violation: no safe sandbox uid available (no usable subordinate range and no free, mappable id in the reserved range 60000-61183); refusing to run`；`victim_lease_run_id_after=r15-victim`；`IDENTITY_REUSED_WHILE_SANDBOX_PID_LIVENESS_UNKNOWN=False`。两处 GPT 复现均反转。
  - 5 项新测试：`Ran 5 tests in 0.029s`，`OK`——(1)–(5) 全部通过。

## 6. 变异测试结论

- 变异 M1：只把新分支改回 R14 代码（`if _pid_alive_strict(sandbox_pid): return False`，其余修复、注释与测试不动），跑全部 5 项新测试；随后从保存的修复版副本（`/tmp/r15_verifiers_fixed.py`，SHA256 `d83a566b…`）恢复并逐次核对 SHA256。
- M1 结果：`Ran 5 tests in 0.078s`，`FAILED (failures=4)`——(1) EACCES FAIL、(2) EPERM FAIL、(3) EIO FAIL、(4) 端到端 FAIL、(5) ok。逐项失败数与修前笔录一致，证明 5 项新测试确实由该分支的修复驱动，而非脚手架或他处改动。
- 恢复核对：恢复后 `verifiers.py` SHA256 回到 `d83a566b96ed9ee162f9f53cf348a7dac75f28cf00acef5c1c16b27871aef08f`，与保存的修复版副本逐字节一致；恢复后重跑 5 项新测试 `Ran 5 tests`，`OK`。
- 注：变异日志按任务要求放在 `/tmp`（`/tmp/r15_mutation_m1.txt`）；本 VM 的 `/tmp` 在不同 exec 会话间不共享，日志文件在后续会话中已不可见，结论与逐项失败数以本文件 §6 与修前笔录为准。复现脚本 `/tmp/r15_repro.py` 同样为临时脚本；其输出已逐字存入修前/修后笔录，场景本身亦已固化为测试 (4)，可随时重跑。

## 7. 全量回归结果

修复后（`verifiers.py` `d83a566b…`，测试文件 `b509437f…`），从 `relaypatch/` 内跑：

- 全量套件 `python3 -m unittest discover -s tests`：`Ran 390 tests in 220.296s`，`OK (skipped=2)`。R14 全量为 385，390 = 385 + 5 项新测试；无失败，失败测试名无（无任何失败用例）。
- Standalone `tests.test_recovery.ExecutionSafetyTests`：`Ran 111 tests in 207.226s`，`OK (skipped=1)`。R14 为 106，111 = 106 + 5 项新测试。
- R12 + R13 + R14 旧测试子集（25 + 10 + 13 = 48 项，显式点名重跑）：`Ran 48 tests in 114.772s`，`OK`——R14 的 13 项、R13 的 10 项、R12 的 25 项全部通过，无任何原有断言被削弱。
- 全程无失败、无跳过用例变绿：两次全量/standalone 均为一次通过，无需修复重跑。

## 8. 诚实局限

- 可用性代价：liveness 未知时租约一直 LIVE，直到宿主重启、`/proc` 恢复可读、或租约被其他 fail-closed 路径处理。一次持续的 `/proc/<pid>/stat` 读取故障会把该身份无限期锁住——这是 fail-closed 的既定代价，与 R12/R13/R14 的未知即 LIVE 原则一致。
- 覆盖范围：本修复只覆盖 caller-dead、无 namespace 的旧格式租约分支。caller-alive 分支已由 R14-02 覆盖（bound 租约 caller 活着时永不回收）；有 namespace 的分支由 `_sandbox_tree_alive` 的 `None → LIVE` 规则覆盖；`_pid_alive_strict()` 返回 `False` 的含义（已证明死亡）未变，测试 (5) 证明正常回收能力保留。
- 未覆盖：`/proc/<pid>/stat` 内容损坏（非 OSError 的解析失败）同样返 `None`，本修复一并视为 LIVE，但未为该路径单独加测试；`sandbox_pid` 字段缺失或非 int 的租约走原有“无 sandbox_pid”路径，不受本分支影响。
- 未测：Python 3.11 / Windows；live sandbox 进程；新 wheel 构建与打包（本任务只改两个源码文件，wheel/manifest/Drive 由别的 worker 负责）。
