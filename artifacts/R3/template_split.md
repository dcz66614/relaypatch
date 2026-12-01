# R3 证据：模板分组统计与统计范围重审（第 4 号工作员）

- 工作员：第 4 号（任务分割及统计范围重审：模板级分组，已观察 holdout）
- 日期：2026-11-28（UTC）
- 工作方式：全部离线、零模型调用、未重跑任何 live 调用；所有数字从磁盘原始文件重算。
- 术语统一标记：本文件及全部 R3 文件中，既有 holdout 一律称为**已观察（observed），非盲测 holdout**，以下简写为“已观察 holdout”。凡引用的旧文件原文中出现的裸词 “holdout” 均指同一已观察 split，不代表盲测。

## 0. 依据文件与完整性核对

| 文件 | 核对结果 |
|---|---|
| `artifacts/W12/live2_tasks.json` | 6,805 个任务；重算列表 hash `sha256:221045bf9907f000e6085fa3a038b925a067864ece457eaa71b02dd3262549a8`，与 `live2_preregistration.json` / `live3_preregistration.json` / `live2_tasks_validation.md` 记录的 hash 逐字一致 |
| `artifacts/W12/results/live3_runs.jsonl` | 244,980 行，key 唯一 244,980 个，无缺失、无重复、无多余；openai 122,490 / deepseek 122,490；status completed 244,555 / failed 425 |
| `artifacts/W12/results/live3_run.json` | 我方由 JSONL 重算的每任务通过率与该文件 `per_task` 逐项比对：6,805 任务 × 6 条件，0 处不符（最大绝对差 0.0）；每任务-条件分母均为 6 次运行（3 重复 × 2 供应商），0 个例外 |
| `04_EVALUATION_PROTOCOL.md` §5 | 原文见 §3（第 60–64 行） |
| `artifacts/W12/generate_live2_tasks.py` | 模板定义与 split 分配机制见 §1、§3 |
| `artifacts/W12/live2_tasks_validation.md` | 校验结论与本重算一致（总数、分簇、split 计数） |
| `artifacts/R2/sensitivity.json`、`sensitivity.md`（S5） | split 分算点估计与本重算一致（§6），其 “holdout 未参与任何阈值/策略选择” 的表述被本证据纠正（§3.4） |

模板定义（与生成器、校验脚本同一定义，`generate_live2_tasks._effective_template`）：新任务取 `task["template"]` 字段；冻结协议任务取 `control_op` 的 op 名；冻结结构化任务取评分器冻结映射 `bench.compare._FROZEN_TEMPLATE`。经核对：前 28 个任务全部无 `template` 字段、后 6,777 个全部带 `template` 字段；新任务的 `template` 字段值与 effective template 逐项相等。

## 1. 模板分组统计（结论先行）

- 模板总数（effective template，去重后）：**27 种**。其中协议模板 16 种、结构化模板 11 种（结构化 12 个冻结槽位中 `tax_gross` 出现两次，故 12 槽位 = 11 模板）。
- **“27 种新增模板全部跨 calibration / 已观察 holdout”属实**——按任务书定义（新增模板 = live2 相对原 28 任务新增的任务所带的模板）：6,777 个新任务共用 27 种模板，**27/27 种在新任务中同时出现在 calibration 与已观察 holdout 两边**，0 种只在一边。新任务中每模板的已观察 holdout 占比最低 21.1%（`oversize_payload`，51/242）、最高 40.1%（`version_delta`，97/242）。
- 必须同时记录的口径修正：**相对于冻结 28 任务真正“新”的模板类型是 0 种**——新任务的 27 种模板与冻结 28 任务的 27 种模板完全相同（双向差集均为空）。所谓“新增模板”准确含义是“27 种模板的新任务实例”，不是 27 种从未出现过的模板类型。模板结构本身在冻结集里早已存在，live2 只是把同一批模板复制、改值、随机重分 split。
- 原 28 任务（冻结集）本身是模板干净的：**27 种模板 0 种跨 split**——19 种仅 calibration、8 种仅已观察 holdout（见 §2.3）。模板跨 split 是 live2 扩展示引入的，不是冻结集原有性质。
- 全量 6,805 任务：calibration 4,861 / 已观察 holdout 1,944；27/27 种模板跨 split。

