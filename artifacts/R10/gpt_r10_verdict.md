# GPT R10 终审裁决（原文）

- 对话：https://chatgpt.com/c/6b0bf2c2-0e60-83eb-a937-63bb3541400c（同一新对话第 5/5 轮，最后一轮）
- 发送：2026-11-29 16:52 GMT（主聊云端浏览器，GPT-6.2 + Extra High，菜单 "6.2 Extra High"，思考 "Extra High, 4 of 4"）
- GPT 工作 10 分 04 秒，页面显示 "Response complete"；25 个 Drive 链接全部打开成功，无 404，无授权提示
- 浏览器任务运行时：2026-11-29 16:43–17:08 GMT（runtime 实测）

---

RelayPatch R10 独立终审

本轮是本对话第 5/5 轮，按照你的要求，执行最终裁决，不把 provisional acceptance 等同于安全发行批准。

我已从 Google Drive 重新取得 R10 的修复报告、生产源码、完整回归测试、发行验收报告及实际 wheel，并检查了关键实现。

首先确认交付物身份：

R10 release candidate 身份核验通过
148,517 B
51d5f394c2e3abeef08f76606e553da703bc9d03d6202d49692b3b582b42f44c
• ZIP 条目：41
• 唯一条目：41
• verifiers.py：SHA256 与磁盘一致
• report.py：SHA256 与磁盘一致
• report.html：SHA256 与磁盘一致
• adapters：5/5 与 R9 一致
• R10 对 R9：仅 verifiers.py 和 RECORD 两项不同

R10 发行验收最终状态为 COMPLETE，而不是 Worker D 最初留下的 PARTIAL：
• 离线验收 12/12。
• 核心负例 10/10。
• Secrets 真命中 0。
• 验证器 20/20。
• 全量测试 315 通过，skipped=2。
• ExecutionSafetyTests 36 通过，skipped=1。
• 第 13 步 live probe 仍是 EXEMPTED、NOT RUN，不冒充新一轮实测。

这部分我接受为发行候选的工程验收证据。正式 live3 仍然是 INCONCLUSIVE。

一、P1-R8-02：仍未关闭
OPEN — 决定性阻断

我接受 R10 对 R9 原始 /tmp 泄漏的修复，但不接受它已经建立了完整的跨运行隔离。
原因是我在检查实际生产启动参数时，发现一个 R10 没有覆盖的共享资源通道。

1. 新发现：IPC namespace 没有隔离

R10 的生产启动参数仍然是：
("unshare", "-m", "-n", "-p", "-f")
没有 "-i"，也就是没有创建独立的 IPC namespace（CLONE_NEWIPC）。
这很重要。
Linux 的 IPC namespace 不仅隔离 System V IPC，还隔离 POSIX message queues。没有独立 IPC namespace 时，这些 IPC 对象仍然可以被同一 IPC namespace 中的其他进程访问。

其中有一个具体的跨运行泄漏路径：
POSIX message queue：
1. Run A 以宿主 UID 60000 运行。
2. Run A 使用 mq_open() 创建一个权限为 0600 的消息队列。
3. 写入私有数据。
4. Run A 结束，但不调用 mq_unlink()。
5. R10 释放租约。
6. Run B 再次选中 UID 60000。
7. Run B 打开同一个消息队列，读取 Run A 的数据。

这里不是假设 Linux 文件权限失效。
mq_open() 创建的队列，其属主 UID/GID 就是创建进程的有效 UID/GID。
POSIX 消息队列在没有被 unlink 的情况下具有内核持久性，可以一直存在到系统关闭。
而 R10 的残留扫描仅检查：
("/tmp", "/var/tmp", "/dev/shm")
消息队列不属于这三个文件系统路径。
R10 的每运行 tmpfs 也没有隔离 IPC namespace。
因此，即使 R10 的六项新测试全部通过，这种跨运行泄漏仍没有被覆盖。
这不是声称我已经在你的 VM 上实际运行了 mq_open 泄漏探针，而是根据实际生产启动参数、候选身份复用逻辑和 Linux IPC 语义确定的未封闭攻击路径。
这本身就足以维持 P1-R8-02 OPEN。

