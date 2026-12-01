# RelayPatch R2 补审包证据 (b) —— 完整源码、测试、工作包定义、wheel 及本轮发行 manifest

- 证据员：A（离线文件工作；零模型调用；未发浏览器任务；未碰 ChatGPT；未改任何冻结文件；未写 `progress.json` / `review_package.md` / `MEMORY.md`）
- 工作根目录：`~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`（下文相对路径均以此为根）
- 取证时间：2026-11-28 ~21:22–21:35 GMT（UTC；磁盘 `mtime` 一律按 UTC 列出）
- 方法：全部数字均为本次从磁盘实测（`find` / `stat` / `sha256sum` / `hashlib` / `python3 tools/verify_bundle.py` / `python3 -m unittest discover`），不只信报告文字；报告文字与磁盘不符处以磁盘为准，见 §7。

## 1. 整个 handoff 树的 inventory

### 1.1 总数（快照口径）

| 口径 | 文件数 | 总字节 |
|---|---|---|
| 磁盘全部常规文件（`find -type f`） | 6,376 | 1,511,993,742 |
| 其中：纳入统计范围（in-scope，见排除规则） | 497 | 277,397,410 |
| 其中：排除目录 / 二进制后缀（§1.3） | 5,879 | 376,833,653 |
| 其中：`*.jsonl` 大文件（单列，§1.4） | 3 | 857,788,299 |
| 另：符号链接（不计入上表文件数） | 4 | — |

核对：497 + 5,879 + 3 = 6,379，比 `find -type f` 的 6,376 多 3——因为 `.venv-probe/bin/` 下 3 个指向 Python 解释器的符号链接被 `rglob(is_file())` 跟随计入、而 `find -type f` 不计符号链接；扣除这 3 个即 6,376，一致。另一符号链接 `relaypatch/.venv-probe/lib64` 指向目录，不计入文件数。

**快照说明（重要）：** 本次取证期间 `artifacts/R2/` 正在被父 agent / 其他证据员并发写入。我的两次 inventory 实测之间，R2 从 1 个文件（`recompute_p2.py`，6,197 B，21:22）长到 4 个文件（+ `p2_recheck.json`、`sensitivity.json`、`sensitivity.py`，合计 31,817 B，21:22–21:26）。上表第二次数值（497 文件 / 277,397,410 B）以第二次实测为准；第一次实测为 493 文件 / 277,365,593 B，差值恰为 R2 新增的 4 文件 / 31,817 B。本证据文件自身（`artifacts/R2/evidence_b_manifest.md`、`evidence_c_prereg_timeline.md`）在 inventory 实测之后才写入，不在上表数字内。

排除规则（按任务书）：`.venv-probe/`、`relaypatch/build/`、`relaypatch/dist/`、`relaypatch.egg-info/`、`__pycache__/`、`*.pyc`、`*.sqlite3`、`*.db`，以及 `*.jsonl` 大文件单列。

### 1.2 In-scope 分目录明细

| 目录 | 文件数 | 字节 |
|---|---|---|
| 根目录文件（含 `MANIFEST.sha256` 等 15 个） | 15 | 275,131 |
| `artifacts/R1/` | 3 | 23,490 |
| `artifacts/R2/`（快照时 4 个文件；不含本证据文件） | 4 | 31,817 |
| `artifacts/W00/` | 2 | 9,281 |
| `artifacts/W01/` | 12 | 21,306 |
| `artifacts/W02/` | 11 | 19,928 |
| `artifacts/W03/` | 13 | 30,197 |
| `artifacts/W04/` | 13 | 34,560 |
| `artifacts/W05/` | 13 | 36,191 |
| `artifacts/W06/` | 13 | 37,239 |
| `artifacts/W07/` | 15 | 69,027 |
| `artifacts/W08/` | 16 | 55,484 |
| `artifacts/W09/` | 17 | 63,074 |
| `artifacts/W10/` | 17 | 60,031 |
| `artifacts/W11/` | 17 | 59,033 |
| `artifacts/W12/` | 140 | 275,252,149 |
| `artifacts/W13/` | 14 | 96,115 |
| `artifacts/W14/` | 15 | 164,298 |
| `artifacts/bootstrap/` | 17 | 19,860 |
| `launch/` | 2 | 10,949 |
| `relaypatch/`（源码、测试、bench、contracts、examples、validation；不含排除目录） | 72 | 610,666 |
| `reviews/` | 23 | 55,261 |
| `sources/` | 8 | 185,870 |
| `tasks/` | 7 | 126,024 |
| `tools/` | 3 | 21,101 |
| `validation/` | 15 | 29,328 |
| **合计** | **497** | **277,397,410** |

