# GPT R4 终审裁决原文存档

- 终审对话：https://chatgpt.com/c/6b0b42b4-9818-83ed-8aee-06b66836716c（R1/R2/R3/R4 同一对话，第 4/5 轮）
- 发送时间：2026-11-29 04:16 GMT；GPT 回复取回：04:36 GMT（浏览器任务实测 04:10–04:36）
- 模型：GPT-6.2，思考档位视觉确认 "6 Extra High"；附件 review_package.md（49,678 B）；消息一次粘贴，16 条 Drive 链接逐个点开核对无 404
- 裁决：FINAL_VERDICT: FAIL

---

RelayPatch R4 独立终审报告
FINAL_VERDICT: FAIL
第 4/5 轮

审查日期：2026-11-29
审查对象：RelayPatch R1，R4 离线返工及发行候选补审。

R4 比 R3 有明显进展。我接受三项实质性改进：

修后裁决器和 INCONCLUSIVE 记录已经同步到 Drive，R2 的裁决器证据缺失问题关闭。

W11 已从 Python 层模拟封禁升级为真实 Linux 网络命名空间隔离，原先的网络逃逸路径得到实质修复。

产品主张已收缩为实验性交接诊断库，正式实验维持 INCONCLUSIVE，不再宣传省钱或无条件质量优势。

但本轮仍不能 PASS。决定性问题是 W11 的完整执行安全边界尚未满足、费用归属仍有一处重要边界错误，以及没有新的发行候选。

一、证据取得与独立核对

本轮实际读取了 R4 更新版评审包和 Google Drive 中的 R4 证据。

主要入口：

R4 证据总清单

Drive SHA 最终核对表

R4 W11 沙箱证据

R4 费用核算

P1-R2-01 CLOSED

我实际下载了当前 Drive 版本的裁决器和 verdict JSON，并独立计算 SHA-256：

文件 / 独立 SHA-256
make_live3_results.py / 77f48658d4e42651a8f7e2e6be97cab5d2dac0f5947c06918a0525094e14a180
live3_verdict.json / 8957569f7138ea55d11d894d120175564c1e6e816a480ca213761d0eaa4ce447
live3_run.json / 2c47f9b3ae4937cac25ff5290c355d86798423ae7009026e10b93ee8bf5409aa
report_validation.json / d7514498d7cd9e1eaec274468d8bacd1706298665d94dbab1532b7f36ca7b124

全部与 R4 清单一致。

修后裁决器确实包含 decide_verdict()，在成本不完整时返回 INCONCLUSIVE；实际 verdict JSON 也确实是 INCONCLUSIVE，cost_complete=false、unknown_cost_runs=410。

报告验证器实际记录 15/15 通过。

Drive 目录实际列出 97 个文件。95 项最终核对表、核对表本身及 R4 总清单构成 97 项同步记录。

P1-R1-01 的原始证据可取得性也接受关闭。四个大型原始文件已经出现在 Drive，合计 1,183,776,977 字节，核对表记录了 Drive MD5 与文件大小。

说明：我独立下载并核验了上述关键小文件，没有在本轮重新下载全部约 1.18GB 原始数据逐字节复算。因此，97/97 的全量同步接受依据是 R4 的机器核对记录和 Drive 文件清单，而不是声称我亲自重新下载了全部文件。

二、判断调用 (b)：费用重述及 G3 归属
PARTIAL ACCEPTED

我接受 R4 对已知费用的拆分，但不接受将全部 85 笔 G3 都归入 live3 正式实验成本。

2.1 G3 必须按供应商分开

这是本轮我认为最重要的新裁决。

live2 与 live3 的模型及调用路径：

项目 / live2 / live3
OpenAI / gpt-6-luna，官方 API / gpt-6-luna，官方 API
DeepSeek / deepseek-flash，官方 API / deepseek-v4.1-flash，WorkBuddy 反代
是否同一 serving path / OpenAI 是 / DeepSeek 不是

依据是 live3 冻结预注册中的 inheritance.deepseek_not_carried：明确规定 DeepSeek 两个 serving path 不得混为同一实验臂，live2 的 DeepSeek 数据留在原 INCONCLUSIVE 实验中。

因此，G3 的 85 笔应拆成：

G3：live2 未知首轮费用
OpenAI：64 笔，计入 live3 lineage，$1.1534336，64 × $0.0180224。相同模型、官方 API、任务条件及执行配置，后续对应作业进入 live3 fresh 结果。
DeepSeek：21 笔，归属 live2，$0.9289728，21 × $0.0442368。旧官方 API 路径，不是 live3 的反代实验臂，应单独列在 live2 成本缺口中。
全部 G3：85 笔 / $2.0824064

理由：

