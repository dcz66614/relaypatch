# W12 live 后验证（2026-11-26 ~20:55 GMT）

Live 运行已完成（2026-11-26 20:26:15Z–20:38:08Z，1008 次调用，713 通过，定价 $0.180724）。
本文件记录 live 完成后的全量验证结果。日志在 `artifacts/W12/verify_live/`。

## 结果

| 检查 | 结果 | 日志 |
|---|---|---|
| bundle_manifest | FAIL（预期，见下） | bundle_manifest.log |
| plan | PASS，exit 0 | plan.log |
| 全量测试（系统 python） | 229 个，OK（skipped=1），exit 0 | tests_sys.log |
| 全量测试（probe venv） | 229 个，OK（skipped=1），exit 0 | tests_probe.log |
| demo | exit 0，model_calls_performed 0 | demo.log |
| verify | PASS，exit 0 | verify.log |
| 独立合同 | 5/5 OK，exit 0 | contracts.log |

备注：contracts 首次跑时因漏加 PYTHONPATH 报 ModuleNotFoundError（exit 1），
按 bootstrap 的做法补上 PYTHONPATH=relaypatch 后重跑，5/5 OK。这是我方调用错误，不是产品失败。
测试日志尾部的 REFUSED probe JSON 与两行 demo-full/verification ERROR 是 CLI 测试内部的
错误路径断言输出（见 offline_check.md），不是失败。

## bundle_manifest：10 个不匹配，不是 3 个（纠正旧记录）

`tools/verify_bundle.py` 报 FAIL，files_checked 95，不匹配 10 个：

- relaypatch/.gitignore（2026-11-24）
- relaypatch/README.md（2026-11-23）
- relaypatch/dist/relaypatch-0.0.1-py3-none-any.whl（2026-11-23）
- relaypatch/pyproject.toml（2026-11-23）
- relaypatch/relaypatch/__main__.py（2026-11-23）
- relaypatch/relaypatch/canonical.py（2026-11-22，W01）
- relaypatch/relaypatch/runtime.py（2026-11-22）
- relaypatch/relaypatch/store.py（2026-11-22）
- tasks/NEXT_ACTION.md（2026-11-26 19:42，R1 准备时同步）
- tasks/progress.json（2026-11-26 19:42，R1 准备时同步）

此前记录称“恰好 3 个不匹配（progress.json、NEXT_ACTION.md、canonical.py）”是过时的：
10 个文件全部在 live 授权（2026-11-26 20:11 GMT）之前最后修改，live 臂没有新增任何不匹配。
不匹配集 = 交付后已验收的 W01–W12 工作改动的文件；MANIFEST.sha256 是交付时冻结快照，
按规则绝不重写。结论不变：manifest FAIL 是预期的冻结快照状态，不是回归。

## 结论

- 代码与离线验证全部通过；live 证据完整（见 live.md、results/live_run.json）。
- W12 保持 READY，不标 DONE；verdict INCONCLUSIVE（正式样本 28 对保守重算 6,805）。
- W13 仍等待 W12。
