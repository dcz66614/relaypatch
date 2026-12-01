# RelayPatch R7：P2-R6-02 W11 状态声明与新证据不一致（修复前后对照）

- 工作目录：`~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`（以下路径均为相对路径）
- 方法：全部离线、零模型调用、不碰 ChatGPT、不派浏览器任务、不读 API 密钥、不做 live 调用、不上传 GitHub；所有数字以磁盘为准。
- 依据：GPT R6 裁决原文 `artifacts/R2/gpt_r6_verdict.md` §三（P2-R6-02）与 §二（P1-R6-01）；R6 证据 `artifacts/R6/w11_degraded_fix.md` §5–§6；R6 检查-19 先例 `artifacts/R6/p2_r5_01_fix.md` §4。
- Worker：Worker B（本轮）。Worker A（P1-R6-01 机制）并行工作中；A 的证据文件 `artifacts/R7/p1_r6_01_fix.md` 在本轮结束时**尚未落地**（见 §6.3），故检查 20 用真实文件复核待 follow-up。

## 0. 问题（GPT R6 §三原文要点）

R6 未更新的 `release_decision.md` 仍保留 R5 表述（W11 三项安全能力均已实现、进程树整体终止、W11 安全合同三项已关闭不再构成发行阻断）；wheel 内 `verifiers.py` 的说明仍用 whole-tree termination 表述；`validate_report.py` 的检查 18 仍只检查 `release_decision.md` 中的固定文字来判断 W11 状态，没检查 R6 暴露的子 netns 限制，因此 19/19 不能解释为 W11 全部安全性质已验证。另：`/tmp` 外部工作树可读、`/etc/crontab` 未行使、degraded 宿主拒绝全部验证等限制，仍须在发行说明中明确保留。live3 正式结论仍 INCONCLUSIVE，不变。

## 1. `release_decision.md` 旧表述与改后表述（逐项）

改动方式：新增 `## R7 更新` 一节（文件顶部，标题后）；改写 3 处现行表述；R5/R4/R3 历史章节保留不动。

### 1.1 保留不动——R5 历史章节（原 :8，现 :18）

旧文本（逐字，历史记录，**保留**）：

> `- **W11 状态（R5，WB 已完成，2026-11-29）**：网络命名空间隔离已实现（R4，`unshare -U -r -n`，网络逃逸子问题已关闭）；**文件访问限制、资源限制、进程树终止三项均已实现**（WB，证据 `artifacts/R5/w11_execution_safety.md`）：…超时终止整个进程树（setsid + killpg + netns sweep；§3.2–§3.3 实测：超时与已完成运行的分离守护进程均被清除）。…R4 清单第 2 项（W11）就此关闭；整体发行仍待 R5 终审（无新发行候选、不上传）。`

处置：**不动**。SHA 核对：改动前后该行 SHA-256 均为 `c02016ee80e8f0b21dece287fe365521fa3de87ab1e098fad94b62ab5ddb5fe7`。它是 R5 的历史记录，不是当前主张；检查 18/20 的现行-section 切分（`_current_decision_text`）把它排除在外（见 §3.1）。

### 1.2 改写——“决定”一节 W11 段落（原 :45，现 :55）

旧文本（逐字，首句与关键分句）：

> `**W11 安全合同三项已实现，不再为发行阻断**（R3 §8；R4 清单第 2 项，R5 WB 已关闭）：…进程树整体终止（setsid + killpg + netns sweep，证据 §3）三项均已实现并实测…剩余局限：具名路径遮盖非完整文件系统（`/tmp` 未遮盖）、非 root degraded 档只有网络隔离、无 seccomp/cgroups（该文件 §5）。整体发行仍待 R5 终审。`

新文本（全文）：

> `**W11 安全合同未全部关闭（R6 终审 P1-R6-01 OPEN；见 R7 更新）**：网络命名空间隔离已实现（R4，`unshare -U -r -n`；网络逃逸子问题 P1-R2-03_NETWORK_ESCAPE 已关闭）；文件访问限制（mount cover，证据 §1）与资源限制（CPU 120 s / 地址空间 2 GiB / 进程数 256 / 文件描述符 256，证据 §2）仍按 R5 实测成立；进程树终止仅在以下边界内成立：超时 killpg + 本 run netns sweep 可清除同 netns 内的 setsid 逃逸进程与分离守护进程，但进入子 netns 的后代进程不受 sweep 覆盖，run 结束后仍可存活（R6 `test_sub_netns_escape_survives_sweep` 实测；证据 `artifacts/R6/w11_degraded_fix.md` §5.1/§6）。W11 全部执行安全性质 NOT CLOSED；P1-R6-01 的最终处置待 Worker A 证据落地后填入（见 R7 更新占位段落）。按 GPT R4 §3.3 定性，本实现为“具有内核网络隔离的受限执行环境”，不是完整操作系统沙箱。剩余局限：具名路径遮盖非完整文件系统（`/tmp` 未遮盖）、degraded 宿主拒绝全部验证（R6 P1-R5-01 fail-closed）、无 seccomp/cgroups（该文件 §5）。整体发行仍待 R7 终审；R6 终审 FAIL，不批准公开发行。`

