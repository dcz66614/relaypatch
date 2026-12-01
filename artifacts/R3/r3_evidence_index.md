# RelayPatch R3 — 证据总清单（r3_evidence_index.md）

- 工作员：第 7 号（同步报告与发行状态 + Drive 上传 + 总清单 + R3 发送稿）。
- 日期：2026-11-28（UTC）。全部工作离线、零模型调用；未重跑 244,980 次调用；所有数字以磁盘为准，从原始文件重算。
- 背景：R1 终审 FAIL，R2 终审 FAIL；R3 的 1–6 号工作已完成，本清单同步它们的结论进全部报告与发行状态。
- Drive 归档目录（沿用 R2 的目录）：**RelayPatch-R1-R2-evidence** — https://drive.google.com/drive/folders/1O3wiWVKj9RhyGD19lyElv6quroHVuL0j
- 本文件磁盘路径：`artifacts/R3/r3_evidence_index.md`；Drive 链接：https://docs.google.com/document/d/1Kdiz1RjQO2t_DV9OcFL67H-JwqSGpye7/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true
- R3 发送稿：`artifacts/R3/r3_send_draft.md`；Drive 链接：https://docs.google.com/document/d/1XOqeFxMptBMLy8S-qS2RXP7x7BJhZt92/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true

## 逐项（7 项）

### 1. live3.md 同步 — 完成

`artifacts/W12/live3.md`（磁盘 sha256 见下表；Drive 已原位更新，ID 不变）：

- 首行 verdict 由 PASS 改为 **INCONCLUSIVE**，理由与修后裁决器 `live3_run.json` / `live3_verdict.json` 的 reason 逐字一致（成本轴不完整：410 次运行费用 unknown，held $0.9551872 框住缺口，CPAO partial，invoice unknown；成本完整性为 PASS 的必要条件）。
- 加入模板分割正式结论句（原文照抄）：“若无法仅靠既有数据满足冻结协议，正式实验维持 INCONCLUSIVE、既有数据降为探索性证据”。
- 加入分层限定说明原文（R3-05 全文照抄）与范围授权状态、修正后的对账结论原文（R3 worker 3 §6 全文照抄）。
- S0 正确描述为“harness-error 计作失败”，符合排除口径的是 S2a（R2 sensitivity.md 已写清）；旧措辞“harness-error 的运行不计入质量分析”已订正。
- `live2_run.json` / `live2_verdict.json` 的 50,319 条清楚标为**旧快照**（live2 首次止损时）；live2 最终 90,866 条、缺失 154,114 条。
- 既有 holdout 全文统一标记为“已观察（observed），非盲测 holdout”。
- 对账结论改用 3 号修正后的原文：249 真重跑 + 51 单次调用孤儿（“300 个重跑作业”作废）；$12.1531821 为在可恢复范围内的对账总额（下界）；缺口下界 $0、上界 $0.4398532、最佳估计约 $0.0013；真实总额 [$12.1531821, $12.5930353]，最佳估计约 $12.1545。

### 2. W13 报告 — 完成

- `artifacts/W13/report.json` 的 verdict 改为 **INCONCLUSIVE**；由 `relaypatch/relaypatch/report.py`（经 `artifacts/W13/build_report.py`）重新生成 `relaypatch/examples/report.html`。
- 验证：`artifacts/W13/validate_report.py` **15/15 通过**（headline 与冻结聚合一致、verdict 一致、3 项比较在 0.01pp 内、HTML 无 `<script>`、无外部资源、无 secrets、unknown 不填零、trace 离线重放通过、prompt hash 一致）；`relaypatch/tests/test_report.py` 6/6 通过。
- `report.json` 的 limitations 加入分层限定说明（与 live3.md 同文）；trace 的 split 标为 `holdout (observed, not a blind holdout)`；failures note 的 harness-error 措辞已按 S0/S2a 订正；判断调用状态更新为 R3 状态（(a) ACCEPTED 已关闭；(b) 缺口上下界待 GPT 裁决；(c) 已修、verdict INCONCLUSIVE）。
- 附带改动（为使重生成持久化）：`relaypatch/relaypatch/report.py` 的 limitations 与 failures note 已同步更新；`artifacts/W13/report_validation.json` 已随验证刷新。

