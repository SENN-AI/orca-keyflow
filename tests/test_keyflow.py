"""Cross-platform CLI integration tests. All live calls go to an isolated local fixture."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLI = [sys.executable, "-I", "-B", str(ROOT / "scripts/keyflow.py")]
PRIVATE = "synthetic only $HOME $(echo test) #42"


class Keyflow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.env = {**os.environ, "HOME": temp.name, "USERPROFILE": temp.name,
                    "ORCA_CLI_COMMAND": sys.executable, "XDG_STATE_HOME": str(self.base / "state"),
                    "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"}
        # Python executes the named subcommand as a file, including on Windows.
        host = (ROOT / "tests/offline_host.py").read_bytes()
        for name in ("agent", "orchestration", "status", "worktree"):
            (self.base / name).write_bytes(host)
        self.scenario("normal")

    def scenario(self, mode):
        (self.base / "scenario").write_text(mode, encoding="utf-8")

    def invoke(self, *argv, code=0, command=CLI):
        p = subprocess.run([*command, *argv], input=b"", capture_output=True, cwd=self.base,
                           env=self.env, timeout=30)
        self.assertEqual(p.returncode, code, (argv, p.stdout, p.stderr))
        self.assertNotIn(PRIVATE.encode(), p.stdout + p.stderr)
        return json.loads(p.stdout)

    def sent(self):
        return [json.loads(path.read_text(encoding="utf-8"))
                for path in sorted(self.base.glob("received-*.json"))]

    def test_demo_no_cli_and_single_agent_review(self):
        self.env["ORCA_CLI_COMMAND"] = "absent-placeholder"
        demo = self.invoke("demo", "--single")
        self.assertEqual([p["route"] for p in demo["examples"]],
                         ["staged", "staged", "boundary", "direct"])
        self.assertEqual(demo["examples"][0]["steps"][-1]["review"], "fresh_session")
        self.assertEqual(self.invoke("plan", "对比资料", "--agents", "codex")["mode"], "bot")
        self.invoke("doctor", code=2)

    def test_discussion_keeps_the_original_thinker(self):
        task = "让另一个模型先独立想一遍，然后你俩碰撞讨论一下，最后你来安排"
        case = self.invoke("plan", task, "--author", "codex", "--agents", "codex,antigravity")
        step, = case["steps"]
        self.assertEqual((step["role"], step["agent"]), ("discuss", "antigravity"))
        self.assertIn("follow", step["next"])
        first = self.invoke("worker", task, "--author", "antigravity", "--launch", "--key", "think")
        self.assertEqual(first["effective"]["agent"], "codex")
        self.invoke("follow", first["dispatchId"], "反例是设备只有四十五分钟", "--launch", "--key", "challenge")
        initial, reply = self.sent()
        self.assertIn("最强反例", initial["body"])
        self.assertIn("dispatch:" + first["dispatchId"], reply["argv"])

    def test_spoken_review_and_no_new_session(self):
        task = ("根据以下三句话整理一份周报，再独立核对，直接在这里给草稿。"
                "周一决定周五试播，周三完成脚本，设备借用还没确认")
        for agents, review in (("codex", "fresh_session"), ("codex,kimi", "different_agent")):
            for original in (task, "写公告，再找另一个模型挑错", "整理项目文案并复核代码"):
                plan = self.invoke("plan", original, "--agents", agents)
                self.assertEqual(plan["route"], "staged")
                self.assertEqual([step["role"] for step in plan["steps"]], ["write", "review"])
                self.assertEqual(plan["steps"][-1]["review"], review)
        self.invoke("worker", task, "--key", "ask", "--launch", code=2)
        self.invoke("worker", task + "，不开其他会话", "--role", "write", "--key", "ask", "--launch", code=2)
        self.invoke("worker", task, "--parallel", "write,review", "--key", "ask", "--launch", code=2)
        self.assertEqual(self.invoke("plan", "按原派发给主控回报，独立核对", "--agents", "codex")["route"], "single")
        self.assertFalse(self.sent())

    def test_review_history_before_launch(self):
        file = self.base / "attempts.txt"
        file.write_text("weekly attempt1 draft1 reported\n", encoding="utf-8")
        args = ["worker", "独立核对", "--review-history", str(file), "--change", "weekly",
                "--limit", "2", "--key", "review2"]
        self.invoke(*args, "--head", "draft2", "--launch", code=2)
        self.invoke(*args, "--head", "draft1", "--complete", "--launch", code=2)
        self.assertFalse(self.sent())
        args += ["--head", "draft2", "--complete"]
        self.assertEqual(self.invoke(*args)["review_check"]["reasons"], ["room"])
        self.invoke(*args, "--launch")
        file.write_text("weekly attempt1 draft1 reported\nweekly attempt2 draft2 reported\n", encoding="utf-8")
        self.assertIn("limit", self.invoke(*args, code=2)["review_check"]["reasons"])
        self.assertEqual(len(self.sent()), 1)

    def test_plain_bot_and_project_from_bot(self):
        self.assertEqual(self.invoke("doctor")["workspace"], "folder")
        r = self.invoke("plan", "把会议纪要整理成周报并独立复核，不要外发")
        self.assertEqual([s["agent"] for s in r["steps"]], ["kimi", "codex"])
        self.assertEqual(r["steps"][-1]["review"], "different_agent")
        p = self.invoke("worker", "修复前端报错", "--mode", "project", "--item", "21")
        self.assertEqual((p["mode"], p["item"]), ("project", 21))
        self.assertFalse(self.sent())
        self.assertFalse((self.base / "state").exists())

    def test_launch_default_agent_without_model_flags_or_git(self):
        self.invoke("worker", PRIVATE, "--role", "write", "--key", "draft", "--item", "8", "--launch")
        sent, = self.sent()
        self.assertIn("kimi", sent["argv"])
        self.assertNotIn("--model", sent["argv"])
        self.assertNotIn("--effort", sent["argv"])
        self.assertNotIn(PRIVATE, sent["argv"])
        self.assertIn(PRIVATE, sent["body"])
        self.assertIn("--item", sent["argv"])
        self.assertNotIn("--repo", sent["argv"])
        row = self.invoke("receipt", "draft")
        self.assertEqual(row["requestId"], "request_42")
        self.assertNotIn(PRIVATE, next((self.base / "state").rglob("*.json")).read_text())

    def test_new_tree_requires_explicit_scope_and_no_assumed_base(self):
        args = ["worker", "修复报错", "--mode", "project", "--role", "code", "--item", "12",
                "--worktree", "new-top-level", "--name", "fix", "--repo", "id:sample", "--launch",
                "--key", "project-fix"]
        self.invoke(*args, code=2)
        self.invoke(*args, "--write-scope", "src/editor.py")
        sent, = self.sent()
        self.assertIn("--item", sent["argv"])
        self.assertIn("--repo", sent["argv"])
        self.assertNotIn("--base-branch", sent["argv"])
        self.assertIn("src/editor.py", sent["body"])

    def test_explicit_model_is_checked_or_blocked(self):
        base = ["worker", "整理周报", "--model", "demo", "--launch", "--key", "week"]
        self.invoke(*base, "--agent", "kimi", code=7)
        self.invoke(*base, "--agent", "codex", "--effort", "xhigh", code=2)
        self.invoke(*base, "--agent", "absent", code=2)
        self.assertFalse(self.sent())
        self.invoke(*base, "--agent", "codex", "--effort", "high")
        self.assertIn("high", self.sent()[0]["argv"])

    def test_guards_are_not_side_effects(self):
        for task in ("只查进度", "发布公告", "发送邮件", "部署到线上", "整理周报并复核"):
            self.invoke("worker", task, "--launch", "--key", "s", code=2)
        self.invoke("worker", "整理周报", "--launch", code=2)
        self.invoke("worker", "复审代码", "--role", "review", "--write-scope", "src", code=2)
        self.invoke("worker", "整理周报", "--parallel", "write,write", code=2)
        self.invoke("worker", "整理周报", "--parallel", "write,design", "--write-scope", "src", code=2)
        self.scenario("no_caller")
        self.invoke("worker", "整理周报", "--key", "s", "--launch", code=2)
        self.assertFalse(self.sent())

    def test_atomic_reservation(self):
        self.scenario("slow")
        args = [*CLI, "worker", "整理纪要", "--key", "same", "--launch"]
        jobs = [subprocess.Popen(args, env=self.env, cwd=self.base, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE) for _ in range(2)]
        for job in jobs:
            job.communicate(timeout=30)
        self.assertEqual(sorted(j.returncode for j in jobs), [0, 2])
        self.assertEqual(len(self.sent()), 1)

    def test_uncertain_receipt_preserves_request_and_prevents_retry(self):
        for mode, code in (("bad", 9), ("empty", 2), ("mismatch", 2), ("incomplete", 2)):
            self.scenario(mode)
            argv = ["worker", PRIVATE, "--role", "research", "--key", mode, "--launch"]
            self.invoke(*argv, code=code)
            self.invoke(*argv, code=2)
            row = self.invoke("receipt", mode, code=2)
            if mode == "bad":
                self.assertEqual((row["requestId"], row["failedStage"]), ("req_42", "agent_readiness"))
            if mode == "incomplete":
                self.assertEqual((row["requestId"], row["taskId"]), ("req_42", "task_42"))
        self.assertEqual(len(self.sent()), 4)

    def test_parallel_partial_keeps_successful_ids(self):
        self.scenario("partial")
        row = self.invoke("worker", "整理资料", "--parallel", "write,research", "--launch", "--key", "p", code=2)
        self.assertEqual(row["workers"][0]["requestId"], "req_42")
        self.assertEqual(row["workers"][1]["dispatchId"], "dispatch_codex")
        self.assertEqual(self.invoke("receipt", "p", code=2)["workers"], row["workers"])

    def test_cold_start_then_parallel_run(self):
        self.scenario("cold")
        args = ["worker", "资料", "--parallel", "research,write,design", "--launch", "--key", "batch"]
        row = self.invoke(*args)
        self.assertEqual(len(row["workers"]), 3)
        first, second, third = self.sent()
        self.assertNotIn("--run", first["argv"])
        for request in (second, third):
            argv = request["argv"]
            self.assertEqual(argv[argv.index("--run") + 1], row["workers"][0]["runId"])
        self.assertCountEqual([r["argv"][r["argv"].index("--agent") + 1]
                               for r in (first, second, third)], ["codex", "kimi", "antigravity"])
        self.invoke(*args, code=2)
        self.assertEqual(len(self.sent()), 3)

    def test_follow_only_the_current_leaf(self):
        args = ["follow", "d1", "请补充时间", "--item", "9"]
        self.assertTrue(self.invoke(*args)["preview"])
        self.scenario("continued")
        self.invoke(*args, "--launch", "--key", "old", code=2)
        self.scenario("normal")
        self.invoke(*args, "--launch", "--key", "amend")
        sent, = self.sent()
        self.assertIn("dispatch:d1", sent["argv"])
        self.assertIn("--item", sent["argv"])
        self.assertEqual(self.invoke("status", "d1")["state"], "succeeded")

    def test_changed_follow_model_is_not_silent(self):
        self.scenario("switch")
        args = ["follow", "d1", "请补充时间", "--launch", "--key", "revision"]
        self.assertIn("warning", self.invoke(*args, code=2))
        self.invoke(*args, code=2)
        self.assertEqual(len(self.sent()), 1)

    def test_role_config_is_scoped_and_strict(self):
        (self.base / "config.json").write_text('{"bot":{"write":{"agent":"codex"}}}', encoding="utf-8")
        argv = ["plan", "写周报", "--agents", "codex,kimi", "--config", "config.json"]
        self.assertEqual(self.invoke(*argv)["steps"][0]["agent"], "codex")
        self.assertEqual(self.invoke(*argv, "--mode", "project")["steps"][0]["agent"], "kimi")
        (self.base / "config.json").write_text('{"api_key": "not-supported"}', encoding="utf-8")
        self.invoke(*argv, code=2)

    def test_install_is_opt_in_and_does_not_overwrite(self):
        command = [sys.executable, "-I", "-B", str(ROOT / "install.py")]
        def install(*args):
            return subprocess.run([*command, *args], capture_output=True, cwd=self.base, env=self.env)
        dest = self.base / ".agents/skills/orca-keyflow"
        self.assertEqual(install().returncode, 0)
        self.assertFalse(dest.exists())
        self.assertEqual(install("--apply").returncode, 0)
        self.assertTrue((dest / "SKILL.md").is_file())
        self.assertFalse((dest / ".git").exists())
        self.assertTrue(self.invoke("demo", command=[*CLI[:-1], str(dest / "scripts/keyflow.py")])["demo"])
        self.assertNotEqual(install("--apply").returncode, 0)


if __name__ == "__main__":
    unittest.main()
