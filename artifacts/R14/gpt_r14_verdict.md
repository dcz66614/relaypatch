# RelayPatch R14 — GPT 终审裁决原文

- 对话：https://chatgpt.com/g/g-p-6ade5013e8ec8191b55dca46c27772e1-agent-project-automatic/c/6b0c8314-98dc-83ed-846e-89dd9392708e
- 轮次：同一新对话第 4/5 轮（R11 用第 1 轮，R12 用第 2 轮，R13 用第 3 轮）
- 发送：2026-11-30 18:41 GMT（云端浏览器，factory-reviews profile，GPT-6.2，档位 "6 Extra High"）
- 回复完成：2026-11-30 ~19:01 GMT；GPT 工作 12 分 53 秒
- 裁决：FINAL_VERDICT: FAIL（P1-R8-02 仍 OPEN；R14 wheel 仅为 provisional RC；GitHub 公开上传 NOT APPROVED）
- 取回方式：主聊浏览器提取版有两处截断（一段代码块尾、一处句尾）；完整全文由本侧对话于 2026-11-30 19:03–19:04 GMT 从 factory-reviews profile 的终审对话（tab t1）取回，逐字存档

---

# RelayPatch R14 独立终审

我已实际下载并检查 R14 wheel，而不是只采用 Worker A、D 的报告。

发行文件身份核实通过

R14 wheel：170,146 B；SHA-256：6aa1d0128cb99dca179f350385bf1c6f7accbc1eac85212047ea9d093e0ebb72；ZIP 条目：41；RECORD：40 项哈希全部匹配，RECORD 自身按规范不带哈希；wheel 内 verifiers.py 与 Drive 下载源码逐字节一致；源码 SHA-256：e5bb00f4bcd34f70a055a8bd06302a44037067953cde6c0ae17ad45b0c0ed618。

我还将这个 wheel 安装进独立干净虚拟环境，实际运行了全部 13 个 test_r14_* 测试：13/13 PASS。

但我发现了一个新的、尚未关闭的 fail-open。它不在 R14 的 13 项回归覆盖中，而且可以通过真实生产函数复现。

## 新发现：sandbox_pid 无法判定存活时仍可能回收租约

问题位置：verifiers.py 的 _lease_is_stale()，caller-dead、无 namespace 的旧格式租约分支。

当前实现：

```
if isinstance(sandbox_pid, int):
    if _pid_alive_strict(sandbox_pid):
        return False
if now <= data["expires"]:
    return False
return _lease_identity_holder_dead(path)
```

这里没有区分：

- False：已经证明进程死亡；
- None：无法判断进程是否存活。

如果 /proc/PID/stat 读取失败，_pid_alive_strict() 返回 None，代码却继续走过期检查和 holder 扫描。

我在实际安装的 R14 wheel 中做了故障注入：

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

独立复现成功

实际输出：

```
caller_pid_dead= True
sandbox_pid_still_running= True
sandbox_pid_liveness= None
tree_alive= None
strict_scan_sees_candidate_uid= False
lease_stale= True
second_acquire= (60000, 'forced-test-candidate')
victim_lease_run_id_after= second-run
IDENTITY_REUSED_WHILE_SANDBOX_PID_LIVENESS_UNKNOWN= True
```

这与 R14-06 所要求的“无法确认时不得回收”直接冲突。holder 扫描只能看到已经使用该身份的进程，不能证明一个仍在启动、尚未降权到该身份的 bootstrap 已经死亡。

## 一、两个送审问题的正式回答

问题 1：P1-R8-02 是否关闭？

NO — 仍然 OPEN

R14 的修复大部分成立，但新发现的分支仍然能够让身份被重新分配。

具体区别：

