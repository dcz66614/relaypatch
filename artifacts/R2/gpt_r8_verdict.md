# RelayPatch R8 独立终审裁决

> 来源：ChatGPT 新对话 https://chatgpt.com/c/6b0bf2c2-0e60-83eb-a937-63bb3541400c，第 3 轮（R6=1，R7=2，R8=3）。
> 发送时间：2026-11-29 13:15 GMT；模型：GPT-6.2 + Extra High（发送前菜单核对，思考档位 4/4）；附件 r8_send_draft.md，23 个 Drive 链接发送前逐个打开核对。
> GPT 回复："Worked for 18m 21s"，"Response complete"。FINAL_VERDICT: FAIL。
> 以下为裁决全文逐字记录（页面渲染时被拆成片段的 inline code 已按原意拼接）。

FINAL_VERDICT: FAIL
R8 的普通 root-mapped fork-bomb 修复确实有效，两项文档清理也已完成，R8 wheel 的身份与离线验收均通过。
但是，我在实际安装 R8 wheel 后，又发现了两个新的安全问题：
1. P1-R8-01：不可信命令可以通过 setuid-root 可执行文件重新取得 UID 0，从而绕过刚刚建立的 RLIMIT_NPROC 限制。
2. P1-R8-02：降权 UID 使用调用者 UID + 1，导致不可信命令获得其他真实宿主账户的文件访问权限。
第一个问题直接影响本轮最重要的修复目标，第二个问题违反了 R8 自己声明的文件访问边界。
因此不批准公开发行。

## 一、P1-R7-01：是否关闭？
未能完全关闭
这里必须区分两个结论：
• R7 原来的直接 root UID 映射失效问题：修复有效。
• R8 的降权机制能否作为对抗不可信代码的可靠进程数量限制：尚不能接受。

### 1. 我独立验证了 R8 的正常降权机制
我实际下载并安装 R8 wheel，在初始 user namespace 的真实 root 环境中运行测试。
环境：UID 0；uid_map 完整初始 namespace 映射；Python 3.13.5；cgroup pids.max max；RLIMIT_NPROC 20
通过 R8 生产 _run_restricted 路径运行 40-child fork probe。
正常降权测试通过
实际 namespace 映射
0          0          1
1000       1          1
实际命令身份
UID 1000
GID 1000
实际 fork 结果
PIDSMAX max
FORK_BLOCKED
exit code 42
40 次 fork 在第 19 个子进程后被阻止。
这次测试确实复现了 R7 所要求的 root mapping 条件，而且没有依靠 cgroup 限制。
我还直接从 Drive 的 R8 test_recovery.py 取出完整测试文件，在实际安装的 R8 wheel 上重新运行 ExecutionSafetyTests：19/19 PASS
这证明 R8 修复了 R7 的直接复现。

### 2. 新发现 P1-R8-01：setuid 可以重新取得 root
但上述测试还没有证明不可信代码无法绕过降权。
我进一步检查了 R8 的 _SOCKET_BLOCKER 和 launcher。
发现：
• os.posix_spawn 被 Python wrapper 包装。
• wrapper 的原始函数仍然保留在 __closure__ 中。
• 不可信 Python 代码可以通过 os.posix_spawn.__closure__[0].cell_contents 取得原始系统调用接口，绕过 wrapper。
• R8 没有设置 PR_SET_NO_NEW_PRIVS。
• 没有对宿主可执行文件系统建立普遍的 nosuid 限制。
因此，降权后的命令仍可能执行 setuid-root 可执行文件。
我做了实际对抗复现：
在测试环境创建一个临时、root-owned、mode 4755 的 setuid 测试程序。然后在 R8 sandbox 内通过原始 posix_spawn 函数启动它。
该测试程序依次执行：
1. 检查 real/effective UID。
2. 调用 setuid(0)。
3. 尝试创建新的 network namespace。
4. 在 RLIMIT_NPROC=20 下尝试创建 40 个子进程。
实际对抗测试成功绕过限制
进入 setuid 程序
BEFORE ruid=1000 euid=0
重新取得 root
SETUID0 rc=0
AFTER ruid=0 euid=0
重新取得 namespace 能力
UNSHARE_NET rc=0
进程数量限制
NPROC soft=20 hard=20
FORK ALL_OK kids=40
这不是推测。我实际运行了 R8 的生产 sandbox 代码，成功完成上述操作。
需要说明：setuid 测试程序是我为验证内核行为临时创建的，不是项目自带程序。但它证明了 R8 没有阻止 setuid 特权转换，而 Python wrapper 又不是不可绕过的安全边界。
这意味着，R8 不能仅凭直接 fork probe 通过，就声称不可信代码无法重新获得进程数量限制的豁免。
修复要求：
• 在不可信命令执行前设置不可撤销的 PR_SET_NO_NEW_PRIVS。
• 或建立可靠的 nosuid 执行边界。
• 保留内核级进程限制。
• 新增回归测试：通过原始 posix_spawn、_posixsubprocess.fork_exec 等绕过 Python wrapper，尝试执行 setuid-root 程序。
• 验证不能重新取得 UID 0、不能重新取得相应能力，且 40-child fork 必须被阻止。

