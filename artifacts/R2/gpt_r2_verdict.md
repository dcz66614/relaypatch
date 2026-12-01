# GPT R2 终审裁决原文存档

来源：云端浏览器任务 1806e151，同一对话 https://chatgpt.com/c/6b0b42b4-9818-83ed-8aee-06b66836716c，消息 2026-11-28 22:37 GMT 发出，GPT 思考 2 分 41 秒后回复。以下为浏览器任务交回的完整裁决原文，逐字转录，未改动数字与措辞。存档时间：2026-11-29 ~00:20 GMT（主聊补档；R3 包曾注明“R2 裁决原文未在磁盘上找到”）。

---

# R2（同对话，第 2/5 轮）：终审完整结论

## 1. 最终裁决

FINAL_VERDICT: FAIL

- W12_LIVE3_VERDICT: INCONCLUSIVE
- W11_ENGINEERING_ACCEPTANCE: FAIL
- PUBLIC_RELEASE: NOT_APPROVED

## 2. 证据包独立核查摘要

- 附件 review_package.md：23,503 B，顶栏“R1 FAIL，R2 补审待发”；Drive 总清单已读（16,500 B）。
- 冻结源码 ZIP：8,918,219 B，SHA256 `04aacb10…`，与声明一致。
- 发行 wheel：103,662 B，SHA256 `a0c54013acdacfb751514810aa3f9ce5f278269e0ec502b60362f0366b46a825`，与声明一致。
- 任务清单：按冻结生成器口径重算，canonical 哈希 `221045bf…`，与预注册一致。
- Manifest mismatch：11 文件（修正了 R1 的“10 个”说法）。
- W14 核心负例：10/10（修正了“9/9”误计）。
- D-I2 更正：release_candidate.md 把第 2 轮 deepseek 探针数字误标为第 3 轮，已按 live_probe_evidence.json 更正为 48 输出 / 35 reasoning / $0.0000924（总额 $0.0001198 不变）。
- 敏感性：换 3 组种子重跑 bootstrap，S0 冻结口径精确复现已发表值（差 0.000000pp）；全部口径（S2a 排除、S2b 计为失败、S3 不利填补、B1 69 条失败翻转、S4 分供应商、S5 分 holdout/calibration）均过 −2pp 界。
- 对账：重跑 ledger_join_check.py 复现——249 个 diff rids（fresh 230 + carried 19）+ 51 个 orphan rids = 300；reconciled $12.1531821 = JSONL $12.1305367 + 首轮 $0.0226454；carried $0.000467 差额机制已验证（19 个 rid 的末次 attempt 全部落在 2026-11-28T14:57:50–57Z 恢复窗口）。
- 数字错误已修正：live2 缺失 154,114（不是 194,661）；16,825 个任务-条件无评分是旧快照，正确为 0/40,830。

## 3. 判断调用裁决

### (a) harness-error 覆盖规则：ACCEPTED，P1-R1-02 关闭

- 任务单位读法成立：04 §6 文本、§8 的“任务-条件”措辞与预注册的“Coverage is per (task, condition)”三方一致。
- 独立重算：S2a（排除口径）与 bootstrap 下界全部过线；B5 下界 +18.07pp（S2a 口径下 +18.02pp）。
- 遗留措辞问题（不阻断）：live3.md / report.json / HTML 仍把 S0 写成“排除”，正确说法是 S0 计为失败、S2a 才是排除口径。须同步修正。

### (b) 尝试级对账：PARTIAL，P1-R1-03 继续 OPEN

- 对账算法存在真实缺口：只在 ledger 与 JSONL 金额不同时才标记 reservation_id，同价崩溃重跑不可见。
- 300 个重跑作业只有计数，没有逐尝试明细（request_id / attempt 时间 / usage）。
- 须恢复尝试级证据：区分逻辑作业与物理调用，处理同价重跑；无法恢复的保留明确的不可恢复费用缺口。

### (c) 成本完整性：REJECTED，新增 P1-R2-01

- 裁决器违反预注册联合条件：“INCONCLUSIVE unless live quality and live cost are both measured on the formal sample”。
- make_live3_results.py 第 803–811 行算 coverage，第 842 行进 PASS 分支，第 870–871 行才算 cost_complete——成本完整性在 PASS 之后才算。
- 修复：verdict 必须在 cost_complete=false 时返回 INCONCLUSIVE，并加确定性回归测试。

