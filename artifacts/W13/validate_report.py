"""W13: independently validate the local report and its HTML rendering.

Run from the handoff root (no network, no model calls, no spend):

    python3 artifacts/W13/validate_report.py

Checks, all against the original evidence (not the report's own claims):

1. Every headline number in report.json equals the frozen live3_run.json
   aggregates (per-condition runs/passed/cost, totals, verdict, and the
   three primary comparisons within 0.01 pp).
2. The HTML contains the same headline display strings, the verdict, and
   the reconciled cost.
3. The HTML carries no <script>, no <link>, no <img>, no external
   reference (no http/https src or href, no javascript: URI), and no
   secret pattern (sk- tokens, AKIA, ghp_, github_pat_, xoxb-, private
   key headers).
4. Unknown costs are rendered as "unknown", never as zero.
5. The trace replays offline: the P07 payloads are rebuilt and the four
   recorded answers are re-scored with the runner's own deterministic
   code, and the results match both the report's trace and the JSONL
   records. The replay uses bench functions directly, not report.py.
6. Every headline figure carries its unit and sample size.
7. (R5, P2-R4-01 (a)) The strict-reading note agrees with the failures
   note: the 263 harness-error runs count in the denominator as failures
   (S0); only the S2a sensitivity recomputes from-denominator-excluded.
   The old phrase "harness-error runs excluded and listed" appears
   nowhere in the report or the HTML. (The cpao_unit phrase
   "unknown-cost runs excluded" is a different, correct statement about
   fee-unknown runs and must stay.)
8. (R5, P2-R4-01 (b)) The R5 upper bounds ($14.7016561 / $22.8509746 /
   $26.3923396, G3 split $1.1534336 / $0.9289728) agree across the
   report's fee limitation, live3.md, and release_decision.md; the R4
   figures ($15.6306289 / $23.7799474 / $27.3213124) no longer appear as
   live3 totals, and $13.5482225 / $21.6975410 appear only as the
   fallback if the G3 split attribution is overturned.
9. (R5, P2-R4-01 (c); R7, P2-R6-02 revision; R15 status sync)
   release_decision.md records the core negative cases as 10/10
   (not 9/9); its R15 supplement (2026-11-30) states that W11 is
   CLOSED (limited restricted-execution-environment scope,
   FINAL_VERDICT: PASS, P1-R8-02 CLOSED). The R7 section's
   "W11 is NOT CLOSED" (sub-netns descendants survive the sweep,
   P1-R6-01 OPEN) is pre-R15 history now: it must still be present
   in the pre-R15 sections (history preserved, not deleted) and
   must not appear in the R15 section. The R5 "all three
   implemented" wording is outdated; the outdated phrases
   ("三项均已实现", "不再为发行阻断", "进程树整体终止",
   "超时终止整个进程树", "三项已关闭") appear nowhere in the
   current (non-history) sections, which are everything before
   "## R5 更新" plus everything from "## 决定" onward; the old
   "still pending" (仍待补) wording appears nowhere in the file.
   The R5 history section keeps the old wording as a historical
   record and is excluded from the current-section checks.
10. (R6, P2-R5-01) The verdict.reason fee composition is correct in
    both report.json and the HTML: re-run first attempts $0.0196632
    (249 jobs) + single-call orphan settlements $0.0029822 (51 jobs),
    the two summing to $0.0226454. The old phrase "first-attempt costs
    of re-attempted jobs 0.0226454" appears nowhere in either report
    file. The frozen live3_run.json reason is intentionally left
    untouched and still carries the old phrase (it is the historical
    record, not the report's claim).
11. (R7, P2-R6-02; R15 status sync) W11 status is consistent with the
    measured evidence (check w11_status_consistent_with_evidence):
    Worker A's evidence file artifacts/R7/p1_r6_01_fix.md must exist
    and carry exactly one "P1-R6-01 PATH: (a)" or "P1-R6-01 PATH: (b)"
    marker line plus a non-empty "P1-R6-01 OUTCOME: ..." line;
    release_decision.md's R15 supplement (2026-11-30) must state
    W11 CLOSED (limited restricted-execution-environment scope),
    P1-R8-02 CLOSED and FINAL_VERDICT: PASS, and the R15 verdict
    file artifacts/R15/gpt_r15_verdict.md must state the same three;
    the R7-era "W11 全部执行安全性质 NOT CLOSED" must survive only
    in the pre-R15 sections, as history, never in the R15 section;
    release_decision.md's current sections must state the retained
    limitations (/tmp 外部工作树可读, /etc/crontab 未行使, degraded
    宿主拒绝全部验证) and must match the declared path — (a)
    requires the all-descendants mechanism wording ("覆盖全部后代进程")
    and no withdrawal wording, (b) requires withdrawal wording and
    no whole-tree promise; and verifiers.py must contain no
    whole-tree termination wording. A missing evidence file, verdict
    file or marker fails the check (fail-closed). This check
    cross-checks three independent files (evidence file +
    release_decision.md + R15 verdict) instead of matching fixed
    text in one file.

Writes artifacts/W13/report_validation.json.
"""

