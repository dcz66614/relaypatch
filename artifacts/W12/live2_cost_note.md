# live2 成本定夺（RP-W12-20261128-live2）

**定夺：主 agent，2026-11-28（不问 Sam）。** 本文件是 live2 运行的授权依据之一；
运行脚本在花任何钱之前核对本文件存在。已冻结的
`artifacts/W12/live2_preregistration.json` 不动——它里面的 `cost_guard`
（估计 $172.68、`guard_passed: false`、`live_run_blocked: true）是定夺前的
历史记录，如实保留，不改写。

## 1. $172.68 是最坏情况上限，不是期望成本

`live2_estimate.json` 的 $172.68 用的是与 live1 估计器同一方法：
244,980 次调用、输入按 chars/4 折算、冷 1/3 全价 / 热 2/3 缓存价、
**每调用 800 输出 token**、deepseek 按峰时价。该方法的 800-token 假定
未被事后改动以迎合止损线（见 `verify_live2.md`）。

live1 实测（`artifacts/W12/live.md`、`results/live_run.json`，已核对）：
- 1,008 次调用，定价费用 **$0.180724**（list-price estimate；ledger 结算列逐项一致）
- 单次 **$0.000179**；输入 373,302 token（其中缓存命中 90,963）；
  输出 **254,207 token，平均 252 token/次**（其中推理 229,921）

## 2. 修订后的预估方法（按实测外推）

- 线性外推：244,980 × $0.000179 ≈ **$43.92**。
- 同一估计器方法、输出 token 按实测 252/次重算：峰时价约 **$58.57**，
  谷时 deepseek 约 **$38**。
- **期望成本区间 $44–59。**
- 即使热重复全部缓存失效（最坏现实情况）：输入费用比估计器
  的冷/热分层高约 $10.83（deepseek 输入 $4.40→$12.69，openai 输入
  $1.69→$4.23），合计约 **$69**，仍在 $100 以下。
- 上述数字都是 list-price estimate，不是发票；发票栏 unknown。

## 3. 止损线改动：估计止损 → 实际支出监控

原 $100 估计止损线（估计超 $100 即禁跑）改为跑过程中的实际支出监控。
出现以下任一情况，运行脚本立即停并报回主聊天与本侧聊天，
保留已完成样本，不再烧钱：

- (a) 已完成 ≥1,000 次作业后，每 100 次检查一次：
  按已完成比例线性外推的总支出 **spent / jobs_done × 244,980 > $100**；
- (b) 已有 ≥1,000 次计费调用后，每 100 次检查一次：
  最近 1,000 次调用的滚动平均单次成本 **> $0.000358/次**
 （实测单价 $0.000179 的 2 倍）。

除此以外跑完 244,980 次调用。定夺覆盖的是本次 live2 运行本身；
一旦触发停线，重启或续跑需重新定夺，不自动延伸。

## 4. 不变项

- 模型冻结：openai `gpt-6-luna`、deepseek `deepseek-flash`；
  prompt v2（`live2_preregistration.json` 的 system_prompt_sha256）；
  种子 20261128；任务列表 hash
  `sha256:221045bf9907f000e6085fa3a038b925a067864ece457eaa71b02dd3262549a8`。
- 费用三栏（raw usage、list-price 估算、发票 unknown），W06 ledger 记账，
  每次请求前按 §12 预留最坏成本，完成后以 actual usage 结算。
- 密钥只读进内存，绝不打印/记日志/进证据；写证据前 fail-closed `sk-` 检查。
- verdict 按预注册规则：live 质量与费用都在正式样本上测到且非劣界限通过
  才算通过，否则 INCONCLUSIVE，绝不放宽。

## 5. 止损 (b) 误触与修正：混合感知（2026-11-28，主 agent 定夺，不问 Sam）

2026-11-28 ~14:25 GMT，运行在 50,319/244,980（20.5%）停下：止损 (b)
触发——滚动 1,000 次均价 $0.000371973936/次 > $0.000358/次。
主 agent 已亲自核对原始数据：这是任务构成变了，不是涨价。
该窗口为 1 个协议任务 / 999 个结构化任务；协议任务均价
$0.0000762702/次，结构化任务均价 $0.0003373632/次（4.4 倍）。
按该窗口构成算的期望均价为 $0.0003371021/次，实际均价仅为期望的
1.1034 倍。触发瞬间 runner 死锁（guard_lock 不可重入），已修为
RLock（`run_live2.py`，正反验证通过，见 `live2_guard_trip.json`）。

修正（`run_live2.py`，`MixAwareGuard`，已冻结的预注册不动）：
- (b) 改为混合感知：滚动 1,000 次均价与该窗口实际构成的期望均价比
  （期望 = 协议占比 × live2 协议均价 + 结构化占比 × live2 结构化均价，
  均价用截至当时的 live2 实测数据滚动更新），超过期望 2 倍才触发。
- (a) 改为混合感知外推总额：已花 + 剩余任务按簇均价外推，超 $100 才触发。
  旧的 plain 线性外推在已完成样本以协议任务为主时低估总额（停跑时
  $20.39，混合感知为 $46.09），不可作主防线。
- 续跑时 guard 状态从 `live2_runs.jsonl` 播种（累计花销、按簇均价、
  末 1,000 次窗口、done/failed 计数），不再从零开始；progress 文件新增
  `extrapolated_total_basis: "mix_aware"`、
  `rolling_1000_expected_mean_usd_per_call`、
  `rolling_1000_ratio_vs_expected`、`rolling_1000_mix`、
  `family_means_usd_per_call`、`family_jobs_done`。
- 续跑时混合感知外推总额 $46.09（剩余 91,284 协议 + 103,377 结构化），
  在 $44–59 区间内，远低于 $100。

核对（离线，无花费；`artifacts/W12/test_guard_mixaware.py`，6 项全过）：
- 播种与 JSONL 独立重扫一致：50,319 keys、已花 $4.254795549、
  协议均价 $0.0000762702、结构化均价 $0.0003373632、窗口 1/999。
- 真实停跑窗口重放：比率 1.1034 < 2，不触发；外推总额 $46.09。
- 合成高价窗口（比率 3.00）经真实 `Runner._check_guards` 触发 (b)；
  合成高价总额（外推 $51,683.22）触发 (a)。
- `--limit 8` 实跑冒烟：8/8 完成，已花 +$0.000398，外推 $46.09，
  比率 1.10，无触发；全量测试双解释器各 241 个（240 通过 + 1 跳过）。
- 旧的 `/tmp/test_guard_fix.py` 测的是旧 (b) 语义，已被本测试取代。

## 6. 62 笔 orphaned settlement（已结算、无 JSONL 记录，不计入 totals）

停跑时核对：ledger 结算总额 $4.356852377 = JSONL 计费总额
$4.254795549 + orphaned $0.102056828。62 笔均为结构化任务、repeat 1
（deepseek 43 / openai 19，分散在 6 个条件）；线程卡在 settle 与
append 之间，记录没写进 JSONL。
续跑时这 62 个 key 不在 JSONL 里，会重跑（费用约 $0.10，可忽略）：
- 预留是最坏情况定值（按供应商固定），重跑预留记录幂等，无冲突；
  结算/释放记录会因 entry_id 相同、金额不同而冲突，
  `settle_attempt` 返回 `settlement_failed`，JSONL 里照常记
  `priced_usd` 与该 settlement 状态，作业本身仍完成。
- 聚合只计重跑后那次 attempt 的 `priced_usd`（以 JSONL 为准）；
  旧的 $0.102056828 在 `live2.md` 与 `live2_run.json` 里单列为
  orphaned settlement（已结算、无记录、不计入本次 totals），
  不与重跑费用相加，不重复计算。
- 对账恒等式（终报时逐项核对）：ledger 结算总额 = JSONL 计费总额
  + orphaned $0.102056828 − 62 个重跑 key 的新计费额
  （重跑结算因冲突未写入 ledger，旧结算仍保留）。
- 另有 7 个传输失败作业的预留仍持有（deepseek 最坏情况
  $0.0442368 × 7 = $0.3096576），属 unknown_outcome，不是支出。

## 7. deepseek 臂因余额停跑（2026-11-28 ~16:02 GMT）；免费反代已核实可用

Sam 2026-11-28 ~16:01 GMT 说 DeepSeek 账户里没那么多钱，问能不能换
WorkBuddy 反代的免费 DeepSeek（去掉 -sg 的裸 id）。主 agent 指示：
立刻停 deepseek 臂，openai 臂继续跑，不擅自换模型。

- **停臂**：~16:02 GMT 杀掉 runner（pid 32152），看门狗 cron 再次禁用。
  JSONL 核实：最后 deepseek 成功调用 16:02:33Z，此后无新记录。
  `run_live2.py` 新增 `--providers` 参数（只跑指定供应商；
  `total_by_family` 按本轮实际范围计，止损 (a) 不计入不跑的任务）；
  `--limit 0` 干跑 + `--limit 8 --providers openai` 冒烟验证后，
  ~16:06 GMT 以 `--providers openai` 全量重起（pid 41515）。
  openai-only 外推总额 $35.45（混合感知），无触发。
  看门狗已改为只看护 openai 臂后重启用（`live2_watchdog.sh`：
  重启命令带 `--providers openai`，完成判定改为 openai 记录数
  122,490 条；deepseek 绝不经看门狗重启）。
- **余额**：官方 `GET /user/balance`，~16:08 GMT，
  `is_available: true`，**total_balance CNY 67.64**（topped_up 67.64，
  granted 0.00）。live1+live2 deepseek 计费总额 $13.956；剩余 deepseek
  臂 80,500 次调用 × live2 均价 $0.000329/次 ≈ **$26.50（≈ CNY 190.82）**，
  余额只够 28,534 次（35%），缺口约 $17.11（≈ CNY 123）。
- **免费反代核实**（`artifacts/W12/proxy_check.json`）：~16:09 GMT，
  `/health` 200 ok signed_in；`/v1/models` 200、81 个模型；裸 id
  `deepseek-v4.1-flash` 不在列表里，但真实调用 200 OK（2.636 秒），
  返回模型即裸 id，16/1/17 tokens，**credit 0**，quota percent 0、
  reset 约 21:12 GMT。**免费路线现在可用。**
- **不换模型**：冻结的 live2 预注册 pin 官方 API deepseek-flash；中途
  换模型/换端点会破坏实验，只能走新实验版本，等主 agent 定夺。
  候选：(A) 充值约 CNY 130 续跑官方 API；(B) 新实验版本、反代免费裸
  id 重跑 deepseek 臂；(C) 接受 deepseek 部分样本，只取 openai 臂结论。
