# W06 费用账本与未知成本

**完成：2026-11-22 ~18:00 GMT；状态：W06 DONE，W07 READY。**

## 1 做了什么

- `relaypatch/relaypatch/usage.py`（新建）：供应商 usage 归一化、价格表、
  费用预留与结算、GPU 记账。全部 Decimal 字符串，不用 float。
  - `validate_price_table()`：价格表必须带 provider、model、currency、
    生效日期、来源和单位；费率全是 Decimal 字符串。来源是 URL 或文档
    引用，允许斜杠（不是 identifier）。
  - `normalize_usage()`：原始 usage 原样保留；标准化字段另标来源与口径。
    缓存口径与推理口径各自独立、按厂商分别换算：input 已含缓存时
    `uncached = total - cached`，否则 `uncached = total`；output 已含
    推理时不再重复相加。缺失计数即 `missing`，数量全为 None。
  - `price_usage()`：数量缺失、价格缺失、费率缺失时金额为 None，绝不
    填 0；金额来源随金额一起携带，`list_price_estimate` 永远是估算。
  - `estimate_tokens_from_chars()`：字符数估算的数量来源是 `missing`，
    方法标明 `chars_div_4_estimate`，成不了 provider usage。
  - `as_invoice()`：只有 money_origin 为 `invoice` 的金额才能当发票。
  - `reserve()` / `settle()` / `held()`：请求前按最坏成本预留；结算
    幂等（同 actual 复写、不同 actual 冲突）；实际超出预留即拒绝；
    超时、结果未知时不写任何条目、不释放任何额度，预留全额保留，
    之后仍可按实际结算。
  - `hosted_gpu_cost()`：托管报价已含算力，不另计 GPU（金额 None，
    附原因）；`self_hosted_gpu_cost()`：自托管分列 GPU 实际秒数、租用
    时长与费率分摊三项，不合并成一个数。
- `relaypatch/tests/test_usage.py`（新建）：14 个确定性测试。
- `artifacts/W06/usage_mapping_contract.json`（本包输出）：厂商口径映射
  与实测结果，由 `artifacts/W06/make_usage_contract.py` 生成。

## 2 实测结果（2026-11-22 ~18:00 GMT）

| 场景 | 结果 |
| --- | --- |
| 厂商 A（input 含缓存、output 含推理） | uncached 600、billable 100，金额 0.001 |
| 厂商 B（缓存与推理各自独立） | uncached 1000、billable 150，金额 0.0015 |
| 同一份原始 usage，不同口径 | 金额不同（0.001 vs 0.0015），证明没有用同一公式重复计数 |
| Decimal 精确性 | 100000 input + 100000 output 计得 0.3（不是 float 的 0.30000000000000004） |
| 缺失 usage | 数量来源 missing、金额 None、金额来源 missing，不是 0 |
| 字符估算 | 400 字符 → 100 token，数量来源 missing；按价目表计价仍为 None |
| 标价当发票 | 被拒（“amount is not an invoice amount”）；invoice 来源才能取 |
| 预留生命周期 | 预留 10 → 超时未知仍保留 10 → 实际 6 结算，释放 4，保留 0 |
| 报告 | complete_total 为 None（存在 estimate）；estimate 小计 10 |
| GPU | 托管金额 None（已含在报价里）；自托管 120 秒 / 租用 300 秒 / 分摊 0.06 |

## 3 验证结果

| 检查 | 结果 |
| --- | --- |
| `tasks/validate_plan.py` | PASS（28 包） |
| `python -m unittest discover -s tests -v` | **112/112 OK**（98 旧 + 14 新） |
| `python -m relaypatch demo` | PASS，`model_calls_performed=0` |
| `python -m relaypatch verify` | PASS，audit 3/1/2/2/9/1 |
| `reviews/evidence/check_contracts.py` | **5/5 OK** |

日志：`artifacts/W06/plan.stdout`、`core_tests.stdout/.stderr`、
`demo.stdout`、`verify.stdout`、`independent_contracts.stdout/.stderr`。

说明：`python tasks/bootstrap.py` 的 `bundle_manifest` 一步仍为 W01
记录的预期内 FAIL（`MANIFEST.sha256` 是交付冻结快照；原因不变，仅
`canonical.py`、`progress.json`、`NEXT_ACTION.md` 三处哈希不符）。
其余五步已逐条跑过全部通过。**不改写 MANIFEST.sha256**，详见
`artifacts/W01/schema_mapping.md` §6。

## 4 测试发现

1. **价格表来源不是 identifier**：`validate_price_table()` 初版对
   `source` 用 `identifier()` 校验，URL 里的 `/` 通不过，全量测试
   7 个错误。修复：来源按有界单行引用字符串校验（≤512 字符、无空白），
   生效日期按 `YYYY-MM-DD` 校验；provider/model/currency/unit 仍用
   identifier。教训：校验要按字段的真实形态选，不是一律 identifier。

## 5 仍未实现（留给后续工作包）

- 价格表是本地写死的示例表，未接真实供应商报价（那是 W09 的事）；
  金额来源 `invoice` 目前只能由调用方在拿到外部账单时传入，W06 不
  生成发票。
- 预留与结算只记 USD 条目；多币种汇总需后续工作包。
- 无 provider 适配器、无原生后端、无 GPU、无 live 调用。预算仍为 0。

## 6 下一步

W07（离线完整演示与发布包）：`cli.py`、`examples/`、README 与 wheel
配置。演示一条完整任务：提交、交付、重复 ACK、差量冲突、会话重启、
补齐、验收与收据；干净环境从 wheel 安装后帮助、demo 与验证命令全部
可运行。
