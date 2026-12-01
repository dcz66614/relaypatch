# RelayPatch R6 — GPT 最终独立终审裁决原文存档

- 送审：2026-11-29 09:39 GMT，新对话 https://chatgpt.com/c/6b0bf2c2-0e60-83eb-a937-63bb3541400c（标题 "R6裁决与发行评估"），第 1 轮（旧对话 5/5 已用完）
- 模型：GPT-6.2，思考档位视觉确认 "6.2 Extra High"（菜单 "Extra High, 4 of 4"）；附件 review_package.md（66,935 B，显示为 review_package(5).md）；消息一次粘贴，28 条 Drive 链接发送前逐个点开核对全部可加载、无 404
- GPT 工作 12 分 6 秒，回复标记 "Response complete"，09:54 GMT 取回
- 结论：FINAL_VERDICT: FAIL；PUBLIC_RELEASE: NOT_APPROVED；P0_CONFIRMED: 0；新对话还剩 4 轮
- 以下为浏览器任务取回的裁决全文（逐字，未改动）：

---

已完成 R6 wheel 的实际下载与身份核验，而非仅依据提交报告中的数字：

SHA-256：f6cb106ad092c75fb5f46455d73e5ff06e30353fd625fa2871c89a190fb376aa

文件大小：125,927 bytes

ZIP 内文件：41 个，无重复条目。

wheel 内 verifiers.py、report.py、report.html 的 SHA-256 均与 R6 提交的文件摘要一致。

发行候选身份核实通过

这只确认交付物身份，不等于安全验收或公开发行批准。

一、四项送审问题裁决

1. P1-R5-01：degraded tier 无文件隔离

CLOSED

我的结论：接受关闭，但仅限这个具体阻断。

R6 的修复方向正确，而且是 fail-closed，而不是假装 degraded tier 已经具备文件隔离。

实际检查了 wheel 内 verifiers.py：

filesystem.mode == "none" 时直接抛出 RelayError: isolation_violation。

拒绝发生在创建 run directory、launcher 之前。

不可信补丁不会被执行。

full-tier 遮盖目标从 5 个扩展到 20 个。

六个新测试的证据也比较扎实：

3 个 degraded 拒绝测试：HOME canary、假凭据、/etc/shadow。

1 个跨子 netns 逃逸测试。

1 个 full-tier 文件遮盖测试。

1 个 /tmp 可见性测试。

变异验证中，关闭 degraded 拒绝后 3 个测试失败；关闭文件遮盖后 2 个测试失败。这证明相关测试确实能检测对应机制被移除。

有两个限定：

三个 degraded 测试通过强制模拟缓存状态测试拒绝分支，不是重新在非 root 宿主上完成一次完整探针。结合 R5 已有的真实非 root 探针，我认为证据足够。

20 个目标是具名路径遮盖，不是完整文件系统隔离。/tmp 仍然可读，/etc/crontab 因宿主不存在而没有实际行使。

证据：R6 W11 修复报告 · 实际 verifiers.py · 实际测试文件

2. P2-R5-01：report reason 费用组成错误

CLOSED

我的结论：接受。

这次修复正确，没有篡改冻结实验记录。

实际核对了报告内容和 wheel：

0.0196632
+
0.0029822
=
0.0226454
0.0196632+0.0029822=0.0226454

费用分类现在正确区分：

249 笔重跑首轮：$0.0196632。

51 笔孤儿单次结算：$0.0029822。

report.json 与 HTML 顶部摘要均已修正。

新增的检查 19 不只是检查数字，还检查：

错误旧短语在报告中不存在。

HTML 中存在两个正确分量。

Decimal 加法正确。

冻结的 live3_run.json 仍保留原始历史 reason。

验证器 19/19 通过。

三处 dated 更正也已核对：

live3.md

cost_interval.md

review_package.md

证据：P2 修复报告 · report_validation.json

3. P1-R5-02：新 wheel live probe 免除

ACCEPTED

