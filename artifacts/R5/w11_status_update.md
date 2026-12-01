# R5 W11 状态同步更新（2026-11-29，工作员 WF）

## 背景

工作员 WCD 在修复 P2-R4-01 (c) 时，把 `artifacts/W14/release_decision.md`
的 W11 状态写成“网络命名空间隔离已实现、资源与文件系统限制仍待补”，
因为当时 WB 还没完成；同时 `artifacts/W13/validate_report.py` 的新检查
`negative_examples_and_w11_status` 按该状态断言（要求“仍待补”在场）。

WB 已完成全部三项，证据 `artifacts/R5/w11_execution_safety.md`
（2026-11-29，离线，零模型调用）：文件访问 mount cover、资源限制
CPU 120 s / 地址空间 2 GiB / 进程数 256 / 文件描述符 256、超时终止整个
进程树，均已实测；措辞为 GPT 定性“具有内核网络隔离的受限执行环境”
（GPT R4 §3.3）；剩余局限：具名路径遮盖非完整文件系统、非 root
degraded 档只有网络隔离、无 seccomp/cgroups。

本文件记录本次同步更新的改动前后对照。旧文在此逐字保留，以备追溯；
各 living 文档的旧文已被新文取代。

## 依据（WB 证据章节号）

| 三项 | 证据章节 | 实测要点 |
|---|---|---|
| 文件访问限制（mount cover） | `w11_execution_safety.md` §1.1–§1.2 | `/home`、`/root`、`/etc/ssh` 盖空 tmpfs，`/etc/shadow`、`/etc/gshadow` 绑 `/dev/null`；生产探针：`/home` canary 不可见、`$HOME/.ssh/id_ed25519` 不可见、`~/workspace/user/files/` 不可见、`/etc/shadow` 读为空（size 0）、工作树文件仍可读 |
| 资源限制 | §2.1–§2.5 | CPU 120 s（忙循环被 SIGKILL，exit −9，`timed_out` false）、地址空间 2 GiB（3 GiB 分配报 MemoryError）、进程数 256（fork 在 216 子进程后 EAGAIN errno 11）、文件描述符 256（open 在 253 次后 EMFILE errno 24） |
| 进程树终止 | §3.1–§3.3 | setsid + killpg(SIGKILL) + netns sweep；超时 2 s 杀死含 setsid 逃逸在内的两孙进程；已完成运行的分离守护进程亦被清除（`stragglers_killed >= 1`） |
| 定性措辞 | 术语节 + §5 | GPT R4 §3.3 定性“具有内核网络隔离的受限执行环境”，不是完整操作系统沙箱 |
| 剩余局限 | §5 | ① 具名路径遮盖非完整文件系统（`/tmp` 未遮盖）；② 非 root degraded 档只有网络隔离（§1.3、§4.2 实测 canary 可读）；③ 无 seccomp/cgroups；另 NPROC 为 host-wide per uid（§2.6） |
| 回归 | §6.1–§6.3 | 11 个新测试全过；全量套件 Ran 276 OK (skipped=1)；变异检查 4 组 mutation 均按预期失败 |

## 1. 改动前后对照表

### 1.1 `artifacts/W14/release_decision.md`（仅 W11 状态句）

**（a）顶部 R5 一节 W11 状态句（第 8 行）**

- 旧文：
  > 网络命名空间隔离已实现（R4，`unshare -U -r -n`，网络逃逸子问题已关闭）；**文件访问、资源限制、进程树终止三项仍待补**——本轮磁盘上未见 WB 完成证据（R4 `artifacts/R4/w11_sandbox.md` 仍写三项未实现），不得提前写成已完成。W11 完整执行安全合同仍为发行阻断。
