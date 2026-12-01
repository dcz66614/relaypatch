# W00 基线差异（baseline gap）

**接管运行：2026-11-22 11:28 GMT；run_id `20261122T112800Z-aa255269`；状态：W00 已验收，W01 READY。**

## 1 本机复现结果

`python tasks/bootstrap.py` 在交接根目录实测 **PASS**，6 条命令退出码全部为 0，无模型调用、无 GPU、无外发：

| 步骤 | 结果 |
| --- | --- |
| bundle_manifest（`tools/verify_bundle.py`） | PASS，95 个交付文件，0 错误；仅证明交付字节完整，不是数字签名 |
| plan（`tasks/validate_plan.py`） | PASS，28 个工作包，依赖 DAG 无环，初始仅 W00 READY |
| core_tests（`python -m unittest discover -s tests -v`） | **19/19 OK，0.092s** |
| demo（`python -m relaypatch demo`） | PASS，`model_calls_performed=0`，`task_contract_passed=true` |
| verify（`python -m relaypatch verify`） | PASS，audit：artifacts 3、states 1、receipts 2、handoffs 2、events 9、task_budgets 1 |
| independent_contracts（`reviews/evidence/check_contracts.py`） | **5/5 OK，0.040s** |

证据：`artifacts/bootstrap/manifest.json` 及 `artifacts/bootstrap/20261122T112800Z-aa255269/` 下各命令的 stdout/stderr。`manifest.json` 中 `work_package_status_changed=false`、`provider_calls=0`、`gpu_experiments=0`、`external_publication=false`。

demo 字节数与打包时完全一致：完整对象 13,563、选中字段 41、envelope 405、receipt 387、首条交接控制 trace 1,629；本地耗时 0.0150s（打包时 0.0140s，属计时波动）。这些是规范 JSON 表示大小，**不是** token 节省或账单收益。

## 2 源码冻结：与打包快照零漂移

本机 9 个源码文件的 SHA-256 与 `reviews/evidence/code_snapshot_after_fix.json`（修复后快照）**逐项一致**，无漂移：

- `relaypatch/__init__.py` 6b07f768…bd5b、`__main__.py` b688ca57…e136、`canonical.py` 4e61233f…22cc、`capabilities.py` dbde95ec…562、`costs.py` c515ae44…50fc、`demo.py` 89166cbe…7320、`runtime.py` a1da5804…3db9、`store.py` 08ba29d3…fa030、`tests/test_core.py` f9403eb4…4416e（完整值见 `artifacts/W00/source_manifest.json` 与 bootstrap manifest）。

## 3 实测环境范围

- 本机：Python **3.12.3**（`3.12.3 (main, Aug 31 2026) [GCC 13.3.0]`），Linux `7.0.0-44-generic-x86_64-with-glibc2.39`。
- 打包基线：Python 3.12.14。两者同为 3.12，测试与 demo 结果一致。
- **未验证**：Python 3.11、Windows、其他操作系统或 Python 版本。目标支持范围（Python 3.11+）仍是声明，不是实测结论。

## 4 起步代码实际已有的能力

以 `relaypatch/IMPLEMENTATION_STATUS.md` 与实测为准，不是目标文档：

- 受限规范 JSON（排序键、禁浮点/NaN、禁重复键、整数安全范围、1 MiB / 32 层 / 4096 项上限），摘要与完整性校验。
- SQLite 不可变工件（tenant/task 作用域）、版本指针、顶层 set/delete 的 CAS 差量、epoch 与 request 绑定的精确字段物化收据、事件哈希链、Decimal 费用账本（unknown 为 null，不填零）。
- 简化状态机 `OFFERED → ACCEPTED → READY → COMPLETED/ERROR`；重复 ACK 不产生执行意图；仅 `missing_required_evidence` 可走两次定向补齐加一次完整回退；401/403/作用域/预算错误不可重试、不可改标签。
- 每个 tenant/task 默认 16 张执行票据，持久化、重启不清零、重复 ready 不重复扣费；跨 root 谱系预算与 agent 对无进展检测**未实现**。
- 唯一验收器 `exact_projection/v1`：只比较选中字段的规范 JSON 值，不证明语义正确、模型理解或事实正确。
- 原生通道：`negotiate` 只做身份兼容判断，`invoke_native` 始终抛 `Unsupported`；无 token/KV/latent 后端。
- 两项独立审查问题（C01 完成记录与哈希事件不一致、C02 257 字段对象完整回退被 256 字段投影上限误伤）已修复，本机 5 项独立合同检查复跑全部通过。

