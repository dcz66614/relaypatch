# W01 模式映射（schema mapping）

**完成：2026-11-22 ~11:49 GMT；状态：W01 DONE，W02 READY。**

## 1 做了什么

- `relaypatch/contracts/`：五份版本化记录定义（`relaypatch.handoff/0.1`）——
  `envelope.json`、`artifact_ref.json`、`task_contract.json`、`receipt.json`、
  `capability.json`，另有 `README.md`（版本规则与映射表）与
  `test_vectors.json`（19 条跨实现向量，见 §2）。
- `relaypatch/relaypatch/canonical.py`：新增 W01 一节（`SCHEMA_VERSION` 与
  `validate_artifact_ref` / `validate_task_contract` / `validate_receipt` /
  `validate_capability` / `validate_envelope_v01`，以及纯函数
  `receipt_to_v01`、`exact_projection_contract`、`envelope_v0_to_v01`）。
  现有 `relaypatch/0` 运行时（`decode` / `canonical` / `digest` /
  `runtime.validate_envelope`）的行为未改动，只修了一个由新测试暴露的
  缺陷（见 §4）。
- `relaypatch/tests/test_contracts.py`：14 个新测试（向量 8 组 + 合同 2 +
  收据/能力 2 + 信封 2），与原有 19 项一起共 33 项。

## 2 测试向量（19 条，超出验收要求的 12 条）

`relaypatch/contracts/test_vectors.json`，预期规范字节与摘要由
`artifacts/W01/fill_vectors.py` 用标准库（`json.dumps` + `hashlib`）独立
填入，不经过 relaypatch 代码；测试里再用标准库对记录的规范字节重算
摘要，证明独立实现可以复算：

- 键顺序（两条，同一摘要 `sha256:257880e3…`）、中文与组合字符、空对象、
  空数组、`fields: null`、布尔 true 与整数 1 互异、最大安全整数、
  超限整数拒绝、重复键、浮点拒绝、33 层嵌套拒绝、未知版本、摘要与内容
  不符（篡改类错误）、未知字段、合法 ArtifactRef、合法 Receipt（全对象
  标记）、Decimal 金额 `"0.20"` → `"0.2"`。

验收三条全部满足：键重排不改摘要；任一受保护值变化改摘要（向量
wrong-hash 与 record-ok 对照）；相同文件可由独立实现复算（测试内
hashlib 重算通过）。

## 3 relaypatch/0 → relaypatch.handoff/0.1 映射

完整映射表见 `relaypatch/contracts/README.md`。要点是**显式、不完全、
失败关闭**：

- 可复制：`protocol` → `schema_version`、`handoff_id` → `event_id`、
  `task` → `task_id`、`idempotency_key`、`source`/`receiver` →
  `sender_id`/`receiver_id`、`artifact_digest` → 单元素 `artifact_refs`。
- 无来源、必须由可信宿主提供：`contract_ref`、`root_task_id`、
  `lineage_id`、`kind`、`parent_event_id`（默认 null）、`size_bytes`、
  `logical_version`、`max_repairs`（默认 2，与当前有界修复策略一致）。
- **不可转换**：v0 的 `epoch` 是 UUID 十六进制字符串，v0.1 的
  `receiver_epoch` 是整数；`envelope_v0_to_v01()` 要求宿主显式提供整数
  epoch，绝不从 v0 字符串派生。v0.1 信封绝不静默降级回 v0。
- `receipt_to_v01()` 只给存储收据补 `schema_version`，其余字段重验后原样保留；
  `exact_projection_contract()` 为当前 `exact_projection/v1` 验收器构造
  v0.1 TaskContract（预算默认 `"0"` USD、截止默认 2099-01-01，含义是
  “无真实期限、无真实支出”，不是隐藏值）。

## 4 测试暴露并修复的两个真实问题

