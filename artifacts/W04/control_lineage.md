# W04 控制与谱系（control & lineage）

**完成：2026-11-22 ~17:50 GMT；状态：W04 DONE，W05 READY。**

## 1 做了什么

- `relaypatch/relaypatch/control.py`（新建）：控制事件、幂等键、根预算、
  无进展阻断，全部无模型调用、无网络。
  - `control_event()`：`ack` / `progress` / `heartbeat` /
    `retry_notification` 的纯数据构造与校验。
  - `apply_idempotent()`：幂等键绑定作用域与请求指纹；同键同载荷返回
    原结果且不重跑，同键不同载荷冲突。明确只做**本地幂等**，不宣称
    全局 exactly-once；带外部副作用的工具另需自己的操作键与远端状态核对。
  - `register_root()` / `claim_root_intent()` / `claim_root_repair()`：
    根预算由可信宿主注册，意图与修复均以条件 UPDATE 原子扣费；
    重启不丢已扣额度，并发不超额。
  - `bind_handoff_root()` / `handoff_root()`：handoff 与根永久绑定，
    改绑另一个根即拒绝，子任务换 ID 逃不出根预算。
  - `record_attempt()`：同一 agent 对、同一工件摘要、同一通过条件摘要
    连续重复达到窗口（默认 3，工程配置）时写**一条**阻断记录；再重复
    仍返回同一条；新工件或条件变化清除阻断；独立根任务互不误阻。
  - `_maybe_transaction()`：调用方已持有事务时复用，否则自开事务。
- `relaypatch/relaypatch/runtime.py`（修改）：
  - 新增 `Runtime.record_control()`：记录控制事件，永不产生执行意图、
    永不扣预算；同 kind+sequence+data 返回原事件摘要，不同 data 冲突。
  - 新增 `Runtime.bind_root()`：handoff 绑定可信宿主注册的根。
  - `Runtime.ready()`：handoff 已绑定根时，在同一事务内先扣任务预算、
    再扣根预算；根预算耗尽则整笔回滚（票据与任务扣费一并撤销）。
  - `_verify_derived_state()`：`progress` / `heartbeat` /
    `retry_notification` 承认为不改变派生状态的控制事件（与 `ack` 同级）。
  - `Runtime.audit()`：增加根预算完整性校验与 `root_budgets` 计数。
- `relaypatch/tests/test_control.py`（新建）：24 个确定性测试。
- `artifacts/W04/lineage_budget_trace.json`（本包输出）：实测谱系追踪，
  由 `artifacts/W04/make_lineage_trace.py` 生成。

## 2 实测追踪（2026-11-22 ~17:50 GMT）

| 场景 | 结果 |
| --- | --- |
| 100 次相同 ACK | 1 个事件摘要，3 个事件，任务预算 used 0 |
| 根预算跨子任务 | 两个子任务 ready 后根 used 2；第三个子任务 ready 被拒（root budget exceeded），任务预算 used 0、状态仍 ACCEPTED（回滚成立） |
| 根修复预算 | 第 1 次 repairs_used 1，第 2 次被拒 |
| 无进展阻断 | 尝试 blocked：假、假、真、真；streak 1、2、3、3；阻断记录恰好 1 条；独立根不受阻 |
| 幂等键 | 同载荷同结果、工作只跑 1 次；不同载荷冲突 |
| 重启持久 | 根 used 重启前后都是 2；audit：root_budgets 2、events 9 |

控制表计数：root_budgets 2、handoff_roots 3、idempotency 1、no_progress 2、blocks 1。

## 3 验证结果

| 检查 | 结果 |
| --- | --- |
| `tasks/validate_plan.py` | PASS（28 包） |
| `python -m unittest discover -s tests -v` | **86/86 OK**（62 旧 + 24 新） |
| 并发根扣费单独重跑 3 次 | 3/3 OK |
| `python -m relaypatch demo` | PASS，`model_calls_performed=0` |
| `python -m relaypatch verify` | PASS，audit 3/1/2/2/9/1 |
| `reviews/evidence/check_contracts.py` | **5/5 OK** |

日志：`artifacts/W04/plan.stdout`、`core_tests.stdout/.stderr`、
`demo.stdout`、`verify.stdout`、`independent_contracts.stdout/.stderr`。

说明：`python tasks/bootstrap.py` 的 `bundle_manifest` 一步仍为 W01
记录的预期内 FAIL（`MANIFEST.sha256` 是交付冻结快照；原因不变，仅
`canonical.py`、`progress.json`、`NEXT_ACTION.md` 三处哈希不符）。
其余五步已逐条跑过全部通过。**不改写 MANIFEST.sha256**，详见
`artifacts/W01/schema_mapping.md` §6。

## 4 测试发现

1. **`decode` 漏 import**：`control.py` 的 `apply_idempotent()` 用了
   `decode`，但 import 列表里没有，全量测试 85/86，补上后 86/86。
   教训：新模块的 import 要逐项对使用处，不靠记忆。
2. **`executescript` 会隐式 COMMIT**：`ensure_control_tables()` 初版用
   `executescript` 建表，而它会先提交调用方正在进行的事务——正好会
   破坏 `Runtime.ready()`“任务扣费 + 根扣费同一事务”的原子性（根扣费
   失败时任务扣费已提交，无法回滚）。修复：逐条 `execute()` 建表，
   并由“第三个子任务 ready 被拒后任务预算 used 0”这一测试锁定该原子性。

## 5 仍未实现（留给后续工作包）

- 控制事件只记录在本地事件链；`heartbeat` 与 `retry_notification`
  尚无信封 kind（W01 信封只有 `control.ack` / `control.progress`），
  跨进程传输时需后续工作包补齐。
- 根预算的 `cost_reserved` 目前只校验与保存，未接入费用账本（W06）。
- 无进展阻断只记录、不自动通知；通知本身仍由调用方按控制事件发出。
- 无 provider 适配器、无原生后端、无 GPU、无 live 调用。预算仍为 0。

## 6 下一步

W05（会话 epoch 与材料交付记录）：`session.py` 与 `materialize.py`。
记录 provider、model_revision、session_id、epoch、request_id、
artifact_digest、片段范围与交付方式；区分对象在存储中、worker 可读、
已送入本次模型请求、提供商可继续的会话状态四层。
