# W13 本地报告与可重放导出（DONE，2026-11-28 ~20:2x GMT）

## 交付物

- `relaypatch/relaypatch/report.py` — 报告构建器 + 离线 HTML 渲染器（标准库 + bench 确定性代码，无模型调用、无花销）。
- `relaypatch/examples/report.html` — 自包含离线报告页（18,321 B；无 `<script>`、无外部引用、数据全部 HTML 转义）。
- `artifacts/W13/report.json` — 报告 JSON（25,173 B；与冻结聚合逐项对账）。
- `artifacts/W13/report_validation.json` — 独立验证记录（15/15 通过）。
- `relaypatch/tests/test_report.py` — 6 个单元测试（合成 fixture + 转义 + gap 分类）。
- `artifacts/W13/build_report.py`、`artifacts/W13/validate_report.py` — 构建与验证脚本。

## 验收（02_EXECUTION_PLAN.md W13）

- 报告与 JSON 数值一致：构建时流式重读 244,980 条原始记录，逐项对账（记录数、通过数、费用、每条件 runs/passed/cost、harness/transport 数、prompt hash、独立 verdict 文件）；任一不符即 RelayError 拒写。验证器再独立复核一遍（headline/totals/verdict/3 项比较，0.01pp 内）。
- 所有图有单位和样本量：每行 `pass_rate_display`（如 `74.57% (30,447 / 40,830 calls)`）、`cost_display`（如 `$3.1706507 USD (list-price estimate, 40,830 calls)`）；验证器逐行检查。
- 无密钥与原始敏感内容：HTML 与 JSON 各扫一遍 secret 模式（sk-、AKIA、ghp_、github_pat_、xoxb-、私钥头），0 命中；HTML 无外部引用（无 `<script>`/`<link>`/`<img>`、无 http(s) src/href、无 javascript:）。
- unknown 不显示为零：invoice 为 `"unknown"`，HTML 写 `Invoice: <strong>unknown</strong>`；410 条 unknown-cost 运行另列（持有 $0.9551872）。
- 无网络也能打开：HTML 只有内联 `<style>`，无外部资源。
- 报告脚本不能执行数据中的 HTML/JS：渲染器无 `<script>`；单元测试用 `<script>alert(1)</script>` 与 `<img onerror>` 注入验证转义。
- 最小可重放 trace：P07_missing_base（36 条记录；B5 12/12 过、B1 0/12 过）。4 条明细运行（B5/B1 × openai/deepseek，repeat 1）离线重放全部匹配：payload 字节（B5 2,206、B1 41）与记录一致、答案重评分一致、control 一致；prompt hash 与冻结值一致（sha256:15f87121…）。重放命令：`python3 artifacts/W13/validate_report.py`。

## 事件表（从原始记录算出，非手写）

- 无尝试间隙（阈值 180 秒；校准：两次真实停机 224/256 秒，最大正常空闲 165 秒）共 5 个：live2 暂停 13:25–13:31、live2 守卫触发停 14:25–14:57、计划切流 16:15–16:33、runner 停机 17:18–17:22（FD 泄漏致死）、runner 停机 18:23–18:27（双臂同时传输失败）。
- ARM STOPPED 行数：18:23 归档 55 行（deepseek 27、openai 28）；17:21 归档 0 行（FD 致死不是 arm 停）。
- 失败：425 条（harness 263、transport 147、其余 15 条 parse error），按 reason 全表列出。

## 修复记录（构建中发现并修掉）

1. `checked_fields` 是整数计数不是列表——渲染器 `len()` 报错，改为直接取数。
2. 重放字节口径：记录的 offline bytes 是材料 payload，不是完整 user message；比较只用重建的 payload 字节（证据串字节另列）。
3. `_money` 对 `Decimal("0E-7")` 会印出 `0E-7`，改为定点格式。
4. 模板里写死的 244,980 / 36 改为动态总数；trace 机制文案改为从记录推导（B1 丢了哪个字段、各臂多少字节），不再硬编码。
5. 独立 verdict 文件是瘦身形状（无 strict_reading_note 等字段）——报告改用 run.json 内嵌的完整 verdict，并与独立文件交叉核对（verdict_file_match）。

## 验证

- 新测试 6/6 通过；全量套件见下。
- `validate_report.py` 15/15 通过（见 report_validation.json）。