我的结论：免除证据充分，接受，但范围仅限适配器模块。

这里我做了额外的独立核验。

不仅阅读了 R6 的免除报告，还从 Drive 的 relaypatch-r1-source.zip 中实际提取了 W14 wheel，与本轮 R6 wheel 逐文件比较。

W14 wheel

103,662 B，SHA a0c54013…

R6 wheel

125,927 B，SHA f6cb106a…

适配器文件 5/5 完全一致

五个文件全部逐字节一致：

adapters/__init__.py

adapters/base.py

adapters/capabilities.py

adapters/openai_compatible.py

adapters/probe.py

我也实际读取了 W14 的 live_probe_evidence.json 和 install_matrix.json：

OpenAI：gpt-6-luna，真实 request ID、usage、latency。

DeepSeek：deepseek-flash，真实 request ID、usage、latency。

两腿 verifier 与 ticket 均通过。

两腿认证错误探针均按预期返回 authentication_error。

总费用 $0.0001198，为 list-price 估计，invoice unknown。

W14 安装矩阵记录实际安装 wheel 后运行第 13 步，live.ran=true、退出码 0。

因此，R5 要求的两个条件——适配器字节一致和此前真实探针的关联证据——均已满足。

重要边界： W14 与 R6 wheel 仍有四处差异：report.html、report.py、verifiers.py 和 RECORD。特别是 verifiers.py 并非逐字节一致。因此，不能说整个 R6 wheel 已经做过 fresh live probe。这里只能免除适配器路径的重复 live probe。

这与 R5 裁决提出的免除条件一致。

证据：R6 免除报告 · 原始 R1 源码归档

4. R6 wheel 是否可作发行候选

PROVISIONAL RC

我的结论：可以作为新的 provisional release candidate，但不能据此批准公开发行。

R6 验收记录：

验收项目 / 结果：干净环境离线验收 12/12；第 13 步 live probe EXEMPTED，NOT RUN；核心负例 10/10；报告验证器 19/19；全量测试 284，OK（skipped=1）；Secrets 真命中 0；wheel 条目 41。

install_matrix.json 明确记录 live.ran=false、exempted=true，没有把免除伪装成 PASS。

我另外在独立干净虚拟环境中安装了实际下载的 R6 wheel，并运行 --help、demo、demo-full，均成功。该额外 smoke test 使用的是 Python 3.13，不替代提交报告中 Python 3.12.3 的验收。

当前仍未测试 Python 3.11 和 Windows。

证据：R6 验收报告 · 安装矩阵 · manifest

二、R6 仍然存在一个决定性安全问题

新确认的发行阻断 建议编号：P1-R6-01 — 子 netns 进程逃逸后仍然存活。

这是本轮最重要的发现，也是我不能给出 PASS 的原因。

R6 新增的 test_sub_netns_escape_survives_sweep 并没有证明进程树终止机制完整，反而证明了一个真实的覆盖缺口。

测试具体做了：

不可信执行代码创建子进程。

子进程调用 os.unshare(CLONE_NEWNET)，进入新的 network namespace。

子进程调用 os.setsid()，脱离原 process group。

它再创建一个睡眠 30 秒的孙进程。

原始 run 正常完成。

实际结果：

exit_code == 0。

stragglers_killed == 0。

原始验证任务结束后，孙进程仍然存活。

测试随后手动清理这个进程。

问题在于：当前 _sweep_netns() 只扫描本次 run 自己的 network namespace。子进程进入新 netns 后，便同时脱离了原 process group 和本次 netns sweep 的覆盖范围。

这不是理论推测，是 R6 新测试实际复现的结果。

R6 测试原文

为什么我认为这仍然重要？

R5 的 W11 证据曾将 setsid 逃逸进程与 detached daemon 的清理作为进程树终止能力的一部分。R6 证明这项保证存在明确边界。

需要准确区分：

这次测试没有证明子进程恢复了外部网络连接。

子进程仍继承原有的 mount/user namespace，文件遮盖和网络隔离仍然存在。

