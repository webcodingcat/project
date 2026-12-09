"""Tests of the script's library. Run: python -m unittest discover -s tests"""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))

from projectlib import checks, docfile, hooks, paths, setup, state, wcc  # noqa: E402


def git(cwd, *args):
    subprocess.run(["git"] + list(args), cwd=cwd, check=True, capture_output=True, text=True)


class Folder(unittest.TestCase):
    def setUp(self):
        self.root = os.path.realpath(tempfile.mkdtemp())
        git(self.root, "init", "-q", "-b", "main")
        git(self.root, "config", "user.email", "test@example.invalid")
        git(self.root, "config", "user.name", "Test")
        git(self.root, "config", "commit.gpgsign", "false")

    def tearDown(self):
        subprocess.run(["git", "worktree", "prune"], cwd=self.root, capture_output=True)
        shutil.rmtree(self.root, ignore_errors=True)

    def write(self, relative, text):
        docfile.write(os.path.join(self.root, relative), text)


class DocfileTest(unittest.TestCase):
    def test_value_ignores_comments(self):
        text = "# X\n\n<!-- Mode: Design -->\nMode: Problem\n"
        self.assertEqual(docfile.value(text, "Mode"), "Problem")

    def test_set_value_replaces_outside_comment(self):
        text = "# X\n<!-- Build: none -->\nBuild: none\n"
        changed = docfile.set_value(text, "Build", "running")
        self.assertIn("Build: running", changed)
        self.assertIn("<!-- Build: none -->", changed)

    def test_set_value_adds_missing_key(self):
        self.assertEqual(docfile.set_value("# X\n\nA: 1\n", "B", "2"), "# X\n\nB: 2\nA: 1\n")

    def test_items_skip_none_and_keep_details(self):
        body = "\n- none\n"
        self.assertEqual(docfile.items(body), [])
        body = "\n- Q1: a?\n  - Context: c\n- Q2: b?\n"
        self.assertEqual(docfile.items(body), ["Q1: a?\n- Context: c", "Q2: b?"])


