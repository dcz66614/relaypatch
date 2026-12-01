# RelayPatch R15 — GPT 终审裁决原文

- 对话：https://chatgpt.com/g/g-p-6ade5013e8ec8191b55dca46c27772e1-agent-project-automatic/c/6b0c8314-98dc-83ed-846e-89dd9392708e
- 轮次：同一新对话第 5/5 轮（R11 用第 1 轮，R12 用第 2 轮，R13 用第 3 轮，R14 用第 4 轮；本对话最后一轮）
- 发送：2026-11-30 20:05 GMT（云端浏览器，factory-reviews profile，GPT-6.2，档位菜单确认 "6.2 极高"）
- 回复完成：2026-11-30 ~20:20 GMT；GPT 工作 14 分 45 秒
- 裁决：FINAL_VERDICT: PASS（P1-R8-02 CLOSED；W11 整体执行安全合同 CLOSED，限定的受限执行环境范围；R15 wheel 正式接受为发行候选；GitHub 公开上传已获准）
- 取回方式：主聊浏览器提取版可能有截断；完整全文由本侧对话于 2026-11-30 20:24–20:25 GMT 从 factory-reviews profile 的终审对话（tab t1）取回，逐字存档

---

# RelayPatch R15 独立终审

本轮已实际读取 R15 的修复报告、修前/修后笔录、发行验收、manifest、安装矩阵、Drive SHA 核对表及历史 R14 裁决，并下载了 R15 wheel 和最终源码。

## 一、R15-01 修复审查

代码逻辑接受

R15 的核心修改正确：

```
sandbox_alive = _pid_alive_strict(sandbox_pid)
if sandbox_alive is not False:
    return False
```

三态处理符合 fail-closed 要求：

| _pid_alive_strict() | 租约处理 |
| --- | --- |
| True：确认存活 | LIVE |
| False：确认死亡 | 继续过期及 holder 检查 |
| None：无法判断 | LIVE |

我还核对了实际源码中的 _pid_alive_strict()：

- FileNotFoundError → False
- 其他 OSError → None
- /proc/PID/stat 内容解析失败 → None
- Zombie → False

R15 修改没有改变上述底层语义，也没有扩大修改范围。

## 二、发行文件身份核验

身份核验通过

我实际下载并解包了 R15 wheel。

R15 唯一候选 wheel：170,474 B；SHA-256：e0fe7905d60b2512320e820d0b08a44949f1bde90ef264f460e110c436eb8194；ZIP 条目：41；RECORD 哈希：40/40 正确；RECORD 自身：按规范不包含哈希；打包 verifiers.py：与 Drive 源码逐字节一致；源码 SHA-256：d83a566b96ed9ee162f9f53cf348a7dac75f28cf00acef5c1c16b27871aef08f。

R15 wheel 的身份、大小及源码对应关系均已得到独立确认。

## 三、独立回归测试结果

R15 修复通过

我在独立干净虚拟环境中安装 R15 wheel，并运行实际测试源码：

| 测试 | 独立结果 |
| --- | --- |
| R15 新增测试 | 5/5 PASS |
| R14 原有新增测试 | 13/13 PASS |
| R15 EACCES / EPERM / EIO | 全部 PASS |
| R15 原 GPT 复现端到端测试 | PASS |
| 明确死亡时保留正常回收能力 | PASS |

特别重要的是第 5 项：明确证明 sandbox_pid 死亡时，旧租约仍然可以正常回收，没有为了修复 UNKNOWN 而永久禁止所有回收。

修前/修后证据也成立：

- 修前：4 FAIL / 1 PASS。
- 修后：5 PASS。
- 变异 M1：恢复 R14 旧逻辑后，4 项再次失败。

这说明测试确实识别了本次修复，而不是只验证了测试脚手架。

Worker D 在 Muse 虚拟机独立运行的结果：

