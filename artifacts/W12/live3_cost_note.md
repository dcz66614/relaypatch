# live3 成本定夺（RP-W12-20261128-live3）

**定夺：Sam，2026-11-28 ~16:14 GMT（"换吧 最好能直接继承"），经主 agent 传达。**
本文件是 live3 运行的授权依据之一；运行脚本在花任何钱之前核对本文件
存在。已冻结的 `artifacts/W12/live3_preregistration.json` 不动——它里面的
`cost_guard`（期望总额 $12.13、`guard_passed: true`、`live_run_blocked: false`）
是冻结时的记录，如实保留，不改写。

## 1. live3 花什么钱：openai 约 $12.13，deepseek $0

live3 = live2 的 openai 臂继承 + deepseek 臂反代重跑：

- **openai 臂**：48,876 条记录从 live2 继承（已花 $4.5853060，不再花），
  剩余 73,614 次调用在 live3 runner 下跑完。按 live2 openai 实测均价
  （协议 $0.0000659588/次、结构化 $0.0001431416/次）× 剩余任务
  （38,766 协议 + 34,848 结构化），剩余约 $7.55，**openai 全臂约 $12.13**。
- **deepseek 臂**：122,490 次全部在 WorkBuddy 反代上用裸 id
  `deepseek-v4.1-flash` 重跑。反代每调用 credit 0（2026-11-28 16:09 与
  16:22 GMT 两次真实调用核实：200 OK、16/1/17 tokens、credit 0），
  **deepseek 全臂 $0**。官方 DeepSeek API 在 live3 里一次也不调，
  官方 key 一次也不读。
- **live3 预期总额约 $12.13**（openai）+ $0（deepseek），在主 agent
  给出的 $12–18 区间内。费用三栏不变（raw usage、list-price 估算、
  发票 unknown），W06 ledger 记账（新库 `live3_costs.sqlite3`），
  每次请求前按 §12 预留最坏成本（deepseek 臂预留 $0），完成后以
  actual usage 结算。deepseek 臂的 $0 是反代实测的 credit 0，不是
  unknown 填零（见 §2 末）。

## 2. 止损：按 (family, provider) 分格的混合感知

live2 的混合感知止损（live2_cost_note.md §5）只按任务簇分（协议/结构化），
在 live3 里不够：两臂单价差了两个数量级——deepseek $0，openai 协议
约 $0.000066、结构化约 $0.000143。簇均价会把两臂混在一起，两种窗口
都会误触：

- 全 deepseek 窗口合理均价是 $0，簇期望均价却 >$0（被 openai 抬高）——
  不会误触 (b)，但外推总额会把剩余 deepseek 任务按 openai 价算，高估；
- 纯 openai 结构化窗口合理均价约 $0.000143，簇期望均价却被 deepseek
  的 $0 拉低到约 $0.0000716——比率约 2.0，**会误触 (b)**。

修正（`run_live3.py`，`MixAwareGuard`，已冻结的预注册不动）：
- (b) 改为按格期望：滚动 1,000 次均价与该窗口实际 (family, provider)
  构成的期望均价比（每格占比 × 该格 live3 实测均价），超过期望 2 倍
  才触发。格均价用截至当时的 live3 实测数据滚动更新，播种自
  `live3_runs.jsonl`（起初只有继承的 openai 记录）。
- (a) 改为按格外推总额：已花 + 剩余任务按格均价外推，超 $100 才触发。
- deepseek 格的先验是 $0——这是设计已知的免费路线（反代 credit 0，
  两次真实调用核实；runner 把每次反代调用定价为 "0"），不是 unknown
  填零。openai 格无样本时回退到总体均价，绝不回退到零。
- 期望均价为 $0 的窗口（全 deepseek）比率无定义，不触发 (b)；
  止损 (a) 是后备防线；反代调用定价硬编码为 "0"，不存在定价 >$0 的
  deepseek 调用。

