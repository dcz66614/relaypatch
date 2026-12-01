# W14 发行候选验收（DONE，2026-11-28 ~20:5x GMT）

## 交付物

- `artifacts/W14/release_candidate/` — 发行候选目录：重建的 wheel（103,662 B，sha256 `a0c54013acdacfb7…`）、`install_matrix.json`（13 步全过）、`live_probe_evidence.json`（双供应商实测）、`negative_cases.json`（9/9）、`config_check.json`、`savings_sweep.json`（0 意外命中）。
- `artifacts/W14/capability_matrix.json` — 能力表（`make_capability_matrix.py` 派生）。
- `artifacts/W14/release_decision.md` — 发行决定：实验性交接诊断库，待发布（无外部发布授权；终审 + 上传由主 agent 执行，PASS 才公开）。
- `artifacts/W14/accept_release_candidate.py`、`run_rc_live_probe.py`、`run_rc_negative_cases.py`、`make_capability_matrix.py` — 验收脚本。
- `relaypatch/validation/package-check.json` — 已刷新（旧文件记的 wheel hash/大小与实际 dist 文件不符）。
- 代码改动：`relaypatch/relaypatch/cli.py`（`packaged_data` 列出 `*.html`）+ `relaypatch/tests/test_cli.py`（回归测试）+ `relaypatch/pyproject.toml`（data-files 加 `*.html`）。

## 验收过程

1. 第一轮验收：13 步中 11 步过，2 步失败——`packaged_data` 只返回 2 个 examples（report.html 被 `*.json` glob 藏住；wheel 里其实有）；savings 扫描 9 条“命中”全是诚实表述（扫描的允许表写得太严）。live 探针当时已通过（$0.0001388）。
2. 修掉两处（cli.py glob、扫描分类），回归测试通过；第二轮验收：packaged_data 过了，扫描仍有 3 条命中（诚实标记大小写 bug：标记 `"provider_savings": None` 与小写化后的行不匹配）；live 探针因证据文件已存在被拒写（脚本的防覆盖门，无花费）。
3. 修扫描标记（全小写 + 加 "does not call models"）；第三轮验收 13 步全过（exit 0），live 探针重跑通过（$0.0001054）。
4. 随后发现第二、三轮的证据文件含供应商报错原文（打码的假测试 key，非真实凭证）；修探针脚本（认证探针只记结果码，不存报错原文），删两份旧证据，单独重跑探针通过（$0.0001198），新证据 grep 无 sk- 字串。
5. W14 live 探针总花费约 $0.00036（3 次成功调用：$0.0001388 + $0.0001054 + $0.0001198；均为 list-price 估计，invoice unknown）。

## 实测数字（第三次探针，从已安装 wheel）

- openai gpt-6-luna：74 输入 / 40 输出 token（16 reasoning），$0.0000274，1.6 秒，票据通过，revision unknown。
- deepseek deepseek-flash（官方 API）：116 输入 / 36 输出 token（23 reasoning），$0.000078，0.9 秒，票据通过，revision unknown。
- 坏 key 认证探针：两供应商均按预期 authentication_error，无重试、无费用。
- 预算门：$0.01，实际 $0.0001198。

## 验证

- 全量套件 247 测试（246 过 + 1 跳过）双解释器通过（cli.py 改动后重跑）。
- RC 验收脚本第三轮 exit 0，13 步全过；证据文件无 sk- 字串（grep 核实）。
- 能力表：openai/deepseek 已探针，anthropic/gemini 未探针，tools/session 全未探针，native 全 false。
