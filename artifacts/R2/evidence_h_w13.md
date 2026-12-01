# RelayPatch R2 证据 (h)：W13 证据摘要

证据员 B（离线文件工作，零模型调用）。工作目录
`~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`。
本文件所有数字以磁盘为准（`artifacts/W13/report.json` /
`report_validation.json` / `relaypatch/examples/report.html` /
`relaypatch/tests/test_report.py` 当场读取），不是转述报告文字。
W13 的源是 W12 live3 正式实验（`RP-W12-20261128-live3`，6,805 任务、
244,980 次调用）；W13 本身不产生新实验数据，只做报告与验证。

文件规模（磁盘实测）：

| 文件 | 大小 / 行数 |
| --- | --- |
| `relaypatch/relaypatch/report.py` | 797 行 |
| `relaypatch/examples/report.html` | 18,957 B |
| `artifacts/W13/report.json` | 25,935 B |
| `artifacts/W13/report_validation.json` | 1,937 B |
| `artifacts/W13/validate_report.py` | 207 行 |
| `artifacts/W13/build_report.py` | 2,102 B |
| `relaypatch/tests/test_report.py` | 281 行，6 个测试（见 §6） |

---

## 1. 报告生成器：`relaypatch/relaypatch/report.py`（797 行）

函数指引（行号实测）：

| 函数 | 行 | 作用 |
| --- | --- | --- |
| `_load_json` | 56–63 | 读 JSON 文件 |
| `_parse_utc` | 64–67 | 解析 UTC 时间戳 |
| `_pct` | 68–71 | 百分比 |
| `_money` | 72–77 | 金额格式化 |
| `_collect_runs` | 78–142 | 流式重读 `live3_runs.jsonl`，按 trace 任务收集记录并汇总（记录数、通过数、priced 和），供 cross-check 用 |
| `_attempt_gaps` | 143–185 | 从 attempt 时间戳检测运行间隙并分类（`live2_pause` / `planned_cutover` / `runner_stopped`） |
| `_arm_stopped_counts` | 186–204 | 统计归档 stderr 里的 `ARM STOPPED` 行数（分供应商） |
| `_build_trace` | 205–355 | 构建 P07 trace（见 §5）：取 repeat 1 的 B1/B5 × 两供应商 4 条明细运行，离线重放 payload/证据并核对 prompt hash |
| `build_report` | 356–569 | 主入口：读 `live3_run.json`（聚合）+ `live3_verdict.json` + 预注册 + 任务列表 + JSONL，交叉核对后组装报告 dict |
| `_e` | 570–574 | HTML 转义 |
| `render_html` | 575–747 | 把报告 dict 渲染为离线自包含 HTML（`report.html`） |
| `main` | 748–797 | CLI 入口 |

`build_report`（行 356–569）的关键行为（已读代码核实）：

- verdict 取自 `run["verdict"]`（即 `live3_run.json` 内的完整 verdict 记录）；
  独立的 `live3_verdict.json` 只作一致性核对，永不覆盖（行 365–369 的注释）。
- 交叉核对（行 381 起）：JSONL 重扫的记录数、通过数、priced 和必须与
  `live3_run.json` 的 `totals` 一致，否则报告拒绝生成（fail-closed）；
  核对结果写进报告的 `cross_checks` 段（8 项布尔值，见 §3）。
- trace 任务固定为 `P07_missing_base`（`TRACE_TASK_ID` 默认值）；
  不在任务列表中时抛错（行 374–375）。
- `build_report.py`（`artifacts/W13/build_report.py`）是 W13 的构建脚本，
  其 stdout 实测：`verdict: PASS`、`trace replay all match: True`、
  5 个 events（含 2 次 `live2_pause`、1 次 `planned_cutover`、2 次 `runner_stopped`）。

## 2. 报告页：`relaypatch/examples/report.html`（离线自包含，实测确认）

- 大小 18,957 B（磁盘实测）。
- **无 `<script>`**：`grep -c -i "<script"` = 0。
- **无外部引用**：`grep -c -i "http"` = 0；无 `src=` / `href=` /
  `<link` / `@import` / `url(` 命中（当场 grep 核实）。
  即：无脚本、无外链、无远程资源，纯静态 HTML，可离线打开。
