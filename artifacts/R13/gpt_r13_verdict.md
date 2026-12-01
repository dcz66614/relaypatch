# RelayPatch R13 — GPT 终审裁决原文

- 对话：https://chatgpt.com/g/g-p-6ade5013e8ec8191b55dca46c27772e1-agent-project-automatic/c/6b0c8314-98dc-83ed-846e-89dd9392708e
- 轮次：同一新对话第 3/5 轮（R11 用第 1 轮，R12 用第 2 轮）
- 发送：2026-11-30 16:57 GMT（云端浏览器，factory-reviews profile，GPT-6.2，档位 "6 Extra High"；30 条 Drive 链接逐个点开，29/30 通过——链接 16 package-check.json 的直接链接（文件 ID 1AJFpHUfj87E1RfeKrpx0mYODpY5P_Z_S）两次打开均显示 Page Not Found / 文件不存在；归档文件夹内同名文件可预览）
- 回复完成：2026-11-30 ~17:09 GMT；GPT 工作 11 分 52 秒
- 裁决：FINAL_VERDICT: FAIL（P1-R8-02 仍 OPEN；R13 wheel 仅为 provisional RC；GitHub 公开上传 NOT APPROVED）
- 取回方式：主聊浏览器提取版有两处截断（开头一句尾部、两段复现代码块内容）；完整全文由本侧对话于 2026-11-30 17:16–17:18 GMT 从 factory-reviews profile 的终审对话（tab t1）取回，逐字存档

---

# RelayPatch R13 独立终审

本轮审查对象是 R13，不沿用 R12 的 wheel 或测试结论。

首先，发行候选身份已经独立核实：

文件身份匹配

R13 wheel：168,941 B；SHA-256：0cd6455883ccc677b1d79a9f00145eb5ea27398f084a73f8109bcf5c5c766b9d；ZIP 条目：41；verifiers.py：215,970 B，源码 SHA-256：36d19af7acf8fc69a94052e9c118c4699a8a64cfccd70adc04ac2c512d21c572；test_recovery.py：351,333 B，源码 SHA-256：94b6d9b72a7ac3d5f317eb4300d0f7b97bb89e57f1843722a6e0b08228297809。以上数字来自我实际下载的 Drive 文件及本地 SHA-256 计算，不是直接采信提交消息中的数字。

本轮已经实际读取 R13 修复报告、最终源码、测试源码、前后测试笔录、发行验收报告及核对材料。下面重点审查 R13-02 的 NSpid 深度推断是否足以支持 fail-closed，而不是只检查新增测试是否变绿。

## 一、决定性问题：P1-R8-02 仍未关闭（P1 — 独立复现成立）

我在实际下载的 R13 wheel 中发现一个尚未修复的身份分配漏洞。这次不是单纯质疑测试覆盖率。我直接从 wheel 解包导入生产模块，启动真实 UID 60000 的存活进程，对 /proc/PID/status 注入 EACCES，然后调用生产身份分配函数 _acquire_one_id()。

### 1. 根因：strict 扫描修好了，但实际分配仍使用 best-effort 扫描

R13 源码存在两套扫描：

| 函数 | 错误处理 | 用途 |
| --- | --- | --- |
| _live_ids_in_proc_strict() | 单条目读取失败返回 None | 租约 stale 判定 |
| _live_ids_in_proc() | 单条目读取失败 continue；整个 /proc 不可列出则返回空集合 | 新身份可用性判定 |

关键位置：

- verifiers.py:2623–2653：best-effort 扫描。
- verifiers.py:2682–2726：strict 扫描。
- verifiers.py:2915–2937：_uid_in_use() / _gid_in_use() 仍使用 best-effort。
- verifiers.py:2990–3011：_id_usable() 将它们作为身份可用性检查。
- verifiers.py:4007–4013：实际 _acquire_one_id() 先调用 _id_usable()，再检查租约是否过期。

因此，R13-03 虽然修复了严格扫描，但没有修复新身份分配入口的同类 fail-open。

### 2. 独立复现：新身份被分配给已有存活进程（最终 wheel 实测）

复现条件：

- 实际运行 R13 wheel。
- 启动真实 UID/GID 60000 的子进程。
- /proc/PID/status 确实存在。
- 对该文件的读取注入 PermissionError(EACCES)。
- 不修改生产函数，只对系统文件读取做故障注入。

实际输出：

```
candidate_has_passwd_account=False
holder_pid=712
holder_status_readable_before_injection=True

strict_scan_after_injection=None
uid_in_use_after_injection=False
id_usable_after_injection=True
```

随后我进一步调用真实 _acquire_one_id()：

```
preconditions:
  caller_alive=True
  holder_uid=60000
  R11_namespace_fields_absent=True
  lease_expired=True

strict_scan_unknown=True
best_effort_uid_in_use=False
lease_stale=True

second_acquire_result=(60000, 'forced-test-candidate')
new_lease_run_id=r13-second-run
live_holder_still_running=True

RESULT:
IDENTITY_REUSED_WHILE_LIVE_UID_HOLDER_EXISTS=True
```

