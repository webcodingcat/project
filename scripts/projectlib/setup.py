"""Setting up a project's folders, git branches and Build's worktree."""

from __future__ import annotations

import os
import re
import shutil

from . import docfile, paths

GITIGNORE_LINES = (".project/work/", ".claude/worktrees/", ".claude/settings.local.json", ".env", ".env.local")
GITATTRIBUTES_LINES = (".project/DECISIONS.md merge=union", ".project/BACKLOG.md merge=union")
WORK_FOLDERS = ("phases", "clarify", "experiments", "sessions")


def ensure_lines(path: str, lines) -> list[str]:
    """Append the lines a file lacks; return those added."""
    text = docfile.read(path)
    present = set(text.split("\n"))
    missing = [line for line in lines if line not in present]
    if missing:
        if text and not text.endswith("\n"):
            text += "\n"
        docfile.write(path, text + "\n".join(missing) + "\n")
    return missing


def init_work(root: str) -> list[str]:
    """Work folder, state files and ignore rules; nothing that exists is changed."""
    done = []
    for folder in WORK_FOLDERS:
        os.makedirs(paths.work(root, folder), exist_ok=True)
    for name in ("STATE.md", "BUILD.md"):
        target = paths.work(root, name)
        if not os.path.exists(target):
            shutil.copyfile(os.path.join(paths.TEMPLATES, name), target)
            done.append("created " + target)
    added = ensure_lines(os.path.join(root, ".gitignore"), GITIGNORE_LINES)
    if added:
        done.append(".gitignore: added " + ", ".join(added))
    added = ensure_lines(os.path.join(root, ".gitattributes"), GITATTRIBUTES_LINES)
    if added:
        done.append(".gitattributes: added " + ", ".join(added))
    return done


def init_git(root: str) -> list[str]:
    """A repository with `main` and the planning branch checked out."""
    done = []
    if paths.git(["rev-parse", "--git-dir"], root).returncode != 0:
        paths.git(["init", "-b", "main"], root, check=True)
        done.append("git init (main)")
    if paths.git(["rev-parse", "--verify", "--quiet", "HEAD"], root).returncode != 0:
        files = [f for f in (".gitignore", ".gitattributes") if os.path.exists(os.path.join(root, f))]
        paths.git(["add", "--"] + files, root, check=True)
        paths.git(["commit", "-m", "Start the project"], root, check=True)
        done.append("first commit on main")
    if paths.git(["rev-parse", "--verify", "--quiet", "main"], root).returncode != 0:
        current = paths.git(["branch", "--show-current"], root).stdout.strip()
        raise SystemExit("the repository has no branch main (it is on %s); rename it with "
                         "`git branch -m %s main` on the client's yes, then run init again"
                         % (current or "a detached HEAD", current or "<branch>"))
    if paths.git(["rev-parse", "--verify", "--quiet", paths.PLAN_BRANCH], root).returncode != 0:
        paths.git(["branch", paths.PLAN_BRANCH, "main"], root, check=True)
        done.append("branch " + paths.PLAN_BRANCH)
    current = paths.git(["branch", "--show-current"], root).stdout.strip()
    if current != paths.PLAN_BRANCH:
        result = paths.git(["switch", paths.PLAN_BRANCH], root)
        if result.returncode != 0:
            raise SystemExit("cannot switch to %s: %s" % (paths.PLAN_BRANCH, result.stderr.strip()))
        done.append("switched to " + paths.PLAN_BRANCH)
    return done


def reset_build(root: str, milestone: str) -> bool:
    """A fresh BUILD.md when it still describes another milestone."""
    path = paths.work(root, "BUILD.md")
    if docfile.value(docfile.read(path), "Milestone") == milestone:
        return False
    with open(os.path.join(paths.TEMPLATES, "BUILD.md"), encoding="utf-8") as f:
        text = f.read()
    docfile.write(path, docfile.set_value(text, "Milestone", milestone))
    return True


def build_worktree(root: str, milestone: str) -> str:
    """Build's worktree on project/milestone-<n>, created from main if missing."""
    branch = "project/milestone-%s" % milestone
    path = os.path.join(root, paths.BUILD_WORKTREE)
    if paths.git(["rev-parse", "--verify", "--quiet", branch], root).returncode != 0:
        paths.git(["branch", branch, "main"], root, check=True)
    if os.path.isdir(path):
        current = paths.git(["branch", "--show-current"], path).stdout.strip()
        # an interrupted run leaves it on a phase or plan branch; Build resumes there
        resumable = current.startswith("project/phase-") or re.match(r"project/([0-9]{2,}|[FB]\d+)-\d+$", current)
        if current != branch and not resumable:
            raise SystemExit("the worktree %s is on %s, not on %s or a branch of its phases"
                             % (path, current or "a detached HEAD", branch))
        return path
    result = paths.git(["worktree", "add", path, branch], root)
    if result.returncode != 0:
        raise SystemExit("git worktree add failed: " + result.stderr.strip())
    return path
