# RelayPatch R7 终审裁决原文（GPT-6.2 Extra High，同一新对话第 2 轮，共 5 轮）

- 发送：2026-11-29 11:31 GMT（浏览器任务 11:28–11:52 GMT，云端浏览器 Environment 1）
- 新对话：https://chatgpt.com/c/6b0bf2c2-0e60-83eb-a937-63bb3541400c
- GPT 工作 17 分 5 秒，回复完整取回
- FINAL_VERDICT: FAIL

---

RelayPatch R7 独立终审裁决
FINAL_VERDICT: FAIL

R7 的两项指定返工均取得实质成功。但我在实际安装 R7 wheel 后，独立复现了一个新的资源隔离问题：在全局 root UID 映射下，RLIMIT_NPROC 没有阻止 fork bomb。

这属于 W11 资源限制合同的问题，不能因为 PID namespace 已经修好就忽略。

一、三项送审问题
1. P1-R6-01：子 netns 进程逃逸
CLOSED

接受路径 (a)，关闭该阻断。

我实际检查了 R7 wheel 内的 verifiers.py，确认：

两档 sandbox prefix 均增加 -p -f。

launcher 成为新 PID namespace 的 PID 1。

不可信命令由 launcher fork，成为 PID 2。

launcher 使用 waitpid 等待命令并记录准确退出状态。

命令退出后 launcher 退出，内核清理该 PID namespace 内剩余进程。

原来的 netns sweep 保留为辅助机制，不再承担完整进程终止保证。

Linux PID namespace 的内核语义支持这个设计：namespace init 退出时，内核向该 namespace 中的进程发送 SIGKILL。
Linux manual page
+1

实际测试证据：

测试 / 结果
nested-netns + setsid，正常结束 / PASS
nested-netns + setsid，超时 / PASS
逃逸者启动证明文件 / PASS
PID namespace 结束后无残留 / PASS
变异验证 A–D / 按预期失败

特别重要的是，测试不是单纯检查 pgrep 没有找到进程，而是先由孙进程写入 proof 文件，证明逃逸进程确实启动，再验证其被清理。

我还在独立安装的 R7 wheel 上重新运行了两个 nested-netns 回归测试：

2/2 独立复测通过

因此，R6 指出的具体逃逸路径已经关闭。

证据：P1-R6-01 修复报告 · 实际测试源码

2. P2-R6-02：W11 状态声明与证据不一致
ACCEPTED

接受修复。

我实际检查了 release_decision.md 的 R7 当前章节：

R5 的历史表述保留，但已明确作为历史记录。

当前状态明确写为 W11 全部执行安全性质 NOT CLOSED。

P1-R6-01 已按路径 (a) 关闭。

PID namespace 机制和正常结束、超时两类测试均有明确证据。

/tmp、degraded 宿主、无 seccomp/cgroups 等剩余限制没有被隐藏。

我也检查了实际 wheel 中的 verifiers.py：

PID namespace 终止机制说明已经更新。

旧的 whole-tree 错误保证措辞已清除。

代码实际使用的 -p -f 与文档路径 (a) 一致。

验证器检查 20 的设计也有进步：不再只匹配一份文档的固定文字，而是交叉检查证据标记、决策文档与 verifiers.py。

20/20 PASS

有两项非阻断的文档清理建议：

report_validation.json 的检查 18 detail 仍写着 sub-netns descendants survive the sweep。它描述的是 sweep 本身的覆盖边界，但没有同时说明 PID namespace 会清理这些进程，容易被误读。

test_recovery.py:221 的注释仍有旧的 whole-tree termination 用语。R7 修复报告 §9.6 已如实登记。

这两项不推翻主要状态同步结果，但建议在下一次同步中清理。

证据：P2-R6-02 修复报告 · 措辞 patch · release_decision.md

3. R7 wheel 是否可作发行候选
PROVISIONAL RC ACCEPTED

接受作为 provisional release candidate，不批准公开发行。

我实际从 Google Drive 下载了 R7 wheel，并独立计算 SHA-256、检查 ZIP 内容。

R7 wheel 身份

127,932 B

41 个条目，41 个唯一条目

SHA-256

2887c2531709b750370e068ee303e520922e23ba66a28683f515e2e721dad209

打包文件独立核验

文件 / 结果
verifiers.py / SHA MATCH
report.py / SHA MATCH
report.html / SHA MATCH
adapters 5 文件 / 5/5 MATCH

适配器链也做了额外核对：我从 R1 源码 ZIP 中实际提取 W14 wheel，再与 R6、R7 wheel 比较。

