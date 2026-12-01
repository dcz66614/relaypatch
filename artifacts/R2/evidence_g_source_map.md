# RelayPatch R2 证据 (g)：live2/live3 runner、评分器、聚合器、裁决器源码指引

证据员 B（离线文件工作，零模型调用）。工作目录
`~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`。
本文件所有行号均为 2026-11-28 当场对磁盘文件实测（`grep -n` / 分段阅读），
不是转述报告文字；数字以 `artifacts/W12/results/live3_run.json` /
`live3_verdict.json` 磁盘值为准。凡报告文字与磁盘/代码不符处，见 §6，
以磁盘为准。

文件规模（`wc -l` 实测）：

| 文件 | 行数 |
| --- | --- |
| `artifacts/W12/run_live2.py` | 1,016 |
| `artifacts/W12/run_live3.py` | 1,278 |
| `relaypatch/bench/compare.py` | 402 |
| `relaypatch/bench/tasks.py` | 168 |
| `artifacts/W12/make_live3_results.py` | 1,215 |
| `artifacts/W12/verify_live3_independent.py` | 225 |

冻结引用（聚合器 `make_live3_results.py:250-262` 内断言核对）：
实验 `RP-W12-20261128-live3`；任务 6,805 个；
任务列表 hash `sha256:221045bf9907f000e6085fa3a038b925a067864ece457eaa71b02dd3262549a8`；
prompt hash 与预注册一致（`prompt_hash()` 比对，`make_live3_results.py:260-262`）；
总作业数 `TOTAL_JOBS = 244980`（= 6,805 任务 × 6 条件 × 3 重复 × 2 供应商）。

---

## 1. Runner：`artifacts/W12/run_live2.py` 与 `run_live3.py`

### 1.1 常量与实验标识（两文件基本相同，种子不同）

| 项 | live2 行号 | live3 行号 | 值 |
| --- | --- | --- | --- |
| `EXPERIMENT_ID` | 128 | 173 | live2 `RP-W12-20261128-live2` / live3 `RP-W12-20261128-live3` |
| `SEED` | 129 | 174 | live2 `20261128` / live3 `20261129` |
| `TOTAL_JOBS` | 130 | 175 | `244980` |
| `DEFAULT_WORKERS` | 143 | 195 | `16` |
| 重试上限 | 144–146 | 196–198 | rate-limited 3 / timeout 2 / server-error 2 |
| `CIRCUIT_BREAKER_CONSECUTIVE` | 147 | 199 | `10`（仅非限速传输错误计数） |
| `CHUNK_SIZE` | —（live2 无分块概念的同名常量；见 main 循环） | 200 | `2000` |
| `GUARD_MIN_JOBS` / `GUARD_MIN_PRICED` / `GUARD_CHECK_EVERY` / `GUARD_EXTRAPOLATED_USD` | 149–152 | 201–204 | `1000` / `1000` / `100` / `Decimal("100")` |
| 模型表 | `LIVE_MODELS`（live2，openai `gpt-6-luna` + deepseek 官方 `deepseek-flash`） | `LIVE3_MODELS` 188–190 | live3：openai `gpt-6-luna`，deepseek `deepseek-v4.1-flash`（WorkBuddy 反代免费裸 id，`RELAY_BASE_URL http://100.94.215.83:5390/v1`，行 191） |

任务顺序与 key 生成不在 runner 内：`job_list` / `run_key` 在
`relaypatch/bench/live.py:258`（`run_key`）与 `:271`（`job_list`，种子随机化条件顺序）。

### 1.2 `MixAwareGuard`：live2（按 family）vs live3（按 family × provider 单元）

**live2 — `run_live2.py:239-346`（仅按 family 区分）。**
类文档（行 239–252）记录了旧 guard (b) 的一次真实误触发：
曾用 live1 混合均价 `$0.000179`/call 作比较，跑进结构化任务区时窗口均价
`$0.000372`（窗口 1 protocol / 999 structured，mix-expected `$0.000337`，
比率 1.10）本应不触发。方法：`__init__` 273–281（窗口 `deque(maxlen=1000)`），
`family_of` 283–284（`P` 开头为 protocol，否则 structured），`record` 286–295，
`family_mean` 297–306（无样本时回落到总均值，unknown 永不作 0），
`window_mean` 307–311，`window_mix` 312–315（返回 protocol/structured 计数），
`expected_window_mean` 316–327（按窗口实际 mix 加权），
`rolling_ratio` 328–335，`extrapolated_total` 336–346（已花 + 剩余作业 × family 均价）。

**live3 — `run_live3.py:333-478`（按 (family, provider) 单元区分）。**
类文档（行 333–379）说明升级原因：deepseek 臂每 call `$0`（反代 credit 0，
2026-11-28 16:09 与 16:22 GMT 真实调用核实），openai 臂约 `$0.000066`/call
（protocol）与 `$0.000143`/call（structured）；family-only 期望均值会在任一
mix 下误触发。方法：`__init__` 380–390（窗口元素改为 `(amount, family, provider)` 三元组；
`cell_spent` / `cell_calls` 各 4 个单元），`family_of` 391–394，`cell_of` 395–397，
`record(amount, family, provider)` 398–408，`cell_mean` 409–424
（deepseek 单元无样本时返回 `Decimal("0")`——设计已知的免费，不是把未知当 0；
openai 单元无样本时回落总均值），`family_mean` 425–433（跨 provider 混合，仅用于
进度展示与 live2 对比），`window_mean` 434–438，`window_cells` 439–445，
`expected_window_mean` 446–457（按窗口实际单元构成加权），`rolling_ratio` 458–467
（期望均值为 `$0` 的全 deepseek 窗口返回 `None`，不能触发 (b)），
`extrapolated_total` 468–478（已花 + 剩余作业按单元均价）。

类常量（live3 行 381–384）：`WINDOW = 1000`，`RATIO_LIMIT = Decimal("2")`，
`EXTRAPOLATED_LIMIT = Decimal("100")`。Guard 是纯状态、无 I/O（live3 行 375–379），
离线单测见 `artifacts/W12/test_guard_mixaware.py`（live2）与
`test_guard_mixaware_live3.py`（live3）。