class StateTest(Folder):
    def started(self):
        setup.init_work(self.root)
        setup.init_git(self.root)
        self.write("CLAUDE.md", "project version: %s\n" % paths.plugin_version())

    def test_no_project(self):
        info = state.collect(self.root)
        self.assertEqual(state.next_steps(info), ["new project: set it up and start in Problem"])

    def test_fresh_project_continues_in_mode(self):
        self.started()
        info = state.collect(self.root, "ok")
        self.assertEqual(state.next_steps(info), ["continue in mode Problem"])

    def building(self, status, **keys):
        """Milestone 1 approved and Build in the given status."""
        stat = paths.work(self.root, "STATE.md")
        docfile.write(stat, docfile.set_value(docfile.read(stat), "Approved", "milestone 1"))
        build = paths.work(self.root, "BUILD.md")
        text = docfile.set_value(docfile.read(build), "Build", status)
        text = docfile.set_value(text, "Milestone", "1")
        for key, value in keys.items():
            text = docfile.set_value(text, key.replace("_", " ").capitalize(), value)
        docfile.write(build, text)

    def steps(self):
        return state.next_steps(state.collect(self.root, "ok"))

    def test_order_of_next_steps(self):
        self.started()
        self.building("stopped", stopped_for="Q4")
        self.write(".project/work/clarify/save-format/result.md", "# Result\n")
        stat = paths.work(self.root, "STATE.md")
        docfile.write(stat, docfile.set_value(docfile.read(stat), "Waiting for client", "Q3"))
        self.assertEqual(
            self.steps(),
            ["build stopped: Q4", "clarification results arrived: save-format", "pending decision: Q3"],
        )

    def test_stale_heartbeat_means_interrupted(self):
        self.started()
        self.building("running")
        self.write(".project/work/heartbeat", "2000-01-01T00:00:00Z\n")
        self.assertTrue(self.steps()[0].startswith("build interrupted"))
        state.write_heartbeat(self.root)
        self.assertFalse(any(s.startswith("build interrupted") for s in self.steps()))

    def test_build_of_an_earlier_milestone_is_ignored(self):
        self.started()
        self.building("done")
        stat = paths.work(self.root, "STATE.md")
        docfile.write(stat, docfile.set_value(docfile.read(stat), "Approved", "no"))
        self.assertEqual(self.steps(), ["continue in mode Problem"])

    def test_done_with_checks_goes_to_check(self):
        self.started()
        self.building("done")
        self.write(".project/work/phases/03/CHECKS.md",
                   "## UI-04 looks right\n\n- Steps: 1. open\n- Result: open (not now: no time)\n\n"
                   "## UI-05 also\n\n- Result: fits\n\n## UI-06 x\n\n- Result: does not fit, see F1\n")
        self.assertIn("check: open manual checks: UI-04 (03), UI-06 (03)", self.steps())
        self.write(".project/work/phases/03/CHECKS.md", "## UI-04 looks right\n\n- Result: fits\n")
        self.assertIn("delivery: milestone 1 built and checked", self.steps())

    def test_open_phases_of_the_approved_milestone_only(self):
        self.started()
        self.write(".project/ROADMAP.md", "## Milestone 1: x\n\n- [x] 01 A (AUTH-01)\n- [ ] F1 Fixes from check\n\n"
                                          "## Milestone 2: y\n\n- [ ] 02 B\n\n## Later\n\n- [ ] 09 not this\n")
        self.building("done")
        self.assertIn("build: phases F1 of milestone 1 wait, start /project:build", self.steps())
        self.building("none")
        self.assertIn("build: phases F1 of milestone 1 wait, start /project:build", self.steps())

    def test_blocking_and_clarify_flags(self):
        text = ("## Questions for the client\n\n- Q5 (phase 03): a?\n  - Blocking: yes, waits: 03-02\n"
                "- Q6 (phase 03): b?\n  - Blocking: no, built: x\n  - In clarification: .project/work/clarify/b/\n")
        found = state.questions(text, "Questions for the client")
        self.assertEqual([(q["id"], q["blocking"], bool(q["clarify"])) for q in found],
                         [("Q5", True, False), ("Q6", False, True)])

    def test_reset_build_for_another_milestone(self):
        self.started()
        self.building("done", stopped_for="Q4")
        self.assertFalse(setup.reset_build(self.root, "1"))
        self.assertTrue(setup.reset_build(self.root, "2"))
        text = docfile.read(paths.work(self.root, "BUILD.md"))
        self.assertEqual((docfile.value(text, "Build"), docfile.value(text, "Milestone")), ("none", "2"))

    def test_older_project_version_asks_for_upgrade(self):
        self.started()
        self.write("CLAUDE.md", "project version: 0.0.1\n")
        steps = state.next_steps(state.collect(self.root, "ok"))
        self.assertTrue(steps[0].startswith("upgrade"))

    def test_backlog_counts(self):
        self.started()
        self.write(".project/BACKLOG.md", "# B\n\n- [ ] bug: api: x\n- [ ] bug: ui: y\n- [ ] minor: ui: z\n")
        self.assertEqual(state.backlog_counts(self.root)["bug"], 2)


