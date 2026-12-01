# RelayPatch R2 证据 (i)：W14 验收证据摘要 + 最终待发行产物的 secrets 全树重扫

证据员 B（离线文件工作，零模型调用）。工作目录
`~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`。
本文件所有数字以磁盘为准（`artifacts/W14/` 当场读取 + 全树重扫实测），
不是转述报告文字；报告文字与磁盘不符处见 §4，以磁盘为准。

---

## 1. W14 验收证据摘要

W14 = R1 发行候选验收（2026-11-28 ~20:5x GMT）。
验收脚本：`artifacts/W14/accept_release_candidate.py`（357 行，
`STEPS` 列表行 45，`main` 行 77）、`run_rc_live_probe.py`（189 行）、
`run_rc_negative_cases.py`（154 行）、`make_capability_matrix.py`（119 行）。
发行候选目录：`artifacts/W14/release_candidate/`（6 个文件，见 §1.1–§1.5）。

### 1.1 `install_matrix.json`（13 步，逐项列出）

文件 `artifacts/W14/release_candidate/install_matrix.json`，
`all_passed: true`，13 步全部通过（磁盘实测：`len(steps) == 13`，
`passed == 13`）。逐项：

| # | step | passed | detail（磁盘原文） |
| --- | --- | --- | --- |
| 1 | `pyproject_ships_report_html` | true | （空） |
| 2 | `rebuild_wheel` | true | `dist/relaypatch-0.0.1-py3-none-any.whl 103662 bytes sha256:a0c54013acdacfb7` |
| 3 | `clean_venv_install` | true | `Python 3.12.3; wheel rc=0, openai SDK rc=0` |
| 4 | `console_entrypoint_help` | true | （空） |
| 5 | `installed_demo` | true | `rc=0 model_calls=0` |
| 6 | `installed_demo_full` | true | `rc=0 status=OFFLINE_VERIFIED` |
| 7 | `installed_verify` | true | `rc=0` |
| 8 | `readme_api_hook_runs` | true | `rc=0`（从 README 提取的原样代码真实运行） |
| 9 | `packaged_data_ships_contracts_and_report` | true | `7 contracts, 3 examples` |
| 10 | `core_negative_cases` | true | `rc=0` |
| 11 | `example_config_validates` | true | `failed: []` |
| 12 | `no_savings_claims` | true | `unexpected hits: 0; reviewed honest lines: 9` |
| 13 | `live_two_provider_end_to_end` | true | `rc=0` |

附加字段（磁盘实测）：`wheel.file: "dist/relaypatch-0.0.1-py3-none-any.whl"`、
`wheel.sha256: "a0c54013acdacfb751514810aa3f9ce5f278269e0ec502b60362f0366b46a825"`、
`wheel.bytes: 103662`；`venv.python: "Python 3.12.3"`（openai SDK 3.57.0）；
`live: {"ran": true, "exit_code": 0}`。
**wheel hash 当场核对**：`sha256sum artifacts/W14/release_candidate/relaypatch-0.0.1-py3-none-any.whl`
= `a0c54013acdacfb7…b46a825`，与 `install_matrix.json` 的声明**完全一致**，
大小同为 103,662 B。另：`previous_dist_wheel` 记的上一个 dist wheel
同为 103,662 B、但 sha 不同（`77b61f49…`）——与 `release_decision.md`
“同一树两次重建大小相同但 hash 不同”的局限陈述一致。
验收过程（三轮，`release_candidate.md` §验收过程）：
第一轮 13 步中 11 步过、2 步失败（`packaged_data` 只返回 2 个 examples；
savings 扫描 9 条命中全是诚实表述）；修掉两处后第二轮仍有 3 条扫描命中
（诚实标记大小写 bug）；第三轮 13 步全过（`accept_release_candidate.stdout`
尾行 `ALL RC CHECKS PASSED`，磁盘实测）。

### 1.2 `live_probe_evidence.json`（双供应商实测、费用、认证探针）

文件 `artifacts/W14/release_candidate/live_probe_evidence.json`：

