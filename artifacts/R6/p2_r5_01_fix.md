# RelayPatch R6：P2-R5-01 报告 reason 字段费用组成错误（修复前后对照）

- 工作目录：`~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`（以下路径均为相对路径）
- 方法：全部离线、零模型调用、不碰 ChatGPT、不派浏览器任务、不读 API 密钥、不做 live 调用、不上传 GitHub；所有数字以磁盘为准。
- 依据：GPT R5 裁决原文 `artifacts/R2/gpt_r5_verdict.md` §3（P2-R5-01）；费用 canonical 口径 `artifacts/R5/cost_interval_r5.md` §0 与 §3；R5 修复模式 `artifacts/R5/p2_r4_01_fix.md` §1.1–§1.2。

## 1. 来源链（逐层追踪）

| 层 | 位置 | 内容 |
|---|---|---|
| 生成器（源头） | `artifacts/W12/make_live3_results.py:292-316`（reason 构造）、`:665`（reconciled note） | 生成冻结 reason 字符串，含错误表述 |
| 冻结聚合文件 | `artifacts/W12/results/live3_run.json:280817`（`verdict.reason`）；同文件 `:386`（`ledger_check.reconciliation.first_attempt_costs_usd: "0.0226454"`）、`:393`（mechanism 文本） | 旧文原样落盘；另有独立冻结副本 `artifacts/W12/results/live3_verdict.json:5`（`reason`） |
| 报告构建器（报告的源头，旧） | `relaypatch/relaypatch/report.py:558`（旧，R5 轮次行号） | `"reason": verdict["reason"]`——原样复制冻结 reason |
| 报告 | `artifacts/W13/report.json:34`（旧） | 旧文；与同文件 `costs.reconciled_unit`（:201，正确拆分）与 limitations[1]（:616，正确拆分）直接矛盾 |
| 报告页 | `relaypatch/examples/report.html:17`（旧） | 旧文（由构建器渲染，旧 `render_html` 第 906 行附近） |

错误表述（GPT R5 §3 原文）：“first-attempt costs of re-attempted jobs 0.0226454”。不正确的原因：$0.0226454 实际是 $0.0196632 + $0.0029822 = $0.0226454，前者才是 249 笔重跑的首轮费用，后者是 51 笔单次调用孤儿结算。R5 已在报告的详细费用 limitation 中正确拆分，但顶部摘要仍保留旧说法。

数字来源（磁盘为准，Decimal 验算）：0.0196632 + 0.0029822 = 0.0226454；12.1305367 + 0.0226454 = 12.1531821。249 笔真重跑 / 51 笔单次调用孤儿的分类见 `artifacts/R3/attempt_reconciliation.md` §7①（249 diff rids + 51 orphan rids）与 `artifacts/R5/cost_interval_r5.md` §0、§3（“$0.0226454 = 重跑首轮 $0.0196632 + 孤儿单次 $0.0029822，不得再全部写成‘重跑首轮费用’”）。

## 2. 修复：选“提供修正后的 reason”（二选一的决定与理由）

GPT R5 §3 给出两种修法：(a) 在报告构建器中提供修正后的 reason；(b) 明确标记原始 frozen reason 为历史记录。**本轮选 (a)，不选 (b)。理由：**

1. 顶部摘要是本报告的现行主张，不是档案引文——把它标成“历史记录”仍会让读者在执行摘要处读到错误费用组成，达不到“禁止错误的费用组成重新进入报告”的要求。
2. 历史原文并未丢失：冻结的 `live3_run.json` / `live3_verdict.json` 原样保留旧 reason（见 §3 保留清单与 §6 未改动证明），任何人需要历史措辞都可以去冻结文件查。
3. 与 R5 修 `strict_reading_note` 的模式完全一致（`p2_r4_01_fix.md` §1.2）：构建器新增修正常量，`build_report()` 以修正文本替代冻结文本，冻结文件不动。
4. 修正后的 reason 与报告内已有的正确表述（`reconciled_unit`、limitations[1]）逐字一致，不再自相矛盾。

### 2.1 修复前后对照

**修复前（report.json:34，冻结记录原文）：**

