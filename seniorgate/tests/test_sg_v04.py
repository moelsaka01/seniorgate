"""v0.4 gate tests: opt-in hooks, in-place old-code restore (journaled), result cache, test-function selection, budget."""
import json
import sys
import unittest
from unittest import mock

from test_sg_check import APP, GOOD_TEST, OLD_TEST, Repo, sg_check

FIX = "def add(a, b):\n    return a + b\n"


class V04(Repo):
    def setUp(self):
        super().setUp()
        self.write("app.py", APP)
        self.write("test_app.py", OLD_TEST)

    def test_hooks_do_nothing_unless_opted_in(self):
        with mock.patch.dict("os.environ", {"SENIORGATE_GATES": ""}):
            self.assertIsNone(self.hook("session-start", source="startup"))
            self.assertFalse(sg_check.state_dir(self.root).exists())
            self.write("app.py", FIX)
            self.assertIsNone(self.hook("stop", last_assistant_message="done"))

    def test_opt_in_by_file(self):
        self.write(".seniorgate/gates", "")
        with mock.patch.dict("os.environ", {"SENIORGATE_GATES": ""}):
            self.assertTrue(sg_check.enabled(self.root))

    def test_old_code_restored_in_place_and_new_put_back(self):
        sg_check.snapshot(self.root)
        self.write("app.py", FIX)
        self.write("test_app.py", GOOD_TEST)
        st = sg_check.load_state(self.root)
        proved, _ = sg_check.regression_proof(self.root, st, ["test_app.py"], ["app.py"])
        self.assertTrue(proved)  # the new test fails on the old code
        self.assertEqual((self.root / "app.py").read_text(), FIX)  # the fix is back
        self.assertFalse((sg_check.state_dir(self.root) / "journal").exists())

    def test_recover_after_a_killed_gate(self):
        sg_check.snapshot(self.root)
        self.write("app.py", FIX)
        jd = sg_check.state_dir(self.root) / "journal"
        (jd / "new").mkdir(parents=True)
        (jd / "new" / "app.py").write_text(FIX)
        (jd / "journal.json").write_text(json.dumps({"app.py": True}))
        (self.root / "app.py").write_text(APP)  # a gate killed while the old code was swapped in
        sg_check.recover(self.root)
        self.assertEqual((self.root / "app.py").read_text(), FIX)

    def test_only_added_or_edited_test_functions_are_selected(self):
        sg_check.snapshot(self.root)
        self.write("test_app.py", GOOD_TEST)
        st = sg_check.load_state(self.root)
        self.assertEqual(sg_check.test_selectors(self.root, st, ["test_app.py"]), [("test_app.py", "T::test_add")])

    def test_results_cached_by_file_hash(self):
        sg_check.snapshot(self.root)
        self.write("app.py", FIX)
        self.write("test_app.py", GOOD_TEST)
        st = sg_check.load_state(self.root)
        cache = {}
        r1 = sg_check.regression_proof(self.root, st, ["test_app.py"], ["app.py"], cache=cache)
        self.assertEqual(len(cache), 1)
        with mock.patch.object(sg_check.subprocess, "run", side_effect=AssertionError("re-ran")):
            r2 = sg_check.regression_proof(self.root, st, ["test_app.py"], ["app.py"], cache=cache)
        self.assertEqual(r1[0], r2[0])

    def test_budget_spent_is_a_warning_not_a_block(self):
        sg_check.snapshot(self.root)
        self.write("app.py", FIX)
        self.write("test_app.py", GOOD_TEST)
        with mock.patch.object(sg_check, "GATE_BUDGET_S", 0):
            findings, _ = sg_check.run_checks(self.root)
        self.assertFalse([f for f in findings if f["level"] == "FAIL" and f["rule"] in ("regression-test", "tests-pass")])
        self.assertTrue([f for f in findings if f["level"] == "WARN"])

    def test_blocks_at_most_once(self):
        self.assertEqual(sg_check.MAX_BLOCKS, 1)


if __name__ == "__main__":
    unittest.main()
