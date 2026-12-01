# RelayPatch 公开上传前 Secrets Sweep

日期：2026-11-26 ~19:40 GMT。范围：交接根目录全部文件
（`--exclude-dir=__pycache__`、`--exclude-dir=.venv-probe`、
`--exclude='*.sqlite3'` 的文本扫描 + sqlite 二进制 grep +
docx 解包扫描）。只记数量与文件，不抄任何匹配值。

## 结果：CLEAN（无真密钥）

| 模式 | 命中文件数 | 说明 |
| --- | --- | --- |
| `sk-` | 26 | 见下：全部为已知假值/占位，见长度核对 |
| `AKIA` | 0 | |
| `ghp_` | 0 | |
| `github_pat_` | 0 | |
| `xoxb-` | 0 | |
| `BEGIN PRIVATE KEY` / `BEGIN RSA` / `BEGIN OPENSSH` | 0 | |
| `api_key = "..."` / `password = ...` 赋值形 | 0 | |
| sqlite DB 内 `sk-`（probe_costs.sqlite3、probe_costs_6luna.sqlite3） | 0 | |
| docx 内 `sk-`（01_PROJECT_PROPOSAL.docx、02_EXECUTION_PLAN.docx） | 0 / 1 行 | 见下 |

## `sk-` 长度核对（值不抄，只记长度）

树内全部 `sk-` token 的长度分布：3（10 个）、4（81 个）、7（6 个）、
8（6 个）、9（5 个）、10（1 个）、11（3 个）、16（1 个）、20（1 个）、
24（2 个）。最长 24 字符。

两份真密钥的长度：OpenAI 文件 164 字节、DeepSeek 文件 35 字节
（单行、`sk-` 开头、无内部空白）。**树内没有任何长度为 35 或 164
的 `sk-` token**，即两份真密钥均未进入上传集。长度 ≥16 的三个
token 分别位于 `03_TECHNICAL_SPEC.md`、`adapters/probe.py`、
`tests/test_adapters.py`，均为已知测试假值（含 `sk-probe-invalid-key`，
探测脚本的无效密钥用例）。docx 里的一处长度为 8，是占位写法，
且两份 docx 均来自 2026-11-21 的原始交接包（密钥 11-24 才上传，
不可能在内）。

## 排除项（不在上传集内）

- 两份明文密钥文件在 `~/workspace/user/files/`（openai_apikey.txt、
  deepseek_apikey.txt），不在交接根目录内；上传时不得带入。
- `.venv-probe/`（openai SDK 3.57.0 安装）、`relaypatch/build/`、
  `relaypatch/dist/`（wheel 是构建产物，上传源码后由 CI/干净环境重建）、
  `relaypatch/relaypatch.egg-info/`、`__pycache__/` 均在
  `relaypatch/.gitignore` 排除之列，不上传。
- 唯一命中的 `.pem` 是 venv 内 certifi 的 `cacert.pem`（公开 CA
  bundle），随 venv 一起排除。
- `artifacts/W09/probe_costs*.sqlite3`：二进制 ledger，无 `sk-`，
  但上传集只保留其 JSON 证据（live_request_evidence*.json 已验证
  无 `sk-`），sqlite 文件本身不上传。

## 结论

上传集（交接根目录减去上述排除项及 `__pycache__`/`*.pyc`/`*.sqlite3`，
3,304 个文件、2.9 MB）无真密钥、
无私钥、无云厂商凭据。**上传前仍须在上传当时重扫一次**（本扫只
对 2026-11-26 ~19:40 GMT 的树有效；之后新增文件不在此结论内）。