- 新文：
  > 网络命名空间隔离已实现（R4，`unshare -U -r -n`，网络逃逸子问题已关闭）；**文件访问限制、资源限制、进程树终止三项均已实现**（WB，证据 `artifacts/R5/w11_execution_safety.md`）：文件访问为 mount cover（`/home`、`/root`、`/etc/ssh` 盖空 tmpfs，`/etc/shadow`、`/etc/gshadow` 绑 `/dev/null`；§1.2 实测：`/home` canary 不可见、`$HOME/.ssh/id_ed25519` 不可见、`/etc/shadow` 读为空、工作树文件仍可读）；资源限制为 CPU 120 s、地址空间 2 GiB、进程数 256、文件描述符 256（§2.2–§2.5 实测：忙循环在 120 s CPU 上限被 SIGKILL、3 GiB 分配报 MemoryError、fork 在 216 子进程后 EAGAIN、open 在 253 次后 EMFILE）；超时终止整个进程树（setsid + killpg + netns sweep；§3.2–§3.3 实测：超时与已完成运行的分离守护进程均被清除）。按 GPT R4 §3.3 定性，本实现为“具有内核网络隔离的受限执行环境”，不是完整操作系统沙箱。剩余局限如实保留：具名路径遮盖非完整文件系统（`/tmp` 未遮盖）、非 root degraded 档只有网络隔离、无 seccomp/cgroups（该文件 §5）。R4 清单第 2 项（W11）就此关闭；整体发行仍待 R5 终审（无新发行候选、不上传）。

**（b）“决定（R4 改写）”一节 W11 句（第 45 行）**

- 旧文：
  > **W11 安全合同仍为发行阻断**（R3 §8；R4 清单第 2 项，R5 未完成）：网络命名空间隔离已实现（R4，`unshare -U -r -n`；网络逃逸子问题 P1-R2-03_NETWORK_ESCAPE 已关闭），但文件访问限制、资源限制（CPU/内存/进程数/文件描述符）、进程树整体终止三项仍待补——R5 本轮磁盘上未见 WB 完成证据，不得提前写成已完成。本文件不宣称 W11 已完成。
- 新文：
  > **W11 安全合同三项已实现，不再为发行阻断**（R3 §8；R4 清单第 2 项，R5 WB 已关闭）：网络命名空间隔离已实现（R4，`unshare -U -r -n`；网络逃逸子问题 P1-R2-03_NETWORK_ESCAPE 已关闭）；文件访问限制（mount cover，证据 §1）、资源限制（CPU 120 s / 地址空间 2 GiB / 进程数 256 / 文件描述符 256，证据 §2）、进程树整体终止（setsid + killpg + netns sweep，证据 §3）三项均已实现并实测，证据 `artifacts/R5/w11_execution_safety.md`。按 GPT R4 §3.3 定性，本实现为“具有内核网络隔离的受限执行环境”，不是完整操作系统沙箱。剩余局限：具名路径遮盖非完整文件系统（`/tmp` 未遮盖）、非 root degraded 档只有网络隔离、无 seccomp/cgroups（该文件 §5）。整体发行仍待 R5 终审。

**（c）“局限与待办”R4 返工清单句内片段（第 78 行）**

- 旧文：`W11 安全阻断 OPEN`
- 新文：`W11 安全阻断已关闭（R5 WB 三项已实现，见 `artifacts/R5/w11_execution_safety.md`）`
- 说明：句内其余内容（R3 终审 FAIL、R4 返工清单其余 6 项、不上传规则）一字未动。

**（d）“局限与待办”W11 条（第 83 行）**

- 旧文：
  > W11 安全合同未满足，仍为发行阻断（R5：网络命名空间隔离已实现；文件访问、资源限制、进程树终止三项仍待补，本轮磁盘上未见 WB 完成证据）。
- 新文：
  > W11 安全合同三项已实现（R5 WB：网络命名空间隔离 + 文件访问 mount cover + 资源限制 CPU 120 s / 地址空间 2 GiB / 进程数 256 / 文件描述符 256 + 进程树终止；证据 `artifacts/R5/w11_execution_safety.md`），不再为发行阻断；剩余局限：具名路径遮盖非完整文件系统、非 root degraded 档只有网络隔离、无 seccomp/cgroups。整体发行仍待 R5 终审。

