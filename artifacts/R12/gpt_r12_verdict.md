# RelayPatch R12 — GPT 终审裁决原文

- 对话：https://chatgpt.com/g/g-p-6ade5013e8ec8191b55dca46c27772e1-agent-project-automatic/c/6b0c8314-98dc-83ed-846e-89dd9392708e
- 轮次：同一新对话第 2/5 轮（R11 用第 1 轮）
- 发送：2026-11-30 00:47 GMT（云端浏览器，GPT-6.2，档位核对 "6 Extra High" / "Extra High, 4 of 4"；30 条 Drive 链接逐个点开全部通过）
- 回复完成：2026-11-30 ~01:06 GMT；GPT 工作 13 分 15 秒；"Response complete"
- 裁决：FINAL_VERDICT: FAIL（P1-R8-02 仍 OPEN；R12 wheel 仅为 provisional RC；GitHub 公开上传 NOT APPROVED）
- 取回方式：主聊云端浏览器任务 browser-task:6bab7abf-67e4-5698-a8ce-a85f2ef74aa8 终报全文逐字存档

---

已读取 R12 的核心修复报告、两轮 fix-up、发行验收报告及当前源码。这里有两点值得先确认：
1. R12 的最终候选确实是 e582eb23…，167,140 B。验收报告保留了较早的 ebf9c958… 候选及其失败记录，并在 §9 追加了 D2 最终构建记录。不能把旧候选和最终候选混为一谈。
2. R12 确实改变了 R11 的核心设计。不再仅靠 bootstrap PID 和固定 TTL 判断租约是否过期，而是记录 PID namespace、network namespace，并通过 launcher 内部超时和持续 parent-death pipe 监控保护进程树。这是实质性改进，不是单纯增加测试数量。
但我不会因为最终测试变绿就直接关闭 P1。接下来重点核查 namespace 存活判定、残留扫描并发竞态，以及最终 wheel 与实际源码的对应关系。

# RelayPatch R12 独立终审裁决

FAIL
FINAL_VERDICT: FAIL
PROJECT_ID: RelayPatch
RELEASE_SHA256_OR_COMMIT: e582eb23ffafa9a56766ec6dfe63136068898227b5de14ab81eb8598d580f9d3
COVERAGE: 已实际读取 R12 修复报告、修复前后笔录、fix-up 报告、最终源码、测试源码、发行验收报告、manifest、Drive SHA 核对材料及关键 JSON。已下载并独立检查最终 wheel。
BLOCKERS: 1 项 P1——R12-03 的租约 stale 判定仍有 fail-open 缺陷。
NON_BLOCKING: kill-asap 15 秒测试界限仍有波动；Python 3.11、Windows 未测试；live3 仍为 INCONCLUSIVE。

## 一、问题 1：P1-R8-02 是否关闭？
OPEN — 不接受关闭
R12 的四项机制修复大部分有效，但 R12-03 没有真正实现报告中承诺的全部 fail-closed 规则。

### 1. R12 各项修复裁定
| 项目 | 裁定 | 说明 |
| R12-01 pipe 全部 fail-closed | ACCEPTED | 删除恒成立的 getppid() 回退，读取错误拒绝运行 |
| R12-02 每调用闭包传 PID | ACCEPTED | 不再使用全局 os.environ 传递 caller PID |
| R12-03 进程树绑定 | FAIL | 发现两类可复现的 fail-open |
| R12-04 确定性启动窗口测试 | ACCEPTED | pause seam 与 PDEATHSIG-off 变异测试有效 |
| R12-05 文档同步 | ACCEPTED | release_decision.md 已补记 |

### 2. P1 阻断：旧格式租约可能被错误回收
已通过最终 wheel 实际复现
这是本轮最重要的发现。
R11 的租约格式在沙箱启动后包含：
```python
{
    "run_id": "...",
    "pid": ...,
    "expires": ...,
    "sandbox_pid": ...,
    "renewals": ...
}
```
但没有 pidns、netns。
R11 的租约目录已经迁移至：~/.local/share/relaypatch/sandbox-leases-<uid>
R12 继续使用同一个默认目录，因此升级后可能遇到仍在运行或已经形成孤儿的 R11 租约。
实际读取 R12 wheel 内的 _sandbox_tree_alive()：源码 verifiers.py:2757–2758：
```python
if isinstance(sandbox_pid, int):
    return _pid_alive_strict(sandbox_pid)
return None
```
当旧 R11 租约没有 namespace 信息，且 bootstrap PID 已死亡时，这里返回 False。
随后 _lease_is_stale() 的 3391–3394 行：
```python
if tree_alive is False:
    if caller_alive:
        return False
    return True
```
直接判定租约 STALE。
问题在于：这条路径根本没有检查租约是否过期，也没有检查是否仍有进程使用该 UID。
更严重的是，R12 自己的修复报告 §R12-03 明确声称：仅知已死的 sandbox_pid 时算未知（bootstrap pid 只能证明活、永不能证明死）。
实际代码却返回 False，与自己的设计合同矛盾。
我使用本轮最终 wheel，在独立 Python 虚拟环境中实际运行了复现。构造条件：
- 一个真实存活的进程，UID/GID 为 60000；
- caller PID 已死亡；
- bootstrap PID 已死亡；
- 租约采用真实 R11 格式，没有 pidns/netns；
- expires 设置为未来 3600 秒；
- /proc 严格 UID 扫描能够看到存活的 UID 60000 进程。
实际结果：
```
live_holder_pid=641
live_holder_uid_line=Uid: 60000 60000 60000 60000
live_holder_visible_in_strict_uid_scan=True
```
FAIL：活着的 UID 60000 进程仍未阻止租约回收
这不是理论推断，而是对 SHA256 为 e582eb23… 的实际发行 wheel 调用其真实函数得到的结果。
因此，R11 时代已经发现的启动窗口孤儿问题，在旧格式租约与 R12 新版本共存时仍可能重新造成身份冲突。
参考：
- R11 租约格式与目录设计
- R12 租约修复报告 §R12-03
- 最终 verifiers.py

