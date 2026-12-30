"""Contract and recovery tests for the reference decision helpers."""

import hashlib
from pathlib import Path
import tempfile
import unittest

import decision_check as dc
import line_state as state


CONTRACT = dict(baseline_id="v0", slots=3, max_depth=2, budget=12)
STAGES = "PROPOSED CHECKED SCREENED SELECTED CONFIRMED VERIFIED LANDED".split()


def step(pool, key, status, **options):
    return dc.transition_candidate(pool, key, status, **{**CONTRACT, **options})


def advance(pool, key, stages):
    for stage in stages:
        evidence = {"confirmation_id": "run-" + key} if stage == "CONFIRMED" else {}
        pool = step(pool, key, stage, **evidence)
    return pool


class PoolTests(unittest.TestCase):
    def test_chain_and_illegal_transitions(self):
        proposed = step([], "a", "PROPOSED")
        for stage in ("PROPOSED", "CONFIRMED", "LANDED", "OTHER"):
            with self.assertRaises(ValueError):
                step(proposed, "a", stage)
        landed = advance(proposed, "a", STAGES[1:])
        self.assertEqual(proposed[0]["status"], "PROPOSED")
        self.assertEqual(landed[0]["status"], "LANDED")
        with self.assertRaises(ValueError):
            step(landed, "b", "PROPOSED")

    def test_slots_and_pruning(self):
        pool = step([], "a", "PROPOSED")
        with self.assertRaises(ValueError):
            step(pool, "b", "PROPOSED", slots=1)
        pool = step(pool, "a", "PRUNED")
        self.assertEqual(len(step(pool, "b", "PROPOSED", slots=1)), 2)

    def test_pause_resumes_only_prior_stage(self):
        pool = advance([], "a", STAGES[:3] + ["PAUSED"])
        with self.assertRaises(ValueError):
            step(pool, "a", "SELECTED")
        self.assertEqual(step(pool, "a", "SCREENED")[0]["status"], "SCREENED")

    def test_budget_counts_closed_branches_and_external_cost(self):
        pool = step([], "a", "PROPOSED", cost=10)
        pool = step(pool, "a", "REJECTED", cost=1)
        for cost in (-1, float("nan"), 2):
            with self.assertRaises(ValueError):
                step(pool, "b", "PROPOSED", cost=cost)
        with self.assertRaises(ValueError):
            step(pool, "b", "PROPOSED", cost=1, other_spent=1)
        self.assertEqual(step(pool, "b", "PROPOSED", cost=1)[1]["budget_spent"], 1)

    def test_depth_and_parent_identity(self):
        pool = advance([], "a", STAGES[:2])
        for parents in (["none"], ["b"], ["a", "a"]):
            with self.assertRaises(ValueError):
                step(pool, "b", "PROPOSED", parents=parents)
        with self.assertRaises(ValueError):
            step(pool, "b", "PROPOSED", parents=["a"], max_depth=1)
        with self.assertRaises(ValueError):
            dc.validate_lineage(pool + pool)
        with self.assertRaises(ValueError):
            dc.validate_lineage([{**pool[0], "depth": 0}])

    def test_fusion_needs_own_evidence(self):
        pool = advance(advance([], "a", STAGES[:5]), "b", STAGES[:3])
        pool = step(pool, "c", "PROPOSED", parents=["a", "b"])
        self.assertEqual(pool[2]["depth"], 2)
        pool = advance(pool, "c", STAGES[1:4])
        for proof in (None, "", "run-a"):
            with self.assertRaises(ValueError):
                step(pool, "c", "CONFIRMED", confirmation_id=proof)
        self.assertEqual(advance(pool, "c", STAGES[4:])[2]["status"], "LANDED")

    def test_fusion_in_two_slots_after_rank_cut(self):
        pool = advance(advance([], "a", STAGES[:3]), "b", STAGES[:3])
        pool = step(pool, "a", "PRUNED")
        fused = step(pool, "c", "PROPOSED", parents=["a", "b"], slots=2)
        self.assertEqual(fused[-1]["parents"], ["a", "b"])
        self.assertNotIn("confirmation_id", fused[-1])
        with self.assertRaises(ValueError):
            step(fused, "a", "CHECKED")

    def test_corrupt_history_cannot_fork_landings_or_erase_costs(self):
        a = advance([], "a", STAGES)
        b = advance([], "b", STAGES)
        with self.assertRaises(ValueError):
            dc.validate_lineage(a + b)
        current = step([], "c", "PROPOSED")
        del current[0]["budget_spent"]
        with self.assertRaises(ValueError):
            step(current, "c", "CHECKED")

    def test_invalidation_keeps_landing_and_costs(self):
        pool = step([], "a", "PROPOSED", cost=4)
        pool = advance(pool, "b", STAGES)
        fresh = dc.invalidate_stale(pool, "v1")
        self.assertEqual([row["status"] for row in fresh], ["STALE", "LANDED"])
        self.assertEqual(fresh[0]["budget_spent"], 4)
        self.assertEqual(pool[0]["status"], "PROPOSED")
        self.assertEqual(dc.invalidate_stale(fresh, "v1"), fresh)
        with self.assertRaises(ValueError):
            step(fresh, "a", "CHECKED", baseline_id="v1")
        current = step(fresh, "c", "PROPOSED", baseline_id="v1")
        self.assertEqual(dc.invalidate_stale(current, "v1"), current)