### 1.3 Guard 逻辑：`_check_guards` / `_trip_guard` / `_write_progress`

live2：`_check_guards` 516–546，`_trip_guard` 547–555，`_write_progress` 556–613。
live3：`_check_guards` 719–748，`_trip_guard` 749–757，`_write_progress` 758–826。
两文件逻辑相同（仅 live3 的 (b) 触发文案多带 `window cells`，行 745–748；
live2 行 541–546 带 `n_protocol / n_structured`）：

- (a) 外推总额：`jobs_done >= 1000` 且每 100 个作业检查一次（live3 行 725–735）；
  `guard_state.extrapolated_total(_remaining_by_cell()) > $100` 即触发。
  live2 用 `_remaining_by_family()`（行 522–531）。
- (b) 滚动单价：`priced_calls >= 1000` 且每 100 次检查、窗口满 1,000（live3 行 736–748）；
  `rolling_ratio() > 2` 即触发。期望均值为 `$0` 时 `rolling_ratio()` 返回 `None`，
  不触发。
- `_trip_guard`：置 `guard_tripped`、拉起 `global_stop` 与两臂 `stop_events`、
  stderr 打印 `COST GUARD TRIPPED: ...`、再调 `_write_progress()`（live3 行 749–757）。
  首次触发获胜（`_check_guards` 开头 `guard_tripped is not None` 即返回）。
- `_write_progress`（live3 行 758–826）：整个写操作（快照 + 渲染 + tmp 写 + `os.replace`）
  在 `guard_lock` 下串行化；进度文件 `live3_progress.json` 含 `jobs_done`、
  `spent_usd`、`extrapolated_total_usd`（`mix_aware_per_cell`）、滚动 1,000 均值/
  期望均值/比率/单元构成、各单元均值、各单元已完成数、`guard_tripped`、`arm_status`。

**`RLock` 修复行（与 guard 死锁有关，不是 orphan 的修复——见 §1.6 的区分）：**
`run_live2.py:359-365` 与 `run_live3.py:496-503`，注释原文一致：
`guard_lock` 必须是 `threading.RLock` 而不是 `Lock`，因为 `_trip_guard` 是在
`_check_guards` 已持有 `guard_lock` 的情况下被调用的，而 `_trip_guard` 又调
`_write_progress`，后者也要拿 `guard_lock`。用普通 `Lock` 会在第一次 guard 触发时
死锁（2026-11-28 live2 实测：trip 已打印，进程卡在 `futex_wait`、永不退出）。
live3 的 `_write_progress` 行 760–763 再次注明同一原因。

### 1.4 Ledger 结算：`reserve_attempt` / `settle_attempt`

live2：`reserve_attempt` 456–471，`settle_attempt` 472–515。
live3：`reserve_attempt` 655–674，`settle_attempt` 675–718。
行为（两文件相同，live3 的 deepseek 最坏情况为 `"0"`，行 666–668）：

- `reserve_attempt(reservation_id, provider)`：调用前按供应商固定最坏情况预留，
  经 `CostLedger.record` 直接写 `reservation_id + ":reservation"`（`reservation` /
  最坏金额 / `USD` / `estimate`），全程在 `ledger_lock` 下（live3 行 670–673）。
  直接写是为了避开 `settle()` 的全账本重读；幂等/冲突规则由 `record()` 自身执行。
  reservation id 形如 `live3-{provider}-{task_id}-{condition}-r{repeat}-a{attempt_no}`
 （live3 行 890–892）。
- `settle_attempt(reservation_id, worst, actual)`（live3 行 675–718）：
  `actual is None`（未知结果）时什么都不写、不释放，返回 `unknown_outcome`、
  预留继续持有（行 687–692）；`actual > reserved` 时返回 `settlement_failed`
 （行 693–698）；否则在 `ledger_lock` 下写 `:settlement`（实际金额）与
  `:release`（释放未用余款，仅当 `released > 0`，行 700–713），
  `RelayError`（如 entry_id 相同但金额不同的重结算冲突）时返回
  `settlement_failed`、首次结算保持有效（行 714–717）。结算失败不抛错，
  只记进 attempt 的 `settlement` 字段、作业本身仍完成。
- 幂等根因：`CostLedger.record` 是 `INSERT OR IGNORE`，同一 reservation_id 的
  第二次不同金额结算即冲突（聚合器 `make_live3_results.py:538-545` 的注释亦述）。

### 1.5 JSONL 写入顺序与 `run_job` / `safe_run_job`

`append_record`：live2 行 614–642；live3 行 827–856。顺序固定：

1. `json.dumps` 渲染；若含密钥材料则 `_scrub`、置 `text_redacted`、计数 `redacted`；
   清洗后仍含密钥材料则丢弃该记录并 stderr 打印（live3 行 828–838）。
2. `write_lock` 下以追加模式打开 `live3_runs.jsonl`，`write + flush + os.fsync`
  （live3 行 839–843）。
3. 写完后才动计数器：`completed` → `done += 1`，`failed` → `failed += 1`；
   两者都计入 `cell_jobs[cell_of(task_id, provider)]`（live3 行 844–851）。
4. `guard_lock` 下调 `_check_guards()`（live3 行 852–853）；每 100 个作业
   `_write_progress()`（行 854–856）。

`run_job`：live2 行 643–779；live3 行 857–1003。**关键顺序——先结算、后写 JSONL，
这是 orphan 的成因位置（§1.6）：**

- 成功路径（live3）：`reserve_attempt`（行 900）→ `adapter.complete`（行 903–908）
  → 定价（deepseek 硬编码 `"0"`、`price_table="deepseek_proxy_free"`，行 959–965；
  openai 用 `price_attempt`，行 966–967）→ **`settle_attempt`（行 975–977）**
  → `guard_state.record(...)`（行 978–981）→ 解析答案、评分
  （`parse_structured` 行 983；`score_live_answer` 行 998）
  → **`append_record(record)`（行 1001）**。