- 与之对应的测试（`test_report.py`，见 §6）：
  `test_html_has_no_script_and_no_external_refs` 与
  `test_html_is_self_contained` 均通过。
- `validate_report.py` 的检查 `html_contains_headline_figures`（6 行）与
  `html_contains_verdict_and_cost`（PASS）确认 HTML 内含 headline 数字与
  verdict/费用（见 §4 的 15 项检查）。

## 3. `artifacts/W13/report.json`（关键字段与数字）

顶层 14 个键（磁盘实测）：
`schema_version`、`generated_from`、`experiment`、`verdict`、`headline`、
`comparisons`、`costs`、`failures`、`events`、`arm_stopped_counts`、`trace`、
`limitations`、`cross_checks`。另有 `report.md`（`artifacts/W13/report.md`）
为人读版，不在本证据核对范围内。

### 3.1 `schema_version` / `generated_from` / `experiment`

- `schema_version`: `"relaypatch.report/0.1"`。
- `generated_from`：5 条绝对路径——`live3_run.json`、`live3_verdict.json`、
  `live3_preregistration.json`、`live2_tasks.json`、`live3_runs.jsonl`
  （均在交接根目录下）。
- `experiment`：`experiment_id: "RP-W12-20261128-live3"`；
  模型 openai `gpt-6-luna`（direct API）、deepseek `deepseek-flash`
  （官方 API，live2 carried 记录）与 `deepseek-v4.1-flash`
  （WorkBuddy relay，免费，live3 新鲜调用）；`prompt_version: "v2"`；
  `prompt_sha256: "sha256:15f8712106715bcb7baf4c5d583caa36bbc02f60f8bb6876c0158fbfbf40dace"`；
  `task_list_sha256: "sha256:221045bf9907f000e6085fa3a038b925a067864ece457eaa71b02dd3262549a8"`；
  `seed: 20261129`；`formal_n_tasks: 6805`；
  `formal_n_required_conservative: 5831`。
- 运行窗口：首次 attempt `2026-11-28T13:22:03Z`、末次 `2026-11-28T19:08:11Z`；
  live3 新鲜调用窗口 `2026-11-28T16:33:31Z`–`19:08:11Z`
  （13:22 的起点来自 carried 的 live2 记录）。

### 3.2 `verdict`（与 live3 verdict 文件逐字一致）

- `verdict: "PASS"`。
- reason 全文与 `artifacts/W12/results/live3_verdict.json` 的 reason
  **逐字相同**（当场比对：`==` 为 True）：
  “live quality measured on the full formal sample (6805 tasks; every
  task-condition has scored runs); live cost measured: reconciled total
  12.1531821 USD (JSONL priced 12.1305367 + first-attempt costs of
  re-attempted jobs 0.0226454); 410 runs unknown (held reservations
  0.9551872 USD bound the gap; CPAO partial); every primary comparison's
  one-sided 95% lower bound exceeds the -2 pp bound”。
- 提醒：该 reason 文案称 “live cost measured”，但 live3 聚合记录的
  `live_cost_measured` 结构化字段为 `false`（410 条未知费用运行；
  费用完整性不是 verdict 分支条件）。详见证据 (g) §4.3 与 §6 D-G2，
  此处只记录“report.json 的 verdict 是对 live3 verdict 的忠实复制”
  这一事实，不另作判断。

### 3.3 `headline`（6 条件，每条件 40,830 calls）

| 条件 | 通过 | 通过率 | 费用（list-price 估计） | CPAO |
| --- | --- | --- | --- | --- |
| B0_single_agent | 31,202 / 40,830 | 76.42% | $1.8483605 | 0.0000592385… |
| B1_native_handoff | 22,762 / 40,830 | 55.75% | $1.5338250 | 0.0000673853… |
| B2_native_cache | 22,754 / 40,830 | 55.73% | $1.5263741 | 0.0000670815… |
| B3_rule_reference | 27,396 / 40,830 | 67.1% | $1.9527394 | 0.0000712782… |
| B5_relaypatch | 30,447 / 40,830 | 74.57% | $3.1706507 | 0.0001041367… |
| naive_full_history | 31,010 / 40,830 | 75.95% | $2.0985870 | 0.0000676745… |

