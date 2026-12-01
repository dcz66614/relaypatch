"""W10: receiver-side material compiler, offline tests.

Every test is deterministic and offline: no network, no model calls,
no spend. The compiler copies text verbatim and links each item to its
source; the tests assert the fail-closed behaviours (drift, deleted
fields, over-budget, over-long quotes) rather than trusting them.
"""
from __future__ import annotations

import unittest

from relaypatch import RelayError
from relaypatch.canonical import canonical, digest, exact_projection_contract
from relaypatch.compiler import DEFAULT_BUDGET_BYTES, compile_handoff

CODE = ("def deploy(env):\n"
        "    check(env)\n"
        "    push(env)\n"
        "    verify(env)\n"
        "    done(env)\n")


def make_contract(**overrides):
    contract = exact_projection_contract(
        "deploy", "Deploy the release to staging.",
        ["release_notes", "code", "deadline_note"],
        budget_amount="0.20", currency="USD",
        deadline="2026-11-25T12:00:00Z")
    contract["required_facts"] = ["The release tag is v1.2.3.",
                                   "Rollback takes under 5 minutes."]
    contract["invariants"] = ["Do NOT deploy to production.",
                              "Never skip the verify step."]
    contract["allowed_operations"] = ["deploy", "verify"]
    contract["artifact_requirements"] = overrides.pop("artifact_requirements", [])
    contract.update(overrides)
    return contract


def make_artifact(obj, source="store:demo/deploy:artifact", fragments=None):
    entry = {"object": obj, "source": source, "digest": digest(obj)}
    if fragments is not None:
        entry["fragments"] = fragments
    return entry