- 传输失败路径（live3）：`settle_attempt(reservation_id, worst, None)`（行 921，
  未知结果、不写账）→ 记录 `status="failed"`、`reason="transport_error:<code>"`、
  `task_passed=False` → `append_record`（行 968）。
  重试：`rate_limited` 最多 3 次（`_retry_after_seconds` 等待，行 925–930）、
  `timeout` 最多 2 次（sleep 5，行 931–935）、`server_error` 最多 2 次（sleep 10，
  行 936–940）；`authentication_error` 立即停臂、无重试（行 918–924）；
  连续 10 次非限速传输失败触发熔断停臂（行 947–949）。
- 解析失败路径（live3 行 982–990）：`structured_parse_error`、
  `task_passed=False`、`append_record`（行 989）。
- live2 的对应行：传输失败结算行 685、写记录行 700 与 729；成功结算行 736、
  写记录行 770。

`safe_run_job`：live2 行 780–806；live3 行 1004–1030。
harness 异常不使整波崩溃：捕获后 `harness_errors += 1`、stderr 打印
`HARNESS ERROR <key>: ...`，再尝试 `append_record` 一条
`status="failed"`、`reason="harness_error: <类型>: <信息>"`、`attempts=[]`、
`task_passed=False` 的记录（live3 行 1013–1029）；若记录本身写不进，
只打印 `HARNESS ERROR record unwritable`（行 1030）。——注意：
harness-error 记录同样带 `task_passed=False`（不是 `None`），这决定了它在聚合里的
分母行为，见 §4.4。

`stop_arm`：live2 行 807–814；live3 行 1031–1038（置 `stop_events`、stderr 打印）。

### 1.6 Checkpoint 续跑与 62 笔 orphaned settlement

`load_resume_state()`：live2 行 816–861；live3 行 1040–1092。
单遍扫描 JSONL：只收 `status` 为 `completed`/`failed` 的 key 进 `completed` 集；
按成功 attempt 的 `priced_usd` 重建 guard 种子（live2 按 family；
live3 按 (family, provider) 单元 + 末 1,000 条 priced 窗口，行 1075–1091）。
`main()`（live2 行 862–1016；live3 行 1093–1278）据此过滤已完成 key
（`jobs = [j for j in job_list(...) if j["key"] not in completed]`，live3 行 1177–1179），
`--providers` 可只跑指定臂（行 1180–1182），`--limit` / `--smoke`（8 个 key，
P01+S01 × B1+B5 × repeat 1 × 两供应商，行 1193–1199）用于冒烟。
`main()` 的 preflight（live3 行 1123–1151）：单实例 `flock`（`live3_run.lock`，
已运行时返回 2 拒绝启动）；预注册存在 + `experiment_id` 一致 + prompt hash 一致 +
cost note 存在 + 任务列表 hash 一致，否则拒绝花钱。
主循环（live3 行 1216–1254）：**整个 run 只建一个 `ThreadPoolExecutor`**
（`DEFAULT_WORKERS = 16`），按 repeat 1→2→3 分波、每波按 `CHUNK_SIZE = 2000` 分块；
块边界 `chunk_epoch += 1` + `close_stores()`（各线程在自己的线程内关闭上块的
thread-local ledger `Store`）。行 1206–1215 的注释说明此设计的由来：
旧代码每块新建 pool，每块产生 64 个新线程/新 Store、无人关闭，
FD 以 ~128 个/chunk 增长，首个 live3 进程 2026-11-28 ~17:21 GMT 在
~108,707 任务处撞 4,096 FD 上限死亡（258 条 `Too many open files`
harness-error + 5 条 SQLite `unable to open database file`，全在 repeat 2；
详见 `live3_cost_note.md` §8）。
收尾（live3 行 1255–1273）：`ledger_lock` 下 `report()` + `held()`，
`_write_progress()`，打印 `LIVE3_RUN_DONE` 摘要 JSON（含 `guard_tripped`、
`arm_status`、`ledger_report`、`held_reservations`）；guard 触发过则返回 3。

**62 笔 orphaned settlement 的成因（代码位置）：**
live2 的结算在 JSONL 写入之前：成功路径 `settle_attempt`（`run_live2.py:736`）
先于 `append_record`（`:770`）；传输失败路径亦然（结算 `:685` 在写记录 `:700` 之前）。
进程在两步之间被杀（live2 停臂/看门狗重起时）就会留下一笔已结算、无 JSONL 记录的
reservation。`live2_cost_note.md` §6（磁盘实测）：
ledger 结算总额 `$4.356852377` = JSONL 计费总额 `$4.254795549` + orphaned
`$0.102056828`；62 笔均为结构化任务、repeat 1（deepseek 43 / openai 19，
分散在 6 个条件）；“线程卡在 settle 与 append 之间，记录没写进 JSONL”。
续跑时这 62 个 key 不在 JSONL 里、会被重跑；重跑的结算因 entry_id 相同、金额不同而冲突，
`settle_attempt` 返回 `settlement_failed`，旧结算保留；聚合只计重跑后那次 attempt 的
`priced_usd`（以 JSONL 为准），旧的 `$0.102056828` 在 `live2.md` / `live2_run.json`
里单列、不与重跑费用相加。`load_resume_state` 的文档（live2 行 817–824；
live3 行 1041–1051）明确写了这一点：orphan 无 JSONL 记录所以正确地不在续跑种子里，
其 key 会重跑、旧结算不进任何 totals；live3 用新库 `live3_costs.sqlite3`，
live2 的 62 笔留在 live2 账里（`live3_cost_note.md` §4；聚合器注释
`make_live3_results.py:452`）。
live3 同一机制又产生了新的重跑作业：diff 249 + orphan 51 = 300（见 §3.5），
其中 51 笔是 live3 新鲜 orphan（首次 attempt 的重跑失败于传输错误，
`make_live3_results.py:546`）。