每行均带单位与样本量（如 `pass_rate_display: "76.42% (31,202 / 40,830 calls)"`、
`cost_display: "$1.8483605 USD (list-price estimate, 40,830 calls)"`）；
6 行合计通过 165,571 / 244,980（与 `live3_run.json` 的 `totals` 一致）。

### 3.4 `comparisons`（3 组主比较）

| 比较 | 观测差 | 单侧 95% 下界 | 界限 | 通过 | Holm 调整 p | disagreement 任务 |
| --- | --- | --- | --- | --- | --- | --- |
| B2 vs B1 | −0.02pp | −0.2pp | −2.0pp | true | 0.0 | 975 / 6,805 |
| B3 vs B1 | 11.35pp | 10.77pp | −2.0pp | true | 0.0 | 1,630 / 6,805 |
| B5 vs B1 | 18.82pp | 18.07pp | −2.0pp | true | 0.0 | 2,500 / 6,805 |

另有总费用比与 CPAO 比：B5/B1 总费用比 2.07、CPAO 比 1.55
（`comparisons` 内 `total_cost_ratio` / `cpao_ratio` 字段；
B5 费用更高、质量也更高，属诊断结果而非省钱结论，见 `limitations` 第 1 条）。

### 3.5 `costs` / `failures` / `events` / `arm_stopped_counts`

- `costs`：priced `$12.1305367`（list-price 估计，invoice unknown）；
  reconciled `$12.1531821`（JSONL priced + 重跑作业首次 attempt 费用）；
  `invoice_usd: "unknown"`（未收发票，永不记为 0）；
  reserved `$1323.7092352`；held `$0.9551872`；
  `unknown_cost_runs: 410`；`cpao_usd: 0.0000734016…`，`cpao_partial: true`；
  token 总计：输入 85,123,965、输出 18,137,843、缓存 16,217,111、推理 12,169,629。
  附注：priced 只计返回 usage 的运行，未获 usage 的运行费用未知、永不记 `$0`。
- `failures`：`failed_runs: 425` = harness-error 263（FD 泄漏簇，attempts 0）+
  transport-error 147 + 其他 15（structured parse error，`by_reason` 14 个细分 key）。
  `failures.note` 原文复述了“263 条 harness-error 运行被排除并列出”的说法——
  与证据 (g) D-G1 相同的问题：代码实测中它们计入分母并计为失败，
  此处照录原文，不作修改（见证据 (g) §4.4）。
- `events`：5 条——`live2_pause` 2 条（5.5 分钟、32.3 分钟，
  均注明是 carried live2 记录中的间隙、非 live3 事件）、
  `planned_cutover` 1 条（18.4 分钟，live2 openai 臂停与 live3 新鲜窗口之间的
  计划切换）、`runner_stopped` 2 条（4.3 分钟、3.7 分钟，对应
  2026-11-28 ~17:21 与 ~18:23 的两次 runner 停机/看门狗重起）。
- `arm_stopped_counts`：2 个归档——`live3_run.stderr.20261128-182702`
  有 55 行 `ARM STOPPED`（deepseek 27 / openai 28），
  `live3_run.stderr.20261128-173440` 为 0 行。

### 3.6 `trace`（P07，见 §5）与 `limitations` / `cross_checks`

- `trace`：见 §5。
- `limitations`：6 条——① 无省钱结论（B5 总费用 2.07×、CPAO 1.55×；
  高质量高费用是诊断结果，04 §9）；② invoice 未知（`$12.1531821` 只是
  list-price 估计）；③ 410 条未知费用运行（held `$0.9551872` 兜底，
  CPAO partial）；④ 两处判断已披露、复核者可推翻
  （harness-error 覆盖规则——严格读法 INCONCLUSIVE；ledger 按重跑机制对账）；
  ⑤ 原生通道（raw token IDs、同模型 KV、异构 latent）是未支持的研究扩展，
  本次未测量；⑥ DeepSeek 臂走 WorkBuddy 反代免费裸 id
  `deepseek-v4.1-flash`，免费窗口约 2026-11-30 结束，此后该路径不可复现。