### 3. README 与能力矩阵 — 完成

- `relaypatch/README.md`：新增 R3 状态注（live3 正式 verdict 为 INCONCLUSIVE、发行候选待 R3；离线 demo 的 OFFLINE_VERIFIED 状态不变）。README 原文无 live PASS 主张；唯一一处 “passed” 指离线安装命令实测结果，属实、已按离线范围限定。
- `artifacts/W14/capability_matrix.json`（+ 生成脚本 `artifacts/W14/make_capability_matrix.py`）：离线机制的 “PASS” 表述改为已探针事实（demo/demo-full/verify 只写运行结果与 0 模型调用）；负例由误数的 9/9 更正为磁盘实测的 **10/10**（`release_candidate/negative_cases.json`：10 个 case 全部 passed）；测试数更新为实测的 **260 个（259 过 + 1 跳过）**（全量套件实测 `Ran 260 tests / OK (skipped=1)`；1 号证据写的 254 个是 2 号隔离修复加 6 个测试之前的数字）。
- 未上传 Drive（本次上传清单按任务指定，见下文“未上传说明”）。

### 4. 发行决定 — 完成

- `artifacts/W14/release_decision.md` 新增 R3 一节：发行候选未通过终审，状态改为“待 R3”；旧 wheel（103,662 B，sha256 `a0c54013acdacfb751514810aa3f9ce5f278269e0ec502b60362f0366b46a825`）仍含错误 PASS 的 report.html（已拆包核实：wheel 内 `relaypatch-0.0.1.data/data/share/relaypatch/examples/report.html` 含 `Verdict: <strong>PASS`），明确标注**不可作为发行候选**；**未重建 wheel**（重建须重新跑 install_matrix 全套验收，hash 会变；只标注，不重建）。
- 未上传 Drive（本次上传清单按任务指定，见下文“未上传说明”）。

### 5. review_package.md — 完成

- `artifacts/R1/review_package.md` 新增 R3 一节，R1/R2 历史记录未删除、未改写；顶栏状态更新为“R1 FAIL，R2 FAIL，R3 补审待发”。
- 内容：三项判断调用的新状态（(a) ACCEPTED 已关闭；(b) 附尝试级证据与缺口上下界，仍请 GPT 裁决同价重跑缺口是否可接受；(c) 裁决器已修、verdict 已改 INCONCLUSIVE）；模板分割正式结论句；分层限定说明原文；范围授权状态（无正式批准，路径 (a)/(b) 待定）；R3 同步的其他改动；R3 终审问题 4 条（新增）。

### 6. Drive 上传 — 完成

- 归档目录：`RelayPatch-R1-R2-evidence`（文件夹 ID `1O3wiWVKj9RhyGD19lyElv6quroHVuL0j`；上传前已用连接器列出确认，内有 R2 的 40 个文件）。
- 新上传：`artifacts/R3/` 下 28 个文件（全部 R3 证据，含 4 个 `.pre-r3.bak` 备份；磁盘大小与 Drive 大小逐个核对一致）。
- 原位更新（ID 与链接不变）：`review_package.md`、`live3.md`、`report.json`、`report.html`（Drive 大小已核对：34,569 / 15,840 / 30,271 / 23,372 B，与磁盘一致）。
- 上传后用连接器搜索确认可搜到（见“核对”一节）。
- **未上传说明（按任务指定清单）**：本次未上传 `capability_matrix.json`、`release_decision.md`、`relaypatch/README.md`、`relaypatch/relaypatch/report.py`、`report_validation.json`、`tasks/progress.json`、`tasks/NEXT_ACTION.md`——这些文件已在磁盘上更新，但不在任务指定的上传清单内；Drive 上的旧版 capability_matrix.json / release_decision.md 仍为 R2 内容，主聊如需同步请另行指定。

### 7. 本总清单与发送稿 — 完成

- 本文件：`artifacts/R3/r3_evidence_index.md`（已上传 Drive，链接见顶栏）。
- 发送稿：`artifacts/R3/r3_send_draft.md`（已上传 Drive，链接见顶栏；消息正文只写要点与 Drive 链接，不全文粘贴；附发送检查清单）。

### 8. 进度同步（任务 9） — 完成

