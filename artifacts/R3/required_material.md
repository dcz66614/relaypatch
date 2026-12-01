# RelayPatch R3 — required_material 定义与分层重算（第 5 号工作员）

- 生成时间：2026-11-28（R3 工作，离线，零模型调用；未重跑 244,980 次调用）
- 原始输入（只读）：
  - `artifacts/W12/results/live3_runs.jsonl` — 244,980 行，
    sha256 `3da20852700f7842b8d6583789b702727c4b8f4896edd32b7603569f04da0f08`
    （与 R2 `sensitivity.md` 记录的哈希一致）
  - `artifacts/W12/live2_tasks.json` — 6,805 个任务定义（live3 与 live2 共用同一任务清单）
  - `artifacts/W12/results/live3_verdict.json` — 仅作 sanity 对照，不作为重算输入
- 重算脚本：`artifacts/R3/recompute_stratified.py`（输出 `artifacts/R3/stratified_recompute.json`）、
  `artifacts/R3/recompute_supplement.py`（输出 `artifacts/R3/stratified_supplement.json`）
- 本文件只写 `artifacts/R3/`，不改 `live3.md`、`report.json`、`review_package.md`（第 7 号工作员负责写入）。
- 原则：报告文字与磁盘不符时以磁盘为准；下文所有数字均来自上述两个原始文件的重算。

## 结论先行（复核 GPT 分层结果）

- **4,375 复现：是。** B1 材料齐全的任务恰为 4,375 个（6,805 − 2,430），与 GPT 的 4,375 逐个一致。
- **−3.01pp 复现：是。** 在该 4,375 任务子集上，B5 通过率 77.46%，B1 通过率 80.47%，
  差值 **−3.01pp**（配对均值差 −3.013pp，汇合通过率差 −3.013pp；95% CI [−3.30, −2.73]pp）。
- **B5 的整体优势集中在材料不全的 2,430 个任务上。** 在该子集上 B5 69.37% vs B1 11.24%，
  差值 **+58.13pp**。整体 +18.82pp 几乎全部由这 2,430 个任务贡献。
- **在材料齐全的子集上，B5 不仅低于 B1，而且低于 −2pp 非劣界限。**
  单侧 95% 下界为 −3.25pp（< −2pp）；若对该子集单独按 −2pp 界限判定，B5 不通过。
- **B2 的 live“缓存”没有可观测的真实缓存效应。** B1 与 B2 发给模型的载荷逐字节相同，
  供应商报告的 cached_tokens 在 B1/B2 两臂上逐格相同；B2 的差别只存在于离线字节记账里。
- **“B1/B2/B3 各失败恰好 2,430 个”只在离线完整性口径下成立。**
  Live 实测中 B1 在 816 个 extra-material 任务上至少通过一次（靠猜中缺失字段或评分器只查存在性），
  只有 1,614 个任务 6 次全败；且 B1 在 707 个材料齐全的任务上同样 6 次全败。
  详见 §3。

---

## 1 required_material：评分必需的全部字段

### 1.1 定义

`required_material` 是**接收方为通过确定性评分必须持有的输入字段集合**，
即任务定义（`live2_tasks.json`）中每个任务的 `required_material` 字段。
它与合同字段 `required_fields` 的区别是设计上的：

- `required_fields`：合同的字段选择，是 B1/B2/B3 实际发送的字段（`relaypatch/bench/baselines/strategies.py`
  `build_payload`：B1/B2 发送 `{f: obj[f] for f in task["required_fields"]}`，B3 在此之外只加
  objective/budget/deadline）。
- `required_material`：评分器实际要用的字段。`relaypatch/bench/compare.py` `score_structured`
  第 129 行：`missing = [f for f in task["required_material"] if f not in material]`，
  且 `passed = not other_missing and not mismatches`——**任何一个 required_material 字段不在
  接收方答案里，该次运行即失败**，与该字段的值是否被任何计算分支读取无关。
  对 protocol 任务，`relaypatch/bench/live.py` `score_live_answer` 用
  `StructuredVerifier.verify({f: object[f] for f in required_material}, answer)` 逐值核对
  required_material 的每一个字段（缺失或值不符都失败），外加共享 control op 必须通过。
- 因此“评分必需”的判定标准是**评分器读不读它**，不是“它看起来重不重要”。
  下表逐字段说明评分器的哪个分支读它。

合同锚点：`03_TECHNICAL_SPEC.md` §5（TaskContract 至少包含 required_facts 等；权限来自可信工作流定义）、
§6（“字段投影不改变被保留字段……选择是否充分由合同、强基线与实际验收共同决定，不能以‘删除了很多字段’本身证明充分”，
以及“不得静默改写数值、单位、币种、时间、否定条件、权限、文件路径、版本和来源”）、
§15（数值和约束保真：币种、日期、否定句、代码版本须有原对象与交付内容的可比记录）。
`04_EVALUATION_PROTOCOL.md` §3 还要求“原始信息权限保持一致……应另设相同信息、相同输出预算的强文字基线”——
B1/B2 发给接收方的信息少于评分所需的信息，违反了这一公平基线要求（见 §1.4）。