| 修复 | 本轮裁定 |
| --- | --- |
| R14-01：sandbox_pid 即视为已绑定 | ACCEPTED |
| R14-02：caller-alive 旧格式租约保护 | ACCEPTED |
| R14-03：分配入口 strict 扫描 | ACCEPTED |
| R14-04：单 PID status 读取错误拒绝分配 | ACCEPTED |
| R14-05：整个 /proc 不可列出时拒绝分配 | ACCEPTED |
| R14-06：全部 stale 回收路径严格 holder 检查 | NOT ACCEPTED — 有遗漏分支 |
| R14-07：13 项新回归 | ACCEPTED，但覆盖不完整 |
| R14-08：文档与归档同步 | ACCEPTED |

问题具体在什么地方？

_pid_alive_strict() 明确规定：无法读取 /proc/PID/stat 时返回 None，不能当作死亡。

但 _lease_is_stale() 的 caller-dead 分支没有执行这个三态判断。

问题代码：verifiers.py 第 3587–3593 行

```
sandbox_pid = data.get("sandbox_pid")
if isinstance(sandbox_pid, int):
    if _pid_alive_strict(sandbox_pid):
        return False
if now <= data["expires"]:
    return False
return _lease_identity_holder_dead(path)
```

正确的安全条件应该是：只有明确证明 bootstrap PID 已死亡，才允许继续判断是否回收。None 必须保持 LIVE。

### R15 必须完成的修复任务

建议 Muse 直接建立：

TASK_ID：R15-01 — Sandbox PID Unknown-State Fail-Closed

- 输入：R14 最终源码、wheel、上述独立复现条件。
- 修改文件：verifiers.py、test_recovery.py。
- 禁止修改：已通过的 IPC、R13 namespace 扫描、R14 分配扫描和其他已通过模块。
- 修复目标：caller 已死亡、旧格式租约已过期时，sandbox_pid 的 liveness 为 None 也必须保持 LIVE。
- 新增测试：
  1. sandbox_pid 存活，/proc/PID/stat 注入 EACCES。
  2. 同样注入 EPERM。
  3. 同样注入 EIO。
  4. caller 已死亡、没有 UID holder、租约已过期，真实 _acquire_one_id() 不得回收。
  5. sandbox_pid 明确死亡、没有 holder、租约过期时，必须保留正常回收能力。
- 所有测试走真实 _acquire_one_id()，不得只测试内部判断函数。
- 修前必须失败，修后必须通过；至少一组独立变异测试证明修复有效。
- 输出：源码、测试、修前/修后笔录、独立审查记录、新 wheel、manifest、验收报告。

完成定义：上述缺陷在最终 wheel 中不能再复现，R14 原有 13 项测试全部保留通过，全量套件及发行验收重新通过。

## 二、问题 2：R14 wheel 是否接受为发行候选？

YES — provisional RC

这一项我接受。

独立核验结果：

| 项目 | 结果 |
| --- | --- |
| Wheel SHA256 | 6aa1d012…，匹配 |
| 文件大小 | 170,146 B |
| ZIP 条目 | 41 |
| RECORD | 40/40 哈希通过 |
| 打包源码与 Drive 源码 | 逐字节一致 |
| 12 项离线发行验收 | PASS |
| 核心负例 | 10/10 |
| 验证器 | 20/20 |
| Adapter 免除链 | 5/5 一致 |
| Secrets 重扫 | 0 真命中 |

另外，我实际计算了 R14 wheel 内五个 adapter 文件的 SHA256，均与 W14 已通过真实双供应商 live probe 的版本一致。

第 13 步的状态必须准确写成：

EXEMPTED — NOT RUN

不能写成 PASS，更不能写成 13/13。

Worker D 的独立全量验收记录：

- 全量测试：385 tests，OK，skipped=2。
- ExecutionSafetyTests：106 tests，OK，skipped=1。
- 离线发行验收：12/12。

我在自己的干净虚拟环境中独立运行了 R14 新增的 13 项测试，全部通过。另尝试运行更新后的 R12 sandbox 端到端测试，但当前审查容器未能启动 sandbox 进程，因此不将该次尝试记为通过；全量测试结果仍以 Worker D 的实际 VM 笔录为依据。

## Drive 归档核对

最终归档一致

我实际读取了 R14 的 drive_sha_check.md 和 r14_final_compare.json。

