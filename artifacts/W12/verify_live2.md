# W12 live2 样本扩充验证（2026-11-28）

本段只做样本扩充与冻结，不跑 live。授权：Sam 2026-11-28 13:01 GMT
（RelayPatch 侧聊天）“继续跑测试 没问题了就提交”；2026-11-26 “没有预算
跑就完了”仍有效。

## 结果

| 检查 | 结果 | 日志 |
|---|---|---|
| bundle_manifest | FAIL（预期，冻结快照；仍为此前记录的 10 个不匹配，本段新增 0 个） | bundle_manifest.log |
| plan | PASS，exit 0 | plan.log |
| 全量测试（系统 python） | 241 个，OK（skipped=1），exit 0 | tests_sys.log |
| 全量测试（probe venv） | 241 个，OK（skipped=1），exit 0 | tests_probe.log |
| demo | exit 0，model_calls_performed 0 | demo.log |
| verify | PASS，exit 0 | verify.log |
| 独立合同 | 5/5 OK，exit 0 | contracts.log |
| live2 任务校验 | 19/19 检查通过（见下） | validate_live2.stdout |
| live2 成本预估 | **$172.68，超过 $100 止损线，exit 2** | estimate_live2.stdout |

测试日志尾部的 REFUSED probe JSON 与两行 demo-full/verification ERROR
是 CLI 测试内部的错误路径断言输出（见 offline_check.md），不是失败。

## live2 任务校验（validate_live2_tasks.py，40,830 次离线运行）

- 6,805 个任务：协议 3,889（16 冻结 + 3,873 新）、结构化 2,916（12 冻结 + 2,904 新）；
  holdout 1,944 / calibration 4,861；原 28 个 split 不动。
- 任务列表 hash `sha256:221045bf9907f000e6085fa3a038b925a067864ece457eaa71b02dd3262549a8`；
  冻结 28 个逐字节未动（hash 仍为 `sha256:08518282b2609…`）。
- 多余材料：协议新任务 484/3,873（12.50%）、结构化新任务 1,936/2,904（66.67%）、
  全体 2,430/6,805（35.71%）；去重 digest 全集唯一；最终列表剔除 0 个
  （生成期重抽 11 次，全是 empty_table 小取值空间碰撞）。
- B0 / naive / B5 各 6,805/6,805 全过；B1/B2/B3 各失败恰好 2,430 个，
  失败集与多余材料任务集逐项相等。
- 评分器模板分发回归：推广前后原 28 个逐项比对（B0/B1 材料）全部相同。

## 成本预估与阻塞

`estimate_live2_cost.py`（与 live1 估计器同一方法，800 输出 token/次、
峰时价）估算 244,980 次调用 **$172.68**，超过 $100 止损规则，exit 2。
预注册 `live2_preregistration.json` 已如实记录 `guard_passed: false` 与
`live_run_blocked: true`。交叉核对：live1 实测 $0.000179/次，线性外推约 $43.92；
按实测 252 输出 token/次重算约 $58.57（峰时）/~$38（谷时）。
800-token 假定未被事后改动以迎合止损线。**live 运行不得启动，等成本问题定夺。**

## 冻结文件

- `artifacts/W12/live2_tasks.json`
- `artifacts/W12/live2_preregistration.json`（RP-W12-20261128-live2）
- 校验：`artifacts/W12/live2_tasks_validation.md`、`live2_validation.json`
- 生成器/校验器/估计器：`generate_live2_tasks.py`、`validate_live2_tasks.py`、
  `estimate_live2_cost.py`、`make_live2_preregistration.py`
- 新测试：`relaypatch/tests/test_bench_live2.py`（12 个）

## 结论

- 样本扩充与冻结完成；W12 保持 READY，不标 DONE；verdict 仍 INCONCLUSIVE
  （live2 还没跑）。
- W13 仍等待 W12。
- 下一步决策：成本预估 $172.68 vs $100 止损线——接受保守估计、重定估计方法，
  或等 Sam 拍板；定夺前不要启动 live 运行。