class InitTest(Folder):
    def test_init_is_repeatable_and_ends_on_plan_branch(self):
        setup.init_work(self.root)
        setup.init_git(self.root)
        self.assertEqual(setup.init_work(self.root), [])
        self.assertEqual(setup.init_git(self.root), [])
        branch = subprocess.run(["git", "branch", "--show-current"], cwd=self.root,
                                capture_output=True, text=True).stdout.strip()
        self.assertEqual(branch, paths.PLAN_BRANCH)
        self.assertIn(".project/work/", docfile.read(os.path.join(self.root, ".gitignore")))

    def test_build_worktree_and_main_root_from_it(self):
        setup.init_work(self.root)
        setup.init_git(self.root)
        path = setup.build_worktree(self.root, "1")
        self.assertEqual(setup.build_worktree(self.root, "1"), path)
        git(path, "switch", "-q", "-c", "project/phase-02")
        self.assertEqual(setup.build_worktree(self.root, "1"), path)
        git(path, "switch", "-q", "-c", "elsewhere")
        with self.assertRaises(SystemExit):
            setup.build_worktree(self.root, "1")
        self.assertEqual(os.path.normcase(paths.main_root(path)), os.path.normcase(self.root))


class ChecksTest(Folder):
    REQUIREMENTS = (
        "# R\n\n## Milestone 1\n\n### A (`AUTH`)\n\n"
        "- AUTH-01 user can log in (goal 1) [e2e]\n  - Accepted when: the start page shows the name\n"
        "- AUTH-02 user can log out (goal 1) [unit]\n"
        "- DOC-01 every command is described [unit]\n\n"
        "## Later\n\n- AUTH-03 two factors\n"
    )
    ROADMAP = (
        "# R\n\n## Milestone 1: first\n\n"
        "- [ ] 01 Skeleton. Requirements: AUTH-01.\n      Success criteria:\n      1. a\n      2. b\n"
        "- [ ] 02 Logout. Requirements: AUTH-01, AUTH-03.\n      Success criteria:\n      1. a\n\n"
        "## Later\n\n- something\n"
    )

    def test_requirements_and_roadmap_problems(self):
        self.write(".project/REQUIREMENTS.md", self.REQUIREMENTS)
        self.write(".project/ROADMAP.md", self.ROADMAP)
        problems = checks.check_plan(self.root)
        joined = "\n".join(problems)
        self.assertIn("AUTH-02 has no 'Accepted when:'", joined)
        self.assertIn("phase 02 has 1 success criteria", joined)
        self.assertIn("phase 02 names AUTH-03", joined)
        self.assertIn("AUTH-01 is in several phases: 01, 02", joined)
        self.assertIn("AUTH-02 is in no phase", joined)
        self.assertIn("SPEC.md is missing", joined)

    def test_idea_placeholders_and_sections(self):
        self.write(".project/IDEA.md", "# IDEA: x\n\n## Idea\n\n<The idea>\n")
        problems = checks.check_idea(self.root)
        self.assertIn("IDEA.md: placeholder left: <The idea>", problems)
        self.assertIn("IDEA.md: section 'Goals' is missing", problems)

    def test_check_tests_finds_missing_names(self):
        phase = paths.work(self.root, "phases", "01")
        docfile.write(os.path.join(phase, "TESTS.md"),
                      "| Requirement | Behaviour | Level | Test | Plan |\n|---|---|---|---|---|\n"
                      "| AUTH-01 | logs in | e2e | tests/auth_test.py: TestAuth/AUTH_01_Login | 01-01 |\n"
                      "| AUTH-02 | logs out | unit | tests/auth_test.py: TestAuth/AUTH_02_Logout | 01-01 |\n")
        self.write("tests/auth_test.py", "def test_AUTH_01_Login(): pass\n")
        self.assertEqual(checks.check_tests(phase, self.root),
                         ["AUTH-02: AUTH_02_Logout not found in tests/auth_test.py"])

    def test_init_refuses_a_repository_without_main(self):
        git(self.root, "switch", "-q", "-c", "master")
        self.write("README.md", "x\n")
        git(self.root, "add", "README.md")
        git(self.root, "commit", "-q", "-m", "x")
        with self.assertRaises(SystemExit):
            setup.init_git(self.root)

    def test_wrapped_doc_requirement_has_its_level(self):
        self.write(".project/REQUIREMENTS.md", "## Milestone 1\n\n- DOC-01 every command is described\n  in docs/user.md [unit]\n")
        found, problems = checks.milestone_requirements(docfile.read(paths.project(self.root, "REQUIREMENTS.md")))
        self.assertEqual((list(found), problems), (["DOC-01"], []))

    def test_check_tests_without_rows_fails(self):
        phase = paths.work(self.root, "phases", "02")
        os.makedirs(phase)
        self.assertEqual(len(checks.check_tests(phase, self.root)), 1)

    def test_next_id(self):
        self.write(".project/work/STATE.md", "- Q2: a\n<!-- Q9 example -->\n")
        self.write(".project/work/BUILD.md", "- Q5 (phase 03): b\n")
        self.write(".project/ROADMAP.md", "Done: phases 01-05, F1-F2; tag milestone-1\n- [ ] F3 Fixes\n")
        self.assertEqual(checks.next_id(self.root, "Q"), "Q6")
        self.assertEqual(checks.next_id(self.root, "F"), "F4")
        self.assertEqual(checks.next_id(self.root, "B"), "B1")


