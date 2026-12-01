# /tmp 措辞统一 — canonical 标准段落（R11，2026-11-29，Worker C，纯文档）

触发：GPT R10 终审裁决（`artifacts/R10/gpt_r10_verdict.md`，10,965 B）§三指出：
`test_tmp_outside_worktree_isolated` 证明宿主 /tmp 哨兵不可见，而
`release_acceptance.md` 和 `release_decision.md` 仍将 /tmp 树外可读列为保留限制——
这个边界需要统一记录，不能同时保留两种未经解释的结论。
本文件是统一后的标准措辞，供 Worker A 的 `artifacts/R11/p1_r8_02_ipc_fix.md`、
Worker D 的 `release_acceptance.md`、Worker E 的发送稿 / `review_package.md` R11 一节引用。
引用时逐字采用 §1 的标准段落；需要展开时用 §2 的三项边界结论，不得改写数字与边界。
历史记录不改写：R10 及以前章节原文不动，一律以 dated R11 更正注记追加。

## §1 标准段落（逐字引用）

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

## §2 三项边界结论（与源码 / 测试实际一致）

### (a) 每 run /tmp tmpfs 隔离

- 机制（`relaypatch/relaypatch/verification/verifiers.py`，`_LAUNCHER_SOURCE`，
  /tmp 挂载 :1320–1322，/dev/shm 挂载 :1328–1331）：仅 full tier（covers 非空时）；
  degraded tier 在执行前即拒绝，不适用。挂载前把要绑回的目录按 fd
  （`O_RDONLY|O_DIRECTORY`）打开，挂载后经 `/proc/self/fd/N` 绑回；
  绑回项须为严格位于 /tmp（或 `$TMPDIR`）下的目录，否则拒绝 run；
  工作树本身须为严格位于 temp dir 下的目录，否则 `_run_restricted` 拒绝 run。
- 参数：`size=256M,mode=1777`，`NOSUID|NODEV`，无 `NOEXEC`（/tmp 须仍可执行新编测试二进制；
  setuid 由此处 `NOSUID` 加命令的 `PR_SET_NO_NEW_PRIVS` 中和）；挂载后另 `chmod 1777`。
  256M 上限是有意的：被取代的宿主 /tmp 为 512M，无上限的 fresh tmpfs 会让单 run
  经 /tmp 占满宿主内存（tmpfs 页面不计入 `RLIMIT_AS`）；单 run /tmp 需求超过 256M 会失败，
  当前套件内最大 in-run /tmp 用量仅数 KB。
- 绑回内容：本 run 的工作树、run 目录（launcher、bootstrap、`sitecustomize.py`、
  status 与 netns 文件），另加 `_SANDBOX_TMP_BIND_BACKS` seam 额外项——生产为空，
  仅 setuid 探针测试用它把预建二进制目录传进沙箱。生产中 /tmp 内除工作树与 run 目录外
  别无可见内容。
- 测试证据（`relaypatch/tests/test_recovery.py:2675`，
  `test_tmp_outside_worktree_isolated`，取代 R6 的
  `test_tmp_outside_worktree_sentinel_still_visible`）：宿主 /tmp 下建 0644
  world-readable 哨兵（`R10-TMP-SENTINEL`；0644 是有意的——降权命令只能读
  world-readable 的树外文件，哨兵须为 world-readable 才能测“/tmp 被隐藏”而非测降权）；
  run 内探针（`R10_TMP_ISOLATION_TEMPLATE`，`test_recovery.py:746`）断言哨兵
  `is_file()` 为 False、其 basename 不在 `os.listdir('/tmp')` 中、
  `read_text` 报 `FileNotFoundError`；同时断言工作树文件仍可读。
  外层测试另断言 run 通过且 `sandbox_tier` 为 `full`。

### (b) “工作树外 world-readable 仍可见”到底指哪些路径

逐项说清，分四类，不得笼统：

1. **tmpfs 覆盖、宿主内容不可见（自 R10 起，full tier）**：/tmp、/dev/shm（fresh tmpfs，
   仅绑回本 run 工作树与 run 目录）；/var/tmp（由 /var 遮盖而不可见——自 R5/R6 起即如此，
   不是 R10 新撤回的限制；R10 的残留扫描仍以宿主侧 /var/tmp 为扫描根之一，
   那是宿主侧扫描，与 run 内可见性无关）。
