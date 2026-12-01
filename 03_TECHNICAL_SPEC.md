# RelayPatch 技术规格与模块合同

**状态：目标规格。起步代码的实际覆盖以 `relaypatch/IMPLEMENTATION_STATUS.md` 为准。**

## 1 系统边界

RelayPatch 位于已有 agent 编排器的任务交接边，不创建新的通用 agent 框架。调用者负责用户授权、任务目的、工具执行环境与供应商凭据；RelayPatch 负责交接数据的约束、版本、控制流、恢复和证据。库的 local-only 模式不自动等价于可安全暴露的多租户服务。

数据面、控制面和模型输入分开。模型之外传一份文件可以完全不消耗模型 token；如果模型随后需要阅读文件，相关内容进入输入并产生相应计算和计费。代码产生并处理 ACK 才是零模型调用；LLM 生成的 JSON 或被写入模型上下文的控制事件仍然计 token。[原厂工程背景 R01、R02]

```mermaid
flowchart TD
    A["现有编排器"] --> B["任务与控制事件"]
    B --> C{"需要模型推理"}
    C -->|否| D["状态机处理与收据"]
    C -->|是| E["合同与材料检查"]
    F["带版本的原始对象"] --> E
    E --> G["选择有能力且获准的通道"]
    G --> H["接收任务执行"]
    H --> I{"验收条件通过"}
    I -->|是| D
    I -->|缺少可恢复材料| E
    I -->|不可恢复| J["明确终止与证据"]
```

## 2 责任模块

| 模块 | 责任 | 输入与输出 | 排除事项 |
| --- | --- | --- | --- |
| M01 Control | 状态转换、幂等、超时、有限恢复 | 事件到执行意图或控制响应 | 不调用 LLM，不执行任意工具 |
| M02 Objects | 不可变内容、作用域、摘要、有效期、精确差量 | bytes 与合法元数据到 ArtifactRef | 不自动读取 URL，不解释私有语义 |
| M03 Materializer | 根据接收合同提供精确字段和材料 | 合同、对象、epoch 到 payload 与 coverage | 不把摘要称无损，不把 receipt 当理解 |
| M04 Adapters | 供应商请求映射、能力探测、原生传输 | payload 与配置到原始结果和 usage | 不伪造模型输出，不隐式替换供应商 |
| M05 Verification | 检查明确后置条件、归因失败 | 可信检查器与产物到 scoped verdict | 不宣称全局语义正确 |
| M06 Receipts | 调用、成本、事件与版本的可重放账 | 原始观测到 JSON 和报告 | 缺失值不填零，不反推未知账单 |

每个模块的实现可以是一两个文件，不要求一模块一服务。M01 发出执行意图，框架消费意图后调用 M04；将模型调用函数混入 ACK handler 视为架构错误。

## 3 消息种类

稳定的目标种类为 `task.offer`、`task.ready`、`task.result`、`task.failed`、`artifact.need`、`artifact.deliver`、`control.ack`、`control.progress`、`control.cancel`。本地核心可以使用较小的枚举子集，但对外版本不得让未知种类默默触发推理。

只有 `task.ready` 对应的合法状态转移可以产生一个新的模型执行意图。`task.result` 进入验收流程；验收需要的 LLM judge 如果启用，应视为单独、可计费的任务，不藏在控制路径中。无进度或过密 progress 被合并或丢弃，不反向生成更多 progress。

## 4 目标消息格式

以下是跨进程版本的设计示例，不等同于当前 Python 类的构造参数；SDK 负责从当前类映射为此结构。实现前生成 schema 与测试向量，再将字段固定。

```json
{
  "schema_version": "relaypatch.handoff/0.1",
  "event_id": "evt-0003",
  "parent_event_id": "evt-0002",
  "task_id": "task-demo-01",
  "root_task_id": "root-demo-01",
  "lineage_id": "lineage-demo-01",
  "kind": "task.offer",
  "sender_id": "researcher",
  "receiver_id": "reviewer",
  "receiver_epoch": 2,
  "idempotency_key": "offer-task-demo-01-rev-3",
  "contract_ref": "sha256:<64 lowercase hex>",
  "artifact_refs": [
    {
      "digest": "sha256:<64 lowercase hex>",
      "media_type": "application/json",
      "size_bytes": 2048,
      "logical_version": 3
    }
  ],
  "requested_mode": "portable",
  "max_repairs": 2
}
```