## 2. 分组统计表

### 2.1 全量 6,805 任务：每模板 × split

| 模板 | 簇 | 总数 | calibration | 已观察 holdout | 是否跨 split |
|---|---|---|---|---|---|
| blocked_401 | protocol | 243 | 177 | 66 | 是 |
| budget_termination | protocol | 243 | 185 | 58 | 是 |
| concurrent_cas | protocol | 243 | 184 | 59 | 是 |
| currency_mismatch | structured | 243 | 167 | 76 | 是 |
| date_filter_tz | structured | 243 | 172 | 71 | 是 |
| duplicate_rows | structured | 243 | 171 | 72 | 是 |
| empty_table | structured | 243 | 153 | 90 | 是 |
| epoch_restart | protocol | 243 | 173 | 70 | 是 |
| error_location | structured | 243 | 162 | 81 | 是 |
| idempotent_diff | protocol | 243 | 189 | 54 | 是 |
| idempotent_same | protocol | 243 | 182 | 61 | 是 |
| missing_base | protocol | 243 | 181 | 62 | 是 |
| missing_usage | protocol | 243 | 190 | 53 | 是 |
| model_switch | protocol | 243 | 181 | 62 | 是 |
| native_unimplemented | protocol | 243 | 190 | 53 | 是 |
| negative_amount | structured | 243 | 164 | 79 | 是 |
| numeric_unit_error | protocol | 243 | 170 | 73 | 是 |
| oversize_payload | protocol | 243 | 191 | 52 | 是 |
| repeat_ack | protocol | 244 | 179 | 65 | 是 |
| similar_ids | structured | 243 | 153 | 90 | 是 |
| tax_gross | structured | 486 | 327 | 159 | 是 |
| tax_missing | structured | 243 | 171 | 72 | 是 |
| unit_convert | structured | 243 | 158 | 85 | 是 |
| unknown_schema | protocol | 243 | 188 | 55 | 是 |
| version_delta | structured | 243 | 146 | 97 | 是 |
| wrong_digest | protocol | 243 | 189 | 54 | 是 |
| wrong_scope | protocol | 243 | 168 | 75 | 是 |
| **合计** | — | **6,805** | **4,861** | **1,944** | **27/27 跨** |

每模板总数几乎全为 243（`repeat_ack` 244、`tax_gross` 486 = 2 × 243），源于生成器按冻结顺序循环 16 个协议 op 与 12 个结构化槽位（`tax_gross` 占两槽）。

### 2.2 新任务 6,777 个（带 `template` 字段）：每模板 × split

| 模板 | 总数 | calibration | 已观察 holdout | 是否跨 split |
|---|---|---|---|---|
| blocked_401 | 242 | 176 | 66 | 是 |
| budget_termination | 242 | 184 | 58 | 是 |
| concurrent_cas | 242 | 183 | 59 | 是 |
| currency_mismatch | 242 | 167 | 75 | 是 |
| date_filter_tz | 242 | 171 | 71 | 是 |
| duplicate_rows | 242 | 171 | 71 | 是 |
| empty_table | 242 | 152 | 90 | 是 |
| epoch_restart | 242 | 172 | 70 | 是 |
| error_location | 242 | 162 | 80 | 是 |
| idempotent_diff | 242 | 188 | 54 | 是 |
| idempotent_same | 242 | 181 | 61 | 是 |
| missing_base | 242 | 181 | 61 | 是 |
| missing_usage | 242 | 189 | 53 | 是 |
| model_switch | 242 | 181 | 61 | 是 |
| native_unimplemented | 242 | 189 | 53 | 是 |
| negative_amount | 242 | 163 | 79 | 是 |
| numeric_unit_error | 242 | 170 | 72 | 是 |
| oversize_payload | 242 | 191 | 51 | 是 |
| repeat_ack | 243 | 178 | 65 | 是 |
| similar_ids | 242 | 152 | 90 | 是 |
| tax_gross | 484 | 325 | 159 | 是 |
| tax_missing | 242 | 170 | 72 | 是 |
| unit_convert | 242 | 158 | 84 | 是 |
| unknown_schema | 242 | 187 | 55 | 是 |
| version_delta | 242 | 145 | 97 | 是 |
| wrong_digest | 242 | 188 | 54 | 是 |
| wrong_scope | 242 | 167 | 75 | 是 |
| **合计** | **6,777** | **4,841** | **1,936** | **27/27 跨** |