### 1.2 字段表：required_material 全集（21 个字段）与 required_fields 对照

全集取自 6,805 个任务的 `required_material` 并集。`extra` 列 = 该字段在多少任务上属于
`required_material − required_fields`（即 B1/B2/B3 丢掉它的任务数）。
“值核对”列区分两种评分方式：**值核对** = 评分器比较该字段的值；
**仅查存在** = 评分器只要求答案里有这个键，不比较值（见 §1.5 的后果）。

| 字段 | 在 required_fields 中 | 在 required_material 中 | extra 任务数 | 评分器哪个分支读它 |
|---|---|---|---|---|
| `limit_cents` | protocol 除 numeric_unit_error 外（3,646 任务） | protocol 全部（3,646 任务） | 0 | protocol：live verifier 按 `object` 值逐值核对（`live.py` protocol 分支） |
| `status` | 同上（3,646） | protocol 全部（3,646） | 0 | 同上 |
| `revision_note` | 从不在 required_fields | protocol `missing_base`（243） | **243** | protocol：live verifier 按值核对；离线完整性缺失即失败。B1/B2/B3 丢弃 |
| `amount` | numeric_unit_error、error_location、similar_ids、negative_amount、currency_mismatch（1,215） | 同左（1,215） | 0 | structured：`negative_amount` 分支回显比对；`error_location` 分支读 `tax_rate`、不读 `amount` 值，但缺失检查要求其存在 |
| `currency` | 仅 `currency_mismatch`（243） | tax_gross、tax_missing、similar_ids、negative_amount、currency_mismatch、numeric_unit_error（1,701） | **1,458** | structured：仅 `currency_mismatch` 分支读值（与 `expected_currency` 比对算 `mismatch`）；其余 4 个模板**仅查存在**。protocol P15：live verifier 按值核对 |
| `id` | tax_gross、tax_missing、similar_ids、negative_amount（972） | 同左（972） | 0 | structured：`similar_ids` 分支回显比对；其余模板仅查存在 |
| `net` | tax_gross、tax_missing（729） | 同左（729） | 0 | structured：`tax_gross` 分支读值算 `gross = net × (1 + tax_rate)` |
| `tax_rate` | tax_gross、tax_missing、error_location（972） | 同左（972） | 0 | structured：`tax_gross` 分支读值算 `gross`；`error_location` 分支读值判 `error_field`（非十进制即错） |
| `from` / `to` | version_delta（243） | 同左（243） | 0 | structured：`version_delta` 分支读值算 `major`/`minor` |
| `kg` | unit_convert（243） | 同左（243） | 0 | structured：`unit_convert` 分支读值算 `lb` |
| `unit` | unit_convert（243） | 同左（243） | 0 | structured：无计算分支读 `unit` 值，**仅查存在** |
| `deadline_a` / `deadline_b` / `cutoff` | date_filter_tz（各 243） | 同左（各 243） | 0 | structured：`date_filter_tz` 分支读值（含时区偏移）算 `included`。时区信息在值内，不存在独立的时区字段（见 §1.3） |
| `audit_note` | 从不在 required_fields | error_location（243） | **243** | structured：无计算分支读 `audit_note` 值，**仅查存在**。B1/B2/B3 丢弃 |
| `expected_currency` | 从不在 required_fields | currency_mismatch（243） | **243** | structured：`currency_mismatch` 分支读值，与 `currency` 比对算 `mismatch`。B1/B2/B3 丢弃 |
| `row_id` | duplicate_rows（243） | 同左（243） | 0 | structured：`duplicate_rows` 分支读 `row_id` 存在性算 `conflict` |
| `source` | 从不在 required_fields | duplicate_rows（243） | **243** | structured：无计算分支读 `source` 值，**仅查存在**。B1/B2/B3 丢弃 |
| `duplicate_source` | 从不在 required_fields | duplicate_rows（243） | **243** | structured：`duplicate_rows` 分支读其存在性（与 `row_id` 一起算 `conflict`），不比对值。B1/B2/B3 丢弃 |
| `rows` | empty_table（243） | 同左（243） | 0 | structured：`empty_table` 分支读值算行数 |

核对：`required_material` 全集 21 个字段；`required_fields` 全集 16 个字段；
只在 `required_material` 中出现、从不在 `required_fields` 中的字段名共 5 个：
`revision_note`、`audit_note`、`expected_currency`、`source`、`duplicate_source`
（`currency` 在两个全集中都有，但在 1,458 个任务上是 extra）。

extra 字段实例总数 2,673（2,430 个任务 × 1 个 extra 字段，另 `duplicate_rows` 的 243 个任务各有 2 个），
分布（按模板，任务数）：