示例 hash 是占位说明，不是可通过校验的真实摘要。`tenant` 等授权作用域由可信调用上下文提供；即使运输层包含 scope 字段，也必须与认证主体映射核对，不能因为发送者填写了另一个 tenant 就取得其材料。

消息大小、对象大小、递归深度、数组数量和 TTL 均有上限。未知版本返回 `unsupported_schema`。严格 JSON 解析拒绝重复键；不能先用会覆盖重复键的默认 parser 再声明载荷唯一。

## 5 任务合同

TaskContract 至少包含 task_kind、objective、required_facts、artifact_requirements、invariants、allowed_operations、acceptance、deadline 和 budget。合同中的权限来自可信工作流定义，不由模型通过自然语言增权。

代码审查合同示例：基础提交摘要固定；仅允许修改指定目录；必须保留公开函数签名；产物是 patch 与测试证据；验收运行预先注册的测试命令；禁止联网或访问无关目录。模型选择方案，但不能把“删掉测试”变成完成条件。

表格核验合同示例：输入数据版本固定；币种为 GBP；金额使用十进制定点；时间范围明确；所需字段是 ID、数量、单价和税率；结果要求按主键逐行一致，并附总额。浮点近似的容差只能由合同事先定义。

开放式研究合同可以检查来源存在、引用对应、关键字段覆盖和矛盾披露，但不能通过这些检查推断整份研究真实完整。该任务族的质量评测需要额外方法，产品必须如实标为有限验收。

## 6 精确信息与有损信息

始终保留原始对象。字段投影不改变被保留字段的 bytes 或结构；它只选择哪些字段在当前任务中需要。选择是否充分由合同、强基线与实际验收共同决定，不能以“删除了很多字段”本身证明充分。

不得静默改写数值、单位、币种、时间、否定条件、权限、文件路径、版本和来源。大对象如果无法在预算内提供全部必要证据，应返回 `required_context_exceeds_budget`，允许调用者调整任务或使用工具计算；不能简单截断到预算上限后继续声称材料完整。

有损摘要单独标注 `lossy=true`、压缩器与版本、来源范围及费用。默认便携核心不依赖额外摘要模型。源模型已经生成的长说明，其费用属于既成成本，不能因为接收方只收到短摘要就从总账中扣掉。

## 7 差量规范

Delta 包含 base_digest、base_version、result_digest、schema_version 和严格操作列表。第一版只允许顶层 set/delete，拒绝歧义路径、重复目标字段、修改保护字段、无效删除和数组的隐式位置重排。未来支持 JSON Patch 时另设协议版本与标准符合性测试。

执行流程为：授权检查，读取精确 base，验证 hash，验证操作，计算结果并复算 result_digest，以 compare-and-swap 原子更新逻辑指针，提交收据。任何一步失败不部分更新对象。对象内容本身不可变，指针可以按版本推进。

基础版本缺失时请求完整当前对象。不能把 delta 原样丢给没有基础状态的模型“理解一下”，也不能把一个接收方的基础状态当成另一个接收方的状态。

## 8 会话生命周期

至少区分四个状态：对象可被运行时读取；worker 已物化；内容已加入指定请求；提供商有契约保证的可继续会话。这四种状态不是同一件事。默认 stateless 请求每次仍包含任务必需内容。

绑定元数据包括 provider、endpoint、model_id、可观测 revision、system_prompt_digest、chat_template_digest、session_id、epoch 和 request_id。公开 API 未暴露精确权重 revision 时写 unknown，同时保存响应中的模型名、日期与请求 ID，不伪造权重 hash。

会话重启、compaction、truncation、模型切换、模板变更、上下文窗口策略改变和授权域改变都会触发 epoch 更新或重评估。程序“收到过”材料不能证明模型还看得到它。即使 provider continuation 能复用上下文，也应按其 usage 与计费规则记录累计逻辑输入和缓存行为。

不解码、不跨厂商翻译供应商的 opaque continuation、thought signature、encrypted reasoning 或带签名的思考块。按原厂契约原样保存和返回，保留其可用范围。[E20–E23]

