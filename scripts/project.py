"""Command line of the plugin `project`; the skills call it.

Run it with `python` on Windows and `python3` elsewhere. Every command
works from the main checkout or from a worktree of it.

  help                        this list
  state                       where the project stands and what comes next
  init                        work folder, state files, ignore rules, git, project/plan
  paths                       main checkout, work folder, Build's worktree, plugin
  set <state|build> <Key> <value...>
                              set a `Key: value` line
  heartbeat                   stamp Build's heartbeat (hooks do it while Build works)
  reset-build <milestone>     a fresh BUILD.md when it describes another milestone
  next-id <Q|F|B>             the next free number
  check-docs                  mechanical checks of IDEA, REQUIREMENTS, SPEC, ROADMAP
  check-tests <phase folder>  every row of TESTS.md has its test in the checkout
  worktree <milestone>        Build's worktree on project/milestone-<n>; prints its path
  hooks <check|write>         the hooks in .claude/settings.local.json
  migrate-wcc [--check]       move a project made with wcc to this plugin
  hook <name>                 a hook handler, called by Claude Code with JSON on stdin

Exit codes: 0 ok, 1 a check found problems or a command was refused.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from projectlib import checks, docfile, hooks, paths, setup, state, wcc  # noqa: E402


def usage() -> int:
    sys.stderr.write(__doc__)
    return 1


def main(argv) -> int:
    if not argv:
        return usage()
    command, args = argv[0], argv[1:]
    if command == "help":
        print(__doc__)
        return 0
    if command == "hook":
        return hooks.run(args[0] if args else "", sys.stdin)

    root = paths.main_root(os.getcwd())

    if command == "state":
        info = state.collect(root, hooks.status(root) if os.path.isdir(paths.project(root)) else "unknown")
        print(state.render(info))
        return 0

    if command == "init":
        done = setup.init_work(root) + setup.init_git(root)
        print("\n".join(done) if done else "nothing to do")
        return 0

    if command == "paths":
        print("Main checkout: " + paths.posix(root))
        print("Work folder: " + paths.posix(paths.work(root)))
        print("Build worktree: " + paths.posix(os.path.join(root, paths.BUILD_WORKTREE)))
        print("Plugin: " + paths.posix(paths.PLUGIN_ROOT))
        print("Templates: " + paths.posix(paths.TEMPLATES))
        return 0

    if command == "set" and len(args) >= 3 and args[0] in ("state", "build"):
        target = paths.work(root, "STATE.md" if args[0] == "state" else "BUILD.md")
        key, value = args[1], " ".join(args[2:])
        docfile.write(target, docfile.set_value(docfile.read(target), key, value))
        print("%s: %s" % (key, value))
        return 0

    if command == "heartbeat":
        print(state.write_heartbeat(root))
        return 0

    if command == "reset-build" and len(args) == 1:
        print("reset" if setup.reset_build(root, args[0]) else "BUILD.md is about milestone " + args[0])
        return 0

    if command == "next-id" and len(args) == 1 and args[0] in ("Q", "F", "B"):
        print(checks.next_id(root, args[0]))
        return 0

    if command == "check-docs":
        return report(checks.check_documents(root))

    if command == "check-tests" and len(args) == 1:
        top = paths.git(["rev-parse", "--show-toplevel"], os.getcwd())
        checkout = top.stdout.strip() if top.returncode == 0 else os.getcwd()
        return report(checks.check_tests(os.path.abspath(args[0]), checkout))

    if command == "worktree" and len(args) == 1:
        print(paths.posix(setup.build_worktree(root, args[0])))
        return 0

    if command == "migrate-wcc" and args in ([], ["--check"]):
        if not wcc.is_wcc(root):
            print("not a wcc project: .project/STATUS.md is missing")
            return 1
        found = wcc.survey(root)
        print(wcc.render_survey(found))
        if args or found["blockers"]:
            return 1 if found["blockers"] else 0
        done, follow = wcc.migrate(root)
        print("\n".join("Done: " + line for line in done))
        print("\n".join("Follow-up: " + line for line in follow))
        print("hooks: written to " + paths.posix(hooks.write(root)))
        return 0

    if command == "hooks" and args and args[0] in ("check", "write"):
        if args[0] == "write":
            print("written: " + paths.posix(hooks.write(root)))
        print("hooks: " + hooks.status(root))
        return 0

    return usage()


def report(problems) -> int:
    if not problems:
        print("ok")
        return 0
    print("\n".join(problems))
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
