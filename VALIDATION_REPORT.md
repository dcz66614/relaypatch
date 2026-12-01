# RelayPatch 交接包验证报告

**研究与文档基线：2026-11-21；起步代码版本：0.0.1；项目计划版本：0.1。**

## 1 交付状态

本包已经完成研究、产品与技术设计、自主执行工作包、两份主文档的 Markdown／DOCX、可运行离线核心和独立审查。起步代码切片的状态是 **OFFLINE_VERIFIED**。这不表示完整 R0 路线的全部目标已经实现，更不表示 R1 两家商业 API 或 R3／R4 原生模型路径已验收。

| 层级 | 本次状态 | 支持结论的证据 |
| --- | --- | --- |
| 本地确定性交接核心 | OFFLINE_VERIFIED | 核心测试、独立负例、demo、只读 verify、wheel 干净安装 |
| 实际供应商集成和费用效果 | NOT_RUN | 未调用真实 API；供应商节省值为 null |
| 同模型 KV／异构 latent | NOT_RUN；后端显式 Unsupported | 只有准入条件与拒绝逻辑，无 GPU 推理或映射器效果 |
| 完整产品路线 | 待 Muse 按工作包继续 | W00 从当前基线接管；现有代码不是整份计划的 DONE 证明 |
| 真实用户采用、收入、高星或收购 | 未验证 | 没有公开发布、客户访谈、使用留存或商业交易 |

## 2 代码实测

实际环境为 Linux x86_64、Python 3.12.14。源代码声明面向 Python 3.11+；本次没有独立运行 Python 3.11 或 Windows，不能把声明范围说成已测试矩阵。

在 `relaypatch/` 目录运行：

```bash
python -m unittest discover -s tests -v
python -m relaypatch demo
```

核心 **19 项测试通过**。主代理在代码冻结后再次执行同一测试套件，退出码 0。覆盖规范 JSON、重复键和限额、对象作用域、损坏检测、CAS 竞争、差量、epoch／request 绑定、幂等 ready／complete、控制 ACK、错误分类、有限修复、持久任务配额、精确 Decimal、未知费用与原生通道拒绝。

独立审阅者另写的合同检查 **5 项通过**；其中包含两个真实数据库连接的并发预算检查。独立脚本未通过删除原失败条件来取得通过。测试数量不是覆盖率或生产可靠性概率，不能写成安全认证。

实际 CLI demo 与只读 verify 均退出 0。demo 给出 `implemented_path=portable_json`、`model_calls_performed=0`、`task_contract_passed=true`、`provider_savings=null`。它展示的是普通代码中的协议机制，不是以模型调用构成的性能对照。

示例中完整对象为 13,563 bytes、所需字段为 41 bytes、envelope 为 405 bytes、receipt 为 387 bytes、第一交接控制 trace 为 1,629 bytes。它们是规范 JSON 表示大小。不能将“13,563 对比 41”直接变成压缩率宣传、模型 token 降幅或实际账单收益；包、记录、取数和后续模型费用必须另算。

原始证据见 `validation/bootstrap_initial/`、`relaypatch/validation/`、`relaypatch/examples/offline_demo.json`、`validation/root-verification.json` 与 `reviews/`。

## 3 独立发现、修复并复测的两项问题

**完成结果与事件记录不一致。** 初版只改数据库 completion 中一个 passed 字段，就可能让重放返回被改结果，而哈希事件仍保存原失败。修复增加了派生状态与事件重放的交叉校验；audit 和 complete 重放都会拒绝该不一致。它仍是局部完整性检查，没有外部锚时不能抵御数据库拥有者重写全部记录。

**大对象完整回退受字段投影上限误伤。** 合法的 257 字段对象在两次定向补齐后，完整回退曾被 256 字段投影限制挡住。修复使用 `fields=null` 表示明确的全对象物化，继续保留对象自身大小和结构限制。

两项都加入回归测试，并由独立审阅者使用原复现脚本复跑。`reviews/code_review.md` 保留修复前问题、影响和修复后结果；失败日志用于说明发现过程，不是最终未关闭缺陷。