改动点：删 "三项已实现，不再为发行阻断" 与 "进程树整体终止" 承诺；进程树终止改为边界内成立 + 子 netns 实测；"非 root degraded 档只有网络隔离" 改为 R6 后的实测状态 "degraded 宿主拒绝全部验证"；"整体发行仍待 R5 终审" 改为 R7。

### 1.3 改写——“局限与待办”R3/R4 返工条目（原 :78，现 :88）

旧文本（逐字，W11 分句）：

> `- R3 终审 FAIL（2026-11-29）；R4 返工进行中（清单 7 项：修后源码归档进行中、W11 安全阻断已关闭（R5 WB 三项已实现，见 `artifacts/R5/w11_execution_safety.md`）、费用范围已修正、正式实验维持 INCONCLUSIVE、W09 范围路径 (b) 已采用、主张已同步、发行候选待 R4 终审后重建）。GitHub 上传只在 `FINAL_VERDICT: PASS` 时进行；R3 为 FAIL，本轮不上传。`

新文本（全文）：

> `- R6 终审 FAIL（2026-11-29）；R7 返工进行中（P1-R6-01 子 netns 进程残留 OPEN、P2-R6-02 W11 状态更正本轮进行，见 R7 更新；费用范围已修正、正式实验维持 INCONCLUSIVE、W09 范围路径 (b) 已采用、主张已同步、发行候选待 R7 终审后重建）。GitHub 上传只在 `FINAL_VERDICT: PASS` 时进行；R6 为 FAIL，本轮不上传。`

### 1.4 改写——“局限与待办”W11 条目（原 :83，现 :93）

旧文本（逐字）：

> `- W11 安全合同三项已实现（R5 WB：网络命名空间隔离 + 文件访问 mount cover + 资源限制 CPU 120 s / 地址空间 2 GiB / 进程数 256 / 文件描述符 256 + 进程树终止；证据 `artifacts/R5/w11_execution_safety.md`），不再为发行阻断；剩余局限：具名路径遮盖非完整文件系统、非 root degraded 档只有网络隔离、无 seccomp/cgroups。整体发行仍待 R5 终审。`

新文本（全文）：

> `- W11 安全合同未全部关闭（R6 终审 P1-R6-01 OPEN；P2-R6-02 更正见 R7 更新）：网络命名空间隔离 + 文件访问 mount cover（R6 扩至 20 目标）+ 资源限制 CPU 120 s / 地址空间 2 GiB / 进程数 256 / 文件描述符 256 按 R5/R6 实测成立；进程树终止有边界——进入子 netns 的后代进程不受 sweep 覆盖，run 结束后可存活；剩余局限：具名路径遮盖非完整文件系统（/tmp 外部工作树可读）、degraded 宿主拒绝全部验证、/etc/crontab 未行使、无 seccomp/cgroups。整体发行仍待 R7 终审；R6 终审 FAIL，不批准公开发行。`

### 1.5 新增——`## R7 更新` 一节（现 :3–12）

内容：R6 终审 FAIL 摘要（P1-R5-01 CLOSED 窄义、P2-R5-01 CLOSED、P1-R5-02 免除 ACCEPTED 仅适配器范围；新阻断 P1-R6-01 OPEN、P2-R6-02 OPEN；live3 INCONCLUSIVE 不变）；W11 状态更正（**W11 全部执行安全性质 NOT CLOSED**；实测成立的部分：netns 隔离、mount cover 20 目标、资源限制；进程树终止的边界 + 子 netns 实测数字 `exit_code == 0`、`stragglers_killed == 0`、孙进程存活）；**P1-R6-01 W11 结果占位段落**（`<!-- P1-R6-01-PLACEHOLDER: PATH PENDING — DO NOT FILL BY GUESSING -->` + 待填说明，见 §5）；**保留限制**（/tmp 外部工作树可读；/etc/crontab 未行使；degraded 宿主拒绝全部验证）；本轮改动说明；当前状态：待 R7（pending R7）。

占位段落的设计约束（检查 20 依赖）：在填入前，R7 一节及全文件现行 section 不得出现 "PID namespace"、"cgroup"（作机制承诺时）、"撤回进程树…"、"覆盖全部后代进程" 等触发短语，否则检查 20 会在 A 落地前误判。R7 一节只写 "关闭该缺口需要另一类终止机制，不是 sweep 调整"，不点名机制。

### 1.6 现行 section 残留核查（改后实测）

```bash
grep -n "三项均已实现\|不再为发行阻断\|进程树整体终止\|超时终止整个进程树\|三项已关闭\|撤回进程树\|覆盖全部后代进程\|PID namespace" artifacts/W14/release_decision.md
```

唯一命中：现 :18（原 :8，R5 历史章节，§1.1，已排除）。现行 section（R7 + “决定”及之后）0 命中。diff 总计：新增 10 行（R7 一节）+ 改写 3 行，其余 86 行逐字节未动。

## 2. `verifiers.py` 措辞清点（只读；本轮不改该文件）

清点对象：R6 快照（SHA `25e0e21c…`，56,251 B，1,331 行；参照副本 `relaypatch/build/lib/relaypatch/verification/verifiers.py`）。逐项旧文本与新文本见 `artifacts/R7/verifiers_wording_patch.md` §A（10 项），此处理清单摘要：

