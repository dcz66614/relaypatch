# W10 接收方材料编译

## 实现

`relaypatch/relaypatch/compiler.py` — `compile_handoff(contract,
available_artifacts, receiver_context)`。纯确定性代码，无模型调用，
无摘要、无改写：每一项都从来源逐字复制，并关联来源（artifact
digest、字段、canonical 字节范围；行锚定片段另记行号）。

- 合同项按计划顺序编译：objective → 约束（invariants +
  allowed_operations）→ 单位（budget：amount + currency 一起，绝不
  裸数字）→ 时点（deadline 原样保留时区）→ 错误 / 待决问题 →
  acceptance（scope + validator 一起）→ required_facts →
  artifact 字段。
- artifact 字段用 `materialize.fragments_for` 量出 canonical 字节
  范围；字段由 `receiver_context["fields"]` 点名，缺失的字段报
  `field_missing`（被删字段），不跳过。引用 digest 与内容不符报
  `artifact_digest_mismatch`（`canonical.validate_artifact_ref_content`
  核对）；引用本身找不到报 `artifact_not_available`。
- 行锚定片段（`fragments`：field + line_start/line_end + text）逐行
  与当前内容比对，漂移报 `fragment_drifted`，不静默重锚。
- 超过 256 字段的对象走 C02 全对象路径（`artifact_full`，受预算
  约束、不受单片段上限约束），不静默截断。
- 超出单片段上限（默认 8192 字节）或接收方字节预算的项进 `unmet`
 （`fragment_exceeds_budget` / `over_budget`），其余小项继续按优先
  级装填——每项要么在 `items` 里，要么在 `unmet` 里有原因，绝不
  静默丢失。显式截断仅在 `allow_truncation=True` 时发生，且项上标
  `truncated_bytes` 与 `...[truncated: N bytes omitted]`。
- 语言压缩是单独实验组：`receiver_context["summarize"]=True` 直接
  raise RelayError。输出恒记 `model_calls_performed: 0`、
  `summarizer: None`。
- `retained` 清单七类：objective、constraints、units、timestamps、
  errors、open_questions、acceptance_refs。errors / open_questions
  来自 artifact 对象内同名字段或 receiver_context，未提供时记
  `not_supplied`（报告、不是丢弃），其余五类来自合同本身。

## 覆盖

`artifacts/W10/coverage_cases.json`（`make_coverage_cases.py`
生成，实测值）：happy_path 13 项 / 0 unmet / 481 字节；
negation/currency/timezone 同 happy_path（单测逐项断言原文）；
code_line_drift 1 项 `fragment_drifted`；deleted_field 1 项
`field_missing`；long_quote 1 项 `fragment_exceeds_budget`；
long_quote_truncated_opt_in 11 项 / 8556 字节（带标记）；
over_budget 13 项全 `over_budget` / 0 字节；summarize_refused
True。全程 model_calls 0。

测试 `relaypatch/tests/test_compiler.py`：16 个新测试（另见覆盖
脚本）。全量 149 个测试：148 通过 + 1 跳过（opt-in live 探测），
系统解释器与 probe venv 双跑；plan、demo（0 模型调用）、verify、
独立合同 5/5 全过，日志见 `artifacts/W10/`。

## 两个真实缺陷（修测试时抓到）

1. `_check_artifacts` 最初要求 map 的键等于内容 digest——与“引用
   digest 与内容不符应报 unmet”的设计冲突（测试夹具按引用 digest
   建键、内容不同，应走 `artifact_digest_mismatch` 而不是输入错
   误）。已改：键只作查找索引，digest 核对只在逐引用主循环里做。
2. `_line_of` 把 `canonical()` 的 bytes 当 str 用（`count("\n")`
   报 TypeError）。已改 bytes 模式。另两个失败是测试本身算错字节
   （预算 10 时 8 字节小项仍能装；"0.20" 经合同校验已规范化为
   "0.2"，编译器原样复制是对的），已按实测值修正测试。

## 限制

- 编译器只证明“来源内容被逐字、完整、有据地搬运”，不证明模型理
  解了材料、不证明事实正确（与 W05 收据含义一致）。
- 行锚定只校验 `fragments` 显式给出的行范围；未给出行范围的字段
  只校验 digest 与字节范围。
- 非文本内容超片段上限时不截断（只记 note），只对文本做 opt-in
  截断。
