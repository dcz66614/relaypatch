# RelayPatch R13 — P1-R8-02 租约判定 fail-open 修复（R13-01–R13-05）

- 工作目录：`~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`
- 基线：R12 最终树。`relaypatch/relaypatch/verification/verifiers.py`
  SHA256 `2969122b21dec9746f9631c3fb00165c618d1b725d93fb4492eefd89cd02118c`（209,827 B）；
  `relaypatch/tests/test_recovery.py`
  SHA256 `e2666b7cff13d7d4282814ee6e7d1313e1f964b7cc2d32205865906a1ac6f9a8`（321,697 B）。
  与 R12 终审裁决（`artifacts/R12/gpt_r12_verdict.md`，12,821 B，SHA256
  `e564f49b44c2963a591c16e3cba66bf9070df5976edcdd056ed567363611d541`）§三所载源码身份一致。
- 修复后：`verifiers.py`
  SHA256 `36d19af7acf8fc69a94052e9c118c4699a8a64cfccd70adc04ac2c512d21c572`（215,970 B）；
  `test_recovery.py`
  SHA256 `94b6d9b72a7ac3d5f317eb4300d0f7b97bb89e57f1843722a6e0b08228297809`（351,333 B）。
- 只动了这两个文件 + 本目录下 3 个新文件（两份笔录 + 本证据文件）。
  未动 `MANIFEST.sha256`、未动 live3 文件、未动 `progress.json` / `NEXT_ACTION.md` /
  `review_package.md`、未碰 Drive、未碰 MEMORY.md、未重建 wheel（那是 R13-06 的工作）。
- 全部工作离线：零模型调用，不碰 ChatGPT，不派浏览器任务，不读 API 密钥，无 live 调用。

## 一、改了什么

### R13-01 — 无 namespace 信息、bootstrap 已死时不得返回 False

- 位置：`verifiers.py` `_sandbox_tree_alive()`（第 2794 行起），无 namespace 分支（约 2864–2874 行）。
- 修前：
  ```python
  if isinstance(sandbox_pid, int):
      return _pid_alive_strict(sandbox_pid)
  return None
  ```
  旧 R11 格式租约（只有 `run_id`、`pid`、`expires`、`sandbox_pid`、`renewals`，无 `pidns`/`netns`）
  + bootstrap 已死时返回 `False`；随后 `_lease_is_stale()` 的
  `if tree_alive is False: if caller_alive: return False; return True`
  直接判 STALE，既不查过期也不查 UID 是否仍有人用。这与 R12 修复报告 §R12-03 自己写的
  “仅知已死的 sandbox_pid 算未知（bootstrap pid 只能证明活、永不能证明死）”直接矛盾，
  也是 `_sandbox_tree_alive()` 文档字符串早已写明、代码却未执行的规则。
- 修后：
  ```python
  # R13 (GPT R12 §一.2): no namespaces recorded -- a dead (or
  # undeterminable) bootstrap pid proves nothing about the rest
  # of the tree. Only a live bootstrap proves life; anything
  # else is unknown, never False. ...
  if isinstance(sandbox_pid, int) \
          and _pid_alive_strict(sandbox_pid):
      return True
  return None
  ```
  活 bootstrap → `True`；死 / 不可判定 / 缺失 → `None`。`_lease_is_stale()` 本身未改逻辑，
  只在 `if tree_alive is False:` 分支上加了注释：`False` 现在只能来自已绑定租约的完整扫描，
  该分支不可能再回收 R11 格式租约（约 3506–3512 行）。未绑定租约的未知树状态沿用已有的
  fail-closed 路径：caller 死 + 未过期 → LIVE；caller 死 + 已过期 → 须经
  `_lease_identity_holder_dead()`（严格 UID/GID 扫描）证明无人持有才 STALE。

### R13-02 — namespace symlink 读取错误时 fail-closed（带 NSpid 深度规则）

- 位置：`verifiers.py` 新增 `_nspid_depth()`（第 2729 行）与 `_proc_ns_member()`（第 2748 行）；
  `_sandbox_tree_alive()` 已绑定分支改用它们（约 2827–2858 行）。
