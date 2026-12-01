# RelayPatch R2 补审包证据 (c) —— live2 / live3 预注册、任务清单、随机种子、冻结时间线

- 证据员：A（离线文件工作；零模型调用；未发浏览器任务；未碰 ChatGPT；未改任何冻结文件；未写 `progress.json` / `review_package.md` / `MEMORY.md`）
- 工作根目录：`~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`（下文相对路径均以此为根）
- 取证时间：2026-11-28 ~21:22–21:40 GMT（UTC；磁盘 `mtime` 一律按 UTC 列出）
- 方法：全部数字均为本次从磁盘实测（`cat` 原文件、`json.load`、`hashlib` 复算、逐行扫描 `*.jsonl` 的 `utc_time`），不只信 `.md` 报告文字；报告文字与磁盘不符处以磁盘为准，见 §5。预注册关键字段为原文摘录（JSON 值原样抄录，含英文原文）。

## 1. 预注册关键字段原样摘录

### 1.1 live2 预注册 —— `artifacts/W12/live2_preregistration.json`（8,274 B）

| 字段 | 原值 |
|---|---|
| `schema_version` | `relaypatch.handoff/0.1` |
| `experiment_id` | `RP-W12-20261128-live2` |
| `generated_by` | `artifacts/W12/make_live2_preregistration.py` |
| `checked_on` | `2026-11-28` |
| `python` / `platform` | `3.12.3` / `Linux-7.0.0-44-generic-x86_64-with-glibc2.39` |
| `git_sha` / `git_note` | `null` / `no git repository covers this work; the frozen reference is the task-list hash below, not a commit` |
| `amends` | `artifacts/W12/preregistration.json (frozen; this is a new experiment version, not an edit of it)` |
| `authorization.source` | `Sam, RelayPatch side chat, 2026-11-28 13:01 GMT` |
| `authorization.words` | `继续跑测试 没问题了就提交` |
| `authorization.prior_authorization` | `Sam, 2026-11-26: '没有预算 跑就完了' — no budget cap — still in force` |
| `authorization.interpretation` | `Continue running tests; if no problems, proceed to submission. This segment expands and freezes the formal sample only and runs no live calls.` |
| `task_list_sha256` | `sha256:221045bf9907f000e6085fa3a038b925a067864ece457eaa71b02dd3262549a8` |
| `task_list` | `artifacts/W12/live2_tasks.json` |
| `tasks` | `6805` |
| `clusters.protocol` | calibration `2917`，holdout `972` |
| `clusters.structured` | calibration `1944`，holdout `972` |
| `conditions` | `B0_single_agent`、`B1_native_handoff`、`B2_native_cache`、`B3_rule_reference`、`B5_relaypatch`、`naive_full_history` |
| `teaching_only` | `naive_full_history` |
| `unsupported_conditions` | `B6_native_token_kv`、`B7_heterogeneous` |
| `not_run_conditions` | `B4_leanctx` |
| `versions.model` / `model_note` | `null` / `no live model in the offline expansion; the live arms are frozen below and BLOCKED on the cost guard until resolved` |
| `frozen_models` | openai `gpt-6-luna`；deepseek `deepseek-flash` |
| `seed` | `20261128` |
| `repeats_per_task` | `3` |
| `jobs_planned` | `244980` |
| `cache_strata` | `cold (repeat 1, empty cache)`、`hot (repeats 2-3, warmed cache)` |
| `non_inferiority_bound_pp` | `2` |
| `alpha_one_sided` | `0.05`（字符串 `"0.05"`） |
| `power` | `0.80`（字符串 `"0.80"`） |
| `formal_n` | `6805` |
| `formal_n_note` | `04 §6 conservative recomputation from the live1 run: Wilson upper bound on the observed paired disagreement rate, B5 vs B1 (8/28 tasks disagreed, Wilson upper 0.440, N = 6,805). This experiment IS the formal sample.` |
| `prompt.version` | `2` |
| `prompt.system_prompt_sha256` | `sha256:15f8712106715bcb7baf4c5d583caa36bbc02f60f8bb6876c0158fbfbf40dace` |
| `prompt.response_format` | `{"type": "json_object"}` |
| `prompt.system_prompt`（全文） | `You are the receiving agent in a task handoff. The user message is a JSON object with three keys: "objective" (what the task asks for), "material" (the material delivered to you), and "answer_fields" (the field names your reply must contain). The material is either a flat JSON object of fields or a list of items; for a list, each item's data field name is in its source.field and its value is in its content. Reply with exactly one flat JSON object whose keys are exactly the answer_fields: copy each delivered field exactly with the same value, and compute the remaining fields from the material. Do not add explanations, do not nest the material, and do not add any text outside the JSON object. Do not invent a value for a field that was not delivered; leave absent fields out.` |
| `prompt.user_evidence` | `canonical JSON of {"objective", "material", "answer_fields"}; "material" is exactly the payload bench.baselines.strategies.build_payload returns for that condition` |
| `cost_guard.guard_usd` | `100`（字符串 `"100"`） |
| `cost_guard.estimate` | `172.6772733000000000000000`（美元，保守估计） |
| `cost_guard.guard_passed` | `false` |
| `cost_guard.live_run_blocked` | `true` |
| `cost_guard.block_reason` | `conservative estimate $172.68 exceeds the $100 stop rule from the task brief; do not start the live run until this is resolved` |
| `cost_guard.measured_cross_check` | live1 实测 $0.000179/call，线性外推 244,980 calls ≈ $43.92；按实测输出 252 tokens/call 重算 ≈ $58.57（峰值价）/ ~$38（deepseek 非峰值价）；800 tokens/call 的假设未为过 guard 而改动 |
| `prices`（价表，`checked_on` 2026-11-26） | openai `gpt-6-luna`：input $0.10 / cached $0.01 / output $0.50 每 1M tokens；deepseek peak `deepseek-flash`：$0.30 / $0.006 / $1.20；deepseek off-peak：$0.15 / $0.003 / $0.60；来源分别为 `https://platform.openai.com/docs/pricing` 与 `https://api-docs.deepseek.com/quick_start/pricing`；`invoice: unknown until the providers bill it; never 0`；unknown 成本：`cache_storage`、`cache_write`、`cpu`、`gpu`、`network`、`invoice` |
| `exclusion_rules` | `a run is excluded only if the harness itself errors; excluded runs are listed with their reason, never silently dropped` |
| `holdout_rule` | `no threshold, model, prompt, or selection is tuned on the holdout split; a change after seeing holdout results is a new experiment version` |
| `primary_comparisons` | `B5_relaypatch vs B1_native_handoff`；`B2_native_cache vs B1_native_handoff`；`B3_rule_reference vs B1_native_handoff` |
| `verdict_rule` | `INCONCLUSIVE unless live quality and live cost are both measured on the formal sample; thresholds are never relaxed after the fact; repeats are not independent samples` |
| `model_calls_performed` | `0` |