## 5 与 W01–W27 目标的差异

### R0（W01–W07）：离线核心尚未完整

| 工作包 | 目标 | 现状缺口 |
| --- | --- | --- |
| W01 数据规范与测试向量 | 版本化 Envelope/ArtifactRef/TaskContract/Receipt/Capability，`contracts/` 与 ≥12 条跨实现向量，`relaypatch/0` 映射到目标 schema | 只有 `relaypatch/0` + `exact_projection/v1` 的 Python 对象合同；无 `contracts/`、无跨实现向量、Envelope 与 §4 目标示例字段未统一；Delta 入参缺预声明 result_digest、受保护字段清单、完整 schema_version |
| W02 对象存储与授权作用域 | 作用域、有效期、授权来自可信宿主；跨任务/过期/破坏/超限拒绝 | 基础已实现；缺有效期/TTL 清理、迁移与容量配额；tenant/task 由可信本地调用者提供，**无认证、多租户、签名或外部日志锚**，不得暴露成公网服务 |
| W03 精确差量与版本冲突 | Delta 信封含 base/result digest、schema_version、受保护字段 | 只有顶层 set/delete 的 CAS 接口；无 Delta envelope、无受保护字段清单 |
| W04 控制、根预算与幂等 | root_task_id/lineage_id 由可信宿主分配并持久化；无进展窗口（默认 3 次同 agent 对） | 只有 tenant/task 级 16 票据；跨任务根谱系、无进展检测、RUNNING/VERIFYING、远程 lease/deadline **均未实现** |
| W05 会话 epoch 与材料交付 | session.py/materialize.py，四层证据区分（可读/已物化/已入请求/可续接） | epoch 与收据绑定已实现；无独立 session/materialize 模块；无 provider continuation 证明 |
| W06 费用账本 | usage.py：raw usage 保留、数量/金额来源分列、缓存与推理 token 口径、价格表 | Decimal 账本已实现；无 raw vendor usage 映射、缓存计价、动态价格表、发票或实际美元预算 |
| W07 离线演示与发布包 | cli.py、完整离线旅程、wheel 干净安装、Linux/Windows 命令验证 | demo/verify/CLI 与 wheel（0.0.1，SHA 见 VALIDATION_REPORT）已实现；**Windows 未实测**；R0 标签仅 OFFLINE_VERIFIED |

### R1（W08–W14）：真实供应商路径——全部未开始

无任何 provider 适配器、MCP/LangGraph/A2A 绑定。W08 能力探测、W09 两家真实 portable 适配器（OpenAI + Anthropic/Gemini 任选其二）、W10 接收方材料编译、W11 可信验收与有限修复、W12 强基线对照实验、W13 本地报告、W14 R1 发行候选均 **NOT_RUN**。无密钥、无 usage、无费用效果证据；缺资源时按 BLOCKED_EXTERNAL 处理，禁止 mock 冒充。

### R2（W15–W18）：框架接入——全部未开始

LangGraph 薄层、MCP 工具集（offer/need/deliver/complete/inspect）、A2A 绑定、三个可重放场景（代码修复、表格核验、混合云本地研究）均无代码。

### R3（W19–W21）与 R4（W22–W23）：原生研究——全部未开始

raw token IDs、同模型 KV、原生准入记录、单对异构 latent 复现、多跳与回退验证均无后端、无 GPU 实验、无评测准入记录。07 计划的 G0–G5 门槛、N00–N07 均未启动；默认 GPU 预算 0。

### 质量与发布（W24–W27）

W24 故障注入与独立审查（本包已有 starter 审查证据作基线，但后续新增能力须重新审查）、W25 供应链与发布质量（LICENSE 已有 Apache-2.0；缺 NOTICE/CONTRIBUTING/SECURITY/CHANGELOG、密钥扫描与依赖锁定记录）、W26 发布材料与增长准备、W27 产品取舍均未开始。

## 6 本轮结论与下一步

- W00 验收成立：**无密钥新环境可复现打包基线**，源码零漂移，19+5 全部通过，demo/verify 通过。
- 结论上限：**OFFLINE_VERIFIED**。不构成完整 R0、LIVE_VERIFIED、RESEARCH_VALIDATED，不证明任何供应商集成、费用节省、模型质量、GPU 提速或生产安全。
- 下一步：W01（固定数据规范与测试向量）已按依赖就绪，见 `tasks/progress.json` 与 `tasks/NEXT_ACTION.md`。