In-scope 字节数的 99% 以上集中在 `artifacts/W12/`（275,252,149 B）。W12 内最大的 in-scope 单文件（均非 `*.jsonl`，故计入 in-scope）：

| 文件 | 字节 |
|---|---|
| `artifacts/W12/live3_run.stdout` | 128,231,382 |
| `artifacts/W12/live2_openai_smoke.stdout` | 68,411,821 |
| `artifacts/W12/live2_resume_smoke.stdout` | 41,150,167 |
| `artifacts/W12/results/live2_run.json` | 15,823,120 |
| `artifacts/W12/live2_tasks.json` | 6,177,232 |
| `artifacts/W12/results/live3_run.json` | 5,743,514 |
| `artifacts/W12/results/live_run.json` | 3,037,265 |

### 1.3 排除部分明细

| 排除项 | 文件数 | 字节 | 备注 |
|---|---|---|---|
| `relaypatch/.venv-probe/` | 5,793 | 69,608,867 | 探针虚拟环境（含 openai SDK 等已装包） |
| `relaypatch/build/` | 24 | 263,553 | wheel 构建中间产物 |
| `relaypatch/dist/` | 1 | 103,662 | 即 §2 的 wheel（此处按规则排除，见 §2 另行实测） |
| `relaypatch/relaypatch.egg-info/` | 5 | 1,727 | |
| `*.pyc`（全树合计；绝大部分位于 `.venv-probe/` 与各 `__pycache__/` 内，与上列目录重叠，不另加总） | 2,882 | 19,835,634 | 与目录排除重叠，仅作规模说明 |
| `__pycache__/` 目录（除 `.venv-probe/` 内者外） | — | — | `artifacts/W12/__pycache__/` 5 文件 / 261,401 B；`relaypatch/bench/__pycache__/`、`relaypatch/relaypatch/__pycache__/`（16 文件）、`relaypatch/relaypatch/adapters/__pycache__/`、`relaypatch/relaypatch/verification/__pycache__/`、`relaypatch/tests/__pycache__/`（16 文件）及 `tests/integration/__pycache__/` |
| `*.sqlite3` | 5 | 329,984,048 | 见下表 |
| `*.db` | 0 | 0 | 全树无此后缀文件 |
| 小计（目录/后缀排除，按 `rglob` 去重后） | 5,879 | 376,833,653 | |

`*.sqlite3` 5 个文件：

| 文件 | 字节 |
|---|---|
| `artifacts/W09/probe_costs.sqlite3` | 94,208 |
| `artifacts/W09/probe_costs_6luna.sqlite3` | 94,208 |
| `artifacts/W12/live_costs.sqlite3` | 1,421,312 |
| `artifacts/W12/live2_costs.sqlite3` | 121,614,336 |
| `artifacts/W12/live3_costs.sqlite3` | 206,761,984 |

注意：`live2_costs.sqlite3-wal`（4,140,632 B）、`live2_costs.sqlite3-shm`（32,768 B）、`live3_costs.sqlite3-shm`（32,768 B）、`live3_costs.sqlite3-wal`（0 B）四个文件的后缀是 `.sqlite3-wal` / `.sqlite3-shm`，不在排除后缀清单内，故按字面规则计入了 in-scope 总数；如按“账本文件”实质口径应另行剔除 4,206,168 B。