- 修前：`except OSError: continue`（约 2744–2749 行），所有 OSError 都当可跳过。
- 修后：`_proc_ns_member()` 对每条 `/proc/<pid>/ns/<kind>`：
  1. 读得到 → 直接比对；
  2. 读不到且 `_scan_entry_is_gone()` 证明条目已消失（ENOENT 且当下不存在，R12 fix-up round 2
     原则）→ 不是成员，跳过；
  3. 否则读该进程的 `NSpid:` 深度：记录的 namespace 是调用者 namespace 的子 namespace，
     成员比调用者多一层；深度不大于调用者的进程证明不在记录的 pidns 内 → 不是成员，跳过；
  4. 嵌套的（深度更大）、或 NSpid 读不到的 → 返回 `None`（未知），调用方判 LIVE。
  对 netns 用同一条规则：netns 侧深度本身不证明 netns 成员关系，但深度 + 不可读两者合起来
  证明是外来宿主进程——本方进程的 symlink 对本方 root 均可读（R12 测试已证明 uid 60000 成员
  可读），外来进程在本方用户 namespace 中无 CAP_SYS_ADMIN，不可能通过 setns 进入本方
  namespace；且产品树由一次 unshare 同时进入两个 namespace，没有只进其一的路径。
  另加退化守卫：若记录的 pidns 就是调用者自己的 pidns，直接返回 `True`
  （调用者本人就是活成员；产品从不记录这种情况，守卫只为深度规则的前提完整）。
- **为什么不是“所有 OSError 一律返回 None”**：按字面修会在本机上把已绑定租约变成永不回收。
  实测：本机宿主运行时进程（`bash` pid 4453、`hatch` pid 706、`hatch-execd` pid 729，
  位于祖先用户 namespace）对 root 也返回 EACCES（`os.stat` 同样 EACCES，`os.access(F_OK)`
  返回 False），且常驻。字面修会使 R12 自己的对照用例
  （`test_r12_lease_live_when_proc_scan_fails` 的 control：bogus namespace + 死 bootstrap 须判
  STALE）与 R11 的 `test_caller_death_kills_sandbox_tree_and_frees_lease`
  （已绑定租约、树全死须判 STALE 并由第二轮回收同一身份）全部失败——本轮已用探针验证，
  字面修下 bogus-namespace 用例返回 `None` 而非 `False`。NSpid 深度规则是区分两者的唯一
  内核级依据：外来宿主进程深度为 1（与调用者同层），真正成员深度为 2；
  GPT 注入的成员进程深度同样为 2，会被判未知（新测试用真实子 pidns 覆盖这一点）。
  规则细节与剩余假设见 §六。

### R13-03 — 严格 UID/GID 扫描遇单条目读取失败返回未知

- 位置：`verifiers.py` `_live_ids_in_proc_strict()`（第 2682 行起），except 块约 2716–2727 行；
  文档字符串同步改写（第 2689 行起）。
- 修前：文档字符串明写 "Unreadable per-process entries are still skipped."，
  实现 `except (OSError, ValueError): continue`。
- 修后：
  ```python
  except (OSError, ValueError) as exc:
      if isinstance(exc, OSError) and _scan_entry_is_gone(
              "/proc/%s/status" % entry, exc):
          continue
      return None
  ```
  单条目读取失败（EACCES、EPERM、EIO、格式错误的 status）→ 整个扫描返回 `None`（未知），
  调用方 `_lease_identity_holder_dead()` 将其读作“持有者活着”，不得放行身份重用。
  唯一例外仍是可证明已消失的条目（ENOENT 且当下不存在）。`ValueError`（格式错误）同样返回
  `None`。注意：只改了 strict 扫描；best-effort 的 `_live_ids_in_proc()`（供
  `_uid_in_use` / `_id_usable` 作纵深防御）按原契约仍跳过不可读条目，未动——
  它返回 `set[int]`，返回 `None` 会破坏调用方（`uid in None` 抛错）。
  （过程注记：首次编辑曾误把 fail-closed 体写进 best-effort 函数——两函数 except 块文本相同，
  编辑器命中了第一处；当场读区核对发现，随即原样恢复 best-effort 体、再对 strict 函数
  用唯一上下文重做。最终以逐行核对为准，见 §五。）

### R13-04 — R11 旧格式租约与存活 UID holder 的生产路径回归