这是直接的生产路径复现，不是 mock _acquire_one_id()，也不是只调用内部判断函数。

### 3. 还发现 R13-01 的一个遗漏分支

R13-01 修复了：

- 无 namespace 信息；
- bootstrap 已死亡；
- caller 已死亡；

这种情况下 _sandbox_tree_alive() 不再错误返回 False。

但是 _lease_is_stale() 第 3522–3523 行仍然是：

```
if caller_alive:
    return now > data["expires"] + _SANDBOX_LEASE_GRACE_SECONDS
```

而 bound 只依据 pidns/netns 判断：

```
bound = bool(data.get("pidns") or data.get("netns"))
```

这意味着 R11 旧格式租约即使具有 sandbox_pid，只要没有 namespace 信息，仍会被当作从未绑定的租约。

我实际复现了以下组合：

- R11 旧格式租约；
- caller 仍然存活；
- bootstrap PID 已死亡；
- expires + grace 已经过期；
- 另有真实 UID 60000 存活进程；
- strict 扫描可以正常看见该进程。

结果：

```
caller_alive=True
sandbox_pid_dead=True
r11_lease_has_namespaces=False
strict_scan_contains_live_uid_holder=True
tree_alive=None
lease_stale=True
```

也就是说，R13-01 的直接单元测试通过了，但 _lease_is_stale() 的 caller-alive 分支仍然可以绕过新修复。

这两个问题组合后，已经能够实际导致 UID 60000 被重新分配。

## 二、R13 各项修复的独立裁定

| 项目 | 裁定 | 说明 |
| --- | --- | --- |
| R13-01 无 namespace 时返回 UNKNOWN | 部分接受 | caller 已死亡路径有效；caller 存活、过期的旧格式路径仍有缺陷 |
| R13-02 namespace symlink 错误处理 | 接受 | PID namespace 的 NSpid 深度规则合理，EACCES/EPERM/EIO 测试通过 |
| R13-03 strict UID/GID 扫描 | 部分接受 | strict 函数本身有效，但没有覆盖实际分配入口 |
| R13-04 R11 旧格式生产路径回归 | 覆盖不完整 | 只覆盖 caller 死亡情形，没有覆盖 caller 存活但租约过期 |
| R13-05 per-PID 故障注入 | 覆盖不完整 | 覆盖 strict 扫描，未覆盖 best-effort 分配扫描 |
| R13-06 wheel 与发行验收 | 接受 | 文件身份、构建和离线验收均通过 |

R13 新增的 10 项测试确实具有价值。修前 10/10 失败、修后 10/10 通过，三组变异测试也分别击中了对应修复。但目前测试没有覆盖我刚刚实际复现的完整路径。

## 三、问题 2：R13 wheel 是否接受为发行候选？

接受为 provisional RC，不是公开发行批准。

我另外完成了以下独立核验：

| 核验项目 | 结果 |
| --- | --- |
| Wheel SHA256 | 完全匹配 |
| Wheel 大小 | 168,941 B |
| ZIP 条目 | 41 |
| RECORD | 41/41，无不匹配 |
| wheel 内 verifiers.py 与 Drive 源码 | 逐字节一致 |
| R13 对 R12 的 wheel 差异 | 仅 2 项 |
| R13 新增离线验收 | 12/12 |
| 核心负例 | 10/10 |
| 验证器 | 20/20 |
| 全量测试（Worker A） | 372 OK |
| 全量测试（Worker D） | 372 OK |
| 独立安全测试（Worker D） | 93 OK |
| Adapter 免除链 | 5/5 一致 |

特别说明：我重新下载了 R12 和 R13 两个 wheel，在同一环境解包比较，独立确认：

- 39 个条目完全一致。
- 只有 verifiers.py 和 RECORD 不同。
- 没有增加或删除文件。

第 13 步 live probe 仍然是 EXEMPTED，而不是 PASS。适配器与 W14 已经实际通过探针的版本 5/5 字节一致，免除链成立。

因此，我接受 R13 wheel 作为下一轮返工的 provisional RC，不要求重新运行 live probe。

发行档案的两个非阻断问题：

1. manifest.json 中 review_package.md 的冻结哈希仍是旧值 4fd76bad…，实际最新文件为 ea20cf0d…。Drive SHA 核对报告已明确指出这一点。
2. release_decision.md 仍然是 R12 版本，没有同步 R13 裁决状态。

这两项不影响我对 wheel 二进制身份的确认，但 Muse 应在下一轮同步。

## 四、交给 Muse 的 R14 返工要求（必须修复后重新送审；本轮不是要求增加更多一般性测试，而是要求把实际分配路径中的 fail-open 关闭）