`task_list_note` 原文：`relaypatch.canonical.digest cannot hash this list (canonical() caps a single JSON value at 1,048,576 bytes / 4,096 items; the list is ~4.17 MB / 6,805 items). The hash uses the same byte serialization via hashlib (generate_live2_tasks.list_sha256); on the frozen 28 it agrees with canonical.digest (sha256:08518282b2609...).`

### 1.2 live3 预注册 —— `artifacts/W12/live3_preregistration.json`（13,823 B）

与 live2 相同的字段只列差异值；其余字段（clusters、conditions、NI bound、alpha、power、formal_n、prompt v2 及 system_prompt_sha256、primary_comparisons、verdict_rule 等）与 live2 逐字相同。

| 字段 | 原值 |
|---|---|
| `experiment_id` | `RP-W12-20261128-live3` |
| `generated_by` | `artifacts/W12/make_live3_preregistration.py` |
| `amends` | `artifacts/W12/live2_preregistration.json (frozen; this is a new experiment version, not an edit of it)` |
| `authorization.source` | `Sam, RelayPatch side chat, 2026-11-28 ~16:14 GMT` |
| `authorization.words` | `换吧 最好能直接继承` |
| `authorization.interpretation` | `Inherit the live2 progress: carry the openai arm (same model, endpoint, prompt, tasks) into live3 without re-running it, and re-run the deepseek arm on the free WorkBuddy relay instead of topping up the official DeepSeek account (balance CNY 67.64 vs ~$26.50 still needed).` |
| `task_list_sha256` | `sha256:221045bf9907f000e6085fa3a038b925a067864ece457eaa71b02dd3262549a8`（与 live2 同一任务清单，未重新生成） |
| `task_list` | `artifacts/W12/live2_tasks.json` |
| `frozen_models` | openai `gpt-6-luna`；deepseek **`deepseek-v4.1-flash`**（live2 为 `deepseek-flash`） |
| `frozen_routes.openai` | `direct official API (openai SDK default base URL); unchanged from live2` |
| `frozen_routes.deepseek` | `WorkBuddy reverse proxy on Sam's PC, http://100.94.215.83:5390/v1, reached through the 3130 tunnel proxy; authenticated with the WorkBuddy relay key, NOT the official DeepSeek key. The official DeepSeek API is never called in live3. The 'deepseek' label in live3 refers to the model id deepseek-v4.1-flash as served by the relay, not to the official deepseek-flash endpoint live2 used.` |
| `relay_verification.checked_at_utc` | `2026-11-28T16:22:06Z`；health 200 `{"status":"ok","signed_in":true,"domain":"www.workbuddy.ai","upstream":"workbuddy-ai"}`；`/v1/models` 200、81 个模型、`bare_id_listed: false`、`opencode_free_listed: true`；裸 id 实测调用 200、1.513s、返回模型 `deepseek-v4.1-flash`、17 tokens、credit 0、quota 0%、`quota_reset_at_utc: 2026-11-28T21:10:04Z` |
| `seed` | **`20261129`**（live2 为 20261128） |
| `seed_change`（见 `inheritance`） | `live2 seed 20261128 -> live3 seed 20261129. The seed changes only the per-task condition-order shuffle (job order), never a per-job input, prompt, or score. Verified: all 48,876 carried records' offline fields (bytes_sent, bytes_total, cache_hit_bytes, completeness) are identical under the live3 offline reference (0 mismatches; artifacts/W12/verify_live3_carried.py), and every carried key is a valid live3 job key.` |
| `cost_guard.estimate` | `12.13046159446556955475236580`（美元） |
| `cost_guard.guard_passed` | `true` |
| `cost_guard.live_run_blocked` | `false` |
| `cost_guard.estimate_method` | `per-cell mix-aware, from the carried live2 openai means: carried spent $4.5853060 + remaining 38,766 protocol jobs at $0.0000659588/call + remaining 34,848 structured jobs at $0.0001431416/call; deepseek $0 (122,490 jobs at the relay's measured credit-0 price). Expected live3 total ~$12.13 (openai only).` |
| `cost_guard.guards_enforced` | (a) ≥1,000 jobs 后每 100 jobs：按 (family, provider) 单元外推总价 > $100 即停；(b) ≥1,000 priced calls 后每 100 priced calls： trailing-1,000-call 均值 > 该窗口期望均值 2 倍即停（全 deepseek 窗口期望均值 $0，比值未定义，不触发 (b)，guard (a) 兜底） |
| `prices.deepseek_proxy_free` | provider `deepseek`、model `deepseek-v4.1-flash`，input/cached/output 费率全为 `0`；来源 `WorkBuddy relay verification artifacts/W12/proxy_check.json: real call 200 OK, credit 0`；说明：`The relay table is all-zero because the relay charges 0 credits per call (verified by real calls); it is a measured zero, not an unknown.` |
| `inheritance.openai_carried_records` | `48876`（来自 live2，实验 ID 保留 `RP-W12-20261128-live2`，每条带 `provenance.carried_from == "live2"`） |
| `inheritance.openai_carried_spent_usd` | `4.5853060` |
| `inheritance.openai_carried_dataset` | `artifacts/W12/results/live3_runs.jsonl`（live3 数据集自包含） |
| `inheritance.deepseek_not_carried.live2_deepseek_records_left_behind` | `41990`；理由：live2 deepseek 记录是官方 API 调用（`deepseek-flash`），live3 deepseek 臂是另一服务路径（relay，`deepseek-v4.1-flash`，$0），不同服务路径下测得的行为不能混在同一 `deepseek` 标签下，故 122,490 个 live3 deepseek jobs 全部在 relay 上新跑 |
| `limitations_disclosed` | 三条原文：(1) openai 臂的 holdout 数据在 live2 下收集、部分结果在 live3 冻结前已被观察；换 deepseek 路由的决定与 openai 结果无关，未据此调任何设计/阈值/prompt/选择；(2) live2 与 live3 的 deepseek 臂不是同一臂，跨版本 deepseek 比较不是同臂比较；(3) live2 整体仍为 INCONCLUSIVE 部分样本（90,866 条记录），除上述 carried openai 记录外其数据不进入 live3 汇总 |
| `model_calls_performed` | `0`；`model_calls_performed_note`：`New calls made under live3 only. The 48,876 carried openai calls were performed under live2 and are recorded in the inheritance section, not here.` |