结果是 W14、R6、R7 的五个 adapter 文件全部逐字节一致。这使 R6 已接受的 P1-R5-02 免除链继续成立。

验收状态：

项目 / R7 结果
离线验收 / 12/12
第 13 步 live probe / EXEMPTED，NOT RUN
核心负例 / 10/10
Secrets 真命中 / 0
报告验证器 / 20/20
全量套件提交方记录 / 297，OK（skipped=1）

我在自己的 Python 3.13.5 环境还独立完成了：

wheel 干净安装；

relaypatch --help；

demo；

demo-full。

均成功，且 demo 没有模型调用。

需要明确：我没有独立重跑全部 297 个测试；下面的新发现来自实际运行相关测试时得到的结果。

证据：R7 验收报告 · R7 wheel · R7 SHA 核对表

二、新发现的发行阻断：P1-R7-01
OPEN — RELEASE BLOCKER

问题：全局 root UID 映射下，RLIMIT_NPROC 无法可靠限制不可信代码创建进程。

这是本轮独立安装和运行测试时发现的新问题。

1. 实际复现

我的测试环境：

Linux x86_64

Kernel 6.18.57

Python 3.13.5

UID 0

UID map：0 → 0

/sys/fs/cgroup/pids.max：max

我实际安装 R7 wheel，然后直接调用其 _run_restricted，将 _RLIMIT_NPROC 临时设置为 20，运行项目自己的 40-child fork probe。

实际结果

预期退出码 / 42
实际退出码 / 0
预期输出 / FORK_BLOCKED
实际输出 / FORK_ALL_OK

运行记录仍然报告：

max_processes: 20

但实际 40 个子进程全部创建成功。

更重要的是，R7 的 ExecutionSafetyTests 在我的独立复测中：

17/18

唯一失败：

test_process_limit_blocks_fork_bomb

该测试期望退出码 42，实际得到 0。

两个新的 PID namespace 测试仍然全部通过。这是不同的问题，不影响我对 P1-R6-01 的关闭判断。

2. 为什么这是安全问题

Linux getrlimit(2) 文档明确说明，RLIMIT_NPROC 对 real UID 0，或者具有 CAP_SYS_ADMIN / CAP_SYS_RESOURCE 的进程，不一定实施限制。
Linux manual page
+1

R7 使用 unshare -U -r 创建 user namespace。我的实际测试证明，在全局 UID 0 映射的环境中，设置的 NPROC 上限没有阻止 fork。

这意味着：

max_processes: 256 不一定代表真实的进程数量上限。

恶意补丁仍可能大量创建进程。

PID namespace 可以在 run 结束时清理进程，但不能防止运行期间的资源耗尽。

超时限制也不能替代进程数量限制。

R7 证据没有提供足够信息证明该限制在全局 root 映射和没有外部 pids cgroup 限制的环境中仍然有效。

这也使 R7 文档中关于 NPROC 按 UID 统计线程数的说明不够完整。

3. 修复要求

建议 R8 至少完成以下工作：

对全局 root UID 映射增加明确的进程限制探针。

优先考虑使用 per-run cgroup pids.max，单独核实 pids controller 是否可用；memory.max 不可用不等于 pids.max 不可用。

或者在 sandbox 内将不可信命令降权到真正受 RLIMIT_NPROC 限制的非特权 UID。

如果上述限制机制无法建立，则检测到该环境时 fail closed。

新增回归：在 uid_map 0 → 0、pids.max=max 条件下，设定 20 的进程限制，40 次 fork 必须被阻止。

在这个问题关闭之前，我不接受 W11 整体安全性质已经全部关闭。

三、最终状态表

审查项 / 裁决
P1-R6-01 子 netns 逃逸 / CLOSED
P2-R6-02 状态文档同步 / ACCEPTED
R7 wheel 身份及打包 / VERIFIED
R7 provisional release candidate / ACCEPTED
P1-R7-01 root 环境 NPROC 限制 / OPEN
W11 整体执行安全性质 / NOT CLOSED
live3 正式实验 / INCONCLUSIVE
GitHub 公开发行 / NOT APPROVED

R7 的两项返工都值得接受。尤其 PID namespace 方案解决了 R6 最关键的子 netns 进程逃逸问题，测试设计也比此前更有说服力。

但是，进程数量限制是 W11 的明确资源安全要求。实际安装的 wheel 在一个全局 root 环境中没有执行预期的限制，这不能只作为测试环境差异忽略。

最终决定：R7 wheel 保留为 provisional release candidate；不批准公开发行。

P1-R7-01 需要在下一轮关闭。

FINAL_VERDICT: FAIL
