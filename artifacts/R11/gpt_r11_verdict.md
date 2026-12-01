# RelayPatch R11 — GPT 终审裁决原文

- 新对话：https://chatgpt.com/g/g-p-6ade5013e8ec8191b55dca46c27772e1-agent-project-automatic/c/6b0c8314-98dc-83ed-846e-89dd9392708e
- 轮次：新对话第 1 轮（共 5 轮）；旧对话 https://chatgpt.com/c/6b0bf2c2-0e60-83eb-a937-63bb3541400c 的 5/5 轮次已用完，未复用。
- 发送：2026-11-29 约 19:55 GMT；GPT 工作 14 分 46 秒，20:15 GMT 显示 Response complete。
- 模型：GPT-6.2，档位 "6 Extra High"（模型菜单 + composer 发送前均确认，思考滑杆最高 4/4）。
- 29 条 Drive 链接：发送前逐个点开，全部打开成功，无失败（链接 2 首载曾短暂显示 "File could not open"，等待后完整加载；链接 7、8、24 预览加载中但文件名已解析正确）。GPT 回复中亦确认 29 个链接全部成功访问。
- 浏览器任务：browser-task:eba579c0-b98a-5d68-8d71-0ba79efff5f8，云端浏览器 Environment 1，运行 19:49–20:15 GMT。
- 裁决：FINAL_VERDICT: FAIL。GitHub 公开上传 NOT APPROVED。R11 wheel 接受为 provisional release candidate。
- 下一步：R12 返工（R12-01 至 R12-05），完成后在同一新对话提交 R12 终审（第 2/5 轮），不另开对话。

---

本轮已开始按 R11 原始归档材料核查，而不是直接采信提交摘要。

目前有一个重要的审查分界：

**IPC 隔离：**已有生产路径修复前后对照，覆盖 POSIX 消息队列及 System V 消息队列、信号量、共享内存，并专门处理了 /dev/mqueue 继承宿主挂载的问题。

**残留扫描：**已看到针对 ACL 读取、目录遍历、lstat 失败的 fail-closed 修复及生产路径拒绝测试。

**租约生命周期：**发现了必须进一步审查的遗留问题。Worker B 自己披露了约 2% 的启动窗口孤儿现象、parent-death pipe 检查的 fail-open 回退，以及租约过期加宽限后仍可能回收正在运行的损坏进程所持身份。

最后一项尤其重要：增加 PR_SET_PDEATHSIG 和心跳，不自动等于整个沙箱进程树的生命周期已经得到可靠约束。

RelayPatch R11 独立终审裁决
FAIL

FINAL_VERDICT: FAIL

PROJECT_ID: RelayPatch / R11

RELEASE_SHA256_OR_COMMIT: ab753a971ea52e88645e4379ee5df90de24e3f5ca1ffa50ceae5338f48351a59

COVERAGE: 用户提供的 29 个 Drive 链接全部成功访问。已实际读取核心修复报告、修复前后笔录、发行验收报告、源码、测试及发行候选 wheel。源码与 wheel 已进行独立 SHA256 核对。

BLOCKERS: 1 项 P1——P1-R8-02 租约生命周期绑定仍不完整。

NON_BLOCKING: 发行决定文档存在过时状态；Python 3.11、Windows 和真实 POSIX ACL 端到端测试未完成；live3 正式结论仍为 INCONCLUSIVE。

一、问题 1：P1-R8-02 是否关闭？
NOT CLOSED

我的逐项裁定：

独立 IPC namespace — CLOSED — 两条生产启动候选均加入 -i
/dev/mqueue 重挂载 — CLOSED — 正确处理继承宿主 mqueue 挂载视图的问题
POSIX MQ 隔离 — CLOSED — 生产路径 Run A/B 复现与修复对照
System V IPC 隔离 — CLOSED — msg、sem、shm 均有验证
残留扫描 fail-closed — CLOSED — 读取、遍历、元数据失败均拒绝运行
/tmp 措辞统一 — ACCEPTED — 技术边界已澄清，但还有一处文档同步问题
租约生命周期绑定 — OPEN — 仍存在真实启动窗口孤儿及 fail-open 路径