- `experiment: "W14 release-candidate live probe"`；
  `providers: ["openai gpt-6-luna (direct)", "deepseek deepseek-flash (official API)"]`；
  `budget_usd_cap: "0.01"`；`invoice_usd: "unknown"`。
- **合计 `total_priced_usd_list_price_estimate: "0.0001198"`**（预算 $0.01 内）。
- openai `gpt-6-luna`：输入 74 / 输出 40 token（其中 reasoning 16）、
  `$0.0000274`、延迟 1.687 秒、`verifier_passed: true`、`ticket_passed: true`、
  `returned_model: "gpt-6-luna"`、`resolved_revision: "unknown"`、
  答案 `{"limit_cents": 30000, "status": "approved"}`。
- deepseek `deepseek-flash`（官方 API）：输入 116 / 输出 **48** token
  （其中 reasoning **35**）、**`$0.0000924`**、延迟 0.952 秒、
  `verifier_passed: true`、`ticket_passed: true`、
  `returned_model: "deepseek-flash"`、`resolved_revision: "unknown"`、
  答案同上。
- 认证探针：两供应商各一次坏 key 调用，均按预期
  `authentication_error`，`passed: true`，无重试、无费用。
  探针只记结果码，不存供应商报错原文（见 §1.6 的废弃说明）。
- 算术核对：$0.0000274 + $0.0000924 = **$0.0001198**，与文件总额一致。
- **与报告文字不符**：`release_candidate.md` §实测数字称“第三次探针”
  deepseek 为“116 输入 / 36 输出（23 reasoning）、$0.000078”——
  与磁盘证据文件（48 输出 / 35 reasoning / $0.0000924）不符；
  其数字与 openai 的 $0.0000274 相加恰为 $0.0001054，即**第二轮**探针的总额，
  是旧轮次的数字被误标为第三次探针。详见 §4 D-I2。
  `release_decision.md` 的总额表述（“合计 $0.0001198，预算 $0.01”）与磁盘一致，无误。

### 1.3 `negative_cases.json`（磁盘实测：10 项全过，不是 9/9）

文件 `artifacts/W14/release_candidate/negative_cases.json`，
`scope: "core negative cases from the installed wheel (offline)"`，
`all_passed: true`。**磁盘实测：`len(cases) == 10`，通过 10 项。逐项：**

| # | case | passed | detail（磁盘原文） |
| --- | --- | --- | --- |
| 1 | `validate_request_missing_model` | true | `adapter request is missing: model` |
| 2 | `adapter_config_unknown_provider` | true | `unknown provider` |
| 3 | `map_error_401_authentication_no_retry` | true | `authentication_error` |
| 4 | `map_error_429_rate_limited_retry` | true | `rate_limited` |
| 5 | `stale_delta_rejected` | true | `stale delta base; fetch current state` |
| 6 | `duplicate_offer_ack_idempotent` | true | `state=OFFERED` |
| 7 | `complete_wrong_answer_fails_closed` | true | `passed=False` |
| 8 | `stale_receiver_epoch_rejected` | true | `receiver epoch is absent or stale; materialize again` |
| 9 | `unknown_revision_stays_unknown` | true | `unknown` |
| 10 | `invoke_native_unsupported` | true | `native token/KV/latent execution is not implemented; use portable JSON` |

`accept_release_candidate.stdout` 亦逐行列出这 10 项 `PASS`、
尾行 `ALL NEGATIVE CASES PASSED`（磁盘实测）。
**与报告文字不符**：`release_decision.md`（验收表“核心负例 9/9 通过”）、
`release_candidate.md`（“`negative_cases.json`（9/9）”）、
`capability_matrix.json`（`release_candidate.offline_mechanism.negative_cases:
"9/9 pass"`）三处均写 9/9，磁盘实为 **10/10**。误计的来源可见：
`release_decision.md` 括号内枚举了 9 个条目，把 401 与 429 合并写成一项
“401/429 映射”，而脚本与证据文件把两者计为两个独立 case。
详见 §4 D-I1。结论本身（全部通过）不受影响，错的是计数。

