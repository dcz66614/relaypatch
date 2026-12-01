# W07 离线完整演示与可安装包

**完成：2026-11-23 ~11:30 GMT；状态：W07 DONE，W08 READY。R0 离线路径合流完成。**

## 1 做了什么

- `relaypatch/relaypatch/cli.py`（新建）：离线完整演示与命令行。
  - `demo_full()`：一条任务走完提交、交付、100 次重复 ACK、差量冲突、
    会话重启、有限补齐、验收与账本，全程确定性、无模型调用、无网络。
    用文件数据库做真实关闭重开；“结果”是精确本地投影，不冒充模型答案。
  - `main()`：`demo` / `demo-full` / `verify` 三个子命令；`demo` 与
    `verify` 的行为与原 `__main__.py` 完全一致。
  - `packaged_data()`：定位随包发布的 schema 与示例（已安装的 wheel
    在 `<venv>/share/relaypatch`，源码在项目根目录），找不到时如实
    返回空列表，不静默为空。
- `relaypatch/relaypatch/__main__.py`（改薄壳）：只转发到 `cli.main`，
  `python -m relaypatch` 与 `relaypatch` 入口行为一致。
- `relaypatch/pyproject.toml`（修改）：`[tool.setuptools.data-files]`
  把项目根目录的 `contracts/*.json`（7 个定义 + README）与
  `examples/*.json` 打进 wheel 的共享数据区。
- `relaypatch/examples/full_offline_demo.json`（新建）：`demo-full` 的
  真实输出报告。
- `relaypatch/README.md`（修改）：新增“Install & run (offline)”一节
  （wheel 构建、干净 venv 安装、三条命令、OFFLINE_VERIFIED 范围、
  Windows NOT_RUN 说明）。其余内容未动；许可证仍为交付包原定的
  Apache-2.0（未按 P 系列 MIT 规则改动，RelayPatch 非 P 系列）。
- `artifacts/W07/install_matrix.json`（本包输出）：真实安装矩阵，由
  `artifacts/W07/make_install_matrix.py` 生成。

## 2 实测全流程（2026-11-23 ~11:30 GMT）

| 步骤 | 结果 |
| --- | --- |
| submit | 状态版本 1，完整工件实测字节数记入报告 |
| duplicate_ack | 100 次 ACK → 1 个事件，状态仍 OFFERED，任务预算 used 0 |
| deliver_and_complete | 精确投影交付，收据含义 `available_not_understood`，COMPLETED、passed |
| session_restart | 关闭重开后旧 epoch 收据不可用，重新物化后再次 COMPLETED |
| bounded_repair | epoch 轮换致物化过期 → 报错 missing_required_evidence → 一次修复后 COMPLETED；缺失字段投影记为拒绝，不静默丢弃 |
| cost_ledger | 本地字节/秒实测记入；provider、模型、缓存、GPU、网络等全部 unmeasured；空 provider usage 金额为 None，不是 0 |

拒绝记录：stale_delta、stale_receiver_epoch、missing_required_evidence、
required_field_missing，共 4 条；audit 事件 15 条。

## 3 安装验证（干净 venv，零网络）

| 检查 | 结果 |
| --- | --- |
| wheel 构建（`pip wheel --no-deps --no-build-isolation`） | exit 0，`relaypatch-0.0.1-py3-none-any.whl`，62,563 字节 |
| 干净 venv 创建与 `--no-index` 安装 | exit 0 |
| `relaypatch --help` / `demo` | exit 0 |
| `relaypatch verify` / `verify --db` | exit 0，PASS |
| `relaypatch demo-full`（控制台与 `python -m relaypatch`） | exit 0，OFFLINE_VERIFIED |
| 打包数据 | contracts 7 个 + README，examples 2 个，均在 `<venv>/share/relaypatch` |
| Windows | **NOT_RUN**（本环境无 Windows 机器；命令已列出，未猜兼容） |

## 4 验证结果

| 检查 | 结果 |
| --- | --- |
| `tasks/validate_plan.py` | PASS（28 包） |
| `python -m unittest discover -s tests -v` | **116/116 OK**（112 旧 + 4 新） |
| `python -m relaypatch demo` | PASS，`model_calls_performed=0` |
| `python -m relaypatch verify` | PASS，audit 3/1/2/2/9/1 |
| `reviews/evidence/check_contracts.py` | **5/5 OK** |

日志：`artifacts/W07/plan.stdout`、`core_tests.stdout/.stderr`、
`demo.stdout`、`verify.stdout`、`independent_contracts.stdout/.stderr`、
`install_matrix.stdout`。

说明：`python tasks/bootstrap.py` 的 `bundle_manifest` 一步仍为 W01
记录的预期内 FAIL（`MANIFEST.sha256` 是交付冻结快照；原因不变，仅
`canonical.py`、`progress.json`、`NEXT_ACTION.md` 三处哈希不符）。
其余五步已逐条跑过全部通过。**不改写 MANIFEST.sha256**，详见
`artifacts/W01/schema_mapping.md` §6。

## 5 测试发现

1. **`apply_delta` 不返回 `value`**：初版 `demo_full` 用了
   `current["value"]`，实测 `KeyError`；返回值只有 `version` 与
   `digest`，改为 `store.get(digest)` 取值。教训：新代码先查被调函数
   的真实返回形状，不靠名字猜。
2. **`_project_root()` 差一层**：`parents[2]` 指到交接根目录，
   `packaged_data()` 返回空；`cli.py` 在 `<root>/relaypatch/relaypatch/`，
   应为 `parents[1]`。由 demo-full 报告的空 `packaged_data` 当场暴露。
3. **测试调用路径错**：一次从交接根目录跑 `discover -s relaypatch/tests`
   得 8 个错误，是 PYTHONPATH 不对（包不在路径上），不是产品问题；
   从 `relaypatch/` 目录跑为 116/116。核实命令的路径要写对再下结论。

## 6 仍未实现（留给后续工作包）

- R0 证据标签仅 OFFLINE_VERIFIED：无真实 provider、无原生后端、无 GPU、
  无 live 调用、无省钱证据。
- Windows 命令未验证，记 NOT_RUN；需 Sam 在 Windows 机器上跑一遍
  `install_matrix.json` 里列出的命令。
- `demo-full` 的 provider 是离线演示本身，revision 记 unknown；真实
  provider 续接是 W09 的事。

## 7 下一步

W08（能力探测与供应商合同）：`adapters/base.py` 与
`adapters/capabilities.py`，固定版本矩阵；只按官方 SDK 与实际探测标支持，
未经证实的 `accepts_token_ids` / `accepts_embeddings` / `imports_kv`
默认 false。R1 开始，需要 Sam 的供应商密钥与授权才能做真实探测；
无密钥时保留 BLOCKED_EXTERNAL，同时完成纯解析、schema 与错误映射测试。
