# RelayPatch R2 补审包总清单

R1 终审 FAIL（2026-11-28 ~21:08 GMT，GPT-6.2 Extra High，对话 https://chatgpt.com/c/6b0b42b4-9818-83ed-8aee-06b66836716c）后补审。
R2 在**同一对话**发出，不得新开对话。全部工作离线、零模型调用；所有数字以磁盘为准。

## Drive 独立归档目录

- 目录：`RelayPatch-R1-R2-evidence`，位于 Drive `agent project auto` 文件夹下
- 链接：https://drive.google.com/drive/folders/1O3wiWVKj9RhyGD19lyElv6quroHVuL0j
- 核实：2026-11-28 21:43 GMT 用 google_drive 连接器核查——此前 Drive 上**无任何** RelayPatch 文件（name contains 'RelayPatch' 搜索 0 命中）；卡住的 d8ffdcae 浏览器任务实际未传任何文件。归档目录创建后已用连接器搜索确认可搜到（name contains 'RelayPatch-R1-R2-evidence' 命中 1 项，即本目录）。
- 目录内共 **40 个文件**（含本索引），全部通过连接器上传，无审批卡阻拦；逐项核对无缺失。
- 不上传 Drive 的大文件（以 hash 引用）：`live3_runs.jsonl`（636,399,015 B，sha256 `3da20852700f7842b8d6583789b702727c4b8f4896edd32b7603569f04da0f08`）、`live2_runs.jsonl`（218,968,874 B，sha256 `924d6fa91a00d36502ed09b3168a1cc3a3544434440f8838a0a3163a853dbf0d`）、`live3_costs.sqlite3`（206,761,984 B，sha256 `a0708d046a98649dc27a3c03e71f5ae7e86fb06feff6fd72cefd544fe8c4c993`）、`live2_costs.sqlite3`（121,614,336 B，sha256 `c39512d4e7819d2808a4768b205070e625d89345d0ed1c43047df85135061a85`）。详见证据 (d)。

## P2 修正（先修的两项）

| 文件 | 磁盘路径 | Drive 链接 |
|---|---|---|
| P2 修正说明 | `artifacts/R2/p2_corrections.md` | https://docs.google.com/document/d/1hE6uZghKQW7-NJ75SJCwMC4z2KkCMOl-/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true |
| P2 重算原始输出 | `artifacts/R2/p2_recheck.json` | https://drive.google.com/file/d/1sqIp-HEY4CEiFq1PfxOkhv2I2Os0XZ1S/view?usp=drivesdk |
| P2 重算脚本 | `artifacts/R2/recompute_p2.py` | （脚本在磁盘，未单传；内容见 p2_corrections.md 方法节） |

- **P2-1**：live2 缺失记录数 **154,114**（244,980 − 90,866），原 194,661 是 50,319 条旧快照，多报 40,547；“16,825 个任务-条件无评分运行”也是旧快照数，正确数为 **0 / 40,830**（仅 task×condition×provider 层缺 12 个 deepseek cell，均未尝试）。live2 的 INCONCLUSIVE 结论不变。
- **P2-2**：live3 分类交叉表——completed|通过 165,571、completed|未通过 78,984、failed|未通过 425（harness 263、transport 147、parse 15），无未评分记录，总计 244,980。

## 9 项证据

### (a) 冻结文档 02/03/04/07 原文

| 文件 | 磁盘路径 | Drive 链接 |
|---|---|---|
| 证据 (a) | `artifacts/R2/evidence_a_frozen_docs.md` | https://docs.google.com/document/d/1ASyp7cd-K0pUqmlv_7L1RjgMXycZxMgw/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true |
| 02 执行计划 | `02_EXECUTION_PLAN.md` | https://docs.google.com/document/d/1VhNr-rQ1gYDzMlUNKJoqW3GHLEMBKYNh/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true |
| 03 技术规格 | `03_TECHNICAL_SPEC.md` | https://docs.google.com/document/d/1oYCZyqOquVyDcaSrCZQusfRIhovfeiag/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true |
| 04 评测协议 | `04_EVALUATION_PROTOCOL.md` | https://docs.google.com/document/d/10JsxUm2CDvVD3Dr77hwWlkm2aL1ZQzwQ/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true |
| 07 原生研究计划 | `07_NATIVE_RESEARCH_PLAN.md` | https://docs.google.com/document/d/1mY7_4SrrQfTARMd3wlhJl-K5qjxswGIA/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true |