### 3. 新发现 P1-R8-02：UID + 1 不是专用沙箱身份
R8 使用：
_downgrade_outer_uid = os.getuid() + 1
在真实 root 主机上：
调用 UID = 0
降权外部 UID = 1
我实际检查了宿主：
UID 1 = daemon
GID 1 = daemon
这不是专用的沙箱账户。
我在实际 R8 _run_restricted 路径下做了另一项测试：
• 在 /tmp 创建一个文件。
• 文件属主设为 UID 1。
• 文件权限设为 0600。
• 从 R8 sandbox 内以降权后的 UID 1000 访问。
结果：
私人文件读取成功
UID 1000
CANARY UID1_PRIVATE_CANARY
我又进行写入测试：
原内容：ORIGINAL
写入后：MODIFIED_BY_SANDBOX
宿主文件确实被修改，文件仍然是 UID 1 所有、权限 0600。
另外，我检查了 supplementary groups：
R8 bootstrap 先写入 setgroups deny，但没有清空继承的 supplementary groups。
我让调用进程带有 supplementary GID 1，再运行 sandbox：
内层 UID：1000
内层 GID：1000
supplementary groups：[1000]
该进程能够读取 root:gid1、权限 0640 的测试文件。
这说明不仅 UID 映射存在问题，GID 映射也可能继承额外的宿主访问权限。
R8 的 p1_r7_01_fix.md §12 和 release_decision.md 声称命令在工作树外只能读取 world-readable 文件。我的实测反驳了这个声明。
修复要求：
1. 不得直接使用 调用 UID + 1 作为沙箱身份。
2. 使用专门保留、不会与宿主真实账户冲突的 UID/GID，优先考虑配置好的 subordinate UID/GID 范围。
3. 在降权前妥善清除 supplementary groups。
4. 如果无法建立安全、独立的身份映射，必须 fail closed。
5. 新增 UID/GID 私有文件访问回归，至少覆盖 0600、0640 和继承 supplementary groups 的情况。
证据：P1-R7-01 R8 修复报告 · 实际 R8 verifiers.py · 实际 R8 test_recovery.py

## 二、两项文档清理是否接受？
ACCEPTED
两项均已完成，接受。
### (a) 检查 18 detail
改后明确区分：
• sweep 本身的覆盖边界；
• PID namespace 在 PID 1 退出时对所有剩余后代进程的清理。
实际检查 report_validation.json：
negative_examples_and_w11_status PASS
新 detail 已明确包含：
sweep-scope boundary only
the PID namespace kills them when the run's PID 1 exits
### (b) test_recovery.py:221
实际检查了更新后的源码。
旧的：
whole-tree termination
已经替换为 PID-namespace termination 表述。
协调员声明的两文件 grep 清零也与我读取的文件一致：verifiers.py 0；test_recovery.py 0（whole-tree / whole tree / 完整终止）。
验证器仍然是 20 项，没有因为清理而减少检查覆盖。
20/20 PASS
证据：doc_cleanup_r8.md · R8 report_validation.json