class CompileTests(unittest.TestCase):
    def test_happy_path_all_retained_and_source_linked(self):
        artifact = {"release_notes": "v1.2.3 fixes the login bug.",
                    "code": CODE,
                    "deadline_note": "Freeze ends 2026-11-25T18:00:00+08:00."}
        ref = {"schema_version": "relaypatch.handoff/0.1",
               "digest": digest(artifact), "logical_version": 0,
               "media_type": "application/json",
               "size_bytes": len(canonical(artifact))}
        contract = make_contract(artifact_requirements=[ref])
        compiled = compile_handoff(contract,
                                   {ref["digest"]: make_artifact(artifact)},
                                   {"budget_bytes": 100_000})
        self.assertEqual(compiled["unmet"], [])
        self.assertEqual(compiled["model_calls_performed"], 0)
        self.assertIsNone(compiled["summarizer"])
        self.assertEqual(compiled["contract_ref"], digest(contract))
        retained = compiled["retained"]
        for category in ("objective", "constraints", "units", "timestamps",
                         "acceptance_refs"):
            self.assertTrue(retained[category]["present"], category)
        self.assertEqual(retained["errors"]["note"], "not_supplied")
        kinds = [item["kind"] for item in compiled["items"]]
        for expected in ("objective", "invariant", "allowed_operation",
                         "budget", "deadline", "acceptance", "required_fact",
                         "artifact_field"):
            self.assertIn(expected, kinds)
        # The budget item carries amount and currency together. The
        # contract validator normalizes the decimal string ("0.20" ->
        # "0.2", same rule as costs.decimal_text); the compiler copies
        # the stored value verbatim, never a float.
        budget = next(i for i in compiled["items"] if i["kind"] == "budget")
        self.assertEqual(budget["content"], {"amount": "0.2", "currency": "USD"})
        # The deadline keeps its zone; the artifact timestamp keeps +08:00.
        deadline = next(i for i in compiled["items"] if i["kind"] == "deadline")
        self.assertEqual(deadline["content"], "2026-11-25T12:00:00Z")
        note = next(i for i in compiled["items"]
                    if i["kind"] == "artifact_field"
                    and i["source"]["field"] == "deadline_note")
        self.assertIn("+08:00", note["content"])
        # Every artifact field item has a measured byte range inside the
        # canonical artifact bytes.
        encoded = canonical(artifact)
        for item in compiled["items"]:
            if item["kind"] == "artifact_field":
                start, end = item["source"]["byte_range"]
                self.assertGreaterEqual(start, 0)
                self.assertLessEqual(end, len(encoded))
                self.assertEqual(item["source"]["artifact"], ref["digest"])
        self.assertEqual(compiled["bytes"],
                         sum(i["bytes"] for i in compiled["items"]))
        self.assertLessEqual(compiled["bytes"], 100_000)
        # Deterministic: same inputs, same canonical bytes.
        again = compile_handoff(contract,
                                {ref["digest"]: make_artifact(artifact)},
                                {"budget_bytes": 100_000})
        self.assertEqual(canonical(compiled), canonical(again))

    def test_negation_is_verbatim(self):
        compiled = compile_handoff(make_contract(), {}, {})
        invariant = next(i for i in compiled["items"] if i["kind"] == "invariant")
        self.assertEqual(invariant["content"], "Do NOT deploy to production.")
        self.assertIn("NOT", invariant["content"])

    def test_missing_artifact_is_unmet_not_skipped(self):
        ref = {"schema_version": "relaypatch.handoff/0.1",
               "digest": "sha256:" + "0" * 64, "logical_version": 0,
               "media_type": "application/json", "size_bytes": 10}
        compiled = compile_handoff(make_contract(artifact_requirements=[ref]),
                                   {}, {})
        self.assertEqual(len(compiled["unmet"]), 1)
        self.assertEqual(compiled["unmet"][0]["reason"], "artifact_not_available")
        self.assertEqual(compiled["unmet"][0]["ref"], ref["digest"])

    def test_digest_mismatch_is_unmet(self):
        artifact = {"release_notes": "v1.2.3."}
        other = {"release_notes": "v9.9.9."}
        ref = {"schema_version": "relaypatch.handoff/0.1",
               "digest": digest(other), "logical_version": 0,
               "media_type": "application/json",
               "size_bytes": len(canonical(other))}
        compiled = compile_handoff(make_contract(artifact_requirements=[ref]),
                                   {ref["digest"]: make_artifact(artifact)}, {})
        self.assertEqual(len(compiled["unmet"]), 1)
        self.assertEqual(compiled["unmet"][0]["reason"], "artifact_digest_mismatch")

    def test_deleted_field_is_unmet(self):
        artifact = {"release_notes": "v1.2.3."}
        ref = {"schema_version": "relaypatch.handoff/0.1",
               "digest": digest(artifact), "logical_version": 0,
               "media_type": "application/json",
               "size_bytes": len(canonical(artifact))}
        compiled = compile_handoff(
            make_contract(artifact_requirements=[ref]),
            {ref["digest"]: make_artifact(artifact)},
            {"fields": {ref["digest"]: ["release_notes", "deleted_field"]}})
        missing = [u for u in compiled["unmet"] if u["reason"] == "field_missing"]
        self.assertEqual(len(missing), 1)
        self.assertEqual(missing[0]["field"], "deleted_field")
        kept = [i for i in compiled["items"]
                if i["kind"] == "artifact_field"
                and i["source"]["field"] == "release_notes"]
        self.assertEqual(len(kept), 1)

    def test_line_drift_is_detected(self):
        drifted = CODE.replace("    push(env)\n", "    push(env, force=True)\n")
        artifact = {"code": drifted}
        fragment = {"field": "code", "line_start": 3, "line_end": 3,
                    "text": "    push(env)"}
        ref = {"schema_version": "relaypatch.handoff/0.1",
               "digest": digest(artifact), "logical_version": 0,
               "media_type": "application/json",
               "size_bytes": len(canonical(artifact))}
        compiled = compile_handoff(
            make_contract(artifact_requirements=[ref]),
            {ref["digest"]: make_artifact(artifact, fragments=[fragment])},
            {"fields": {ref["digest"]: ["code"]}})
        drifted_unmet = [u for u in compiled["unmet"]
                         if u["reason"] == "fragment_drifted"]
        self.assertEqual(len(drifted_unmet), 1)
        self.assertEqual(drifted_unmet[0]["field"], "code")

    def test_matching_fragment_is_compiled_verbatim(self):
        artifact = {"code": CODE}
        fragment = {"field": "code", "line_start": 2, "line_end": 3,
                    "text": "    check(env)\n    push(env)"}
        ref = {"schema_version": "relaypatch.handoff/0.1",
               "digest": digest(artifact), "logical_version": 0,
               "media_type": "application/json",
               "size_bytes": len(canonical(artifact))}
        compiled = compile_handoff(
            make_contract(artifact_requirements=[ref]),
            {ref["digest"]: make_artifact(artifact, fragments=[fragment])},
            {"fields": {ref["digest"]: ["code"]}})
        self.assertEqual(compiled["unmet"], [])
        frag = next(i for i in compiled["items"]
                    if i["kind"] == "artifact_fragment")
        self.assertEqual(frag["content"], "    check(env)\n    push(env)")
        self.assertEqual(frag["source"]["line_start"], 2)
        self.assertEqual(frag["source"]["line_end"], 3)

    def test_long_quote_is_unmet_not_truncated(self):
        long_text = "x" * 9000
        artifact = {"long_quote": long_text}
        ref = {"schema_version": "relaypatch.handoff/0.1",
               "digest": digest(artifact), "logical_version": 0,
               "media_type": "application/json",
               "size_bytes": len(canonical(artifact))}
        compiled = compile_handoff(
            make_contract(artifact_requirements=[ref]),
            {ref["digest"]: make_artifact(artifact)},
            {"fields": {ref["digest"]: ["long_quote"]}})
        over = [u for u in compiled["unmet"]
                if u["reason"] == "fragment_exceeds_budget"]
        self.assertEqual(len(over), 1)
        self.assertEqual(over[0]["field"], "long_quote")
        self.assertNotIn(b"x" * 100, canonical(compiled["items"]))

    def test_explicit_truncation_is_marked(self):
        long_text = "y" * 9000
        artifact = {"long_quote": long_text}
        ref = {"schema_version": "relaypatch.handoff/0.1",
               "digest": digest(artifact), "logical_version": 0,
               "media_type": "application/json",
               "size_bytes": len(canonical(artifact))}
        compiled = compile_handoff(
            make_contract(artifact_requirements=[ref]),
            {ref["digest"]: make_artifact(artifact)},
            {"fields": {ref["digest"]: ["long_quote"]},
             "allow_truncation": True})
        self.assertEqual(compiled["unmet"], [])
        item = next(i for i in compiled["items"]
                    if i["kind"] == "artifact_field")
        self.assertEqual(item["truncated_bytes"], 9002 - 8192)
        self.assertIn("[truncated:", item["content"])
        self.assertIn("bytes omitted]", item["content"])

    def test_over_budget_returns_unmet_not_silent_loss(self):
        # A zero budget fits nothing, but every required item is still
        # listed as unmet with its reason — nothing is silently lost.
        compiled = compile_handoff(make_contract(), {}, {"budget_bytes": 0})
        self.assertGreater(len(compiled["unmet"]), 0)
        self.assertEqual(compiled["items"], [])
        reasons = {u["reason"] for u in compiled["unmet"]}
        self.assertEqual(reasons, {"over_budget"})
        kinds = {u["kind"] for u in compiled["unmet"]}
        self.assertIn("objective", kinds)
        self.assertIn("budget", kinds)
        self.assertIn("deadline", kinds)
        self.assertIn("acceptance", kinds)

    def test_small_budget_keeps_priority_items(self):
        # Tiny contract so the byte arithmetic is exact: objective 5,
        # invariant 5, operation 3, budget 31, deadline 22, acceptance
        # 29, fact 3. With a 70-byte budget the acceptance (29) does not
        # fit after 66 used, but the smaller fact (3) still does.
        contract = make_contract(
            objective="Go.", invariants=["No."], allowed_operations=["x"],
            required_facts=["f"],
            acceptance={"scope": "s", "validator": "v"},
            budget={"amount": "1", "currency": "USD"})
        compiled = compile_handoff(contract, {}, {"budget_bytes": 70})
        kept = {i["kind"] for i in compiled["items"]}
        self.assertIn("objective", kept)
        self.assertIn("budget", kept)
        self.assertIn("deadline", kept)
        self.assertIn("required_fact", kept)
        self.assertNotIn("acceptance", kept)
        self.assertTrue(any(u["kind"] == "acceptance"
                            and u["reason"] == "over_budget"
                            for u in compiled["unmet"]))

    def test_summarize_request_is_refused(self):
        with self.assertRaises(RelayError):
            compile_handoff(make_contract(), {}, {"summarize": True})

    def test_invalid_contract_is_refused(self):
        bad = make_contract()
        del bad["objective"]
        with self.assertRaises(RelayError):
            compile_handoff(bad, {}, {})

    def test_errors_and_open_questions_are_carried(self):
        artifact = {"release_notes": "v1.2.3.",
                    "errors": ["Login fails on retry."],
                    "open_questions": ["Who owns the rollback?"]}
        ref = {"schema_version": "relaypatch.handoff/0.1",
               "digest": digest(artifact), "logical_version": 0,
               "media_type": "application/json",
               "size_bytes": len(canonical(artifact))}
        compiled = compile_handoff(
            make_contract(artifact_requirements=[ref]),
            {ref["digest"]: make_artifact(artifact)},
            {"fields": {ref["digest"]: ["release_notes"]},
             "errors": ["Staging disk is 90% full."]})
        self.assertEqual(compiled["retained"]["errors"]["count"], 2)
        self.assertEqual(compiled["retained"]["open_questions"]["count"], 1)
        texts = [i["content"] for i in compiled["items"]
                 if i["kind"] in ("error", "open_question")]
        self.assertIn("Login fails on retry.", texts)
        self.assertIn("Staging disk is 90% full.", texts)
        self.assertIn("Who owns the rollback?", texts)

    def test_large_object_uses_full_context_path(self):
        big = {"f" + str(i).zfill(3): i for i in range(300)}
        ref = {"schema_version": "relaypatch.handoff/0.1",
               "digest": digest(big), "logical_version": 0,
               "media_type": "application/json",
               "size_bytes": len(canonical(big))}
        compiled = compile_handoff(
            make_contract(artifact_requirements=[ref]),
            {ref["digest"]: make_artifact(big)},
            {"budget_bytes": 1_000_000})
        full = [i for i in compiled["items"] if i["kind"] == "artifact_full"]
        self.assertEqual(len(full), 1)
        self.assertEqual(full[0]["content"], big)
        self.assertEqual(full[0]["source"]["byte_range"],
                         [0, len(canonical(big))])

    def test_bad_context_is_refused(self):
        with self.assertRaises(RelayError):
            compile_handoff(make_contract(), {}, {"budget_bytes": -1})
        with self.assertRaises(RelayError):
            compile_handoff(make_contract(), {}, {"max_fragment_bytes": 0})
        with self.assertRaises(RelayError):
            compile_handoff(make_contract(), {},
                            {"fields": {"sha256:" + "0" * 64: ["a", "a"]}})


if __name__ == "__main__":
    unittest.main()