2. 租约的生命周期仍有竞态

我还发现了两个租约问题。

A. 调用方死亡时，租约可能被提前回收。
R10 的租约记录使用：
{"run_id": ..., "pid": os.getpid(), "expires": ...}
这里保存的是调用 _run_restricted 的宿主进程 PID，不是沙箱实际运行树的生命周期证明。
我检查了 _restricted_preexec() 和 _popen_sandbox()：
• preexec 设置 setsid()。
• 创建独立的 sandbox subprocess。
• 没有设置 PR_SET_PDEATHSIG。
• _lease_is_stale() 在记录 PID 死亡时就认为租约过期。
因此，如果调用方进程被 SIGKILL，沙箱子进程不一定随之终止，但租约会被判定为 stale，允许另一轮取得相同身份。
Linux 提供 PR_SET_PDEATHSIG 专门处理父进程死亡时对子进程发送信号的情形；R10 当前实现没有建立这项保证。

B. TTL 没有续租。
TTL 为 3600 秒，且过期判断独立于进程是否仍存活。
TrustedConfig 实际允许 timeout_seconds 最大为 3600，而租约没有心跳续期。
这意味着最长配置的运行可能在仍然执行时失去租约保护。
此外，R10 自己承认 /tmp 清理程序可能删除租约目录，使并发运行重新获得相同身份。
这些不是普通的测试数量问题，而是身份分配的生命周期问题。

3. 残留扫描不是严格 fail-closed

实际代码中：
• os.listxattr() 失败时返回空 ACL。
• os.getxattr() 失败时跳过该 ACL。
• 不可读取的目录被跳过。
也就是说，扫描程序有可能把无法检查的文件系统状态当作没有 ACL。
这与“只有证明不存在残留才允许复用身份”的安全合同不一致。
R10 的 ACL 测试采用注入 reader 和合成 ACL 字节，证明了 parser 和指定代码路径，却没有证明真实文件系统 ACL 读取失败时能够 fail-closed。

P1-R8-02 最终接受意见

R10 确实完成了：
• 原始 /tmp 跨运行泄漏修复。
• 正常并发运行身份区分。
• 0600 UID 通道与 0040 GID 通道回归。
• 租约正常阻塞与 stale 回收。
• 已扫描路径上的残留所有权检测。
但是，IPC namespace、租约生命周期和扫描失败处理仍未形成完整合同。
建议的最低修复方向：
1. 建立独立 IPC namespace，并验证 POSIX message queues、System V shared memory、semaphores 均不能跨运行访问。
2. 租约必须与实际 sandbox 进程树生命周期绑定，而不是只检查调用方 PID。
3. 租约目录不能放在会被普通临时文件清理程序删除的位置。
4. 租约必须有可靠续期或明确的最大运行时间边界。
5. ACL、目录遍历和文件元数据读取失败必须 fail-closed。
6. 新增 IPC 跨运行泄漏、调用方突然死亡、租约目录被删除、租约过期时运行仍存活的确定性测试。
裁决：P1-R8-02 OPEN。

二、两项额外修正是否接受？
ACCEPTED
这两项我接受。

修正 | 裁决 | 理由
70000 测试假设 | ACCEPTED | _mappable_ranges seam 现在明确限定可映射范围，不再假设真实 root 环境不能映射 70000
NETNS 组合标志回归 | ACCEPTED | 真实嵌套 namespace 创建、后代进程清理均有生产路径证据

NETNS 修正的独立判断

这一项做得正确。
我特别认可它没有继续使用单独的 NETNS_DENIED 测试冒充完整的嵌套 namespace 证明。
新测试明确验证：
• BEFORE_NETNS 与 AFTER_NETNS 不同。
• COMBINED_NETNS_OK。
• 孙进程 proof 文件记录的 namespace ID 与 AFTER_NETNS 一致。
• 正常结束后没有残留。
• 超时后没有残留。
• 去掉 PID namespace 清理机制后，两项测试均在残留进程断言处失败。
这证明的是：即使不可信命令成功创建真实嵌套网络命名空间，PID namespace 仍能清理其 setsid 逃逸后代。
它没有证明嵌套 netns 内部的网络连通性已经被独立测试。Worker B 也诚实记录了这一局限。
我接受其实际证明的范围，不扩大解释。
文档同步也接受：
• test_recovery.py 的旧断言已改正。
• verifiers.py 的相关说明已更新。
• release_decision.md 已加入 R10 更正。
• review_package.md 和 NEXT_ACTION.md 均有 dated R10 更正注记，历史章节保留而非悄悄改写。
证据：
• R10 extra fixes
• review_package.md
• NEXT_ACTION.md