### 1.3 live1 基线（对照用，非本轮预注册对象）

`artifacts/W12/preregistration.json`（live1，`experiment_id: RP-W12-20261125`，2,811 B）：28 个任务，任务清单 hash `sha256:08518282b2609645a61a92c3e77c7524835bad70be050ee5978f49b426ff6bb6`，prompt v2（与 live2/live3 同一 system_prompt，同一 sha256 `15f87121…`），模型 openai `gpt-6-luna` / deepseek `deepseek-flash`，种子见 `live_run.json`（bootstrap_seed `20261125`）。`artifacts/W12/live_preregistration_addendum.json`（8,233 B）为 live1 的补充记录。

## 2. `live2_tasks.json` 实测

### 2.1 记录数与 hash 核对

| 项目 | 实测值 |
|---|---|
| 文件 | `artifacts/W12/live2_tasks.json`，6,177,232 B |
| 记录数 | **6,805**（JSON 顶层 list；与任务书预期一致） |
| 文件原始字节 sha256 | `01a2b15ec51c6ea235640ee2dfd9cdc6c80f099110ddb9f237b7e08cf03a75d6` |
| 预注册声称的 `task_list_sha256` | `sha256:221045bf9907f000e6085fa3a038b925a067864ece457eaa71b02dd3262549a8` |
| 按 `generate_live2_tasks.list_sha256` 口径重算 | **`sha256:221045bf9907f000e6085fa3a038b925a067864ece457eaa71b02dd3262549a8`**（与预注册声称逐字一致） |