| 项目 | 结果 |
| --- | --- |
| 全量测试 | 390 OK，skipped=2 |
| ExecutionSafetyTests | 111 OK，skipped=1 |
| 验证器 | 20/20 |
| 核心负例 | 10/10 |

Worker A 与 Worker D 的全量及 standalone 计数一致。

一个审查环境限制：我另外尝试运行 R13 的 namespace 专项测试，但当前审查容器不允许创建 PID namespace（unshare 返回 Operation not permitted），因此那 10 项不计作我的独立通过。它们的最终通过依据是 Worker D 在实际 VM 上的全量测试记录。

## 四、W11 整体安全合同裁定

W11 CLOSED

这是本轮除 P1-R8-02 外的重要裁定。

我检查了 R4、R7、R8、R9、R10、R11、R12、R13、R14 的历史裁决和对应修复证据。

此前 W11 未关闭的原因，是其执行安全合同不断发现新的具体缺陷：

| 安全性质 | 最终状态 |
| --- | --- |
| Linux network namespace 隔离 | CLOSED |
| 文件访问 mount cover | CLOSED（限定路径范围） |
| degraded 环境拒绝执行 | CLOSED |
| CPU、地址空间、进程数、文件描述符限制 | CLOSED（已声明的限制范围） |
| 子 netns + setsid 进程终止 | CLOSED（PID namespace 保证） |
| root/setuid 执行提权防护 | CLOSED |
| 专用 UID/GID 与跨运行隔离 | CLOSED |
| IPC namespace 与 POSIX/System V IPC 隔离 | CLOSED |
| 残留文件及 ACL 扫描 fail-closed | CLOSED |
| 租约生命周期与进程树绑定 | CLOSED |
| sandbox_pid UNKNOWN 状态 | CLOSED（R15） |

特别澄清一个容易混淆的地方：netns sweep 本身不能清理所有进入嵌套 netns 的后代，但这不是最终的进程终止保证。实际保证来自 PID namespace：launcher 作为 PID 1 退出时，内核终止该 namespace 内的全部后代。正常退出和超时两条路径均有回归测试。

因此，不能因为 sweep 单独存在覆盖边界，就继续把整个进程终止合同判为未关闭。

W11 CLOSED 的范围是项目定义的受限执行环境，不代表完整 OS sandbox。

以下限制继续有效，不得宣传为已解决：

- 没有 seccomp 和 cgroups。
- 文件系统采用具名路径遮盖，不是完整文件系统隔离。
- CPU、地址空间限制是 per-process；没有 cgroup 级聚合资源预算。
- /proc 未知状态可能无限期锁住身份。
- kill-asap 15 秒判断值及 OOM 机制仍有未验证边界。

这些属于已披露的产品边界，不构成本轮已经复现的 P1 缺陷。

## 五、发行候选验收

R15 wheel ACCEPTED

对第二个送审问题，答案是：可以作为正式发行候选。

发行验收：

| 检查 | 结果 |
| --- | --- |
| Wheel 身份 | PASS |
| RECORD | 40/40 |
| 干净环境安装 | PASS |
| 离线发行步骤 | 12/12 PASS |
| 第 13 步 live probe | EXEMPTED — NOT RUN |
| 负例 | 10/10 |
| Secrets 重扫 | 0 真命中 |
| Adapter 一致性 | 5/5 |
| 打包文件一致性 | PASS |

我还独立比较了 R14 和 R15 两个 wheel：差异完全符合预期。41 个 ZIP 条目中，只有：

1. relaypatch/verification/verifiers.py
2. relaypatch-0.0.1.dist-info/RECORD

两个文件不同，其余 39 个完全一致。

五个 adapter 文件在 R15 与 R14 之间全部逐字节一致，SHA256 也与 W14 probe-passed 版本一致。因此 P1-R5-02 的 live probe 豁免链仍然成立。

再次强调：R15 没有进行新的 live probe，不能把第 13 步写成 PASS，也不能宣称新 wheel 进行了真实模型 API 探测。

## 六、Drive 归档核查

