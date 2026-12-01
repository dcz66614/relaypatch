# RelayPatch 公开上传清单

状态：准备就绪，**待 W14 发行候选验收 + FINAL_VERDICT: PASS 后执行**。
现在上传为时尚早（W12 live 未跑、W13/W14 未做），本清单只把步骤、
上传集与卡点一次定好。

## 上传目标

- 仓库：`dcz66614/relaypatch`（拟用名；仓库不存在须新建。RelayLint
  的教训：连接器建仓曾报 403，须走云端浏览器在 github.com 手动建）。
- 可见性：**公开**（Sam 2026-11-25 00:57 GMT：“公开 都公开”）。
- License：**Apache-2.0**（交付包自带 license；W07 已定：Sam 的 MIT
  决定只覆盖 P 系列，RelayPatch 独立，不改）。
- 路线：云端浏览器（VM GitHub 会话；Sam 2026-11-25 01:02 GMT：
  “你的虚拟机登录过 GitHub，走你虚拟机就行”）。不等他回电脑用 Chrome。
  上传前当场核对云端浏览器 GitHub 登录状态（会话会过期）。

## 上传集（3,304 个文件、2.9 MB，2026-11-26 ~19:40 GMT 清点）

- 包括：交接根目录全部文档（00/01/02/03/04/05/06/07、AGENTS.md、
  reviews/、launch/、tasks/）、`relaypatch/` 源码包
  （含 contracts、examples、bench、tests）、`artifacts/` 全部证据
  （`.md`、`.json`、日志）。
- 排除（`.gitignore` 已列）：`.venv-probe/`、`relaypatch/build/`、
  `relaypatch/dist/`（wheel 由干净环境重建）、
  `relaypatch/relaypatch.egg-info/`、`__pycache__`/`*.pyc`、
  `*.sqlite3`/`*.db`（ledger 只留 JSON 证据）。
- **绝不包括**：`~/workspace/user/files/` 下的两份明文密钥文件
  （openai_apikey.txt、deepseek_apikey.txt）。

## 执行步骤（PASS 后按顺序做）

1. 重扫 secrets：按 `artifacts/R1/secrets_sweep.md` 的方法重跑一遍
   （只对扫当时的树有效；W14 之后新增文件须在内）。任何真密钥命中
   即停。
2. 确认 `tasks/progress.json` 为 W14 DONE、overall R1 完成；
   确认终审 FINAL_VERDICT: PASS 已取回（带对话链接与完整回复）。
3. 云端浏览器新建公开仓库 `dcz66614/relaypatch`（Apache-2.0，
   不初始化 README/.gitignore/license——内容从本地推）。
4. 按 API/网页两路上传（参考 RelayLint/Windows Bridge 的分批做法，
   避开单批过大 413）：先 API 推源码与文档，再网页传剩余大文件
   （如有）。每批核对远端 blob SHA 与本地一致。
5. 干净环境验证：从远端 clone，建干净 venv，`pip install` 后跑
   `--help`、`demo`、`verify`、`demo-full`，确认 OFFLINE_VERIFIED。
6. 登出状态验证：公开可见性（匿名打开仓库页可见）、HEAD 正确、
   license 显示 Apache-2.0。
7. 向主聊天汇报：仓库链接、文件数、验证结果。

## 卡点：W12 live 预算（唯一待 Sam 决定的事项）

- 现状：live 预算 $0，W12 live 对比 BLOCKED_EXTERNAL，结论
  INCONCLUSIVE；W12 不标 DONE；W13 依赖 W12 未满足；W14 依赖
  W12/W13 未满足。
- 需要 Sam 决定：**明确的 live 供应商预算（覆盖正式样本费用）+
  冻结的 live 模型版本**。W09 的 $1 预算只覆盖探测本身，不能挪用。
- 一到授权，立即按 `artifacts/W12/preregistration.json` 跑 live 臂
  （实验 ID RP-W12-20261125；任务列表 hash 已冻结，阈值非劣 2pp、
  alpha 0.05、功效 0.80、正式 N 目标 1546；不改任务、不改阈值）。
  live 跑完 → W12 验收 → W13 → W14 → 终审 → 按本清单上传。
- 预算未到之前：不花钱、不跑 live、不放宽标准；其余工作（本清单
  全部内容）已做完，不停工。