64 笔 OpenAI 是同一模型及 API 路径下，最终进入 live3 正式样本的任务的前置失败尝试。按照 04 §7 对每个分配任务汇总全部尝试的规则，纳入 live3 lineage 成本是合理的。

21 笔 DeepSeek 属于旧官方 API 路径。live3 明确拒绝继承这条旧实验臂，不能一边声称两条路径不能混合，一边又把旧路径的未知费用全部归入 live3。

这里的金额都是预留上界，不是已发生支出。

2.2 修正后的费用情景

口径 / G3 全部 85 笔 / 仅计入 OpenAI 64 笔
条件情景上界 / $15.6306289 / $14.7016561
A1/A2 结构性上界 / $23.7799474 / $22.8509746
G1 使用 B0 参考上界 / $27.3213124 / $26.3923396

我的建议是采用最右列作为 live3 lineage 的费用情景，同时将 DeepSeek 的 $0.9289728 单独列入 live2。

原来完全排除 G3 的 $13.5482225 / $21.6975410 也不应直接恢复，因为它忽略了 64 笔同一路径 OpenAI 前置尝试。

2.3 B1′ 不能称为无条件严格上界

R4 提出的：B1′ = $8.5891717

算术复算成立：2.4130445 + 3.1556004 + 3.0205268 = 8.5891717

但其 A2 条件仍是经验性判断：崩溃前夕 repeat 的磁盘观测支持该判断，却不是数学证明。

费用文件自己也承认，如果有静默丢失的作业发生在这些 repeat 窗口之外，B1′ 会低估。

所以：

$0.4398532：条件性时间窗上界。
$8.5891717：依赖 A1/A2 的结构性上界。
$12.1305367：R4 所列 G1 的无时间窗假设参考上界。

不接受将 $8.5891717 称为无条件的严格硬上界。

2.4 最终费用判断

费用项目 / 裁决
已知可恢复费用 $12.1531821 / ACCEPTED
249 次真重跑及 51 次孤儿分类 / ACCEPTED
最佳估计约 $0.0013 / 探索性估计接受
G1 条件性上界 $0.4398532 / ACCEPTED WITH ASSUMPTIONS
B1′ $8.5891717 / 结构性估计接受，严格性不接受
G2 $0.9551872 / 预留上界，不是支出
G3 全部 85 笔归入 live3 / REJECTED AS A SINGLE ATTRIBUTION
live3 真实总费用 / UNKNOWN
Invoice / UNKNOWN

另外，live2 自身的 43 笔 DeepSeek 重跑同价缺口尚未评估。

P1-R1-03 继续 OPEN。

live3 的正式成本轴仍不完整，正式裁决必须维持 INCONCLUSIVE。

依据：R4 费用核算、live3 冻结预注册。

三、W11：真实 OS 网络沙箱是否足够？
网络逃逸已修复，整体 W11 尚未通过

这是一个需要区分两个层次的问题。

3.1 原来的网络逃逸问题确实得到修复

R4 采用：

unshare -U -r -n

非 root 情况回退：

unshare -U -n

我实际读取了 verifiers.py，确认 _run_restricted() 现在先检查沙箱能力，再执行可信命令；不可用时抛出 isolation_violation。

这一改动有实质性意义：

Python 和原生代码都进入独立 network namespace。
子进程继承网络命名空间。
loopback 默认关闭。
非 Python 命令也受到网络隔离。
无法建立沙箱时拒绝执行。

R4 的测试证据还覆盖了网络命名空间 ID、外网连接、loopback、非 Python 命令和沙箱不可用时拒绝执行。

因此，我接受：

P1-R2-03_NETWORK_ESCAPE: CLOSED

3.2 但 W11 整体执行安全合同仍未满足

问题在于 R4 的隔离只覆盖网络。

安全能力 / R4 状态
外部 IP 网络访问 / 已隔离
Python socket 纵深防御 / 已保留
非 Python 网络访问 / 已隔离
沙箱不可用时 fail-closed / 已实现
文件系统隔离 / 未实现
CPU 资源限制 / 未实现
内存资源限制 / 未实现
进程数量限制 / 未实现
子进程树整体终止 / 未保证
文件系统 UNIX socket 隔离 / 未实现

尤其需要关注两个实际问题。

第一：文件读取权限。

当前 unshare 参数没有创建 mount namespace。被测代码仍以调用用户的文件访问权限运行。

worktree 副本和补丁目录白名单只限制补丁修改位置，不限制测试代码使用绝对路径读取其他文件。

因此，如果用户密钥文件对执行用户可读，模型提供的补丁代码仍可能读取这些文件。

第二：资源消耗。

subprocess.run(timeout=...) 对直接命令设置了超时，但不保证终止所有派生进程。