### 1.4 `*.jsonl` 大文件（单列）

| 文件 | 字节 | 行数（实测 `wc -l`） |
|---|---|---|
| `artifacts/W12/results/live_runs.jsonl`（live1） | 2,420,410 | 1,008 |
| `artifacts/W12/results/live2_runs.jsonl` | 218,968,874 | 90,866 |
| `artifacts/W12/results/live3_runs.jsonl` | 636,399,015 | 244,980 |
| 合计 | 857,788,299 | 336,854 |

### 1.5 `relaypatch/` 源码树（in-scope 部分）

- `relaypatch/relaypatch/`：24 个 `.py` 文件，263,553 B（含 `adapters/` 5 个、`verification/` 3 个；`canonical.py` 16,046 B、`runtime.py` 20,837 B、`store.py` 22,643 B、`report.py` 39,047 B 等）。
- `relaypatch/tests/`：18 个文件，188,691 B（`test_core.py`、`test_control.py`、`test_recovery.py`、`test_bench.py`、`test_bench_live2.py`、`test_live.py`、`test_report.py` 等 17 个测试模块 + `integration/test_live_probe.py` + `integration/__init__.py`）。
- `relaypatch/bench/`：7 个文件，65,358 B（`tasks.py`、`compare.py`、`live.py`、`control_ops.py`、`baselines/strategies.py` 等）。
- `relaypatch/contracts/`：8 个文件，20,802 B（7 个 JSON schema + `README.md` + `test_vectors.json`）。
- `relaypatch/examples/`：3 个文件，31,408 B（`full_offline_demo.json`、`offline_demo.json`、`report.html`）。
- `relaypatch/validation/`：7 个文件，11,859 B。
- 另有根级 `relaypatch/pyproject.toml`（1,010 B）、`relaypatch/README.md`、`relaypatch/IMPLEMENTATION_STATUS.md`、`relaypatch/LICENSE`（11,358 B）、`relaypatch/.gitignore`（83 B）。

## 2. W14 发行候选 wheel

| 项目 | 实测值 |
|---|---|
| 路径 | `artifacts/W14/release_candidate/relaypatch-0.0.1-py3-none-any.whl` |
| 字节数 | **103,662 B**（与任务书预期一致） |
| sha256 | **`a0c54013acdacfb751514810aa3f9ce5f278269e0ec502b60362f0366b46a825`**（与任务书预期 `a0c54013acdacfb7…` 一致，全值如上） |
| 磁盘 mtime（UTC） | 2026-11-28T20:45:58Z |

交叉核对：

- `relaypatch/dist/relaypatch-0.0.1-py3-none-any.whl`：同为 103,662 B，sha256 同为 `a0c54013acdacfb751514810aa3f9ce5f278269e0ec502b60362f0366b46a825`，mtime 同为 2026-11-28T20:45:58Z——发行候选 wheel 与 `dist/` 构建产物字节一致。
- `artifacts/W14/release_candidate/install_matrix.json` 内记录的 wheel hash 与字节数与实测完全一致（`sha256: a0c54013…`，`bytes: 103662`）；其 `rebuild_wheel` 步骤亦记录同一 hash。
- 同文件还记录了一个“previous_dist_wheel”：`dist/relaypatch-0.0.1-py3-none-any.whl`，sha256 `77b61f4919371f83633d3589e03602f22d87eb3b3029c5fde208e518f78085a5`，同为 103,662 B——即本次重建前的旧 wheel hash，字节数相同、内容不同（仅作记录，未在磁盘上保留旧文件以供复核）。
- `artifacts/W14/accept_release_candidate.stdout` 末尾：`ALL RC CHECKS PASSED`。

## 3. MANIFEST.sha256 校验

### 3.1 校验执行

`tasks/bootstrap.py` 第 31–32 行规定：如根目录存在 `MANIFEST.sha256`，bootstrap 的第一步 `bundle_manifest` 即运行 `tools/verify_bundle.py`。本次直接运行了同一校验脚本（未运行完整 `tasks/bootstrap.py`，因其会向树内写出新的 `validation/bootstrap_initial/` 运行输出；校验本身与 bootstrap 调用的完全相同）：