- 位置：`test_recovery.py` 新增 `test_r13_r11_lease_with_live_uid_holder_blocks_second_acquire`
  （第 5775 行起）与 `test_r13_no_namespace_dead_bootstrap_is_unknown_not_dead`（第 5713 行起）。
- 前者走真实生产路径：R12 driver 起真实沙箱 run（`pdeathsig=none, sleep=60, timeout=120`），
  等租约绑定 pidns 后 SIGKILL driver、再杀 bootstrap 与 unshare 子进程，
  留下 launcher + 命令作为 uid 60000 的孤儿（断言 `victim_uid == 60000`）；
  将 uid/gid 两份租约重写为真实 R11 格式（只保留 `run_id`、`pid`（已死 driver）、
  `expires`（now+3600）、`sandbox_pid`（已死 bootstrap）、`renewals`，重写后逐份核对无
  `pidns`/`netns` 键）；直接断言 `_sandbox_tree_alive() is None` 与两份租约
  `_lease_is_stale() is False`；随后移走 worktree、把残留扫描根指向空目录，
  经真实 `_acquire_sandbox_outer_ids()` 与真实第二轮 `_run_restricted` 各断言一次
  “不得取得 uid 60000”。诚实说明：第二轮 acquire/run 的断言是端到端结果 pin——
  修前它们也被独立的 `_id_usable` 存活进程检查挡住（见 §四），真正区分修前/修后的是
  其上的直接租约判定断言。
- 后者是验收第 2 条的单元级覆盖：无 namespace + 死 bootstrap → `None`；
  无 `sandbox_pid` → `None`；活 bootstrap → `True`；已绑定 + 完整扫描无成员 + 死
  bootstrap → `False`（回收路径必须保留）；未过期 R11 租约 → LIVE；
  已过期且无持有者 → STALE。

### R13-05 — per-PID readlink / status 的 EACCES、EPERM（及 EIO）故障注入测试

- 位置：`test_recovery.py` 第 6012–6256 行，共 8 个新测试方法（3 个 readlink + 5 个 status），
  前缀均为 `test_r13_*`。
- readlink 侧：`test_r13_namespace_readlink_{eacces,eperm,eio}_fails_closed`。
  每个用例造一个真实子 pidns（`_r13_spawn_pidns_member`：子进程 `os.unshare(CLONE_NEWPID)`
  后 fork 出孙进程，孙进程 NSpid 深度为 2，断言核对；不用调用者自己的 pidns——其成员深度
  为 1，与外来宿主进程无法区分），租约只记该 pidns；对照：扫描报活、租约 LIVE；
  注入：补丁 `os.readlink`，对所有 `/proc/<pid>/ns/{pid,net}` 抛指定 errno
  （EACCES / EPERM / EIO，与 GPT“全部 namespace readlink 被拒”一致）→ 须判 `None` / LIVE。
  EIO 用例另折叠一条“可证明已消失”守卫：对一个现存 pid 的 ns/pid 注入 ENOENT 且把
  `os.access` 探针补成 False → 扫描继续完成、死树仍判 `False`。
- status 侧：`test_r13_strict_uid_scan_single_entry_{eacces,eperm,eio}_returns_unknown`
  与 `test_r13_strict_gid_scan_single_entry_{eacces,eperm}_returns_unknown`。
  每个用例 fork 一个真实持有者（`_r13_spawn_uid_holder`：子进程 `setgroups/setgid/setuid(60000)`
  后 sleep，`/proc` 可见的真实 uid/gid 60000 持有者）；对照：strict 扫描含 60000、
  `_lease_identity_holder_dead()` 为 False、已过期 R11 租约 LIVE；注入：只补丁
  `verifiers_module.open`（模块全局遮蔽内置 `open`，只影响产品模块），对
  `/proc/<holder>/status` 抛指定 errno → strict 扫描须为 `None`、持有者须判活、
  租约须 LIVE。EIO（uid）用例另折叠一条“可证明已消失”守卫：对持有者 status 注入 ENOENT
  且把 `os.access` 探针补成 False → 扫描完成（返回集合而非 `None`）。
