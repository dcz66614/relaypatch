# RelayPatch R8：两项非阻断文档清理（GPT R7 建议，下轮同步清理）

- 工作目录：`~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`（以下路径均为相对路径）
- 方法：全部离线、零模型调用、不碰 ChatGPT、不派浏览器任务、不读 API 密钥、不做 live 调用、不上传 GitHub、不改 `~/MEMORY.md`；所有数字以磁盘为准。
- 依据：GPT R7 裁决原文 `artifacts/R2/gpt_r7_verdict.md` §一.2 末尾（两项非阻断的文档清理建议）；`artifacts/R7/p2_r6_02_fix.md` §9.6（:221 登记）。
- Worker：Worker B（文档工作员，本轮）。`relaypatch/tests/test_recovery.py` 归 Worker A，本轮未碰。

## 0. 结论

- (a) **已完成**：检查 18 的 detail 已补 PID namespace 清理说明；验证器重跑 **20/20，ALL CHECKS PASSED，exit 0**；检查数仍为 20，未新增检查（改动只是 detail 文案，不涉及断言，无需新检查）。
- (b) **未完成——Worker A 的改动尚未落地**：截至 2026-11-29 11:55:24 UTC 复核，`test_recovery.py:221` 注释仍含旧的 whole-tree 用语（见 §2）；无 R8 的 Worker A 证据文件可引用。**本轮不谎称已达 0 命中。**待 A 落地后须重新 grep 核对并追加复核记录。

## 1. (a) 检查 18 detail：前后原文对照

改动位置：`artifacts/W13/validate_report.py` 检查 18（`negative_examples_and_w11_status`）的 detail 字符串——它是 `report_validation.json` 中该 detail 的来源。`report_validation.json` 本身未手工改动，由验证器重新生成。

改前（`validate_report.py`，检查 18 detail，逐字）：

> `core negative cases 10/10; W11 NOT CLOSED (R7): sub-netns descendants survive the sweep; outdated 'all three implemented' wording absent from current sections`

改后（逐字）：

> `core negative cases 10/10; W11 NOT CLOSED (R7): sub-netns descendants survive the sweep (sweep-scope boundary only — the PID namespace kills them when the run's PID 1 exits); outdated 'all three implemented' wording absent from current sections`

改动点：只在 "survive the sweep" 后插入括号说明——该句描述的是 sweep 本身的覆盖边界（sweep-scope boundary only），子 netns 后代由 PID namespace 清理（PID 1 退出时内核杀掉 namespace 内全部后代）。断言逻辑未动；W11 仍为 NOT CLOSED（R7 新阻断 P1-R7-01 未决，本句不改变任何状态声明）。

文件对照（实测）：

| 文件 | 改前 | 改后 |
|---|---|---|
| `artifacts/W13/validate_report.py` | 25,471 B，SHA-256 `e18740615e7250bede0ed950ac812f4b9a5f568ca0922588d74e2ae662c97186` | 25,615 B（+144 B），SHA-256 `3dd5bd6e780de63d244a57e934287ff58d412ce01f9b0fc0f01e3aa08363a360` |
| `artifacts/W13/report_validation.json`（验证器重新生成，未手工改） | 3,053 B，SHA-256 `4364dcc935c5ffc77175f4f0100d9d7489d129ecc0fed6cf2113085499fe8364` | 3,141 B（+88 B），SHA-256 `3e61b3cc2d015d7677ee31745bfd51ea8dc8846bf43a59bcee9dd3fc82e5e7fe` |

### 1.1 验证器重跑结果（实测）

```bash
python3 artifacts/W13/validate_report.py
# exit 0，ALL CHECKS PASSED
```

20 项检查全部 PASS，检查数不变（20，未新增检查——本次改动只改 detail 文案，不改任何断言，故无需新检查）：

- 检查 18：`PASS negative_examples_and_w11_status — core negative cases 10/10; W11 NOT CLOSED (R7): sub-netns descendants survive the sweep (sweep-scope boundary only — the PID namespace kills them when the run's PID 1 exits); outdated 'all three implemented' wording absent from current sections`
- 检查 20：`PASS w11_status_consistent_with_evidence — P1-R6-01 path (a) consistent; outcome: PID namespace kills all descendants on PID 1 exit; verified normal + timeout`
- 其余 18 项亦全部 PASS（headline/totals/verdict/comparisons、HTML 四项、secrets 两项、unknown、trace 三项、units、strict-reading、upper-bounds、verdict-reason）。`report_validation.json` 的 `all_checks_passed: true`，`checks` 长度经核对为 20。

## 2. (b) `test_recovery.py:221` 注释：核对结果——A 的改动尚未落地

登记来源：`artifacts/R7/p2_r6_02_fix.md` §9.6 第 2 条——"`test_recovery.py:221` 注释仍含 whole-tree 表述：Worker A 的文件，本轮按归属未碰；A 定稿测试文件时应同步改写。"同文件 §9.3 亦已登记该处为"范围外残留"（仅 `test_recovery.py:221` 注释与 `test_report.py` 的检查-20 fixture 字符串含相关表述，前者为范围外残留，后者为有意的测试数据）。