R4 自己也承认分离守护进程能够继续运行、占用资源。

没有 cgroups、RLIMIT 或等效的 CPU、内存和进程数限制。fork bomb 和资源耗尽仍是现实风险。

这与冻结计划 W11 的原文存在差距：

代码任务在隔离工作树和受限执行环境运行，网络默认关闭，时间与资源受限。

3.3 我的最终要求

不要求一定使用某个特定沙箱产品，也不要求为了形式而加入 seccomp。

但至少需要：

网络隔离继续保留。
测试进程不能读取用户密钥、宿主凭据和不属于 worktree 的敏感文件。可以采用 mount namespace、专用低权限账户或等效的文件访问控制。
对 CPU、内存、进程数、文件描述符设定实际限制。
超时必须终止整个执行进程树，而不只是父进程。
沙箱不可用时继续 fail-closed。
回归测试验证上述限制，而不只验证 socket 连接失败。

因此：

P1-R2-03 的网络逃逸子问题关闭，但 W11 整体验收继续 OPEN。

我不接受将当前实现描述成完整的 OS sandbox。它是具有内核网络隔离的受限执行环境，还不是完整的安全执行沙箱。

依据：R4 W11 沙箱证据。

四、证据同步：P1-R2-01 是否关闭？
CLOSED

本轮直接下载核对的修后文件均与 R4 SHA 清单一致。

特别是：

make_live3_results.py 确实有 decide_verdict()。
cost_complete=false 时返回 INCONCLUSIVE。
live3_verdict.json 与 live3_run.json 均为 INCONCLUSIVE。
报告 JSON/HTML 已更新。
验证器 15/15 通过。

因此，R3 时 GPT 实际看到旧裁决器和旧 PASS 记录的证据缺失问题已经解决。

但需要强调：

97/97 MATCH 证明的是 Drive 与磁盘的文件一致性，不是不同文件之间的内容逻辑一致性。

这一点在下面的新发现中很重要。

五、范围授权：路径 (b) 是否仍成立？
路径 (b) 接受

R4 找到的两句 Sam 原话：

"openai 和 dsh吧 试一下"
"codex和dsh"

足以证明 Sam 本人选择了 OpenAI + DeepSeek，并提供了对应密钥。

但这不等于明确批准修改 W09 冻结合同。

原合同要求：

OpenAI；
Anthropic 或 Gemini 中任选一家。

实际执行是 OpenAI + DeepSeek。

我接受 R4 对原始证据性质的更正，也接受路径 (b)：

将 DeepSeek 替代 Anthropic/Gemini 列为未覆盖的冻结合同缺口，不宣称 W09 原合同已经满足。

即使未来补充批准，也只解决 W09 范围问题，不会改变：

live3 成本不完整；
模板分割不合规；
已观察 holdout；
材料齐全子集的负面结果。

所以正式 W12 仍是 INCONCLUSIVE。

依据：R4 范围授权记录。

六、发行主张：诊断库 + 探索性证据是否可以接受？
主张收缩方向接受

这一项我支持 R4 的产品决策。

R1 的实验不能证明 RelayPatch 普遍优于强基线，但仍然可以把它作为一个实验性交接诊断库。

必须保留以下限制：

内容 / 允许的公开表述
产品定位 / 实验性交接诊断库
live3 / INCONCLUSIVE
模板簇 +7.41pp / 探索性证据
Holdout / 已观察，非盲测
B5 总体 +18.82pp / 必须附材料分层及模板限制
材料齐全子集 / B5 低于 B1 约 3.01pp
B2 / LIVE_CACHE_EFFECT NOT_ESTABLISHED
成本 / 不得宣称节省
DeepSeek live3 / WorkBuddy 反代路径，非官方 API 直连

正式实验 INCONCLUSIVE 是否阻止任何发行？

不必然。

02_EXECUTION_PLAN.md 的 W14 明确允许：

如果成本改善未成立但控制和可观测价值成立，可发布为实验性交接诊断库，删除节省费用标题。

所以 INCONCLUSIVE 不自动等于永远不能发布诊断库。

但这是一条新的、范围收缩后的发行路线，不代表原 R1 正式实验取得 PASS。

而且当前仍有一个决定性事实：

当前没有新的发行候选

旧 wheel：103,662 B，含错误 PASS 报告，不可发行。
R4 没有重建 wheel。
新 manifest 尚未形成。
新发行候选尚未通过干净环境安装验收。
最终发行产物 secrets 扫描尚未完成。
历史 W14 的 13/13 安装验收不能自动转移到修后的 R4 代码。

所以我接受 R4 的发行定位，但不批准本轮实际公开发行。

七、本轮新发现：97/97 文件一致，不代表报告内容一致
P2-R4-01：需要修正