| TASK_ID | 优先级 | 具体要求 |
| --- | --- | --- |
| R14-01 | P1 | R11 旧格式租约只要有 sandbox_pid，就不能被当作从未绑定的租约 |
| R14-02 | P1 | caller 仍存活但旧租约已过期时，必须考虑遗留 sandbox tree 和实际 UID/GID holder |
| R14-03 | P1 | _uid_in_use()、_gid_in_use() 的实际分配检查必须 fail-closed |
| R14-04 | P1 | 单 PID status EACCES/EPERM/EIO 时，真实 _acquire_one_id() 不得取得该身份 |
| R14-05 | P1 | /proc 整体无法列出时，不能将其解释为没有 UID/GID holder |
| R14-06 | P1 | 所有 stale lease 回收路径都必须保证不会重新分配仍被其他进程使用的身份 |
| R14-07 | P1 | 新增 caller-alive、过期 R11 租约及存活孤儿的端到端回归 |
| R14-08 | P2 | 更新 manifest、release_decision.md 和相关索引 |

必须通过的新增回归：

1. R11 格式租约，caller 存活，bootstrap 已死，租约过期，UID holder 存活：不能回收。
2. R11 格式租约，caller 死亡，bootstrap 已死，UID holder 存活：不能回收。
3. 新身份尚无租约，但已有 UID 60000 holder，其 status 读取 EACCES：不能分配 UID 60000。
4. GID 60000 同样测试。
5. /proc 列表读取失败：必须拒绝不安全的分配。
6. 所有上述场景均须验证真实 _acquire_one_id()，不能仅测试 _uid_in_use() 或 _lease_is_stale()。

修复前必须复现，修复后必须反转。保留 R13 已通过的全部测试，不削弱原有断言。

## 五、正式终审结论

FINAL_VERDICT: FAIL

PROJECT_ID: RelayPatch

RELEASE_SHA256_OR_COMMIT: 0cd6455883ccc677b1d79a9f00145eb5ea27398f084a73f8109bcf5c5c766b9d

COVERAGE：

- 已实际下载 R13 wheel、verifiers.py、test_recovery.py。
- 已实际读取 R13 修复报告、发行验收报告、前后测试笔录、独立验收日志、manifest、Drive SHA 核对表、最终比较表、R12 裁决、发行决定及 live probe 免除证据。
- 独立验证 wheel SHA256、大小、ZIP 条目、RECORD 以及源码对应关系。
- 独立运行最终 wheel 的生产函数，实际复现 UID 60000 被重新分配给仍有存活 holder 的情况。
- Drive 核对报告记录 243 行，242 MATCH + 1 自引用；我没有声称逐一下载了全部 243 个归档文件。

BLOCKERS：

1. P1-R8-02 OPEN：R11 旧格式租约在 caller 存活、过期、无 namespace 信息时仍可能被错误判定为 STALE。
2. P1-R8-02 OPEN：新身份分配仍依赖 best-effort /proc 扫描，单 PID 读取失败会漏掉真实 UID/GID holder。
3. 两项缺陷组合后，已通过最终 R13 wheel 的真实 _acquire_one_id() 复现身份重新分配。

NON_BLOCKING：

- R13-02 的 netns 跳过依据弱于 pidns，已在文档中披露。
- R12 的负载相关测试波动尚不能宣布消失。
- Python 3.11、Windows 未测试。
- 无 per-run cgroup pids.max。
- live3 仍 INCONCLUSIVE。
- release_decision.md 未同步 R13。
- manifest 的 review_package.md 冻结哈希过期。

ACCEPTANCE_EVIDENCE：

- R13 新增测试修前 10/10 FAIL、修后 10/10 OK。
- Worker A 与 Worker D 全量测试分别 372 OK，skipped=2。
- Worker D 独立安全测试 93 OK，skipped=1。
- 验证器 20/20。
- 离线发行验收 12/12。
- 核心负例 10/10。
- wheel RECORD 41/41。
- R13 与 R12 wheel 只有 verifiers.py、RECORD 两项不同。
- R13 实际生产分配漏洞已由本轮独立复现。

REQUIRED_NEXT_ACTIONS：

1. Muse 派发 R14-01–R14-08。
2. 修复旧格式租约的 caller-alive 过期分支。
3. 将 fail-closed 身份扫描真正接入新身份分配入口。
4. 增加本轮实际复现条件的端到端回归。
5. 构建新 wheel，重新核对 SHA256、RECORD、manifest 和安装验收。
6. 在本对话提交 R14，重新进行独立终审。

公开 GitHub 上传：NOT APPROVED。

R13 wheel：接受为 provisional release candidate，但不得公开发行。

这是同一新对话第 3/5 轮。R14 继续在本对话审查，不另开终审对话。只有最终明确出现 FINAL_VERDICT: PASS，才允许公开上传。
