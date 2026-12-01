# 实现状态与 Muse 续作入口

日期：2026-11-21。版本：0.0.1。本文描述本目录真实代码，不把项目书中的未来能力视为已交付。

## 已实现的纵向切片

单机、顺序调用的 Python SDK/CLI，标准库运行时。真实 SQLite 事务完成不可变工件、版本指针、CAS 顶层差量、epoch、request 级精确字段物化、幂等交接、事件哈希链和 Decimal 记录。单一可信内置验收器 `exact_projection/v1` 比较所需字段的规范 JSON 值，不运行模型或任意第三方检查器。

| 文件 | 真实责任 |
|---|---|
| `relaypatch/canonical.py` | 明确限定的规范 JSON、摘要、重复键拒绝、大小/类型边界 |
| `relaypatch/store.py` | SQLite 工件、CAS 状态、epoch 与 materialization receipts |
| `relaypatch/runtime.py` | 任务状态机、控制事件、幂等、执行票据、错误分类与补齐预算 |
| `relaypatch/capabilities.py` | token/KV 严格身份条件；未实现后端始终不可用 |
| `relaypatch/costs.py` | Decimal、单位与证据层级分离；未知为 null |
| `relaypatch/demo.py` | 可重放的离线工件交接示例与局部完整性核验 |
| `tests/test_core.py` | 真实存储/状态/恢复/拒绝场景，不模拟云模型结果 |

## 状态机简化

本切片为 `OFFERED → ACCEPTED → READY → COMPLETED/ERROR`。`ACCEPTED` 相当于计划中的等待材料；`READY` 返回票据并将执行责任留给宿主。尚未拆出 `RUNNING/VERIFYING`、远程lease和deadline。没有执行器，所以不能把这些省略状态理解成已经完成异步生产编排。

只有 `missing_required_evidence` 能使用 `retry`：两次定向补齐后可使用一次完整上下文物化；每次使用新的 request 身份。`401`、`403`、scope、budget、校验失败等不可自动重试。已有错误不能改标签绕过限制。缺失base/过期revision由调用者取当前对象后重新构造差量；不是让模型猜测修复。epoch更换后必须构造当前请求所需的新物化；demo用新的handoff展示这一点。

不存在模型回调或网络适配器，因此 ACK 等控制操作本身零模型调用。将来若由 LLM 生成或消费这些控制数据，其费用必须照常计算；MCP工具调用也不能自动算零token。

另有task作用域持久执行意图预算，默认16。不同handoff_id共用配额，重复ready不二次扣费，重启不清零，后来更大的构造器参数不能提高已有任务限额。它统计票据而非实际模型调用；实际调用还需宿主执行器约束。task/root身份必须由可信宿主管理，不能让模型用新task绕过。跨root因果环、agent-pair无进展检测仍planned。

## 与完整技术规格的差异

- Envelope 是 `relaypatch/0` 的严格Python对象合同，与完整计划示例字段尚未统一；当前只有exact projection合同。实现生产版前先版本化schema，不向旧协议静默加含义。
- 当前delta接口返回新digest/version，但入参未包含预声明result_digest、受保护字段清单或完整schema_version。宿主应按任务保护字段，后续加入严格Delta envelope及一致性测试。
- 当前API由可信本地调用者提供tenant/task；没有认证、授权令牌、网络多租户、跨进程签名或外部日志锚。不要暴露成公网服务。
- Request receipt证明exact payload已物化；没有供应商continuation证明。新模型请求仍需包含必要内容，不能仅发receipt假设模型记得。
- 费用记录支持Decimal和证据类别，但没有raw vendor usage映射、cache计价、动态价格表、发票或实际美元预算。`provider_actual`标签由可信调用方提供，不是联网验证发票。demo将所有供应商成本列unmeasured。
- 未实现host wrap_handoff、MCP（R2）、A2A、LangGraph、云API或AVP。没有模型tokenizer计数、GPU实验、跨模型latent投影。
- 不包含LLMLingua/TOON压缩、有损摘要、向量数据库、长期记忆或agent marketplace。
- 事件哈希链是局部一致性检查，无外部锚时不能防止数据库拥有者整体重写或删尾后重建。没有宣称全局“语义无损”或exactly-once外部执行。
- SQLite与文档无TTL清理任务。重启后可以打开已有DB继续读写；要做长期服务需补数据库迁移、容量配额与保留策略。

## 本轮验证

开发环境为 Python 3.12.14；源代码面向Python3.11+，未在本轮单独启动3.11解释器或Windows运行。`validation/test-results.txt` 保存实际测试输出，`examples/offline_demo.json` 保存实际CLI运行报告，`validation/verify.json` 保存CLI核验结果。若后续修复后这些文件变化，以最新文件为准。

核心冻结后的最终验证：19项源码测试通过；独立审查原复现脚本5项通过。使用现有setuptools84.2.1/wheel0.48.0通过`--no-index --no-build-isolation --no-deps`构建wheel，干净venv离线安装；从非源码工作目录用isolated Python运行demo/verify及console entrypoint均通过。wheel为`dist/relaypatch-0.0.1-py3-none-any.whl`；`validation/package-check.json`给出SHA256、大小、平台与逐项结果。实际只验Linux x86_64/Python3.12.14，不能宣称Windows或Python3.11已实测。

测试覆盖跨scope拒绝、工件破坏、两个SQLite连接竞争同一CAS基础、旧epoch/旧request receipt拒绝、重复ACK不发票据、重复ready/complete不追加副作用、失败不被重新标记、两次证据修复加一次完整回补、原生后端显式拒绝、精确Decimal和未知费用、只读verify保持数据库bytes不变。

这些是机制测试。离线示例不证明任何云账单降低、模型质量提升、GPU提速或生产安全认证。

独立审查发现并修复了两个可复现问题：mutable completion单字段篡改未被audit捕获、合法257+字段对象的完整回补误受256字段定向投影限制。现对state/ticket/completion/result/epoch/request/错误和恢复计数做事件重放交叉核验，complete重放也校验；完整物化以`fields=null`明确标识并保留全对象边界。对应负例已进入测试，独立复跑记录由外层审查报告保留。

## Muse 下一步顺序

1. 从本目录运行3个基础命令，读取实际输出；与上层项目书和技术规格对齐，不跳过现有可跑核心。
2. 复核独立审查已关闭的两项问题及回归证据；若发现新缺陷，先保留最小复现再修复，不靠删测试获得通过。
3. 首先完成真实供应商便携adapter和原始usage口径，使用已有合法配置；没有凭据时标blocked_external，不伪造结果。
4. 在受控且冻结的任务集上加入cache-aware文本强基线；使用完整任务成本和失败率比较，不把wire bytes直接换算token。
5. R2再做MCP和一个framework接入。控制事件保持宿主代码处理，MCP只暴露最小必要的用户任务能力。
6. Native先从单一开权重模型和严格身份manifest开始，复现AVP/LatentMAS强基线后再决定是否接入；全程保留“未实现/未知/退化”的真实状态。

不要为达成项目愿景而伪造支持矩阵、效果、API响应、星数或通过记录。