| # | 位置（R6 行） | 旧表述（要点） | 性质 |
|---|---|---|---|
| A1 | :24–25 | "a timeout kills the whole process tree and no detached daemon outlives its run" | 核心虚假保证，已被 R6 实测证伪 |
| A2 | :33–34 | "the sweep kills them when the run ends"（分离守护进程） | sweep 覆盖越界（只覆盖本 run netns） |
| A3 | :92–95 | 后代 "stays inside the network namespace" | 子 netns 后代已离开本 run netns |
| A4 | :619–625 | "Process-tree termination … which also catches processes that escaped the group with setsid" | 子 netns + setsid 组合不在覆盖内 |
| A5 | :642–644 | "# Kill the whole process tree on timeout" | 标志控制的是 killpg + sweep |
| A6 | :824–825 | "the whole run is one process group" | 后代 setsid 后即离组 |
| A7 | :1036–1039 | `"""Kill the whole process group, then sweep the namespace."""` | sweep 作用域未写明（本 run netns） |
| A8 | :1087–1089 | "a timeout kills the whole tree" | 与 A1 同一错误表述 |
| A9 | :1203–1205 | 错误串 "could not terminate the execution process tree" | 残留检查只看本 run netns |
| A10 | :1302 | "and whole-tree termination on timeout" | 用户可见的保证摘要，GPT R6 点名 |

另已检查、不改：R6 :577 "the whole /home tree" 指文件系统路径，与进程树无关。

**Worker A 并发改动（重要）**：本 patch 写成时 A 已把该文件改写为 PID-namespace 机制（当前 SHA `52c9bab3…`、62,555 B、1,452 行，mtime 2026-11-29 10:03:24 UTC；`test_recovery.py` 亦在改动中，当前 SHA `e192961a…`、69,756 B，mtime 10:06:28 UTC）。§A 中 A1、A2、A4、A8、A10 已被 A 的改写取代；A3、A5 首行、A6、A7 首行、A9 原文未动；A 的新文本又引入 2 处 whole-tree 表述（现 :1194、:1421）。对账表与应用时条目见 `verifiers_wording_patch.md` §B（B1–B7）。应用 patch 前必须按 §B 重新对账行号。

## 3. 检查 20 的设计（`w11_status_consistent_with_evidence`）

### 3.1 结构：现行 section 切分（旧检查 18 的病根）

旧检查 18 对整个 `release_decision.md` 做固定文字匹配（`"三项均已实现" in decision_text`），分不清历史记录与当前主张——R5 历史行保留后它仍会通过。检查 20 与新版检查 18 共用辅助函数：

```python
_current_decision_text(decision_text)
# = text[: "## R5 更新"] + text["## 决定" :]
# 即 R7 一节 + “决定”及之后；R3/R4/R5 更新章节为历史记录，排除在外。
# 任一标题缺失 → 返回 None → 检查失败（fail-closed）。
```

### 3.2 检查 20 的断言链（按顺序，任一失败即 FAIL）

| 步 | 断言 | fail-closed 点 |
|---|---|---|
| 1 | 证据文件 `artifacts/R7/p1_r6_01_fix.md` 存在（缺失 → `evidence_text is None` → FAIL） | 证据缺失不得跳过 |
| 2 | 证据中恰好一个标记行，逐字为 `P1-R6-01 PATH: (a)` 或 `P1-R6-01 PATH: (b)`（0 个或 2 个 → FAIL） | 标记缺失 / 歧义 |
| 3 | 证据中有非空 `P1-R6-01 OUTCOME: ...` 行（缺失 / 为空 → FAIL） | 只有路径、没有结果说明 |
| 4 | `release_decision.md` 含 `## R7 更新`，现行 section 含 `P1-R6-01`、`W11 全部执行安全性质 NOT CLOSED`、`子 netns` | 状态声明缺失 |
| 5 | 现行 section 含全部三项保留限制：`/tmp 外部工作树可读`、`/etc/crontab 未行使`、`degraded 宿主拒绝全部验证` | 限制被悄悄删掉 |
| 6 | 现行 section 不含过时表述：`三项均已实现`、`不再为发行阻断`、`进程树整体终止`、`超时终止整个进程树`、`三项已关闭` | 旧承诺复活 |
| 7a | 路径 (a)：现行 section 不含撤回表述（`撤回进程树完整终止的承诺` / `撤回进程树整体终止的承诺` / `不再承诺进程树完整终止` / `不再承诺进程树整体终止`），且含 `覆盖全部后代进程` | (a) 不得出现撤回；须有全后代机制表述 |
| 7b | 路径 (b)：现行 section 含至少一条撤回表述 | (b) 不得出现整体终止承诺（由步骤 6 覆盖） |
| 8 | `verifiers.py` 不含 whole-tree 措辞（大小写不敏感，空白折叠后匹配）：`whole process tree`、`whole-tree termination`、`whole-tree`、`kills the whole tree`、`kill the whole process tree` | 代码说明与证据不一致 |

### 3.3 两个有意的“不禁”项（设计决定，防误判）

1. **不用裸 `cgroup` 作 (a) 信号**：`release_decision.md` 现行 section 本就含 "无 seccomp/cgroups"（该句自 R5 沿用），裸 `cgroup` 子串匹配恒为真，无判别力。(a) 的信号改用 `覆盖全部后代进程`（该短语在填入 (a) 版表述前全文件 0 命中）。
2. **不禁 `process-tree termination` / `_terminate_process_tree`**：它们命名的是 killpg + sweep 机制本身，其作用域由措辞 patch 重新界定；只有 "whole" 类宣称被禁。标识符重命名由 Worker A 在机制定稿时决定（见 patch §C）。