- 注入实现说明：readlink 注入补丁全局 `os.readlink`（沿用 R12 `test_r12_lease_live_when_proc_scan_fails`
  补丁 `os.listdir` 的先例），status 注入只补丁产品模块的 `open` 属性；两者都在
  `try/finally` 中恢复。R12 `test_r12_lease_live_when_proc_scan_fails` 只注
  `os.listdir("/proc")` 失败的覆盖缺口由此补上。

## 二、两处 fail-open 的修前复现与修后反转（与 GPT 复现条件的对照）

### Fail-open 1：旧格式租约可能被错误回收（GPT §一.2）

GPT 条件：真实存活进程 UID/GID 60000；caller 已死；bootstrap 已死；真实 R11 格式租约；
`expires` 为未来 3600 秒；`/proc` 严格 UID 扫描可见存活 UID 60000 进程。GPT 结果：
`live_holder_visible_in_strict_uid_scan=True`，但租约仍被回收。

本轮复现（R13-04 测试，修前笔录 `r13_prefix_transcript.txt`）：
- 真实沙箱孤儿命令以 uid 60000 存活（`victim_uid == 60000` 断言通过）；
  driver pid 与 bootstrap pid 均已死（前者 SIGKILL + `wait`，后者 SIGKILL）；
  租约重写为 R11 格式后逐份核对无 `pidns`/`netns` 键，`expires = now + 3600`；
  严格扫描含 60000（该断言在修后笔录中通过；修前在它之前已失败，见下）。
- 修前失败点（逐字）：
  ```
  AssertionError: False is not None : R11 lease + dead bootstrap returned dead, not unknown
  ```
  即 `_sandbox_tree_alive()` 返回 `False`，随后 `_lease_is_stale()` 返回 `True`——
  与 GPT 的复现完全一致：活着的 UID 60000 进程未阻止回收。
- 修后（`r13_postfix_transcript.txt`）：同一测试通过——`_sandbox_tree_alive() is None`，
  `_lease_is_stale()` 为 `False`，`_acquire_sandbox_outer_ids()` 与第二轮
  `_run_restricted` 均未取得 uid 60000。

### Fail-open 2a：namespace 扫描遇单个进程读取错误仍判死（GPT §一.3）

GPT 条件：当前真实进程仍属于租约记录的 PID namespace；`/proc/<pid>/ns/pid` 读取注入
`PermissionError(EACCES)`；caller 和 bootstrap 均用已死 PID。GPT 结果：
`_sandbox_tree_alive_with_all_namespace_readlinks_denied=False`，`_lease_is_stale=True`。

本轮复现（R13-02 测试，修前笔录）：租约记真实子 pidns（成员 NSpid 深度 2，
对照：扫描报活、租约 LIVE）；注入全部 ns readlink 抛 EACCES（EPERM、EIO 各一例同理）。
修前失败点（逐字）：
```
AssertionError: False is not None : namespace scan with readlink errno 13 returned a verdict instead of unknown
```
修后：同一测试通过——扫描返回 `None`，租约 LIVE。

### Fail-open 2b：UID/GID 严格扫描同样跳过单条目错误（GPT §一.4）

GPT 条件：真实 UID 60000 存活进程，注入 `/proc/PID/status` 的 EACCES。GPT 结果：
`strict_scan_returned_none=False`，`strict_scan_contains_60000=False`。

本轮复现（R13-03 测试）：修前，5 个 strict 测试均在注入阶段之前就失败——
已过期 R11 租约在 `_lease_is_stale` 的 `tree_alive is False` 分支直接判 STALE：
```
AssertionError: True is not false : expired R11 lease went stale while 60000 is held by a live process
```
（这是 R13-01 的 bug 在同一调用链上的表现；修前笔录中 5 例皆如此。）
注入阶段本身的区分由变异测试 C 隔离证明（见 §四）：只把 R13-03 改回
`except (OSError, ValueError): continue`，其余修复保留，strict 测试在注入断言处失败，
逐字：
```
AssertionError: {0} is not None : strict Uid scan with one status read failing (errno 13) returned a set instead of unknown
```
——扫描返回了只含 uid 0 的集合，60000 被悄悄漏掉，与 GPT 的观测逐字对应。
修后：5 例全部通过——注入 EACCES / EPERM / EIO 时 strict 扫描返回 `None`，
`_lease_identity_holder_dead()` 为 False，租约 LIVE。