### 3. P1 阻断：namespace 扫描遇到单个进程读取错误仍会判死
还有第二个独立问题。
verifiers.py:2744–2749：
```python
try:
    if os.readlink("/proc/%s/ns/%s" % (entry, ns_kind)) \
            == ns_value:
        return True
except OSError:
    continue
```
这里把所有 OSError 都当成可以跳过的情况。
但以下错误不等于进程已经消失：
- EACCES
- EPERM
- EIO
只要有一个仍存活的进程无法读取 namespace symlink，扫描就不能证明整个 namespace 中没有进程。
我再次使用最终 wheel 做了故障注入：
- 当前真实进程仍然属于租约记录的 PID namespace；
- 将 /proc/<pid>/ns/pid 的读取注入 PermissionError(EACCES)；
- caller 和 bootstrap 均使用已经死亡的 PID。
结果：
```
live_process_in_recorded_pidns=True
_sandbox_tree_alive_with_all_namespace_readlinks_denied=False
_lease_is_stale=True
_lease_is_stale_with_live_namespace_but_partial_scan_denied=True
```
也就是说，扫描不完整时仍能得出 STALE。

### 4. UID/GID 严格扫描也存在相同问题
verifiers.py:2689–2691 明确写着："Unreadable per-process entries are still skipped."
对应实现 2711–2712：
```python
except (OSError, ValueError):
    continue
```
我对真实 UID 60000 的存活进程注入 /proc/PID/status 的 EACCES：
```
live_holder_pid=759
holder_status_read_injected=EACCES
strict_scan_returned_none=False
strict_scan_contains_60000=False
```
这说明所谓 strict scan 只能保证 /proc 根目录可列出，不能保证每个需要检查的进程都已检查成功。
R12 的 test_r12_lease_live_when_proc_scan_fails 只注入了 os.listdir("/proc") 失败，没有覆盖单个 PID 的 namespace symlink 或 status 文件读取失败。
因此，25 项 R12 新测试通过，并不能证明这些失败路径已经关闭。

## 二、其余修复是否接受？
接受，但不替代 P1 关闭。
R12-01：接受。pipe 创建失败、FD 无效、读取错误、pipe 缺失均拒绝运行。持续监控线程能够在 EOF 或读取错误时终止 launcher。
R12-02：接受。每调用闭包传递 expected parent PID，消除了全局环境变量竞争。并发测试的环境变量监控具有实际意义。
R12-04：接受。pause seam 分别覆盖 bootstrap 和 launcher 的关键启动阶段。PDEATHSIG-off 变异测试也证明机制确实具有作用。
25 项新测试修复前后记录完整：
- 修复前：21 项失败。
- 修复后：25 项全部通过。
但测试没有覆盖我本轮发现的 R11 旧格式租约与 /proc 单条目读取失败问题。
R12-05：接受。release_decision.md 顶部已经同步 R11 时代的旧事实，历史章节保留原文，处理方式合理。

## 三、问题 2：R12 wheel 是否可以作为发行候选？
接受为 provisional release candidate
答案是：可以作为下一轮返工基础，但不允许公开发行。
我实际下载了 R12 wheel，并完成独立检查。
最终 wheel 身份
167,140 B
SHA-256 e582eb23ffafa9a56766ec6dfe63136068898227b5de14ab81eb8598d580f9d3
- ZIP 条目：41
- RECORD：40 项哈希及文件大小全部通过
- 无 RECORD 不匹配
- wheel 内 verifiers.py 与 Drive 源码逐字节一致
- R12 相对 R11 wheel 只有 verifiers.py 和 RECORD 两项不同
源码身份：
| 文件 | SHA256 |
| verifiers.py | 2969122b21dec9746f9631c3fb00165c618d1b725d93fb4492eefd89cd02118c |
| test_recovery.py | e2666b7cff13d7d4282814ee6e7d1313e1f964b7cc2d32205865906a1ac6f9a8 |
两者均与 Drive 核对记录一致。
打开 R12 wheel
验收结果
| 项目 | 实际结果 |
| 干净环境离线验收 | 12/12 |
| 第 13 步 live probe | EXEMPTED，未运行 |
| 核心负例 | 10/10 |
| 验证器 | 20/20 |
| 最终全量测试 D2 | 362 OK，skipped=2 |
| 最终 ExecutionSafetyTests D2 | 83 OK，skipped=1 |
| fix-up 后连续全量测试 | 4 次通过 |
| 争用全量测试 | 362 OK |
| secrets 重扫 | 0 意外命中 |
D2 的真实日志：
- 全量套件
- 独立安全测试
第 13 步的免除链继续成立：适配器 5/5 与 W14 探针通过版本一致。但必须明确，这不是 R12 wheel 自身完成了新的 live probe。
Python 3.11、Windows 仍未测试；正式 live3 仍为 INCONCLUSIVE。
这些局限不妨碍将它作为 provisional RC，但不代表产品已经获得完整发行资格。