### 3.4 反引号鲁棒性（fixture 抓到的真问题）

首版实现曾要求保留限制逐字匹配；fixture 测试失败揭示：`release_decision.md` 初版把限制写成 `` `/tmp` 外部工作树可读 ``，反引号隔断了 `/tmp 外部工作树可读` 子串。修复为双保险：(i) 检查在匹配前去掉反引号（反引号是格式，不是内容）；(ii) `release_decision.md` 的 R7 一节与 §1.4 条目改用裸路径写法，使限制短语可被 plain grep 直接命中。另加回归测试 `test_backticked_limitations_still_pass`。

### 3.5 检查 20 不是固定文字匹配的证据

它同时读三个文件（证据文件、release_decision.md、verifiers.py），并把证据的路径标记与决策文件的表述做**交叉一致性**判断：同一份决策文件，证据为 (a) 时通过、证据为 (b) 时失败（反之亦然），见 §6.1 的 fixture 测试 `test_path_a_with_withdrawal_wording_fails` / `test_path_b_with_whole_tree_promise_fails`。

## 4. 检查 18 的修订（与新增检查 20 同属本轮，不得遗漏）

旧检查 18（`negative_examples_and_w11_status`）断言 `"三项均已实现" in decision_text`——即**要求**过时表述存在于文件某处。保留它，检查 18 会在 R5 历史行保留的情况下继续通过，且与 §1 的更正直接冲突（它把旧表述当作通过条件）。本轮把它改为现行-section 断言：

- 保留：`10/10 通过` 在、`9/9 通过` 不在、`网络命名空间隔离已实现` 在、`文件访问` / `资源限制` / `进程树` 在、`仍待补` 不在、`w11_execution_safety.md` 在。
- 改为：`## R7 更新` 在；现行 section 含 `W11 全部执行安全性质 NOT CLOSED` 与 `子 netns`；过时短语表（`W11_CURRENT_FORBIDDEN`，同 §3.2 步骤 6）在现行 section 中 0 命中。
- 检查名不变（`negative_examples_and_w11_status`）；docstring 第 9 条同步改写；检查 19 不动。

## 5. (a)/(b) 两种 `release_decision.md` 表述（待 follow-up 选定一版填入）

填入位置（两处须同一次 follow-up 一起改）：(i) R7 一节的占位段落（替换 `[待填：…]` 整块，保留 `P1-R6-01 W11 结果` 标题行）；(ii) “决定”一节 W11 段落中 "P1-R6-01 的最终处置待 Worker A 证据落地后填入（见 R7 更新占位段落）。" 一句。**不得只填一处**。两版均已按检查 20 的触发短语核对过（见每版末尾的核对行）。

### 5.1 (a) 版——机制已建立（Worker A 落地 PID namespace 或 cgroup 终止机制时用）

R7 占位处填入：

> `**P1-R6-01 W11 结果（路径 (a)，已关闭）**：已建立覆盖全部后代进程的 PID namespace 或 cgroup 终止机制（证据 `artifacts/R7/p1_r6_01_fix.md`）：nested-netns + setsid 回归测试证明 run 正常结束与超时后均无残留；原 R5 的 killpg + 本 run netns sweep 表述不再作为进程终止的保证依据。W11 进程终止项以该机制与回归测试为准；W11 整体状态待 R7 终审裁定。`

“决定”一节替换句：

> `P1-R6-01 已按路径 (a) 关闭：覆盖全部后代进程的 PID namespace 或 cgroup 终止机制已建立并经 nested-netns + setsid 回归测试验证（见 R7 更新）；W11 整体状态待 R7 终审裁定。`

检查 20 核对（(a)）：含 `覆盖全部后代进程` ✓；撤回表述 0 条 ✓；过时短语表 0 条 ✓（"三项已关闭" 未出现；"已按路径 (a) 关闭" 不含 "三项已关闭"）。注意：(a) 版**不**写 "W11 已关闭"——P1-R6-01 机制关闭不等于 W11 整体关闭，后者待 R7 终审裁定；`W11 全部执行安全性质 NOT CLOSED` 一句保留在 R7 一节与“决定”一节原处不动。

### 5.2 (b) 版——正式撤回（Worker A 决定不提供该保证时用）

R7 占位处填入：

> `**P1-R6-01 W11 结果（路径 (b)，正式撤回）**：正式撤回进程树完整终止的承诺——本实现不保证覆盖全部后代进程；子 netns 后代进程可在 run 结束后存活（R6 `test_sub_netns_escape_survives_sweep` 实测）；安全合同、用户可见限制与验收结论已同步改为该边界（证据 `artifacts/R7/p1_r6_01_fix.md`）。P1-R6-01 按路径 (b) 记录为已知限制，待 R7 终审接受该边界。`

“决定”一节替换句：

> `P1-R6-01 已按路径 (b) 处置：正式撤回进程树完整终止的承诺，子 netns 残留记录为已知限制（见 R7 更新）；W11 整体状态待 R7 终审裁定。`