## 三、裁决 §四验收 6 条逐条对照

1. R11 格式租约：caller 和 bootstrap 已死，但 UID 60000 仍被存活进程使用，
   第二次 acquire 不得取得 UID 60000。——满足。`test_r13_r11_lease_with_live_uid_holder_blocks_second_acquire`
   修前失败、修后通过；`_acquire_sandbox_outer_ids()` 与第二轮 `_run_restricted` 均断言
   `uid != 60000`（并见 §四关于纵深防御的诚实说明）。
2. 没有 namespace 信息、bootstrap 已死，不得单凭 bootstrap PID 死亡证明整个树死亡。——满足。
   `test_r13_no_namespace_dead_bootstrap_is_unknown_not_dead` 修前失败、修后通过；
   `_sandbox_tree_alive()` 返回 `None`。
3. 已绑定 namespace，但一个进程的 namespace symlink 无法读取，必须判定 LIVE/UNKNOWN，
   不能 STALE。——满足。3 个 readlink 注入测试（EACCES / EPERM / EIO）修前失败、修后通过；
   扫描返回 `None`，租约 LIVE。区分依据见 §一 R13-02：可证明非成员（NSpid 深度）的条目才跳过。
4. 严格 UID/GID 扫描遇到单条目读取错误，不能把未知状态当作空集合。——满足。
   5 个 status 注入测试（Uid：EACCES / EPERM / EIO；Gid：EACCES / EPERM）修前失败、修后通过；
   扫描返回 `None`。
5. 修复前必须能够重新复现本轮两个实际问题；修复后必须证明反转。——满足。见 §二；
   修前笔录 10/10 失败，修后笔录 10/10 通过。
6. R12-01、R12-02、R12-04、IPC、残留扫描已有的通过区域全部保留。——满足。
   全量套件 372 通过（R12 的 362 + 新增 10），standalone ExecutionSafetyTests 93 通过
   （R12 的 83 + 新增 10），0 个 `FAIL:` 行。见 §五。

## 四、新测试：修前 / 修后 / 变异

新测试 10 个，全部位于 `test_recovery.py` 的 `ExecutionSafetyTests`，R13 一节（第 5597–6256 行）：

| 测试 | 覆盖 | 修前 | 修后 |
|---|---|---|---|
| `test_r13_no_namespace_dead_bootstrap_is_unknown_not_dead` | R13-01 / 验收 2 | FAIL | ok |
| `test_r13_r11_lease_with_live_uid_holder_blocks_second_acquire` | R13-04 / 验收 1+2 | FAIL | ok |
| `test_r13_namespace_readlink_eacces_fails_closed` | R13-02 / 验收 3 | FAIL | ok |
| `test_r13_namespace_readlink_eperm_fails_closed` | R13-02 / 验收 3 | FAIL | ok |
| `test_r13_namespace_readlink_eio_fails_closed` | R13-02 / 验收 3（+已消失守卫） | FAIL | ok |
| `test_r13_strict_uid_scan_single_entry_eacces_returns_unknown` | R13-03 / 验收 4 | FAIL | ok |
| `test_r13_strict_uid_scan_single_entry_eperm_returns_unknown` | R13-03 / 验收 4 | FAIL | ok |
| `test_r13_strict_uid_scan_single_entry_eio_returns_unknown` | R13-03 / 验收 4（+已消失守卫） | FAIL | ok |
| `test_r13_strict_gid_scan_single_entry_eacces_returns_unknown` | R13-03 / 验收 4 | FAIL | ok |
| `test_r13_strict_gid_scan_single_entry_eperm_returns_unknown` | R13-03 / 验收 4 | FAIL | ok |

- 修前笔录：`artifacts/R13/r13_prefix_transcript.txt`（10,174 B，
  SHA256 `4f5d35092fee566a370d95a31f5718c0e046c3cca9f1d6a7ff35e43132477126`）——
  命令 `cd relaypatch && python3 -m unittest discover -s tests -k test_r13 -v`，
  2026-11-30 01:24:52 UTC，产品为 R12 基线（SHA256 `2969122b…`，由
  `relaypatch/build/lib/` 副本恢复并核对），测试为最终版（SHA256 `94b6d9b7…`）：
  `Ran 10 tests in 32.475s — FAILED (failures=10)`。
