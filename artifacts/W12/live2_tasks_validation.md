# live2 任务列表校验（RP-W12-20261128-live2）

**结论：全部 19 项校验通过；0 个任务从最终列表剔除。**
校验脚本：`artifacts/W12/validate_live2_tasks.py`（纯离线，无模型调用、无联网、无花费）；
聚合与失败清单：`artifacts/W12/live2_validation.json`；
生成器：`artifacts/W12/generate_live2_tasks.py`（种子 20261128）；
任务列表：`artifacts/W12/live2_tasks.json`（6,805 个任务）。

任务列表 hash：`sha256:221045bf9907f000e6085fa3a038b925a067864ece457eaa71b02dd3262549a8`
（见下文“列表 hash 口径”——`relaypatch.canonical.digest` 无法对 6,805 个任务的列表求 hash，
因 canonical() 单值上限 1,048,576 字节 / 4,096 项，列表约 4.17 MB）。

## 1. 校验方法

`validate_live2_tasks.py` 按顺序做五组检查：

1. **结构**：总数、task_id 唯一、前 28 个与冻结 `bench.tasks.TASKS` 逐字节相等、
   冻结 hash 仍为 `sha256:08518282b2609…`、分簇与分层计数、每个任务可 `canonical()`、
   新任务带 `template`、冻结任务不带 `template`。
2. **多余材料混合**：按分簇统计 required_material 比 required_fields 多的任务数；
   每个多余字段必须在任务 object 里实际存在。
3. **去重**：canonical digest（cluster、effective template、object、
   required_fields、required_material、expected）全集唯一。effective
   template 说明见下文 §4。
4. **控制操作**：16 个控制操作各跑一次（操作本身不取参数，同一操作对所有任务结果相同，
   故缓存；不是每任务重跑），全部通过。
5. **离线 harness**：对全部 6,805 个任务 × 六个条件（40,830 次 `run_baseline`，
   内存里算，只存聚合 + 失败清单）按 `bench.compare.run_comparison` 的同一规则算
   task_passed：协议任务 = 控制操作通过 AND 完整性通过；结构化任务 =
   `score_structured` 对传输后材料评分。B2 每次用全新空缓存（冷启动口径；
   冷/热缓存行为由已有测试 `test_bench.py` 覆盖）。

## 2. 数量与分层（实测）

| 簇 | 总数 | calibration | holdout |
|---|---|---|---|
| 协议 | 3,889（16 冻结 + 3,873 新） | 2,917 | 972（25%） |
| 结构化 | 2,916（12 冻结 + 2,904 新） | 1,944 | 972（1/3） |
| **合计** | **6,805** | **4,861** | **1,944** |

原 28 个的 split 不动；新任务的 split 标签按精确计数洗牌分配
（协议新任务 holdout 968 / calibration 2,905；结构化新任务 holdout 968 /
calibration 1,936；洗牌用种子 20261128+101 / +102 的专用 RNG，与取值 RNG 分开）。

## 3. 多余材料混合比例（实测）

| 范围 | 带多余字段 | 比例 |
|---|---|---|
| 协议新任务 | 484 / 3,873 | 12.50%（missing_base 加 revision_note、numeric_unit_error 加 currency；其余 14 个操作不加，与冻结集一致） |
| 结构化新任务 | 1,936 / 2,904 | 66.67%（tax_gross、tax_missing、error_location、similar_ids、negative_amount、currency_mismatch、duplicate_rows 带；version_delta、unit_convert、date_filter_tz、empty_table 不带，与冻结集一致） |
| 全部任务 | 2,430 / 6,805 | 35.71%（冻结 10 个 + 新增 2,420 个；原 28 个为 35.7%） |

全部 2,430 个多余字段都在对应任务的 object 里实际存在（逐项核对，0 例外）。

## 4. 去重与剔除

- 去重 digest 全集唯一：6,805 个任务，0 重复。
- **effective template 说明**：去重 key 里的 template 对新任务取 `task["template"]`；
  对冻结任务取等效模板——协议任务取 control_op 名、结构化任务取评分器的冻结映射
  （`bench.compare._FROZEN_TEMPLATE`）。不这样做，14 个无多余字段的冻结协议任务会共享
  一个 key：它们的 object、required 字段/material、expected 完全相同，
  只差在 control_op。这是冻结集本身的性质，不是新任务的问题；生成器与校验脚本用同一
  `_effective_template` 定义。