分簇核对：新协议任务 3,873（calibration 2,905 / 已观察 holdout 968）、新结构化任务 2,904（calibration 1,936 / 已观察 holdout 968），与 `live2_tasks_validation.md` §2 及生成器注释的精确计数一致。

### 2.3 原 28 任务（冻结集，无 `template` 字段）：每模板 × split

| 模板 | 任务 | calibration | 已观察 holdout |
|---|---|---|---|
| repeat_ack | P01_repeat_ack | 1 | 0 |
| idempotent_same | P02_duplicate_key_same | 1 | 0 |
| idempotent_diff | P03_duplicate_key_diff | 1 | 0 |
| blocked_401 | P04_auth_401_loop | 1 | 0 |
| wrong_scope | P05_wrong_scope | 1 | 0 |
| wrong_digest | P06_wrong_digest | 1 | 0 |
| missing_base | P07_missing_base | 0 | 1 |
| concurrent_cas | P08_concurrent_cas | 1 | 0 |
| epoch_restart | P09_epoch_restart | 1 | 0 |
| model_switch | P10_model_switch | 0 | 1 |
| missing_usage | P11_missing_usage | 1 | 0 |
| budget_termination | P12_budget_termination | 1 | 0 |
| oversize_payload | P13_oversize_payload | 0 | 1 |
| unknown_schema | P14_unknown_schema | 1 | 0 |
| numeric_unit_error | P15_numeric_unit_error | 0 | 1 |
| native_unimplemented | P16_native_unimplemented | 1 | 0 |
| tax_gross | S01_tax_gbp、S10_chinese_invoice | 2 | 0 |
| tax_missing | S02_tax_usd_missing | 1 | 0 |
| version_delta | S03_version_delta | 1 | 0 |
| unit_convert | S04_unit_convert | 0 | 1 |
| date_filter_tz | S05_date_filter_tz | 1 | 0 |
| error_location | S06_error_location | 0 | 1 |
| similar_ids | S07_similar_ids | 1 | 0 |
| negative_amount | S08_negative_amount | 1 | 0 |
| currency_mismatch | S09_currency_mismatch | 0 | 1 |
| duplicate_rows | S11_duplicate_rows | 0 | 1 |
| empty_table | S12_empty_table | 1 | 0 |
| **合计** | **28** | **20** | **8** |

冻结集：0 种模板跨 split（19 种仅 calibration、8 种仅已观察 holdout）。8 个仅已观察 holdout 的模板为 `missing_base`、`model_switch`、`oversize_payload`、`numeric_unit_error`、`unit_convert`、`error_location`、`currency_mismatch`、`duplicate_rows`。

## 3. 04 §5 原文引用与违反机制

### 3.1 违反的条款（逐字引用）

来源：`04_EVALUATION_PROTOCOL.md` §5“数据分割与防泄漏”，第 62 行与第 64 行（任务书所指的 `artifacts/W12/evidence_a` 目录在磁盘上不存在；冻结协议原文以 `04_EVALUATION_PROTOCOL.md` 为准，R2 的 `artifacts/R2/evidence_a_frozen_docs.md` 只是该冻结文档的索引，不是 §5 原文出处）。