我直接下载了 R4 的 report.json、report.html 和 release_decision.md，发现至少三处尚未同步的问题。

7.1 harness-error 的 strict-reading note 仍然错误

R4 正确规定：

S0：263 条 harness-error 计入分母，作为失败。
S2a：才是从分母排除后重新计算的敏感性分析。

但是当前 report.json 和 report.html 仍然出现：

This aggregation follows the stated rule instead (harness-error runs excluded and listed...)

这与同一报告中另一处正确表述：

the 263 harness-error runs are listed in excluded_samples and counted in the denominator as failures

直接矛盾。

HTML 中也能实际看到这段旧 note。

R4 的 15/15 验证没有检查这两个字段之间的语义一致性。

7.2 release_decision.md 仍使用旧费用上界

当前文件 R4 决定部分仍写：

$13.5482225

但 R4 新增 G3 后，报告 JSON/HTML 已写：

$15.6306289

而本轮我又裁定 G3 必须按 OpenAI/DeepSeek 分开归属 live3 和 live2，应该进一步修正为我上文给出的分拆口径。

7.3 发行决定还保留旧验收数字及安全状态

release_decision.md 历史验收表仍写核心负例 9/9，而 R2 已修正为 10/10。

它还保留了 R3 时"下一轮必须采用真实隔离"的旧状态，没有准确反映 R4 已实现网络命名空间隔离、但资源与文件系统限制仍未解决的现状。

因此，Drive 的 97/97 文件一致性不能代替最终跨文件内容审查。

P2-R4-01：OPEN。

建议将 report.json、HTML、live3.md、release_decision.md、README 统一重建，并为上述三类错误增加验证器检查。

八、R4 最终接受表

项目 / R4 裁决
P1-R1-01 原始证据可取得性 / CLOSED
P1-R2-01 裁决器证据缺失 / CLOSED
P1-R2-03 网络逃逸 / CLOSED（仅网络子问题）
W11 完整执行安全合同 / OPEN
P1-R1-03 完整成本核算 / OPEN
P1-R1-04 正式实验资格 / INCONCLUSIVE
P1-R2-02 无条件 B5 优势 / 不成立，已正确收缩主张
P1-R2-04 W09 范围偏离 / 路径 (b) 接受，合同缺口保留
G3 全部 85 笔归入 live3 / REJECTED AS A SINGLE ATTRIBUTION
G3 OpenAI 64 笔归入 live3 lineage / ACCEPTED WITH LIMITATIONS
G3 DeepSeek 21 笔归入 live3 / REJECTED
B1′ 严格硬上界表述 / NOT ACCEPTED
诊断库 + 探索性证据定位 / ACCEPTED
新发行候选 / NOT BUILT
P2-R4-01 报告一致性 / OPEN

九、下一轮必须完成的事项

R4 之后不需要再重跑 244,980 次实验。

建议把剩余工作集中在三个方面：

安全边界：补齐文件访问限制、资源限制和进程树清理，完成 W11。
成本及文档：按 G3 拆分归属，统一条件性上界和结构性上界的措辞，修复报告中的旧 note 和过时费用。
发行验收：重新冻结 R4 源码，生成新 wheel 和 manifest，在干净环境完成 W14 验收，重扫 secrets。

之后再做一次独立终审。

十、最终裁决

本轮没有发现新的 P0 代码事故。

R4 解决了两个重要问题：证据同步和外部网络逃逸。但 W11 仍不满足完整执行安全合同，费用归属还需修正，当前没有可发行的 wheel。

正式实验继续保持 INCONCLUSIVE。允许未来以实验性交接诊断库重新申请发行，但不得把它作为原 R1 已经通过的正式交付。

Plain text
REVIEW_ROUND: R4
P1-R1-01: CLOSED
P1-R2-01: CLOSED
P1-R2-03_NETWORK_ESCAPE: CLOSED
W11_FULL_SECURITY_ACCEPTANCE: NOT_MET
W12_FORMAL_VERDICT: INCONCLUSIVE
G3_ATTRIBUTION: PARTIAL_ACCEPTANCE
B1_PRIME_STRICT_BOUND: NOT_ACCEPTED
W09_SCOPE: PATH_B_ACCEPTED
EXPLORATORY_DIAGNOSTIC_CLAIM: ACCEPTED
NEW_RELEASE_CANDIDATE: NOT_BUILT
P2-R4-01: OPEN
P0_CONFIRMED: 0
PUBLIC_RELEASE: NOT_APPROVED
LIVE_CALLS_PERFORMED: 0

最终结论：R4 的返工方向正确，但还不足以批准 R1 公开发行。

FINAL_VERDICT: FAIL