检查 20 核对（(b)）：含撤回表述 `撤回进程树完整终止的承诺` ✓；过时短语表 0 条 ✓（"进程树完整终止" 不等于 "进程树整体终止"；"待 R7 终审接受该边界" 不是 "不再为发行阻断"）。(b) 版同样不写 "W11 已关闭"。

## 6. 测试与验证结果（本轮实测）

### 6.1 检查 20 的 fixture 测试（新增 12 个，全部通过）

`relaypatch/tests/test_report.py` 新增 `TestR7Check20`（12 个测试），用临时 fixture 文件构造证据文件与 release_decision.md 的组合；辅助函数 `check_w11_status_consistent_with_evidence` 由 `importlib` 从 `artifacts/W13/validate_report.py` 加载（该文件是脚本而非包模块）：

| # | 测试 | 结果 |
|---|---|---|
| 1 | `test_path_a_consistent_passes` | OK |
| 2 | `test_path_b_consistent_passes` | OK |
| 3 | `test_missing_evidence_fails`（证据 `None` → FAIL） | OK |
| 4 | `test_missing_path_marker_fails`（只有 OUTCOME，无 PATH） | OK |
| 5 | `test_missing_outcome_fails`（只有 PATH，无 OUTCOME） | OK |
| 6 | `test_ambiguous_path_markers_fail`（(a)(b) 双标记） | OK |
| 7 | `test_path_a_with_withdrawal_wording_fails`（证据 (a) + 撤回表述） | OK |
| 8 | `test_path_b_with_whole_tree_promise_fails`（证据 (b) + 现行 section 含 "进程树整体终止"） | OK |
| 9 | `test_verifiers_with_old_wording_fails`（verifiers 含 whole-tree 表述） | OK |
| 10 | `test_missing_retained_limitation_fails`（删 `/etc/crontab 未行使`） | OK |
| 11 | `test_backticked_limitations_still_pass`（反引号写法仍匹配，见 §3.4） | OK |
| 12 | `test_history_stale_wording_is_ignored`（R5 历史块含 "三项均已实现" 但现行 section 切分排除它） | OK |

```bash
cd relaypatch && python3 -m unittest tests.test_report.TestR7Check20 -v
# Ran 12 tests, OK
cd relaypatch && python3 -m unittest tests.test_report
# Ran 22 tests, OK
```

### 6.2 验证器（真实文件）

```bash
python3 artifacts/W13/validate_report.py
# 19/20 通过；唯一 FAIL：
# FAIL w11_status_consistent_with_evidence — evidence file artifacts/R7/p1_r6_01_fix.md missing
```

- 检查 18（修订后）PASS：`core negative cases 10/10; W11 NOT CLOSED (R7): sub-netns descendants survive the sweep; outdated 'all three implemented' wording absent from current sections`。
- 检查 19 PASS（费用组成未动）。
- 检查 20 FAIL 的原因**只有**证据文件缺失（fail-closed 设计值）。即使证据文件此刻落地，检查 20 仍会在另外两腿上失败：(i) `release_decision.md` 占位段落尚未填入 (a)/(b) 表述（无 `覆盖全部后代进程`、无撤回表述）；(ii) 现行 `verifiers.py` 仍含 3 处禁用短语（现 :671、:1194、:1421，见 patch §B）。三者补齐后复核，方可达 20/20。**本轮不谎称已达 20/20。**

### 6.3 全量套件（实测，非全绿——原因在 Worker A 的文件，不在本轮归属内）

```bash
cd relaypatch && python3 -m unittest discover -s tests
# Ran 296 tests, FAILED (failures=2, errors=1, skipped=1)
```

296 = 284（R6 基线）+ 12（本轮新增）。失败的 3 项全部在 `test_recovery.py` 的 `ExecutionSafetyTests`（Worker A 的文件，本轮未碰）：

- `test_detached_daemon_does_not_outlive_completed_run`（FAIL：`stragglers_killed` 0）
- `test_sub_netns_escape_survives_sweep`（FAIL：子 netns 孙进程未存活）
- `test_process_limit_blocks_fork_bomb`（ERROR：`unshare: fork failed: Resource temporarily unavailable`）

判定为环境/并发原因，非本轮回归，证据有三：(i) 本轮未改 `verifiers.py` 与 `test_recovery.py`（见 §8）；(ii) 单独重跑 `ExecutionSafetyTests` 时失败项每次不同（第二次：`test_sub_netns_escape_survives_sweep` ERROR + `test_timeout_kills_process_tree` FAIL），是典型时序/资源抖动；(iii) 当时 VM 空闲内存仅约 165 MB（`free -m` 实测，total 7,934 MB），且 Worker A 正在改动这两个文件（§2 末尾的 mtime）。`test_report.py` 本身 22/22 全绿。待 A 定稿 + 内存回落后重跑全量套件复核。

## 7. 剩余局限（必须如实说明）