> 任务按来源仓库、问题模板或文档簇切分，不能仅把同一模板换名字后随机分到 train 与 test。原生映射器使用 train；通道与阈值选择使用 calibration/validation；最终公开结果使用冻结 holdout。每份列表和判分程序记录 hash。

> 在运行 holdout 前冻结策略、prompt、模板、模型、超参数、最大重试、数据访问与排除规则。查看 holdout 后修改实现的结果属于新实验版本，原 holdout 不能继续叫盲测。禁止根据测试集选择最佳 theta、latent steps、压缩预算或模型对。[方法风险 L04]

违反的是第 62 行第一句（按模板切分的要求）及其推论——第 64 行第二句（查看后不得继续叫盲测）。第 62 行第三句（通道与阈值选择使用 calibration）与第 64 行第三句（禁止根据测试集选择）是同一违反的后果面：当 calibration 与已观察 holdout 共享全部模板时，calibration 上的任何选择都已间接建立在已观察 holdout 的模板行为之上。

### 3.2 违反的机制

**（a）split 是按任务随机洗牌，不是按模板切分。** `generate_live2_tasks.py` 第 395–406 行：新任务的 split 标签按精确计数（协议新任务已观察 holdout 968 / calibration 2,905；结构化新任务 968 / 1,936）由专用种子 RNG（`SEED+101`、`SEED+102`）洗牌分配，代码注释自述“the split is random, not correlated with template or task order”。即：同一模板的任务被随机分到两边——这正是 §5 第 62 行禁止的做法（“不能仅把同一模板换名字后随机分到 train 与 test”），此处连改名都没有，同一个模板值原样跨 split。结果见 §2.2：27/27 种模板跨 split，每模板已观察 holdout 占比 21.1%–40.1%，无一例外。

**（b）冻结集原本是模板干净的，扩展示破坏了它。** §2.3：原 28 任务中每种模板完整地落在一边（0 种跨 split）。live2 扩展示在模板集合完全不变的前提下（§1 口径修正：新模板类型 0 种），把每个模板的任务实例随机分到两边，事后已无法从既有数据中恢复出一个“未观察模板”的样本——任何按模板重划 split 的尝试都会发现两边都没有未观察过的模板。

**（c）模板决定结果，calibration 已能预测已观察 holdout。** 这不是假设性的泄漏，而是磁盘数据直接显示的：每模板 B5−B1 均值差（§5.3）从 −25.45pp（`date_filter_tz`）到 +98.56pp（`missing_base`），7 种模板为大幅正值（`missing_base` +98.56、`numeric_unit_error` +98.22、`negative_amount` +90.53、`similar_ids` +81.21、`tax_gross` +59.47、`tax_missing` +52.33、`error_location` +41.56），其余 20 种模板的差值全部在 −25.45pp 至 0 之间。全部 +18.82pp 平均优势由这 7 种模板驱动。

**（d）已观察 holdout 的数据已被用于设计决策（磁盘可查的三件事）。**

1. 28 任务 live 轮（2026-11-26）把全部 28 个任务（含 8 个已观察 holdout 任务）都跑了 live，正式样本量目标 6,805 正是由该轮观测到的配对分歧率重算得出（`artifacts/W12/live.md` 首节；`results/verdict.json` 注“recomputed 2026-11-26 from the observed paired disagreement rate”）。样本量这一设计决策的输入包含已观察 holdout 数据。
2. live2 校验（`validate_live2_tasks.py`）在任何 live2/live3 调用之前，对全部 6,805 个任务（含已观察 holdout 的 1,944 个）跑了离线 harness，并确立了 B1 失败集合 = 多余材料任务集合（对称差 0，`live2_tasks_validation.md` §5）。各条件的模板级失败结构在正式 live 运行前已被观测。
3. live3 的“正式样本量是否达到”判断本身由全量 6,805 任务的观测分歧率重算（`live3_run.json` 各比较的 `formal_n_at_observed_disagreement` / `formal_n_at_wilson_upper_disagreement`；`live3.md` 冻结设计节）。该判断的输入包含已观察 holdout 数据。