from __future__ import annotations

import json
import re
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "relaypatch"
sys.path.insert(0, str(PROJECT))

W12 = ROOT / "artifacts" / "W12"
W13 = ROOT / "artifacts" / "W13"

SECRET_PATTERNS = [
    r"sk-[A-Za-z0-9]{20,}",
    r"AKIA[0-9A-Z]{16}",
    r"ghp_[A-Za-z0-9]{20,}",
    r"github_pat_[A-Za-z0-9_]{20,}",
    r"xox[baprs]-[A-Za-z0-9-]{10,}",
    r"BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY",
]


# R7, P2-R6-02; R15 status sync: W11 status must agree with the measured
# evidence, not with fixed text in one file. The history sections
# (R3/R4/R5 updates) keep their R5 wording as a historical record; only
# the current sections count: everything before "## R5 更新" plus
# everything from "## 决定" onward. Since R15 (2026-11-30) the current
# W11 status is CLOSED (R15 supplement + R15 verdict); the R7-era
# "W11 全部执行安全性质 NOT CLOSED" is pre-R15 history: it must still
# be present after the R15 section, and must never appear inside it.
W11_CURRENT_FORBIDDEN = (
    "三项均已实现",
    "不再为发行阻断",
    "进程树整体终止",
    "超时终止整个进程树",
    "三项已关闭",
)
W11_WITHDRAWAL_PHRASES = (
    "撤回进程树完整终止的承诺",
    "撤回进程树整体终止的承诺",
    "不再承诺进程树完整终止",
    "不再承诺进程树整体终止",
)
W11_RETAINED_LIMITATIONS = (
    "/tmp 外部工作树可读",
    "/etc/crontab 未行使",
    "degraded 宿主拒绝全部验证",
)
# Whole-tree wording in verifiers.py. Deliberately NOT included:
# "process-tree termination" / "_terminate_process_tree" — those name
# the killpg + sweep mechanism, whose scope the R7 wording patch
# redefines; only the "whole" claim is forbidden here. And bare
# "cgroup" is not used as the (a) signal: "无 seccomp/cgroups" already
# contains it, so the (a) signal is the "覆盖全部后代进程" wording.
W11_VERIFIERS_FORBIDDEN = (
    "whole process tree",
    "whole-tree termination",
    "whole-tree",
    "kills the whole tree",
    "kill the whole process tree",
)


def _normalize_ws(text: str) -> str:
    """Collapse all whitespace runs to single spaces (docstrings and
    comments wrap lines, so a phrase may span a line break)."""
    return re.sub(r"\s+", " ", text).lower()


def _current_decision_text(decision_text: str) -> str | None:
    """Current (non-history) sections of release_decision.md, or None
    if the section headings the split depends on are missing."""
    r5_idx = decision_text.find("## R5 更新")
    decide_idx = decision_text.find("## 决定")
    if r5_idx < 0 or decide_idx < 0 or decide_idx <= r5_idx:
        return None
    return decision_text[:r5_idx] + decision_text[decide_idx:]


# R15 (2026-11-30): the current W11 status. The R15 supplement must
# state W11 CLOSED (limited restricted-execution-environment scope),
# P1-R8-02 CLOSED and FINAL_VERDICT: PASS, and must NOT restate the
# old NOT CLOSED status; the R7-era NOT CLOSED wording survives only
# in the pre-R15 sections, as history — it must be preserved there,
# not deleted.
W11_R15_CLOSED_REQUIRED = (
    "W11 整体执行安全合同 CLOSED",
    "P1-R8-02 CLOSED",
    "FINAL_VERDICT: PASS",
    "受限执行环境",
)
W11_NOT_CLOSED_LITERAL = "W11 全部执行安全性质 NOT CLOSED"