**口径说明（重要）：** 文件原始字节 hash（`01a2b15e…`）与预注册 hash（`221045bf…`）不同是**预期内**的，不是错误。预注册 hash 不是对文件原始字节求的，而是对任务列表的 canonical 紧凑序列化求的（`json.dumps(tasks, sort_keys=True, ensure_ascii=False, separators=(",", ":"))`，本次重算得 4,166,853 字节）；磁盘文件本身是 `indent=2` + 末尾换行格式（6,177,232 B）。生成器 `generate_live2_tasks.py` 第 100–114 行（`list_sha256`）与校验文档 `live2_tasks_validation.md` §7 均明确记载此口径，且在冻结 28 任务上两种算法结果一致（`sha256:08518282b2609…`）。

### 2.2 分簇 / 分层数量（实测，与预注册逐项一致）

| 簇 | 总数 | calibration | holdout | 构成 |
|---|---|---|---|---|
| protocol | 3,889 | 2,917 | 972（25%） | 16 冻结 + 3,873 新 |
| structured | 2,916 | 1,944 | 972（1/3） | 12 冻结 + 2,904 新 |
| **合计** | **6,805** | **4,861** | **1,944** | 28 冻结 + 6,777 新 |

字段核对：11 个键全员具备（`task_id`、`cluster`、`split`、`kind`、`objective`、`object`、`history`、`required_fields`、`required_material`、`expected`、`control_op` 各 6,805 个）；`template` 键 6,777 个具备、28 个缺失——缺失的恰为前 28 个冻结任务（冻结任务不带 `template`，与生成器/校验脚本的定义一致）；`task_id` 6,805 个唯一；前 28 条与 `relaypatch/bench/tasks.py` 的 `TASKS` 逐项相等（本次实测 `tasks[:28]==TASKS` 为 True），冻结 hash `sha256:08518282b2609645a61a92c3e77c7524835bad70be050ee5978f49b426ff6bb6` 完好。