### 1.4 `capability_matrix.json`（已探针 / 未探针，逐项列出）

文件 `artifacts/W14/capability_matrix.json`
（生成器 `make_capability_matrix.py`，`checked_on: "2026-11-28"`、
`python: "3.12.3"`、`platform: "Linux-7.0.0-44-generic-x86_64-with-glibc2.39"`、
`model_calls_performed: 0`；声明的能力来自各供应商官方文档，`probed` 列
只填 openai 与 deepseek）。逐项：

| 供应商 | 声明（declared） | 已探针（probed） | 原生（native） | 探针证据 |
| --- | --- | --- | --- | --- |
| openai（SDK openai 3.57.0） | text true、tools true、usage true、timeout true、model_id true、session null | text **true**、usage **true**、timeout **true**、model_id **true**、tools **null**、session **null** | token_ids / embeddings / KV 全 false | `sha256:cb32ed5f…`（RC 探针）+ W09 两份 + live3 全量（`sha256:60e8716f…`） |
| deepseek（SDK openai 3.57.0） | text true、tools true、usage true、timeout true、model_id true、session null | 同 openai：text/usage/timeout/model_id **true**，tools/session **null** | 全 false | 同上 |
| anthropic（SDK anthropic 2.12.0） | text/tools/usage/model_id true、timeout null、session null | **全部 null（未探针）** | 全 false | null |
| gemini（SDK google-genai 3.6.1） | text/tools/usage/timeout/model_id true、session null | **全部 null（未探针）** | 全 false | null |

`release_candidate` 段：wheel（同 §1.1 的 sha 与字节数）、
`install_checks_all_passed: true`、实测模型 openai `gpt-6-luna`（direct，1 次）
与 deepseek `deepseek-flash`（official API，1 次）、
`offline_mechanism`（demo PASS 0 模型调用、demo_full OFFLINE_VERIFIED、
verify PASS、tests “247 tests (246 pass + 1 skipped), both interpreters”、
negative_cases “9/9 pass”——**此处的 9/9 同 §1.3 的 D-I1 错误**）、
`report`（“artifacts/W13/report.json + relaypatch/examples/report.html
(15/15 validation checks passed)”——与证据 (h) 的 15 项全过一致）、
`in_scope`（portable JSON/text handoff、精确投影/delta/收据/控制/有限修复、
Decimal 账本）与 `out_of_scope_for_this_release`（原生三项 Unsupported；
MCP/A2A/LangGraph 属 R2 W15–W17；tools/session 已声明未探针；无任何省钱主张）。
探针花费注记：RC 探针 `$0.0001198`（2 次 live 调用 + 2 次认证失败探针，
list-price 估计，invoice unknown）。

### 1.5 `release_decision.md`（决定与局限，逐条列出）

决定（磁盘原文大意）：**发行候选通过验收，定性为实验性交接诊断库
（experimental handoff diagnostic library），不是省钱产品。**
成本改善未成立：live3 正式实验（6,805 任务、244,980 次调用）B5 质量高于 B1
（+18.82pp），但费用也更高（总费用比 2.07、CPAO 比 1.55），故不发布任何
节省费用标题；README 与代码里 9 处提到 savings 的行全部是诚实否定
（未宣称、未测量、无结论、空字段、探针内部步骤名），逐行已复核
（见 `savings_sweep.json`，§1.6）。
**发布状态：待发布（pending publication）。** 本轮没有外部发布授权；
发布（R1 终审提交 + GitHub 公开上传）由主 agent 在终审后执行，
且只在明确的 `FINAL_VERDICT: PASS` 时上传。