1. **检查 20 尚未用真实文件跑通过**：Worker A 证据文件未落地、占位段落未填、现行 `verifiers.py` 仍含 3 处禁用短语（§6.2）。三者补齐后须重跑验证器复核 20/20。
2. **(a)/(b) 路径未定**：本轮未猜 A 的路径；§5 两版表述已写好，待协调员 follow-up 选定一版填入（两处同改，见 §5 开头）。
3. **措辞 patch 未应用**：`verifiers_wording_patch.md` 只是 patch 文件；`verifiers.py` 本体未动（A 的文件）。应用时须按 patch §B 重新对账行号——A 已改写该文件，§A 的 R6 行号已有 5 项过期。
4. **Worker A 的机制未定稿**：A 的 PID-namespace 实现进行中，`ExecutionSafetyTests` 在本轮实测中抖动失败（§6.3）。本轮所有关于 (a) 机制的表述均以 A 的证据文件为准，不作独立断言。
5. **本轮只修 P2-R6-02**：P1-R6-01（子 netns 进程残留）本身不在本轮任务内；live3 仍 INCONCLUSIVE；R6 终审 FAIL，不批准公开发行。

## 8. 文件改动对照与哈希（本轮终态实测）

| 文件 | 大小 (B) | SHA-256 |
|---|---|---|
| `artifacts/W14/release_decision.md` | 20,689 | `6bf7d390ed7c0a323e4809ad8b36546aa655badb597c0f353ad38178cb137292` |
| `artifacts/W13/validate_report.py` | 25,471 | `e18740615e7250bede0ed950ac812f4b9a5f568ca0922588d74e2ae662c97186` |
| `relaypatch/tests/test_report.py` | 26,220 | `9477bbf97e155f041ce4347bb4f5e83a13c4564fedbfe4d043e053e01dfc8bdd` |
| `artifacts/R7/verifiers_wording_patch.md`（新） | 18,368 | `c6dad3a4a843bb36c05164b0c36dfc20ca46779554b9eed2e557806c12940bc3` |
| `artifacts/R7/p2_r6_02_fix.md`（本文件，新） | 见本轮汇报 | 不自引 SHA-256（自指失效）；大小与 SHA-256 见本轮汇报 |
| `artifacts/W13/report_validation.json`（验证器运行写入，20 项检查，19 通过 1 失败） | 2,990 | `94379cc29013cf22d8e630211aaf733c154467a2243f8646bace3bc0632cc276` |

未改动（按任务归属与硬约束）：

- 根 `MANIFEST.sha256`：未重写、未动（SHA `d03676156393ae2829108402209f328672046ca079a685bd9b3da087c6a58645`，改动前后一致）。
- `artifacts/W12/results/live3_run.json`：未动（SHA `2c47f9b3ae4937cac25ff5290c355d86798423ae7009026e10b93ee8bf5409aa`，改动前后一致）。
- `artifacts/W12/make_live3_results.py`：未动（SHA `77f48658d4e42651a8f7e2e6be97cab5d2dac0f5947c06918a0525094e14a180`，改动前后一致）。
- `relaypatch/relaypatch/verification/verifiers.py`：**Worker B 未改**。但 Worker A 在本轮并行改动：本轮开始时 SHA `25e0e21c…`（56,251 B），本轮结束时 SHA `52c9bab3…`（62,555 B）。变化来自 A，不是 B。
- `relaypatch/tests/test_recovery.py`：**Worker B 未改**。同上，A 并行改动：本轮开始时 SHA `1b22ab14…`（64,463 B），本轮结束时 SHA `002b6e36…`（69,263 B，A 在本轮结束时仍在改动该文件，SHA 可能继续变）。
- 未碰：`~/MEMORY.md`、wheel、`tasks/progress.json`、`tasks/NEXT_ACTION.md`、`review_package.md`、`live3.md`、其他 artifacts。

## 9. 收尾（follow-up，路径 (a) 落地，2026-11-29 ~10:2x GMT）

Worker A 已落地路径 **(a)**（PID namespace）。本节记录收尾三件事：占位填入、措辞 patch 应用、复核结果。

### 9.1 Worker A 证据核对（收尾前实测）

- `artifacts/R7/p1_r6_01_fix.md`：18,534 B，SHA-256 `63d3ea02922dc0acf16ba3c56eb47984127b34f842492bf6c401ab01054b4eb9`（与协调员给出的值一致）。
- 标记行（逐字）：`:8` `P1-R6-01 PATH: (a)`；`:9` `P1-R6-01 OUTCOME: PID namespace kills all descendants on PID 1 exit; verified normal + timeout`。
- 机制：launcher 在 `unshare -p -f` 后作新 PID namespace 的 PID 1，PID 1 退出时内核杀掉 namespace 内全部后代；**cgroup 实测后未用**（`memory.max` 缺失、non-root 创建 EPERM，见该文件 §2.2）。
- `## Remaining limitations` 一节共 9 项：(1) /tmp 工作树外仍不遮盖；(2) 具名路径遮盖非完整文件系统（20 目标）；(3) 无 seccomp、无 cgroup（cgroup 实测后未用）；(4) NPROC 按 uid 全宿主计线程数，沙箱自身需两次 fork，宿主线程数近上限时 run 无法启动（setup 拒绝）；(5) 超时路径 `stragglers_killed` 计时依赖（仅无残留断言有意义）；(6) degraded 宿主仍拒绝全部验证；(7) /etc/crontab 遮盖本机仍未行使；(8) PID-namespace 保证按 run 计，非按宿主计；(9) launcher 为每 run 多一个 Python 进程。

### 9.2 占位填入（release_decision.md，两处 + 三处一致性更新）

填入前核对：`release_decision.md` 仍为本轮终态（SHA `6bf7d390…`）；占位标记在现 :7（`<!-- P1-R6-01-PLACEHOLDER: PATH PENDING — DO NOT FILL BY GUESSING -->`）。