诚实说明（不夸大）：−2pp 非劣界限本身是 2026-11-25 预注册的（`artifacts/W12/preregistration.json`，在 live2 扩展示之前），没有证据表明该界限数值是在看过已观察 holdout 后调出来的。本项违反的成立不依赖于“界限被调过”这一主张——它成立于 split 设计本身：§5 第 62 行要求按模板切分，而实际切分是模板内随机；且第 64 行“查看后不得继续叫盲测”已被触发（已观察 holdout 的结果已被查看、报告、分算，见 `live3_run.json` 的 `by_split_condition` 与 R2 S5）。R2 `sensitivity.md` 第 56 行称“holdout（1,944 任务，未参与任何阈值/策略选择）”——该表述以“未参与选择”论证 holdout 仍有效；但在全部模板共享的前提下，“未直接参与选择”不等于“未被间接看到”，该论证不成立，应予纠正。

**（e）结论。** 既有已观察 holdout 不是盲测 holdout：它与 calibration 共享全部 27 种模板，其任务是同模板的新取值而非新模板。按 §5，冻结协议下的正式实验不能以它作为最终公开结果的依据。

## 4. 正式结论句（原文照抄，供第 7 号工作员写入 `live3.md` 与 `review_package.md`）

> 若无法仅靠既有数据满足冻结协议，正式实验维持 INCONCLUSIVE、既有数据降为探索性证据

（上句为第 4 号工作员的正式结论句原文，第 7 号工作员引用时不得改写、不得加限定词、不得把“维持 INCONCLUSIVE”弱化为“建议 INCONCLUSIVE”。）

## 5. 模板簇 bootstrap（支撑分析）

### 5.1 方法（写清以备复现）

- **数据源**：`artifacts/W12/results/live3_runs.jsonl` 原始记录（244,980 条），不含任何新调用；每任务通过率先按 `make_live3_results.py` 的同一口径聚合：每任务-条件分母为 6 次运行（3 重复 × 2 供应商），`task_passed` 为真计通过、否则计失败——harness-error 与传输失败运行计为失败（与 R2 证据 (d) S2b 的实测结论一致；`live3.md`“harness-error 不计入质量分析”的说法不准确，分母合计 244,980 即为明证）。我方重算的每任务通过率与 `live3_run.json` 的 `per_task` 逐项相等（0 处不符）。
- **簇定义**：effective template（§0 定义），共 27 簇；簇大小 243（`repeat_ack` 244、`tax_gross` 486）。簇内任务共享同一模板结构（同一控制 op 或同一评分分支），簇间视为近似独立——这是 §5 的切分单位，也是本分析与任务单位 bootstrap 的唯一区别。
- **统计量**：三组主比较（B5 vs B1、B2 vs B1、B3 vs B1）的配对均值差（pp）。每任务先聚合为通过率，再取配对差，与正式分析（04 §8）一致。
- **重采样**：模板簇 bootstrap，有放回抽取 27 个簇（簇被抽中 k 次则其全部任务计 k 次），每次重采样统计量 = 被抽中任务的配对差均值（分母为被抽中任务总数，随簇大小而变）；10,000 次重采样；种子 **20261130**（独立 RNG，与任务单位 bootstrap 的 20261129 种子流分开）；百分位数用 `make_live3_results.py` 的线性插值 `percentile`；单侧 95% 下界 = bootstrap 分布的 5% 分位数；95% CI = [2.5%, 97.5%]；p 值为 bootstrap 差值 ≤ −2pp 的比例；三组比较的 p 值按与正式分析相同的 Holm 程序校正。
- **校验**：先用同一脚本复现任务单位 bootstrap（种子 20261129，10,000 次）：三组观测差、95% CI、单侧下界与 `live3_run.json` 的 `primary_comparisons` 逐值一致（精确到小数点后 4 位，见 §5.2 对照列）。复现通过后才切换重采样单位为模板簇。
- **种子敏感性**：另用种子 20261131、20261132、1 各跑 10,000 次模板簇 bootstrap，B5 下界分别为 +7.36、+7.31、+7.31pp；B3 下界 +2.11、+2.30、+1.96pp；B2 下界均为 −0.13pp。蒙特卡洛波动约 ±0.05–0.17pp，不改变任何定性结论。