验收证据表（磁盘原文，13 行，全部通过——逐项已在 §1.1–§1.6 核对）：
pyproject 打包 W13 报告页、wheel 重建（103,662 B，sha `a0c54013…`）、
干净 venv 安装（--no-index，Python 3.12.3，openai SDK 3.57.0）、
控制台入口 --help、已安装 demo（0 模型调用）、已安装 demo-full
（OFFLINE_VERIFIED，0 模型调用）、已安装 verify、README API hook 示例真实运行、
packaged_data 带 contracts 与报告页（7 contracts、3 examples，含 report.html）、
核心负例（写 9/9，磁盘实为 10/10，见 D-I1）、示例配置验证
（live 预算 $0、publish/send/telemetry 全关）、节省主张扫描（0 条意外命中，
9 行诚实表述已复核）、双供应商真实端到端（openai gpt-6-luna +
deepseek deepseek-flash 各 1 次真实调用，票据均通过；坏 key 认证探针均按预期
authentication_error；合计 $0.0001198，预算 $0.01）。

验收中修掉的问题（4 项，磁盘原文）：
① `packaged_data()` 只列 `*.json`，wheel 里已有的 `report.html` 在干净安装上不可见——
已修（`cli.py`：examples 同时列 `*.json` 与 `*.html`），加回归测试（`test_cli.py`）；
② `pyproject.toml` 的 data-files 未含 `*.html`——已修；
③ `relaypatch/validation/package-check.json` 已过期（记 20,841 B / sha `6de67301…`，
与实际 dist 文件 62,563 B / `fc596fac…` 不符）——已用重建 wheel 的新 hash 与范围刷新；
④ 探针证据不再存报错原文（见 §1.6）。
另：全量套件 247 测试双解释器通过（246 过 + 1 跳过）——证据员 B 当场在系统
Python 3 上重跑一遍：`python3 -m unittest discover -s tests`，
**247 tests，`OK (skipped=1)`，10.8 秒**，与“246 过 + 1 跳过”一致
（双解释器的另一解释器未重跑，此处只证实单解释器一遍）。

局限与待办（Blockers，磁盘原文逐条）：
- R1 终审尚未提交；GitHub 上传只在 `FINAL_VERDICT: PASS` 时进行。
- 只在 Linux x86_64 + Python 3.12.3 上测过；Python 3.11 与 Windows 均为 NOT_RUN（未猜测兼容）。
- 费用均为 list-price 估计，invoice unknown；410 次 live3 运行费用 unknown
  （持有 $0.9551872 兜底，CPAO 部分值）。
- live3 的 DeepSeek 反代臂（免费裸 id）约 2026-11-30 免费窗口结束后不可复现；
  发行候选的 DeepSeek 实测走官方 API（deepseek-flash），不受此限。
- live3 的两处判断已披露在 verdict 记录里，终审复核者可推翻：
  harness-error 覆盖规则（严格读法应为 INCONCLUSIVE）与 ledger 按重跑机制对账。
- Wheel 跨构建不保证逐字节相同：同一树两次重建大小相同（103,662 B）但 hash 不同；
  发行候选以实际安装测试的那个 wheel（sha `a0c54013…`）为准，不以重建 hash 为准。
- 工具（tools）与会话（session）能力已声明但未探针；Anthropic 与 Gemini 无 live 适配器；
  原生通道（token IDs / KV / latent）一律 Unsupported；MCP/LangGraph/A2A 属计划中的 R2（W15–W17）。

### 1.6 `savings_sweep.json` 与探针证据废弃说明

`savings_sweep.json`（`artifacts/W14/release_candidate/savings_sweep.json`）：
扫描模式 `sav(e|ing|ings)`（大小写不敏感）；
诚实标记 7 个（`does not claim`、`does not call models`、`remain unmeasured`、
`does not establish`、`no savings conclusion`、`"provider_savings": None`、
`usage_saved`）；主张模式 5 条（`saves money/cost/tokens`、`cheaper`、
`cost reduction/savings`、`saving(s) of`、`\d+% saving/cheaper`）；
**`reviewed_honest_lines` 9 行**（`relaypatch/README.md` 行 3 与 38、
`relaypatch/relaypatch/cli.py` 行 220、`demo.py` 行 81 与 86、
`report.py` 行 548、`adapters/probe.py` 行 26、138、160——均为诚实否定表述）；
**`unexpected_hits: []`**；`all_passed: true`。
与 `install_matrix.json` 第 12 步（`unexpected hits: 0; reviewed honest lines: 9`）
一致。