内容：04 §6/§7/§8/§9/§13 逐字引用；预注册排除规则与裁决规则逐字引用；两种读法（任务单位规则 vs live2 脚本字面 `not harness_errors`）原文对照；诚实说明——04 §6 未逐字写出 harness-error 排除规则，任务单位读法是对 §6/§8 加预注册规则的解释。

### (b) 完整源码、测试、工作包定义、wheel 及发行 manifest

| 文件 | 磁盘路径 | Drive 链接 |
|---|---|---|
| 证据 (b) | `artifacts/R2/evidence_b_manifest.md` | https://docs.google.com/document/d/1iE_pkfM4kl2udOcthS8HRUlLm2Q1wtXo/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true |
| 源码 zip（493 文件，8.9 MB，secrets 已扫干净） | `~/workspace/relaypatch-r1-review/relaypatch-r1-source.zip` | https://drive.google.com/file/d/1I7xhzz-O9L3Mqyq9FN6kpiYXGexj8Al2/view?usp=drivesdk |
| MANIFEST 冻结快照 | `MANIFEST.sha256` | https://drive.google.com/file/d/1ul-1zXAMjPhoLUviIHtfq0JbYozFPxHh/view?usp=drivesdk |
| 工作包定义 | `tasks/work_packages.json` | https://drive.google.com/file/d/1UAySJ10xFX3-gz4Bf3z532VWd3uO1enJ/view?usp=drivesdk |

内容：in-scope 497 文件 / 277,397,410 B；W14 RC wheel 103,662 B，sha256 `a0c54013acdacfb751514810aa3f9ce5f278269e0ec502b60362f0366b46a825`；**MANIFEST mismatch 是 11 个文件（不是原先记录的 10 个；新增 `relaypatch/validation/package-check.json`，W14 更新）**，仍属 W01 起的预期演进，MANIFEST 不得改写；测试 247 个（246 过 + 1 跳过）双解释器通过。

### (c) live2/live3 预注册、任务清单、随机种子、冻结时间线

| 文件 | 磁盘路径 | Drive 链接 |
|---|---|---|
| 证据 (c) | `artifacts/R2/evidence_c_prereg_timeline.md` | https://docs.google.com/document/d/15NeRppF66ieGrrwiT-EY72obK5-dQZ-c/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true |
| live2 预注册 | `artifacts/W12/live2_preregistration.json` | https://drive.google.com/file/d/1aERjbBfuaUq5yAJYKiA39NSCjcDCcjPR/view?usp=drivesdk |
| live3 预注册 | `artifacts/W12/live3_preregistration.json` | https://drive.google.com/file/d/1TzAVP_9R6a29Md81pVj5IGGTOEvJzach/view?usp=drivesdk |
| 任务清单（6,805 条） | `artifacts/W12/live2_tasks.json` | https://drive.google.com/file/d/1nQwSrvx7M_bu8hzEPMgpVH-dqtyMOWtI/view?usp=drivesdk |

内容：live2 种子 20261128、live3 种子 20261129；NI 2pp、alpha 0.05、power 0.80、formal N 6,805；任务清单 hash 按生成器口径重算与预注册逐字一致（`sha256:221045bf9907f000e6085fa3a038b925a067864ece457eaa71b02dd3262549a8`）；冻结时间线按 mtime 排序；live2_run.json / live2_verdict.json 是 50,319 条过期快照（见 P2-1）。