> … reconciled total 12.1531821 USD is known-cost-only (JSONL priced 12.1305367 + first-attempt costs of re-attempted jobs 0.0226454); CPAO partial; …

**修复后（report.json:34，重建后；report.html:17 同步）：**

> live quality measured on the full formal sample (6805 tasks; every task-condition has scored runs); every primary comparison's one-sided 95% lower bound exceeds the -2 pp bound; BUT live cost NOT fully measured on the formal sample: 410 runs never got usage so their cost is unknown (never $0); held reservations 0.9551872 USD bound the gap; reconciled total 12.1531821 USD is known-cost-only (JSONL priced 12.1305367 + first-attempt costs of 249 re-attempted jobs 0.0196632 + single-call orphan settlements of 51 jobs 0.0029822; the two sum to 0.0226454); CPAO partial; invoice unknown. Cost completeness is a necessary condition for PASS (preregistration literal reading: INCONCLUSIVE unless live quality AND live cost are both measured); verdict INCONCLUSIVE.

除括号内的费用组成外，冻结句子的其余部分逐字保留（样本 6805 tasks、410 runs unknown、held $0.9551872、reconciled $12.1531821、INCONCLUSIVE 结尾均未动）。`verdict.verdict` 仍为 INCONCLUSIVE，未改。

**改动位置（报告的源头）：** `relaypatch/relaypatch/report.py` 新增 `CORRECTED_VERDICT_REASON` 常量（:79–90，含注释：冻结来源、拆分数值与出处、二选一的选择理由）；`build_report()` 中 `verdict.reason` 改为该修正文本（:591–598），不再原样复制冻结 reason。随后用 `python3 artifacts/W13/build_report.py` 重建 `report.json` 与 `report.html`。

## 3. 全仓 grep 清单（已修 vs 保留）

检索命令（排除 `.git` 与 `__pycache__`；`__pycache__` 下仅有一个 stale `.pyc` 含该数字，是 `test_live3_adjudicator.py` 的编译产物，随测试运行再生，不作统计）：

```bash
grep -rn "0\.0226454" . --exclude-dir=.git --exclude-dir=__pycache__
grep -rn "first-attempt costs of re-attempted" . --exclude-dir=.git --exclude-dir=__pycache__
```

结果：`"0.0226454"` 共 **82 行 / 37 个文件**；旧短语 `"first-attempt costs of re-attempted"` 共 **28 行 / 17 个文件**。先说明一个关键区分：**`$0.0226454` 这个数字本身没有错**——它是正确的合计（0.0196632 + 0.0029822）；错的只是“全部归为重跑首轮费用”这一归属。因此清单按“是否把 $0.0226454 全部写成重跑首轮费用、以及是否属于本轮报告侧”分类，而不是按数字出现与否分类。

### 3.1 已修（报告侧，本轮文件归属内）

| 文件 | 改动后状态 |
|---|---|
| `artifacts/W13/report.json:34` | reason 已是修正文本；`"0.0226454"` 仅出现在修正句“the two sum to 0.0226454”中；旧短语 0 命中 |
| `relaypatch/examples/report.html:17` | 顶部摘要已是修正文本；旧短语 0 命中 |
| `relaypatch/relaypatch/report.py` | 新增 `CORRECTED_VERDICT_REASON` 并在 `build_report()` 中替代；文件内旧短语出现 2 行，**均为注释中对冻结原文的引文**（:60 常量注释、:593–594 替代处注释），不是报告主张 |
| `artifacts/W13/validate_report.py` | 检查 19 的 guard 字符串（:294，`old_reason_phrase` 定义）1 行——为断言旧短语 absent 必须写出该字符串本身；报告文件内 0 命中由该检查强制 |
| `relaypatch/tests/test_report.py` | `TestR6Fixes` 的 `assertNotIn` 断言字符串 2 行（:371、:383）——为断言旧短语 absent 必须写出该字符串本身；其余 4 行 `"0.0226454"` 命中为修正组成的断言 |

### 3.2 保留——冻结 / 生成器（硬约束，绝不动）