**(i) R7 一节占位段落（现 :7，替换原占位标题行 + `[待填…]` 行）**：

> `- **P1-R6-01 W11 结果（路径 (a)，已关闭）**：已建立覆盖全部后代进程的 PID namespace 终止机制（证据 `artifacts/R7/p1_r6_01_fix.md`）：nested-netns + setsid 回归测试证明 run 正常结束与超时后均无残留；原 R5 的 killpg + 本 run netns sweep 表述不再作为进程终止的保证依据。W11 进程终止项以该机制与回归测试为准；W11 整体状态待 R7 终审裁定。`

**(ii) “决定”一节替换句（现 :55 内）**：

> `P1-R6-01 已按路径 (a) 关闭：覆盖全部后代进程的 PID namespace 终止机制已建立并经 nested-netns + setsid 回归测试验证（见 R7 更新）；W11 整体状态待 R7 终审裁定。`

**与 §5 草稿的一处有意偏差**：§5 (a) 版写的是 "PID namespace 或 cgroup 终止机制"；填入时改为只写 "PID namespace"，因为 A 实测后未用 cgroup（§9.1），写 "或 cgroup" 会暗示 cgroup 可能是该机制，与实测不符。检查 20 的触发短语不受影响（"覆盖全部后代进程" 保留；撤回表述 0 条）。

**三处一致性更新（填入时一并改，否则文档自相矛盾）**：

- R7 一节 W11 更正 bullet（现 :6）："进程树终止仅在以下边界内成立" → "进程树终止在 R6 时仅在以下边界内成立"；"关闭该缺口需要另一类终止机制，不是 sweep 调整。" → "该缺口已按路径 (a) 以 PID namespace 机制关闭（见下条）；R6 的实测记录保留为该缺口的发现证据。"
- “决定”一节 W11 段落（现 :55）：同上 historicize R6 边界描述，并补一句 "(a) 落地后，进程树终止现由 PID namespace 机制提供：launcher 在 `unshare -p -f` 后作新 PID namespace 的 PID 1，PID 1 退出时内核杀掉 namespace 内全部后代，包括进入子 netns 并 setsid 的后代（nested-netns + setsid 回归测试证明 run 正常结束与超时后均无残留；证据 `artifacts/R7/p1_r6_01_fix.md`）；netns sweep 保留为同 netns 残留的备份。"
- 新增一 bullet（现 :8，R7 一节“保留限制”之后）："**P1-R6-01 落地后的保留限制（Worker A 证据 `artifacts/R7/p1_r6_01_fix.md` §Remaining limitations，9 项，摘要）**"，逐项摘要 §9.1 的 9 项（含 cgroup 实测后未用、NPROC 两次 fork、stragglers_killed 计时依赖、保证按 run 计、launcher 多一个进程）。
- “本轮改动” bullet（现 :11）："verifiers.py 措辞改动见 patch（本轮只写 patch，不直接改该文件）" → "（收尾时已按 §B 全部应用，见 §9）"。

填入后核对：`PLACEHOLDER` / `待填` / `占位` / `最终处置待 Worker A` 全文件 0 命中；"覆盖全部后代进程" 2 命中（:7、:55）；"撤回进程树" 0 命中。

### 9.3 措辞 patch 应用（verifiers.py，逐项最终处置）

应用前核对：`verifiers.py` 仍为 A 的终态（SHA `52c9bab3…`，62,555 B，1,452 行）；§B 的 7 项旧文本在新位置逐字存在（逐项 grep 核对，见下表）；无测试断言 B6 docstring、B7 错误串、B5 docstring 全文（grep：`relaypatch/tests/` 内 0 命中；仅 `test_recovery.py:221` 注释与 `test_report.py` 的检查-20 fixture 字符串含相关表述，前者为范围外残留，后者为有意的测试数据）。

| patch 项 | 位置（应用前行） | 最终处置 |
|---|---|---|
| A1 模块 docstring | R6 :24–25 | **已由 A 覆盖**：A 改写为 PID-namespace 表述，未应用 |
| A2 模块 docstring | R6 :33–34 | **已由 A 覆盖**：A 改写为 "the kernel kills them when the run's PID 1 exits"，未应用 |
| A3 sitecustomize → B4 | 现 :96–101 | **已应用**（(a) 口径，见下注） |
| A4 注释块 | R6 :619–625 | **已由 A 覆盖**：A 改写为 PID-namespace 注释块（现 :625–654），未应用 |
| A5 → B1 | 现 :671 | **已应用**：首行 "Kill the whole process tree" → "Kill the run's process group" |
| A6 → B5 | 现 :904–905 | **已应用**：(a) 口径（见 patch §B B5） |
| A7 → B6 | 现 :1116 | **已应用**：首行 "Kill the whole process group" → "Kill the run's process group, then sweep the run's own network namespace" |
| A8 → B2 | 现 :1194 | **已应用**："kills the whole tree" → "kills every process in the run's PID namespace" |
| A9 → B7 | 现 :1321–1323 | **已应用**：错误串 "could not terminate the execution process tree" → "could not terminate the run" |
| A10 → B3 | 现 :1421 | **已应用**："whole-tree termination" → "PID-namespace termination" |

