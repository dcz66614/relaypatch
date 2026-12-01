# W12 强基线与完整交接实验（离线部分完成；live 部分 BLOCKED_EXTERNAL）

## 结论先行

** verdict：INCONCLUSIVE。** live 质量未测、live 费用未测、正式样本
未达到（28 任务，正式目标约 1546）、live 预算 $0。按 04 §6、§9，
结论写 INCONCLUSIVE，不放宽标准。**W12 不标 DONE**：完整验收要求
live_provider（`live_provider required_for_full_acceptance`），live
部分记 BLOCKED_EXTERNAL，离线部分已做完并记录在案。

## 实现

`relaypatch/bench/`（新目录，与 `relaypatch/relaypatch/` 包并列，
`PYTHONPATH=relaypatch` 下以 `bench.*` 导入）：

- `tasks.py` — 冻结任务集 28 个：16 个确定性协议任务（§4A：重复
  ACK、幂等键同/不同载荷、401 回路、错误作用域/digest、缺 base、
  并发 CAS、epoch 重启、模型切换、usage 缺失、预算终止、超限
  payload、未知 schema、数值单位错误、未实现原生通道）+ 12 个结构
  化数据任务（§4C：GBP 税、中英发票、版本差量、单位换算、时区过
  滤、精确错误定位、相似 ID、负数、币种错配、重复行、空表，均有真
  值）。按来源簇（protocol / structured）划分，calibration 20 +
  holdout 8；任务列表 hash 冻结在预注册里，跑后不调参。
- `baselines/strategies.py` — 六个可跑条件（§3）：B0 优化单 agent
  （全对象 + 最新一轮）、B1 框架原生 handoff（仅合同 required_fields）、
  B2 原生缓存（B1 + 供应商缓存，字段字节范围用
  `materialize.fragments_for` 精确量取）、B3 人工规则式引用（固定规
  则：required_fields + objective + budget + deadline）、B5 RelayPatch
  （真实 W10 编译器，全量 artifact 字段 + 全部保留项）、naive 全历史
  （教学展示，标 teaching_only）。B6/B7 原生通道报 unsupported
  （无原生后端，绝不伪造）；B4 LeanCTX 记 not_run（无现成实现可引，
  不编造对照）。
- `control_ops.py` — 16 个协议操作，全部走真实库代码（Store /
  Runtime / control / session / verification），每任务跑一次；控制面
  是共享基础设施，各基线的结果相同，基线之间只比传输。
- `compare.py` — harness：每任务用种子 RNG 随机化条件顺序；冷
  （第 1 次重复，空缓存）/热（第 2–3 次，预热缓存）分层；聚合总字节、
  调用数、缓存命中、确定性完整性、harness 延迟 p50/p95、全部尝试/
  修复/回退；配对 bootstrap（10,000 次重采样，任务为重采样单位，
  §8）算相对 B1 的每任务字节差。harness 延迟是离线 harness 自身的
  墙钟时间，明确标注不是模型延迟。

## 预注册

`artifacts/W12/preregistration.json`
（`make_preregistration.py` 生成，在 holdout 跑之前冻结）：实验
ID RP-W12-20261125、任务列表 hash
`sha256:08518282b2609…`、信息权限（各条件同等输入）、版本（模型
none）、预算（live $0）、评分器、簇划分、非劣界限 2pp、单侧
alpha 0.05、功效 0.80、正式 N 目标 1546、排除规则、种子 20261125、
每任务 3 次重复。无 git 仓库覆盖本工作区，记 `git_sha: null`（以任
务列表 hash 为冻结依据）。

## 离线实测

`artifacts/W12/results/offline_run.json`（504 次运行：28 任务 ×
6 条件 × 3 重复；种子相同则除 harness 延迟外逐字节可重现）：