但它确实能够在 RelayPatch 认为 run 已经结束后继续执行。

这会造成进程残留和资源消耗，而且 /tmp 外部工作树的文件仍然可以被读取。

R6 自己也指出，真正关闭这个问题需要 PID namespace 或 cgroup 级别的机制，而不是简单调整现有 sweep。

我的要求：

在公开发行前，应当做到以下二者之一：

实际建立能够覆盖全部后代进程的 PID namespace 或 cgroup 终止机制，并增加 nested-netns + setsid 的回归测试，证明 run 正常结束和超时后均无残留。

如果决定不提供这一保证，则必须正式修改安全合同、用户可见限制、代码说明和验收结论，明确撤回进程树完整终止的承诺，并重新接受相应安全边界。

目前两者都没有完成。

三、另一个需要同步的文档问题

建议编号：P2-R6-02 — W11 状态声明与新证据不一致。

我检查了 R6 没有更新的 release_decision.md。

其中仍然保留 R5 的表述：

W11 三项安全能力均已实现。

进程树整体终止。

W11 安全合同三项已经关闭，不再构成发行阻断。

与此同时：

R6 的新测试证明子 netns 进程仍能存活。

wheel 内 verifiers.py 的说明仍然使用 whole-tree termination 的表述。

validate_report.py 的检查 18 仍然通过检查 release_decision.md 中的固定文字来判断 W11 状态，没有检查 R6 暴露的子 netns 限制。

因此，19/19 验证通过不能被解释为 W11 的全部安全性质均已得到验证。

这不是 P2-R5-01 的费用修复问题，而是新发现的安全状态同步问题。

此外，/tmp 外部工作树可读、/etc/crontab 未行使、degraded 宿主拒绝全部验证等限制，仍须在发行说明中明确保留。

四、最终发行判断

项目 / 我的最终判断：P1-R5-01 degraded 执行缺陷 CLOSED（窄义）；P2-R5-01 报告费用组成 CLOSED；P1-R5-02 live probe 免除 ACCEPTED（适配器范围）；R6 wheel 身份 VERIFIED；R6 离线验收 ACCEPTED；R6 provisional candidate ACCEPTED；W11 全部执行安全性质 NOT CLOSED；P1-R6-01 子 netns 进程残留 OPEN；P2-R6-02 安全状态文档同步 OPEN；live3 正式实验 INCONCLUSIVE；公开发行 NOT APPROVED。

另外，原有研究限制没有因为 R6 工程返工而消失：

live3 仍为 INCONCLUSIVE。

410 次运行费用 unknown，真实总费用和 invoice unknown。

W09 仍走 Path B，不得宣称 Anthropic/Gemini 路径已完成。

不得宣传省钱，也不得把探索性结果写成正式实验优势。

这些不是本轮新增的发行阻断；真正决定本轮 FAIL 的是 W11 仍存在的进程生命周期隔离缺口。

最终裁决

R6 是一次有实质进展的返工。三个 R5 阻断都得到了有效处理：两个修复关闭，一个免除成立。新 wheel 的身份、打包和离线验收也有可靠证据。

但安全执行环境仍有一个已经被测试证实的进程逃逸边界，而且现有安全说明和验证器没有同步反映这一事实。

我不会因为它被诚实写进 limitations，就把实际存在的安全缺口当作已经关闭。

不批准本轮 GitHub 公开发行。R6 wheel 保留为 provisional release candidate。

FINAL_VERDICT: FAIL

HEADLINE: FINAL_VERDICT: FAIL. All three R5 blockers were closed/accepted (P1-R5-01 CLOSED narrowly, P2-R5-01 CLOSED, P1-R5-02 exemption ACCEPTED for the adapter module only), and the R6 wheel was accepted as a provisional release candidate — but two new blockers were raised: P1-R6-01 (sub-netns process escape survives the sweep) and P2-R6-02 (W11 status documentation out of sync), so public GitHub release is NOT APPROVED. live3 remains INCONCLUSIVE.
