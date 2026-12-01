# GPT R9 终审裁决原文（主聊存档）

- 发送：2026-11-29 14:50 GMT（新对话第 4 轮，共 5 轮；R10 为最后一轮）
- 取回：2026-11-29 ~15:16 GMT（浏览器任务 a548a134，云端 Env 1；GPT 工作 17 分 46 秒）
- 发送核对：模型菜单初始为 "Latest"，任务已切换为 GPT-6.2，显示 "6.2 Extra High"，滑块 "Extra High, 4 of 4"；r9_send_draft.md 已附上；24 个 Drive 链接逐一打开核对无误；消息一次粘贴、无分段。
- 主聊注：R9 wheel 的对话下载副本 SHA256 已核对为 d33cf1b0…（139,415 B），与送审一致。

---

RelayPatch R9 独立终审

我已实际从 Google Drive 下载 R9 wheel，并对候选包进行独立身份核验。

R9 wheel 身份
SHA256 MATCH
139,415 B
d33cf1b0834678b08f066360bd599d8d4ca14dfa97ce30c8ff94866ead25dee8
• ZIP 条目：41
• 唯一条目：41
• verifiers.py：与磁盘 SHA256 一致
• report.py：与声明一致
• report.html：与声明一致
• adapters：5 个文件均已打包

因此，R9 候选包身份没有发现问题。但包身份正确、离线验收通过，与安全合同已经关闭是两回事。

一、P1-R8-01：setuid 特权重新获取
CLOSED
这一项我接受 R9 修复，而且进行了独立的生产路径验证。

独立验证结果
R9 的正确执行顺序是：
1. setgid() / setuid() 降权。
2. 设置 PR_SET_NO_NEW_PRIVS = 1。
3. 通过 PR_GET_NO_NEW_PRIVS 读回确认。
4. 设置 RLIMIT_NPROC。
5. execve() 启动不可信命令。
Linux 内核保证，设置该标志后，后续 execve 不会通过 setuid/setgid 位或文件 capabilities 获得新特权；该标志不能撤销，并由 fork、clone、execve 继承。

我另外在一个初始 NoNewPrivs=0 的真实 root 测试环境中，安装 R9 wheel，通过生产 _run_restricted 路径和原始 posix_spawn closure 执行 root-owned、mode 4755 的测试程序。实际结果：
BEFORE ruid=1000 euid=1000
NNP 1
SETUID0 rc=-1 errno=1 ruid=1000 euid=1000
RAW_EXIT 0

这次验证很重要：它没有依赖测试宿主预先设置的 NoNewPrivs。
此外，我重新运行了 R9 的相关回归测试：
• test_setuid_bypass_blocked_via_raw_spawn_and_fork_exec：PASS
• test_setuid_bypass_succeeds_when_no_new_privs_disabled：PASS（未跳过）
第二项变异测试证明关闭保护后，原始绕过路径能够重新暴露问题。
裁决：P1-R8-01 CLOSED。
这里的 CLOSED 针对 R8 所报告的 setuid/setgid/file-capability 执行提权问题，不代表 no_new_privs 能防御内核漏洞或所有非 exec 特权路径。

二、P1-R8-02：专用身份与 supplementary groups
NOT CLOSED
这是本轮决定性问题。
R9 确实修复了两个原始问题：
• UID 1（daemon）不再被选作沙箱身份。
• supplementary groups 已清空，并在 launcher 中再次检查。
这两部分我接受。
但是，R9 的身份选择没有实现真正的每次运行隔离。

1. 身份会被重复使用
我检查了实际 R9 wheel 中的：_uid_in_use()、_gid_in_use()、_select_one_id()、_select_sandbox_outer_ids()。
目前 UID 选择主要检查：
• NSS 用户数据库。
• /etc/passwd。
• /proc 中的活动进程。
GID 选择对应检查组数据库、/etc/group 和活动进程。
但没有检查：
• 可访问文件系统中已有文件的数字 UID/GID 所有权。
• POSIX ACL 中的数字 UID/GID 授权。
• 之前沙箱运行留下的文件。
• 是否已经有另一个尚未完成身份映射的并发运行预留了该 ID。
而且 _select_one_id() 按顺序返回第一个可用 ID，并没有原子身份租约或锁。
在我的环境中，实际安装的 R9 wheel 连续三次调用：
selection 1 (60000, 60000, reserved:60000)
selection 2 (60000, 60000, reserved:60000)
selection 3 (60000, 60000, reserved:60000)
这不是每次运行独立的身份。

2. 实际生产路径复现：跨运行读取私有文件
我进一步使用 R9 wheel 的真实 _run_restricted 路径，进行了两次连续运行。
Run A：第一个不可信命令
COMMAND_UID 1000
命令在 /tmp 创建私有文件：
内容：RUN_A_SECRET
权限：0600
宿主实际检查：
owner UID: 60000
owner GID: 60000
mode: 0600
Run A 正常结束
Run B：第二个不可信命令
R9 再次选择：
(60000, 60000)
第二个命令实际输出：
RUN_B_UID 1000
RUN_B_READ RUN_A_SECRET
跨运行私有数据读取成功
这是我实际运行 R9 wheel 的生产路径得到的结果，不是只根据源代码推测。