class TwoStepTests(unittest.TestCase):
    def setUp(self):
        pool = step([], "prep", "PROPOSED", cost=2)
        self.prep = advance(pool, "prep", ["CHECKED", "PENDING_PREP"])
        self.both = step(self.prep, "combo", "PROPOSED", parents=["prep"], slots=1, cost=4)

    def test_no_prep_landing_or_second_child(self):
        for target in ("SCREENED", "VERIFIED", "LANDED"):
            with self.assertRaises(ValueError):
                step(self.prep, "prep", target)
        with self.assertRaises(ValueError):
            step(self.both, "extra", "PROPOSED", parents=["prep"])

    def test_failed_combination_is_charged(self):
        failed = step(self.both, "combo", "REJECTED", cost=1)
        self.assertEqual([r["status"] for r in failed], ["REJECTED", "REJECTED"])
        self.assertEqual(dc.validate_two_step(*failed, baseline_id="v0"),
                         {"ready": False, "budget_spent": 7})
        with self.assertRaises(ValueError):
            step(failed, "combo", "CHECKED")

    def test_pruning_closes_both_records_and_releases_slot(self):
        pruned = step(self.both, "combo", "PRUNED")
        self.assertEqual([r["status"] for r in pruned], ["PRUNED", "PRUNED"])
        self.assertEqual(len(step(pruned, "new", "PROPOSED", slots=1)), 3)
        with self.assertRaises(ValueError):
            step(pruned, "extra", "PROPOSED", parents=["prep"])

    def test_combination_cannot_carry_premature_confirmation(self):
        prep, combo = self.both
        with self.assertRaises(ValueError):
            dc.validate_two_step(prep, dict(combo, confirmation_id="old"), baseline_id="v0")

    def test_atomic_confirmation(self):
        verified = advance(self.both, "combo", STAGES[1:-1])
        self.assertTrue(dc.validate_two_step(*verified, baseline_id="v0")["ready"])
        for changes in ({"confirmation_id": None}, {"parents": []}, {"baseline_id": "v1"}):
            with self.assertRaises(ValueError):
                dc.validate_two_step(verified[0], {**verified[1], **changes}, baseline_id="v0")
        final = dc.invalidate_stale(step(verified, "combo", "LANDED"), "v1")
        dc.validate_lineage(final)
        self.assertEqual([r["status"] for r in final], ["STALE", "LANDED"])

    def test_no_extension(self):
        checked = step(self.both, "combo", "CHECKED")
        with self.assertRaises(ValueError):
            step(checked, "extra", "PROPOSED", parents=["combo"], max_depth=3)