## 4. P1 阻断清单（7 项未关闭）

- P1-R1-01：PARTIAL——源码/wheel/冻结文档/任务清单已取得并哈希验证；但 4 个大原始文件（live3_runs.jsonl、live2_runs.jsonl、live3_costs.sqlite3、live2_costs.sqlite3）仍只哈希引用，未取得。
- P1-R1-02：CLOSED（见 (a)）。
- P1-R1-03：OPEN（见 (b)）。
- P1-R1-04：CONFIRMED——27 种新增模板全部跨 calibration/holdout，违反冻结协议 §5 的模板/簇级分割；任务 ID/摘要唯一但模板级 holdout 独立性失败。探索性簇 bootstrap 仍给 B5 下界约 +7.37pp，质量效应可能真实但非确证级。
- P1-R2-01：OPEN（见 (c)）。
- P1-R2-02：OPEN——强基线不对等：strategies.py 第 116–120 行，B1/B2 只传 required_fields，但评分需要 required_material（2,430 任务 = 35.71% 更大）。独立分层：B1 材料齐全的 4,375 任务上 B5 − B1 = −3.01pp（下界 −3.26pp），低于 −2pp 界；+18.82pp headline 只对字段投影基线成立；B2 不是独立的供应商缓存臂（与 B1 传相同材料，仅本地字节缓存记账）。
- P1-R2-03：OPEN——W11 网络隔离 FAIL：verifiers.py `_run_restricted()`（第 152–199 行）依赖 env 清理 + sitecustomize socket 猴子补丁；合成 fixture 复现：被补丁代码派生的子进程建 socket 成功，验收器仍报 `blocked_for_python` 且 passed=true；非 Python 命令只有 `policy_only` 标志。修复：真实子进程约束隔离或 fail-closed / 禁用非隔离代码补丁路径（未见真实泄露/事件，故 P1 非 P0）。
- P1-R2-04：OPEN——W09 供应商范围偏离：冻结计划 + work_packages.json 要求 OpenAI +（Anthropic 或 Gemini）；实际交付 OpenAI + DeepSeek；适配器确为真实（非 fixture），但 DeepSeek 不在冻结验收集内；关闭须有可追溯的范围变更授权记录。

## 5. 其他结论

- W13 NEEDS_REVISION：15/15 真实，但只证明报告↔聚合器一致，不证明协议合规；wheel 的 HTML 仍带被推翻的 PASS，须修订。
- W08/W10 证据通过（仅离线材料审阅）。
- W14 验收：13 步通过；核心负例 10/10；能力矩阵：openai/deepseek 已探针；anthropic/gemini 未探针；工具/会话未探针；native 全 false。
- 两处 P2 均已关闭（live2 缺失数、通过/失败分类表）。
- P0：0。

## 6. R3 返工路线（离线，不重跑 244,980 次调用）

1. 修裁决器：cost_complete=false 时只能 INCONCLUSIVE + 确定性回归测试。
2. 修或关闭 W11 非隔离执行路径（fail-closed）。
3. 恢复尝试级对账：区分逻辑作业与物理调用，处理同价重跑；无法恢复的保留明确的不可恢复费用缺口。
4. 模板级分割重分析；既有 holdout 诚实标为已观察。
5. 重定义强基线（等量必需输入），区分真实与模拟缓存。
6. 补充 W09 范围授权的可追溯记录。
7. 同步报告 JSON/HTML/README/能力矩阵/wheel，不再携带错误 PASS。

第 4、5 项若无法用既有数据满足冻结协议，正式实验维持 INCONCLUSIVE、既有数据降为探索性证据；要发诊断库须另作发行决策、不得回溯改预注册。

## 7. 机器可读摘要

REVIEW_ROUND: R2
W12_FORMAL_VERDICT: INCONCLUSIVE
W11_ENGINEERING_ACCEPTANCE: FAIL
PUBLIC_RELEASE: NOT_APPROVED
P0_CONFIRMED: 0
P1_OPEN: 7
JUDGMENT_A: ACCEPTED
JUDGMENT_B: PARTIAL
JUDGMENT_C: REJECTED