核对（离线，无花费；`artifacts/W12/test_guard_mixaware_live3.py`，8 项全过）：
- 播种与 JSONL 独立重扫一致：48,876 keys、已花 $4.5853060、协议/openai
  均价 $0.0000659588、结构化/openai 均价 $0.0001431416、窗口 1,000 协议/openai。
- 真实尾部窗口重放：均价 $0.0000663275、期望 $0.0000659588、比率 1.0056 < 2，
  不触发；外推总额 $12.13。
- 关键回归：deepseek 格积累大量 $0 调用后，纯 openai 结构化窗口
  （1,000 次，均价 $0.0001431416）比率恰好 1.00，不触发——簇均价
  守卫会在同一窗口上看到比率约 2.0 而误触。
- 全 deepseek 窗口：比率无定义，不触发 (b)。
- 合成高价窗口（比率 2.54）经真实 `Runner._check_guards` 触发 (b)；
  合成高价总额（外推 $25,841.61）触发 (a)。
- 继承核对（`artifacts/W12/verify_live3_carried.py`，离线）：48,876 条
  继承记录的 offline 字段在 live3 种子（20261129）下与 live2 种子
  （20261128）逐项相同，0 不匹配；每个继承 key 都是合法 live3 任务 key；
  任务列表 244,980 个 key 唯一。

## 3. 反代核实与风险（冻结前再核实一次）

2026-11-28 16:22:06Z（`artifacts/W12/proxy_check.json`，冻结前最后一次核实）：
- `/health` 200 ok（0.409 秒），signed_in true；
- `/v1/models` 200、81 个模型；裸 id `deepseek-v4.1-flash` **不在列表里**，
  `opencode/deepseek-v4.1-flash-free` 在；
- 裸 id 真实调用 200 OK（1.513 秒），返回模型即裸 id，16/1/17 tokens，
  **credit 0**，quota percent 0，reset 2026-11-28 21:10:04Z。
  裸 id 不在列表里但调得通，已是第五次证实（2026-11-07、2026-11-25、
  2026-11-28 01:26、16:09、16:22）——列表缺失 ≠ 后端拒绝。

三项风险（已写进预注册）：
1. 反代在 Sam 电脑上：电脑关机 = 路线消失。runner 只等、不失败；
   看门狗只做存活检查，不因反代不通而报错或改路线。
2. 裸 id 不在模型列表里（列表会轮换）：跑的过程中裸 id 失效，停
   deepseek 臂并报回，**不擅自换 id**（换 id 就是再改冻结设计）。
3. 免费窗口约 2026-11-30 结束（Qoder 11 月 23–30 日免费周）：若跑
   到那时路线不再免费，停 deepseek 臂并报回。

## 4. 继承记账：live2 的账留在 live2，新账用新库

- 继承的 48,876 条 openai 记录已在 `live3_runs.jsonl` 里（各带
  `provenance.carried_from == "live2"`），聚合时按 live3 数据集
  计，不重复花钱、不重复计费。live3 runner 从该文件断点续跑，
  已完成的 key 一个不重跑。
- live2 的 41,990 条 deepseek 记录不进 live3，留在 live2 的部分
  样本里（live2 全体 90,866 条记录，INCONCLUSIVE）。
- live2 的 62 笔 orphaned settlement（$0.102056828，见 live2_cost_note.md
  §6）留在 live2 的 ledger 里，不进 live3。live3 用新库
  `live3_costs.sqlite3`，与 live2 的账彻底分开，不重复计算。
- live2 的 7 个传输失败预留（$0.3096576，unknown_outcome）同样留在
  live2，不进 live3。
- 对账恒等式（终报时逐项核对）：live3 ledger 结算总额 = live3 JSONL
  计费总额（继承的 $4.5853060 + live3 新跑的 openai 计费 + deepseek
  的 $0）。live2 的 orphaned 结算不出现在等式任何一边。

## 5. 局限披露：openai holdout 数据在 live3 冻结前已被观测过