class HooksTest(Folder):
    def event(self, **extra):
        data = {"session_id": "s1", "cwd": self.root}
        data.update(extra)
        return data

    def test_unregistered_session_is_not_guarded(self):
        self.assertIsNone(hooks.guard(self.event(tool_input={"file_path": "src/a.py"})))

    def test_team_lead_may_write_documents_but_no_code(self):
        setup.init_work(self.root)
        hooks.prompt(self.event(prompt="/project:plan let's go"))
        self.assertIsNone(hooks.guard(self.event(tool_input={"file_path": ".project/SPEC.md"})))
        denied = hooks.guard(self.event(tool_input={"file_path": os.path.join(self.root, "src", "a.py")}))
        self.assertEqual(denied["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertIsNone(hooks.guard(self.event(agent_id="a1", tool_input={"file_path": "src/a.py"})))

    def test_files_outside_the_checkout_are_not_guarded(self):
        setup.init_work(self.root)
        hooks.prompt(self.event(prompt="/project:build"))
        outside = os.path.join(tempfile.gettempdir(), "scratch.txt")
        self.assertIsNone(hooks.guard(self.event(tool_input={"file_path": outside})))

    def test_clarify_writes_only_its_result(self):
        setup.init_work(self.root)
        hooks.post(self.event(tool_name="Skill", tool_input={"skill": "project:clarify"}))
        self.assertIsNone(hooks.guard(self.event(tool_input={"file_path": ".project/work/clarify/x/result.md"})))
        self.assertIsNotNone(hooks.guard(self.event(tool_input={"file_path": ".project/SPEC.md"})))

    def test_budget_warns_once_per_level(self):
        setup.init_work(self.root)
        hooks.prompt(self.event(prompt="/project:plan"))
        transcript = os.path.join(self.root, "t.jsonl")
        usage = {"input_tokens": 10, "cache_creation_input_tokens": 1000, "cache_read_input_tokens": 260000}
        with open(transcript, "w", encoding="utf-8") as f:
            f.write(json.dumps({"type": "user"}) + "\n")
            f.write(json.dumps({"type": "assistant", "message": {"usage": usage}}) + "\n")
        first = hooks.post(self.event(tool_name="Read", transcript_path=transcript))
        self.assertIn("261k", first["hookSpecificOutput"]["additionalContext"])
        self.assertIsNone(hooks.post(self.event(tool_name="Read", transcript_path=transcript)))

    def test_end_removes_marker_and_compact_resets_levels(self):
        setup.init_work(self.root)
        hooks.prompt(self.event(prompt="/project:plan"))
        answer = hooks.compact(self.event())
        self.assertIn("skills/plan/SKILL.md", answer["hookSpecificOutput"]["additionalContext"])
        hooks.end(self.event())
        self.assertIsNone(hooks.read_marker(self.root, "s1"))

    def test_write_keeps_other_settings_and_reports_ok(self):
        self.write(".claude/settings.local.json", json.dumps({"permissions": {"allow": ["Bash(ls)"]}}))
        self.assertEqual(hooks.status(self.root), "missing")
        hooks.write(self.root)
        hooks.write(self.root)
        with open(hooks.settings_path(self.root), encoding="utf-8") as f:
            settings = json.load(f)
        self.assertEqual(settings["permissions"], {"allow": ["Bash(ls)"]})
        self.assertEqual(len(settings["hooks"]["PreToolUse"]), 1)
        self.assertEqual(hooks.status(self.root), "ok")

    def test_build_may_not_ask_and_keeps_its_heartbeat(self):
        setup.init_work(self.root)
        hooks.prompt(self.event(prompt="/project:build"))
        denied = hooks.guard(self.event(tool_name="AskUserQuestion", tool_input={}))
        self.assertEqual(denied["hookSpecificOutput"]["permissionDecision"], "deny")
        build = paths.work(self.root, "BUILD.md")
        docfile.write(build, docfile.set_value(docfile.read(build), "Build", "running"))
        hooks.post(self.event(tool_name="Bash", agent_id="a1"))
        self.assertIsNotNone(state.read_heartbeat(self.root))

    def test_plan_may_ask(self):
        setup.init_work(self.root)
        hooks.prompt(self.event(prompt="/project:plan"))
        self.assertIsNone(hooks.guard(self.event(tool_name="AskUserQuestion", tool_input={})))

    def test_run_never_fails(self):
        self.assertEqual(hooks.run("guard", io.StringIO("not json")), 0)


if __name__ == "__main__":
    unittest.main()


WCC_CLAUDE = """# Project rules (wcc)

wcc version: 0.39.2

## Git

- Stage files by name.

## Build and test commands

- Test: `go test ./...`
"""

WCC_STATUS = """STATUS: IN_PROGRESS

## Current state

- Milestone: 1
- Phase: 02
- Base branch: wcc/milestone-1
- Last done: phase 01
- Next: /wcc:phase

## Open manual checks

- UI-01 (01): the board looks right

## Open decisions

- Q3 (02 02-01): Should saved games sync?
  - Context: c
  - Options: 1. yes 2. no
  - Recommendation: 2, because simple
  - Affects: SAVE-01
  - In clarification: decisions/sync.md
- Q4 (02 02-02): Names on the list?
  - Context: c
  - Options: 1. yes 2. no
  - Recommendation: 1, because fun
  - Affects: HS-01

## If BLOCKED

- Reason: -
- Decision needed: -
"""

WCC_ROADMAP = """# ROADMAP: Game

<!-- wcc comment -->

## Milestone 1: first

- [x] 01 Skeleton (UI-01) → wcc-milestone-0
- [ ] 02 Saving. Requirements: SAVE-01.
      Success criteria:
      1. a
      2. b
      Stops for: manual check.

## Later

- more
"""

WCC_DECISIONS = """# DECISIONS

Old header.

## <date> <short title>

- Phase: idea | spec

## 2026-12-01 Answer Q2

- Type: decision
- Phase: change
- What: the user chose B (Q2)
- Why: w
- Cost of change: low

## 2026-11-30 Approval of the spec

- Type: approval
- Phase: spec
- What: approved
- Why: w
- Cost of change: low

## 2026-11-29 Go for SQLite

- Type: assumption
- Phase: phase 01
- What: SQLite
- Why: w
- Cost of change: medium
"""


class WccTest(Folder):
    def setUp(self):
        super().setUp()
        self.write("CLAUDE.md", WCC_CLAUDE)
        self.write(".gitignore", ".env\n.project/phases/\n.project/research/experiments/\n")
        self.write(".github/workflows/ci.yml", "on:\n  push:\n    branches: [main, 'wcc/milestone-*']\n")
        self.write(".project/STATUS.md", WCC_STATUS)
        self.write(".project/ROADMAP.md", WCC_ROADMAP)
        self.write(".project/DECISIONS.md", WCC_DECISIONS)
        self.write(".project/BACKLOG.md", "# BACKLOG\n\nOld text.\n\n- [ ] bug: save: loses a game (source: 01 review)\n")
        self.write(".project/REQUIREMENTS.md", "# REQUIREMENTS: Game\n\nOld intro.\n\n## Milestone 1\n\n- SAVE-01 saves (goal 1) [unit]\n")
        self.write(".project/IDEA.md", "# IDEA: Game\n\n## Goals\n\n1. fun\n\n## In clarification\n\n<!-- x -->\n\n## Open for the SPEC\n\n- engine\n")
        self.write(".project/OPTIONS.md", "Parallel agents: 2\nChain phases: yes\n")
        self.write(".project/research/EXPERIMENTS.md", "# EXPERIMENTS: Game\n")
        self.write(".project/decisions/prototype-learnings.md", "keep the speed\n")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "wcc project")
        git(self.root, "tag", "wcc-milestone-0")
        git(self.root, "switch", "-q", "-c", "wcc/milestone-1")
        git(self.root, "branch", "wcc/phase-01")
        self.write(".project/phases/01/CHECKS.md", "## UI-01 board\n\n- Result: open\n")

    def test_state_asks_for_the_move_first(self):
        info = state.collect(self.root, "missing")
        self.assertEqual(state.next_steps(info), ["wcc project: move it to this plugin first (references/wcc.md)"])

    def test_survey_maps_the_status(self):
        found = wcc.survey(self.root)
        self.assertEqual(found["blockers"], [])
        self.assertEqual(found["target"], {"mode": "Elaboration", "approved": "milestone 1", "build": "none", "stopped": "-"})
        self.assertEqual(found["pending"], ["sync"])
        self.assertEqual(found["results"], ["prototype-learnings"])
        self.assertEqual(found["options"], ["Parallel agents: 2"])

    def test_targets_of_other_statuses(self):
        self.assertEqual(wcc.target("IDEA_DONE", None, False, [], [])["mode"], "Design")
        self.assertEqual(wcc.target("DONE", "1", True, [], [])["approved"], "no")
        done = wcc.target("DONE", "1", False, [], [])
        self.assertEqual((done["mode"], done["build"]), ("Delivery", "done"))
        self.assertEqual(wcc.target("MANUAL_CHECK", "1", False, [], ["UI-01 (01)"])["mode"], "Check")
        self.assertEqual(wcc.target("BLOCKED", "1", False, ["02"], [], "no key")["stopped"], "no key")

    def test_unfinished_phase_blocks(self):
        git(self.root, "switch", "-q", "wcc/phase-01")
        self.write("game.go", "package main\n")
        git(self.root, "add", "game.go")
        git(self.root, "commit", "-q", "-m", "work")
        git(self.root, "switch", "-q", "wcc/milestone-1")
        self.write(".project/phases/02/PLAN.md", "- [x] 02-01\n- [ ] 02-02\n")
        reasons = wcc.blockers(self.root, wcc.read_status(self.root))
        self.assertTrue(any("wcc/phase-01 is not merged" in r for r in reasons), reasons)
        self.assertTrue(any("phase 02 is planned" in r for r in reasons), reasons)

    def test_migrate(self):
        done, follow = wcc.migrate(self.root)
        root = self.root
        self.assertFalse(wcc.is_wcc(root))
        self.assertEqual(paths.git(["branch", "--show-current"], root).stdout.strip(), paths.PLAN_BRANCH)
        branches = paths.git(["branch", "--format=%(refname:short)"], root).stdout.split()
        self.assertIn("project/milestone-1", branches)
        self.assertIn("project/phase-01", branches)
        self.assertFalse([b for b in branches if b.startswith("wcc/")])
        self.assertTrue(paths.git(["rev-parse", "--verify", "--quiet", "refs/tags/milestone-0"], root).returncode == 0)
        self.assertEqual(paths.git(["status", "--porcelain", "--untracked-files=no"], root).stdout, "")

        stat = docfile.read(paths.work(root, "STATE.md"))
        self.assertEqual(docfile.value(stat, "Approved"), "milestone 1")
        self.assertIn("In clarification: .project/work/clarify/sync/", stat)
        self.assertIn("Q4 (02 02-02)", stat)
        build = docfile.read(paths.work(root, "BUILD.md"))
        self.assertEqual(docfile.value(build, "Milestone"), "1")
        self.assertEqual(docfile.value(build, "Last finished phase"), "01")
        self.assertTrue(os.path.isfile(paths.work(root, "phases", "01", "CHECKS.md")))
        self.assertTrue(os.path.isfile(paths.work(root, "clarify", "prototype-learnings", "result.md")))
        self.assertTrue(os.path.isdir(paths.work(root, "clarify", "sync")))
        self.assertTrue(os.path.isfile(paths.project(root, "EXPERIMENTS.md")))
        for gone in ("STATUS.md", "OPTIONS.md", "phases", "research", "decisions"):
            self.assertFalse(os.path.exists(paths.project(root, gone)), gone)

        rules = docfile.read(os.path.join(root, "CLAUDE.md"))
        self.assertEqual(docfile.value(rules, "project version"), paths.plugin_version())
        self.assertIn("- Test: `go test ./...`", rules)
        self.assertNotIn("wcc version", rules)
        decisions = docfile.read(paths.project(root, "DECISIONS.md"))
        self.assertIn("- By: client\n- Where: design", decisions)
        self.assertIn("- By: client\n- Where: elaboration", decisions)
        self.assertIn("- By: team\n- Where: build 01", decisions)
        self.assertNotIn("Old header", decisions)
        roadmap = docfile.read(paths.project(root, "ROADMAP.md"))
        self.assertNotIn("Stops for", roadmap)
        self.assertNotIn("wcc", roadmap)
        self.assertIn("      2. b\n\n## Later", roadmap)
        idea = docfile.read(paths.project(root, "IDEA.md"))
        self.assertIn("## Open for the design", idea)
        self.assertNotIn("In clarification", idea)
        self.assertIn("- [ ] bug: save: loses a game", docfile.read(paths.project(root, "BACKLOG.md")))
        self.assertNotIn("Old intro", docfile.read(paths.project(root, "REQUIREMENTS.md")))
        self.assertIn("project/milestone-*", docfile.read(os.path.join(root, ".github/workflows/ci.yml")))
        ignore = docfile.read(os.path.join(root, ".gitignore"))
        self.assertNotIn(".project/phases/", ignore)
        self.assertIn(".project/work/", ignore)

        info = state.collect(root, "ok")
        steps = state.next_steps(info)
        self.assertEqual(steps[0], "clarification results arrived: prototype-learnings")
        self.assertIn("build: phases 02 of milestone 1 wait, start /project:build", steps)
        self.assertTrue(any(f.startswith("clarification sync has no result") for f in follow))

    def test_migrate_without_git(self):
        shutil.rmtree(os.path.join(self.root, ".git"))
        self.write(".project/STATUS.md", "STATUS: IDEA\n")
        wcc.migrate(self.root)
        self.assertEqual(docfile.value(docfile.read(paths.work(self.root, "STATE.md")), "Mode"), "Problem")
        self.assertEqual(paths.git(["branch", "--show-current"], self.root).stdout.strip(), paths.PLAN_BRANCH)
        tracked = paths.git(["ls-files"], self.root).stdout.split()
        self.assertIn(".project/IDEA.md", tracked)
        self.assertIn("CLAUDE.md", tracked)