```
$ python3 tools/verify_bundle.py
{ "status": "FAIL", "files_checked": 95,
  "scope": "declared delivery files; not a digital signature",
  "errors": [ ... 11 条 hash mismatch ... ] }
```

退出码 2。`MANIFEST.sha256` 本身共 95 条记录（`verify_bundle.py` 计 `files_checked: 95`），校验器逐条核对磁盘文件 hash。

### 3.2 Mismatch 清单（实测 **11 个**，不是任务书预期的 10 个——见 §7 差异 #1）

| # | 文件 | MANIFEST 记录 hash | 磁盘实测 hash |
|---|---|---|---|
| 1 | `relaypatch/.gitignore` | `e24579a88a2dd54463b897e406dd4b1113d1c836a800db5f3b83059095a41352` | `30903bda33141917855e22d2ce834d9abb9ed1385f78a7cc60b00c5b6da27d30` |
| 2 | `relaypatch/README.md` | `95b73ee3bd013713025b2fc9ae888ba1d415ab39919e625c0ec7b606632393b3` | `ef436e7a1bf11c43c34bb95ea2d86ff585c9ac196fc4efb1b8371315ab4f05e0` |
| 3 | `relaypatch/dist/relaypatch-0.0.1-py3-none-any.whl` | `6de67301ce606fe626e84485a55d9fb904e16741cbe78d9c5c4f4c04c69cdc2a` | `a0c54013acdacfb751514810aa3f9ce5f278269e0ec502b60362f0366b46a825` |
| 4 | `relaypatch/pyproject.toml` | `e530a36425cfd58346b5791156805a155ffa8cc9e40101f0c4457f39291a44f2` | `5420f6693cc6ed92fd7c61eb0778cf9a380a3bad1840f3b4dc0d356edb4bad2b` |
| 5 | `relaypatch/relaypatch/__main__.py` | `b688ca57156975e603f6eb342bd9e3052d59be86ca54e82c1604006aa832e136` | `2c8cc4891e89441df283c91c563cb76ead8239d8c6f21765d0dcc0b2cfd29c38` |
| 6 | `relaypatch/relaypatch/canonical.py` | `4e61233f9d6b757b958a43881f54edfc7f860fba2c1fd63a61d3f15487ef22cc` | `dee0cd8561ad73381010de40bf1bb2c278506ffc0bf5a27ce4fa2bb6da9e1cfb` |
| 7 | `relaypatch/relaypatch/runtime.py` | `a1da5804d5180b5c6d3e391bdfa96b09d178130ddd05b18641d59fae437e3db9` | `d7fb27c39b5b49db8f0f1a1218e91126a2a17bc70b23e8b15dd156c09a877079` |
| 8 | `relaypatch/relaypatch/store.py` | `08ba29d3532a8546810cefc66be26be5bda429dcda83800e9e4bbf85be4fa030` | `95b53ac81b92f82e7742f7092e15990547f507a5af66ba3ea636f887d243b5ef` |
| 9 | `relaypatch/validation/package-check.json` | `fd3f03ec1e9b643cc54715a231079c8803dd2e00f3fb18ae5848d00c87f38a48` | `d12a8f388de60e644e042dae52e78634fb4dbab564449d76f4fa81a119c9a375` |
| 10 | `tasks/NEXT_ACTION.md` | `09f2fb450e4ee595ca203e38e6fb82c3b2fec0850850859e19173ab0e2e2d407` | `916df708fbe588deaec53cc2de8f3e08cffe5a39b04caeaf7348ffdc1823bc8b` |
| 11 | `tasks/progress.json` | `aeed0e486ff6abfbd8b93af210b15cc31007eabf09760046308ec59fdad48b4c` | `3038d414f524bc0686e04874f28c76c590891aaf59468938a98b2e2671011ea1` |

