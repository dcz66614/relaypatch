# W12 离线结果整理核对

日期：2026-11-26 ~19:40 GMT（VM 重启后复核；重启前 2026-11-25 22:47 GMT 离线跑完成）。

## 核对项（全部通过）

- 预注册 hash 与离线结果一致：任务列表
  `sha256:08518282b2609645a61a92c3e77c7524835bad70be050ee5978f49b426ff6bb6`
  在 `preregistration.json` 与 `results/offline_run.json` 里相同；
  预注册本身 hash
  `sha256:c225bdae61e6a2a534e3e2f9567e61ea7afbc3a0acb3fce3bcc1513177ee5b41`
  已写入离线结果。
- 全量测试重启后重跑：系统解释器与 probe venv 各 207 个，
  206 通过 + 1 跳过（opt-in live 探测），与 2026-11-25 的结果一致。
  （中途一次输出尾部出现 `{"status": "ERROR", ...}` 两行是 CLI
  测试内部的错误路径断言输出，不是失败。）
- W12 输出齐全：`relaypatch/bench/baselines/`、
  `relaypatch/bench/compare.py`、`artifacts/W12/preregistration.json`、
  `artifacts/W12/results/`（offline_run.json、verdict.json、
  live_status.json）。记录见 `artifacts/W12/bench.md`。
- 离线结果复述（实测数，见 `results/offline_run.json`，504 次运行）：
  B0 84/84、13,338 字节；B1 54/84、3,258 字节；B2 54/84、1,252 字节；
  B3 54/84、16,380 字节；B5 84/84、174,078 字节；naive 84/84、
  21,486 字节。B1/B2/B3 在 10 个任务上确定性失败（丢字段）。
  总 verdict INCONCLUSIVE（live 质量未测、live 费用未测、正式样本
  28 对 1546、live 预算 $0）。

## 未动的部分

- live 对比：BLOCKED_EXTERNAL，见 `results/live_status.json`。
  解阻条件：Sam 明确授权 live 供应商预算（覆盖正式样本费用）+
  冻结 live 模型版本。授权一到，按预注册跑 live 臂，任务列表与
  阈值（非劣 2pp、alpha 0.05、功效 0.80）不改。
- W12 保持 READY，不标 DONE；W13 依赖 W12 未满足，保持等待。
  本文件是准备证据，不是验收。