| 文件 | 行 | 保留理由 |
|---|---|---|
| `artifacts/W12/results/live3_run.json` | `:280817` reason、`:386` `first_attempt_costs_usd: "0.0226454"`、`:393` mechanism 文本 | 冻结实验记录；GPT R5 §3 明确“不应为报告一致性篡改原始实验记录”。`:386` 字段值是合计金额本身（数值正确），其 R2 旧分类标签随冻结文件保留 |
| `artifacts/W12/results/live3_verdict.json` | `:5` reason | 冻结裁决记录的独立副本，同上 |
| `artifacts/W12/make_live3_results.py` | `:304`、`:316`、`:665` | 冻结聚合文件的生成器；硬约束“绝不改动”，改它会使冻结记录无法复现 |

### 3.3 保留——历史证据 / 已订正的引用 / 本轮归属外（未动）

| 文件 | 命中 | 保留理由 |
|---|---|---|
| `artifacts/W12/live3.md` | `0.0226454` 3 行；旧短语 2 行（:3 首行引文、:188 残留处理节） | :3 是冻结裁决记录引文；:188 已显式说明“以订正为准”。见 §7 残留：:188 中“report.json 亦为冻结记录原文照抄”一句在本轮后已过时，留待同步工作员处理，本轮不碰该文件 |
| `artifacts/W12/live3_cost_note.md` | 2 行 | 已是正确拆分（R4 订正，删除线 + 正文） |
| `artifacts/W12/reconciliation_check.py` | 旧短语 1 行（:58 print 标签） | 历史核对脚本，不在归属内 |
| `artifacts/R1/review_package.md` | `0.0226454` 3 行 | 已用删除线订正为拆分；见 §7 残留（:129 行“report.json 冻结记录原文照抄”一句已过时） |
| `artifacts/R2/evidence_c_prereg_timeline.md`、 `evidence_f_reconciliation.md`、 `evidence_g_source_map.md`、 `evidence_h_w13.md`、 `r2_evidence_index.md`、 `sensitivity.md`、 `gpt_r2_verdict.md`、 `gpt_r3_verdict.md`、 `gpt_r5_verdict.md` | 各 1–2 行；旧短语仅 `evidence_f_reconciliation.md:64`（冻结 reason 引文）与 `gpt_r5_verdict.md:18`（裁决原文引用本问题） | R2 历史证据与终审裁决原文存档；裁决原文尤其不得改写 |
| `artifacts/R3/adjudicator_fix.md`、 `attempt_reconciliation.md`（6 行）、 `attempt_reconciliation_summary.json`、 `build_attempt_ledger.py`、 `live3.md.pre-r3.bak`、 `live3_run.json.pre-r3.bak`、 `live3_verdict.json.pre-r3.bak`、 `make_live3_results.py.pre-r3.bak` | 旧短语见各 `.bak` 与 `adjudicator_fix.md:109`（冻结原文引文） | R3 历史证据与 pre-R3 备份；`attempt_reconciliation.md` 本身就是拆分的来源文件（正确表述） |
| `artifacts/R4/consistency_sweep.md`、 `cost_interval.md`（10 行）、 `cost_recompute.json`、 `drive_sha_check.md`、 `r4_send_draft.md`、 `recompute_cost_interval.py`、 `recompute_stdout.log` | 旧短语仅 `consistency_sweep.md:48` 与 `cost_interval.md`（3 行，均为“冻结原文不改写”的处置记录） | R4 历史核算文件；`cost_interval.md` 本身已是正确拆分。见 §7 残留（:177 J-3 行） |
| `artifacts/R5/cost_interval_r5.md`、 `r5_evidence_index.md` | 各 1 行 | R5 canonical 费用文件（正确拆分）与证据索引（问题登记） |
| `relaypatch/tests/test_live3_adjudicator.py` | `0.0226454` 1 行（:58 `first_attempt_costs=Decimal("0.0226454")`） |  adjudicator 测试的输入总值（合计金额本身正确），不是费用组成主张；不在本轮归属内，未动 |
| `tasks/NEXT_ACTION.md`、 `tasks/progress.json` | 各 2–3 行（正确拆分表述） | 任务归属明确不碰 `progress.json`、`NEXT_ACTION.md`，未动 |

## 4. 验证器新增检查 19 规范

`artifacts/W13/validate_report.py` 新增第 19 项检查（原有 18 项不动；文件头 docstring 新增第 10 条分组说明）：