- `cross_checks`：8 项全 `true`——`records_match`、`passed_match`、
  `priced_match`、`per_condition_match`、`harness_match`、`transport_match`、
  `prompt_hash_match`、`verdict_file_match`。

---

## 4. `artifacts/W13/report_validation.json`（15 项检查，逐项列出）

`schema_version: "relaypatch.report.validation/0.1"`；
`report: "artifacts/W13/report.json"`；`html: "relaypatch/examples/report.html"`；
**`all_checks_passed: true`**。15 项检查（`validate_report.py:53-200` 的
`check()` 调用逐一生成，名称与 detail 均当场读自磁盘文件）：

| # | 检查 | passed | detail（磁盘原文） |
| --- | --- | --- | --- |
| 1 | `headline_matches_frozen_aggregates` | true | `6 conditions` |
| 2 | `totals_match` | true | `priced $12.1305367 reconciled $12.1531821` |
| 3 | `verdict_matches` | true | `PASS` |
| 4 | `comparisons_match` | true | `3 primary comparisons` |
| 5 | `html_contains_headline_figures` | true | `6 rows` |
| 6 | `html_contains_verdict_and_cost` | true | `PASS` |
| 7 | `html_no_script_tag` | true | （空） |
| 8 | `html_no_external_resource` | true | （空） |
| 9 | `html_no_secrets` | true | `hits: []` |
| 10 | `report_json_no_secrets` | true | `hits: []` |
| 11 | `unknown_not_zero` | true | （空） |
| 12 | `trace_replays_offline` | true | `deepseek\|P07_missing_base\|B1_native_handoff\|1: bytes=41 replay_ok=True; openai\|P07_missing_base\|B1_native_handoff\|1: bytes=41 replay_ok=True; deepseek\|P07_missing_base\|B5_relaypatch\|1: bytes=2206 replay_ok=True; openai\|P07_missing_base\|B5_relaypatch\|1: bytes=2206 replay_ok=True` |
| 13 | `trace_prompt_hash_matches_frozen` | true | `sha256:15f8712106715bcb7baf4c5d583caa36bbc02f60f8bb6876c0158fbfbf40dace` |
| 14 | `trace_records_match_jsonl` | true | `36 P07 records in the JSONL; 4 detail runs in the trace` |
| 15 | `figures_carry_units_and_samples` | true | （空） |

验证脚本 `validate_report.py`（207 行）：第 7 项是 `"<script" not in html_page.lower()`；
第 8 项检查外部资源引用；第 9/10 项对 HTML 与 report.json 做 secrets 扫描
（命中均为空）；第 12–14 项为 P07 trace 重放与核对（见 §5）。

---

## 5. P07 trace 离线重放结果（4 条明细）

trace 任务：`P07_missing_base`（protocol 簇、holdout；
`required_material: ["limit_cents", "status", "revision_note"]`；
`runs_total: 36` = 6 条件 × 2 供应商 × 3 重复）。
机制（`report.json` 的 `trace.mechanism` 原文大意）：
B1 只发 `required_fields`（`limit_cents`、`status`），丢掉 `revision_note`，
接收方无法复制、verifier 失败；B5（W10 编译器）交付完整 required material
（含 `revision_note`），接收方复制后通过。差异在交付的材料，不在模型能力——
两臂用的是同一批模型。

4 条明细运行（均 repeat 1、cold stratum；当场读自 `report.json` 的
`trace.runs`，字节数与通过状态与 validation 第 12 项的 detail 一致）：