探针三轮花费（`release_decision.md` 与 `release_candidate.md` 一致，
磁盘算术核对）：第一次 $0.0001388、第二次 $0.0001054、第三次 $0.0001198，
合计 $0.0003640 ≈ **$0.00036**（均为 list-price 估计，invoice unknown）。
前两次的证据文件因探针脚本把供应商报错原文（含已打码的假测试 key）写进
证据文件而被**废弃删除**，脚本已修（认证探针只记结果码，不存报错原文），
第三次证据干净（当场 grep：`live_probe_evidence.json` 无 `sk-` 字串，
见 §2 的逐文件扫描）。

`config_check.json`（`artifacts/W14/release_candidate/config_check.json`，
`tasks/config.example.json` 的 8 项检查全过）：`schema_version`、
`live_budget_zero`、`max_single_zero`、`gpu_zero`、`publish_external_false`、
`send_messages_external_false`、`telemetry_off`、`budgets_decimal`，
`all_passed: true`。

---

## 2. Secrets 全树重扫（最终待发行产物）

### 2.1 方法与上传集定义

先读 `artifacts/R1/secrets_sweep.md`（2026-11-26 ~19:40 GMT，结论 CLEAN），
按其上传集定义重扫当前树。排除项（R1 定义 + 任务指定）：
`.venv-probe/`（实际位置在 `relaypatch/.venv-probe/`，openai SDK 3.57.0 安装，
磁盘实测 5,790 个文件）、`relaypatch/build/`、`relaypatch/dist/`、
`relaypatch/relaypatch.egg-info/`、`__pycache__/`、`*.pyc`、`*.sqlite3`、`*.db`。
扫描方法：Python 按字节全树读取上传集内每个文件（覆盖文本与二进制，
含 RC wheel），正则匹配以下模式；`sk-` token 按 R1 惯例**只记长度、不抄值**。
两份真密钥的长度基准（R1）：OpenAI 密钥文件 164 字节、DeepSeek 密钥文件 35 字节
（单行、`sk-` 开头、无内部空白）；树内出现长度 35 或 164 的 `sk-` 字串即视为命中。
排除项核对：根目录无 `.venv-probe/`（它在 `relaypatch/` 下，已排除）；
根目录无 `relaypatch.egg-info/`（实际在 `relaypatch/relaypatch.egg-info/`，
5 个文件，已排除）；上传集外另有 `.pem` 仅存于 venv 的 certifi CA bundle，
上传集内 `*.pem` 为 0（当场 `find` 核实）。

**上传集规模（磁盘实测）：504 个文件，1,135,298,934 字节**
（约 1.06 GiB；大头是 `artifacts/W12/results/live3_runs.jsonl`，
apparent 约 607 MB。R1 时为 3,304 个文件、2.9 MB——文件数下降是因为
R1 的计数口径含已被排除的 venv 树内文件，而字节数大涨是因为 W12 的
live 运行 JSONL 在 R1 之后新增；两者口径不同，不直接可比，特此说明）。

### 2.2 扫描结果（逐项）

| 模式 | 命中 | 说明 |
| --- | --- | --- |
| `AKIA[0-9A-Z]{16}`（AWS 密钥严格式） | **0** | 无 |
| `AKIA`（裸字串） | 5 处 / 4 个文件 | 全部是“AKIA”四个字母的**模式名提及**，不是密钥：`artifacts/R1/secrets_sweep.md`（R1 自己的报告表）、`artifacts/W13/report.md`（“secret 模式（sk-、AKIA、…）0 命中”一句）、`artifacts/W13/validate_report.py`（第 16 行注释 + 第 45 行正则字面量 `r"AKIA[0-9A-Z]{16}"`）、`tasks/NEXT_ACTION.md`（引用 R1 结论的一句）。严格式 0 命中已排除真密钥可能 |
| `ghp_[A-Za-z0-9]{20,}` | **0** | 无 |
| `github_pat_[A-Za-z0-9_]{20,}` | **0** | 无 |
| `xoxb-[0-9A-Za-z-]+` | **0** | 无 |
| `-----BEGIN * PRIVATE KEY-----`（私钥头） | **0** | 无；上传集内亦无 `*.pem` 文件 |
| `sk-` 长 token（长度 35 或 164） | **0** | 见 §2.3：最长 24 字符，两份真密钥均未进入上传集 |