### 2.3 Extra-material（多余材料）数量（独立重算）

定义：`required_material` 严格多于 `required_fields` 的任务（即该任务向接收方多传了必需字段之外的材料；多余字段须在任务 `object` 内实际存在）。

| 范围 | 带多余字段（本次重算） | 校验文档记载 | 是否一致 |
|---|---|---|---|
| protocol 新任务 | 484 / 3,873（12.50%） | 484 / 3,873（12.50%） | 是 |
| structured 新任务 | 1,936 / 2,904（66.67%） | 1,936 / 2,904（66.67%） | 是 |
| **全部任务** | **2,430 / 6,805（35.71%）** | 2,430 / 6,805（35.71%） | 是 |

分簇合计：protocol 多余 486 个（484 新 + 2 冻结 P07、P15），structured 多余 1,944 个（1,936 新 + 8 冻结 S01、S02、S06、S07、S08、S09、S10、S11），冻结多余合计 10 个，与 `live2_validation.json` 的记载一致。按分层：protocol calibration 351 / holdout 135；structured calibration 1,315 / holdout 629。

校验结论（`artifacts/W12/live2_validation.json`，`all_checks_passed: true`，19 项检查全部通过；`live2_tasks_validation.md`）：去重 digest 全集唯一（0 重复）；16 个控制操作全部通过；离线 harness 40,830 次运行中 B0、B5、`naive_full_history` 各 6,805/6,805 通过，B1/B2/B3 各失败恰好 2,430 个且失败集合与多余材料任务集合对称差为 0。

## 3. 冻结时间线（磁盘 mtime，UTC；按时间排序）