| # | key | 供应商 | 条件 | bytes_sent | 通过 |
| --- | --- | --- | --- | --- | --- |
| 1 | `deepseek\|P07_missing_base\|B1_native_handoff\|1` | deepseek | B1_native_handoff | 41 | **失败**（`score.passed: false`，`completeness.missing: ["revision_note"]`） |
| 2 | `openai\|P07_missing_base\|B1_native_handoff\|1` | openai | B1_native_handoff | 41 | **失败**（同上） |
| 3 | `deepseek\|P07_missing_base\|B5_relaypatch\|1` | deepseek | B5_relaypatch | 2,206 | **通过** |
| 4 | `openai\|P07_missing_base\|B5_relaypatch\|1` | openai | B5_relaypatch | 2,206 | **通过** |

即：**B1 41 字节、失败；B5 2,206 字节、通过**——两供应商各自复现同一对比，
与机制陈述一致。B1 明细的 `user_evidence` 为 190 字节
（`answer_fields` 含 `limit_cents` / `status` / `revision_note`，
但 `material` 中只有 `limit_cents: 30000`、`status: "approved"`，
无 `revision_note`）；B1 deepseek 明细：延迟 2.542 秒、priced `"0"`、
`provider_request_id: "chatcmpl-26b2725d8225e383"`、
`returned_model: "deepseek-v4.1-flash"`、`resolved_revision: "unknown"`，
答案 `{"limit_cents": 30000, "status": "approved"}`（缺 `revision_note`）。

per-condition（P07 的 36 条记录汇总）：B0 6/6 通过、B1 0/6、B2 0/6、
B3 0/6、B5 6/6、naive 6/6。

prompt hash 核对：4 条明细的 `request_structure.system_prompt_sha256`
均为 `sha256:15f8712106715bcb7baf4c5d583caa36bbc02f60f8bb6876c0158fbfbf40dace`，
与冻结值（`live3_preregistration.json` 的 prompt hash、
`report.json` 的 `experiment.prompt_sha256`）一致；
validation 第 13 项 `trace_prompt_hash_matches_frozen` 通过，
第 14 项确认 JSONL 中 P07 记录恰为 36 条、trace 明细恰为 4 条。
构建脚本 stdout 亦实测：`trace replay all match: True`。

---

## 6. `relaypatch/tests/test_report.py`（测试数与实跑结果）

文件 281 行，3 个测试类、**6 个测试**（当场 `grep -c "def test"` = 6）：

| 类 | 测试 | 行 |
| --- | --- | --- |
| `TestReportBuild`（181 行起） | `test_fixture_report_builds_and_replays` | 182 |
| `TestReportBuild` | `test_tampered_totals_fail_closed` | 203 |
| `TestAttemptGaps`（218 行起） | `test_gap_classification` | 219 |
| `TestReportHtml`（236 行起） | `test_html_has_no_script_and_no_external_refs` | 247 |
| `TestReportHtml` | `test_html_figures_carry_units_and_samples` | 261 |
| `TestReportHtml` | `test_html_is_self_contained` | 273 |

实跑（证据员 B 当场执行，零模型调用）：系统 Python 3
`python3 -m unittest tests.test_report`（在 `relaypatch/` 目录下），
**6 个测试全部通过，0.525 秒，`OK`**（`Ran 6 tests`）。
注：系统 Python 3 无 pytest 模块（`python3 -m pytest` 报
`No module named pytest`），故用 unittest 运行；测试本身是
`unittest.TestCase`，与运行器无关。

---

## 7. 与报告文字不符之处

- 本证据核对范围内，`report.json` 的 headline / comparisons / costs /
  failures / events / trace / limitations / cross_checks 数字与
  `live3_run.json` / `live3_verdict.json` / JSONL 磁盘值一致，
  validation 15 项全过，**未发现 W13 自身的数字不符**。
- 唯一沿用下来的措辞问题（源头在 W12，不在 W13）：
  `report.json` 的 `failures.note` 与 verdict reason 沿用了 W12 的
  “harness-error 运行被排除”与“live cost measured”说法；
  代码实测见证据 (g) §4.3–§4.4 与 §6 D-G1/D-G2：harness-error 行计入
  分母并计为失败；`live_cost_measured` 结构化字段为 `false`。
  W13 的验证（第 3 项 `verdict_matches`）只核对 verdict 与冻结聚合一致，
  不评判 reason 的措辞，故该问题不在 15 项检查的覆盖范围内。