| # | 检查名 | 断言内容 |
|---|---|---|
| 19 | `verdict_reason_fee_composition_correct` | `report.json` 的 `verdict.reason` 含 “first-attempt costs of 249 re-attempted jobs 0.0196632” 与 “single-call orphan settlements of 51 jobs 0.0029822” 与 “the two sum to 0.0226454”；旧短语 `"first-attempt costs of re-attempted jobs 0.0226454"` 在 reason、整个 `report.json`（`json.dumps(report)`）与 `report.html` 中均为 0 命中；修正的两个分量亦在 HTML 中出现；Decimal 验算 0.0196632 + 0.0029822 == 0.0226454；冻结的 `live3_run.json` 的 `verdict.reason` 仍含旧短语（即冻结记录未被改写——该断言把“冻结不动”也变成可检查的性质） |

位置：`artifacts/W13/validate_report.py:290-310`（检查体），docstring 见文件头第 10 条。

## 5. 验收结果（2026-11-29 R6 本轮实测）

```bash
python3 artifacts/W13/build_report.py        # 重建 report.json + report.html
python3 artifacts/W13/validate_report.py     # 19/19 通过（18 原有 + 1 新增）
cd relaypatch && python3 -m unittest discover -s tests   # Ran 278 tests，OK (skipped=1)
```

- 验证器 **19/19 通过**，新增第 19 项 `verdict_reason_fee_composition_correct` 为 PASS（详情：reason: 249 re-run first attempts $0.0196632 + 51 single-call orphans $0.0029822 = $0.0226454; old phrase absent from report.json / report.html; frozen live3_run.json reason untouched）。
- 全量套件 **Ran 278 tests，OK (skipped=1)**（R5 为 276 tests——GPT R5 裁决记载 276 通过、1 跳过；R6 新增 `TestR6Fixes` 2 个测试，278 = 276 + 2；跳过 1 项为既有跳过，非 R6 引入）。
- 回归测试：`relaypatch/tests/test_report.py` 新增 `TestR6Fixes`（2 个测试，:338 起）：(i) 构建器以修正 reason 替代冻结 reason（fixture 的 reason 为占位符 "fixture" 亦然），HTML 中旧短语 absent，冻结句其余部分（6805 tasks、reconciled $12.1531821、verdict INCONCLUSIVE）保留；(ii) reason 与费用 limitation / `reconciled_unit` 的拆分一致。

重建后 SHA-256 与大小（重建后实测）：

| 文件 | 大小 (B) | SHA-256 |
|---|---|---|
| `artifacts/W13/report.json` | 36,310 | `8a8114d3f687e4ffb9932d56a6eb9fbc58149182f00ac82056a03fd4bf46250c` |
| `relaypatch/examples/report.html` | 29,271 | `1fd5393f5eb18335999a35084d66da2146b59d112b8ec1339c08f11876fcd609` |
| `artifacts/W13/report_validation.json`（验证器写入） | 2,789 | `459e4ddc2f8c9b24fab47d9adf8c0012d48d2ef0a78702874de34ffb423a7734` |

改动源码 SHA-256 与大小（本轮终态）：

| 文件 | 大小 (B) | SHA-256 |
|---|---|---|
| `relaypatch/relaypatch/report.py` | 56,763 | `9463bdd51c952f7595a69d0f03b7be42a206341ae83813df8cad407778f49d2a` |
| `artifacts/W13/validate_report.py` | 16,801 | `9fca094cfd4c249ef5b97402aeefd2364e1e01570c4640628324ef615178d640` |
| `relaypatch/tests/test_report.py` | 17,628 | `d55c952de1f2b91670647096ba7c65a2fde1031869d5233342eba9c3d4d95e46` |
| `artifacts/R6/p2_r5_01_fix.md`（本文件，新） | P2-R5-01 修复对照；本文件不自引 SHA-256（自指失效），大小与 SHA-256 见本轮汇报 |

## 6. 逐文件改动对照表与未改动证明