**未动的数字与规则：** 本文件其余数字（费用 R5 口径三组上界、wheel 103,662 B 与 sha `a0c54013…`、核心负例 10/10 等）一字未动；“当前状态：待 R5”“不重建 wheel”“GitHub 上传只在明确的 `FINAL_VERDICT: PASS` 时进行”均未动。

### 1.2 `artifacts/W13/validate_report.py`（仅检查 9 的期望与文档）

**（a）文件头文档第 9 项（原约第 39–41 行）**

- 旧文：
  > 9. (R5, P2-R4-01 (c)) release_decision.md records the core negative cases as 10/10 (not 9/9), and its R5 W11 status states that network namespace isolation is implemented while file access, resource limits, and process-tree termination are still pending (仍待补).
- 新文：
  > 9. (R5, P2-R4-01 (c); W11 sync 2026-11-29) release_decision.md records the core negative cases as 10/10 (not 9/9), and its R5 W11 status states that network namespace isolation, file access (mount cover), resource limits (CPU 120 s / 2 GiB / 256 processes / 256 fds), and process-tree termination are all implemented, citing artifacts/R5/w11_execution_safety.md; the old "still pending" (仍待补) wording appears nowhere in the file.

**（b）检查 `negative_examples_and_w11_status` 本体**

- 旧断言：含“10/10 通过”、不含“9/9 通过”、含“网络命名空间隔离已实现”与“文件访问 / 资源限制 / 进程树 / **仍待补**”；detail 为 “core negative cases 10/10; W11: netns done, file/resource/process-tree still pending”。
- 新断言：含“10/10 通过”、不含“9/9 通过”、含“网络命名空间隔离已实现”与“文件访问 / 资源限制 / 进程树 / **三项均已实现**”、含证据引用 `w11_execution_safety.md`、**不含“仍待补”**；detail 为 “core negative cases 10/10; W11: netns + file cover + resource limits + process-tree kill all implemented”。
- 检查仍覆盖“负例 10/10”与“W11 状态与实际一致”（新状态 = 三项已实现 + 证据引用在场 + 旧“仍待补”不在场）。其余 17 项检查一字未动。

### 1.3 `artifacts/R5/p2_r4_01_fix.md`（按该文件 §3.2 末段指示更新的三处 W11 表述）

**（a）§3.2 引文（原第 80 行）**

- 旧文：同 §1.1(a) 旧文（WCD 写入 release_decision.md 的三处一致文本）。
- 新文：同 §1.1(a) 新文的精简版——三项均已实现（WB，证据 `artifacts/R5/w11_execution_safety.md`：文件访问 mount cover、资源限制 CPU 120 s / 地址空间 2 GiB / 进程数 256 / 文件描述符 256、超时终止整个进程树，均已实测），GPT R4 §3.3 定性“具有内核网络隔离的受限执行环境”，剩余局限具名路径遮盖 / 非 root degraded 档仅网络隔离 / 无 seccomp/cgroups；R4 清单第 2 项（W11）就此关闭；整体发行仍待 R5 终审。引文前加 dated 注：本节首段为 WCD 当轮磁盘核查的历史记录，不改写。
- 同时在 §3.2 末段指示后加 dated 注：该指示已执行（见本文件）。

**（b）§4 检查表第 18 行（原第 92 行）**

- 旧文：`release_decision.md 含“10/10 通过”、不含“9/9 通过”；含“网络命名空间隔离已实现”与“文件访问 / 资源限制 / 进程树 / 仍待补”`
- 新文：`release_decision.md 含“10/10 通过”、不含“9/9 通过”；含“网络命名空间隔离已实现”与“文件访问 / 资源限制 / 进程树 / 三项均已实现”与证据引用 `w11_execution_safety.md`；不含“仍待补”（2026-11-29 W11 同步更新，旧断言“仍待补在场”已取代，见 `artifacts/R5/w11_status_update.md`）`

**（c）§6 R5-5 建议文本（原第 145 行，拟供同步工作员写入 `review_package.md` 的 R5 一节）**