### 5.2 结果表

| 比较 | 观测均值差 | 任务单位 95% CI（复现 = 已发表） | 任务单位单侧 95% 下界 | **模板簇 95% CI** | **模板簇单侧 95% 下界** | 模板簇 p（vs −2pp） | Holm 校正 p |
|---|---|---|---|---|---|---|---|
| B5 vs B1 | +18.82pp | [+17.93, +19.75] | +18.07pp | [+5.54, +33.40] | **+7.41pp** | 0.0005 | 0.001 |
| B2 vs B1 | −0.02pp | [−0.23, +0.18] | −0.20pp | [−0.16, +0.11] | **−0.13pp** | 0.0 | 0.0 |
| B3 vs B1 | +11.35pp | [+10.66, +12.05] | +10.77pp | [+0.98, +23.95] | **+2.23pp** | 0.0008 | 0.001 |

读法：模板簇 bootstrap 下，三组比较的单侧 95% 下界仍全部高于 −2pp 非劣界限（数值上“通过”），但区间宽度暴增（B5 的 CI 宽从 1.82pp 扩到 27.86pp；B3 从 1.39pp 扩到 22.97pp）——有效独立样本是 27 个模板簇，不是 6,805 个任务。**这组数字是支撑分析，不是正式结论的修复**：在 §5 违反成立的前提下，它们只能作为探索性证据的区间描述，不能把正式实验的裁决从 INCONCLUSIVE 改回 PASS。B2 的模板簇下界 −0.13pp 高于任务单位的 −0.20pp，纯属该比较簇间异质性极小（B2 与 B1 几乎处处相同，见 §5.3），不代表模板簇 bootstrap 总是更宽松。

### 5.3 每模板观测均值差（pp；模板决定结果的直接证据）

| 模板 | n | B5−B1 | B2−B1 | B3−B1 |
|---|---|---|---|---|
| blocked_401 | 243 | −2.19 | −0.07 | −0.14 |
| budget_termination | 243 | −3.16 | +0.07 | −0.07 |
| concurrent_cas | 243 | −2.54 | +0.07 | +0.14 |
| currency_mismatch | 243 | +0.00 | +0.00 | +0.00 |
| date_filter_tz | 243 | −25.45 | +0.21 | −4.46 |
| duplicate_rows | 243 | +0.00 | +0.00 | +0.00 |
| empty_table | 243 | +0.00 | +0.00 | +0.00 |
| epoch_restart | 243 | −2.26 | −0.07 | −0.07 |
| error_location | 243 | +41.56 | −0.07 | −18.79 |
| idempotent_diff | 243 | −2.06 | −0.27 | −0.14 |
| idempotent_same | 243 | −1.99 | +0.00 | −0.07 |
| missing_base | 243 | +98.56 | +0.00 | +0.00 |
| missing_usage | 243 | −2.13 | −0.07 | −0.21 |
| model_switch | 243 | −1.85 | +0.00 | −0.07 |
| native_unimplemented | 243 | −1.10 | +0.00 | +0.14 |
| negative_amount | 243 | +90.53 | +0.82 | +89.71 |
| numeric_unit_error | 243 | +98.22 | −0.27 | +15.78 |
| oversize_payload | 243 | −1.37 | −0.27 | −0.27 |
| repeat_ack | 244 | −1.43 | +0.14 | +0.00 |
| similar_ids | 243 | +81.21 | +0.48 | +64.13 |
| tax_gross | 486 | +59.47 | −0.75 | +72.98 |
| tax_missing | 243 | +52.33 | +0.14 | +27.37 |
| unit_convert | 243 | −0.34 | +0.21 | −0.21 |
| unknown_schema | 243 | −1.17 | +0.34 | −0.21 |
| version_delta | 243 | −0.55 | −0.48 | −0.89 |
| wrong_digest | 243 | −2.33 | +0.07 | +0.00 |
| wrong_scope | 243 | −2.33 | +0.00 | +0.21 |