3. 为什么这是 P1
R9 自己更正后的文件访问边界是：
工作树外，除 mount-cover 目标外，仅 world-readable 文件可读。
但是上面的文件权限是 0600，根本不是 world-readable。
问题在于：
• Run A 以映射到宿主 UID 60000 的身份创建文件。
• Run A 结束后，文件仍归 UID 60000 所有。
• Run B 再次获得同一个 UID。
• Linux 文件权限检查依据映射后的 UID/GID 判断访问权限。
因此，第二个不可信命令可以读取第一个不可信命令留下的私有文件。
这也意味着，其他遗留的 UID 60000 文件、已删除账户留下的文件，以及相关 ACL 授权，都可能产生类似问题。

4. 需要的修复
我要求下一轮至少解决：
1. 建立真正的每次运行身份分配机制，不能反复使用同一个空闲数字 ID。
2. 身份分配必须具有原子预留或租约机制，不能只依赖检查时的瞬时状态。
3. 不能因为账户数据库没有该 UID，就假设文件系统中没有该 UID 所有的私人文件。
4. 对 /tmp 和其他工作树外路径建立跨运行隔离，不能允许后续运行读取此前运行留下的 0600 文件。
5. 新增确定性回归：
• Run A 创建 UID 私有文件。
• Run A 结束。
• Run B 必须无法读取。
• 两个并发运行不能共享同一个沙箱身份。
• 覆盖 UID、GID 和 ACL 情况。
裁决：P1-R8-02 OPEN，不能关闭。
证据：
• R9 P1-R8-02 修复报告
• R9 verifiers.py
• R9 test_recovery.py

三、新 wheel 是否可作发行候选？
PROVISIONAL RC ACCEPTED
我接受 R9 wheel 作为下一轮返工基线。

1. 身份与打包
R9 wheel
139,415 B
SHA-256：d33cf1b0834678b08f066360bd599d8d4ca14dfa97ce30c8ff94866ead25dee8
ZIP：41 条目，41 个唯一条目
文件 | 独立核验
verifiers.py | MATCH
report.py | MATCH
report.html | MATCH
adapters | 5/5 MATCH
R9 wheel 中的 verifiers.py 与 Drive 提交的源文件 SHA256 一致。
Drive 的全量核对报告记载 160/160 MATCH，我也直接下载了关键交付文件核对。

2. 离线验收
项目 | 提交方结果
离线验收 | 12/12
第 13 步 live probe | EXEMPTED，NOT RUN
核心负例 | 10/10
Secrets 真命中 | 0
报告验证器 | 20/20
全量测试 | 307，OK（skipped=2）
P1-R5-02 的 adapter-only exemption 链仍然成立。
正式 live3 仍为 INCONCLUSIVE，没有因为这轮工程工作发生变化。

3. 我发现的额外测试问题
我将实际 R9 wheel 安装到 Python 3.13.5 环境，并使用 Drive 中的完整 test_recovery.py 重新运行 ExecutionSafetyTests。
26 PASS / 1 SKIP / 1 FAIL
失败：test_no_safe_identity_refuses_run
原因：该测试把 UID 70000 当成不可映射身份。但我的真实 root 环境：
/proc/self/uid_map
0 0 4294967295
70000 实际可映射，所以 selector 正确地返回了它，而测试仍错误地要求抛出 RelayError。
这不是生产代码的直接安全漏洞，而是测试对 UID mapping 环境作了不成立的假设。
建议下一轮使用明确的不可映射测试 seam，而不是硬编码 70000。
另外，R9 的 NETNS_DENIED 回归只测试了单独的 CLONE_NEWNET。我在实际 R9 生产路径下还验证了：
os.unshare(os.CLONE_NEWUSER | os.CLONE_NEWNET)
组合 namespace 创建成功
因此，文档中"降权后无法创建嵌套网络命名空间"的说法并不完全准确。这里没有证明网络逃逸：PID namespace 仍负责清理后代进程，网络仍受外层隔离。建议补充组合标志的回归，验证真实嵌套 namespace 后代仍会被清理。
这两项属于额外的测试与文档修正问题，不是本轮 FAIL 的决定性原因。

四、最终接受表
审查项目 | R9 裁决
P1-R8-01：setuid 特权重新获取 | CLOSED
P1-R8-02：降权身份冲突及文件访问隔离 | OPEN
supplementary groups 清空 | ACCEPTED
原始 UID 1 daemon 冲突 | CLOSED
新发现：跨运行 UID 重用及私有文件泄漏 | OPEN
R9 wheel 身份 | VERIFIED
R9 离线验收 | ACCEPTED（存在额外测试可移植性问题）
R9 provisional release candidate | ACCEPTED
W11 整体执行安全性质 | NOT CLOSED
live3 正式实验 | INCONCLUSIVE
GitHub 公开发行 | NOT APPROVED

五、最终决定
R9 在 setuid 提权防护方面取得了实质性进展。我接受 P1-R8-01 的关闭，也接受 R9 wheel 作为下一轮返工基线。
但是，P1-R8-02 的身份隔离问题仍然存在，而且这次不是推测：我在实际安装的 R9 wheel 上，通过生产 _run_restricted 路径，复现了两个连续运行之间读取 0600 私有文件的情况。
这直接违反了项目声明的文件访问边界。
因此不能给 PASS。
R9 不得上传 GitHub 公开库。下一轮应优先解决每次运行身份的唯一性、原子预留和跨运行文件隔离，而不是仅继续增加账户数据库检查。
FINAL_VERDICT: FAIL
