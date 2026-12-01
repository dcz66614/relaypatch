"""W12 live2: generator determinism, counts, dedup, scorer regression.

Offline tests only: no network, no model calls, no spend.
"""
from __future__ import annotations

import importlib.util
import json
import unittest
from collections import Counter
from pathlib import Path

from bench.baselines.strategies import run_baseline
from bench.compare import _FROZEN_TEMPLATE, _transmitted, score_structured
from bench.control_ops import OPS, run_control_op
from bench.tasks import TASKS
from relaypatch import RelayError
from relaypatch.canonical import canonical, digest

ROOT = Path(__file__).resolve().parents[2]
LIVE2 = ROOT / "artifacts" / "W12" / "live2_tasks.json"
PREREG = ROOT / "artifacts" / "W12" / "live2_preregistration.json"


def _load_generator():
    spec = importlib.util.spec_from_file_location(
        "generate_live2_tasks",
        ROOT / "artifacts" / "W12" / "generate_live2_tasks.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _effective_template(task):
    if task.get("template"):
        return task["template"]
    if task.get("control_op"):
        return task["control_op"]["op"]
    return _FROZEN_TEMPLATE.get(task["task_id"])


def _digest_key(task):
    return digest({
        "cluster": task["cluster"],
        "template": _effective_template(task),
        "object": task["object"],
        "required_fields": task["required_fields"],
        "required_material": task["required_material"],
        "expected": task["expected"],
    })


class Live2ListTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = json.loads(LIVE2.read_text(encoding="utf-8"))
        cls.by_id = {t["task_id"]: t for t in cls.tasks}
        gen = _load_generator()
        cls.generated, cls.gen_stats = gen.generate_tasks()
        cls.list_sha = gen.list_sha256(cls.tasks)

    def test_6805_tasks_and_frozen_28_verbatim(self):
        self.assertEqual(len(self.tasks), 6805)
        self.assertEqual(len({t["task_id"] for t in self.tasks}), 6805)
        self.assertEqual(self.tasks[:28], json.loads(
            json.dumps(TASKS, ensure_ascii=False)))
        self.assertEqual(
            digest(TASKS),
            "sha256:08518282b2609645a61a92c3e77c7524835bad70be050ee5978f49b426ff6bb6")

    def test_clusters_and_splits(self):
        clusters = Counter(t["cluster"] for t in self.tasks)
        self.assertEqual(clusters, {"protocol": 3889, "structured": 2916})
        splits = Counter((t["cluster"], t["split"]) for t in self.tasks)
        self.assertEqual(splits, {("protocol", "calibration"): 2917,
                                  ("protocol", "holdout"): 972,
                                  ("structured", "calibration"): 1944,
                                  ("structured", "holdout"): 972})
        # The frozen 28 keep their original splits.
        frozen_splits = Counter((t["cluster"], t["split"])
                                for t in TASKS)
        self.assertEqual(frozen_splits, {("protocol", "calibration"): 12,
                                         ("protocol", "holdout"): 4,
                                         ("structured", "calibration"): 8,
                                         ("structured", "holdout"): 4})

    def test_generator_is_deterministic(self):
        self.assertEqual(self.generated, self.tasks)
        self.assertEqual(self.gen_stats["task_list_sha256"], self.list_sha)
        self.assertEqual(self.list_sha, "sha256:221045bf9907f000e6085fa3a"
                         "038b925a067864ece457eaa71b02dd3262549a8")

    def test_new_tasks_carry_template_and_frozen_do_not(self):
        self.assertTrue(all("template" in t for t in self.tasks[28:]))
        self.assertTrue(all("template" not in t for t in self.tasks[:28]))
        templates = Counter(t["template"] for t in self.tasks[28:])
        self.assertEqual(templates["tax_gross"], 484)
        for op in OPS:
            self.assertEqual(templates[op], 243 if op == "repeat_ack"
                             else 242, op)

    def test_canonical_digests_unique(self):
        keys = [_digest_key(t) for t in self.tasks]
        self.assertEqual(len(set(keys)), len(keys))

    def test_extra_material_ratios(self):
        def extra(t):
            return len(t["required_material"]) > len(t["required_fields"])
        new_proto = self.tasks[28:28 + 3873]
        new_struct = self.tasks[28 + 3873:]
        self.assertEqual(sum(extra(t) for t in new_proto), 484)
        self.assertEqual(sum(extra(t) for t in new_struct), 1936)
        self.assertEqual(sum(extra(t) for t in self.tasks), 2430)
        for task in self.tasks:
            for field in task["required_material"]:
                if field not in task["required_fields"]:
                    self.assertIn(field, task["object"], task["task_id"])

    def test_preregistration_matches_task_list(self):
        prereg = json.loads(PREREG.read_text(encoding="utf-8"))
        self.assertEqual(prereg["experiment_id"], "RP-W12-20261128-live2")
        self.assertEqual(prereg["task_list_sha256"], self.list_sha)
        self.assertEqual(prereg["tasks"], 6805)
        self.assertEqual(prereg["clusters"]["protocol"],
                         {"calibration": 2917, "holdout": 972})
        self.assertEqual(prereg["clusters"]["structured"],
                         {"calibration": 1944, "holdout": 972})


class Live2ScorerRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = json.loads(LIVE2.read_text(encoding="utf-8"))
        cls.by_id = {t["task_id"]: t for t in cls.tasks}
        cls.control = {name: run_control_op(name) for name in sorted(OPS)}

    def _b0_material(self, task):
        return dict(task["object"])

    def _b1_material(self, task):
        return {f: task["object"][f] for f in task["required_fields"]
                if f in task["object"]}

    def test_frozen_structured_b0_scores_unchanged(self):
        expected_computed = {
            "S01_tax_gbp": {"gross": "144.00"},
            "S02_tax_usd_missing": {"missing": ["tax_rate"]},
            "S03_version_delta": {"major": 1, "minor": 2},
            "S04_unit_convert": {"lb": "11.0231"},
            "S05_date_filter_tz": {"included": ["deadline_a"]},
            "S06_error_location": {"error_field": "tax_rate"},
            "S07_similar_ids": {"id": "INV-1007"},
            "S08_negative_amount": {"amount": "-50.00"},
            "S09_currency_mismatch": {"mismatch": ["currency"]},
            "S10_chinese_invoice": {"gross": "1130.00"},
            "S11_duplicate_rows": {"conflict": ["row_id"]},
            "S12_empty_table": {"rows": 0, "cpao": "undefined"},
        }
        for task_id, computed in expected_computed.items():
            task = self.by_id[task_id]
            score = score_structured(task, {"object": self._b0_material(task)})
            self.assertTrue(score["passed"], task_id)
            self.assertEqual(score["computed"], computed, task_id)
            self.assertEqual(score["missing"], [] if task_id != "S02_tax_usd_missing"
                             else ["tax_rate"], task_id)

    def test_frozen_b1_fails_exactly_the_original_ten(self):
        failed = []
        for task in TASKS:
            if task["kind"] != "structured":
                continue
            score = score_structured(
                task, {"object": self._b1_material(task)})
            if not score["passed"]:
                failed.append(task["task_id"])
        self.assertEqual(sorted(failed), sorted([
            "S01_tax_gbp", "S02_tax_usd_missing", "S06_error_location",
            "S07_similar_ids", "S08_negative_amount", "S09_currency_mismatch",
            "S10_chinese_invoice", "S11_duplicate_rows"]))

    def test_unknown_template_fails_closed(self):
        task = dict(self.by_id["S013_tax_gross"])
        task["template"] = "no_such_template"
        with self.assertRaises(RelayError):
            score_structured(task, {"object": dict(task["object"])})

    def test_b0_passes_sampled_new_tasks(self):
        # One task per new template/op, plus the first 100 new tasks:
        # B0 sends the whole object, so the scorer must pass every one.
        seen_templates: set[str] = set()
        sample = []
        for task in self.tasks[28:]:
            if task["template"] not in seen_templates:
                seen_templates.add(task["template"])
                sample.append(task)
        sample.extend(self.tasks[28:28 + 100])
        self.assertEqual(len(seen_templates), 27)  # 16 ops + 11 templates
        for task in sample:
            record = run_baseline("B0_single_agent", task, {})
            if task["kind"] == "protocol":
                self.assertTrue(
                    self.control[task["control_op"]["op"]]["passed"],
                    task["task_id"])
                self.assertTrue(record["completeness"]["passed"],
                                task["task_id"])
            else:
                score = score_structured(
                    task, _transmitted(record, task))
                self.assertTrue(score["passed"], task["task_id"])
                self.assertEqual(score["computed"], task["expected"]
                                 if task["template"] != "tax_missing"
                                 else {"missing": ["tax_rate"]},
                                 task["task_id"])

    def test_b1_passes_new_tasks_without_extra_material(self):
        # A new task with no extra field must pass under B1; one with
        # an extra field must fail deterministically.
        plain = next(t for t in self.tasks[28:]
                     if t["template"] == "version_delta")
        record = run_baseline("B1_native_handoff", plain, {})
        score = score_structured(plain, _transmitted(record, plain))
        self.assertTrue(score["passed"])
        extra = next(t for t in self.tasks[28:]
                     if t["template"] == "tax_gross")
        record = run_baseline("B1_native_handoff", extra, {})
        score = score_structured(extra, _transmitted(record, extra))
        self.assertFalse(score["passed"])
        self.assertIn("currency", score["missing"])


if __name__ == "__main__":
    unittest.main()