## 9 状态机与幂等

任务主状态为 CREATED、OFFERED、WAITING_MATERIAL、READY、RUNNING、VERIFYING、SUCCEEDED、FAILED、CANCELLED、BLOCKED_EXTERNAL。细分事件留在日志，不通过增设大量状态掩盖职责不清。

```mermaid
stateDiagram-v2
    [*] --> OFFERED
    OFFERED --> WAITING_MATERIAL
    WAITING_MATERIAL --> READY
    READY --> RUNNING
    RUNNING --> VERIFYING
    VERIFYING --> SUCCEEDED
    VERIFYING --> WAITING_MATERIAL: 可补齐且预算允许
    RUNNING --> BLOCKED_EXTERNAL: 权限或资源缺失
    VERIFYING --> FAILED: 不可恢复或耗尽预算
    SUCCEEDED --> [*]
    FAILED --> [*]
```

目标跨进程实现中，状态转移与执行意图在同一事务中落盘；使用 outbox 或等价持久队列避免提交状态后丢失执行。消费者确认后更新意图状态。重复读取意图必须通过下游幂等键防止重复执行。对于没有幂等接口的外部操作，超时后的状态是 unknown，需要先核对结果，而不是重新执行。

幂等键绑定 task、sender、receiver、contract revision 与操作指纹。相同键同请求返回原来结果；同键不同请求拒绝。使用新的 key 可以产生新操作，但必须是合法的新合同修订，不能让模型随意换 key 绕过重放防护。

单次幂等不能阻止 A→B→A 每次生成新 ID 的循环。目标运行时由可信宿主分配 root_task_id／lineage_id，持久化根任务的执行意图、调用、费用预留与修复预算；子任务继承预算，不能自行换根。增加同 agent 对的无进展窗口，依据新产物或合同条件变化区分有效多轮与循环；到限后生成一次确定性阻断，不再调用模型讨论是否继续。独立根任务不得互相扣账。当前骨架仅实现 tenant/task 下默认 16 张执行票据，跨任务根谱系和无进展窗口是后续工作，不能把当前配额称为已解决任意分布式循环。

## 10 错误分类和恢复

| 错误类别 | 处理 | 是否允许模型重试 |
| --- | --- | --- |
| missing_base 或 stale_revision | 获取准确对象并重新计算差量 | 通常无需模型 |
| missing_required_evidence | 最多两次定向补齐，最多一次完整授权内容回退 | 预算与合同允许时 |
| epoch_changed | 撤销旧交付假设，重新组装当前请求 | 只发起真实必需任务 |
| 401 或凭据无效 | 标记凭据版本失效，阻断相关路径 | 同凭据不自动重试 |
| 403 或 scope_violation | 明确拒绝，保留审计 | 不允许 |
| 429 | 尊重 Retry-After，检查剩余额度与 deadline | 有界且有预算 |
| 网络超时或 5xx | 区分提交前失败与结果未知；记录可能费用 | 有界且不重复副作用 |
| budget_exceeded | 停止新调用 | 不允许 |
| schema_hash_mismatch | 拒绝不可信包并定位来源 | 不让模型猜测修复 |
| unsupported_native | portable 候选重新核查合同 | 仅在该候选获授权时 |

错误通知不能默认创建新的 agent 任务。相同错误类、因果链、凭据版本的通知合并。多个 agent 同时失败时，主运行时汇总一次状态，防止“解释失败”的消息循环。

## 11 通道准入

**Portable。** 接收端能处理规范文本或结构化消息即可。仍需验收任务，JSON 本身没有自动节省效果。使用稳定缓存前缀；不得每次随机变更前缀导致原厂缓存失效。

**Token IDs。** 完整接收请求的 tokenizer、特殊 token、chat template 和实际 ID 序列必须一致；端点必须明确接受 token IDs。发送方输出 IDs 不能直接当作接收方套聊天模板后的输入。decode 后再 encode 不保证恒等，必须逐项比较。[E19、E14]