**结论：CLEAN（无真密钥、无私钥、无云厂商凭据）**，与 R1 的结论一致，
本次重扫覆盖 R1 之后新增的全部文件（含 W12–W14 与 R2 新写文件，见 §2.4）。

### 2.3 `sk-` 长度分布（全树，值不抄）

上传集内全部 `sk-` token 的长度分布（磁盘实测）：
6（3 个）、7（19 个）、8（9 个）、9（4 个）、10（6 个）、11（3 个）、
12（14 个）、13（7 个）、16（1 个）、20（2 个）、23（1 个）、24（2 个）。
**最长 24 字符；长度 35 的 0 个，长度 164 的 0 个。**
长度 ≥16 的 6 个 token 逐项核对（只记长度与位置，不抄值）：

| 长度 | 文件 | 性质 |
| --- | --- | --- |
| 16 | `03_TECHNICAL_SPEC.md` | 已知测试假值（R1 已核对） |
| 20 | `relaypatch/relaypatch/adapters/probe.py` | 探测脚本的无效密钥用例（`<redacted>` 占位，R1 已核对） |
| 20 | `artifacts/R1/secrets_sweep.md` | R1 报告自身的文字（提及长度核对），非密钥 |
| 23 | `artifacts/W14/run_rc_live_probe.py` | 认证探针用的故意无效假测试 key（预期 `authentication_error`；长度既非 35 亦非 164） |
| 24 | `relaypatch/tests/test_adapters.py` | 已知测试假值（2 处，R1 已核对） |

其余短 token（≤13 字符）均为 `sk-` 字面提及、格式检查代码
（如 `text.startswith("sk-")`）或占位写法。另有一处正则假阳性说明：
R2 证据 (h) 中出现一个长度 12 的“`sk-` token”，实为英文词
`task-condition` 的子串（`ta` + `sk-condition`），不是密钥——
扫描器按字节匹配时会把这类跨词子串计入，人工已排除。

### 2.4 特别检查：W14 RC 证据文件与 R2 新写文件

逐文件扫描（模式：AKIA / `ghp_` / `github_pat_` / `xoxb-` / 私钥头 /
`sk-` token），结果全部干净：

| 文件 | 模式命中 | `sk-` token |
| --- | --- | --- |
| `artifacts/W14/release_candidate/install_matrix.json` | 0 | 无 |
| `artifacts/W14/release_candidate/live_probe_evidence.json` | 0 | 无（无 `sk-` 字串；第三次探针证据干净，与 §1.6 的废弃说明一致） |
| `artifacts/W14/release_candidate/negative_cases.json` | 0 | 无 |
| `artifacts/W14/release_candidate/savings_sweep.json` | 0 | 无 |
| `artifacts/W14/release_candidate/config_check.json` | 0 | 无 |
| `artifacts/W14/release_candidate/relaypatch-0.0.1-py3-none-any.whl`（103,662 B，二进制扫描） | 0 | 无 |
| `artifacts/W14/capability_matrix.json` | 0 | 无 |
| `artifacts/W14/release_decision.md` | 0 | 无 |
| `artifacts/R2/evidence_g_source_map.md`（R2 新写） | 0 | 无 |
| `artifacts/R2/evidence_h_w13.md`（R2 新写） | 0 | 1 个长度 12 的假阳性（`task-condition` 子串，见 §2.3），无真 token |
| `artifacts/R2/evidence_i_w14_secrets.md`（本文件，R2 新写） | 0 | 见下 |

本文件（`evidence_i_w14_secrets.md`）在写成后亦经同一扫描器复核：
模式命中 0；`sk-` token 仅检出长度 12 的一类，即 §2.3 所述
`task-condition` 子串假阳性，其余 `sk-` 字串均为模式名提及
（如 `sk- token`、`sk-` 长度分布）与长度数字，无长度 35/164 的 token，
无任何密钥值（本文件不抄任何 token 值）。三份 R2 新写文件均无 secrets。