其余 84 / 95 条记录与磁盘一致，无缺失文件、无非法路径、无重复记录（校验器未报 `missing` / `invalid` 类错误）。

### 3.3 MANIFEST 的性质：交付冻结快照，不得改写

- `MANIFEST.sha256` 磁盘 mtime：**2026-11-21T15:24:42Z**（W00 冻结时写入，此后未再改动；9,604 B，95 条）。
- 它是 W00 起步包的交付冻结快照：记录的是 2026-11-21 交接时的文件 hash。W00 之后 W01–W14 的全部工作必然改动其中部分文件，因此 mismatch 自 W00 起就是预期内情况，不是损坏证据。
- 11 个 mismatch 的构成支持这一解释：8 个是 W01–W14 实现产物的正常演进（`.gitignore`、`README.md`、`pyproject.toml`、`__main__.py`、`canonical.py`、`runtime.py`、`store.py`、`package-check.json`）；1 个是 W07/W14 重建的 wheel（旧 hash `6de67301…` → 新 hash `a0c54013…`）；2 个是持续更新的跟踪文件（`NEXT_ACTION.md`、`progress.json`，mtime 均为 2026-11-28T20:50:08Z）。
- 本次取证未改写 `MANIFEST.sha256`；任何“修复” mismatch 的正确做法都是新版本重新冻结并生成新 manifest，而不是就地改写本文件。

## 4. `release_candidate/` 目录内容清单

目录：`artifacts/W14/release_candidate/`，共 6 个文件（另见 W14 目录级文件：`accept_release_candidate.py` 16,149 B、`release_candidate.md` 3,183 B、`release_decision.md` 5,189 B、`capability_matrix.json` 5,685 B、`make_capability_matrix.py` 5,444 B、`run_rc_live_probe.py` 8,907 B、`run_rc_negative_cases.py` 6,716 B 及验收日志）。

| 文件 | 字节 | sha256 | 用途（据文件内容） |
|---|---|---|---|
| `relaypatch-0.0.1-py3-none-any.whl` | 103,662 | `a0c54013acdacfb751514810aa3f9ce5f278269e0ec502b60362f0366b46a825` | 发行候选 wheel 本体（见 §2） |
| `config_check.json` | 305 | `3ed9fe4cc1e380c6c165ef46a2ada083e3512343d81df75b96d8c4002cc916d3` | 对 `tasks/config.example.json` 的 8 项检查（schema、live 预算为零、单次上限为零、GPU 为零、不外发、遥测关闭、Decimal 预算），`all_passed: true` |
| `install_matrix.json` | 2,464 | `207c9c9c48f8c96ec1c05bde97c1a344f547a335161b315d8301effa2b4a6aa4` | 干净 venv 安装矩阵：13 个步骤全部通过（含重建 wheel、干净安装、console 入口、`installed_demo` / `installed_demo_full`（`OFFLINE_VERIFIED`）、`installed_verify`、README hook、7 contracts + 3 examples 打包、核心负例、配置校验、无省钱宣称、双供应商 live 端到端）；记录 wheel 与旧 wheel hash；`all_passed: true` |
| `live_probe_evidence.json` | 1,541 | `cb32ed5fa68329f11a81053d96bc114d12cf1949412dc54b82c4e3b824004ee4` | 双供应商 live 探针证据：openai `gpt-6-luna` 与 deepseek `deepseek-flash` 各一 calls，verifier 与 ticket 均通过，认证错误探针通过；预算上限 $0.01，合计定价 $0.0001198，发票未知 |
| `negative_cases.json` | 1,267 | `e16172717a9e8d39687ff44e7860776409329e614df8cd38320cbe1af5da2fa1` | 10 个核心负例（缺 model、未知 provider、401 不重试、429 限流重试、stale delta、重复 ACK 幂等、错误答案 fail-closed、stale epoch、未知 revision 保持 unknown、native 未实现），全部通过 |
| `savings_sweep.json` | 2,152 | `68265e3f6c1318604223c9a75feef4432b8536c46a20a2b2ab704cdd8b945d76` | 省钱宣称扫描：0 个意外命中，复核 9 行诚实表述（如 “No savings conclusion: B5 RelayPatch costs 2.07x B1 in total”），`all_passed: true` |