def _r15_section_text(decision_text: str) -> tuple[str | None, str | None]:
    """The R15 supplement section of release_decision.md and the text
    after it, or (None, None) when there is no R15 section.

    R15 (2026-11-30, Worker A) is the dated supplement recording the
    R15 final review PASS; it is the newest section, so it carries the
    current W11 status. Everything after it is pre-R15 history.
    The section ends at the next heading (level 1 or 2).
    """
    start = decision_text.find("## R15 补记")
    if start < 0:
        return None, None
    lines = decision_text[start:].splitlines()
    section_lines = [lines[0]]
    rest_start = None
    for idx, line in enumerate(lines[1:], start=1):
        if line.startswith("# ") or line.startswith("## "):
            rest_start = idx
            break
        section_lines.append(line)
    section = "\n".join(section_lines)
    rest = "\n".join(lines[rest_start:]) if rest_start is not None else ""
    return section, rest


def _r15_w11_status_ok(decision_text: str) -> tuple[bool, str]:
    """Current W11 status per the R15 supplement: CLOSED, with the
    pre-R15 NOT CLOSED wording preserved as history only. Any missing
    piece fails (fail-closed)."""
    section, rest = _r15_section_text(decision_text)
    if section is None:
        return False, "no ## R15 补记 section in release_decision.md"
    if W11_NOT_CLOSED_LITERAL in section:
        return False, "R15 section still states W11 NOT CLOSED"
    missing = [p for p in W11_R15_CLOSED_REQUIRED if p not in section]
    if missing:
        return False, f"R15 section lacks {missing}"
    if rest is None or W11_NOT_CLOSED_LITERAL not in rest:
        return False, ("pre-R15 W11 NOT CLOSED history missing: the old "
                       "status wording must be preserved, not deleted")
    return True, ("W11 CLOSED (R15, limited restricted-execution-"
                  "environment scope); pre-R15 NOT CLOSED kept as history")


def check_w11_status_consistent_with_evidence(
        decision_text: str, evidence_text: str | None,
        verifiers_text: str | None,
        verdict_text: str | None) -> tuple[bool, str]:
    """Check 20: W11 status claims agree with the measured evidence.

    evidence_text is the content of artifacts/R7/p1_r6_01_fix.md
    (None when the file is missing); verifiers_text is the content of
    relaypatch/relaypatch/verification/verifiers.py (None when missing);
    verdict_text is the content of artifacts/R15/gpt_r15_verdict.md
    (None when missing). Returns (passed, detail). Any missing input
    fails (fail-closed). Since R15 the expected current status is
    CLOSED: the R15 supplement in release_decision.md and the R15
    verdict must both state it, while the R7-era NOT CLOSED wording
    survives only in the pre-R15 sections, as history.
    """
    if evidence_text is None:
        return False, "evidence file artifacts/R7/p1_r6_01_fix.md missing"
    paths = set()
    outcome = ""
    for line in evidence_text.splitlines():
        stripped = line.strip()
        if stripped in ("P1-R6-01 PATH: (a)", "P1-R6-01 PATH: (b)"):
            paths.add(stripped[-2])
        elif stripped.startswith("P1-R6-01 OUTCOME:"):
            outcome = stripped[len("P1-R6-01 OUTCOME:"):].strip()
    if len(paths) != 1:
        return False, ("P1-R6-01 PATH marker missing or ambiguous: "
                       f"{sorted(paths)}")
    if not outcome:
        return False, "P1-R6-01 OUTCOME marker missing or empty"
    path = next(iter(paths))
    current = _current_decision_text(decision_text)
    if current is None:
        return False, ("release_decision.md section headings "
                       "(## R5 更新 / ## 决定) missing")
    # Backticks are formatting, not content: a path written as `/tmp`
    # must still match the "/tmp 外部工作树可读" limitation phrase.
    plain = current.replace("`", "")
    norm = _normalize_ws(plain)
    if "## r7 更新" not in _normalize_ws(decision_text.replace("`", "")):
        return False, "no ## R7 更新 section in release_decision.md"
    for required in ("P1-R6-01", "子 netns"):
        if required not in plain:
            return False, ("release_decision.md current sections lack "
                           f"{required!r}")
    # R15 (2026-11-30): the current W11 status is CLOSED. The R7-era
    # NOT CLOSED wording is history now: it must survive only in the
    # pre-R15 sections, never in the R15 section itself.
    r15_ok, r15_detail = _r15_w11_status_ok(decision_text)
    if not r15_ok:
        return False, r15_detail
    # The R15 verdict file is the independent second source for the
    # current status: it must state the same PASS / CLOSED verdict.
    if verdict_text is None:
        return False, "R15 verdict file artifacts/R15/gpt_r15_verdict.md missing"
    for required in ("FINAL_VERDICT: PASS", "P1-R8-02 CLOSED",
                     "W11 整体执行安全合同 CLOSED"):
        if required not in verdict_text:
            return False, f"R15 verdict lacks {required!r}"
    missing_limits = [lim for lim in W11_RETAINED_LIMITATIONS
                      if lim not in plain]
    if missing_limits:
        return False, ("retained limitations missing from "
                       f"release_decision.md: {missing_limits}")
    forbidden = [p for p in W11_CURRENT_FORBIDDEN if p in norm]
    if forbidden:
        return False, f"outdated W11 wording in current sections: {forbidden}"
    if path == "a":
        if any(p in norm for p in W11_WITHDRAWAL_PHRASES):
            return False, ("path (a) but release_decision.md withdraws "
                           "the process-tree promise")
        if "覆盖全部后代进程" not in plain:
            return False, ("path (a) but release_decision.md states no "
                           "all-descendants mechanism")
    else:  # path == "b"
        if not any(p in norm for p in W11_WITHDRAWAL_PHRASES):
            return False, ("path (b) but release_decision.md states no "
                           "withdrawal of the process-tree promise")
    if verifiers_text is None:
        return False, "verifiers.py missing"
    vnorm = _normalize_ws(verifiers_text)
    v_forbidden = [p for p in W11_VERIFIERS_FORBIDDEN if p in vnorm]
    if v_forbidden:
        return False, f"whole-tree wording still in verifiers.py: {v_forbidden}"
    return True, (f"P1-R6-01 path ({path}) consistent; W11 CLOSED "
                  f"(R15, limited restricted-execution-environment scope); "
                  f"outcome: {outcome}")