要点：B5 的 +18.82pp 平均优势由 7 种模板驱动（`missing_base`、`numeric_unit_error`、`negative_amount`、`similar_ids`、`tax_gross`、`tax_missing`、`error_location`），其余 20 种模板的 B5−B1 均在 −25.45pp 至 0 之间。模板层面的异质性就是 §5 要求按模板切分的理由：6,805 个任务不是 6,805 份独立证据，而是 27 种模板行为的重复观测。

### 5.4 关于 GPT 测得的下界约 +7.37pp

- **磁盘核实结果：全仓 grep 未找到任何载有 +7.37pp 的文件**（`7.37`、`7.3` 均无命中），故该数字的原始出处、所指比较与计算方法均无法从磁盘核实。本证据不把它当作已证实数字引用。
- **我方独立重算的对照**：模板簇 bootstrap 下，**B5 vs B1 的单侧 95% 下界为 +7.41pp（种子 20261130）**，另三个种子下为 +7.36、+7.31、+7.31pp——GPT 的约 +7.37pp 落在我方种子敏感性区间（+7.31–+7.41pp）内，与 B5 vs B1 的下界一致。另两组的模板簇下界与之相去甚远（B3 约 +2.0–+2.3pp；B2 约 −0.13pp），不可能被误认作 +7.37pp。因此：**如 GPT 的 +7.37pp 有所指，它指的只能是 B5 vs B1 这一组比较的模板簇单侧 95% 下界**；0.04pp 级的差异属于种子/重采样次数/百分位插值口径的蒙特卡洛波动，不构成实质分歧。
- 无论 GPT 数字的出处如何，它不改变 §4 的正式结论：模板簇下界仍为正只是探索性证据的区间描述，不能治愈 §5 违反。

## 6. 分算补充：已观察 holdout 与 calibration 各自的观测结果（非盲测，仅供对照）

任务单位 bootstrap（与正式分析同一方法：种子 20261129，10,000 次，Holm 校正），仅作 split 内重算；两边数字均为**已观察**结果，不作盲测证据。

| split | n 任务 | B5 vs B1 观测差 / 单侧 95% 下界 | B2 vs B1 观测差 / 单侧 95% 下界 | B3 vs B1 观测差 / 单侧 95% 下界 |
|---|---|---|---|---|
| calibration | 4,861 | +17.88pp / +17.00pp | −0.02pp / −0.22pp | +10.79pp / +10.10pp |
| 已观察 holdout（已观察（observed），非盲测 holdout） | 1,944 | +21.17pp / +19.73pp | −0.01pp / −0.35pp | +12.74pp / +11.57pp |

与 R2 S5（`artifacts/R2/sensitivity.json`、`sensitivity.md`）交叉核对：点估计逐值一致（B5 已观察 holdout +21.168pp、calibration +17.884pp；B3 已观察 holdout +12.740pp、calibration +10.793pp）；单侧下界相差 ≤0.01pp（R2 S5：B5 已观察 holdout +19.719、calibration +17.009；B3 已观察 holdout +11.583、calibration +10.104；B2 已观察 holdout −0.343、calibration −0.226），差异属于不同 RNG 流的蒙特卡洛波动。值得注意的现象：已观察 holdout 上的 B5 优势（+21.17pp）反而大于 calibration（+17.88pp）——在模板共享的前提下，这正是“已观察 holdout 可由 calibration 预测”的表现，不是盲测复现的证据；两边均值差的差异主要来自模板混合比例不同（例如 `version_delta` 的已观察 holdout 占比 40.1%，`oversize_payload` 仅 21.1%）。