- **生成期重试 11 次，全部是 empty_table**（S648、S1692、S1740、S1956、S2124、S2136、
  S2388、S2496、S2652、S2700、S2760）：empty_table 的取值空间小（id T-1…999 × rows 长度
  0…3，约 4,000 种组合，242 次抽取），抽到已存在的组合时生成器按种子顺序重抽，
  直到唯一为止。这些是生成过程中的重抽，**没有任务从最终列表剔除**——最终列表剔除数为 0。
- 另：重抽后没有任何新任务与冻结任务碰撞（生成器两次运行的输出文件 sha256 相同，
  见 `generate_live2_tasks.py` 的确定性）。

## 5. 离线 harness 结果（40,830 次运行，约 5 秒）

| 条件 | 通过 | 失败 | 完整性失败 |
|---|---|---|---|
| B0_single_agent | 6,805 / 6,805 | 0 | 0 |
| B1_native_handoff | 4,375 / 6,805 | 2,430 | 2,430 |
| B2_native_cache | 4,375 / 6,805 | 2,430 | 2,430 |
| B3_rule_reference | 4,375 / 6,805 | 2,430 | 2,430 |
| B5_relaypatch | 6,805 / 6,805 | 0 | 0 |
| naive_full_history | 6,805 / 6,805 | 0 | 0 |

- **B0 与 naive 全过（6,805/6,805）**：生成器真值与评分器一致的证明——每个新任务用完整
  object 评分都通过。
- **B5 全过（6,805/6,805，完整性失败 0）**：编译器对新任务（含 rows 列表、空串 tax_rate、
  中文发票号等取值）没有丢任何可用字段。
- **B1 确定性失败 2,430 个（35.71%，在 35–36% 目标区间内）**，失败集合与多余材料任务集合
  逐项相等（对称差 0）：B1/B2/B3 只传 required_fields，恰好在带多余字段的任务上失败，
  在其余任务上全部通过。失败清单见 `live2_validation.json` 的
  `per_condition.B1_native_handoff.failed_tasks`（含冻结的 10 个：P07、P15、S01、S02、
  S06、S07、S08、S09、S10、S11）。
- 控制操作：16 个全部通过（各跑一次，缓存复用）。

## 6. 评分器推广回归（compare.py 模板分发）

`score_structured` 由按 task_id 硬编码分发改为按 template 分发；
冻结 28 个经 `_FROZEN_TEMPLATE` 映射，分支体逐字未动（S01 与 S10 共用 tax_gross 分支，
与原来相同）。回归证明：推广前（改动前实测）与推广后，对原 28 个逐项比对
B0 材料与 B1 材料的评分结果——56 项（28 任务 × 2 种材料）的 passed / computed /
missing / mismatches **全部相同**；B0 材料下结构化 12 个全过、B1 材料下恰好失败
原 10 个任务。`relaypatch/bench/tasks.py` 未改动，冻结 hash 仍为
`sha256:08518282b2609645a61a92c3e77c7524835bad70be050ee5978f49b426ff6bb6`。
新测试 `relaypatch/tests/test_bench_live2.py` 把该回归、生成器确定性、去重、
数量/分簇/holdout 计数与 B0 抽样全过锁进测试。

## 7. 列表 hash 口径

`relaypatch.canonical.digest` 不能对 6,805 个任务的列表求 hash：
`canonical()` 限制单值 ≤ 1,048,576 字节且集合 ≤ 4,096 项，列表约 4,166,853 字节、
6,805 项。`generate_live2_tasks.list_sha256` 用与 `canonical()` 相同的字节序列化
（键排序、紧凑分隔符、UTF-8、无浮点）经 `hashlib.sha256` 直接求值；
在 `canonical()` 能处理的输入上两者结果一致（冻结 28 个任务的两种算法都得到
`sha256:08518282b2609…`）。冻结时 `live2_preregistration.json` 记录该 hash。

**遗留注意（供 live2 运行段处理，不属本段）：** `bench.compare.run_comparison`
内部用 `digest(tasks)` 求任务列表 hash，在 6,805 个任务上会同样触发 canonical 上限；
live2 正式运行时不要直接对全量任务调 `run_comparison`，须先改用 `list_sha256` 口径
或只对离线抽样调它。`bench.live.job_list` 与 `run_baseline` 不受此限（逐任务处理）。

## 8. 冻结

本段只做样本扩充与冻结，不跑 live。冻结文件：
`artifacts/W12/live2_tasks.json`、
`artifacts/W12/live2_preregistration.json`（实验 ID RP-W12-20261128-live2）。
冻结后改任务或阈值即新版本，旧 holdout 作废。