| extra 字段组合 | 任务族 | 任务数 |
|---|---|---|
| `revision_note` | protocol `missing_base` | 243 |
| `currency` | protocol `numeric_unit_error` | 243 |
| `currency` | structured tax_gross（486，含冻结 S01/S10 各 1）/ tax_missing（243）/ similar_ids（243）/ negative_amount（243） | 1,215 |
| `audit_note` | structured error_location | 243 |
| `expected_currency` | structured currency_mismatch | 243 |
| `source` + `duplicate_source` | structured duplicate_rows | 243 |
| **合计** | | **2,430** |

该分布与任务生成器一致：`artifacts/W12/generate_live2_tasks.py`
`PROTOCOL_EXTRA = {"missing_base": "revision_note", "numeric_unit_error": "currency"}`，
structured 各模板的 extra 字段与冻结 28 任务（`relaypatch/bench/tasks.py`）完全相同；
`relaypatch/tests/test_bench_live2.py::test_extra_material_ratios` 断言 extra 任务总数为 2,430
（新 protocol 484 + 新 structured 1,936 + 冻结 10）。

### 1.3 订正：不存在独立的“时区”字段

任务简报称 B1/B2 丢了“currency/timezone/audit-note/source 等字段”。
**以磁盘为准：不存在独立的时区字段。** `date_filter_tz` 的 243 个任务上
`required_fields == required_material == [deadline_a, deadline_b, cutoff]`，
时区信息编码在三个 deadline 值的 ISO 8601 偏移量里（如 `+08:00`、`Z`），
评分器 `date_filter_tz` 分支用带时区的 `parse()` 比较。B1 完整发送了这三个值，
因此这 243 个任务属于材料齐全的 4,375 子集，B1 在时区上没有信息损失。
“时区”是值内信息，不是被丢的字段——简报措辞在此处不准确。

### 1.4 objective / budget / deadline 不属于 required_material

`objective`、`budget`、`deadline` 在 6,805 个任务的任何一个 `required_material` 里都不出现。
B3 在 `required_fields` 之外加这三项（`strategies.py`），但：

- 评分器（`score_structured` 与 `StructuredVerifier.verify(task["expected"], answer)`）
  从不读取这三项；
- live 侧 `build_user_evidence`（`relaypatch/bench/live.py`）把 `objective` 放进**所有条件**
  的用户消息（`"objective"` 是顶层键，与 material 无关），所以 B1 并不缺少 objective；
- B3 的 `budget` 是固定值 `{"amount": "300.00", "currency": "USD"}`（`strategies.py` 与
  `compare.py::_transmitted` 一致），不是任务的真实预算——它反而向模型泄露了一个 "USD" 先验，
  见 §3.2。B3 在 extra 子集上的部分“恢复”与此有关，不是它补齐了缺失字段。

### 1.5 边界情况（评分器行为，全部以磁盘代码为准）

1. **S02 型（`tax_missing`）：`tax_rate` 在 required_fields 与 required_material 中都有，
   但不在任务对象里。** 这不是传输失败：`strategies.py::_record` 只把“对象里有、材料里没有”的字段
   计为完整性缺失；`score_structured` 的 `tax_missing` 分支把缺失本身当作预期结果
  （`expected == {"missing": ["tax_rate"]}`，须与报告的缺失列表精确相等）。
   因此 243 个 `tax_missing` 任务属于材料齐全子集，B1 不应因此失败。
2. **仅查存在，不查值（structured 任务）。** 对 `currency`（除 currency_mismatch 外）、
   `audit_note`、`source`、`unit` 等字段，`score_structured` 只检查答案字典里有没有这个键，
   不比较值；`StructuredVerifier` 只核对 `expected` 里的计算键（如 `gross`）。
   后果见 §3.2：模型输出错误的 `currency` 值仍可通过。
3. **`null` 也算“存在”。** `score_structured` 的缺失检查是 `f not in material`，
   键存在而值为 `null` 不算缺失。实测：`deepseek|S193_tax_gross|B1_native_handoff|1`
   的答案含 `"currency": null`，仍判通过（`score.structured.missing == []`）。
   同理 protocol 任务的 verifier 会按值核对，`null` 在 protocol 侧不能蒙混——两类任务在此不对称。
4. **control op 与材料无关。** protocol 任务的 control op 是共享确定性代码（每任务跑一次，
   与条件无关），`score_live_answer` 的 protocol 分支要求 control 通过 **且** verifier 通过；
   因此 protocol 任务上 B1 的失败只能来自 verifier（材料值缺失/不符），不能来自 control。

---

## 2 分层重算：方法、定义与结果

### 2.1 子集定义（操作化）

主定义 **R1（设计定义，primary）**：任务是“B1 材料齐全”的，当且仅当
`required_material ⊆ required_fields`，即 B1 的发送字段覆盖评分所需的全部字段。
等价的 JSONL 判定：该任务的 B1 记录的 `offline_completeness.missing == []`。
核对：对全部 6,805 个任务，JSONL 里的 `offline_completeness.missing`
与任务定义的 `required_material − required_fields` **逐任务一致**
（`stratified_recompute.json: design.offline_completeness_matches_design == true`），
且同一任务的 6 条 B1 记录的该字段取值稳定（除 §2.2 的 harness-error 例外）。