## 7. 正式实验要满足冻结协议，需要什么

二选一，没有第三条路（仅靠既有数据无法满足，见 §4 结论句）：

1. **全新未观察模板的 holdout 样本**：按 04 §5 第 62 行，构造与 calibration 模板集合不相交的新模板（新控制 op 或新结构化评分模板，而非同一模板的新取值），在这些新模板上冻结策略后一次性运行 holdout；新模板集合的规模需按 04 §6 功效规则重新核定（以模板簇为单位的思考：27 簇的经验表明，任务数不等于独立样本数，新 holdout 的模板种数本身就是设计参数）。此路径下既有 6,805 任务的 live3 数据仍保留为探索性证据。
2. **正式修订 04 冻结文档**：若项目决定接受“同一模板随机分 split”的设计（例如承认模板内随机分 split 并改用模板簇 bootstrap 作为正式推断单位），必须走冻结文档的变更程序——修订 04 本身、记录修订理由与生效版本、并按 §5 第 64 行把既有已观察 holdout 明确降级为非盲测。**不得悄悄改**：任何只改文字、不留修订记录、不重新预注册的做法都与冻结协议相悖；修订后的新实验版本需重新预注册、重新冻结任务列表与策略，已跑过的既有数据不得直接继承为新版本的正式样本。

## 8. 未解决的缺口与局限

1. **GPT 的约 +7.37pp 无磁盘出处**：全仓 grep 无任何文件载有该数字（见 §5.4）。我方独立重算与之相符（B5 vs B1 模板簇下界 +7.31–+7.41pp），但这只是相符性证据，不是出处核实；若终审需要该数字的原始计算记录，需向 GPT 侧索取。
2. **R2 终审 FAIL 的裁决文本不在磁盘上**：`artifacts/R2/` 与 `reviews/` 均无 R2 终审裁决文件（仅有 R1 FAIL 的记录与 R2 证据包）。本证据的 “R2 终审 FAIL” 取自任务书给定背景，未独立核实裁决原文。
3. **模板簇 bootstrap 仍假设 27 簇相互独立**：协议簇与结构化簇共享同一套 required_material 机制（多余材料结构），簇间可能存在相关性；27 这个有效样本数本身可能仍偏乐观。本分析的区间应理解为“按模板簇校正后的下限估计”，不是对真实不确定性的完整刻画。
4. **本证据不处理 live3 的其他 R2 问题**（harness-error 严格读法、费用完整性等），只负责模板分割与统计范围；正式结论句（§4）仅针对 §5 违反这一项。
5. **无新数据可补救**：任何对既有数据的再切分、再加权都不能造出未观察模板；§7 的两条路都需要新工作（新模板样本，或正式修订程序），本工作员无法仅靠既有数据闭合。

## 附录：复现方法

- 模板统计：`artifacts/R3/template_stats.py`（模板定义直接 import 生成器 `generate_live2_tasks._effective_template`，与生成器、校验脚本同一定义），输出 `artifacts/R3/template_table.json`。
- 模板簇 bootstrap：`artifacts/R3/cluster_bootstrap.py`（先复现任务单位 bootstrap 并与 `live3_run.json` 逐值比对，再切换重采样单位为模板簇），输出 `artifacts/R3/cluster_bootstrap.json`；种子敏感性：`artifacts/R3/seed_sensitivity.py`（种子 20261130 / 20261131 / 20261132 / 1）。
- 全部脚本纯 Python 标准库、离线运行；零模型调用；未修改 `artifacts/R3/` 以外的任何文件。