### (d) live2/live3 原始记录与账本

| 文件 | 磁盘路径 | Drive 链接 |
|---|---|---|
| 证据 (d) | `artifacts/R2/evidence_d_raw_records.md` | https://docs.google.com/document/d/1vW-hLvegljkLYck7PDEL2upcun_2FsW0/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true |
| live3 汇总 | `artifacts/W12/results/live3_run.json` | https://drive.google.com/file/d/1FAw_acBpoVA_4HQoJ1tXr1s6M8z9lTmU/view?usp=drivesdk |
| live3 裁决 | `artifacts/W12/results/live3_verdict.json` | https://drive.google.com/file/d/1yaCjkFTCSud3RqhijnRWV3pWO_vmZ45-/view?usp=drivesdk |
| live2 汇总（过期快照） | `artifacts/W12/results/live2_run.json` | https://drive.google.com/file/d/1e1qrA_MEHVP1mRVSKCXXEVLCNXbyOnIg/view?usp=drivesdk |
| live2 裁决（过期快照） | `artifacts/W12/results/live2_verdict.json` | https://drive.google.com/file/d/1DjnQPZa6DmjN_qodVm2v9BEPtJYrK2_l/view?usp=drivesdk |

内容：JSONL 与 sqlite 的 sha256、字节数、行数、计数方法；JSONL/账本本体过大不上传 Drive，以 hash 引用。live2 账本 settlement 90,857 笔 vs 记录 90,866 条（差 9 条均为 failed 的 deepseek 记录，无结算行，属机制内行为）。

### (e) 263 条排除记录 + 四层覆盖统计 + 敏感性分析

| 文件 | 磁盘路径 | Drive 链接 |
|---|---|---|
| 敏感性分析报告 | `artifacts/R2/sensitivity.md` | https://docs.google.com/document/d/1JyDA4RcwTyA6p1Pyrg5AuDqyHUtH4JV4/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true |
| 敏感性分析原始输出 | `artifacts/R2/sensitivity.json` | https://drive.google.com/file/d/1U9kagqMNwZYOJq0RsiGDO73qsPP72wuc/view?usp=drivesdk |

内容：S0 冻结口径精确复现（与已发表值逐位一致，差 0.000000pp）；S2a harness-error 从分母排除、S2b 计为失败（与 S0 完全相同）、S3 不利填补（B1 全部 69 条失败翻为通过）、S4 按供应商分算、S5 按 holdout/calibration 分算——**全部口径下三组比较均通过 −2pp 界限，裁决的数字基础稳健**；S1 严格口径（harness-error 任一条即 INCONCLUSIVE）为规则判定，非数值问题；已发表 transport-excluded 敏感性（B5 +18.855/下界 +18.085，排除 48 条）亦全过。四层覆盖统计见 P2 修正说明与证据 (d)：task 6,805/6,805、task×condition 40,830/40,830（live3）、task×condition×provider 81,660/81,660（live3；live2 缺 12 个 deepseek cell）、调用 244,980/244,980。263 条排除记录逐条 key 见 live3_run.json `excluded_samples.harness_errors`（已上传）。

### (f) 300 个重跑作业逐 reservation_id 对账

| 文件 | 磁盘路径 | Drive 链接 |
|---|---|---|
| 证据 (f) | `artifacts/R2/evidence_f_reconciliation.md` | https://docs.google.com/document/d/1Dx5NB986zvILZ9DIGsUdjq3HjZklL_Iy/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true |
| 对账脚本 | `artifacts/W12/ledger_join_check.py` | https://drive.google.com/file/d/1oqvxceUvzXgQMT0usk1NtTVl2gSEGdCQ/view?usp=drivesdk |
| 对账脚本（另一实现） | `artifacts/W12/reconciliation_check.py` | https://drive.google.com/file/d/1nbep2Idq5458r1akHW_PWjOp_wEWbn-r/view?usp=drivesdk |
| live3 成本说明 | `artifacts/W12/live3_cost_note.md` | https://docs.google.com/document/d/1cNwBZp8Xbwi8SxA9XCn-mtJVTXlcyN_J/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true |
| live2 成本说明 | `artifacts/W12/live2_cost_note.md` | https://docs.google.com/document/d/1ysVszTevnAgX1a__WWfBsk16LK_Hw22g/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true |