- R1 齐全子集：**4,375** 个任务；R1 不全子集：**2,430** 个任务。

为什么 R1 是主定义，而不是纯结果定义：B1 是否“材料齐全”是任务在运行前就固定的设计属性
（合同字段选择 vs 评分所需字段），不依赖模型当次输出的运气。
结果定义会把“模型碰巧猜中缺失字段”的任务误划为材料齐全（见 R2 的 68 个任务），
也会把“模型漏回显了一个已交付字段”的任务误划为材料不全（见 §2.2 的 S1359）。
R1 避免这两种污染；R2/R3 只作敏感性分析。

敏感性定义（供对照，均从 JSONL 的 `score` 字段判定）：

- **R2（结果定义）**：任务无 B1 缺失字段失败，当且仅当其 6 条 B1 运行中没有一条出现
  缺失材料字段信号——structured 任务看 `score.structured.missing` 非空；
  protocol 任务看 `score.verifier.missing` 非空（protocol 的 verifier 预期集本身就是
  required_material 的值，故等价）。`score == null` 的运行（harness/transport/parse 失败）
  不带缺失信号，不计为缺失字段失败（它是另一种失败，见 §2.2）。
  R2 齐全：4,442 个任务；R2 不全：2,363 个任务。
- **R3（`classify_failure` 定义）**：沿用冻结聚合器 `make_live3_results.py::classify_failure`
  的失败原因命名，任一条 B1 运行的失败原因含 `structured_missing` 或 `verifier_missing`
  即判为不全。R3 齐全：3,980 个任务；R3 不全：2,825 个任务。
  **R3 有已知的过度计数偏差**：对 structured 任务，`verifier.missing` 也会在模型漏写
  计算键（如 `gross`）时触发，那是计算遗漏，不是材料缺失；因此 R3 只作边界展示，不作主结论。

### 2.2 边界情况（重算中实际遇到的）

1. **7 个任务的 1 条 B1 运行 `offline_completeness == null`。**
   共 50 条 B1 运行的 `offline_completeness` 为 `null`（全条件合计 263 条，
   与 harness-error 记录数一致；其中 7 条落在 extra 任务上——
   P2119/P2135/P2247/P2263/P2295_missing_base、P2159/P2287_numeric_unit_error，
   其余 43 条落在齐全任务上）。这些全是 `reason` 以 `harness_error` 开头的失败运行
   （`OSError: [Errno 24] Too many open files` 等），`score == null`、`attempts == []`。
   处理：`null` 视为**未知**，绝不视为“无缺失”；R1 分类以任务定义为准，不受其影响。
   （若误把 `null` 当 `[]`，会把这 7 个 extra 任务错划为齐全。）
2. **R2 与 R1 只差 68 + 1 个任务。** R2 齐全（4,442）= R1 齐全（4,375）− 1 个任务
   （S1359_version_delta：6 条 B1 运行中有 1 条出现 `structured.missing`——模型漏回显了一个
   已交付字段，属于模型失误，不是材料不全）+ 68 个 extra 任务（其 6 条 B1 运行全无缺失信号）。
   这 68 个任务全是 `currency_mismatch`（35）与 `error_location`（33）：
   模型对这两类缺失字段的反应是**输出一个猜测值**（错值 → `verifier_mismatch`/`structured_mismatch`），
   而不是留空，因此不产生 missing 信号。它们在设计上仍是材料不全。
3. **B1 在齐全任务上的缺失信号几乎为零。** 26,250 条齐全任务 B1 运行中只有 **1 条**
   出现 R2 缺失信号（即上述 S1359）；14,580 条不全任务 B1 运行中有 **11,163 条**（76.6%）出现。
   设计定义与结果定义高度一致，R1 主结论不受定义选择影响（R2 的差值见下表，方向与量级相同）。
4. **分母口径与冻结聚合器一致。** 每任务每条件恰 6 条运行（3 重复 × 2 供应商），
   harness-error / transport-failed / parse-failed 运行带 `task_passed=False` 计入分母作失败
   （R2 已证实这是冻结代码的实际行为；`live3.md`“不计入质量分析”的说法不准确）。
   `score == null` 的运行共 425 条（B1 69 条 = 50 harness + 18 transport + 1 parse，
   与 R2 `p2_corrections.md` 的划分一致）。

### 2.3 方法（与冻结聚合器相同，独立重实现）

- 分析单位是**任务**（04 §6/§8）。每（任务，条件）先聚合成通过率 = 通过运行数 / 6；
  标题差值 = 全部任务上每任务通过率之差（B5 − B1）的均值，以 pp 计。
  汇合通过率（总通过数 / 总运行数）同时列出；因每任务每条件运行数均为 6，两者数值相同（核对用）。
- 配对 bootstrap：10,000 次重采样，种子 20261129，任务为重采样单位，
  每次重采样用同一索引表（`random.choices`），与 `make_live3_results.py` 的做法相同；
  95% CI 取线性插值百分位 2.5/97.5，单侧 95% 下界取 5% 百分位。
  正态近似 CI（每任务差值的均值 ± 1.96·SE）同时列出作交叉核对。