| 时间（UTC） | 文件 | 字节 | 内容时间 / 状态 |
|---|---|---|---|
| 2026-11-21T15:23:10Z | `tasks/work_packages.json` | 53,596 | 冻结（W00–W27 定义；MANIFEST 校验一致，未改动） |
| 2026-11-21T15:24:42Z | `MANIFEST.sha256` | 9,604 | **交付冻结快照**；W00 冻结后未再改动（见证据 b §3） |
| 2026-11-25T22:45:12Z | `artifacts/W12/preregistration.json`（live1） | 2,811 | live1 预注册冻结；其后未改动 |
| 2026-11-26T20:25:56Z | `artifacts/W12/live_preregistration_addendum.json` | 8,233 | live1 补充记录 |
| 2026-11-26T20:38:28Z | `artifacts/W12/results/live_runs.jsonl`（live1） | 2,420,410 | live1 运行结束（最后 attempt 20:38:08Z，见 §4）；其后未改动 |
| 2026-11-26T20:44:19Z | `artifacts/W12/results/live_run.json`（live1） | 3,037,265 | live1 汇总；其后未改动 |
| 2026-11-28T13:10:00Z | `artifacts/W12/generate_live2_tasks.py` | 17,433 | live2 任务生成器（种子 20261128） |
| 2026-11-28T13:10:04Z | `artifacts/W12/live2_tasks.json` | 6,177,232 | **冻结**：生成后未再改动；hash 复算与预注册一致（§2.1） |
| 2026-11-28T13:10:09Z | `artifacts/W12/live2_validation.json` | 227,268 | 任务清单校验聚合；其后未改动 |
| 2026-11-28T13:12:06Z | `artifacts/W12/make_live2_preregistration.py` | 11,331 | live2 预注册生成器 |
| 2026-11-28T13:12:07Z | `artifacts/W12/live2_preregistration.json` | 8,274 | **冻结**：生成后未再改动；内容时间 `checked_on: 2026-11-28` |
| 2026-11-28T14:42:44Z | `artifacts/W12/results/live2_run.json` | 15,823,120 | **过期快照**：写于 guard trip 后（见 §4/§5），只覆盖前 50,319 条记录；其后未更新 |
| 2026-11-28T14:45:05Z | `artifacts/W12/live2_guard_trip.json` | 4,333 | guard (b) 触发 + 死锁 + 杀进程记录（trip ~14:25 GMT，kill ~14:40 GMT） |
| 2026-11-28T16:12:32Z | `artifacts/W12/live2_cost_note.md` | 9,399 | live2 成本说明 |
| 2026-11-28T16:15:04Z | `artifacts/W12/live2_progress.json` | 1,006 | live2 进度快照（`jobs_done: 90800`，`updated_at: 2026-11-28T16:15:04Z`） |
| 2026-11-28T16:15:09Z | `artifacts/W12/results/live2_runs.jsonl` | 218,968,874 | live2 运行记录最后写入（最后 attempt 16:15:04Z）；其后未改动 |
| 2026-11-28T16:31:49Z | `artifacts/W12/make_live3_preregistration.py` | 23,111 | live3 预注册生成器 |
| 2026-11-28T16:31:59Z | `artifacts/W12/live3_preregistration.json` | 13,823 | **冻结**：生成后未再改动；relay 核验时间 `2026-11-28T16:22:06Z` 在其内容中 |
| 2026-11-28T19:08:17Z | `artifacts/W12/results/live3_runs.jsonl` | 636,399,015 | live3 运行记录最后写入（最后 attempt 19:08:11Z）；其后未改动 |
| 2026-11-28T19:54:22Z | `artifacts/W12/live3_cost_note.md` | 16,482 | live3 成本说明 |
| 2026-11-28T19:54:55Z | `artifacts/W12/results/live3_run.json` | 5,743,514 | live3 汇总（完整 244,980 记录） |
| 2026-11-28T19:54:55Z | `artifacts/W12/results/live3_verdict.json` | 3,278 | live3 裁决：`PASS`（另含 `strict_reading_verdict: INCONCLUSIVE`，见 §4） |
| 2026-11-28T19:54:55Z | `artifacts/W12/live3.md` | 6,871 | live3 运行说明 |
| 2026-11-28T20:26:14Z | `artifacts/W13/report.json` | 25,935 | W13 报告 |
| 2026-11-28T20:26:38Z | `artifacts/W13/report_validation.json` | 1,937 | W13 报告校验 |
| 2026-11-28T20:38:27Z | `relaypatch/pyproject.toml` | 1,010 | W14 前最后一次修改（MANIFEST mismatch 文件之一） |
| 2026-11-28T20:45:58Z | `relaypatch/dist/…whl` 与 `artifacts/W14/release_candidate/…whl` | 各 103,662 | W14 wheel（hash 见证据 b §2） |
| 2026-11-28T20:47:59Z | `artifacts/W14/capability_matrix.json` | 5,685 | W14 能力矩阵 |
| 2026-11-28T20:49:02Z | `artifacts/W14/release_decision.md` | 5,189 | W14 发行决定 |
| 2026-11-28T20:49:28Z | `artifacts/W14/release_candidate.md` | 3,183 | W14 发行候选说明 |
| 2026-11-28T20:50:08Z | `tasks/progress.json`、`tasks/NEXT_ACTION.md` | 29,556 / 29,164 | 进度同步（`overall_status: W14_DONE`） |
| 2026-11-28T20:54:25Z | `artifacts/R1/review_package.md` | 17,028 | R1 审阅包 |
| 2026-11-28T21:22–21:26Z | `artifacts/R2/recompute_p2.py`、`p2_recheck.json`、`sensitivity.py`、`sensitivity.json` | 6,197 / 6,306 / 10,666 / 8,593 | R2 并发写入中（非冻结；本证据文件亦写入同一目录，见证据 b §1.1） |

冻结判断小结：