| 条件 | 任务通过 | 总字节 | 完整性失败 |
| --- | --- | --- | --- |
| B0 单 agent | 84/84 | 13,338 | 0 |
| B1 原生 handoff | 54/84 | 3,258 | 30 |
| B2 原生缓存 | 54/84 | 1,252 | 30 |
| B3 规则引用 | 54/84 | 16,380 | 30 |
| B5 RelayPatch | 84/84 | 174,078 | 0 |
| naive 全历史（教学） | 84/84 | 21,486 | 0 |

- B1/B2/B3 在 10 个任务上确定性失败（30 次运行）：它们只传合同
  required_fields，丢了任务实际需要的币种、时区、审计注、来源等字
  段——丢字段是失败，不是静默节省。B0/B5/naive 全过。
- B2 热运行只重发 166 字节（其余命中缓存；剩余为 JSON 结构字节，
  缓存省不掉字段载荷之外的括号与逗号）。
- **B5 发了最多字节（174,078，约 B1 的 53 倍、naive 的 8 倍）。**
  原因实测确认：W10 编译输出是带逐项来源记录的完整文档，每项都带
  71 字符 digest、字节范围、行号与内容；小任务上保留项的元数据主导
  了体积。P01 单任务实测：B5 2,204 字节 vs B1 41、 B0 174、naive
  271。这是传输层面的实测事实，不改编译器去迎合基准（§5 禁止跑后
  调参），也不据此作任何质量或节省结论。
- 配对字节差（相对 B1，冷启动，每任务）：B0 +120.0 [112.4, 127.4]、
  B2 0.0 [0.0, 0.0]（冷启动与 B1 相同）、B3 +156.2 [153.8, 158.7]、
  B5 +2033.6 [1967.5, 2094.9]、naive +217.0 [209.4, 224.4]。区间量
  化的是任务组合间的差异，不是模型采样噪声（离线无采样）。
- 费用：已知 $0（离线无任何计费调用）；未知项全部列出（model_input、
  model_output、judge、tools、cache_storage、cpu、gpu、network），
  一律不填零。CPAO undefined（无 live 合格结果）。

`artifacts/W12/results/live_status.json`：live 部分
BLOCKED_EXTERNAL（live 预算 $0；W09 的 $1 预算只覆盖探测本身）。
`artifacts/W12/results/verdict.json`：总 verdict INCONCLUSIVE，
并列出未宣称项（cost_saving、quality_non_inferiority、
cpao_improvement、latency_improvement）。

## 测试与验证

`relaypatch/tests/test_bench.py`：26 个新测试（任务集、基线性质、
16 个 control op 全过、评分器、harness 确定性/聚合/ verdict /
bootstrap）。**全量 207 个测试：206 通过 + 1 跳过**（181 旧 + 26
新），系统解释器与 probe venv 双跑；plan、demo（模型调用 0）、
verify、独立合同 5/5 全部通过，日志见 `artifacts/W12/`。

## 修 harness 时抓到的三个真实缺陷

1. `op_model_switch` 把 receipt digest 当 delivery digest 传给
   revalidate → "delivery unknown"；`deliver()` 返回的两个 digest
   不同，已改传 `delivery_digest`。
2. 评分器 Decimal 指数未归一（"144.000" vs "144.00"）、S02 的“缺
   失即预期结果”被当成失败；已按 2 位小数 quantize、缺失列表与预
   期精确比对。
3. B2 缓存按逐字段重编码求和计量，括号每字段重复计一次，一度算出
   负的热运行字节；已改用 `fragments_for` 量取字段在 canonical
   载荷内的精确字节范围。

## 限制（诚实记录）

- 离线比较只证明传输与确定性完整性，不证明模型质量、不证明节省、
  不证明延迟。任何“RelayPatch 更便宜/更快”的说法都需要 live 实验，
  目前没有。
- B5 的字节数按当前 W10 输出格式实测；格式本身不在 W12 改动范围，
  改格式是产品决策，不是基准调参。
- harness 延迟 p50/p95 是本机离线代码的墙钟时间，与模型延迟无关。
- 预注册无 git SHA（工作区不是 git 仓库）；冻结依据是任务列表 hash。