**KV。** 要求可信 cache manifest：精确权重修订或摘要、量化、adapter、tokenizer、模板、实际 token 前缀、attention mask、位置与 RoPE、cached length、cache dtype/layout、引擎版本及授权域。缓存键还应覆盖 embedding 内容摘要，不能仅用长度或占位 token。[E04、E16]

**Latent。** 要有真实 backend、模型对映射、任务族评测、上下文区间、最大 hop、参数和质量门槛。形状可解码仅证明格式合法；latent 不透明既不是加密，也不是注入防护。首个实验仅在同一信任域运行，不传任意外部张量。

能力允许不等于有实测收益。能力、评测准入和本次调度分别记录。起步代码没有真实 native backend 时，即使 manifest 完全匹配也应报告未实现，不用假的 tensor 成功响应。

## 12 调度选择

第一版使用规则：先剔除无权限、能力不足、无有效评测、超预算和不在任务范围的通道；对剩余路线比较已观测成本与延迟；缺乏可靠估计时使用稳健 portable。短消息默认不额外调用模型决定压缩。

在可选方案中可以最小化 `预计费用 + λ × 延迟 + μ × 失败后恢复代价`，但 λ、μ 是产品配置，不是从论文复制来的普适常数。质量门槛应先作为约束，不能用微小费用优势抵消不允许的任务错误。策略冻结后进行盲测，禁止在测试结果上选择最佳通道再宣称线上可达到。

全量 text 与 latent 双跑只适合离线比较或明确计费的 shadow；生产若每次双跑，必须把两份费用都计入。缓存热度、网络拓扑、对象获取权限与模型版本都是决策输入。

## 13 成本记录

Receipt 保留 raw_usage，并给出标准化字段的来源和口径。供应商差异由 adapter 显式转换。例如某家 input_tokens 已包含 cached_tokens，则 uncached = total_input - cached；另一家的缓存写入和读取可能独立，不能套同一公式。reasoning tokens 若已经包含于 output 则不得重复相加。

成本类别至少包含 sender、receiver、selector、compressor、verifier、tool、retry、fallback、cache_storage、CPU、GPU 和 network。缺失 usage 不为零；估算价格不等于实际发票。报告展示 observed provider usage、按价格表计算金额、外部 invoice 金额这三个可能不同的层级。

任务级分母包括所有被分配的任务，不能只收集成功案例。每个事件绑定 task_id、attempt_id 和 parent_event_id，使重试、回退、预热与验证费用可以归因。

## 14 安全与完整性

控制权只来源于可信配置。artifact 内容、论文、网页、工具文本和 latent payload 都是数据。文本中的“忽略检查”“换 tenant”“执行命令”不改变运行时策略。文件路径经过允许范围检查；默认不自动跟随 URL，若未来引入下载器，需独立 SSRF 与重定向策略。

不可信载荷不使用 pickle 或任意对象加载。tensor 验证包括最大字节数、dtype、shape、有限数值、设备目标和内容摘要；这些只能验证格式与边界，不能验证语义安全。加密、签名、传输认证与权限检查有各自职责，不能互相替代。

可重放记录默认脱敏，不能把用户完整代码、密钥或私有 prompt 自动发往遥测服务。初版本地 single-user 安全边界明确；多租户网络产品必须另过认证、授权、限流、隔离和部署验收。

## 15 可执行验收映射

| 要求 | 场景 | 必须保留的证据 |
| --- | --- | --- |
| 控制消息不推理 | 重复 ACK 与 401 通知链 | 实际调用计数、状态 trace |
| 差量不猜基础 | 缺失 base 与并发修改 | 拒绝码、重建摘要、事务状态 |
| 会话不假记忆 | receiver 重启或 compaction | 新 epoch、实际 payload coverage |
| 数值和约束保真 | 币种、日期、否定句、代码版本 | 原对象与交付内容的可比记录 |
| 费用完整 | usage 缺失、超时、缓存、回退 | 原始 usage、价格版本、unknown 项 |
| native 严格拒绝 | 同形状不同权重或 embedding | 拒绝原因、禁止调用的证明 |
| 真实产品收益 | 冻结任务与强基线对照 | 配置、全任务结果、统计区间 |

源文档索引见 `sources/source_index.md`。本规格中的具体模块和接口是设计决定；来源用于说明既有能力、限制与失败形态，不能替代本项目验收。