- **冻结后未再改动**（mtime 早于其后所有相关工作、且内容 hash 与引用一致）：`MANIFEST.sha256`、`tasks/work_packages.json`、live1 全部文件、`live2_tasks.json`、`live2_preregistration.json`、`live3_preregistration.json`、`live2_validation.json`、`live2_runs.jsonl`（16:15:09 后无写入）、`live3_runs.jsonl`（19:08:17 后无写入）。
- **非冻结 / 持续更新**：`tasks/progress.json`、`tasks/NEXT_ACTION.md`（跟踪文件，W14 结束时最后同步）；`artifacts/R2/`（R2 进行中）。
- **已过期、未更新**：`artifacts/W12/results/live2_run.json` 与 `live2_verdict.json`（均写于 14:42:44，见 §5 差异 #1）。

## 4. live2 / live3 的 run window（从 JSONL 实测抽样核对）

方法：对三个 `*.jsonl` 全文件提取全部 `attempts[].utc_time`（`grep -o` 后排序取首尾；live3 另用 Python 逐行解析，按 `experiment_id` 区分 carried 与 fresh 记录独立求窗口；行首/行尾记录逐条核对）。

| 实验 | JSONL 文件 | 记录数（行数） | attempt 时间窗口（JSONL 实测） |  distinct 秒数 |
|---|---|---|---|---|
| live1（RP-W12-20261125） | `results/live_runs.jsonl` | 1,008 | **2026-11-26T20:26:15Z → 2026-11-26T20:38:08Z** | 533 |
| live2（RP-W12-20261128-live2） | `results/live2_runs.jsonl` | 90,866 | **2026-11-28T13:22:03Z → 2026-11-28T16:15:04Z** | 5,628 |
| live3 全部记录 | `results/live3_runs.jsonl` | 244,980 | **2026-11-28T13:22:03Z → 2026-11-28T19:08:11Z** | 13,369 |
| live3 仅 fresh 记录（`experiment_id` = live3） | 同上 | 196,104 | **2026-11-28T16:33:31Z → 2026-11-28T19:08:11Z** | — |
| live3 仅 carried 记录（`experiment_id` = live2） | 同上 | 48,876 | 2026-11-28T13:22:03Z → 2026-11-28T16:15:04Z（与 live2 窗口一致） | — |

逐项核对：

- **live1**：`live_run.json` 的 `run_window`（`first_attempt_utc: 2026-11-26T20:26:15Z`，`last_attempt_utc: 2026-11-26T20:38:08Z`）与 JSONL 实测完全一致；provider 分布 deepseek 504 / openai 504；裁决 `INCONCLUSIVE`（28 任务样本，formal N 未达）。
- **live2**：provider 分布 deepseek 41,990 / openai 48,876（合计 90,866，与 live3 预注册 `limitations_disclosed` 所称“live2 整体仍为 INCONCLUSIVE 部分样本（90,866 条记录）”一致）；key 唯一 90,866 / 90,866（0 重复）。首行记录 attempt 时间 13:22:03Z，末行记录 16:15:04Z。**但 `live2_run.json` 自称的 `run_window` 为 13:22:03Z → 14:25:34Z、records 50,319——与 JSONL 实测不符，见 §5 差异 #1。**
- **live2 唯一多 attempt 记录**：第 78,327 行，`deepseek|S2405_date_filter_tz|B3_rule_reference|1`：attempt 1 于 15:49:39Z `transport_error`（timeout，60.418s，reservation held $0.0442368），attempt 2 于 15:50:44Z 成功（12,093 output tokens，其中 reasoning 12,016）。全文件仅此 1 条含 `"attempt": 2` 的记录。
- **live3**：fresh 记录 196,104 条（openai 73,614 + deepseek 122,490），carried 记录 48,876 条（全为 openai），合计 244,980 = `jobs_planned`，key 唯一 244,980 / 244,980（0 重复）。fresh 窗口经独立重算为 **16:33:31Z → 19:08:11Z**，与 `live3_run.json` 的 `live3_fresh_attempts_window`（`first_attempt_utc: 2026-11-28T16:33:31Z`，`last_attempt_utc: 2026-11-28T19:08:11Z`）逐字一致；全文件窗口首值 13:22:03Z 来自 carried 的 live2 记录，`live3_run.json` 对此有明确注释。fresh 多 attempt 记录 3 条，与 `live3_run.json` 的 `attempts_per_run: {"0": 263, "1": 244714, "2": 3}` 一致。
- **live3 裁决**（`live3_verdict.json` 原文）：`verdict: PASS`，理由为正式样本完整（6,805 任务）、对账总成本 $12.1531821（JSONL 定价 $12.1305367 + 重跑 jobs 首 attempt 成本 $0.0226454）、410 runs 成本未知（held reservations $0.9551872 兜底）、三个主比较的单侧 95% 下界均超过 −2pp 界。**但同一文件另有字段 `strict_reading_verdict: INCONCLUSIVE`**（严格读法下的裁决），与 `verdict: PASS` 并存——请父 agent 注意此双重表述，裁决口径以该文件原文为准。主比较：B5 vs B1 +18.82pp（下界 18.07）、B2 vs B1 −0.02pp（下界 −0.20）、B3 vs B1 +11.35pp（下界 10.77）。
- **live2 裁决**（`live2_verdict.json`，14:42:44 写就）：`INCONCLUSIVE`，理由为 194,661 runs 缺失、50,319 记录 vs 计划 244,980、账本结算与运行记录不匹配。注意该裁决描述的是 50,319 条记录的快照状态（见 §5 差异 #1），不是最终 90,866 条 JSONL 的状态。

