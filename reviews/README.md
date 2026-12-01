# 独立审查证据

`code_review.md` 保留发现、最小复现与修复后复核。`technical_review.md` 为设计审查。`design_baseline_reviewed.md` 是当时被审阅的历史快照，不能覆盖最新规格。

`evidence/` 同时保留修复前失败与修复后通过的日志，后缀 `after_fix` 为修复后。原始运行路径描述当时环境，不要求在接管机器重建同一路径。当前两项代码缺陷均已关闭。

从交接根目录运行 `python tasks/bootstrap.py` 即可执行最终核心与独立合同检查，无需手动设置导入路径。不要运行旧快照去覆盖当前代码，也不要删除失败前证据。