**与 RLock 的区分（避免张冠李戴）：** `RLock`（`run_live2.py:365` /
`run_live3.py:503`）修的是 guard 触发时的**死锁**（§1.3），不是 orphan；
orphan 的成因是结算与 JSONL 写入之间的**崩溃窗口**，没有任何锁能消除
（锁保护的是并发，不是进程被杀）。两处修复不要互相归因。

### 1.7 live2 与 live3 runner 的其余差异（便于复核者定位）

- live2 guard 按 family（§1.2）；live3 按 (family, provider) 单元。
- live2 deepseek 走官方 API（`deepseek-flash`，按官方价表计费）；
  live3 deepseek 走 WorkBuddy 反代免费裸 id（`deepseek-v4.1-flash`，硬编码 `"0"`）。
- live3 新增 `_relay_http_client`（行 246–259，`httpx2` 优先、标准 `httpx` 备选；
  旧 `import httpx` 在 probe venv 里不存在，曾致首次 deepseek 冒烟 8/8 失败，
  见 `live3_cost_note.md` §7）。
- live3 的 `Runner.__init__`（行 481–545）种子为按单元的 `cell_jobs` /
  `cell_spent` / `cell_calls` / `window`；live2 为按 family 的对应字段。
- live3 `main()` 的单 pool + `chunk_epoch` 设计（§1.6）是 live2 没有的，
  针对 FD 泄漏死亡的修复。

---

## 2. 评分器：`relaypatch/bench/compare.py` 与 `relaypatch/bench/tasks.py`

### 2.1 `score_structured` 模板分发（`compare.py:115-207`）

入口 `score_structured(task, transmitted)`（行 115–130）：
先 `_material(transmitted)`（行 82–87）取 transmitted 材料，
`expected = task["expected"]`，再解析模板——
`template = task.get("template") or _FROZEN_TEMPLATE.get(task["task_id"])`（行 128）。
冻结的 28 个任务不带 `template` 字段，靠 `_FROZEN_TEMPLATE`（行 99–114）映射；
新任务自带 `template`，不查此表。`missing` = `required_material` 中不在材料里的字段
（行 129）。各模板分支（行号为 `if/elif` 起始行）：

| 模板 | 行 | 计算 |
| --- | --- | --- |
| `tax_gross` | 131–136 | `gross = net × (1 + tax_rate)`， quantize `0.01`；S01 与 S10 共用此分支 |
| `tax_missing` | 137–138 | `missing = ["tax_rate"]`（若材料中无） |
| `version_delta` | 139–144 | `major = to.0`，`minor = to.1 − from.1`（按 `.` 切分） |
| `unit_convert` | 145–150 | `lb = kg × 2.20462`，quantize `0.0001` |
| `date_filter_tz` | 151–161 | 解析 ISO 时间（含 `Z`→`+00:00`），`included` = 早于 `cutoff` 的 deadline |
| `error_location` | 162–164 | `tax_rate` 不是合法 decimal 时 `error_field = "tax_rate"`，否则 `None` |
| `similar_ids` | 165–167 | 原样返回材料中的 `id` |
| `negative_amount` | 168–170 | 原样返回材料中的 `amount` |
| `currency_mismatch` | 171–174 | `currency != expected_currency` 时 `mismatch = ["currency"]`，否则 `[]` |
| `duplicate_rows` | 175–177 | `row_id` 与 `duplicate_source` 都在时 `conflict = ["row_id"]` |
| `empty_table` | 178–180 | `rows = len(rows)`，`cpao = "undefined"` |
| 未知模板 | 181–187 | 已知结构化模板但无法识别时 **fail-closed**：抛 `RelayError("unknown structured template: ...")`；`template is None`（非结构化任务）时保持旧 fall-through：无分支执行，`computed` 为空、期望 key 全部 mismatch |

收尾（行 188–207）：逐 key 比对 `expected` 与 `computed`（经 `canonical` 归一化）；
`missing` 键要求报告的缺失列表与期望**精确相等**；
`other_missing`（期望缺失列表之外的缺失字段）任一存在即失败；
`passed = not other_missing and not mismatches`。
返回 `{"passed", "computed", "missing", "mismatches"}`。缺失字段是失败并具名，
永不记为 0（函数文档，行 116–120）。

`_FROZEN_TEMPLATE`（行 99–114）完整映射：
S01→`tax_gross`、S02→`tax_missing`、S03→`version_delta`、S04→`unit_convert`、
S05→`date_filter_tz`、S06→`error_location`、S07→`similar_ids`、
S08→`negative_amount`、S09→`currency_mismatch`、S10→`tax_gross`、
S11→`duplicate_rows`、S12→`empty_table`。

### 2.2 任务定义（`tasks.py`，168 行）

- `TASKS` 列表（行 34）；`task_by_id`（行 164–168，未知 id 抛 `KeyError`）。
- Protocol 任务（§4A，行 37–90）：16 个，`_PROTOCOL` 表行 37–70，
  P01–P16；其中 calibration 12 个、holdout 4 个（P07、P10、P13、P15）。
  每个任务：`object`（`limit_cents: 30000`、`status: "approved"` 等）、
  3 轮 history、`required_fields`、`required_material`、`expected: {"control": "pass"}`、
  `control_op`（如 `repeat_ack`、`idempotent_same`、`missing_base`）。
  注意 P07 与 P15 的 `required_material` 比 `required_fields` 多一个字段
  （P07 多 `revision_note`；P15 多 `currency`）——有意让漏掉该字段的
  简洁/规则选择确定性失败。
- Structured 任务（§4C，行 91–162）：12 个，`_STRUCTURED` 表行 93–137，
  S01–S12；calibration 8 个、holdout 4 个（S04、S06、S09、S11）。
  每个任务带 `object`、`required_fields`、`required_material`、`expected`
  （ground truth，如 S01 `{"gross": "144.00"}`、S04 `{"lb": "11.0231"}`、
  S10 `{"gross": "1130.00"}`）、`control_op: None`。