## 5. 与报告文字不符之处（以磁盘为准）

1. **`live2_run.json` 与 `live2_verdict.json` 是过期快照，与最终 `live2_runs.jsonl` 不符。** 两个文件均写于 2026-11-28T14:42:44Z，自称 records 50,319、run window 截至 14:25:34Z、缺失 194,661 keys、裁决 INCONCLUSIVE；而磁盘上的 `live2_runs.jsonl` 实际为 90,866 行、窗口截至 16:15:04Z。原因在磁盘上有据可查：`live2_guard_trip.json` 记载 cost guard (b) 于 ~14:25 GMT 触发、runner 死锁、~14:40 GMT 被杀；其后 runner 在修复 guard 锁（`threading.RLock`）后恢复运行，JSONL 从 50,319 继续长到 90,866（`live2_progress.json` 16:15:04Z 记 `jobs_done: 90800`），但 `live2_run.json` / `live2_verdict.json` 未重新生成。**引用 live2 的 run 汇总数字时应以 JSONL 实测（90,866 行）为准，或明确注明引用的是 50,319 条快照。** live3 预注册引用的 live2 总数 90,866 与 JSONL 一致，不受此影响。
2. **`live2_progress.json` 的 `jobs_done`（90,800）与 JSONL 行数（90,866）差 66。** 进度文件 mtime 16:15:04Z，JSONL mtime 16:15:09Z，相差 5 秒；最可能的解释是最后 66 条记录在最后一次进度快照之后写入，但文件本身未证明这一点——仅作观察记录，不作定论。key 唯一性已核对（90,866 唯一、0 重复），故这 66 条不是重复键。
3. **文件原始字节 hash ≠ 预注册 hash（已解释，非错误）。** `live2_tasks.json` 原始字节 sha256 为 `01a2b15e…`，而预注册记录 `221045bf…`；后者是对 canonical 紧凑序列化的 hash（§2.1），本次按生成器同款代码重算逐字一致。引用任务清单 hash 时必须注明口径，不得把文件字节 hash 当作预注册 hash。
4. **其余核对点与报告文字一致，无不符：** 任务清单 6,805 条、分簇/分层计数、extra-material 2,430（35.71%）、冻结 28 逐项相等、live3 fresh 窗口 16:33:31Z–19:08:11Z、live3 记录总数 244,980 = jobs_planned、carried 48,876 / fresh 196,104 的构成、live1 窗口，均与 `.md` / `.json` 报告文字及预注册原文一致。

## 附：本文件未做的事

未运行任何 live 调用；未改写预注册、任务清单、运行记录、`progress.json`、`review_package.md` 及任何冻结文件；未调用任何模型；未发浏览器任务。唯一写入的文件是本证据文件与姊妹文件 `artifacts/R2/evidence_b_manifest.md`。