**B4 的一处应用时修正**：patch §B 原写 "旧文本与新文本同 §A 的 A3"，但 §A A3 的新文本含 "(which likewise has no interfaces; either way it may outlive the run — see _run_restricted)"，该句在路径 (a) 下已不成立（PID 1 退出时内核杀死 namespace 内全部后代）。应用时改用 (a) 口径："stays inside the run's PID namespace (and inside the network namespace the host side puts the whole run in, or in a nested network namespace it creates itself, which likewise has no interfaces), so escaping the Python layer no longer buys network access, and the kernel kills it when the run's PID 1 exits." patch 文件 §B 的 B4 条目已同步更正。

应用后核对：`grep -i "whole process tree\|whole-tree\|kills the whole tree\|kill the whole process tree" relaypatch/relaypatch/verification/verifiers.py` 0 命中；diff 仅 7 处措辞改动（B1、B2、B3、B4、B5、B6、B7），无机制代码改动；`py_compile` 通过。`verifiers.py` 应用后：62,877 B，1,457 行，SHA-256 `4643abb10994a25a7fe1b3b5b09ca6942ba274d270fd0ec6db41b8d21eb585b2`（应用前 62,555 B / 1,452 行 / `52c9bab3…`；+322 B，+5 行）。

### 9.4 复核结果（收尾实测）

```bash
python3 artifacts/W13/validate_report.py
# 20/20 通过，ALL CHECKS PASSED，exit 0
# 检查 20：PASS w11_status_consistent_with_evidence —
#   P1-R6-01 path (a) consistent; outcome: PID namespace kills all descendants
#   on PID 1 exit; verified normal + timeout
```

```bash
cd relaypatch && python3 -m unittest discover -s tests
# Ran 297 tests, OK (skipped=1)
cd relaypatch && python3 -m unittest tests.test_recovery.ExecutionSafetyTests
# Ran 18 tests, OK
```

- 验证器 **20/20**：检查 20 此时以真实证据文件通过（路径 (a) 一致）；检查 18、19 亦通过。`report_validation.json` 随运行写入（3,053 B，SHA `4364dcc9…`）。
- 全量套件 **Ran 297，OK（skipped=1）**，与 A 落地时的基线一致；`ExecutionSafetyTests` **18/18**。上轮 §6.3 的 3 项抖动失败已消失（当时 VM 空闲内存仅约 165 MB 且 A 正在改动文件；本次空闲约 322 MB，A 的文件已定稿）。
- 注意：复核期间一次误操作——在交接根目录（而非 `relaypatch/`）跑 `tests.test_recovery.ExecutionSafetyTests` 得 1 error，系工作目录错误，非产品失败；在正确目录重跑即 18/18 OK。

### 9.5 收尾终态文件表（实测）

| 文件 | 大小 (B) | SHA-256 |
|---|---|---|
| `artifacts/W14/release_decision.md` | 22,231 | `7fdb8af7be6c1becaab4f433d17d38051eb90e0242edb18fd1c2c5fb0ee7e261` |
| `relaypatch/relaypatch/verification/verifiers.py` | 62,877 | `4643abb10994a25a7fe1b3b5b09ca6942ba274d270fd0ec6db41b8d21eb585b2` |
| `artifacts/R7/verifiers_wording_patch.md`（§B B4 已更正） | 19,378 | `f5281afd916b8b27b1e56a66941917f2cf26dc62f293bd1a084c1e6370b107db` |
| `artifacts/W13/validate_report.py`（收尾未改） | 25,471 | `e18740615e7250bede0ed950ac812f4b9a5f568ca0922588d74e2ae662c97186` |
| `relaypatch/tests/test_report.py`（收尾未改） | 26,220 | `9477bbf97e155f041ce4347bb4f5e83a13c4564fedbfe4d043e053e01dfc8bdd` |
| `artifacts/R7/p2_r6_02_fix.md`（本文件，§9 为本次追加） | 见本轮汇报 | 不自引（自指失效），见本轮汇报 |
| `artifacts/R7/p1_r6_01_fix.md`（Worker A，未动） | 18,534 | `63d3ea02922dc0acf16ba3c56eb47984127b34f842492bf6c401ab01054b4eb9` |

未改动（收尾复核）：根 `MANIFEST.sha256`（`d0367615…`）、`artifacts/W12/results/live3_run.json`（`2c47f9b3…`）、`artifacts/W12/make_live3_results.py`（`77f48658…`）均与本轮开始时一致。

### 9.6 剩余局限（收尾后）

1. **W11 整体仍 NOT CLOSED**：P1-R6-01 已按路径 (a) 关闭（机制 + 回归测试），但 W11 全部执行安全性质是否关闭，待 R7 终审裁定；`release_decision.md` 仍写 NOT CLOSED，live3 仍 INCONCLUSIVE。
2. **`test_recovery.py:221` 注释仍含 whole-tree 表述**：Worker A 的文件，本轮按归属未碰；A 定稿测试文件时应同步改写。
3. **检查 20 的 (a) 信号仍是措辞级**：它核对的是决策文件是否写出 `覆盖全部后代进程`，机制本身的正确性由 A 的证据与回归测试证明，不由检查 20 证明。
4. **本轮只收 P2-R6-02 的尾**：R7 终审本身（新对话第 2 轮）尚未发送，不在本轮任务内。