内容：本轮重跑 ledger_join_check.py 复现——249 diff rids（fresh 230 + carried 19）+ 51 orphan rids = 300 重跑作业；reconciled 总成本 $12.1531821 = JSONL $12.1305367 + 首轮成本 $0.0226454；`reconciliation_matches: true`；carried $0.000467 差额的 19 个 rid 末次 attempt 时间全部落在 2026-11-28T14:57:50–57Z（live2 恢复窗口），机制已验证。**如实披露**：verdict 记录载明 `live_cost_measured: false`、`cost_complete: false`（410 次运行费用 unknown，held $0.9551872 框住缺口）——按预注册字面规则成本轴未满足，属第三项待裁决判断（review_package.md 判断调用 (c)）。

### (g) runner、评分器、聚合器、裁决器源码

| 文件 | 磁盘路径 | Drive 链接 |
|---|---|---|
| 证据 (g) | `artifacts/R2/evidence_g_source_map.md` | https://docs.google.com/document/d/1CU2WShMw5OWUNR4r4TFDI3ZszUpnMcYi/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true |
| live3 聚合器 | `artifacts/W12/make_live3_results.py` | https://drive.google.com/file/d/1JenbTxsLkz5HwIGjMk0P2EVaVV5LLNdU/view?usp=drivesdk |
| live2 聚合器 | `artifacts/W12/make_live2_results.py` | https://drive.google.com/file/d/1k8OdlBc8-iSmZ_hODbowNvbJ3nlNsE6h/view?usp=drivesdk |

内容：文件路径与关键行号——RLock 修复、MixAwareGuard、score_structured 分派、bootstrap/Holm（种子 20261129，10,000 resample）、transport 敏感性、ledger 对账段、verdict 判定分支（`coverage_complete` 定义行 803–811；verdict 三分支行 817 INCONCLUSIVE / 842 PASS / 853 FAIL；`strict_reading_verdict` 行 812–815；`live_cost_measured = coverage_complete and cost_complete` 行 879，`cost_complete` 行 870–871——费用完整性不进入 verdict 分支，故 `live_cost_measured: false` 时 verdict 仍为 PASS）；**实测确认 harness-error 行带 task_passed=False 并计入每任务分母作失败**（决定性算术：6 条件分母合计恰为 244,980，若排除应为 244,717；live3.md 的“不计入质量分析”说法不准确，见 sensitivity.md S2a/S2b）；`live_cost_measured=false` 却判 PASS 的代码路径已标出；独立复核 verify_live3_independent.py 31/31 通过。

### (h) W13 报告/HTML/验证器/trace

| 文件 | 磁盘路径 | Drive 链接 |
|---|---|---|
| 证据 (h) | `artifacts/R2/evidence_h_w13.md` | https://docs.google.com/document/d/1jEn8zIgvgfRs6CKnX3KZuIgoUy9s9PtC/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true |
| W13 报告 | `artifacts/W13/report.json` | https://drive.google.com/file/d/1dIxg_uinR05X46Ui3O9HweiGVWo7Xd3W/view?usp=drivesdk |
| W13 验证 | `artifacts/W13/report_validation.json` | https://drive.google.com/file/d/1Jdw9z5DuX_XdFH-j8o4JvTN7MmUmMnre/view?usp=drivesdk |
| W13 HTML | `relaypatch/examples/report.html` | https://drive.google.com/file/d/1bmdVyFuXn4p8dZGHHX_QpJeGce5cO_LG/view?usp=drivesdk |