- 合计 28 个任务（16 protocol + 12 structured），与 `compare.py` 的
  `_FROZEN_TEMPLATE` 12 项对应。live2/live3 的 6,805 任务是这 28 个模板的
  参数化扩展（同一 `live2_tasks.json`，hash 见文首），不是这 28 个本身。

### 2.3 离线比较入口（`compare.py:209-402`）

- `run_comparison(tasks, seed=20261125, repeats=3)`（行 209–282）：
  每任务随机化条件顺序（`rng.shuffle`，行 230）、每条件每 repeat 跑
  `run_baseline`；protocol 任务用共享 `run_control_op` 的一次结果
  （行 224–226）+ `completeness` 判定 `task_passed`（行 244–251）；
  structured 任务调 `score_structured(task, _transmitted(record, task))`
  （行 252–256）。返回含 `runs`、`aggregates`、`paired_bytes_vs_B1`、
  `verdict: "INCONCLUSIVE"`（离线无 live 测量，行 275–281）。
- `_transmitted`（行 284–300）：只从 `task["object"]` 重建记录里
  `transmitted_fields` 列出的字段（另补 `objective` / `budget` / `deadline`
  三个固定值）。
- `_aggregate`（行 301–348）与 `_paired_differences`（行 349–371）：
  离线聚合与配对差异（含 `paired_bootstrap`，行 59–81）；
  live 聚合不复用此处，见 §3（live 聚合是独立的 `make_live3_results.py`）。
- `main`（行 372–402）为 CLI 入口。

---

## 3. 聚合器：`artifacts/W12/make_live3_results.py`

模块文档（行 1–80）说明输入输出与 live2 聚合器的全部差异；
`main()` 行 250 起。关键常量（行 118–138）：
`CONDITIONS` 6 个（B0、B1、B2、B3、B5、naive_full_history，行 108–115），
`PRIMARY` 3 组比较（B5/B2/B3 各 vs B1，行 116–120），
`BOOTSTRAP_REAMPLES = 10000`（行 133）、`BOOTSTRAP_SEED = 20261129`（行 134）、
`NONINF_BOUND_PP = Decimal("0.02")`（行 135）、`Z_ALPHA = 1.645`（行 136）、
`Z_POWER = 0.842`（行 137）、`TOTAL_JOBS = 244980`（行 138）。

### 3.1 流式读取与 per-task 聚合

- `sk-` fail-closed 扫描：8 MB 分块读 `live3_runs.jsonl`，任一分块含 `sk-` 即断言失败
  （行 275–282）；随后逐行流式解析，永不全量加载（raw 文件约 600 MB，行 270–274）。
- 期望 key 集：`{provider}|{task}|{condition}|{repeat}` 全组合，断言恰为 244,980
  （行 264–270）。
- `Agg` 流式累加器（行 201–248）：`add(record, cost)`（行 214–226）计 `n` /
  `passes` / `cost` / `fail_cost` / `bytes_sent` / 延迟列表；
  `result()`（行 228–248）给出 `pass_rate = passes / n`、`reject_rate`、
  `cost_usd`、`cpao_usd = cost / passes`、`failure_cost_usd`、延迟 p50/p95/max、
  `coverage = tasks_covered / tasks_total`（注意：此处 `covered_tasks` 只计
  通过的任务，见 `add` 行 219–221——此 `coverage` 是条件内通过任务占比，
  不是 §4 的 `coverage_complete`）。
- per-task 行（行 430–447）：`per_task[tid][c] = {"passes", "runs", "pass_fraction",
  "cost_usd"}`，其中 **`pass_fraction` 定义（行 439）：`passes / runs if runs else None`**——
  分子分母都是该 (task, condition) 的全部计分运行数（见 §4.4 的分母实测）。
  另有 `by_condition` / `by_provider_condition` / `by_stratum_condition` /
  `by_split_condition` 四组切片（行 300–306）。

### 3.2 Bootstrap（行 640–712）

- 任务为重采样单位：`per_task_f` 把每任务每条件的 `pass_fraction`（无则 0.0）、
  费用、`passes` 转为 float 列表（行 640–649）；`rng = random.Random(BOOTSTRAP_SEED)`
  （行 650，种子 20261129）。
- 每组主比较：观测差 = 6,805 个任务的 per-task 分数差均值（行 652–660）；
  10,000 次 resample，每次**同一个抽取索引列表复用于三组主比较**
  （行 667–680：`drawn = rng.choices(range(n_tasks), k=n_tasks)`），
  同时算 `boot_diffs`、`boot_cost_ratio`、`boot_cpao_ratio`。
- 百分位取法：`percentile()`（行 141–155）为已排序列表上的**线性插值百分位**
  （`pos = q × (n−1)`，上下取整加权）；95% CI 取 0.025 / 0.975 分位
  （行 695–698）；**单侧 95% 下界取 0.05 分位**（行 699，
  `"bootstrap_one_sided_95_lower_bound_pp": percentile(boot_diffs_sorted, 0.05) * 100`）；
  非劣通过条件 `"non_inferiority_passes": percentile(...) > -0.02`（行 700）。
  `p_value_one_sided_vs_bound` = bootstrap 差值 ≤ −0.02 的占比（行 684）。
- 另有 `wilson_upper`（行 156–165，单侧 Wilson 上界，z=1.645）用于
  disagreement 率上界；`formal_n`（行 167–170）按 04 §6 公式
  `N = d × (1.645 + 0.842)² / 0.02²`。
- 磁盘实测结果（`live3_run.json` 的 `primary_comparisons`）：
  B5 vs B1 观测 +18.82pp、下界 +18.07pp、disagreement 2,500、formal N 保守 5,831；
  B2 vs B1 观测 −0.02pp、下界 −0.20pp、disagreement 975；
  B3 vs B1 观测 +11.35pp、下界 +10.77pp、disagreement 1,630。
  三组 `p_value_holm_adjusted` 均为 0.0。

### 3.3 Holm 校正（行 745–758）