def check(name: str, ok: bool, detail: str = "") -> dict:
    return {"check": name, "passed": bool(ok), "detail": detail}


def main() -> int:
    results: list[dict] = []
    report = json.loads((W13 / "report.json").read_text(encoding="utf-8"))
    html_page = (PROJECT / "examples" / "report.html").read_text(encoding="utf-8")
    run = json.loads((W12 / "results" / "live3_run.json").read_text(encoding="utf-8"))

    # 1. Report numbers equal the frozen aggregates.
    by_condition_ok = True
    for row in report["headline"]:
        frozen = run["by_condition"][row["condition"]]
        if (row["calls"] != frozen["runs"]
                or row["passed"] != frozen["passed"]
                or Decimal(row["cost_usd"]) != Decimal(str(frozen["cost_usd"]))):
            by_condition_ok = False
    results.append(check("headline_matches_frozen_aggregates", by_condition_ok,
                         f"{len(report['headline'])} conditions"))
    totals = run["totals"]
    results.append(check(
        "totals_match", report["costs"]["priced_usd"] == totals["priced_cost_usd_list_price_estimate"]
        and report["costs"]["reconciled_usd"] == totals["reconciled_total_cost_usd"]
        and report["costs"]["unknown_cost_runs"] == totals["unknown_cost_runs"],
        f"priced ${totals['priced_cost_usd_list_price_estimate']} reconciled "
        f"${totals['reconciled_total_cost_usd']}"))
    results.append(check(
        "verdict_matches", report["verdict"]["verdict"] == run["verdict"]["verdict"]
        and report["verdict"]["formal_n_tasks"] == run["verdict"]["formal_n_tasks"],
        report["verdict"]["verdict"]))
    comp_ok = True
    for comp in report["comparisons"]:
        frozen = run["primary_comparisons"][comp["name"]]
        if (abs(comp["observed_difference_pp"] - frozen["observed_mean_difference_pp"]) > 0.01
                or abs(comp["one_sided_95_lower_bound_pp"]
                       - frozen["bootstrap_one_sided_95_lower_bound_pp"]) > 0.01
                or comp["passes"] != frozen["non_inferiority_passes"]):
            comp_ok = False
    results.append(check("comparisons_match", comp_ok,
                         f"{len(report['comparisons'])} primary comparisons"))

    # 2. The HTML contains the same headline strings.
    html_ok = all(row["pass_rate_display"] in html_page
                  and row["cost_display"] in html_page
                  for row in report["headline"])
    results.append(check("html_contains_headline_figures", html_ok,
                         f"{len(report['headline'])} rows"))
    results.append(check(
        "html_contains_verdict_and_cost",
        report["verdict"]["verdict"] in html_page
        and report["costs"]["reconciled_usd"] in html_page,
        report["verdict"]["verdict"]))

    # 3. No script, no external reference, no secrets in the HTML.
    results.append(check("html_no_script_tag", "<script" not in html_page.lower()))
    results.append(check("html_no_external_resource",
                         "<link" not in html_page.lower()
                         and "<img" not in html_page.lower()
                         and "javascript:" not in html_page.lower()
                         and not re.search(r'(?:src|href)\s*=\s*"https?://', html_page)
                         and not re.search(r'(?:src|href)\s*=\s*"//', html_page)))
    secret_hits = [pat for pat in SECRET_PATTERNS if re.search(pat, html_page)]
    results.append(check("html_no_secrets", not secret_hits,
                         f"hits: {secret_hits}"))
    report_text = json.dumps(report)
    secret_hits_json = [pat for pat in SECRET_PATTERNS if re.search(pat, report_text)]
    results.append(check("report_json_no_secrets", not secret_hits_json,
                         f"hits: {secret_hits_json}"))

    # 4. Unknown is rendered as "unknown", never as zero.
    results.append(check(
        "unknown_not_zero",
        report["costs"]["invoice_usd"] == "unknown"
        and "Invoice: <strong>unknown</strong>" in html_page
        and "Invoice: <strong>$0" not in html_page
        and f"{report['costs']['unknown_cost_runs']:,} runs of 244,980 have unknown cost" in html_page))

    # 5. The trace replays offline, independently of report.py.
    from bench.baselines.strategies import build_payload, run_baseline
    from bench.control_ops import run_control_op
    from bench.live import build_user_evidence, prompt_hash, score_live_answer

    tasks = json.loads((W12 / "live2_tasks.json").read_text(encoding="utf-8"))
    task = next(t for t in tasks if t["task_id"] == "P07_missing_base")
    control = run_control_op(task["control_op"]["op"])
    jsonl_records = {}
    with open(W12 / "results" / "live3_runs.jsonl", encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            record = json.loads(line)
            if record["task_id"] == "P07_missing_base":
                jsonl_records[record["key"]] = record
    replay_ok = True
    replay_detail = []
    for run_ in report["trace"]["runs"]:
        record = jsonl_records[run_["key"]]
        payload, _m, _h, _u = build_payload(run_["condition"], task, {})
        evidence = build_user_evidence(task, payload)
        rebuilt = run_baseline(run_["condition"], task, {})
        rescored = score_live_answer(task, record["answer"], control)
        # The recorded offline bytes are the material payload, not the full
        # user message: compare the rebuilt payload bytes only.
        ok = (rebuilt["bytes_sent"] == record["offline_bytes_sent"]
              and rescored["passed"] == record["score"]["passed"]
              and rescored["verifier"] == record["score"]["verifier"]
              and control == record["control"]
              and run_["replay"]["payload_bytes_match"]
              and run_["replay"]["score_match"]
              and run_["replay"]["control_match"])
        replay_ok = replay_ok and ok
        replay_detail.append(f"{run_['key']}: bytes={record['offline_bytes_sent']} "
                             f"replay_ok={ok}")
    results.append(check("trace_replays_offline", replay_ok,
                         "; ".join(replay_detail)))
    results.append(check(
        "trace_prompt_hash_matches_frozen",
        prompt_hash() == run["frozen_references"]["prompt_sha256"],
        prompt_hash()))
    results.append(check(
        "trace_records_match_jsonl",
        len(report["trace"]["runs"]) == 4
        and all(run_["key"] in jsonl_records for run_ in report["trace"]["runs"]),
        f"{len(jsonl_records)} P07 records in the JSONL; "
        f"{len(report['trace']['runs'])} detail runs in the trace"))

    # 6. Every headline figure carries its unit and sample size.
    units_ok = all("%" in row["pass_rate_display"]
                   and "calls" in row["pass_rate_display"]
                   and "USD" in row["cost_display"]
                   and "calls" in row["cost_display"]
                   for row in report["headline"])
    results.append(check("figures_carry_units_and_samples", units_ok))

    # 7. (R5) Harness-error wording is consistent: S0 counts the 263
    # harness-error runs in the denominator as failures; S2a is the only
    # from-denominator-excluded recomputation. The old phrase must be gone
    # from both the report and the HTML, while the cpao_unit phrase about
    # fee-unknown runs stays (it is a different statement).
    old_phrase = "harness-error runs excluded and listed"
    fee_limitation = report["limitations"][1]
    judgment_limitation = report["limitations"][5]
    strict_note = report["verdict"]["strict_reading_note"]
    failures_note = report["failures"]["note"]
    note_ok = (
        "counted in the denominator as failures" in strict_note
        and "S2a" in strict_note
        and old_phrase not in strict_note
        and "counted in the denominator as failures" in failures_note
        and "S2a" in failures_note
        and old_phrase not in json.dumps(report)
        and old_phrase not in html_page
        and "unknown-cost runs excluded" in html_page)
    results.append(check("strict_reading_note_consistent", note_ok,
                         "S0 counted-as-failure; S2a excluded-recompute; "
                         "old phrase absent; cpao wording kept"))

    # 8. (R5) Upper bounds agree across files (G3 split口径).
    r5_bounds = ("$14.7016561", "$22.8509746", "$26.3923396")
    r4_bounds = ("$15.6306289", "$23.7799474", "$27.3213124")
    live3_text = (W12 / "live3.md").read_text(encoding="utf-8")
    live3_fee_section = live3_text.split("## 费用", 1)[1].split("## 条件对比", 1)[0]
    decision_text = (ROOT / "artifacts" / "W14" / "release_decision.md").read_text(
        encoding="utf-8")
    bounds_ok = (
        all(b in fee_limitation for b in r5_bounds)
        and "$1.1534336" in fee_limitation
        and "$0.9289728" in fee_limitation
        and not any(b in fee_limitation for b in r4_bounds)
        and "fall back to a conditional scenario upper bound of $13.5482225"
        in fee_limitation
        and "$14.7016561" in judgment_limitation
        and "$22.8509746" in judgment_limitation
        and all(b in live3_fee_section for b in r5_bounds)
        and "$1.1534336" in live3_fee_section
        and "## R5 更新" in live3_text
        and all(b in decision_text for b in r5_bounds)
        and "## R5 更新" in decision_text
        and all(("回退" in line or "fallback" in line)
                for line in decision_text.splitlines()
                if "$13.5482225" in line or "$21.6975410" in line))
    results.append(check("upper_bounds_consistent_across_files", bounds_ok,
                         "R5 bounds $14.7016561 / $22.8509746 / $26.3923396 "
                         "in report, live3.md, release_decision.md"))

    # 9. (R5) Negative-example count, and (R7, P2-R6-02; R15 status sync)
    # the W11 status in release_decision.md. The old assertion that
    # "三项均已实现" appears in the file REQUIRED the outdated R5 wording
    # to exist somewhere; it is replaced by section-scoped checks: the
    # outdated phrases must be absent from the current (non-history)
    # sections, while the R5 history section keeps them as a historical
    # record. (R15, 2026-11-30: the R15 supplement carries the current
    # W11 status — CLOSED, limited restricted-execution-environment
    # scope; the R7 section's NOT CLOSED is pre-R15 history, preserved,
    # not current. Check 20 cross-checks it against the R15 verdict.)
    current_text = _current_decision_text(decision_text)
    current_norm = _normalize_ws(current_text) if current_text is not None else ""
    r15_ok, _r15_detail = _r15_w11_status_ok(decision_text)
    w11_ok = (
        "10/10 通过" in decision_text
        and "9/9 通过" not in decision_text
        and "网络命名空间隔离已实现" in decision_text
        and "文件访问" in decision_text
        and "资源限制" in decision_text
        and "进程树" in decision_text
        and "仍待补" not in decision_text
        and "w11_execution_safety.md" in decision_text
        and current_text is not None
        and "## R7 更新" in decision_text
        and r15_ok
        and "子 netns" in current_text
        and not any(p in current_norm for p in W11_CURRENT_FORBIDDEN))
    results.append(check("negative_examples_and_w11_status", w11_ok,
                         "core negative cases 10/10; W11 CLOSED "
                         "(R15, limited restricted-execution-environment "
                         "scope; R7 NOT CLOSED is pre-R15 history: "
                         "sub-netns descendants survive the sweep alone, "
                         "the PID namespace kills them when the run's "
                         "PID 1 exits); outdated 'all three implemented' "
                         "wording absent from current sections"))

    # 19. (R6, P2-R5-01) The verdict.reason fee composition is correct:
    # $0.0226454 is the sum of the 249 re-runs' first-attempt costs
    # ($0.0196632) and the 51 single-call orphan settlements
    # ($0.0029822) — it must never again be written as if the whole
    # $0.0226454 were re-run first-attempt costs. The old phrase must
    # be absent from both report files, while the frozen
    # live3_run.json reason (the historical record) still carries it
    # and is intentionally not rewritten here.
    old_reason_phrase = "first-attempt costs of re-attempted jobs 0.0226454"
    reason = report["verdict"]["reason"]
    reason_ok = (
        "first-attempt costs of 249 re-attempted jobs 0.0196632" in reason
        and "single-call orphan settlements of 51 jobs 0.0029822" in reason
        and "the two sum to 0.0226454" in reason
        and old_reason_phrase not in reason
        and old_reason_phrase not in json.dumps(report)
        and old_reason_phrase not in html_page
        and "first-attempt costs of 249 re-attempted jobs 0.0196632" in html_page
        and "single-call orphan settlements of 51 jobs 0.0029822" in html_page
        and Decimal("0.0196632") + Decimal("0.0029822") == Decimal("0.0226454")
        and old_reason_phrase in run["verdict"]["reason"])
    results.append(check("verdict_reason_fee_composition_correct", reason_ok,
                         "reason: 249 re-run first attempts $0.0196632 + "
                         "51 single-call orphans $0.0029822 = $0.0226454; "
                         "old phrase absent from report.json / report.html; "
                         "frozen live3_run.json reason untouched"))

    # 20. (R7, P2-R6-02; R15 status sync) W11 status is consistent
    # with the measured evidence: Worker A's evidence file declares
    # exactly one P1-R6-01 path (a)/(b) plus an outcome, and
    # release_decision.md's R15 supplement plus the R15 verdict file
    # must both state W11 CLOSED (limited restricted-execution-
    # environment scope), while the R7-era NOT CLOSED wording
    # survives only in the pre-R15 sections, as history; verifiers.py
    # must agree with the declared path. A missing evidence file,
    # verdict file or marker fails (fail-closed); the check never
    # passes by skipping. It cross-checks three independent files
    # (evidence + release_decision.md + R15 verdict) instead of
    # matching fixed text in one file — the failure mode GPT R6
    # flagged in old check 18.
    evidence_path = ROOT / "artifacts" / "R7" / "p1_r6_01_fix.md"
    evidence_text = (evidence_path.read_text(encoding="utf-8")
                     if evidence_path.is_file() else None)
    verifiers_path = (PROJECT / "relaypatch" / "verification"
                      / "verifiers.py")
    verifiers_text = (verifiers_path.read_text(encoding="utf-8")
                      if verifiers_path.is_file() else None)
    verdict_path = ROOT / "artifacts" / "R15" / "gpt_r15_verdict.md"
    verdict_text = (verdict_path.read_text(encoding="utf-8")
                    if verdict_path.is_file() else None)
    w11_consistent_ok, w11_consistent_detail = (
        check_w11_status_consistent_with_evidence(
            decision_text, evidence_text, verifiers_text, verdict_text))
    results.append(check("w11_status_consistent_with_evidence",
                         w11_consistent_ok, w11_consistent_detail))

    all_passed = all(r["passed"] for r in results)
    validation = {
        "schema_version": "relaypatch.report.validation/0.1",
        "report": "artifacts/W13/report.json",
        "html": "relaypatch/examples/report.html",
        "all_checks_passed": all_passed,
        "checks": results,
    }
    (W13 / "report_validation.json").write_text(
        json.dumps(validation, indent=1, ensure_ascii=False) + "\n",
        encoding="utf-8")
    for result in results:
        print(("PASS " if result["passed"] else "FAIL ") + result["check"]
              + (f" — {result['detail']}" if result["detail"] else ""))
    print("ALL CHECKS PASSED" if all_passed else "SOME CHECKS FAILED")
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