---

## 3. 补充核对（W14 数字的磁盘复算）

- 探针总额：$0.0000274 + $0.0000924 = $0.0001198，与
  `live_probe_evidence.json` 的总额一致；三轮合计
  $0.0001388 + $0.0001054 + $0.0001198 = $0.0003640 ≈ $0.00036，
  与 `release_decision.md` 的“合计约 $0.00036”一致。
- 负例：10/10（见 §1.3；报告文字的 9/9 有误，见 D-I1）。
- 13 步：13/13（见 §1.1）。
- Wheel：sha 与字节数与磁盘文件一致（见 §1.1）。
- 全量测试：247 tests、`OK (skipped=1)`，证据员 B 当场单解释器重跑通过
  （见 §1.5；双解释器的另一遍未重跑）。

---

## 4. 与报告文字不符之处（以磁盘为准）

- **D-I1（计数错误）：核心负例是 10/10，不是 9/9。**
  `negative_cases.json` 磁盘实测含 10 个 case、全部通过；
  `accept_release_candidate.stdout` 亦列出 10 行 `PASS`。
  但 `release_decision.md`（“核心负例 9/9 通过”）、
  `release_candidate.md`（“`negative_cases.json`（9/9）”）、
  `capability_matrix.json`（`"negative_cases": "9/9 pass"`）三处均写 9/9。
  根因可见：`release_decision.md` 括号内枚举了 9 个条目，把 401 与 429
  两个独立 case 合并写成一项“401/429 映射”。结论（全部通过）不受影响，
  错的是计数；终审引用时应写 **10/10**。
- **D-I2（旧轮次数字误标为第三次探针）：**
  `release_candidate.md` §实测数字称“第三次探针” deepseek 为
  “116 输入 / 36 输出（23 reasoning）、$0.000078”，与当前证据文件
  `live_probe_evidence.json`（116 输入 / **48** 输出 / **35** reasoning /
  **$0.0000924**）不符；其 openai 数字（74 / 40 / 16 / $0.0000274）与
  第三次探针一致，但 deepseek 的数字与 $0.0000274 相加恰为 $0.0001054，
  即**第二轮**探针的总额——是第二轮的 deepseek 数字被误标为第三次。
  正确引用以 `live_probe_evidence.json` 为准：
  deepseek 116 输入 / 48 输出（35 reasoning）/ $0.0000924，
  合计 $0.0001198。`release_decision.md` 的总额表述无此错误。
- 除 D-I1、D-I2 外，W14 验收证据的其余数字（13 步、$0.0001198、
  wheel sha/字节数、savings 0 意外命中 / 9 行诚实表述、能力表探针状态、
  配置 8 项全过）与磁盘一致，未发现其他不符。

---

## 5. 文件清单（本证据引用的磁盘路径）

- W14 验收：`artifacts/W14/accept_release_candidate.py` 及其 stdout
  `artifacts/W14/accept_release_candidate.stdout`；
  `artifacts/W14/run_rc_live_probe.py`、`artifacts/W14/run_rc_negative_cases.py`、
  `artifacts/W14/make_capability_matrix.py`；
  `artifacts/W14/capability_matrix.json`、`artifacts/W14/release_decision.md`、
  `artifacts/W14/release_candidate.md`。
- 发行候选：`artifacts/W14/release_candidate/`——
  `install_matrix.json`、`live_probe_evidence.json`、`negative_cases.json`、
  `savings_sweep.json`、`config_check.json`、
  `relaypatch-0.0.1-py3-none-any.whl`（103,662 B）。
- R1 扫：`artifacts/R1/secrets_sweep.md`（上传集定义与 2026-11-26 结论）。
- R2 新写文件：`artifacts/R2/evidence_g_source_map.md`、
  `artifacts/R2/evidence_h_w13.md`、`artifacts/R2/evidence_i_w14_secrets.md`（本文件）。