openai 臂的 holdout 数据采自 live2，其部分结果在 live3 冻结前已被
观测过。但换 deepseek 路线的决定与 openai 结果无关——是因为 Sam 的
DeepSeek 账户余额不够（CNY 67.64，剩余 deepseek 臂需约 $26.50），
未据此调过任何设计：阈值、提示词、任务集、条件、重复次数全部不变，
种子只换了值（20261129）且只影响任务顺序。如实披露，不藏。
此局限记进预注册（`limitations_disclosed`）与 live3 报告。

## 6. 不变项

- 任务集与 live2 相同（同一 task-list hash
  `sha256:221045bf9907f000e6085fa3a038b925a067864ece457eaa71b02dd3262549a8`）；
  条件/重复/阈值不变（非劣 2pp、alpha 0.05、功效 0.80、正式 N 6,805）；
  prompt v2（`live3_preregistration.json` 的 system_prompt_sha256）；
  新种子 20261129。
- 密钥只读进内存，绝不打印/记日志/进证据；写证据前 fail-closed `sk-` 检查。
  deepseek 臂读的是 WorkBuddy 反代 key（`workbuddy__key.txt`，64 字符），
  不是官方 DeepSeek key；官方 DeepSeek key 在 live3 里一次也不读。
- verdict 按预注册规则：live 质量与费用都在正式样本上测到且非劣界限通过
  才算通过，否则 INCONCLUSIVE，绝不放宽。

## 7. 冒烟记录：httpx2 修复与 8 条伪记录的清除（2026-11-28 ~16:3x GMT）

冒烟分两臂各 8 次真实调用，openai 8/8 通过（+$0.0005155）；deepseek
冒烟第一次 8/8 失败，原因是 runner 里 `import httpx`——本机 probe venv
的 openai SDK（3.57.0）用的是改名后的 `httpx2` 包（httpx 2.16.2），
标准 `httpx` 名根本没装。已修：runner 改用 `httpx2`（备选标准 `httpx`，
见 `run_live3.py` 的 `_relay_http_client`），共享 adapter 只加了可选
`http_client` 参数（向后兼容；全量测试双解释器各 241 个，240 通过 + 1 跳过，
与改前一致）。第二次 deepseek 冒烟 8/8 通过：返回模型均为
`deepseek-v4.1-flash`，定价均为 "0"，`price_table` 均为
`deepseek_proxy_free`，结算均为 settled "0"，计分端到端通。

第一次冒烟的 8 条记录是伪记录：失败原因是 runner 自身的 import 错误，
请求一次也没发出去（attempts 为空、$0 花费、$0 预留），却以
`harness_error` 状态写进了 `live3_runs.jsonl`，会被断点续跑当成已完成
而跳过。已清除这 8 条（key：`deepseek|P01_repeat_ack|` × B1/B5/naive/
B2/B0/B3 repeat 1 + B1/B5 repeat 2），其余 48,884 条原样不动（逐条核对：
key 唯一、全 openai、48,876 条带 provenance）。清除后第二次冒烟重跑
了这 8 个 key，8/8 通过。清除的是冒烟自造的伪记录，不是真实调用记录；
预注册冻结的继承数（48,876）不受影响。

## 8. runner FD 泄漏致死与修复（2026-11-28 ~17:21 GMT 死亡，~17:4x GMT 修复）

**事件**：首个 live3 进程（pid 3774，~16:40 GMT 启动）在 ~17:21 GMT 死亡，
看门狗自动拉起新进程（pid 15509），从 108,707 条断点恢复。死亡时 stderr
无 traceback（且看门狗重起时把旧 stderr 截断覆盖，死亡现场日志已丢——
看门狗已改：重起前先把旧 stdout/stderr 拷成时间戳备份，见
`live3_watchdog.sh` §5）。dmesg 无 OOM-killer / "out of memory" /
"killed process" 记录（`/var/log/kern.log`、`/var/log/messages` 不存在），
**内存紧张被杀的假说无证据，不成立**。

