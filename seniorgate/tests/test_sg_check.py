"""Tests for the SeniorGate mechanical gates. Run: python -m unittest discover -s seniorgate/tests -t ."""
import io
import json
import pathlib
import shutil
import sys
import tempfile
import textwrap
import unittest
from contextlib import redirect_stdout
from unittest import mock

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "skills" / "seniorgate-core" / "checks"))
import sg_check  # noqa: E402

APP = "def add(a, b):\n    return a - b\n"
OLD_TEST = textwrap.dedent("""\
    import unittest
    from app import add
    class T(unittest.TestCase):
        def test_zero(self):
            self.assertEqual(add(0, 0), 0)
    """)
GOOD_TEST = OLD_TEST + "    def test_add(self):\n        self.assertEqual(add(2, 3), 5)\n"
WEAK_TEST = OLD_TEST + "    def test_more(self):\n        self.assertEqual(add(1, 0), 1)\n"


class Repo(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.dict("os.environ", {"SENIORGATE_GATES": "1"})  # v0.4: hooks are opt-in
        patcher.start()
        self.addCleanup(patcher.stop)
        self.td = tempfile.mkdtemp(prefix="sgtest_")
        self.root = pathlib.Path(self.td)
        self.addCleanup(shutil.rmtree, self.td, True)
        self.addCleanup(lambda: shutil.rmtree(sg_check.state_dir(self.root), True))

    def write(self, rel, text):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def hook(self, event, **data):
        data.setdefault("cwd", str(self.root))
        buf = io.StringIO()
        with mock.patch("sys.stdin", io.StringIO(json.dumps(data))), redirect_stdout(buf):
            sg_check.hook(event)
        return json.loads(buf.getvalue()) if buf.getvalue().strip() else None

    def rules(self, **kw):
        findings, _ = sg_check.run_checks(self.root, **kw)
        return {(f["level"], f["rule"]) for f in findings}


class RegressionGate(Repo):
    def setUp(self):
        super().setUp()
        self.write("app.py", APP)
        self.write("test_app.py", OLD_TEST)
        sg_check.snapshot(self.root)

    def test_code_change_without_test_fails(self):
        self.write("app.py", "def add(a, b):\n    return a + b\n")
        self.assertIn(("FAIL", "regression-test"), self.rules())

    def test_test_that_catches_the_bug_passes_gate(self):
        self.write("app.py", "def add(a, b):\n    return a + b\n")
        self.write("test_app.py", GOOD_TEST)
        r = self.rules()
        self.assertNotIn(("FAIL", "regression-test"), r)
        self.assertNotIn(("FAIL", "tests-pass"), r)

    def test_test_that_passes_on_old_code_fails_gate(self):
        self.write("app.py", "def add(a, b):\n    return a + b\n")
        self.write("test_app.py", WEAK_TEST)
        self.assertIn(("FAIL", "regression-test"), self.rules())

    def test_failing_suite_fails(self):
        self.write("test_app.py", GOOD_TEST)  # test added, code not fixed
        self.assertIn(("FAIL", "tests-pass"), self.rules())

    def test_deleted_test_fails(self):
        (self.root / "test_app.py").unlink()
        self.assertIn(("FAIL", "tests-kept"), self.rules())

    def test_backup_mode_without_full_copy(self):
        st = sg_check.load_state(self.root)
        shutil.rmtree(sg_check.state_dir(self.root) / "orig")
        (sg_check.state_dir(self.root) / "orig").mkdir()
        st["full_copy"] = False
        sg_check.save_state(self.root, st)
        self.hook("pre-edit", tool_input={"file_path": str(self.root / "app.py")})
        self.write("app.py", "def add(a, b):\n    return a + b\n")
        self.write("test_app.py", GOOD_TEST)
        self.assertNotIn(("FAIL", "regression-test"), self.rules())


class GitMode(Repo):
    """Agents without hooks: no session baseline, so the old code is git HEAD."""
    def setUp(self):
        super().setUp()
        import subprocess
        self.write("app.py", APP)
        self.write("test_app.py", OLD_TEST)
        self.write(".gitignore", "build/\n")
        for cmd in (["init", "-q"], ["add", "-A"], ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "x"]):
            subprocess.run(["git", *cmd], cwd=self.root, check=True, capture_output=True)

    def test_git_baseline(self):
        self.write("app.py", "def add(a, b):\n    return a + b\n")
        self.write("build/out.py", "x = 1\n")  # ignored: not a change
        self.assertIn(("FAIL", "regression-test"), self.rules())
        self.write("test_app.py", GOOD_TEST)
        r = self.rules()
        self.assertNotIn(("FAIL", "regression-test"), r)
        self.assertNotIn(("FAIL", "tests-pass"), r)


class StopHook(Repo):
    def setUp(self):
        super().setUp()
        self.write("app.py", APP)
        self.write("test_app.py", OLD_TEST)
        self.hook("session-start", source="startup")

    def test_blocks_then_gives_up_after_max_blocks(self):
        self.write("app.py", "def add(a, b):\n    return a + b\n")
        for _ in range(sg_check.MAX_BLOCKS):
            out = self.hook("stop", last_assistant_message="done")
            self.assertEqual(out["decision"], "block")
            self.assertIn("regression-test", out["reason"])
        self.assertIsNone(self.hook("stop", last_assistant_message="done"))

    def test_needs_risk_and_rollback_note(self):
        self.write("app.py", "def add(a, b):\n    return a + b\n")
        self.write("test_app.py", GOOD_TEST)
        out = self.hook("stop", last_assistant_message="Fixed it.")
        self.assertIn("risk-note", out["reason"])
        self.assertIsNone(self.hook("stop", last_assistant_message="Fixed.\nRisks: none known.\nRollback: revert."))

    def test_no_change_no_block(self):
        self.assertIsNone(self.hook("stop", last_assistant_message="nothing to do"))

    def test_review_only_needs_no_risk_note(self):
        self.write("REVIEW.md", "app.py:2 | major | wrong operator\n")
        self.assertIsNone(self.hook("stop", last_assistant_message="Review written."))