2. **mount-cover 目标、不可见 / 读空**（`_file_cover_targets()`，
   `verifiers.py:880`，目标清单 :902–907；目录盖空 tmpfs，文件绑 `/dev/null`；
   不存在的目标 launcher 跳过）：/home、/root、/etc/ssh、/etc/shadow、/etc/gshadow、
   /var、/opt、/srv、/mnt、/media、/etc/sudoers.d、/etc/cron.d、/etc/ssl/private、
   /etc/sudoers、/etc/shadow-、/etc/gshadow-、/etc/passwd-、/etc/group-、
   /etc/environment、/etc/crontab（20 个目标；另加 `$HOME`，若为绝对路径）。
   其中 /etc/crontab 在本宿主上不存在故 cover 未行使——“/etc/crontab 未行使”
   这一保留限制仍成立，见 §3。
3. **未遮盖、未 tmpfs 覆盖，world-readable 仍可见 / 可读——这才是该表述自 R10 起的
   准确所指**：除上述两类外的一切路径。源码明确列出有意不遮盖的项
   （`verifiers.py:893`–901 注释）：/usr（解释器所在）、/proc 与 /sys
   （namespace bookkeeping）、运行期 NSS 文件 /etc/passwd、/etc/group、
   /etc/localtime、/etc/nsswitch.conf、/etc/hostname、/etc/hosts、
   /etc/resolv.conf、/etc/machine-id（运行必需，非凭证材料）；
   其余如 /etc 未遮盖部分、/dev（除 /dev/shm 外）亦未遮盖。
   在这些路径上，命令以专用沙箱身份运行、supplementary groups 已清空，
   因此只读 world-readable 文件：0600 私有文件（属主为旧冲突 uid 或任何其他真实 uid）
   与 0640 group 文件（属组为调用方 supplementary gid）均不可读、不可写
   （R9 回归测试，`artifacts/R9/p1_r8_02_fix.md`）。
   关于 /proc、/sys：本注记只转述源码注释“有意不遮盖（namespace bookkeeping）”，
   不就二者内逐项内容的可见性另作主张，也不把它们列为残留文件通道。
4. **IPC 对象——不属于文件路径，单独一类，不在上述三类内**：
   生产启动参数（`verifiers.py:747`）仍为 `("unshare", "-m", "-n", "-p", "-f")`，
   无 `"-i"`，即无独立 IPC namespace（`CLONE_NEWIPC`）。Linux IPC namespace 同时隔离
   System V IPC 与 POSIX 消息队列；没有它，POSIX 消息队列（`mq_open` 创建、
   内核持久、未 `mq_unlink` 则存活至系统关闭）与 System V IPC 对象可被同一 IPC
   namespace 内、复用同一 UID 的后一 run 访问。R10 的残留扫描只走
   `/tmp`、`/var/tmp`、`/dev/shm`（`_SANDBOX_SCAN_ROOTS`，`verifiers.py:811`），
   不覆盖 IPC 对象；每 run tmpfs 也不隔离 IPC namespace。
   因此 IPC 跨运行隔离是 R10 终审裁决 §一.1 维持 P1-R8-02 OPEN 的决定性理由，
   待 R11 Worker A 的 `artifacts/R11/p1_r8_02_ipc_fix.md` 修复与裁定；
   本文件不预断其修复结果。

### (c) “发行文件保留限制”——哪些仍成立、哪些已被 tmpfs 隔离取代

| 表述 | 状态（R11，2026-11-29） |
|---|---|
| /tmp 外部工作树可读（R6–R10 保留限制） | **撤回**：自 R10 起 full tier 的 /tmp 宿主内容不可见（§2a）；旧文见下“被更正的旧表述” |
| /dev/shm 外部可读（同款 R6 限制的推论） | **撤回**：同为 R10 fresh tmpfs 覆盖 |
| /var/tmp 外部可读 | **从未成立**：自 R5/R6 起即由 /var 遮盖而不可见；R11 只是明确这一点，不是 R10 新撤回 |
| 工作树外未遮盖路径 world-readable 仍可见 / 可读 | **仍成立**，但所指收窄为 §2(b) 第 3 类路径（/tmp、/dev/shm、/var/tmp 不在其内） |
| mount-cover 目标不可见 / 读空（20 目标） | **仍成立** |
| /etc/crontab 未行使 | **仍成立**（本宿主上该文件不存在，launcher 跳过） |
| degraded 宿主拒绝全部验证 | **仍成立** |
| 具名路径遮盖非完整文件系统；无 seccomp / cgroups | **仍成立** |
| 每 run /tmp tmpfs 上限 256M | **仍成立**（单 run 超 256M /tmp 用量会失败） |
| 租约目录在 tempdir 下，激进 /tmp 清理可删 live 租约 | **仍成立**（扫描 + tmpfs 仍挡泄漏，但并发 run 可能重选同一身份；`artifacts/R10/p1_r8_02_crossrun_fix.md` §6.3） |
| 残留扫描仅覆盖 /tmp、/var/tmp、/dev/shm；10 万条目上限，超限 fail-closed；live POSIX ACL 未做端到端 | **仍成立**（本 VM 无文件系统接受 POSIX ACL，覆盖为 parser 单元测试 + 注入 reader 的扫描测试；同文件 §6.1–6.2） |
| IPC 跨运行隔离；租约生命周期（无 `PR_SET_PDEATHSIG`、TTL 3600 s 无续租）；ACL / 目录遍历 / 元数据读取失败未严格 fail-closed | **仍 OPEN**（R10 终审裁决 §一.1–3；待 R11 Worker A/B 返工裁定） |
| P1-R8-02；W11 全部执行安全性质；R10 `FINAL_VERDICT: FAIL`；GitHub 公开上传 NOT APPROVED | **均不变**——本统一只改措辞，不关闭任何问题 |