**根因（已证实，不是假说）**：`Runner._ledger()` 给每个工作线程建一个
thread-local 账本 `Store`（每个持一个 SQLite 连接，WAL 模式下 2 个 FD：
DB 文件 + WAL 文件），并把所有 Store 追加进 `self.stores`，永不释放。
`run_live3.py` 的主循环原来每个 chunk 新建一个 `ThreadPoolExecutor`，
即每 2,000 任务产生 64 个全新线程、64 个全新 Store。FD 计数实测：
新进程（pid 15509）跑 ~2 个 chunk 后已开 416 个 FD，其中 128 个是
`live3_costs.sqlite3`、128 个是 `live3_costs.sqlite3-wal`（128 个未关闭
的连接），上限 4096。按 ~128 FD/chunk 的增速，首个进程在 ~30 个 chunk
（~108,707 任务）后撞上限——与死亡点吻合。

死亡前一瞬的故障簇（JSONL 实数，全部 repeat 2）与 FD 耗尽一一对应：
- 258 条 `harness_error`：`OSError: [Errno 24] Too many open files`
  （185 条）及同错带路径版（73 条）；
- 5 条 `OperationalError: unable to open database file`（openai，
  P2295–P2305 附近成簇——即父 agent 查到的 5 条）；
- 106 条 `transport_error`（code "unknown"，message "Connection error."）：
  打不开新 socket 的同一症状。
  合计失败 374 条（另 5 条 deepseek `structured_parse_error`，模型输出
  非 JSON，与本次无关，repeat 1）。失败均按协议记入 JSONL，不是静默丢弃；
  断点续跑时这些 key 被跳过（永久失败，计入最终 verdict 的分母）。

**为什么主线程关不掉**：`Store.close()` 就是 `sqlite3.Connection.close()`，
而 sqlite3 连接只能由创建它的线程关闭（`check_same_thread`）；主线程
调 `close_stores()` 时每个 close() 都抛 `ProgrammingError`（实测复现），
被 `except Exception: pass` 吞掉，FD 一个没放。离线复现确认：
单线程 close 立即放 FD；跨线程 close 抛错、FD 留存、要等 GC 才放。

**修复（只改 `artifacts/W12/run_live3.py`，实验设计/预注册/模型/提示词
一字未动）**：
1. 整个 run 只用**一个** `ThreadPoolExecutor`（原来每 chunk 新建一个）——
   64 个线程全程复用；
2. `chunk_epoch` 机制：主线程每 chunk 边界 +1；每个工作线程在其下个
   chunk 的第一份任务里调 `_ledger()` 时发现 epoch 变了，就**从自己线程**
   关掉上个 chunk 的 Store 再新建——这才是真正放 FD 的地方；
3. 每 chunk 边界 `close_stores()` 只清 `self.stores` 列表（释内存引用），
   注释已改写，不再谎称它能关连接。
离线验证（无花费）：8 线程 × 6 chunk，FD 在热身后恒定 21（上限为线程
数 × 2 + 常数），不累积。64 线程下稳态约 135 个 FD，远低于 4096。

**处理**：修复后停掉 pid 15509（SIGTERM，干净停；未落盘的在途任务由
断点续跑重跑，不重复计费），经看门狗重起（新进程用修复版代码），
核实 FD 有界、进度从断点续上。死亡烧掉的 ~374 条失败记录留在
`live3_runs.jsonl` 里，按协议计入 verdict（不删、不重跑、不藏）。

---

## 终局：实测花费与对账（2026-11-28 19:09Z 跑完，聚合 2026-11-28 19:2xZ）

> **R4 订正（2026-11-29）**：本节有 4 处旧措辞残留，已按 R4 费用口径统一修正（见下文删除线与正文）：$0.0226454 的构成、“300 个重跑作业”的分类、51 个孤儿的机制、Verdict。口径统一为“可恢复下界 $12.1531821 + 明确的不可恢复缺口（上下界与假设）”。详见 `artifacts/R3/attempt_reconciliation.md` 文件头 R4 订正与 `artifacts/R4/cost_interval.md`。