## 四、交给 Muse 的下一轮返工要求
建议 R13：只修租约判定，不重做已通过模块
建议新增以下原子任务：
| TASK_ID | 优先级 | 工作内容 |
| R13-01 | P1 | 修复没有 namespace 信息、bootstrap 已死时错误返回 False 的逻辑 |
| R13-02 | P1 | namespace symlink 读取错误时 fail-closed |
| R13-03 | P1 | UID/GID 扫描遇到单 PID status 读取失败时返回未知，不得判定无人持有 |
| R13-04 | P1 | 增加 R11 旧格式租约与存活 UID holder 的生产路径回归 |
| R13-05 | P1 | 增加 per-PID readlink / status 的 EACCES、EPERM 故障注入测试 |
| R13-06 | P1 | 新 wheel、manifest、SHA256、全量测试及独立审查 |
具体验收要求：
1. R11 格式租约：caller 和 bootstrap 已死，但 UID 60000 仍被存活进程使用，第二次 acquire 不得取得 UID 60000。
2. 没有 namespace 信息、bootstrap 已死，不得单凭 bootstrap PID 死亡证明整个树死亡。
3. 已绑定 namespace，但一个进程的 namespace symlink 无法读取，必须判定 LIVE/UNKNOWN，不能 STALE。
4. 严格 UID/GID 扫描遇到单条目读取错误，不能把未知状态当作空集合。
5. 修复前必须能够重新复现本轮两个实际问题；修复后必须证明反转。
6. R12-01、R12-02、R12-04、IPC、残留扫描已有的通过区域全部保留。
特别提醒 Muse：R12 的错误不是缺少更多心跳，而是不完整的进程信息被当成了完整的死亡证明。不要再以增加 TTL 或增加轮询次数替代这个逻辑修复。

## 五、最终裁决表
| 验收项目 | R12 终审结果 |
| IPC namespace | CLOSED，沿用 R11 |
| POSIX/System V IPC | CLOSED，沿用 R11 |
| 残留扫描 fail-closed | CLOSED，沿用 R11 |
| parent-death pipe | ACCEPTED |
| caller PID 并发隔离 | ACCEPTED |
| 整个进程树租约绑定 | FAIL |
| stale fail-closed | FAIL |
| 确定性启动窗口测试 | ACCEPTED |
| 文档同步 | ACCEPTED |
| R12 wheel | provisional RC |
| GitHub 公开发行 | NOT APPROVED |
FINAL_VERDICT: FAIL
PROJECT_ID: RelayPatch
RELEASE_SHA256_OR_COMMIT: e582eb23ffafa9a56766ec6dfe63136068898227b5de14ab81eb8598d580f9d3
COVERAGE: 核心修复源码、测试源码、发行候选、manifest、验收日志及关键 Drive 核对资料已实际读取；最终 wheel 已独立下载并验证。
BLOCKERS:
- P1-R8-02 OPEN：R11 旧格式租约在 bootstrap 死亡时可能被提前回收，即使仍有相同 UID 的活进程。
- P1-R8-02 OPEN：namespace symlink 和 UID/GID per-process 扫描错误仍存在 fail-open。
NON_BLOCKING:
- kill-asap 15 秒判断界限仍有波动。
- Python 3.11、Windows 未测试。
- 第 13 步免除而非实际运行。
- live3 仍 INCONCLUSIVE。
ACCEPTANCE_EVIDENCE:
- R12-01–R12-05 修复报告及修复前后日志。
- 实际安装 R12 wheel 后的两项租约错误复现。
- wheel SHA256、41 条目及 RECORD 40/40 校验。
- 全量测试 362 OK，独立安全测试 83 OK。
- 12/12 离线发行验收。
REQUIRED_NEXT_ACTIONS:
Muse 派发 R13-01–R13-06，修复租约旧格式兼容与不完整 /proc 扫描的 fail-open，冻结新 wheel，并在本对话提交 R13 终审。
公开 GitHub 上传：禁止。
本对话是第 2/5 轮，继续在这里审查，不另开终审对话。只有未来出现明确的 FINAL_VERDICT: PASS，才允许公开发行。