1. IPC 修复：接受
实际读取了：IPC 修复报告、修复前笔录、修复后笔录。关键证据：修复前，同一 outer 身份复用时可以发生跨运行泄漏。修复后，Run A 创建四类 IPC 对象，Run B 复用相同身份，全部返回 ENOENT。宿主侧也无法访问这些新运行留下的对象。/dev/mqueue 视图已重新挂载。12 项 IPC/扫描回归全部通过。特别认可其发现：仅添加 -i 不够，继承宿主 mqueue 挂载仍可能暴露宿主队列视图。这一部分不再要求额外返工。

2. 残留扫描：接受
实际读取了：残留扫描 fail-closed 修复报告。此前的静默跳过已修复：ACL reader 异常；os.listxattr() 失败；os.getxattr() 失败；os.lstat() 失败；os.walk() 不可读目录；扫描根状态异常。7 项扫描新回归通过，生产路径拒绝测试通过。保留 _live_ids_in_proc 的 best-effort 行为是另外一个问题，不应混同于已经修复的残留文件扫描。

3. 租约生命周期：拒绝关闭
这是本轮决定性问题。我实际下载并读取了：租约修复报告、verifiers.py、test_recovery.py。发现以下问题。
A. 启动窗口孤儿并未解决。Worker B 自己记录：20 次 kill-asap 循环出现 1 次孤儿；30 次出现 1 次；40 次出现 2 次。也就是约 2–5% 的实验性复现概率。现场表现为 launcher 与 sleep 仍存活，但中间进程已经死亡。更重要的是，当前正式回归测试主动避开了这个场景：test_recovery.py 的 _caller_death_scenario() 等待 sandbox 进程出现、victim UID 已经开始执行命令、再额外等待 0.5 秒、才 SIGKILL 调用方。测试注释明确说明，这是为了避免启动窗口 flake。因此，9/9 通过证明的是运行已经稳定建立后的调用方死亡处理，而不是完整启动链路的可靠性。
B. parent-death pipe 存在明确的 fail-open。源码 verifiers.py：1094–1103：pipe 创建失败时，将两个 FD 设置为 None，不拒绝运行。1498–1502：没有 pipe 时回退到 getppid() 比较。1519–1520：pipe 读取发生其他 OSError 时直接忽略。1526–1527：继续执行父 PID 比较。但 launcher 是新 PID namespace 的 PID 1，getppid() 返回 0。因此，在 pipe 缺失的情况下，这个回退不能证明父进程仍然存活。这正是引入 parent-death pipe 本来要解决的启动竞态。
C. 调用方 PID 传递也存在并发回退。_popen_sandbox() 通过修改进程全局 os.environ 发布 RELAYPATCH_CALLER_PID，然后在 finally 中恢复。源码注释承认：并发调用时，一个调用可能先恢复环境变量，使另一个 preexec 读取不到预期父 PID，随后退回前后 getppid() 比较。这个比较在父进程已经死亡后可能恒成立。
D. 租约绑定的 PID 不能充分代表整个进程树。源码在 _run_restricted() 中使用：lease.bind_sandbox_pid(proc.pid)，而 _popen_sandbox() 启动的是 bootstrap。因此租约记录的是直接子进程，而不是独立、可验证的整个进程树状态。在已经披露的启动窗口孤儿情形下，bootstrap 及中间进程可能死亡，而 launcher 和命令仍存活。与此同时：_lease_is_stale() 在调用方和记录的 sandbox_pid 均死亡时，可以判定租约 stale。_live_ids_in_proc() 是 best-effort，无法读取 /proc 时返回空集合，无法作为严格的 fail-closed 保证。expires + 300s 后，租约无条件允许回收，即使损坏的运行仍在执行。还有一个需要纠正的论证：目前的命令超时由调用方的 proc.communicate(timeout=timeout_seconds) 实施。调用方被 SIGKILL 后，这个超时处理也不再运行。因此不能把它当作启动窗口孤儿必然会被终止的独立保证。这些不是纯理论上的边缘推断，而是与 Worker B 已经记录的实验现象相对应。结论：PR_SET_PDEATHSIG 的主体机制有效，但进程树生命周期保证尚未闭合。