- Sanity 对照：同一脚本在全样本上重算 B5 − B1 得 **+18.822pp，95% CI [+17.928, +19.748]，
  单侧下界 +18.070pp**，与 `live3_verdict.json` 的已发表值逐位一致
  （18.8219446… / 18.0700465…）；总通过数 165,571 / 244,980、总 cached_tokens 16,217,111
  亦与 verdict 一致。方法可信。

### 2.4 结果表

#### 主表：R1 设计分层（B5 vs B1）

| 子集 | 任务数 | B1 通过率 | B5 通过率 | 差值（配对均值，pp） | 95% CI（pp） | 单侧 95% 下界（pp） | 正态近似 95% CI（pp） | 不一致任务数 |
|---|---|---|---|---|---|---|---|---|
| B1 材料齐全（4,375） | 4,375 | 80.472%（21,124/26,250） | 77.459%（20,333/26,250） | **−3.013** | [−3.299, −2.728] | −3.253 | [−3.300, −2.727] | 631 |
| B1 材料不全（2,430） | 2,430 | 11.235%（1,638/14,580） | 69.369%（10,114/14,580） | **+58.134** | [+56.571, +59.712] | +56.818 | [+56.585, +59.684] | 1,869 |
| 全样本（对照） | 6,805 | 55.747%（22,762/40,830） | 74.566%（30,447/40,830） | +18.822 | [+17.928, +19.748] | +18.070 | — | 2,500 |

读法：整体 +18.82pp 全部来自 2,430 个材料不全任务上的 +58.13pp；
在 4,375 个材料齐全任务上 B5 反而低 3.01pp，且整个 95% CI 都在 0 以下、
也在 −2pp 非劣界限以下。

#### 同子集的其他比较（配对 bootstrap）

| 子集 | B2 − B1（pp） | 95% CI | B3 − B1（pp） | 95% CI |
|---|---|---|---|---|
| 材料齐全（4,375） | −0.008 | [−0.141, +0.133] | −0.350 | [−0.510, −0.187] |
| 材料不全（2,430） | −0.041 | [−0.562, +0.487] | +32.414 | [+30.727, +34.095] |

B2 在两个子集上都与 B1 无差别（与 §4 的载荷同一性一致）；
B3 在材料不全子集上高 32.41pp——但这不是 B3 补齐了缺失字段（它同样丢 extra 字段，
离线完整性失败任务数同样是 2,430），机制见 §3.2。

#### 敏感性：换用 R2 / R3 定义，结论不变

| 定义 | 齐全子集任务数 | 齐全子集 B5 − B1（pp） | 95% CI | 不全子集 B5 − B1（pp） | 95% CI |
|---|---|---|---|---|---|
| R1 设计（主） | 4,375 | −3.013 | [−3.299, −2.728] | +58.134 | [+56.571, +59.712] |
| R2 结果 | 4,442 | −2.960 | [−3.249, −2.683] | +59.769 | [+58.210, +61.321] |
| R3 classify_failure | 3,980 | −2.642 | [−2.927, −2.370] | +49.062 | [+47.487, +50.649] |

三种定义下，材料齐全子集的 B5 − B1 均为约 −3pp（CI 全在 0 以下），
材料不全子集均为约 +50~+60pp。结论不依赖子集定义的选择。

---

## 3 “2,430 个确定性失败”的准确表述与两个附带发现

### 3.1 离线完整性 vs live 从不通过

| 口径 | B1 | B2 | B3 |
|---|---|---|---|
| 离线完整性失败的任务数（`offline_completeness.missing` 非空） | **2,430** | **2,430** | **2,430** |
| Live 6 次运行全败（0/6）的 extra 任务数 | 1,614 / 2,430 | 1,624 / 2,430 | 1,060 / 2,430 |
| Live 6 次运行全败（0/6）的齐全任务数 | 707 / 4,375 | 707 / 4,375 | 712 / 4,375 |
| Live 在 extra 任务上的通过运行数 | 1,638 / 14,580（11.2%） | 1,632 / 14,580（11.2%） | 6,364 / 14,580（43.6%） |

因此：

- “B1/B2/B3 各失败恰好 2,430 个”**在离线完整性口径下成立**：三者发送的字段集合相同
  （B2 与 B1 的发送字段逐字节相同，见 §4），在恰好 2,430 个任务上缺失评分必需字段。
  B0/B5/naive 的离线完整性失败任务数为 0；B5 的 `unmet` 从不非空。
- **在 live 口径下不成立。** B1 在 816 个 extra 任务（2,430 − 1,614）上至少通过一次，
  共 1,638 条通过运行——模型有时猜中缺失字段（或见 §3.2，输出错值仍通过）。
  反过来，B1 在 707 个材料齐全任务上 6 次全败——“从不通过”不等于“材料不全”，
  模型噪声/任务难度本身就能造成全败（B0 在齐全任务上也有 712 个全败任务）。
  报告中引用“2,430”时必须注明是**离线完整性失败任务数**，不得写成“live 中 B1 在 2,430 个任务上全败”。