- 旧文（W11 分句）：`W11：网络命名空间隔离已实现，文件访问、资源限制、进程树终止三项仍待补，见 `artifacts/R5/p2_r4_01_fix.md`。`
- 新文（W11 分句）：`W11：网络命名空间隔离、文件访问、资源限制、进程树终止三项均已实现（WB，证据 `artifacts/R5/w11_execution_safety.md`），见 `artifacts/R5/w11_status_update.md`。`
- 说明：该行其余内容（费用分拆、P2 三处已修、“验证器 18/18 通过，全量套件 265 测试通过”为 P2 修复当轮实测记录）未动；`review_package.md` 本身按任务归属未碰，同步工作员按更新后的建议文本写入时自行核对当轮数字。

## 2. 全仓 grep 与未改的残留表述

全仓 grep `仍待补|三项仍|仍未实现`（2026-11-29，排除 build/ 与 .git/）：

| 位置 | 表述 | 处理 |
|---|---|---|
| `artifacts/W14/release_decision.md` 第 5、13 行 | R4 / R3 终审裁决原文引用（“决定性阻断：W11 完整执行安全合同未满足”“W11 安全合同尚未满足”） | **未改**：R4/R3 裁决当时的历史记录，改写即篡改裁决原文 |
| `artifacts/W12/live3.md` 第 145、160 行 | R3 终审 FAIL 记录（决定性阻断三项、R4-02 四问裁决表 W11 FAIL 行） | **未改**：R3 裁决与 R4 记录的历史正文（该文件 R5 一节无 W11 状态句，无 living 表述可改） |
| `artifacts/W12/live3.md` 第 139 行 | R3 隔离修复工作的历史说明 | **未改**：历史记录，非状态句 |
| `artifacts/R4/w11_sandbox.md` | R4 证据：三项未实现 | **未改**：任务明确冻结的历史证据文件 |
| `artifacts/R3/`、`artifacts/R4/` 其余证据 | R3/R4 轮次记录 | **未改**：冻结证据 |
| `artifacts/W01`–`W07` 各 `*.md` “仍未实现（留给后续工作包）”节标题 | 各工作包未实现清单 | **未改**：与 W11 无关 |
| `artifacts/R5/p2_r4_01_fix.md` §3.2 首段 | “WB 终报未见……不得提前写成已完成” | **未改**：WCD 当轮磁盘核查的历史记录（引文与指示已按新状态更新，见 §1.3(a)） |
| `relaypatch/README.md`、`relaypatch/relaypatch/report.py` | 无 W11 表述 | 无可改 |

grep 后确认：`release_decision.md` 全文已无“仍待补”；`validate_report.py` 的“仍待补”仅出现在新检查的注释与文档中（作为“旧措辞不在场”的说明），不在断言期望里。

## 3. 验证结果

（本节数字为本次同步更新后实测，2026-11-29。）

- 验证器：`python3 artifacts/W13/validate_report.py` → **18/18 通过**，exit 0，`ALL CHECKS PASSED`。其中 `negative_examples_and_w11_status` PASS，detail 为 “core negative cases 10/10; W11: netns + file cover + resource limits + process-tree kill all implemented”。
- 全量套件：`cd relaypatch && python3 -m unittest discover -s tests` → **Ran 276 tests in 12.811s，OK (skipped=1)**，exit 0（与 WB 证据 §6.2 一致：265 + 11 = 276）。

## 4. 未改动（按任务归属）

`relaypatch/relaypatch/verification/verifiers.py`、`relaypatch/tests/test_recovery.py`、`relaypatch/relaypatch/report.py`、`artifacts/W13/report.json`、`relaypatch/examples/report.html`、费用文件、 `artifacts/R1/review_package.md`、`tasks/progress.json`、`tasks/NEXT_ACTION.md`、wheel 文件、`artifacts/R4/w11_sandbox.md`、R3/R4 证据、`artifacts/W12/live3_run.json`、`artifacts/W12/make_live3_results.py`。本次工作离线、零模型调用，未重跑 244,980 次实验。