6 文件合计 110,391 B。目录 mtime：文件写入于 2026-11-28 20:45–20:47 UTC。

## 5. `tasks/work_packages.json` 摘要

- 文件：`tasks/work_packages.json`，53,596 B，磁盘 mtime 2026-11-21T15:23:10Z（与 `MANIFEST.sha256` 同日冻结；其 hash 在 MANIFEST 中记录且本次校验一致，未被改动）。
- `schema_version`: `relaypatch.work_packages/1`；`generated_on`: `2026-11-21`；`plan_source`: `02_EXECUTION_PLAN.md`；`task_status_source`: `tasks/progress.json`。
- 任务总数：**28 个（W00–W27）**。本轮 R1 范围为 W00–W14；W15–W27 为后续阶段（R2/R3/R4/QUALITY/GROWTH/DECISION），定义已冻结但尚未执行。
- 依赖语义（原文）：“dependencies为整包完成的硬依赖；preparatory_actions可在依赖等待时独立执行并保留证据，但不解除依赖、不将整包标DONE。”
- 证据等级：`OFFLINE_VERIFIED` / `LIVE_VERIFIED` / `RESEARCH_VALIDATED`。
- 角色：`execution_lead`、`implementation`、`evaluation`、`research`、`independent_review`、`release`、`documentation`。
- 注意：`work_packages.json` 本身不含 `status` 字段（各任务无状态）；状态另存于 `tasks/progress.json`。据 `progress.json`（`generated_on` 2026-11-28T20:50:08Z，`overall_status: W14_DONE`）：**W00–W14 全部 `DONE`，W15–W27 全部 `WAITING_DEPENDENCY`**。

### 5.1 W00–W14 定义、依赖、验收要点