ATTEMPT = dict(attempt_id="a", hypothesis_id="h", branch_id="b",
               expected_saving=2, observed_cost=None, failed_assumption=None,
               failure_scope="unknown", budget_spent=3, revisit_condition="new trace",
               evidence_ref="runs/a")


class AttemptTests(unittest.TestCase):
    def test_repeated_event_and_unknown(self):
        result = dc.summarize_attempts([ATTEMPT, dict(ATTEMPT, ts="later")])
        self.assertEqual(result["budget_spent"], 3)
        self.assertEqual(result["by_hypothesis"]["h"]["unknown"]["attempts"], [ATTEMPT])

    def test_conflicting_duplicate_or_missing_field(self):
        for row in (dict(ATTEMPT, budget_spent=4), {}, dict(ATTEMPT, failure_scope="bad")):
            with self.assertRaises(ValueError):
                dc.summarize_attempts([ATTEMPT, row])

    def test_shared_across_branches_and_infra_separate(self):
        scopes = ["implementation", "direction", "proxy", "resolution", "infra", "proxy"]
        rows = [dict(ATTEMPT, attempt_id=str(i), branch_id=str(i), failure_scope=scope)
                for i, scope in enumerate(scopes)]
        result = dc.summarize_attempts(rows)
        self.assertEqual(result["budget_spent"], 18)
        groups = result["by_hypothesis"]["h"]
        self.assertEqual(groups["proxy"]["budget_spent"], 6)
        self.assertEqual(groups["infra"]["budget_spent"], 3)


class NoiseTests(unittest.TestCase):
    def test_alert_and_diagnostics(self):
        self.assertEqual(dc.classify_host_noise(2, 3), "OK")
        self.assertEqual(dc.classify_host_noise(3, 3), "TRIGGERED")
        self.assertEqual(dc.classify_host_noise(4, 3, [-4]), "TRIGGERED")
        self.assertEqual(dc.classify_host_noise(4, 3, [-4, 1]), "OK")
        self.assertEqual(dc.classify_host_noise(4, 3, [-4, 3]), "HOST_NOISY")
        self.assertEqual(dc.classify_host_noise(4, 3, [-4], pairs=1), "HOST_NOISY")

    def test_invalid_inputs(self):
        self.assertEqual(dc.classify_host_noise(), "INVALID_INPUT")
        for bad in (None, True, float("nan"), float("-inf"), float("inf"), "1"):
            for args in ((bad, 1), (1, bad), (1, 1, [bad]), (1, 1, bad)):
                self.assertEqual(dc.classify_host_noise(*args), "INVALID_INPUT")
        for args in ((-1, 1), (1, 0), (1, -1), (1, 1, [1, 2, 3])):
            self.assertEqual(dc.classify_host_noise(*args), "INVALID_INPUT")
        self.assertEqual(dc.classify_host_noise(1, 1, pairs=0), "INVALID_INPUT")