三、新 wheel 是否可作发行候选？
PROVISIONAL RC ACCEPTED
可以，作为 provisional release candidate。
前面已经完成的独立身份核验及验收结果成立。
尤其是：
• R10 wheel 实际下载核验。
• 打包源码与磁盘一致。
• 适配器 5/5 与 R9 一致，P1-R5-02 exemption 链成立。
• 拆包核对完成。
• Secrets 重扫完成，0 真命中。
• 建后全量套件重新运行，315 通过。
• 验证器 20/20。
第 13 步没有运行，仍然是免除，不是 PASS。Python 3.11、Windows 仍未测试。
这不妨碍接受为 provisional RC，但不代表安全发行批准。
另外，R10 的 /tmp 隔离证据与发行文件中的保留限制存在措辞不一致：test_tmp_outside_worktree_isolated 证明宿主 /tmp 哨兵不可见，而 release_acceptance.md 和 release_decision.md 仍将 /tmp 树外可读列为保留限制。这个边界需要统一记录，不能同时保留两种未经解释的结论。

四、最终接受表

审查项目 | 最终裁决
P1-R8-01：setuid 特权重新获取 | CLOSED
R9 原始 /tmp 跨运行泄漏 | 原始复现 CLOSED
R10 每运行身份租约 | 部分 ACCEPTED
R10 /tmp、/dev/shm 隔离 | ACCEPTED
R10 文件残留扫描 | 部分 ACCEPTED
IPC 跨运行隔离 | OPEN
租约进程生命周期保证 | OPEN
ACL 扫描 fail-closed | OPEN
70000 测试可移植性修复 | ACCEPTED
NETNS 组合标志回归 | ACCEPTED
NETNS 文档修正 | ACCEPTED
R10 wheel 身份 | VERIFIED
R10 离线发行验收 | COMPLETE
R10 provisional RC | ACCEPTED
W11 整体执行安全性质 | NOT CLOSED
live3 正式实验 | INCONCLUSIVE
GitHub 公开发行 | NOT APPROVED

五、最终裁决

R10 是一次有实质价值的返工。
它确实解决了 R9 中直接复现的 /tmp 文件泄漏，也修正了此前关于嵌套网络命名空间的错误安全表述。
但是，R10 仍然把 UID/GID 复用作为身份分配策略，却没有隔离全部依赖这些身份的持久化资源。
IPC namespace 是一个尤其重要的遗漏：它不属于文件残留扫描覆盖范围，也不受 /tmp 和 /dev/shm 的 per-run tmpfs 保护。
与此同时，租约的进程死亡判断仍可能早于真实 sandbox 进程树的终止。
这意味着，我不能证明两个运行之间不会再次共享身份并交换私有数据。
因此：
• 接受 R10 wheel 作为返工候选。
• 接受两项额外修正。
• 不接受 P1-R8-02 关闭。
• 不批准 GitHub 公开上传。
• 不将离线验收 PASS 转换成整体安全 PASS。
FINAL_VERDICT: FAIL

---

主聊备注（不属于 GPT 回复正文）：
- 本对话 5/5 轮已用完（R6=1、R7=2、R8=3、R9=4、R10=5），同一对话不得再送审。下一轮终审（如 R11）须开新对话。
- GitHub 公开上传 NOT APPROVED，项目继续不公开。
- 待 RelayPatch 协调员处理：核对本文件与浏览器任务回执一致、更新 progress.json（R10_FAIL）与 NEXT_ACTION.md、上传裁决到 Drive、规划 R11 返工（IPC namespace、租约生命周期绑定、fail-closed 扫描、/tmp 措辞统一）。