内容：report_validation.json **15/15 通过**；P07 trace 4 条明细运行离线重放全匹配；报告构建时流式重读 244,980 条原始记录逐项对账。**诚实说明**：report.json 的 failures.note 与 verdict reason 沿用了“harness-error 被排除”与“live cost measured”的说法，与代码实测不符（见证据 (g) 与 sensitivity.md）。

### (i) W14 验收证据、能力矩阵 + secrets 全树重扫

| 文件 | 磁盘路径 | Drive 链接 |
|---|---|---|
| 证据 (i) | `artifacts/R2/evidence_i_w14_secrets.md` | https://docs.google.com/document/d/1ISt3SUU3GrlpZ8-_6bEoIGig54JojFot/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true |
| W14 发行决定 | `artifacts/W14/release_decision.md` | https://docs.google.com/document/d/1vkvmRPpJon7zhD3danjIfQMje54dmdN0/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true |
| 能力矩阵 | `artifacts/W14/capability_matrix.json` | https://drive.google.com/file/d/1DxZViBlZsDnY3sYRg6uIzXoQf3D2hj7t/view?usp=drivesdk |

内容：install_matrix 13 步全过；live probe openai gpt-6-luna + deepseek deepseek-flash 官方 API 各 1 次真实调用，合计 $0.0001198；**核心负例 10/10（不是三处文档写的 9/9，属误计）**；**D-I2：release_candidate.md 把第二轮 deepseek 数字（36 输出 / 23 reasoning / $0.000078）误标为第三次探针，正确值以 live_probe_evidence.json 为准（48 输出 / 35 reasoning / $0.0000924；总额 $0.0001198）**；capability_matrix：openai/deepseek 已探针，anthropic/gemini 未探针，tools/session 未探针，native 全 false；**最终待发行产物 secrets 全树重扫：AKIA / ghp_ / github_pat_ / xoxb- / 私钥头 / sk- 长 token 严格式 0 命中**（"AKIA" 四字母模式名提及 5 处均为报告文字/正则字面量，非密钥）。注：本次上传集 504 文件 / 1,135,298,934 B，与 R1 的“3,304 文件、2.9 MB”口径不同（R1 计数含 venv 树内文件；字节大涨主因是 R1 之后新增的 W12 live JSONL），见证据 (i) §2.1。

## 更新后的送审文件

| 文件 | 磁盘路径 | Drive 链接 |
|---|---|---|
| review_package.md（R2 更新版） | `artifacts/R1/review_package.md` | https://docs.google.com/document/d/1NSXkUo4DWJjwS20kFKCQBkF6CPOk4i2C/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true |
| live3 报告 | `artifacts/W12/live3.md` | https://docs.google.com/document/d/1EtWl5dz1GWXPWL0J53ZsVuPr6rn5-xqQ/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true |
| 本索引 | `artifacts/R2/r2_evidence_index.md` | https://docs.google.com/document/d/1RX5Qhd-IGdqjGBLXq-J0apfaVirEX-P7/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true |

## 三项判断调用（原文保留，见 review_package.md；R2 不替审阅者决定）

- (a) 263 条 harness-error 记录：任务单位规则（PASS）vs live2 脚本字面 `not harness_errors`（INCONCLUSIVE）。
- (b) 300 个重跑作业的 ledger 对账（reconciled $12.1531821）是否成立。
- (c) **新增**：成本轴未满足预注册字面要求（`live_cost_measured: false`，410 次运行费用 unknown）——reconciled-and-bounded 的成本是否足以满足“live cost measured”。

## 未解决的缺口

- 无。9 项证据全部离线完成并已归档；Drive 归档目录已建且可搜索；P2 两项已修正；敏感性分析全部口径均通过。剩余的只是三项判断调用的裁决本身（由 GPT 在 R2 中裁决）。
- 注意：`live2_run.json` / `live2_verdict.json` 仍是 50,319 条过期快照（未重新生成）；引用 live2 汇总数字以 JSONL 实测（90,866 条）为准。
