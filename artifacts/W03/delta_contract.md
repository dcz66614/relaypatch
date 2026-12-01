# W03 差量合同（delta contract）

**完成：2026-11-22 ~12:40 GMT；状态：W03 DONE，W04 READY。**

## 1 做了什么

- `relaypatch/relaypatch/delta.py`（新建）：版本化 Delta 信封
  （`relaypatch.handoff/0.1`）与同事务比较更新应用。
  - `validate_delta()`：严格校验信封——精确键、`schema_version`、
    `base_digest` / `expected_result_digest` 摘要格式、`base_version` ≥ 0、
    `result_version` 必须等于 `base_version + 1`、操作非空且 ≤ 256、
    保护字段与操作不重名、不重复。
  - `build_delta()`：从**准确当前对象**构造信封，预期结果摘要由该对象
    算出，绝不猜测；没有 base 的调用方先用 `current_base()` 取。
  - `current_base()`：返回某状态的准确当前对象（版本、摘要、值、实测
    规范字节数），是构造差量的唯一诚实来源。
  - `apply_delta()`：一个事务内完成 base 比对、取对象、重算结果并与
    预期摘要比对、无效果拒绝、写入新工件、条件 UPDATE 状态行
    （行数 ≠ 1 即 CAS 失败回滚）。任何失败都不留部分效果。
- `relaypatch/contracts/delta.json`（新建）：Delta 记录定义；
  `relaypatch/contracts/README.md` 记录表已补一行。
- `relaypatch/tests/test_delta.py`（新建）：14 个确定性测试。
- `artifacts/W03/cas_results.json`（本包输出）：5 个实测 CAS 场景记录，
  由 `artifacts/W03/make_cas_results.py` 生成，只含实测字节数。

## 2 规则

- 仅顶层 `set` / `delete`。字段名是单个顶层键（含 `.` `[` `]` `/` 的
  一律拒绝），`set` 整体替换字段值，绝不合并进已有数组或对象——隐式
  数组编辑无法表达。
- 拒绝：保护字段（`protected_fields`，由可信宿主或任务合同声明）、
  同一字段重复操作、删除不存在的字段、空操作列表、浮点值、未知版本、
  未知字段、`result_version ≠ base_version + 1`。
- 失败区分：格式错误（`validate_delta`）与 stale base、结果摘要不符
  （`apply_delta`）是不同的 `RelayError` 文本；摘要不符是数据问题，
  不是格式问题。
- 字节只报实测：`cas_results.json` 与 `apply_delta` 返回值只含规范
  JSON 字节数与版本，**不换算 token、不换算费用**。

## 3 实测 CAS 结果（2026-11-22 ~12:40 GMT）

| 场景 | 结果 | 版本 | 字节（前 → 后） |
| --- | --- | --- | --- |
| happy_path_set_and_delete | applied | 0 → 1 | 60 → 50（-10） |
| stale_base | rejected（stale delta base） | 0 → 0 | 60 → 60 |
| replay_same_delta | rejected（stale delta base） | 0 → 1（第一次的） | 60 → 60 |
| wrong_expected_result_digest | rejected（result digest mismatch） | 0 → 0 | 60 → 60 |
| concurrent_deltas_same_base | exactly_one_applied（1 通过 / 1 拒绝） | 0 → 1 | 7 → 7 |

并发场景用两个真实 SQLite 连接、同一文件库、屏障同时启动；赢家不定，
但恰好一个通过、一个拒绝，失败方无部分效果。

## 4 验证结果

| 检查 | 结果 |
| --- | --- |
| `tasks/validate_plan.py` | PASS（28 包） |
| `python -m unittest discover -s tests -v` | **62/62 OK**（48 旧 + 14 新） |
| 并发测试单独重跑 5 次 | 5/5 OK |
| `python -m relaypatch demo` | PASS，`model_calls_performed=0` |
| `python -m relaypatch verify` | PASS，audit 3/1/2/2/9/1 |
| `reviews/evidence/check_contracts.py` | **5/5 OK** |

日志：`artifacts/W03/plan.stdout`、`core_tests.stdout/.stderr`、
`demo.stdout`、`verify.stdout`、`independent_contracts.stdout/.stderr`。

说明：`python tasks/bootstrap.py` 的 `bundle_manifest` 一步仍为 W01
记录的预期内 FAIL，原因不变——仅 `canonical.py`、`progress.json`、
`NEXT_ACTION.md` 三处哈希不符（`MANIFEST.sha256` 是交付冻结快照）。
W03 新增的 `delta.py`、`test_delta.py`、`contracts/delta.json` 不在
清单内，清单既不校验它们，也不因它们失败；`contracts/README.md`
同样不在清单内。其余五步已逐条跑过全部通过。**不改写 MANIFEST.sha256**，
详见 `artifacts/W01/schema_mapping.md` §6。

## 5 测试发现

并发测试初版失败：两个工作线程共用主线程创建的 `Store`，SQLite
连接跨线程使用报 `ProgrammingError`，两个线程静默退出、结果为空。
这是**测试写法问题，不是产品问题**：修复为每个线程自己打开连接，
与产品约束一致（连接不跨线程）。重跑 5 次全部通过。

## 6 仍未实现（留给后续工作包）

- Delta 信封尚未接入 `Runtime` / handoff 状态机（W04 的事）；`root_task_id`
  / `lineage_id` 仍无运行时强制（W04）。
- 差量只支持顶层 set/delete；嵌套路径、数组元素级编辑、跨对象差量均
  不在范围，需修订合同时另定版本。
- 无 provider 适配器、无原生后端、无 GPU、无 live 调用。预算仍为 0。

## 7 下一步

W04（控制消息与幂等状态机）：ACK / progress / heartbeat / retry_notification
为不调用模型的事件；只有合法 task-ready 转移产生执行意图；幂等键绑定
作用域与请求指纹；root_task_id 与 lineage_id 由可信宿主分配并在根任务下
持久化执行意图与预算。