本轮核对（Worker B 未编辑该文件；核对命令与结果逐字记录）：

```bash
grep -n -i "whole-tree\|whole tree\|完整终止" relaypatch/tests/test_recovery.py
# 221:# limits, and whole-tree termination. The canary path in
# grep exit 0（有命中）
```

分项计数（2026-11-29 11:55:24 UTC 复核，改动前后两次核对结果一致）：

| 表述 | 命中数 | 位置 |
|---|---|---|
| `whole-tree` | 1 | :221 |
| `whole tree`（空格） | 0 | — |
| `完整终止` | 0 | — |
| 全文件含 `whole`（大小写不敏感） | 1 | 仅 :221 |

:221 附近原文（:220–:221，逐字）：

> ```
> 220: # R5 regression (W11 full execution safety): file cover, resource
> 221: # limits, and whole-tree termination. The canary path in
> ```

**结论：目标状态（该注释区域 whole-tree / whole tree / 完整终止 0 命中）尚未达成。**原因不是核对方法问题，而是 Worker A 的改动尚未落地，证据有三：

1. `test_recovery.py` 文件指纹与 R7 收尾时完全一致：69,263 B，SHA-256 `002b6e3600ece20c41ce167dbf6e6b081e4195b69196702171ded5eadd052097`（与 `p2_r6_02_fix.md` §9.3/§8 登记的 R7 终态值一致，A 自 R7 收尾后未改动该文件）。
2. `artifacts/R8/` 目录在本轮开始时不存在（本证据文件是该目录下第一个文件）；全工作区检索 `*r8*` / `*R8*` 无任何 Worker A 的 R8 证据文件，**无 A 的证据文件可引用**。
3. 两次 grep 核对（改动前、验证器重跑后 11:55:24 UTC）结果相同，排除并行改动已落地的可能。

后续动作（不在本轮任务内，需 follow-up）：待 Worker A 改掉 :221 注释并落地其 R8 证据文件后，由核对员重新执行上述 grep（目标：三项表述 0 命中），并在本文件追加复核记录（日期、文件 SHA-256、grep 结果、A 证据文件路径）。**在 A 落地前，本项不得记为完成。**

## 3. 未改动（硬约束复核，实测）

| 文件 | SHA-256（改动前后一致） | 大小 (B) |
|---|---|---|
| 根 `MANIFEST.sha256`（未重写） | `d03676156393ae2829108402209f328672046ca079a685bd9b3da087c6a58645` | 9,604 |
| `artifacts/W12/results/live3_run.json`（冻结） | `2c47f9b3ae4937cac25ff5290c355d86798423ae7009026e10b93ee8bf5409aa` | 5,743,812 |
| `artifacts/W12/make_live3_results.py`（冻结） | `77f48658d4e42651a8f7e2e6be97cab5d2dac0f5947c06918a0525094e14a180` | 66,967 |
| `relaypatch/tests/test_recovery.py`（Worker A，未碰） | `002b6e3600ece20c41ce167dbf6e6b081e4195b69196702171ded5eadd052097` | 69,263 |

未碰：`relaypatch/relaypatch/verification/verifiers.py`、`artifacts/R1/review_package.md`、`tasks/progress.json`、`tasks/NEXT_ACTION.md`、`~/MEMORY.md`。本轮只碰三处：`artifacts/W13/validate_report.py`、`artifacts/W13/report_validation.json`（仅由验证器重新生成）、`artifacts/R8/doc_cleanup_r8.md`（本文件）。

## 4. 本文件

- `artifacts/R8/doc_cleanup_r8.md`（本文件；大小与 SHA-256 见本轮终报，不自引）。

## 5. 复核补记（协调员，2026-11-29 ~12:3x GMT）

任务 (b) 已闭合：Worker A 落地后，协调员亲自 grep 核对——`relaypatch/tests/test_recovery.py` 与 `relaypatch/relaypatch/verification/verifiers.py` 两文件 whole-tree / whole tree / 完整终止 **0 命中**（`:221` 原注释 `# limits, and whole-tree termination.` 已改写）；`test_recovery.py` 新 SHA `11e387c3…`（75,117 B），与 A 的证据 `artifacts/R8/p1_r7_01_fix.md` 一致。Worker B 的终报中 (b) 项由“未完成”改为“已完成（经协调员复核）”。

## 6. 补记（R9 Worker C，2026-11-29）：§0 item (b) 已完成

### 6.1 结论

§0 第 11 行 item (b) 的"未完成——Worker A 的改动尚未落地"表述已过期。**Item (b) 已完成，以本补记为准。**§0 原文保留为历史记录，未改写。

### 6.2 时间线