## 三、R8 wheel 是否可作发行候选？
PROVISIONAL RC ACCEPTED
接受为 provisional release candidate，仅用于后续返工和验收，不代表安全发行批准。
### 1. Wheel 身份核验
我实际下载了 R8 wheel，计算 SHA-256，并检查 ZIP 条目。
R8 唯一候选 wheel：133,312 B；41 个 ZIP 条目，41 个唯一条目；SHA-256 6e865d4de275e6dc33e122cb5f82b2ebe275a81482bcda099a191c5439039b97
打包文件与磁盘核验：verifiers.py SHA MATCH；report.py SHA MATCH；report.html SHA MATCH；adapters 5/5 MATCH
我还实际下载了 R7 wheel，与 R8 解包内容比较：
• 适配器五个文件逐字节一致。
• 全 wheel 的实际差异是 verifiers.py 与 RECORD 两项。
• 这与 R8 验收报告的比较结果一致。
因此 P1-R5-02 的 adapter-only live-probe exemption 链仍然成立。
### 2. 独立安装与运行
我在 Python 3.13.5 的干净虚拟环境中安装了实际 R8 wheel，执行：relaypatch --help；relaypatch demo；relaypatch demo-full；relaypatch verify — 全部成功。
提交方验收记录：离线验收 12/12；核心负例 10/10；Secrets 真命中 0；验证器 20/20；全量测试 298，OK（skipped=1）；live probe EXEMPTED，NOT RUN
第 13 步没有执行，不是 PASS。
正式 live3 仍然是 INCONCLUSIVE，不受这轮工程修复影响。
证据：R8 release acceptance · R8 wheel · R8 drive SHA check

## 四、最终接受表
R7 原始 root-mapped 直接 fork-bomb 复现 — CLOSED（窄义）
P1-R7-01 整体安全要求 — NOT CLOSED
新 P1-R8-01：setuid 特权重新获取 — OPEN
新 P1-R8-02：UID/GID 身份冲突 — OPEN
两项文档清理 — ACCEPTED
R8 wheel 身份 — VERIFIED
R8 离线验收 — ACCEPTED
R8 provisional RC — ACCEPTED
W11 整体执行安全性质 — NOT CLOSED
live3 正式实验 — INCONCLUSIVE
GitHub 公开发行 — NOT APPROVED

## 五、R9 返工的优先顺序
我建议下一轮首先解决两个安全问题，而不是继续扩充测试数量：
1. 先修复权限边界：禁止 setuid 提权，增加 no_new_privs 或可靠的 nosuid 机制，并测试原始 spawn 接口绕过。
2. 再修复身份映射：采用真正独立的沙箱 UID/GID，清除 supplementary groups，验证对其他宿主账户私有文件的读写均被拒绝。
3. 重新验证进程数量限制：在真实 root mapping、pids.max=max 下，直接 fork 和通过原始 spawn / setuid 路径 fork 均必须被阻止。
4. 重新运行完整验收：保留 PID namespace 的正常结束与超时回归，验证器、Secrets 扫描、安装矩阵和完整测试套件全部重新通过。
最终判断：R8 有重要工程进展，但还没有建立可信的降权边界。
尤其不能把 os.getuid()+1 当作一个天然隔离的账户，也不能把 Python wrapper 当作不可绕过的内核安全机制。
R8 wheel 可以保留为返工基线，但不得上传 GitHub 公开库。
FINAL_VERDICT: FAIL

---

## 主聊备注（不属于 GPT 裁决原文）

- R8 裁决原文存档于此文件，SHA 待核对；Drive 上传与 progress.json / NEXT_ACTION.md 更新由 R9 返工协调员一并处理。
- 浏览器任务附带说明：link 3（doc_cleanup_r8.md）§0 在其成文时写 item (b) 为"未完成——Worker A 的改动尚未落地"，而发送消息与 link 23（NEXT_ACTION.md）称协调员后续 grep 复查为 0 命中。GPT 直接读了更新后的源码文件，确认 (b) 已完成（两文件 0 命中），按当前文件接受了清理。R9 返工时应把 doc_cleanup_r8.md §0 的过期表述修正，避免记录自相矛盾。
- 新对话轮次：R6=1，R7=2，R8=3；剩余 R9、R10 两轮。
- R8 wheel（133,312 B，SHA 6e865d4d…）为 provisional RC、返工基线，不得上传 GitHub 公开库。