class ArtifactTests(unittest.TestCase):
    def test_streaming_and_content_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            a, b = Path(directory) / "a", Path(directory) / "b"
            data = b"a" * (1024 * 1024 + 10)
            digest = hashlib.sha256(data).hexdigest()
            a.write_bytes(data)
            b.write_bytes(data)
            self.assertEqual(dc.sha256_file(a, digest.upper()), digest)
            self.assertEqual(dc.sha256_file(b), digest)
            b.write_bytes(b"b")
            with self.assertRaises(ValueError):
                dc.sha256_file(b, digest)
            runs = [dict(sha256=h, cost=i, run_id=i) for i, h in
                    enumerate([digest, digest.upper(), dc.sha256_file(b)], 1)]
            result = dc.group_identical_builds(runs)
            self.assertEqual(result["total_cost"], 6)
            self.assertEqual(len(result["by_sha256"]), 2)
            self.assertEqual(result["by_sha256"][digest], runs[:2])

    def test_missing_file_and_invalid_hash(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(FileNotFoundError):
                dc.sha256_file(Path(directory) / "missing")
        for bad in ("", "z" * 64, "1" * 63):
            with self.assertRaises(ValueError):
                dc.sha256_file(__file__, bad)
            with self.assertRaises(ValueError):
                dc.group_identical_builds([{"sha256": bad, "cost": 1}])


class CorrectnessTests(unittest.TestCase):
    def test_event_floor(self):
        for counts in ((3, 0, 0), (3, 2, 1), (1, 2, 2), (2, 2, None), (2, 2, True)):
            self.assertEqual(dc.check_event_coverage(*counts, 2, candidate_ok=True), "INFRA")
        self.assertEqual(dc.check_event_coverage(2, 2, 2, 0, candidate_ok=True), "INFRA")
        self.assertEqual(dc.check_event_coverage(3, 2, 2, 2, candidate_ok=True), "PASS")
        self.assertEqual(dc.check_event_coverage(3, 2, 2, 2, candidate_ok=False), "FAIL")
        self.assertEqual(dc.check_event_coverage(3, 2, 0, 2, candidate_ok=False), "FAIL")

    def test_mutation_control_and_errors_override_detection(self):
        for options in ({"build_ok": False}, {"timeout": True}, {"framework_error": True}):
            self.assertEqual(dc.classify_mutation(True, True, **options), "INFRA")
        self.assertEqual(dc.classify_mutation(False, True), "INFRA")
        self.assertEqual(dc.classify_mutation(True, None), "INFRA")
        self.assertEqual(dc.classify_mutation(True, False), "SURVIVED")
        self.assertEqual(dc.classify_mutation(True, True), "KILLED")


class RecoveryTests(unittest.TestCase):
    """Use a tiny test runner to exercise the separate ledger and snapshot writes."""

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name)
        self.first = {"event_id": "e1", "stage": "PROPOSED", "cost": 1}
        state.append_event(self.path, self.first)
        self.snapshot = {"cursor": "e1", "pool": step([], "a", "PROPOSED", cost=1)}
        state.write_state(self.path, self.snapshot)

    def recover(self):
        snapshot = state.read_state(self.path)
        events, unreadable = state.read_events(self.path)
        pool, seen = [], {}
        if unreadable:
            raise ValueError("torn ledger")
        for event in events:
            key = event["event_id"]
            event.pop("ts")
            if key in seen:
                if seen[key] != event:
                    raise ValueError("conflicting duplicate")
                continue
            seen[key] = event
            pool = step(pool, "a", event["stage"], cost=event["cost"])
            if key == snapshot["cursor"] and pool != snapshot["pool"]:
                raise ValueError("snapshot mismatch")
        if snapshot["cursor"] not in seen:
            raise ValueError("unknown cursor")
        return pool

    def test_interrupted_after_append_and_duplicate_replay(self):
        second = dict(event_id="e2", stage="CHECKED", cost=3)
        state.append_event(self.path, second)
        state.append_event(self.path, second)
        pool = self.recover()
        self.assertEqual(pool[0]["budget_spent"], 4)
        state.update_state(self.path, {"cursor": "e2", "pool": pool})
        self.assertEqual(self.recover(), pool)

    def test_ledger_disagreement_blocks_resume(self):
        for changes in ({"pool": []}, {"cursor": "missing"}):
            state.write_state(self.path, {**self.snapshot, **changes})
            with self.assertRaises(ValueError):
                self.recover()
        state.write_state(self.path, self.snapshot)
        state.append_event(self.path, dict(self.first, cost=9))
        with self.assertRaises(ValueError):
            self.recover()


if __name__ == "__main__":
    unittest.main()