- 修后笔录：`artifacts/R13/r13_postfix_transcript.txt`（2,103 B，
  SHA256 `152f98d678e1073a3fdbf0afeb442602b5542ca92dc5dd9946c5ac06213144f2`）——
  同命令，2026-11-30 01:25:32 UTC，产品为修复版（SHA256 `36d19af7…`）：
  `Ran 10 tests in 32.643s — OK`。
- 变异测试（每次只还原一处修复、跑全部 10 个新测试、随后从保存的修复版副本恢复并
  逐次核对 SHA256 `36d19af7…`；日志在 `/tmp`，因本任务只允许 artifacts/R13 内写
  两份笔录 + 本文件，故变异与全量日志存于 `/tmp`，SHA 见下）：
  - 变异 A（只还原 R13-01 的无 namespace 分支）：7 失败——2 个 R13-04 测试 +
    5 个 strict 测试（它们依赖 R13-01 的已过期 R11 租约路径）；3 个 readlink 测试仍通过。
    日志 `/tmp/r13_mutation_A.txt`（7,188 B，SHA256 `e8d7e85d84f7d0f54970a5e1e994ce6d3721d44ada90b668d94f1e81e8b728bf`）。
  - 变异 B（只把 R13-02 的 `_proc_ns_member` 改回“不可读即非成员”）：3 失败——恰好
    3 个 readlink 测试；其余 7 个通过。
    日志 `/tmp/r13_mutation_B.txt`（4,144 B，SHA256 `774b4b43ed4d6fbaededa597c4ee2a8eef158e589d2b555eecea3082afe29869`）。
  - 变异 C（只把 R13-03 的 strict 扫描改回 `continue`）：5 失败——恰好 5 个 strict 测试，
    失败点在注入断言本身（`{0} is not None`，见 §二）；其余 5 个通过。
    日志 `/tmp/r13_mutation_C.txt`（6,017 B，SHA256 `ded6002a337b373ab53372d62a2b5b9158b4c1c1130aba735a68b0f6c0a7ba87`）。
  变异结果证明三处修复各自独立承载、互不掩盖。
- 真实生产路径日志：R13-04 测试的第二轮 acquire 与第二轮 run 均走真实
  `_acquire_sandbox_outer_ids()` / `_run_restricted`（非 mock），租约文件是磁盘上的真实
  R11 格式文件，持有者是真实沙箱孤儿命令。诚实说明：修前，这两处生产路径断言也被
  `_id_usable` 的存活进程检查挡住——它与租约判定是两道独立的门；本测试的修前失败
  来自其上的直接租约判定断言（`False is not None`），修后两道门都关着。
  另：R13-02 的 readlink 测试用真实子 pidns（unshare 造出，成员 NSpid 深度 2），
  R13-03 的 status 测试用真实 `setuid(60000)` 持有者；故障注入只针对目标系统调用，
  不 mock 产品函数。

## 五、全量套件与 standalone 结果

- 全量套件：`cd relaypatch && python3 -m unittest discover -s tests`——
  `Ran 372 tests in 205.505s — OK (skipped=2)`，0 个 `FAIL:` 行。
  372 = R12 的 362 + 新增 10。日志 `/tmp/r13_full_suite.txt`（16,271 B，
  SHA256 `fda97b56a50394c0af9f0d267618010618e46c59e080a2b64b273b655de8d124`）。
  日志中两行 `{"status": "ERROR", ...}`（`demo-full requires a new database path`、
  `verification database does not exist`）是测试打印的已知非失败输出——R12 的
  `r12_d2_full_suite.txt` 中各出现 1 次，同样不影响 OK 结论。
- Standalone：`cd relaypatch && PYTHONPATH=tests python3 -m unittest test_recovery.ExecutionSafetyTests`——
  `Ran 93 tests in 189.905s — OK (skipped=1)`，0 个 `FAIL:` 行。
  93 = R12 的 83 + 新增 10。日志 `/tmp/r13_standalone.txt`（2,277 B，
  SHA256 `99dee43dd9f34b751ec8562e28e52f9ac9e99bb7155f2b09dec83a042b4e67ba`）。
