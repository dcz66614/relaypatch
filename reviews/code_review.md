# RelayPatch 起步代码独立审查

**日期：2026-11-21。对象：`relaypatch/`，17 项原测试的版本快照。**

本审查先阅读 README、实现状态、全部核心模块、CLI、demo 与测试，再从独立脚本运行合同检查。没有修改核心源码，没有调用商业模型，没有运行 GPU，也没有复现任何论文速度或质量数字。审查快照摘要位于 `reviews/evidence/code_snapshot.json`。

## 一 结论

原有 17 项测试、`python -m relaypatch demo` 和 `python -m relaypatch verify` 均由审查者独立运行成功。该事实证明这些命令在当前 Python 环境能执行，不证明未覆盖路径正确。

新增 5 项合同检查中：真实双连接同时争抢一个执行预算的测试通过；3 项检查共同暴露一个完成记录完整性问题；1 项检查暴露完整回退的字段数限制问题。合计 **2 项独立问题**，不是“4 个漏洞”。修复前建议不把该快照称为完成独立完整性验收。

## 二 C01｜P1｜完成记录可与哈希事件矛盾，重放仍返回错误通过

### 影响与触发条件

`Runtime.complete` 在第一次处理不正确结果时正确返回 `passed=false`，并在事件哈希链中保存该失败。随后只要持久化的 `handoffs.completion` 中 `passed` 被改为 true：

- `Runtime.audit()` 不检测这处不一致；
- CLI 对应的 `verify(database)` 仍返回 PASS；
- 对同一 ticket、同一错误 result 再次调用 `complete`，返回已被改变的 `passed=true`。

复现没有修改、截断或重新计算任何事件哈希；原始失败事件仍然存在。它因此不是“恶意数据库拥有者整体重写全部记录”的已声明非目标，而是现有记录之间可检测的不一致未被检查。对普通文件损坏或错误写入而言，也会产生同样风险。

### 根因

`Runtime._row` 仅检查 envelope 的摘要；`complete` 的已完成分支验证了调用方 result 的摘要，却直接 decode 并返回持久化 completion；`audit` 分别检查事件链和部分表，没有把 mutable handoff 状态、completion 与链中的对应完成事件关联起来。

### 最小复现步骤

1. 创建标准工件、epoch、handoff，accept 并 materialize，然后 ready。
2. 用 `{"wrong":"not the projection"}` complete，确认初始 verdict 失败。
3. 对该行 completion 执行一次 SQL UPDATE，只把 `passed` 改为 true，仍使用规范 JSON。
4. 执行 audit、verify 以及同 ticket/result 的 complete 重放。
5. 当前快照：前两项未拒绝，后一项返回改变后的 true。

精确代码见独立脚本中的 `completed_failure_with_corrupted_verdict` 和其后的三个测试。

### 建议修复与验收

对 completion、result_digest、state、ticket、request/epoch 与已有完成事件进行交叉一致性校验；重放路径应使用同样的检查。不要只在 audit 中修复而让日常 SDK 重放继续信任未核验 verdict。

正确行为是拒绝不一致记录。修复后，上述三个测试都应通过；正常完成重放、正常失败重放、epoch 旋转后的历史审计仍应保持既有约定。无需在本轮引入远程签名或外部日志锚，也不得因此宣称能抵御数据库拥有者重写全部历史。

## 三 C02｜P2｜合法大对象的完整回退被投影限制阻断

### 影响与触发条件

规范 JSON 允许对象最多 4096 个字段；所需投影允许最多 256 个名称。使用 257 字段、远小于 1 MiB 的合法工件，其中合同仅需要两个字段，最初物化与两次定向补齐均可执行。第三次恢复调用 `retry(..., full_context=True)` 被接受并消耗完整回退次数，但接下来的 `materialize(..., fields=None)` 抛出：

`fields must be a nonempty list of at most 256 names`

该任务已进入最后回退，却无法物化完整对象。对象中存在未选中的空名称或超过投影名称长度限制的字段，也可能遇到同类范围不一致；本次已运行的复现只使用 257 个普通短名称。

### 根因

`Store.materialize` 将 `fields=None` 转为全部对象键，再交给同一个 256 项 `fields_checked`。完整对象回退与受限字段投影没有单独的表示和校验路径；receipt 审计也使用投影字段限制。

### 建议修复与验收

完整回退需要明确的独立模式，允许在既有对象大小、深度和集合总上限内交付完整对象；字段投影继续限制 256 项。receipt 和 ready 都验证该模式，并防止调用者把部分字段冒充完整上下文。也可在任务接受前明确拒绝无法履行完整回退的合同，但应同步文档与错误原因，不能到最后才发现必经恢复路径不可用。

独立测试 `test_full_context_recovery_for_valid_large_artifact` 应通过。还应保留已有“部分 materialization 不得授权 full_context fallback”的反例。不要靠把投影上限无限调大解决。

## 四 已通过的独立检查

新增并发用例使用两个线程各自建立 SQLite 连接，在 barrier 后同时申请同一 task 仅剩的一个 execution intent。结果为一个 ready、一个明确拒绝；数据库重开后 used=1、limit=1，审计通过。这比仅顺序使用两个连接更直接覆盖本地预算竞争。

原有 17 测试的独立运行覆盖当前作者已列出的 JSON、scope、CAS、epoch、request、幂等、恢复、费用和原生拒绝路径。native invoke 确实显式 unsupported；demo 的模型次数为零并明确将模型 token、费用节省列为未测。没有发现把 cloud/GPU 占位接口伪装成实测效果的情况。

## 五 可复现命令与证据

从包目录复跑原有命令：

```bash
python -m unittest discover -s tests -v
python -m relaypatch demo
python -m relaypatch verify
```

从交接包根目录复跑独立合同检查：

```bash
PYTHONPATH=relaypatch python reviews/evidence/check_contracts.py
```

当前证据：

- `reviews/evidence/code_snapshot.json`：原审阅 Python 版本与源码 SHA-256。
- `suite.stderr`：17 tests，OK。
- `verify.stdout` 与 `demo.stdout`：真实 CLI 输出。
- `contract_checks.stderr`：5 项独立检查，1 通过、3 failure、1 error，对应上述两个问题。
- `check_contracts.py`：独立可执行最小回归脚本；未合入核心 tests。

所有证据目录均位于 `reviews/evidence/`。修复后的日志应另存，不能覆盖原失败证据后声称从未发生。后续结果在下节追加。

## 六 修复复核

状态：**两项问题已修复，并由审查者使用未改动的原独立复现脚本确认。**

实现代理对完成记录增加了与哈希事件重放结果的交叉校验；audit 与 complete 重放均调用该校验。完整回退改为明确的全对象选择（receipt.fields 为 null），不再经过受限字段投影；targeted 字段列表仍保留原上限。审查者阅读了这些修改，并保留原失败脚本进行复核。

修复后的实际结果：

- 原独立合同检查：5 项全部通过，包含三个完成记录拒绝入口、257 字段完整回退以及真实双连接预算竞争。
- 核心套件：19 项全部通过。
- CLI demo 与 verify：退出码均为 0。
- 本次没有发生商业模型或 GPU 调用，未验证生产多租户服务、云账单节省或跨模型质量。

证据另存为 `contract_checks_after_fix.stderr`、`suite_after_fix.stderr`、`verify_after_fix.stdout`、`demo_after_fix.stdout`；修复后源码摘要为 `code_snapshot_after_fix.json`。原失败日志和原快照保留，未覆盖。当前结论是上述具体缺陷已消除、指定离线路径通过独立复核；不将测试数量转写为安全认证或全路径无缺陷保证。