| ID | 标题 | 阶段 | 负责人 | 硬依赖 | 验收要点（原文摘要） |
|---|---|---|---|---|---|
| W00 | 核对起步包与基线 | R0 | execution_lead | — | 从交接根目录跑 `python tasks/bootstrap.py` 并保存真实退出码与日志；读实现与目标差异，不把 starter 测试通过算作 W01–W27 完成；核验包摘要并冻结本地源码 hash；明确 Python/OS 实测范围、无模型/GPU 调用事实、下一可执行工作 |
| W01 | 固定数据规范与测试向量 | R0 | implementation | W00 | 版本化 Envelope、ArtifactRef、TaskContract、Receipt、Capability 与未知字段策略；明确 starter 到目标 schema 的转换；≥12 条跨实现测试向量（拒绝重复键、浮点、非完整 Unicode、歧义数字、超限）；字段顺序不改摘要、受保护值变化改摘要、独立实现可复算 |
| W02 | 对象存储与授权作用域 | R0 | implementation | W01 | 不可变对象含作用域、摘要、媒体类型、字节数、有效期，授权来源为可信宿主；跨任务/租户、过期、破坏、超限读取明确拒绝；重复 put 幂等、事务中断后恢复；对象失效不全局清库 |
| W03 | 精确差量与版本冲突 | R0 | implementation | W02 | delta 含 base_digest/base_version/expected_result_digest 及版本；仅顶层 set/delete，拒绝保护字段、重复操作、无效删除、隐式数组编辑；stale、乱序、重放、真实并发冲突不能部分生效；缺 base 取准确当前对象 |
| W04 | 控制消息、根任务预算与幂等 | R0 | implementation | W01 | ACK/progress/heartbeat/retry_notification 由代码处理，只有合法 task-ready 产生执行意图；可信宿主分配 root_task_id 与 lineage_id，子 task/handoff 换 ID 不能重置根预算；执行意图、调用、费用预留、修复预算持久化，重启与并发不超额；重复 ACK 100 次无额外执行 |
| W05 | 会话 epoch 与材料交付记录 | R0 | implementation | W02, W04 | 区分存储可读、worker 物化、本请求已送入、provider 可续接四层证据；绑定 provider/model 可观测 revision/session/epoch/request/对象与片段；重启、截断、摘要、模型/模板/系统指令变化后旧收据不能省略必需材料；closed revision 不可见记 unknown |
| W06 | 费用账本与未知成本 | R0 | implementation | W01 | Decimal 金额，raw_usage 保留，数量来源与金额来源分别标识；cache included/separate 与 reasoning included 口径无重复计数；unknown 不变 0，list_price_estimate 不冒充 invoice；费用预留与结算幂等；超时结果未知不释放潜在已花额度 |
| W07 | 离线完整演示与可安装包 | R0 | implementation | W03, W04, W05, W06 | 任务提交、差量冲突、重复 ACK、会话重启、补齐、验收、账本贯通；不生成假模型答案，模型/GPU/商业账单均标未测；从 wheel 干净安装，帮助/demo/verify 可运行；实际验证 Linux/Windows 目标命令，不可用环境标 NOT_RUN；R0 证据标签仅 OFFLINE_VERIFIED |
| W08 | 能力探测与供应商合同 | R1 | implementation | W07 | 文本、工具、usage、超时、模型 ID 与会话行为有清楚合同；官方文档声明与实际 probe 证据分列，未测能力不能填 true；原生 ID/embedding/KV 默认 false；需付费的 probe 先过预算 |
| W09 | 两个真实 portable 适配器 | R1 | implementation | W08, W06 | OpenAI 与 Anthropic 或 Gemini 中的两家真实请求贯通，模型名来自配置；每家成功、超时、认证错误、usage 保存、结构化结果不合格路径有证据；记录 configured/returned_model、request_id、resolved_revision/visibility；日志无密钥 |
| W10 | 接收方精确材料编译 | R1 | implementation | W07 | compile_handoff 按合同选择精确字段/原文/补丁并关联来源；保留 objective、约束、单位、时点、错误、待决问题与验收引用；否定词、币种、时区、代码漂移、删除字段与超长引用均覆盖；预算不足返回未满足字段，不静默截断 |
| W11 | 可信验收与有限修复 | R1 | implementation | W09, W10 | 结构化比较与代码补丁+冻结测试两类验收器，命令来自可信配置；代码在隔离工作树受限执行，默认无网络，模型不能改验收器；信息缺失最多 2 次定向补齐 + 1 次完整授权回退；401/403/预算/隔离错误阻断；传输重试尊重 Retry-After/deadline/余款 |
| W12 | 强基线与完整交接实验 | R1 | evaluation | W11, W06 | 至少优化单 agent、原生 handoff、原生缓存、固定规则引用及 RelayPatch 五类基线；冻结任务/信息权限/版本/预算/评分，按来源簇划分，holdout 不调参；随机执行顺序，冷/热缓存分层，完整失败/重试/回退入账；按 04 功效与非劣程序执行，资源不足结论 INCONCLUSIVE 而非放宽标准 |
| W13 | 本地报告与可重放导出 | R1 | implementation | W12 | 脱网 HTML 与 JSON 数值一致，首页含任务结果、费用完整度、次数与基线差；全部图有单位/样本量，unknown 不填 0，数据不能执行 HTML/JavaScript；事件可追溯触发、材料与回退；请求结构脱敏；提供可重放 trace，真实效果与 offline fixture 分开 |
| W14 | R1 发行候选验收 | R1 | release | W07, W09, W11, W12, W13 | 干净 wheel 安装后真实两供应商完整工作流与核心负例通过；README 安装、配置、一处 hook 由真实代码验证；只写已测模型/版本，成本未成立则删省钱标题并标诊断实验；资源/质量阻塞准确列出；没有外发授权只形成完整可审阅发行候选 |