4. /tmp 文档修正：基本接受，但登记一个 P2
实际读取了 canonical 文件、release_acceptance.md、release_decision.md 和 review_package.md。新的边界表述是合理的：full tier 的 /tmp、/dev/shm 使用每次运行的 fresh tmpfs；/var/tmp 由 /var 遮盖；未遮盖、未被 tmpfs 覆盖的 world-readable 路径仍可能可读；不再笼统声称工作树外全部不可读。但是，release_decision.md 顶部的 R11 更新仍保留了 R10 时代的事实，包括无 -i、IPC OPEN、租约目录仍在 tempdir、没有 PDEATHSIG 等。虽然 release_acceptance.md §4 和 review_package.md R11 注记已有更新解释，发行决定文件仍需同步。这属于文档问题，不是本轮唯一 P1 的决定性原因。

二、问题 2：新 wheel 是否可以作为发行候选？
接受为 provisional release candidate
可以，但不允许公开发行。
我实际从 Drive 下载了 wheel，而不是仅检查提交消息中的 SHA 数字。
R11 wheel 身份核验：160,100 B；SHA-256 ab753a971ea52e88645e4379ee5df90de24e3f5ca1ffa50ceae5338f48351a59；ZIP 条目：41；RECORD：40 个有哈希的文件全部通过逐项校验；wheel 内 verifiers.py 与 Drive 源码逐字节一致；report.py、report.html 哈希符合 manifest；旧 R10 wheel 已正确标记 SUPERSEDED。
验收结果：干净环境离线验收 12/12；第 13 步 live probe EXEMPTED，未运行；核心负例 10/10；验证器 20/20；全量测试 336 通过，skipped=2；ExecutionSafetyTests 57 通过，skipped=1；secrets 重扫 0 真命中；适配器一致性 5/5；建包前后全量测试一致。
第 13 步免除依据是原有 W14 live probe 通过版本的适配器逐字节一致性，而不是新 wheel 自身完成了一次 fresh live run。我接受这一免除链作为 provisional RC 的验收依据，但不把它写成 live 验证通过。另外，Python 3.11 与 Windows 未测试，正式 live3 仍为 INCONCLUSIVE。这些状态不能因为离线验收成功而改变。
发行决定：R11 wheel：接受为 provisional release candidate。GitHub 公开发布：NOT APPROVED。必须等到本轮 P1-R8-02 真正关闭，并重新进行独立终审。

三、最终交给 Muse 的返工要求
本轮只需要集中解决一个核心阻断，不要求无限扩展防御工程。
R12-01 P1 pipe 创建、FD 传递、读取异常全部 fail-closed
R12-02 P1 消除全局环境变量传递父 PID 的并发回退
R12-03 P1 租约绑定可靠的 sandbox 进程树生命周期，不只依赖 bootstrap PID
R12-04 P1 增加确定性启动窗口死亡测试及存活孤儿身份保护测试
R12-05 P2 同步 release_decision.md 中过时的 R10 状态
R12-04 的验收必须覆盖：在 bootstrap fork 前后杀死调用方。在 unshare 创建过程中杀死调用方。在 launcher 设置 PDEATHSIG 前杀死调用方。强制 pipe 创建失败、FD 无效、读取错误。强制 RELAYPATCH_CALLER_PID 缺失。启动窗口留下进程时，第二次运行不得取得仍被该进程使用的身份。租约过期与宽限期结束后，只要沙箱进程仍活着，就不能依靠 /proc 扫描失败来允许身份重用。每项必须有修复前失败、修复后通过、必要的变异测试，以及真实生产路径日志。不要求重新实现 IPC 或残留扫描，也不要求重新做全部历史测试之外的无关功能。

四、最终状态
FINAL_VERDICT: FAIL
P1-R8-02：OPEN。
IPC 隔离：CLOSED。
残留扫描 fail-closed：CLOSED。
租约生命周期：OPEN。
R11 wheel：接受为 provisional release candidate。
GitHub 公开发布：不批准。
REQUIRED_NEXT_ACTIONS：Muse 派发 R12-01 至 R12-04，完成独立审查、真实测试、重新冻结 wheel 和 SHA256，随后在本对话提交 R12 终审。
本对话是新终审对话第 1/5 轮。后续修复继续在这里审查，不另开终审对话。只有出现字面形式的 FINAL_VERDICT: PASS，才允许公开上传 GitHub。