对三组主比较的单侧 p 值做 Holm：按 p 值升序排列（行 745），
`adj = min(1.0, (m − rank) × p)`（行 747，m=3），再取 running max 保证单调
（行 748–750），写回各比较的 `"p_value_holm_adjusted"`（行 757–758）。

### 3.4 Transport 敏感性（行 714–743）

同一三组比较，把 transport-failed 运行从 per-task 分母中排除后重算：
`ra = runs − transport_failed`，`fa = passes / ra`（`ra` 为 0 时按 0.0，
行 718–724）；同样 10,000 次 bootstrap（行 731–735，共用同一 `rng` 续流）、
同样 0.05 分位下界（行 740–742）。结果只并列报告，**不改变 verdict**
（行 714–717 的注释）。磁盘值：B5 vs B1 观测 +18.85pp、下界 +18.08pp、
排除 48 条 transport-failed 运行；B2 vs B1 观测 +0.00pp、下界 −0.17pp；
B3 vs B1 观测 +11.37pp、下界 +10.78pp。

### 3.5 Ledger 对账（行 450–590）

- 继承交叉核对（行 450–480）：live2 ledger 中属于 carried reservation_id 的
  settlement 求和，与 JSONL 的 carried priced 和 `$4.5853060` 比对。
  **磁盘实测：live2 结算和为 `$4.5857730`，`carried_settlements_match_jsonl: false`**
  （`live3_run.json` 的 `ledger_check.carried_ledger_check`）——朴素相等本来就不成立，
  差额来自重跑作业的首次 attempt 费用，见下条。
- live3 ledger 流式核对（行 482–540）：逐条 `decode + digest + canonical`
  完整性验证（与 `CostLedger.report` 同款检查），`integrity_failures` 须为 0；
  分别求和 reservation / settlement / release；`held_total` 与
  `held_nonzero_reservations`（行 530–536）。
  磁盘值：ledger 行数 465,057、完整性失败 0、live3 结算和 `$7.5485169`、
  held 总额 `$0.9551872`。
- 对账机制（行 538–590）：ledger 结算的是每个 reservation_id 的**首次** attempt
  （`record` 的 `INSERT OR IGNORE` 幂等；重结算金额不同即冲突、首次结算有效），
  JSONL 记的是每作业的**最终** attempt；崩溃前已结算、未写 JSONL 的作业在重启后被
  重跑，两边在这些 rid 上不一致。`diff_rids`（行 551–560）：JSONL 有价、ledger
  结算价不同的 rid；`orphan_rids`（行 561–566）：ledger 有结算、JSONL 无价的 rid；
  `first_attempt_costs = Σ(diff 的 ledger 价) + Σ(orphan 的 ledger 价)`（行 567–569）；
  `reconciled_total = JSONL priced 和 + first_attempt_costs`（行 570）；
  `ledger_view_total = (live3 结算和 + live2 carried 结算和) + Σ(diff 的 JSONL 价)`
  （行 571–572）；`reconciliation_matches` 要求两者相等且 `priced_without_settlement`
  为空（行 573–575）。
  磁盘值：JSONL priced `$12.1305367` + first-attempt `$0.0226454` =
  reconciled `$12.1531821` = ledger 视角 `$12.1531821`，`reconciliation_matches: true`；
  **重跑作业 300 = diff 249 + orphan 51**；`priced_without_settlement: []`。
  朴素相等（`settle_sum + carried_priced == total_priced`）为 false，
  差 `$0.0033`（注释行 615–619；`naive_combined_settlement_sum_matches_jsonl: false`）。
  其中 51 笔新鲜 orphan 是首次 attempt、重跑失败于传输错误
  （行 546）；live2 的 62 笔 orphan 不在等式任何一边（行 452 注释、
  `live3_cost_note.md` §4）。

### 3.6 其余聚合输出

- 失败分类 `classify_failure`（行 172–194）：scorer error / control 失败 /
  structured 缺失或 mismatch / verifier 缺失或 mismatch。
- 未知费用运行：`status == "failed"` 且无任何 priced attempt 的运行费用为 UNKNOWN，
  永不记 `$0`，其预留继续持有（行 405–412）；磁盘值 `unknown_cost_runs = 410`。
- live prompt 尺寸：对 6,805 任务 × 6 条件用冻结 prompt 精确重建
  （`build_payload` + `build_user_evidence`，行 761–772）。
- 输出（行 908–1040）：`live3_run.json`（聚合 + 每任务 6,805 行 + 比较 + ledger +
  verdict，不嵌全部 244,980 条记录）与 `live3_verdict.json`（verdict 记录），
  以及 `live3.md` 人读报告（行 1060–1215 的渲染）。

---

## 4. 裁决器：`make_live3_results.py` 的 verdict 判定

判定代码在行 783–901；磁盘 verdict 见 `live3_run.json` 的 `verdict` 段
与 `live3_verdict.json`（两者一致）。

### 4.1 `coverage_complete` 的判定条件（行 803–811，逐条列出）

```python
coverage_complete = (
    not missing_keys and not extra_keys and not duplicate_keys
    and unscored_n == 0
    and not task_condition_unmeasured
    and records_n == TOTAL_JOBS
    and integrity_failures == 0
    and ledger_check["settlement_sum_matches_jsonl"]
    and not carried_ledger_check["carried_reservation_ids_without_live2_settlement"]
)
```

即全部 9 项须同时成立：① 无缺失 key；② 无多余 key；③ 无重复 key；
④ 无未评分运行（`task_passed is None` 的记录数为 0）；
⑤ 无 (task, condition) 处于无评分运行状态（`task_condition_unmeasured`，
行 785–795 的循环：每 (task, condition) 至少 1 条评分运行）；
⑥ 记录总数恰为 244,980；⑦ ledger 完整性失败为 0；
⑧ ledger 对账成立（`settlement_sum_matches_jsonl`，即 §3.5 的
`reconciliation_matches`）；⑨ carried reservation_id 在 live2 ledger 中
无缺失结算。磁盘值：9 项全成立，`coverage_complete: true`（缺失 0 / 重复 0 /
未评分 0 / 未测量单元 0 / 记录 244,980 / 完整性失败 0 / 对账 true / carried 缺失 []）。