- 一个值得注意的对照：在材料齐全的任务上，B5 从不通过的任务数（759）**多于** B1（707）。
  与 −3.01pp 的方向一致：B5 在材料齐全时不是“与 B1 持平”，而是系统性地略差。

### 3.2 B3 在 extra 子集上 +32.41pp 的机制：评分器只查存在 + budget 泄露 "USD"

B3 与 B1 丢同样的 extra 字段，却在 extra 任务上多通过 4,726 条运行
（6,364 vs 1,638）。两个已核实的机制：

1. **评分器对回显字段只查存在、不查值（structured 任务，§1.5）。**
   B3 的材料含固定 `budget: {"amount": "300.00", "currency": "USD"}`，模型常把 "USD"
   抄进答案的 `currency` 槽；只要 `gross` 算对、键存在，`score_structured` 即判通过，
   不管 "USD" 是不是真实币种。实测通过记录（答案 `currency` 均为 "USD"，真实币种在括号内）：
   S013_tax_gross（EUR）、S022_tax_gross（CNY）、S025_tax_gross（GBP）、
   S037_tax_gross（GBP）、S049_tax_gross（CNY）、S046_tax_gross（EUR）。
   B1 的通过记录同样存在错值通过：S2341_tax_gross（真实 GBP，答 USD）、
   S037_tax_gross（真实 GBP，答 EUR）、S130_tax_gross（真实 JPY，答 USD）、
   S166_tax_gross（真实 CNY，答 EUR）；S193_tax_gross 甚至以 `"currency": null` 通过
   （`deepseek|S193_tax_gross|B1_native_handoff|1`）。
2. **"USD" 先验使 B3 在真实币种为 USD 的任务上更高。**
   在 currency-extra 任务（8,748 条运行）上按真实币种分的 B3 通过率：
   USD **78.5%**（1,362/1,734），CNY 63.4%、EUR 63.7%、GBP 62.6%、JPY 66.6%；
   同口径 B1 在各币种上均为 8.6%~10.6%（无币种差异）。
   即 B3 的优势中约 12~15pp 来自 budget 泄露的 "USD" 先验，其余来自机制 1。

   含义：B3 的 +32.41pp **不是**“几行规则代码补齐了缺失字段”的证据；
   它部分度量的是评分器对回显值不核对 + 固定 budget 引入的 USD 先验。
   这一评分器性质是本次重算附带发现的问题，不属于第 5 号工作员的修复范围；
   修复（核对回显值、或去掉固定 budget 的 currency）需要新的实验版本，
   不得在 live3 事后改评分器重算。

### 3.3 B5 在材料齐全子集上低约 3pp 的原因：本次重算未解释

分层只证明了“差值集中在哪里”，没有证明“为什么”。
在材料齐全的任务上 B5 的编译产物仍远大于 B1（离线字节：B5 热+冷合计 84,691,964 vs B1 1,641,384），
可能的机制（长编译文档的格式摩擦、模型在 items 列表中取字段的额外步骤等）均未在本任务中检验。
**不得把 −3.01pp 归因于任何未经检验的机制。** 这是未解决的缺口，见 §6。

---

## 4 B2：真实缓存与模拟缓存的区别

### 4.1 live3 的 B2 是模拟缓存，不是供应商真实缓存命中

- **Runner 侧**：`strategies.py::build_payload` 对 B1 与 B2 生成**完全相同的发送字典**
  （同一行推导式 `{f: obj[f] for f in task["required_fields"] if f in obj}`），
  `run_baseline` 的区别只在 `cache_hit_bytes` 记账：B2 维护一个按 `(task_id, field)` 计的
  字段字节缓存，热重复（repeat 2–3）时把已“缓存”字段的字节从 `bytes_sent` 中减掉。
  `run_live3.py` 的离线参考注释原文：*“B2's cache only changes the cache_hit_bytes accounting,
  never the payload”*（payloads are repeat-independent）。
- **代码级核对（离线，无模型调用）**：对 28 个冻结任务 + 200 个随机 live2 任务
  （种子 7），B1 与 B2 的 payload、material、最终用户证据（`build_user_evidence` 的 canonical JSON）
  **0 处不同**（`stratified_supplement.json: b1_vs_b2_payload_identity`）。
- **“冷/热”分层由 runner 的作业顺序控制**，不是供应商缓存状态：
  冷 = repeat 1，热 = repeat 2–3（`run_live3.py` 按 repeat 分波执行）。
  Runner 从不设置供应商缓存参数、不传缓存键、不读供应商的缓存命中信号作任何决策。
- **因此 live3 的 B2 与 B1 在 live 调用层面是同一实验臂**，只是离线字节记账不同。
  任何“B2 缓存省了多少 token/钱”的说法在 live3 里都没有对应的 live 测量。

### 4.2 供应商 usage 里的 cached_tokens：B1 与 B2 逐格相同

从 JSONL 的 `attempts[].normalized_usage.cached_tokens` 重算（与 verdict 的总数一致）：