**实际总花费（对账后）：$12.1531821**——全部是 OpenAI（gpt-6-luna 直连），DeepSeek 反代 $0。
- JSONL priced 合计：$12.1305367（244,570 次计价调用）
- 另 +$0.0226454：~~两次崩溃重启（FD 泄漏 ~17:21、断网 ~18:23）后重跑作业的**首轮**调用费用~~（R4 订正）重跑首轮 $0.0196632（249 个真重跑）+ 孤儿单次 $0.0029822（51 个单次调用），合计 $0.0226454，不得全部写成“重跑首轮费用”。ledger 记首轮、JSONL 记末轮，两边各少记一轮；逐条对账后实际总额 $12.1531821。
- 预估 $12.13（冻结值）与实际 $12.15 一致，误差 0.2%；止损（a）$100、（b）混合感知均未触发。
- 发票栏：unknown（不是 0）。DeepSeek 官方 API 本轮零调用，Sam 账户余额未再动（16:08 查 ¥67.64）。

**对账细节（逐条，见 live3_run.json 的 reconciliation；核对脚本 ledger_join_check.py、reconciliation_check.py）：**
- ledger（live3）结算 $7.5485169 + 继承 priced $4.5853060 = $12.1338229，对 JSONL $12.1305367 表面差 $0.0032862——不是丢钱，是 ~~300 个重跑作业~~（R4 订正）300 个作业（249 个真重跑 + 51 个单次调用孤儿）的记账口径差：
  - 230 个新鲜 + 19 个继承：同一 reservation_id 在 ledger 与 JSONL 里的值不同（首轮 vs 末轮调用费不同，模型调用 token 数本来就不确定）；
  - 51 个~~新鲜孤儿：首轮调用已结算、末轮重跑传输失败~~（R4 订正）孤儿是 0 尝试 EMFILE stub 单次调用（无第二次物理调用），不是“末轮重跑传输失败”；其 $0.0029822 是单次调用的结算，JSONL 里无计价、ledger 里有结算。
  - 差额作业按时间聚类：新鲜 214 条在 17 时（最早 17:22:35，FD 死亡 17:21 之后）、16 条在 18 时（18:23 断网重启）；继承 19 条全在 14:57:50–57 七秒内（live2 恢复时刻）。与四舍五入无关（单条最大差 $0.0002040）。
  - 机制（代码已核对）：`CostLedger.record` 是 INSERT OR IGNORE，重结算不同金额报 idempotency conflict，runner 记 settlement_failed、ledger 保留首轮；resume 只跳过 JSONL 已有 key，未记录的作业重跑。
- 对账后两边视图完全一致：$12.1531821。410 次运行费用 unknown（263 条 harness-error 未发起调用、147 条传输失败无 usage），对应预留持有 $0.9551872（53 个非零预留），不是支出；CPAO 按对账后总额算是 $0.0000734，标 PARTIAL。
- B5 费用 $3.17（最高，字节最多）vs B1 $1.53，费用比 2.07、CPAO 比 1.55：质量高但费用也高，**没有省钱结论**（诊断结果，04 §9）。

**Verdict：~~PASS~~ INCONCLUSIVE**（R4 订正：原写 PASS 是旧版本；修后裁决器要求 cost_complete 为 PASS 必要条件，410 次运行费用 unknown 故 verdict 为 INCONCLUSIVE；比较数字不变。live3.md、results/live3_run.json、live3_verdict.json；独立复核 verify_live3_independent.py 31/31 通过）。
- B5 vs B1 +18.82pp（单侧下界 +18.07pp）、B2 vs B1 −0.02pp（下界 −0.20pp）、B3 vs B1 +11.35pp（下界 +10.77pp），三项全部通过 −2pp 非劣界限（Holm 校正）。
- 正式 N 保守重算 5,831 < 6,805，样本量足够。
- 两处判断已披露（复核者可推翻）：① 263 条 harness-error 按任务单位规则不破坏完整性（0 个任务-条件无评分运行）；按 live2 脚本字面代码应为 INCONCLUSIVE（见 strict_reading_verdict）。② 对账按重跑机制处理，未用 naive 相等。