- (a) §0 (b) 是成文时的快照：截至 **2026-11-29 11:55:24 UTC** 复核时属实——当时 `test_recovery.py:221` 注释仍含旧的 whole-tree 用语（见 §2），且无 R8 的 Worker A 证据文件可引用。
- (b) 之后 Worker A 落地了改动。GPT R8 裁决 `artifacts/R2/gpt_r8_verdict.md` §二.(b) 直接读了更新后的源码文件，确认 (b) 已完成，接受了清理。裁决原文（逐字）：
  > (b) test_recovery.py:221
  > 实际检查了更新后的源码。
  > 旧的：
  > whole-tree termination
  > 已经替换为 PID-namespace termination 表述。
  > 协调员声明的两文件 grep 清零也与我读取的文件一致：verifiers.py 0；test_recovery.py 0（whole-tree / whole tree / 完整终止）。
  > 验证器仍然是 20 项，没有因为清理而减少检查覆盖。
  > 20/20 PASS
  §二标题结论为 "ACCEPTED / 两项均已完成，接受。"（注：R8 总裁决为 FINAL_VERDICT: FAIL，系新发现的 P1-R8-01 / P1-R8-02 所致，两项文档清理本身是 ACCEPTED。）

### 6.3 本轮复核（Worker C，亲自重核，非转述）

复核时间：**2026-11-29 13:40:28 UTC**。命令与结果逐字记录：

```bash
grep -n "whole-tree\|whole tree\|完整终止" relaypatch/relaypatch/verification/verifiers.py relaypatch/tests/test_recovery.py
# （无输出）
# grep exit=1
```

分文件复核结果相同（各 exit=1，无输出）：

```bash
grep -n "whole-tree\|whole tree\|完整终止" relaypatch/relaypatch/verification/verifiers.py
# （无输出）
# exit=1
grep -n "whole-tree\|whole tree\|完整终止" relaypatch/tests/test_recovery.py
# （无输出）
# exit=1
```

（grep 无命中时 exit=1；0 命中。）

`test_recovery.py:221` 附近现行表述（逐字，`awk 'NR>=220 && NR<=222'`）：

```
220:# R5 regression (W11 full execution safety): file cover, resource
221:# limits, and PID-namespace termination (R7: the kernel kills every
222:# descendant when the run's PID 1 exits, which closed the R6 sweep's
```

旧注释 `# limits, and whole-tree termination. The canary path in` 已不存在。

两文件指纹（本轮实测，与 §5 协调员补记一致）：

| 文件 | SHA-256 | 大小 (B) |
|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | `b860cdb7496823aac16b976776dc4151ed83ba59e87d64141112fd56f2452fb8` | 83,864 |
| `relaypatch/tests/test_recovery.py` | `11e387c3d9e15850529bccd9005e9ea60b12bf18a12cb3bd38ce465992bc852b` | 75,117 |

`test_recovery.py` 新 SHA `11e387c3…`（75,117 B）与 §5 所记一致；与 §2/§3 所记的旧值 `002b6e36…`（69,263 B）不同，证实 Worker A 落地后该文件确已改动。

### 6.4 因此

§0 第 11 行"未完成"表述已过期：截至本补记时，(b) 的目标状态（两文件 whole-tree / whole tree / 完整终止 0 命中）已达成，GPT R8 裁决 §二.(b) 已接受。阅读本文件时，(b) 的状态以本补记（及 §5）为准，不以 §0 为准。

### 6.5 后文有无他处称 (b) 未完成

核查方法：对本文件全文执行 `grep -n "未完成"`、`grep -n "(b)"` 与 `grep -n "尚未\|未达成\|未落地"`，逐行核对命中。

- 全文仅 §0 第 11 行一处把 (b) 记为当前"未完成"（即本补记修正的对象）。
- §2（标题第 47 行、正文第 75 行"尚未达成"、第 81 行"在 A 落地前，本项不得记为完成"）与 §0 同属 **2026-11-29 11:55:24 UTC** 的历史核对记录，其"尚未落地 / 尚未达成"结论与 §0 同样已过期，同样以本补记为准；原文保留为历史记录，未改写。
- §3 表中 `test_recovery.py` 一行（旧 SHA `002b6e36…`、69,263 B、"Worker A，未碰"）亦为 R8 Worker B 轮次的历史快照，现指纹以 §6.3 为准；原文保留，未改写。
- §5（协调员补记）已记"任务 (b) 已闭合"，与本补记一致，无矛盾。
- 其余 "NOT CLOSED" 均指 W11 / P1-R7-01（§1 检查 18 detail 引文），与 item (b) 无关，不受本补记影响。

### 6.6 本补记的改动范围

本轮只改本文件（末尾追加本节），未碰任何源码与测试文件，未重写根 `MANIFEST.sha256`，未改动冻结的 `artifacts/W12/results/live3_run.json` 与 `artifacts/W12/make_live3_results.py`，未改 `~/MEMORY.md`。本文件改前 SHA-256 `e0fe118b2f7ebce0a300813ebba52abde099189ac9e3f10ec513c7d0d118f8e3`、8,186 B；改后值见本轮终报。
