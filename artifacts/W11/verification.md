# W11 可信验收与有限修复

## 实现

`relaypatch/relaypatch/verification/`（新包）：

- `verifiers.py` — `TrustedConfig`（预注册命令：只有配置里的名字
  能跑，`argv`、`timeout_seconds`、`allowed_dirs`、`protected_dirs`
  全部校验；没有任何接口接受模型提供的原始 argv）、
  `StructuredVerifier.verify`（canonical 逐字段比较，缺失报点分路
  径、差异报期望/实际；金额按十进制字符串精确比较）、
  `PatchVerifier.verify_code_task`（源树拷到隔离 worktree、打补丁、
  跑可信测试命令）。
- `recovery.py` — `RecoveryRunner`，按 03 §10 错误表驱动：
  missing_evidence 最多 2 次定向补齐 + 最多 1 次授权完整回退
  （每次定向补齐向 W04 根修复预算领一张票，领不到即阻断）；
  401/403/超预算/隔离违规/schema 哈希不符立即阻断，不重试、不回
  退、不换消息格式；429/超时/5xx 有界重试（默认 3 次），尊重
  Retry-After、deadline 与剩余预算；已提交且副作用未知的尝试先核
  对，核对不上即阻断，绝不盲目重做副作用步骤；非缺失证据的失败直
  接终止。返回 trace 全程记录，`model_calls_performed` 恒为 0。

补丁格式 `{"files": [{"path", "old", "new"}]}`：无删除操作（删测试
文件不可能）、old 块必须恰好出现一次、路径必须相对且在
allowed_dirs 内、不得进 protected_dirs（默认 `tests`）——“删掉测
试”不能成为完成条件（03 §5）。测试命令在隔离 worktree、净化环境
（去掉代理与凭据形变量）下运行；Python 命令另经 sitecustomize 在
解释器启动时封掉 socket 创建并把隔离传递给子进程（属性补丁 +
不可移除的审计钩子 + 派生包装 + 禁 ctypes，`network:
blocked_for_python`；R3 回归覆盖“子进程建 socket 必须失败”，见
artifacts/R3/isolation_fix.md）；非 Python 命令记 `policy_only`——
未隔离，仅策略声明，不可作为无网络证据，需调用方的内核级隔离
（见限制）。

## 端到端

`artifacts/W11/end_to_end_recovery.json`
（`make_end_to_end_recovery.py` 生成，实测值）：

1. structured_repair（真实栈）：任务 offer/accept，首次编译因
   只持有 digest 报缺失证据，RecoveryRunner 一次定向补齐（从 store
   取回 artifact、重编译），随后 deliver/ready/complete 走真实
   Runtime，StructuredVerifier 对结果校验通过；根修复预算用了 1 张；
   最终状态 COMPLETED。
2. code_patch（真实栈）：fixture 工程拷到隔离 worktree，补丁修掉
   off-by-one，可信单元测试通过，exit 0，network blocked_for_python。
3. blocking_401（边界注入错误）：一次尝试即 blocked，修复函数一次
   未调。
4. transport_429（边界注入错误）：429 后按 Retry-After 重试一次，
   通过。
5. no_progress_window（真实栈）：三次相同尝试，前两次 false、第
   三次 true，恰好一条 block 记录（W04 窗口与恢复并行工作）。

测试 `relaypatch/tests/test_recovery.py`：32 个新测试。全量 181 个
测试：180 通过 + 1 跳过（opt-in live 探测），系统解释器与 probe
venv 双跑；plan、demo（模型调用 0）、verify、独立合同 5/5 全部通
过，日志见 `artifacts/W11/`。

## 限制（诚实记录）

- 验收通过只证明合同声明的后置条件，不证明事实、意图或全部安全
  性质（03 §5、§15）。
- 网络隔离（R3 修后）：Python 测试命令的 socket 由 sitecustomize 在
  Python 层面封掉并传递给子进程（属性补丁 + 审计钩子 + 派生包装 +
  禁 ctypes；回归测试覆盖默认继承/净化环境/-S/-I/-E/reload/别名/
  ctypes/非 Python 派生）。但这仍是尽力而为的 Python 级隔离，不
  是内核级保证：进程内蓄意拆除包装、加载原生代码、直接调
  _posixsubprocess.fork_exec、或以分离守护进程形式存活，都仍可逃
  逸；非 Python 命令未隔离（`policy_only`，仅策略声明，不可作为无
  网络证据）。需要保证的调用方必须用内核级隔离（netns/沙箱）。
- 传输类错误（401/429/超时）场景在端到端脚本里是边界注入——离线
  运行没有真实供应商；决策逻辑本身由 32 个单测 + 上述场景覆盖，
  但这不是一次真实供应商故障的证据。
- `verify_side_effect` 与 `repair`/`fallback` 是调用方提供的回调；
  恢复器只拥有策略，不替调用方核对副作用的真实性。
