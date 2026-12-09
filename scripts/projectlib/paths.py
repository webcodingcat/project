"""Where things are: the main checkout, its work folder, the plugin."""

from __future__ import annotations

import json
import os
import subprocess

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPT = os.path.join(PLUGIN_ROOT, "scripts", "project.py")
TEMPLATES = os.path.join(PLUGIN_ROOT, "templates")

PROJECT_DIR = ".project"
WORK_DIR = os.path.join(PROJECT_DIR, "work")
BUILD_WORKTREE = os.path.join(".claude", "worktrees", "build")
PLAN_BRANCH = "project/plan"


def git(args, cwd, check=False):
    """Run git and return the completed process; output as text."""
    return subprocess.run(
        ["git"] + list(args),
        cwd=cwd,
        capture_output=True,
        text=True,
        check=check,
    )


def main_root(cwd: str) -> str:
    """The main checkout of the repository that contains `cwd`.

    From a worktree (Build's, a plan's) this is the checkout that holds the
    work folder. Without git, the nearest folder upwards that holds
    `.project/`, else `cwd` itself.
    """
    cwd = os.path.abspath(cwd)
    result = git(["rev-parse", "--git-common-dir"], cwd)
    if result.returncode == 0:
        common = result.stdout.strip()
        if not os.path.isabs(common):
            common = os.path.normpath(os.path.join(cwd, common))
        if os.path.basename(common) == ".git":
            return os.path.dirname(common)
        top = git(["rev-parse", "--show-toplevel"], cwd)
        if top.returncode == 0:
            return os.path.normpath(top.stdout.strip())
    folder = cwd
    while True:
        if os.path.isdir(os.path.join(folder, PROJECT_DIR)):
            return folder
        parent = os.path.dirname(folder)
        if parent == folder:
            return cwd
        folder = parent


def project(root: str, *parts: str) -> str:
    return os.path.join(root, PROJECT_DIR, *parts)


def work(root: str, *parts: str) -> str:
    return os.path.join(root, WORK_DIR, *parts)


def plugin_version() -> str:
    with open(os.path.join(PLUGIN_ROOT, ".claude-plugin", "plugin.json"), encoding="utf-8") as f:
        return json.load(f)["version"]


def posix(path: str) -> str:
    """A path with forward slashes, which every shell and Windows accept."""
    return os.path.abspath(path).replace("\\", "/")
