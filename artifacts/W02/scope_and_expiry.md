# W02 作用域与有效期（scope and expiry）

**完成：2026-11-22 ~11:59 GMT；状态：W02 DONE，W03 READY。**

## 1 做了什么

- `relaypatch/relaypatch/store.py`：artifacts 表新增 `media_type` /
  `size_bytes` / `expires_at` / `logical_version` 四列（新库直接建表，
  W02 之前建的库由 `_migrate_artifacts()` 补列并按 `length(payload)` 回填
  字节数）；新增 `Scope` 与 `ScopedStore`（作用域由可信宿主创建一次，
  调用时不再逐次传 tenant/task）；新增 `put_with_meta`（返回经 W01
  校验的 v0.1 ArtifactRef）、`get_with_meta`、`scope_info`、
  `purge_expired`；构造参数 `max_artifacts_per_scope`（默认 4096）与
  `max_scope_bytes`（默认 64 MiB）。
- `relaypatch/tests/test_store.py`：15 个新测试，全量 **48/48 通过**
  （33 旧 + 15 新）。

## 2 规则（设计决策，均为工程默认值而非规格值）

- **授权来源**：作用域只能由可信宿主创建（`Scope(tenant, task)`，
  标识符校验一次）。模型内容里的 tenant/task 字段没有任何入口：
  `ScopedStore` 的方法根本不接受 tenant/task 参数；`Store` 的旧方法仍
  接受字符串，但每次读取都按 (tenant, task, digest) 三元组查库，跨作用域
  即不可见。Runtime 尚未改用 `ScopedStore` 绑定——那是 W04 的接线工作，
  本包只提供机制。
- **读取时重验**：`get()` 每次校验作用域、摘要格式、过期、摘要与规范字节
  一致、存储的媒体类型格式与字节数与实际 payload 一致。任一项不符即报
  结构化 `RelayError`（`"artifact unavailable in this scope"` /
  `"artifact expired"` / `"artifact integrity failure"` /
  `"artifact metadata mismatch"`），不返回损坏内容。
- **有效期是读取门，不是写入门**：`put_with_meta(expires_at=0)` 可以存
  一个已经过期的对象；`_put` 的写入后校验直接读行，不走 `get()`，避免
  过期在写入时就炸掉。过期只在读取时拒绝。
- **过期是单向门**：同一 (scope, digest) 的记录只有一行；重复 put 同一内容
  返回同一引用，不更新已存的 `expires_at`，过期记录不会被静默复活。需要
  再次使用该内容，宿主应在新作用域或新内容下重建。
- **失效只影响有关任务**：`purge_expired()` 只删本作用域内已过期且未被
  state 或 receipt 引用的对象；被引用的过期对象保留（审计链不断），
  其他作用域完全不受影响。`audit_artifacts()` 对过期对象报结构化错误，
  不静默跳过。
- **超限**：单对象 1 MiB（`canonical.MAX_BYTES`，原有限制）；每作用域
  最多 4096 个对象、共 64 MiB。重复 put 不重复计费。配额检查与插入在同一
  事务内完成。
- **内容是数据**：没有任何 URL 抓取、pickle、eval/exec。测试含源码扫描
  （`store.py` 不含 pickle/urllib/requests/socket/subprocess/eval/exec/
  os.system）与行为测试（URL 字符串原样存取）。

## 3 测试暴露并修复的真实问题

`_put` 的写入后校验原先调用 `self.get()`：`get()` 新增过期门之后，
存一个已过期对象会在写入时就报 `"artifact expired"`。测试抓到后修复：
写入校验改为直接读存储行比对摘要与规范字节（见 §2“有效期是读取门”）。
另有一处测试预期写错后纠正：重复 put 过期对象不抛错、但也不复活记录，
测试改为断言“返回同一引用且读取仍报过期”。

## 4 验证结果（2026-11-22 ~11:59 GMT）

| 检查 | 结果 |
| --- | --- |
| `tasks/validate_plan.py` | PASS（28 包） |
| `python -m unittest discover -s tests -v` | **48/48 OK**（33 旧 + 15 新） |
| `python -m relaypatch demo` | PASS，`model_calls_performed=0` |
| `python -m relaypatch verify` | PASS，audit 3/1/2/2/9/1 |
| `reviews/evidence/check_contracts.py` | **5/5 OK** |
| `python tasks/bootstrap.py` | 仅 `bundle_manifest` 预期内 FAIL（见 §5） |

日志：`artifacts/W02/plan.stdout`、`core_tests.stdout/.stderr`、
`demo.stdout`、`verify.stdout`、`independent_contracts.stdout/.stderr`。

## 5 关于 bundle_manifest（预期内，与 W01 同理）

交付清单 `MANIFEST.sha256` 是冻结快照；W02 改了所列的 `store.py`
（及 `tests/test_store.py` 是否在列以清单为准），W00/W01 已改状态文件，
`bundle_manifest` 必然 FAIL。**不改写清单**。其余五步逐条跑过全部通过，
见 §4。

## 6 仍未实现（留给后续工作包）

- Runtime 尚未改用 `Scope`/`ScopedStore`；tenant/task 仍由 Runtime
  每次调用传入（W04 接线）。
- 无认证、多租户、签名或外部日志锚；单用户本地范围，不宣称网络多租户认证。
- Delta 信封、受保护字段、root_task_id/lineage_id 强制仍缺（W03/W04）。
- 无 provider、GPU、live 调用；预算仍为 0。

## 7 下一步

W03（精确差量与版本冲突）：新建 `delta.py` 与 `tests/test_delta.py`；
差量含 base_digest/base_version/expected_result_digest 及版本；仅顶层
set/delete；拒绝保护字段、重复操作、无效删除与隐式数组编辑；同事务
比较更新；stale/乱序/重放/真实并发冲突不能部分生效。