最终记录：

- Drive 文件：252 个。
- MATCH：251。
- 自引用行：1。
- MISMATCH：0。
- 缺失：0。

R14 manifest SHA256：217c2e11f537a56e2129104641922fb4023c80abd77d893958117cb825cc63b6

其中 review_package.md 的最终冻结 SHA 已更新为 2c884a5c…，不再使用旧的 pending 值。

文档同步、源码同步及历史文件版本区分基本完成。Drive SHA 报告保留了早期 v1/v2 的历史差异行，但 v3 补记与最终机器核对表已经明确将其纠正，不构成当前文件不一致。

## 三、最终独立终审裁决

FINAL_VERDICT: FAIL

PROJECT_ID: RelayPatch

RELEASE_SHA256_OR_COMMIT: 6aa1d0128cb99dca179f350385bf1c6f7accbc1eac85212047ea9d093e0ebb72

COVERAGE：

- R14 核心修复报告、前后笔录、发行验收、wheel、manifest、package-check、R13 裁决、release_decision、review_package、Drive SHA 核对表及最终比较表已实际读取。
- R14 wheel 已实际下载、安装、解包、核对 RECORD。
- R14 新增 13 项测试已在最终 wheel 上独立运行。
- 独立复现新的 sandbox_pid liveness fail-open，实际调用 _acquire_one_id()。
- 未逐一重新打开全部 30 条历史及复用链接；不能将其描述为 30/30 本轮重新打开。

BLOCKERS：

1. P1-R8-02 OPEN：caller 已死亡、sandbox_pid liveness 为 UNKNOWN、租约过期且当前尚无 UID holder 时，仍可能错误回收身份。
2. 已在最终 R14 wheel 中独立复现，真实 _acquire_one_id() 将 UID 60000 分配给第二个 run，覆盖原 lease。
3. R14-06 未覆盖 sandbox_pid liveness 返回 None 的 caller-dead 分支，因此不能宣布所有 stale 回收路径均已 fail-closed。
4. W11 整体仍 NOT CLOSED；本轮不批准将其标记为全部执行安全性质通过。

NON_BLOCKING：

- live3 正式结论仍为 INCONCLUSIVE。
- Python 3.11 和 Windows 未测试。
- 当前 VM 没有 per-run cgroup pids.max。
- 已记录的启动窗口孤儿及 OOM/负载相关限制仍需保留，不得宣称全部消除。
- live probe 继续使用有效的 P1-R5-02 免除，不要求本轮重新消耗 API 预算。

ACCEPTANCE_EVIDENCE：

- R14 wheel 身份及 RECORD 独立核验通过。
- R14 新增测试独立运行 13/13。
- Worker D 全量测试 385 OK（skipped=2）。
- Worker D standalone 106 OK（skipped=1）。
- 离线发行验收 12/12。
- Adapter 免除链 5/5。
- Drive 最终核对 251 MATCH、0 MISMATCH、1 自引用行。
- 新发现的 P1 已由最终 wheel 的真实生产函数复现。

REQUIRED_NEXT_ACTIONS：

1. Muse 派发 R15-01，修复 sandbox_pid liveness UNKNOWN 被当成死亡的问题。
2. 增加 caller-dead、过期、无 holder、sandbox_pid stat 不可读的端到端回归。
3. 保留 R14 已通过的所有测试。
4. 重新构建 wheel，独立核验源码、RECORD、SHA256、manifest。
5. 完成独立测试及 12 项离线发行验收。
6. 在本对话第五轮提交 R15，继续由我独立终审。

最终结论：

- R14-01 至 R14-05：接受。
- R14-06：不接受，发现新的 fail-open。
- R14 wheel：接受为 provisional RC。
- GitHub 公开发行：NOT APPROVED
- P1-R8-02：OPEN。

这是同一终审对话第 4/5 轮。R15 应在本对话第五轮继续，不另开对话。

只有明确出现 FINAL_VERDICT: PASS，才允许上传 GitHub 公开库。