### 4.2 verdict PASS / FAIL / INCONCLUSIVE 的分支条件

- 行 817–841：`if not coverage_complete:` → **`INCONCLUSIVE`**，
  reason 逐项列出缺失/多余/重复 key 数、未评分运行数、harness-error 致未测量的
  单元数（如有）、未测量单元数、记录数偏差、完整性失败数、对账失败。
- 行 842–852：`elif all_noninf_pass:`（三组主比较的单侧 95% 下界全部 > −2pp）
  → **`PASS`**，reason 含正式样本任务数、reconciled 总额、未知费用运行数、
  held 预留额、CPAO partial 说明。
- 行 853–869：`else:` → **`FAIL`**，reason 列出未通过非劣界限的比较名
  （下界 ≤ −2pp），其余与 PASS 分支相同。
- `all_noninf_pass` 定义（行 816）：`all(c["non_inferiority_passes"] for c in comparisons.values())`。

磁盘值：`coverage_complete: true` 且三组下界（+18.07 / −0.20 / +10.77pp）全部 > −2pp，
故 verdict = **PASS**；`formal_n_required_conservative = 5831 ≤ 6805`。

### 4.3 `live_cost_measured` 为 false 时 verdict 仍为 PASS 的代码路径

- `cost_complete` 定义（行 870–871）：
  `unknown_cost_runs == 0 and held_nonzero == 0 and ledger_check["settlement_sum_matches_jsonl"]`。
- verdict 记录（行 872–901）：
  `"live_cost_measured": coverage_complete and cost_complete`（行 879），
  `"live_cost_on_formal_sample"` 同值（行 881）；
  而 `"live_quality_measured": coverage_complete`（行 878）。
- **费用完整性不是 verdict 分支的条件**：行 817 / 842 / 853 的三分支只看
  `coverage_complete` 与 `all_noninf_pass`，`cost_complete` 从不进入分支判断。
  因此费用不完整时仍可 PASS。磁盘实测：`unknown_cost_runs = 410`、
  `held_total_usd = "0.9551872"`（`held_nonzero > 0`），故
  `cost_complete: false`、`live_cost_measured: false`、
  `live_cost_on_formal_sample: false`，而 verdict 照样是 **PASS**。
  代码注释（行 864–869 上方，行 72–76 的模块文档）明说：费用是独立轴，
  未获 usage 的运行费用未知、总额只计已知费用、CPAO 标 partial；
  费用不完整本身不 void verdict，只在 reason 里披露。
  注意：PASS 分支的 reason 文案（行 844–851）写的是
  “live cost measured: reconciled total 12.1531821 USD …”，与结构化字段
  `live_cost_measured: false` 字面矛盾——见 §6 D-G2。

### 4.4 Harness-error 行是否计入 per-task 分母——实测代码行为

**计入。** 聚合主循环（行 332–400）对每条记录不做 harness-error 跳过：
`reason.startswith("harness_error")` 只把它追加进 `harness_errors` 列表
（行 347–348），随后记录照常进入 `by_condition[cond].add(record, cost)`
（行 377）与 per-task 单元 `cell[1] += 1`（行 382，runs 分母 +1），
`task_passed` 为 False 故 `cell[0]`（passes）不加。唯一跳过聚合的是重复 key
（`duplicate_keys`，行 341–343 的 `continue`）。
harness-error 记录本身带 `task_passed=False`（非 `None`）——已对磁盘 JSONL
直接抽样核实：前 3 条 harness-error 记录均为 `status: failed`、
`task_passed: False`、`attempts: []`（如
`openai|P2118_wrong_digest|B0_single_agent|2`，`OSError: [Errno 24] Too many open files`），
故 `unscored_n` 仍为 0（`live3_run.json` 磁盘值：`unscored_runs: 0`，
`harness_errors: 263`）。决定性算术：6 个条件各 `runs = 40,830`，
6 × 40,830 = 244,980 = 全部记录数；若 harness-error 行被排除在分母外，
分母合计应为 244,980 − 263 = 244,717。**因此 263 条 harness-error 行在分母里
各计一次失败。** 注释/报告中“harness-error 的运行不计入质量分析”
（`make_live3_results.py:799-802`、`1029`、`1180-1181`；`live3.md:73`）
与代码行为不符，见 §6 D-G1。harness-error 只在覆盖规则层面被“排除”：
它仅在导致某 (task, condition) 无评分运行时才破坏 `coverage_complete`
（行 799–802 的注释与行 828–831 的 reason 分支）——而本次 0 个单元未测量，
所以不影响 verdict。

Transport-failed 行同样计入分母并计为未通过（模块文档行 77–79 的保守口径，
与 live2 聚合一致）；敏感性分析（§3.4）是唯一把它排除在分母外的计算，
且不改变 verdict。

### 4.5 `strict_reading_verdict` 的判定行

行 812–815：

```python
strict_reading_inconclusive = bool(harness_errors)
strict_reading_verdict = ("INCONCLUSIVE" if strict_reading_inconclusive
                          else None)
```

即：**只要存在任一 harness-error 记录，严格读法就是 INCONCLUSIVE**；
无 harness-error 时该字段为 `None`（不是 PASS）。磁盘值：
`harness_errors = 263`，故 `strict_reading_verdict: "INCONCLUSIVE"`，
与主 verdict PASS 并列在同一 verdict 记录里（`live3_run.json` /
`live3_verdict.json`），附 `strict_reading_note`（行 893–900）说明：
按 live2 脚本的字面代码简写（``not harness_errors``）任何 harness-error
都会 void 覆盖；本次聚合按注释与 04 §6 的任务单位规则执行，复核者可推翻。
`live3.md:7` 同样披露了两种读法。

---

## 5. 独立复核脚本：`artifacts/W12/verify_live3_independent.py`

