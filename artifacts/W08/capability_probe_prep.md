# W08 离线准备：能力探测与供应商合同（未验收）

**完成：2026-11-23 ~14:55 GMT；状态：W08 仍为 READY（离线准备已做完，整包未验收）。**

这不是 W08 DONE。按 `02_EXECUTION_PLAN.md` 与包内 `AGENTS.md`，依赖
等待时可做明确独立的 preparatory_actions 并记录准备证据，但不能提
前宣布整包完成。付费探测与真实适配器（W09）仍需 Sam 的密钥与授权；
没有密钥和预算，探测列一律为空，W08 保持 BLOCKED_EXTERNAL。

## 1 做了什么

- `relaypatch/relaypatch/adapters/base.py`（新建）：适配器最小合同。
  `adapter_config()`（模型名来自配置、只存密钥版本标签不存密钥、
  超时必须为正数、默认零重试）、`validate_request()`（系统提示、
  用户证据、模型三项必需）、`normalize_response()`（文本照原样取、
  原始 usage 原样保留、未报告修订一律 unknown）、`map_error()`
  （401 → authentication_error 且同凭据不自动重试；408/超时、429、
  4xx、5xx 分开映射）、`BaseAdapter`（未实现前 `complete()` 一律
  raise `Unsupported`，绝不冒充可用）。
- `relaypatch/relaypatch/adapters/capabilities.py`（新建）：能力注册表。
  声明列（官方文档）与实测列（真实探测）分开；实测为 True 必须附
  探测证据，否则拒绝；原生三旗 `accepts_token_ids` /
  `accepts_embeddings` / `imports_kv` 默认 false；同一供应商重复
  登记不同值即冲突。
- `relaypatch/relaypatch/adapters/probe.py`（新建）：探测脚本，三道门
  缺一不可——环境变量里的密钥、显式授权（`RELAYPATCH_PROBE_AUTHORIZED=1`）、
  大于零的探测预算；缺任何一道即拒绝并逐项写明缺什么，密钥永不进输出；
  门全过后仍需官方 SDK 已安装，否则拒绝。五个探测步骤：text_completion、
  timeout、authentication_error、usage_saved、structured_result_failure。
- `relaypatch/tests/test_adapters.py`（新建）：10 个确定性离线测试。
- `artifacts/W08/capability_matrix.json`（本准备输出）：三家供应商的
  声明/实测矩阵，由 `artifacts/W08/make_capability_matrix.py` 从
  `artifacts/W08/declared_capabilities.json` 生成。

## 2 实测矩阵（2026-11-23，官方文档当日核对）

SDK 版本均读自 pypi.org/pypi/<包>/json（2026-11-23 14:33–14:43 UTC）：

| 供应商 | SDK | 版本 | 声明 text / tools / usage / timeout / model_id / session | 实测 |
| --- | --- | --- | --- | --- |
| openai | openai | 3.57.0 | T / T / T / T / T / 未知 | 全部空 |
| anthropic | anthropic | 2.12.0 | T / T / T / 未核对 / T / 未知 | 全部空 |
| gemini | google-genai | 3.6.1 | T / T / T / T / T / 未知 | 全部空 |

声明依据（当日打开的官方文档）：OpenAI Responses API 参考（usage 含
input/output/total 与 cached/reasoning 明细）与 function-calling 指南；
Anthropic tool-use 指南（“response includes both input and output token
counts in the reported usage metrics”）与 Messages API；Gemini function-calling
与 text-generation 指南、google-genai 3.x 说明（HttpOptions 可配 Timeout，
每个 generate_content 响应带 usage_metadata）。session 一律记未知：
可续接的 provider 会话行为是 RelayPatch 合同问题，不是 SDK 声明的
能力，探测前不填。anthropic 的 timeout 未在本次核对官方文档，记未知，
探测时验证。原生三旗三家全为 false。

## 3 验证结果

| 检查 | 结果 |
| --- | --- |
| `tasks/validate_plan.py` | PASS（28 包） |
| `python -m unittest discover -s tests -v` | **126/126 OK**（116 旧 + 10 新） |
| `python -m relaypatch demo` | PASS，`model_calls_performed=0` |
| `python -m relaypatch verify` | PASS，audit 3/1/2/2/9/1 |
| `reviews/evidence/check_contracts.py` | **5/5 OK** |
| `python -m relaypatch.adapters.probe --provider openai` | REFUSED，exit 2，三道门缺失逐项列出 |

日志：`artifacts/W08/plan.stdout`、`core_tests.stdout/.stderr`、
`demo.stdout`、`verify.stdout`、`independent_contracts.stdout/.stderr`。

说明：`python tasks/bootstrap.py` 的 `bundle_manifest` 一步仍为 W01
记录的预期内 FAIL（`MANIFEST.sha256` 是交付冻结快照），其余五步逐条跑过
全过。**不改写 MANIFEST.sha256**，详见 `artifacts/W01/schema_mapping.md` §6。

## 4 测试发现

1. 测试断言写错：`assertNotIn("api_key", json.dumps(config))` 把
   `api_key_version` 字段名也算进去了，产品本身没问题；改为对 config
   字典的键做精确检查。教训：子串断言别用在结构化数据上。

## 5 还缺什么（W08 验收前必须有）

- Sam 选两家（OpenAI / Anthropic / Gemini 任选其二），通过安全通道
  给密钥（绝不在聊天里发），并定一个付费探测预算。
- 密钥 + 授权 + 预算三道门齐了后，跑探测脚本得五步实测证据，填矩阵
  的实测列；API 变更产生新记录。
- 在此之前：W08 保持 READY，不改为 DONE；W09 保持 BLOCKED_EXTERNAL。