## 4 安装验证

使用当前环境已有 setuptools 84.2.1、wheel 0.48.0，以 `--no-index --no-build-isolation --no-deps` 构建。随后在干净 venv 离线安装 wheel，从非源码目录使用 isolated Python 运行模块 demo、verify 和 console entrypoint，均通过。

Wheel：`relaypatch/dist/relaypatch-0.0.1-py3-none-any.whl`，20,841 bytes。

SHA256：`6de67301ce606fe626e84485a55d9fb904e16741cbe78d9c5c4f4c04c69cdc2a`。

完整构建和安装记录见 `relaypatch/validation/package-check.json`。安装验证不包括供应商 SDK、模型权重或任何网络服务。

## 5 文档验证

两份 Word 由冻结 Markdown 生成，使用 python-docx 1.2.0、Noto Sans CJK SC、11 pt 正文、Letter 纵向与页码。保存前后逐段／逐单元格文字和超链接目标一致性检查均通过。

| 主文档 | 页数 | 内容与链接一致性 | 视觉检查 |
| --- | --- | --- | --- |
| 01_PROJECT_PROPOSAL.docx | 7 | PASS | 逐页检查 7 张最终 PNG，PASS |
| 02_EXECUTION_PLAN.docx | 12 | PASS | 逐页检查 12 张最终 PNG，PASS |

指定 documents 渲染器成功生成最终页面。初次排版存在末段独占空尾页的问题，已调整行距、重新渲染并重新检查全部 19 页。检查内容包括中文字符、标题、表格、长标识符、命令、页脚与裁切。主代理额外检查了两张代表页面。

详细命令、原始构建路径、文档哈希和每页记录在 `validation/docx_validation.json`。QA 图片和中间 PDF 没有随交接包发布。维护转换器在 `tools/md_to_docx.py`；未来改文档后，不能沿用本次视觉 PASS。

## 6 研究覆盖验证

来源 JSON 可解析、来源 ID 唯一；合计 89 条记录、88 个精确 URL、15 个仓库元数据快照。六篇核心论文阅读的是完整可提取文本与附录；其余按实际章节、摘要或检索范围登记。未把“已发现”改写成“已全文阅读”，未把静态实现阅读当作运行效果复现。

交接包只包含引用、原创研究总结、元数据和审阅记录，不再分发第三方论文全文、网页全文或仓库源代码。历史性能数字与收购状态保留来源口径；默认预算与验收阈值标为本项目设计。

## 7 接管与归档检查

最终归档过程检查 W00–W27 任务编号、依赖无环、初始状态与已有代码的区别、实际接管命令、文件清单和 ZIP 内容哈希。机器结果保存在 `validation/bundle_checks.json`；接管任务本身的复验由 Muse 在自己的环境执行。

`MANIFEST.sha256` 覆盖本包其他发行文件，不包含自身。ZIP 的路径检查、CRC 和逐文件摘要核验只证明本次交付字节完整，不是可信第三方数字签名。运行之后新建的日志、数据库和缓存不属于发行清单。

## 8 剩余限制与具体后续

当前运行时是可信本地调用者使用的单机核心，没有网络认证、多租户服务、外部日志锚、生产迁移、远程执行器或分布式 exactly-once。任务配额以 tenant/task 计算，根任务跨谱系预算和 agent 对无进展检测仍待实现。

当前合同是 exact_projection/v1，没有运行代码补丁测试或开放研究的语义评审。Delta envelope、预声明 result digest 和受保护字段等仍有目标规格与现状差异。模型材料收据证明已物化，不证明供应商已收到、模型已经理解或永久记住。

供应商解析、价格表、真实 usage、缓存费用和实际美元预算尚未接通。token、KV、latent 没有真实执行后端。完整未实现清单见 `relaypatch/IMPLEMENTATION_STATUS.md`，后续按工作包与资源条件推进。

这些边界不依靠用户逐项决策才能处理：执行指南已经给出默认选择、阻塞记录、恢复步骤与本轮结束条件。已有授权资源可直接复用；缺失外部条件不得用 mock 冒充完成。