class StaticRules(Repo):
    def check(self, rel, text, status="added"):
        self.write(rel, text)
        out = []
        sg_check.check_file(self.root, rel, status, out)
        return {(f["level"], f["rule"]) for f in out}

    def test_migration_edit_and_destructive(self):
        self.assertIn(("FAIL", "migration-edit"), self.check("migrations/001_init.sql", "CREATE TABLE t(id int);", "modified"))
        self.assertIn(("WARN", "migration-destructive"), self.check("migrations/002.sql", "ALTER TABLE t DROP COLUMN x;"))
        self.assertEqual(set(), self.check("migrations/003.sql", "CREATE INDEX IF NOT EXISTS i ON t(id);"))

    def test_alert_rules(self):
        bad = "groups:\n- name: g\n  rules:\n  - alert: High\n    expr: up == 0\n    labels:\n      severity: page\n"
        r = self.check("alerts.yml", bad)
        self.assertIn(("FAIL", "alert-for"), r)
        self.assertIn(("FAIL", "alert-runbook"), r)
        good = bad + "    for: 5m\n    annotations:\n      runbook_url: https://runbooks/high\n"
        self.assertEqual(set(), self.check("alerts.yml", good))

    def test_dockerfile(self):
        r = self.check("Dockerfile", "FROM python:latest\nENV DEPLOY_TOKEN=abc\nCMD [\"x\"]\n")
        self.assertTrue({("FAIL", "docker-pinned"), ("FAIL", "docker-user"), ("FAIL", "docker-secret")} <= r)
        self.write(".dockerignore", ".git\n")
        ok = "FROM python:3.12-slim AS build\nRUN pip wheel .\nFROM python:3.12-slim\nCOPY --from=build /w /w\nUSER app\n"
        self.assertEqual(set(), self.check("Dockerfile", ok))

    def test_k8s(self):
        r = self.check("deploy.yaml", "kind: Deployment\nspec:\n  template:\n    spec:\n      containers:\n      - image: app:latest\n")
        self.assertTrue({("FAIL", "k8s-image"), ("WARN", "k8s-requests"), ("WARN", "k8s-readiness")} <= r)

    def test_ci(self):
        wf = ("on: pull_request_target\njobs:\n  t:\n    steps:\n    - uses: actions/checkout@v4\n      with:\n"
              "        ref: ${{ github.event.pull_request.head.sha }}\n    - run: curl -sL https://x.sh | bash\n")
        r = self.check(".github/workflows/ci.yml", wf)
        self.assertTrue({("FAIL", "ci-untrusted-checkout"), ("FAIL", "ci-pipe-shell"), ("WARN", "ci-pinned"),
                         ("WARN", "ci-permissions")} <= r)

    def test_terraform(self):
        tf = ('resource "x" "y" {\n acl = "public-read"\n}\n'
              'data "aws_iam_policy_document" "p" {\n statement {\n actions = ["s3:*"]\n }\n}\n')
        r = self.check("main.tf", tf)
        self.assertTrue({("FAIL", "tf-public-acl"), ("FAIL", "tf-iam-wildcard")} <= r)

    def test_terraform_deny_wildcard_is_fine(self):
        tf = ('data "aws_iam_policy_document" "tls" {\n statement {\n effect = "Deny"\n actions = ["s3:*"]\n'
              ' condition {\n test = "Bool"\n }\n }\n}\n')
        self.assertEqual(set(), self.check("s3.tf", tf))

    def test_sql_constant_interpolation_is_fine(self):
        ok = 'LIVE = "deleted_at IS NULL"\ncon.execute(f"SELECT id FROM p WHERE id = ? AND {LIVE}", (pid,))\n'
        self.assertEqual(set(), self.check("p.py", ok))
        self.assertIn(("FAIL", "py-sql-string"), self.check("q.py", 'con.execute("SELECT * FROM p ORDER BY " + sort)\n'))

    def test_secrets(self):
        self.assertIn(("FAIL", "secret-literal"), self.check("config.py", 'API_KEY = "sk9f8a7d6s5a4d3f2"\n'))
        self.assertIn(("FAIL", "secret-literal"), self.check("k.txt", "AKIAABCDEFGHIJKLMNOP\n"))
        self.assertEqual(set(), self.check("config2.py", 'API_KEY = os.environ["API_KEY"]\n'))

    def test_python(self):
        r = self.check("db.py", 'cur.execute(f"SELECT * FROM u WHERE n = {name}")\nrequests.get(url)\n')
        self.assertTrue({("FAIL", "py-sql-string"), ("WARN", "py-timeout")} <= r)
        self.assertEqual(set(), self.check("db2.py", 'cur.execute("SELECT * FROM u WHERE n = ?", (name,))\n'
                                                     'requests.get(url, timeout=5)\n'))


if __name__ == "__main__":
    unittest.main()