| 条件 × 分层 × 供应商 | cached_tokens 合计 | 有 cached>0 的运行数 / 总运行数 |
|---|---|---|
| B1 cold openai / deepseek | 0 / 31,104 | 0/6,805；243/6,805 |
| B1 hot openai / deepseek | 0 / 62,208 | 0/13,610；486/13,610 |
| B2 cold openai / deepseek | 0 / 31,104 | 0/6,805；243/6,805 |
| B2 hot openai / deepseek | 0 / 62,208 | 0/13,610；486/13,610 |
| B0 hot deepseek（对照） | 1,154,859 | 9,231/13,610 |
| B3 hot deepseek（对照） | 1,718,214 | 13,450/13,610 |
| B5 hot deepseek（对照） | 8,818,360 | 13,584/13,610 |
| naive hot deepseek（对照） | 1,738,990 | 13,588/13,610 |

- **OpenAI 臂 122,490 条运行的 cached_tokens 全部为 0**（12 个条件×分层格子全为 0），
  即 gpt-6-luna 在 live3 中没有任何一次报告缓存命中。
- **DeepSeek 反代臂的 cached_tokens 在 B1 与 B2 上逐格完全相同**
  （cold 各 31,104、hot 各 62,208，命中运行数也相同）。
  这是反代对**逐字节相同的提示**做的自动前缀缓存，与 runner 的 B2 记账无关：
  B1 发了同样的提示，得到同样的命中。B2 的“缓存收益”在供应商侧不存在。
- 命中量随提示长度/共享前缀长度增长（B5 ≫ B3 ≈ naive > B0 ≫ B1 = B2），
  符合自动前缀缓存的特征（系统提示 + `answer_fields` 前缀相同），不是某个条件配置了缓存。
- 离线记账对照：只有 B2 的热运行有 `offline_cache_hit_bytes`（合计 **1,013,384 字节**；
  B2 热 `bytes_sent` 80,566 vs B1 热 1,093,578；其余条件冷/热均为 0）。
  这 1,013,384 字节是 runner 的字段字节缓存模型算出来的，从未对应到任何一次供应商计费减免。
- live3 全样本 cached_tokens 合计 16,217,111（与 verdict 一致），其中 B2 贡献 93,312，
  与 B1 的 93,312 完全相同；合计数的绝大部分来自 B5/B3/naive 的长提示，不是 B2。

### 4.3 W09 证据核对：cached_tokens 的实际值全为 0

`artifacts/W09/live_request_evidence.json`（2026-11-25，gpt-4o-mini + deepseek-flash）与
`artifacts/W09/live_request_evidence_openai_6luna.json`（gpt-6-luna）中，三次探针的 usage 字段：

| 探针 | 模型 | 输入 / 输出 | `cached_tokens`（raw `prompt_tokens_details`） | `cached_tokens`（normalized） |
|---|---|---|---|---|
| W09 openai | gpt-4o-mini | 33 / 2 | **0** | **0** |
| W09 deepseek | deepseek-flash | 52 / 3 | **0**（另 `prompt_cache_hit_tokens: 0`、`prompt_cache_miss_tokens: 52`） | **0** |
| W09 openai 6luna | gpt-6-luna | 32 / 28 | **0** | **0** |

（`live_probe.md` 第 31 行与第 101 行亦如实记录 "cached 0" / "cache miss 52 / hit 0"。）

这能证明什么、不能证明什么：

- **能证明**：供应商 usage 里确实报告 `cached_tokens` 这个字段，且本项目的归一化
  （`relaypatch/usage.py`）正确保留了它——字段存在、口径可查。
- **不能证明**：任何真实缓存命中率、任何按任务的缓存对照、以及 B2 的 runner 记账与供应商
  命中的对应关系。三次探针各只有一次 `text_completion` 冷调用（单次、无重复、无共享前缀），
  按设计就不可能命中缓存；0 是预期值，不是“缓存不存在”的证据，也不是“缓存有效”的证据。
- **结论**：W09 不能作为“B2 真实缓存命中”的证据；live3 里唯一的按任务 cached_tokens 记录
  反而显示 B1 与 B2 毫无差别（§4.2）。**RelayPatch 至今没有任何一个实验臂
  真正开关过供应商缓存**——B2 的缓存效应在 live3 中是未测量的（unmeasured），不是测得为零。
  要测量它，需要一个新实验版本：同一任务、同一提示，真实地开/关供应商缓存参数并对照
  `cached_tokens` 与费用；live3 的数据回答不了这个问题。

---

## 5 限定说明（原文照抄，供第 7 号工作员写入 live3.md、report.json 与 review_package.md）