| 文件 | 改动 |
|---|---|
| `relaypatch/relaypatch/report.py` | 新增 `CORRECTED_VERDICT_REASON`（:79–90）；`build_report()` 的 `verdict.reason` 改为修正文本（:591–598） |
| `artifacts/W13/validate_report.py` | 新增检查 19 `verdict_reason_fee_composition_correct`（:290–310）+ docstring 第 10 条 |
| `relaypatch/tests/test_report.py` | 新增 `TestR6Fixes`（2 个测试，:338 起）；import 增加 `CORRECTED_VERDICT_REASON` |
| `artifacts/W13/report.json` | 经构建器重建：`verdict.reason`（:34）修正；其余字段未动 |
| `relaypatch/examples/report.html` | 经构建器重建：第 17 行顶部摘要修正；其余未动 |
| `artifacts/W13/report_validation.json` | 验证器运行写入：19 项检查，全部通过 |
| `artifacts/R6/p2_r5_01_fix.md`（本文件，新） | P2-R5-01 修复对照 |

未改动（按任务归属与硬约束；以下 SHA 在改动前后两次实测一致）：

- `artifacts/W12/results/live3_run.json`：SHA-256 `2c47f9b3ae4937cac25ff5290c355d86798423ae7009026e10b93ee8bf5409aa`（改动前与重建后相同）；`verdict.reason` 仍含旧短语（验证器检查 19 亦断言此点）。
- `artifacts/W12/make_live3_results.py`：SHA-256 `77f48658d4e42651a8f7e2e6be97cab5d2dac0f5947c06918a0525094e14a180`（改动前与重建后相同；与 R3 adjudicator 修复后的 SHA 前缀 `77f48658…` 一致）。
- `artifacts/W12/results/live3_verdict.json`：未动（重建后 SHA-256 `8957569f7138ea55d11d894d120175564c1e6e816a480ca213761d0eaa4ce447`）。
- 根 `MANIFEST.sha256`：未重写、未动。
- 未碰：`verifiers.py`、`test_recovery.py`、wheel、根 `MANIFEST.sha256`、`tasks/progress.json`、`tasks/NEXT_ACTION.md`、`review_package.md`、总清单、`live3.md`、`release_decision.md`、`README.md`。

## 7. 残留（必须如实说明，不得谎称已修）

1. **三处跨文件引用在本轮后已过时，但不在本轮文件归属内，未改——留待同步工作员处理：** 它们都写着 `report.json` 的 `verdict.reason` 是“冻结记录原文照抄”，本轮后已不再成立（报告侧已是修正文本，冻结原文只留在 `live3_run.json` / `live3_verdict.json` 里）。
   - `artifacts/W12/live3.md:188`（“`artifacts/W13/report.json` 的 `verdict.reason` 亦为冻结记录原文照抄（构建器原文复制），以 limitations 中的 R4 订正为准”）；
   - `artifacts/R4/cost_interval.md:177`（J-3 行，同义表述）；
   - `artifacts/R1/review_package.md:129`（“`report.json` 的 `verdict.reason`（冻结记录原文照抄）”）。
   建议同步措辞：改为“R6 已修报告侧：`report.json` / `report.html` 的 `verdict.reason` 改为正确拆分（重跑首轮 $0.0196632 + 孤儿单次 $0.0029822），见 `artifacts/R6/p2_r5_01_fix.md`；冻结的 `live3_run.json` 原文未改写。”
2. **冻结文件仍含旧表述**（见 §3.2）：任何直接读冻结 `live3_run.json` / `live3_verdict.json` 的 `reason` 的人仍会看到旧说法；报告侧（report.json / report.html）已是正确表述。若终审要求冻结文件本身也改，需主协调员另行授权（改写冻结聚合文件与生成器，并重新冻结 SHA 清单）；R6 不擅自改写。
3. **`live3_run.json` 的 `ledger_check.reconciliation` 字段**（`first_attempt_costs_usd: "0.0226454"`、`re_attempted_jobs: 300`）沿用 R2 旧分类（300 个重跑作业）——数值是合计，分类标签是旧的；随冻结文件保留，见 R4 `cost_interval.md` :221 的同一定夺。
4. **本轮只修 P2-R5-01**：GPT R5 的另两个阻断（P1-R5-01 非 root degraded tier 无文件隔离；P1-R5-02 新 wheel 双供应商 live probe 未执行）不在本轮任务内，未动。
