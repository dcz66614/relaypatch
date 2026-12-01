# W05 会话 epoch 与材料交付记录

**完成：2026-11-22 ~17:55 GMT；状态：W05 DONE，W06 READY。**

## 1 做了什么

- `relaypatch/relaypatch/session.py`（新建）：provider 会话与交付记录。
  - `session_record()`：交付记录的纯数据构造与校验，含 provider、
    model_revision、revision_visibility、session_id、epoch、request_id、
    artifact_digest、fragments、delivery、layer、system_prompt_digest、
    template_digest。
  - `register_provider_session()` / `rotate_provider_session()`：会话注册
    幂等、改 provider 或 revision 即拒绝；epoch 轮换必须显式调用。
  - `record_delivery()` / `delivery()`：交付摘要即记录自身摘要，重复
    记录返回同一摘要；取回时验摘要完整性。
  - 修订可见性：closed revision 一律记 `unknown`，绝不从别名或日期猜
    权重 hash；`provider_reported` 必须给出具体 revision。
  - 建表逐条 `execute()`，不用 `executescript`（W04 教训：隐式 COMMIT
    会破坏调用方事务）。
- `relaypatch/relaypatch/materialize.py`（新建）：请求级交付，建在
  W00 的 `Store.materialize()` 之上。
  - `require_content()`：只有 hash 的接收方不能交付，必须先取实际内容。
  - `deliver()`：先证存储层，再物化（收据含义仍为
    `available_not_understood`），再记录提交层；`not_provided` 只记
    物化层；`cache_hit` 与 `not_provided` 是两种不同交付方式。
  - `fragments_for()`：每个片段是 canonical 投影字节里的实测字节范围
    （`"field":value` 子串定位）；完整对象回退为单个 `[0, size]` 片段。
  - `revalidate()`：provider、模型 revision、系统提示、模板、epoch、
    工件任一变化即不可复用，必须重新注入；它从不授权“已送过就跳过”。
  - `lifecycle_matrix()`：四层证据矩阵，每层都是从存储实测的事实。
- `relaypatch/tests/test_materialize.py`（新建）：12 个确定性测试。
- `artifacts/W05/lifecycle_matrix.json`（本包输出）：实测生命周期矩阵，
  由 `artifacts/W05/make_lifecycle_matrix.py` 生成。

## 2 实测矩阵（2026-11-22 ~17:55 GMT）

| 场景 | 结果 |
| --- | --- |
| 只有 hash 的接收方 | 四层全 False；交付被拒（“fetch the actual content”） |
| 精确投影交付 | 片段 `[1, 20]` 与 `[21, 40]`（实测字节范围）；收据含义 `available_not_understood`；四层全 True |
| 缓存命中 vs 未传入 | cache_hit 记 submitted 层，not_provided 记 materialized 层，两种方式分开记录 |
| 257 字段对象 | 精确投影被拒（“at most 256 names”）；完整对象回退成功，单个片段 `[0, 4003]` |
| 重验证 | 同上下文 reusable；系统提示变了、epoch 轮换了均不可复用 |
| 重启 | 交付与矩阵重开后仍可验证，四层全 True |

## 3 验证结果

| 检查 | 结果 |
| --- | --- |
| `tasks/validate_plan.py` | PASS（28 包） |
| `python -m unittest discover -s tests -v` | **98/98 OK**（86 旧 + 12 新） |
| `python -m relaypatch demo` | PASS，`model_calls_performed=0` |
| `python -m relaypatch verify` | PASS，audit 3/1/2/2/9/1 |
| `reviews/evidence/check_contracts.py` | **5/5 OK** |

日志：`artifacts/W05/plan.stdout`、`core_tests.stdout/.stderr`、
`demo.stdout`、`verify.stdout`、`independent_contracts.stdout/.stderr`。
原独立 257 字段回归（C02）仍在全量测试中通过，未动。

说明：`python tasks/bootstrap.py` 的 `bundle_manifest` 一步仍为 W01
记录的预期内 FAIL（`MANIFEST.sha256` 是交付冻结快照；原因不变，仅
`canonical.py`、`progress.json`、`NEXT_ACTION.md` 三处哈希不符）。
其余五步已逐条跑过全部通过。**不改写 MANIFEST.sha256**，详见
`artifacts/W01/schema_mapping.md` §6。

## 4 仍未实现（留给后续工作包）

- 交付记录只证明材料曾经送入某请求，不证明模型理解或记住了它；
  收据含义 `available_not_understood` 是有意的上限。
- provider 会话的 `continuable` 层只表示 provider 报告了可续接的
  session 与 revision，未做真实 provider 续接调用（那是 W09 的事）。
- 截断（truncation）场景未做真实 provider 截断：重验证覆盖了“内容
  变化后旧记录不可复用”，但 provider 侧的截断行为需 W09 真实适配器
  才能测。
- 无 provider 适配器、无原生后端、无 GPU、无 live 调用。预算仍为 0。

## 5 下一步

W06（费用账本与拒绝未知成本）：`usage.py` 与 `tests/test_usage.py`。
Decimal 记货币；原始 usage 不改写保存；数量与金额分标来源；
缺失价格时总额 unknown 或 partial，绝不用字符数除以四填 actual。