> **限定说明（R3-05，分层重算，2026-11-28，依据：`artifacts/W12/results/live3_runs.jsonl`，
> sha256 `3da20852700f7842b8d6583789b702727c4b8f4896edd32b7603569f04da0f08`；
> 重算脚本 `artifacts/R3/recompute_stratified.py`）：**
>
> live3 整体的 B5 − B1 差值 +18.82pp（95% CI [+17.93, +19.75]pp）**不得单独引用**。
> 该差值几乎全部来自 2,430 个 B1/B2/B3 未获得评分必需材料的任务：
> 在这 2,430 个任务上 B5 通过率 69.37%，B1 仅 11.24%，差值 +58.13pp
> （95% CI [+56.57, +59.71]pp）。B1 在这些任务上的失败是设计造成的——
> B1 只发送合同 `required_fields`，而评分器要求 `required_material` 中的 6 个额外字段
> （`currency` 1,458 任务、`revision_note` 243、`audit_note` 243、
> `expected_currency` 243、`source` 与 `duplicate_source` 243），
> 缺一即判失败；B1/B2/B3 的离线完整性在恰好这 2,430 个任务上失败。
>
> 在 4,375 个 B1 材料齐全的任务上，B5 通过率 77.46%，B1 通过率 80.47%，
> B5 反而低 **3.01pp**（配对均值差 −3.013pp，95% CI [−3.30, −2.73]pp，
> 单侧 95% 下界 −3.25pp）。该区间整体低于 0，也整体低于 −2pp 非劣界限：
> **在材料齐全的子集上单独按 −2pp 界限判定，B5 不通过非劣检验。**
> 换用结果定义的子集划分（R2：4,442 任务，−2.96pp；R3：3,980 任务，−2.64pp），结论相同。
>
> 因此，live3 证明的只是“在 B1 被剥夺评分必需材料时，补齐材料大幅提高通过率”，
> **没有证明** RelayPatch 本身优于一个获得相同信息的强基线。
> 在双方信息相同的任务上，B5 低于 B1 约 3pp，且原因未查明。
> 任何“B5 优于 B1”的表述必须同时附带本分层结果，不得只报整体 +18.82pp。
>
> 另：B2 的 live“缓存”未经证实。B1 与 B2 发给模型的载荷逐字节相同，
> 供应商报告的 cached_tokens 在两臂上逐格相同（OpenAI 臂全部为 0；
> DeepSeek 臂冷/热各 31,104 / 62,208，两臂相同），B2 的差别只存在于离线字节记账
> （热运行 1,013,384 字节）。live3 没有测量过真实供应商缓存的开关效应。
> B3 在材料不全任务上的部分恢复（+32.41pp）亦不得解读为补齐了缺失字段——
> B3 同样丢 extra 字段；其通过部分来自评分器对回显字段只查存在、不查值，
> 以及固定 budget `{"currency": "USD"}` 泄露的 USD 先验（真实币种为 USD 的任务上
> B3 通过率 78.5%，其他币种约 63%~67%）。

---

## 6 未解决的缺口与后续工作

1. **B5 在材料齐全子集上低 3pp 的原因未知。** 本任务只做分层重算，不做机制检验。
   候选解释（编译文档过长、items 列表取字段摩擦等）均未经检验，不得写入结论。
   建议后续工作员检验：按提示长度/任务模板拆分该子集的差值，或做消融（B5 去元数据版）。
2. **评分器对 structured 回显值只查存在、不查值。** §3.2 的 B3 机制与 `currency: null` 通过
   均源于此。这是评分器性质，不是 B1/B5 的性质；修复需新实验版本，不得事后改 live3 评分器。
   建议后续实验在 `score_structured` 中核对回显的材料值（protocol 侧已核对值，两侧应一致）。
3. **真实供应商缓存从未被测量。** live3 的 B2 是模拟缓存（§4）。要回答“B2 是否省钱”，
   需要新实验版本真实开关供应商缓存参数并按任务对照 `cached_tokens`。
4. **分层本身是事后分析。** 预注册未定义该分层；分层变量是任务的设计属性（运行前固定），
   故作为诊断是正当的，但它不是冻结的主分析，不得替代主结论的非劣检验。
5. **GPT 的分层数字已复现，无残留差异。** 4,375（逐个一致）与 −3.01pp（−3.013pp）均复现；
   R2/R3 敏感性分析显示结论不依赖子集定义。本节所列缺口是“下一步研究问题”，不是复算残留。

## 附录：复现命令与文件

```bash
cd ~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff
sha256sum artifacts/W12/results/live3_runs.jsonl
# 3da20852700f7842b8d6583789b702727c4b8f4896edd32b7603569f04da0f08
python3 artifacts/R3/recompute_stratified.py > /tmp/r3_stratified.json
python3 artifacts/R3/recompute_supplement.py > /tmp/r3_supplement.json
```

输出文件：

- `artifacts/R3/required_material.md`（本文件）
- `artifacts/R3/recompute_stratified.py` + `artifacts/R3/stratified_recompute.json`
  （主重算：设计/结果/classify 三种子集定义、配对 bootstrap、never-pass 检查、B2 缓存分解）
- `artifacts/R3/recompute_supplement.py` + `artifacts/R3/stratified_supplement.json`
  （补充核对：never-pass 交叉表、按真实币种分的 B3/B1 通过率、B1/B2 载荷同一性）