每个工作包另有统一的 `done_requires`（全部验收项实际通过；命令、退出码、原始日志、源码摘要和限制已记录；独立审阅或指定验收器确认；`progress.json` 与 `NEXT_ACTION.md` 同步）与 `not_done_when`（只有接口/mock/设计文档或无法运行的命令；用离线 fixture 冒充真实 API；所需外部资源缺失但整包被改为 DONE）。各包 `inputs` / `outputs` / `evidence_directory`（`artifacts/Wxx`）以文件原文为准，本表从略（完整清单见 `tasks/work_packages.json`）。

### 5.2 W15–W27（已定义，未执行）

W15 LangGraph 薄层接入、W16 MCP 工具与宿主控制接入、W17 A2A 标准绑定、W18 三个可重放完整场景、W19 原生 token ID 实验、W20 同模型 KV 导入与传输、W21 原生路线评测准入、W22 单对异构 latent 复现、W23 多跳/版本漂移与回退、W24 故障注入与独立审查、W25 供应链与发布质量、W26 发布材料与增长准备、W27 证据驱动的产品取舍。阶段分别为 R2（W15–W18）、R3（W19–W21）、R4（W22–W23）、QUALITY（W24–W25）、GROWTH（W26）、DECISION（W27）。

## 6. 测试套件现状（实测）

执行命令（按任务书，从 `relaypatch/` 目录）：

```
$ cd relaypatch && python3 -m unittest discover -s tests
```

实测结果（2026-11-28 ~21:3x GMT）：

```
Ran 247 tests in 6.341s

OK (skipped=1)
```

- **Ran 247，OK，skipped=1**——与任务书预期（247，246 过 + 1 跳过）一致。
- 另：`OK` 行之后、进程退出前，输出尾部另有两行 JSON（原样抄录）：
  - `{"status": "ERROR", "reason": "demo-full requires a new database path"}`
  - `{"status": "ERROR", "reason": "verification database does not exist"}`
  
  这两行出现在 `OK (skipped=1)` 之后，`unittest` 退出码为 0，不改变 Ran/OK 计数。按其文面，它们是 CLI 负向路径（demo-full / verify 在缺数据库时）打印的预期错误输出，不是测试失败。本证据员未逐一追踪其来源测试，仅如实记录其出现位置与退出码。
- 测试文件：`relaypatch/tests/` 共 18 个文件、188,691 B（见 §1.5）。

## 7. 与报告文字不符之处（以磁盘为准）

1. **MANIFEST mismatch 是 11 个，不是 10 个。** 任务书预期“应为 10 个文件”；`tools/verify_bundle.py` 实测返回 11 条 `hash mismatch`（§3.2 全表，含 manifest hash 与磁盘 hash 全值）。多出的 1 个无法仅凭数字判定是哪一个——11 个文件全部列出，请父 agent 按此表核对预期清单。11 个的构成（8 实现文件 + 1 重建 wheel + 2 跟踪文件）均符合 W00 冻结后正常演进的解释，mismatch 本身仍属预期内。
2. **Inventory 快照期内 `artifacts/R2/` 在增长。** 两次实测相差 4 文件 / 31,817 B（§1.1），系取证期间其他 agent 并发写入；本证据的 inventory 数字以第二次实测为准，且不含本证据文件自身。任何引用 inventory 总数的文件都应注明快照时间。
3. **其余核对点与预期一致，无不符：** wheel 103,662 B 与 sha256 `a0c54013acdacfb7…` 全值相符；测试 247 / OK / skipped=1 相符；`work_packages.json` 28 个任务、W00–W14 定义与依赖与文件原文一致；`progress.json` 中 W00–W14 均为 DONE、W15–W27 均为 WAITING_DEPENDENCY。

## 附：本文件未做的事

未运行完整 `tasks/bootstrap.py`（会写出新运行输出）；未改写 `MANIFEST.sha256`、`tasks/progress.json`、`tasks/NEXT_ACTION.md` 及任何冻结文件；未调用任何模型；未发浏览器任务。