225 行，文档（行 1–22）声明：**不复用 `make_live3_results.py`**，
用独立代码重读原始 JSONL 与两个 ledger、从头重算 headline 数字，
再与 `live3_run.json` / `live3_verdict.json` 比对。无网络、无花费、无模型调用，
只读输入。检查项（`main()`，行 51–224）与磁盘输出
（`verify_live3_independent.stdout`）逐项：

| 组 | 检查（`chk` 名） | 磁盘值 |
| --- | --- | --- |
| 规模 | `records == 244980`；`completed == 244555`；`failed == 425` | 均 PASS |
| 分布 | `openai == deepseek == 122490`；`carried == 48876` | 均 PASS |
| 完整性 | `no duplicates/missing/extra`；`no unmeasured cells` | 0 / 0 / 0；0 个未测量单元，PASS |
| 每条件 | 6 个 `by_condition <C> passes match`（passes 与 runs 双向核对） | 均 PASS（B0 31,202 / B1 22,762 / B2 22,754 / B3 27,396 / B5 30,447 / naive 31,010，各 40,830 runs） |
| 比较 | 每组主比较 3 项：观测差吻合（< 0.01pp）、正态近似下界 > −2pp、bootstrap 下界 > −2pp | 均 PASS；正态近似下界 B5 +18.06pp、B2 −0.19pp、B3 +10.76pp（独立方法复核 bootstrap 下界） |
| 正式 N | `formal N conservative <= 6805`；与聚合器一致 | max 5,831，PASS |
| 失败 | `harness errors == 263`；`transport errors == 147`；`parse errors == 15` | 均 PASS（263 + 147 + 15 = 425 = failed 总数） |
| 对账 | `reconciled total matches aggregator`；`diff+orphan rids == 300`；`no priced rid without settlement` | reconciled `$12.1531821` 一致；diff 249 + orphan 51 = 300；无价 rid 无结算为空，PASS |
| 裁决 | `verdict == PASS` | PASS |

独立脚本的 `chk` 调用共 **31 项**（`verify_live3_independent.py:193-220`），
输出尾行实测：**`31/31 independent checks passed`**（无 FAILED 项）。
独立重算的 headline（输出 JSON 段）：records 244,980、carried 48,876、
JSONL priced `$12.1305367`、reconciled `$12.1531821`、diff 249、orphan 51，
与聚合器一致。独立脚本的 orphan 计数法（行 143–162）：
live3 ledger 的 orphan 全计 + live2 ledger 中仅属于 carried rid 的 orphan；
live2 的 62 笔 orphan 不属于 carried rid，不计入——与 §3.5 一致。

---

## 6. 与报告文字不符之处（以磁盘为准）

- **D-G1（重要）：harness-error 行“不计入质量分析”的说法与代码不符。**
  `make_live3_results.py` 的注释（行 799–802、1029）与 `live3.md:73`
  称 harness-error 运行“不计入质量分析”/“excluded”，但主循环
  （行 377、382）把 263 条 harness-error 记录照常计入 `by_condition`
  与 per-task 分母（各计一次失败）。证据：6 条件分母合计恰为 244,980
  （不是 244,717）；抽样 3 条 harness-error 记录均为 `task_passed=False`。
  正确表述应为：harness-error 行**计入分母并计为失败**，仅在覆盖规则层面
  不单独破坏完整性（除非导致某单元无评分运行）。此点不改变任何数字——
  聚合数字本身就是按“计入”算出来的；错的是文字描述。
- **D-G2：PASS reason 文案与结构化字段矛盾。**
  `live3_run.json` / `live3_verdict.json` 的 verdict reason 写
  “live cost measured: reconciled total 12.1531821 USD …”，
  但同一记录的 `live_cost_measured: false`、`live_cost_on_formal_sample: false`
  （因 410 条未知费用运行、`held_total_usd $0.9551872`）。
  代码路径本身无误（费用完整性不是 verdict 分支条件，§4.3），
  但 reason 的措辞会让读者误以为费用已完整测量；准确措辞应为
  “live cost partially measured (known-cost-only reconciled total …)”。

  顺带：`carried_ledger_check.carried_settlements_match_jsonl: false`
  （live2 结算 `$4.5857730` vs JSONL carried `$4.5853060`）是**预期内**的，
  不是错误——朴素相等因重跑首次 attempt 费用而不成立，成立的是对账后的
  reconciled 相等（§3.5）。此处代码注释已说明，不列为不符，仅提醒复核者
  不要把该 `false` 误读为对账失败。

---

## 7. 文件清单（本证据引用的磁盘路径）

- Runner：`artifacts/W12/run_live2.py`、`artifacts/W12/run_live3.py`；
  guard 单测 `artifacts/W12/test_guard_mixaware.py`、
  `artifacts/W12/test_guard_mixaware_live3.py`；
  成本说明 `artifacts/W12/live2_cost_note.md`（§5 guard、§6 orphan 62 笔）、
  `artifacts/W12/live3_cost_note.md`（§4 继承记账、§7 冒烟、§8 FD 泄漏）。
- 评分器：`relaypatch/bench/compare.py`、`relaypatch/bench/tasks.py`；
  任务 key 生成 `relaypatch/bench/live.py:258`（`run_key`）、`:271`（`job_list`）。
- 聚合器：`artifacts/W12/make_live3_results.py`；
  输出 `artifacts/W12/results/live3_run.json`、
  `artifacts/W12/results/live3_verdict.json`、`artifacts/W12/live3.md`；
  输入 `artifacts/W12/results/live3_runs.jsonl`（244,980 条）、
  `artifacts/W12/live3_costs.sqlite3`、`artifacts/W12/live2_costs.sqlite3`、
  `artifacts/W12/live3_preregistration.json`、`artifacts/W12/live2_tasks.json`。
- 独立复核：`artifacts/W12/verify_live3_independent.py` 及其输出
  `artifacts/W12/verify_live3_independent.stdout`（31/31）。
- 继承核对：`artifacts/W12/verify_live3_carried.py`、
  `artifacts/W12/reconciliation_check.py`（提及，供复核者追溯 diff/orphan
  的逐 rid 核对）。