- `tasks/progress.json`：`overall_status` 改为 `R2_FAIL_R3_PENDING`，`current_task` 改为 `R3`，W12/W13/W14 的 `next_action` 已同步，R3 说明已追加进 `notes`；JSON 校验通过。
- `tasks/NEXT_ACTION.md`：顶栏改为 R3 补审发送，新增“R3 同步”一节；其余历史内容保留。

## 文件总表

### A. R3 证据（28 个新上传文件；磁盘路径均为 `artifacts/R3/<文件名>`）

| 文件 | 磁盘大小 | SHA256（前 12 位） | Drive 链接 |
|---|---|---|---|
| `adjudicator_fix.md` | 10,589 B | `0087e17cb6d8…` | [Drive](https://docs.google.com/document/d/1zqYqt9wM8Bbw16A-1FMBX4gX6YrZAdt-/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true) |
| `attempt_ledger.csv` | 311,074 B | `31da4916e58a…` | [Drive](https://drive.google.com/file/d/1xK9sbkUsEIQNuMTDteTAc1A5QfQDf4Wh/view?usp=drivesdk) |
| `attempt_reconciliation.md` | 24,264 B | `0f66936616b4…` | [Drive](https://docs.google.com/document/d/1G7QfYvpbNZb-5x8u2yal14Cup-rt5O0_/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true) |
| `attempt_reconciliation_summary.json` | 4,147 B | `0ed852b10e18…` | [Drive](https://drive.google.com/file/d/18YF2YWcu0cXe9CPHAxo7PWagJsU2hhJL/view?usp=drivesdk) |
| `build_attempt_ledger.py` | 18,341 B | `c4f423a5ff4b…` | [Drive](https://drive.google.com/file/d/1AyTLBb1JdZt2RFUYI-bA6Y9hrdgt6E6_/view?usp=drivesdk) |
| `cluster_bootstrap.json` | 7,732 B | `2336f8d91f0f…` | [Drive](https://drive.google.com/file/d/1NSfBA7rT78hnb9qOCgvT6GFG7VHEZBnp/view?usp=drivesdk) |
| `cluster_bootstrap.py` | 8,455 B | `9aa579fe65e5…` | [Drive](https://drive.google.com/file/d/1zi_U2ApuS1l0q-ml7xraHI6Kb-Aeya4F/view?usp=drivesdk) |
| `isolation_fix.md` | 15,534 B | `715365e85d9f…` | [Drive](https://docs.google.com/document/d/1W2gbNkqSo-KD_pUUtNrG1lNxQXw7xI4r/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true) |
| `live3.md.pre-r3.bak` | 6,871 B | `3c342ddbc8c4…` | [Drive](https://drive.google.com/file/d/1UE51mBhPb5znPuay4VNf2ihrJWaWIZPB/view?usp=drivesdk) |
| `live3_run.json.pre-r3.bak` | 5,743,514 B | `60e8716f515b…` | [Drive](https://drive.google.com/file/d/1imK4Zkx3yGWI1wCZhf8TlJOFwa8ky-1O/view?usp=drivesdk) |
| `live3_verdict.json.pre-r3.bak` | 3,278 B | `b89257fa90a1…` | [Drive](https://drive.google.com/file/d/1crVhz2t8l7ZxiWDyLvESVsgxS4zdIYF_/view?usp=drivesdk) |
| `make_live3_results.py.pre-r3.bak` | 63,512 B | `275ef98a04d2…` | [Drive](https://drive.google.com/file/d/1uVFwJxGnc_AHjk-0B9wldCDAIcA7wDwZ/view?usp=drivesdk) |
| `recompute_stratified.py` | 20,892 B | `1a8d52b210e5…` | [Drive](https://drive.google.com/file/d/1sWYcu9aFZkrJ6WXsKGb-u2W9RtaUNcMZ/view?usp=drivesdk) |
| `recompute_supplement.py` | 6,336 B | `c1dc20516d18…` | [Drive](https://drive.google.com/file/d/1g0xtzmzLcMcYqD0QXdcY2h0-GAoQJZXV/view?usp=drivesdk) |
| `required_material.md` | 36,388 B | `88522fd8a628…` | [Drive](https://docs.google.com/document/d/1kH5yxGLocI1oRu8uWRPu9qodsw69H30W/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true) |
| `rerun_r3.stderr` | 0 B | `e3b0c44298fc…` | [Drive](https://drive.google.com/file/d/1nf59n_j0-2yXgYj0WjAgSMS5E9TdJrWu/view?usp=drivesdk) |
| `rerun_r3.stdout` | 182 B | `f321f5e6ecf8…` | [Drive](https://drive.google.com/file/d/1L2EN6oZF083Ad69mVUtsRBL2b526QFPs/view?usp=drivesdk) |
| `scope_authorization.md` | 22,842 B | `fbf297028cb3…` | [Drive](https://docs.google.com/document/d/1GbunR6S9O30TRTmvWNqGX54bHNVWc0Yh/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true) |
| `seed_sensitivity.py` | 1,855 B | `0728f67f2239…` | [Drive](https://drive.google.com/file/d/1ooVHPOPPt2YPczCB-GwomnwM14zDwdYK/view?usp=drivesdk) |
| `stratified_recompute.json` | 30,134 B | `e4755c00bbbd…` | [Drive](https://drive.google.com/file/d/164tlZOp-Lq8Eldu67RWcT4hnAhgpjmBL/view?usp=drivesdk) |
| `stratified_supplement.json` | 3,650 B | `8d457efa79c0…` | [Drive](https://drive.google.com/file/d/1kVhVIAJIbAU3dQLXCdQSy263m74W9R8t/view?usp=drivesdk) |
| `template_split.md` | 27,044 B | `54b3f75872b3…` | [Drive](https://docs.google.com/document/d/1x-ctZRUe7ztvQHHRRx-wBoNosVEW-Wvr/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true) |
| `template_stats.py` | 3,665 B | `3bd2a5d85496…` | [Drive](https://drive.google.com/file/d/11SREHewzJUvTH9dgWe6M4ZyamUt3pwEm/view?usp=drivesdk) |
| `template_table.json` | 4,862 B | `42d60a905c2c…` | [Drive](https://drive.google.com/file/d/1XNi79KTZWKPp5QnBoiGYJVyuE4H0CFlM/view?usp=drivesdk) |
| `tests_adjudicator.log` | 1,128 B | `6add9503f77c…` | [Drive](https://drive.google.com/file/d/1HRmHCKztuG2j65b2PlprwwiilnnKWtee/view?usp=drivesdk) |
| `tests_python3.12.log` | 14,114 B | `d8c2394dc381…` | [Drive](https://drive.google.com/file/d/1VPx8FJvodzdgojU3-9BDdgd1wcYBDPeq/view?usp=drivesdk) |
| `tests_python3.log` | 14,112 B | `585623c26ee8…` | [Drive](https://drive.google.com/file/d/10YyiohvSvtK9Cm7MfbJfjuSZ-0fl4LAP/view?usp=drivesdk) |
| `verify_rerun.py` | 4,692 B | `be03bdb1d357…` | [Drive](https://drive.google.com/file/d/11EwZW5_2HFt6zh54jdDvXpR9FJZSLUmT/view?usp=drivesdk) |

### B. 更新后原位上传的文件（4 个；ID 与链接不变）

| 磁盘路径 | 磁盘大小 | SHA256（前 12 位） | Drive 链接（ID 不变） |
|---|---|---|---|
| `artifacts/R1/review_package.md` | 34,569 B | `77073cea3b50…` | [Drive](https://docs.google.com/document/d/1NSXkUo4DWJjwS20kFKCQBkF6CPOk4i2C/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true) |
| `artifacts/W12/live3.md` | 15,840 B | `ac553e5f00f4…` | [Drive](https://docs.google.com/document/d/1EtWl5dz1GWXPWL0J53ZsVuPr6rn5-xqQ/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true) |
| `artifacts/W13/report.json` | 30,271 B | `a3522607fd05…` | [Drive](https://drive.google.com/file/d/1dIxg_uinR05X46Ui3O9HweiGVWo7Xd3W/view?usp=drivesdk) |
| `relaypatch/examples/report.html` | 23,372 B | `85a3b1d98bdf…` | [Drive](https://drive.google.com/file/d/1bmdVyFuXn4p8dZGHHX_QpJeGce5cO_LG/view?usp=drivesdk) |

### C. 本次在磁盘上更新、未上传 Drive 的文件

| 磁盘路径 | 改动 |
|---|---|
| `artifacts/W14/capability_matrix.json` + `artifacts/W14/make_capability_matrix.py` | “PASS” 表述改为已探针事实；负例 9/9 → 10/10；测试数 247 → 260（259 过 + 1 跳过） |
| `artifacts/W14/release_decision.md` | 新增 R3 一节：状态“待 R3”；旧 wheel 标注不可作发行候选；未重建 |
| `relaypatch/README.md` | 新增 R3 状态注 |
| `relaypatch/relaypatch/report.py` | limitations 加入分层限定说明原文与 holdout 标记；failures note 按 S0/S2a 订正；判断调用状态更新为 R3 状态 |
| `artifacts/W13/report_validation.json` | 随验证刷新：15/15 通过，verdict INCONCLUSIVE |
| `tasks/progress.json` | overall_status `R2_FAIL_R3_PENDING`，current_task `R3`，W12/W13/W14 next_action 同步 |
| `tasks/NEXT_ACTION.md` | 顶栏改为 R3 补审发送，新增“R3 同步”一节 |

## 核对

- R3 的 28 个文件：磁盘大小与 Drive 大小逐个核对一致（见上表）；备份文件 sha 与 1 号证据一致（`live3.md.pre-r3.bak` sha256 `3c342ddb…19ccf9`；`live3_run.json.pre-r3.bak` `60e8716f…6208f`；`make_live3_results.py.pre-r3.bak` `275ef98a…14fe`）；`attempt_ledger.csv` sha256 `31da4916…baf1c` 与 3 号证据一致。
- 4 个更新文件：Drive 大小与磁盘一致；修改时间 2026-11-28T23:40–23:41Z。
- Drive 搜索确认：2026-11-28 ~23:45Z 连接器搜索确认：`name contains 'r3_evidence_index'` 与 `name contains 'r3_send_draft'` 各命中 1 个文件；归档目录列出 70 个文件（R2 的 40 个 + R3 的 30 个：证据表 28 个 + 总清单与发送稿 2 个），R3 文件无缺失。（订正：7 号初版写 69 个文件，漏数了 `isolation_fix.md`——该文件写于 23:37，7 号核查时尚未落盘；协调员核查后已补传，目录现为 70 个文件。）

## 未解决的缺口（7 号工作员如实记录）

1. ~~`artifacts/R3/isolation_fix.md` 在磁盘上未找到~~——**订正：该文件已在磁盘上**（15,534 B，258 行，SHA256 `715365e85d9f…`，写于 2026-11-28 23:37；7 号工作员核查时尚未落盘，误记为缺失），协调员核查后已补传 Drive（[Drive](https://docs.google.com/document/d/1W2gbNkqSo-KD_pUUtNrG1lNxQXw7xI4r/edit?usp=drivesdk&ouid=115687930973447602779&rtpof=true&sd=true)），本清单的证据表已补上该行，live3.md 与 review_package.md 的相关表述已同步更正。`verifiers.py` 与 `artifacts/W11/verification.md` 的修改本身无误；全量套件实测 260 测试通过，含 2 号隔离修复的测试。
2. **R2 终审 FAIL 的裁决原文未在磁盘上找到**：任务书给定的背景，6 号证据亦注明未独立核实（`artifacts/R3/scope_authorization.md` §3 第 5 项）。
3. **GPT 的约 +7.37pp 在磁盘上无出处**：只写我方重算的模板簇下界 +7.41pp（4 号证据 §5.4）。
4. **范围授权路径待定**：无正式批准；(a) 补确认 / (b) 列为缺口维持 INCONCLUSIVE，由主聊定夺。
5. **同价重跑缺口待 GPT 裁决**：判断调用 (b) 的缺口上下界 [$0, $0.4398532] 已附尝试级证据，是否可接受仍请 GPT 裁决。
6. **旧 wheel 未重建**：含错误 PASS 的 report.html，已标注不可作发行候选；新发行候选须待 R3 终审后另行验收与打包。
7. **Drive 上的 capability_matrix.json / release_decision.md 仍为 R2 内容**：未在本次上传清单内（见上文“未上传说明”）。