1. **验收器名含 `/`**：`exact_projection/v1` 不符合 `identifier()` 的字符集
   （无 `/`），`validate_task_contract` 最初用 `identifier()` 校验它会
   误拒。修复：验收器名用独立模式 `[A-Za-z0-9][A-Za-z0-9_.:/-]{0,127}`。
   `contracts/task_contract.json` 的 validator 格式说明同步更新。
2. **`decode()` 吞掉重复键的具体原因**：`object_pairs_hook` 抛出的
   `RelayError("duplicate JSON key")` 在 `json.loads` 内被
   `except ValueError` 捕获，重写为泛化的 `"invalid JSON"`。修复：
   `except RelayError: raise` 优先于泛化分支；真正解析失败仍报
   `"invalid JSON"`。格式错误与数据篡改的区分因此保留：重复键是格式错误，
   摘要不符是篡改（`validate_artifact_ref_content`）。

两处修复均有回归测试（`test_contracts.py`），原有 19 项测试不受影响。

## 5 验证结果（2026-11-22 ~11:49 GMT）

| 检查 | 结果 |
| --- | --- |
| `tasks/validate_plan.py` | PASS（28 包） |
| `python -m unittest discover -s tests -v` | **33/33 OK**（19 旧 + 14 新） |
| `python -m relaypatch demo` | PASS，`model_calls_performed=0` |
| `python -m relaypatch verify` | PASS，audit 3/1/2/2/9/1 |
| `reviews/evidence/check_contracts.py` | **5/5 OK** |
| `python tasks/bootstrap.py` | **FAIL，仅 bundle_manifest 一步**（见 §6） |

日志：`artifacts/W01/plan.stdout`、`core_tests.stdout/.stderr`、
`demo.stdout`、`verify.stdout`、`independent_contracts.stdout/.stderr`。

## 6 关于 bootstrap 的 bundle_manifest FAIL（预期内，非回归）

`python tasks/bootstrap.py` 在 `bundle_manifest` 失败，3 处哈希不符，
全部是执行工作包必然产生的改动：

- `relaypatch/relaypatch/canonical.py`——W01 目标文件，本轮有意扩展；
- `tasks/progress.json`、`tasks/NEXT_ACTION.md`——W00 验收时按 AGENTS.md
  要求更新的状态文件。

`MANIFEST.sha256` 是**交付时冻结的快照**（`tools/verify_bundle.py`
文档：验证“未修改的交接包”），不是活动 invariant。任何工作包一旦改动
所列文件或更新状态，它必然变红。**不改动 MANIFEST.sha256**：改写它会
伪造交付记录，破坏 W00 的证据链。W00 的 bootstrap PASS 证据仍保留在
`artifacts/bootstrap/20261122T112800Z-aa255269/`。后续工作包应沿用本轮
做法：逐条跑 bootstrap 的其余步骤并落盘，不把 bundle_manifest 的失败
当作回归，也不把它修绿。

## 7 仍未实现（留给后续工作包）

- W01 只固定了**记录定义与校验**，没有改动存储、运行时或状态机：
  v0.1 Envelope 尚未接入 `Runtime`（W02/W04 的事）；`root_task_id` /
  `lineage_id` 仍无运行时强制；Delta 信封、受保护字段清单、有效期/TTL、
  迁移与配额仍缺（W02–W04）。
- 无 provider 适配器、无 MCP/LangGraph/A2A、无原生后端、无 GPU、无
  live 调用。预算仍为 0，mock 未用作任何验收。
- `relaypatch/IMPLEMENTATION_STATUS.md` 仍描述 W00 基线，有意不改：它是
  交付冻结文件，W01 的事实记录以本文件与测试为准。

## 8 下一步

W02（对象存储与授权作用域）：作用域、有效期、授权来自可信宿主；跨任务 /
过期 / 破坏 / 超限拒绝；tenant/task 由可信本地调用者提供，仍无认证、
多租户、签名或外部日志锚。