- 其余核对：`relaypatch/build/lib/` 副本未动（仍为 R12 基线 SHA256 `2969122b…`）；
  运行后无残留 uid 60000 进程、无残留嵌套 pidns、无残留 lease driver；
  `MANIFEST.sha256` 未重写；live3 文件未动；最终两文件哈希见文件头。

## 六、剩余局限（诚实写）

1. **netns 跳过的依据比 pidns 弱一档。** pidns 的 NSpid 深度证明是内核级事实；
   netns 侧对同一进程的跳过依赖产品不变量（一次 unshare 同时进入两个 namespace，
   没有只进其一的路径）+ 可读性论证（外来进程无本方 CAP_SYS_ADMIN，不可能 setns 进入）。
   若未来有产品路径把进程单独放入记录的 netns，该进程可能被漏判。缓解：R13-02 测试
   覆盖的是 pidns（GPT 复现的也是 pidns）；netns-only 租约在产品中不存在，
   其读取失败仍严格返回未知。
2. **NSpid 深度规则假设记录的 pidns 是调用者 pidns 的严格子 namespace。**
   这对 `bind_sandbox_tree` 记录的沙箱 namespace 成立；退化情形（记录的即调用者自己的
   pidns）由提前返回 `True` 守卫。若调用者本身已在多层嵌套 pidns 中运行，规则按相对深度
   计算，仍成立；但未在该环境下实测。
3. **best-effort 扫描未改。** `_live_ids_in_proc()`（`_uid_in_use` / `_id_usable` 用）
   仍跳过不可读条目——它是纵深防御门，不是租约 stale 门。后果：一个从未立过租约、
   且其持有者 status 恰好不可读的新身份，理论上可能被 acquire 选中；一旦立租约，
   strict 门会接管。属 R12 已有行为，本轮未动。
4. **fail-closed 的可用性代价。** `/proc` 持续不可读（严格扫描或 ns 扫描返回 `None`）
   会使相关身份一直 LIVE，直到宿主重启或 `/proc` 恢复——与 R12 的 listdir 规则同一取舍。
   本机实测的常驻外来进程不触发它（深度规则已覆盖），但极端 `/proc` 故障仍会。
5. **未覆盖的环境与后续工作。** Python 3.11、Windows 未测；正式 live3 仍 INCONCLUSIVE；
   未重建 wheel、未更新 manifest、未做 D2 独立审查——这些属 R13-06，不在本 worker 范围内。
   R12 终审提到的 kill-asap 15 秒界限波动未动。
6. **测试辅助的平台限定。** `_r13_spawn_pidns_member` 用 `os.unshare(CLONE_NEWPID)`，
   仅 Linux；`_r13_spawn_uid_holder` 用 `setuid(60000)`，需 root——与本套件其余
   沙箱测试的前提一致。
7. **过程注记。** 首轮修前笔录中 R13-04 测试曾因租约绑定竞态失败
   （在命令出现后、bind 写盘前读租约，`pidns` 缺失）——已改为等 bind 出现（30 秒上限）
   再杀进程并重跑，修前笔录已用最终版测试重录。`_r13_spawn_pidns_member` 的管道读取
   初版读到 EOF 才停，孙进程持有写端致每次阻塞约 60 秒——已改为单次读取，
   含该缺陷的一轮运行已被 kill 丢弃、未记入笔录；修前/修后笔录均为修复后的最终版测试产物。

## 七、文件清单

| 文件 | SHA256 | 大小 |
|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py`（修后） | `36d19af7acf8fc69a94052e9c118c4699a8a64cfccd70adc04ac2c512d21c572` | 215,970 B |
| `relaypatch/tests/test_recovery.py`（修后） | `94b6d9b72a7ac3d5f317eb4300d0f7b97bb89e57f1843722a6e0b08228297809` | 351,333 B |
| `artifacts/R13/r13_prefix_transcript.txt` | `4f5d35092fee566a370d95a31f5718c0e046c3cca9f1d6a7ff35e43132477126` | 10,174 B |
| `artifacts/R13/r13_postfix_transcript.txt` | `152f98d678e1073a3fdbf0afeb442602b5542ca92dc5dd9946c5ac06213144f2` | 2,103 B |
| `artifacts/R13/p1_r8_02_lease_judgment_fix.md`（本文件） | — | — |