## §3 被更正的旧表述（逐字，历史原文不动，更正以 R11 注记追加）

- `artifacts/W14/release_decision.md` R10 更新保留限制（:9）：
  “/tmp 外部工作树可读”——自 R10 起撤回（本文件 §2a）；该行是 R10 历史章节，不改写，
  更正记于该文件顶部 `## R11 更新` 一节。本文件“决定”一节 W11 段落与“局限与待办”
  W11 条目内的 R6/R7 时代同款说法（“`/tmp` 未遮盖”、“/tmp 外部工作树可读”）
  同为历史记录，不改写，以顶部 R11 注记为准。
- `artifacts/R10/release_acceptance.md` “R10 retained limits”：
  “/tmp outside the worktree is still readable”——自 R10 起撤回；
  该文件属 Worker D，本文件不改它，由 Worker D 按本 canonical 更正。
- `artifacts/R1/review_package.md` R8 一节（:285）与 R9 一节（:312、:329–330）：
  “/tmp 树外 world-readable 仍可见”、“`/tmp` 树外仍可读”等——均为 R10 之前的历史章节，
  其“仅 world-readable”的部分在 §2(b) 第 3 类路径上仍成立，但 /tmp、/dev/shm、/var/tmp
  三处自 R10 起已不可见；更正以该文件 R11 一节的 dated 注记为准（Worker E 汇总写入，
  本任务只提供措辞段落，不直接改该文件）。
- `artifacts/R10/p1_r8_02_crossrun_fix.md` 本身的 tmpfs 描述（§2d、§3、§4）自始正确，
  无需更正；R11 只在其末尾追加补记，明确上述撤回与 canonical 指针。

## §4 适用范围与不主张事项

- 本统一只适用于 full tier；degraded tier 在执行前即拒绝验证，tmpfs 与扫描均不适用。
- 本任务为纯文档：未改源码与测试，未跑模型调用、live 调用、浏览器任务，未读 API 密钥，
  未上传 GitHub，未改 `tasks/progress.json`、`tasks/NEXT_ACTION.md`、`~/MEMORY.md`。
- 未新增测试；证据仍为 R10 的 6 项新回归测试与全量套件 315 通过（skipped=2）、验证器 20/20。
- `artifacts/R11/p1_r8_02_ipc_fix.md` 由 Worker A 在写，本文件不改它；
  待 A 完成终报后，Worker C 再按跟进指令把统一措辞注记追加到其末尾。

## §5 证据索引（本文件核对过的来源，均亲自读过原文）

- `artifacts/R10/gpt_r10_verdict.md`（10,965 B）§三——触发句；§一.1–3——IPC、租约、扫描三项 OPEN。
- `relaypatch/relaypatch/verification/verifiers.py`：启动参数 :747；扫描根与上限 :811–812；
  租约 TTL :798；遮盖目标 `_file_cover_targets()` :880、:902–907；
  /tmp 与 /dev/shm tmpfs 挂载 :1320–1332。
- `relaypatch/tests/test_recovery.py`：`test_tmp_outside_worktree_isolated` :2675–2710；
  `R10_TMP_ISOLATION_TEMPLATE` :746–764。
- `artifacts/R10/p1_r8_02_crossrun_fix.md`（30,554 B，SHA256 `c6a875cf…`）§2d、§3、§4、§6。
- `artifacts/W14/release_decision.md`（39,017 B，SHA256 `7af6ead9…`）R10 更新 :9；
  `artifacts/R10/release_acceptance.md` “R10 retained limits”；
  `artifacts/R1/review_package.md`（123,114 B，SHA256 `c8eed763…`）R8/R9/R10 各节。