归档一致性通过

我实际读取了 R15 最终 r15_final_compare.json，并核对相关文件：

| 项目 | 结果 |
| --- | --- |
| Drive 文件总数 | 265 |
| MATCH | 264 |
| 自引用行 | 1 |
| MISMATCH | 0 |
| 缺失文件 | 0 |
| 多余文件 | 0 |

R15 的以下关键文件均与最终核对表一致：

- verifiers.py
- test_recovery.py
- release_acceptance.md
- manifest.json
- install_matrix.json
- package-check.json
- review_package.md
- R15 wheel
- 两份测试笔录及 Worker D 测试记录

manifest 的 review_package.md 最终哈希也已更新，不再使用 pending 值。

我没有声称本轮重新逐个打开了全部 30 条链接；上述结论依据实际读取的关键文件、下载的二进制文件和最终 265 文件核对表。

## 七、非阻断事项与归档要求

没有发现新的 P1 或 P0。

仍须保留以下记录：

1. live3 正式实验仍为 INCONCLUSIVE，410 次未知费用运行未解决。
2. Python 3.11 和 Windows 未测试。
3. OOM 机制未证实，R12 flake 不能宣称彻底消失。
4. /proc/PID/stat 内容解析失败虽然会进入 UNKNOWN 保护路径，但没有单独的回归测试。
5. sandbox_pid 缺失或非整数的旧租约路径没有纳入本轮新增测试。

另有一项文档同步：release_decision.md 目前仍是 R14 版本（SHA256 0bcefb44…），其中 W11 和 P1-R8-02 的状态尚未反映本轮裁决。

我的决定是：应当补充 R15 dated supplement，但不要求重建 wheel。

Muse 应在归档前：

- 保留 R7 等历史裁决原文。
- 在 release_decision.md 增加 R15 终审结果。
- 将当前 W11 状态更新为 CLOSED，并保留受限执行环境的边界说明。
- 更新验证器中仍断言 W11 NOT CLOSED 的历史状态检查，保留历史记录但不再把旧状态当作当前状态。
- 重新运行验证器并归档结果。
- 更新 progress.json、manifest 对应冻结项及 Drive 核对记录。

这是非阻断的文档同步事项，不是新的产品安全缺陷。

## 最终独立终审裁决

PASS

FINAL_VERDICT: PASS

PROJECT_ID: RelayPatch

RELEASE_SHA256: e0fe7905d60b2512320e820d0b08a44949f1bde90ef264f460e110c436eb8194

COVERAGE：关键源码、测试、发行文件、历史裁决及归档证据已实际读取；wheel 已独立下载、安装和测试；Drive 265 项核对结果已检查。

BLOCKERS：NONE

NON_BLOCKING：

- live3 INCONCLUSIVE。
- Python 3.11 / Windows NOT_RUN。
- OOM 和 kill-asap 的剩余限制。
- R15 release_decision 与验证器状态同步。
- 未单独测试的部分旧格式租约边界。

ACCEPTANCE_EVIDENCE：

- R15 新增测试独立运行 5/5。
- R14 新增测试独立运行 13/13。
- Worker D 全量测试 390 OK。
- Worker D standalone 111 OK。
- 验证器 20/20。
- 离线验收 12/12。
- Adapter 5/5。
- RECORD 40/40。
- R15 与 R14 wheel 仅两项差异。
- Drive 264 MATCH + 1 自引用，0 MISMATCH。

REQUIRED_NEXT_ACTIONS：

1. Muse 同步 R15 终审结论至 release_decision.md 和验证器。
2. 更新进度及归档索引。
3. 对 R15 最终 wheel 执行 GitHub 公开发行归档。

P1-R8-02 CLOSED。

W11 整体执行安全合同 CLOSED（限定的受限执行环境范围）。

R15 wheel 正式接受为发行候选。

允许上传 GitHub 公开库。

这是本对话第 5/5 轮终审，正式裁决为 PASS。
