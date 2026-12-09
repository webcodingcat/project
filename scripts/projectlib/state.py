"""The state of a project, derived from its files, and what comes next.

Only what cannot be derived is stored: the conversation's mode, pending
decision and threads in STATE.md, Build's progress in BUILD.md. The rest
(arrived clarification results, open manual checks, a due upgrade,
whether Build is alive, a project still in wcc's form) is read from the
files here.
"""

from __future__ import annotations

import datetime
import os
import re

from . import docfile, paths

STALE_MINUTES = 30
SEVERITIES = ("security", "data", "bug", "later", "minor")


def now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def parse_time(value: str | None) -> datetime.datetime | None:
    if not value or value == "-":
        return None
    try:
        parsed = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=datetime.timezone.utc)
    return parsed


def version_tuple(version: str | None) -> tuple:
    if not version:
        return ()
    return tuple(int(part) for part in re.findall(r"\d+", version)[:3])


def project_version(root: str) -> str | None:
    return docfile.value(docfile.read(os.path.join(root, "CLAUDE.md")), "project version")


def questions(text: str, heading: str) -> list[dict]:
    result = []
    for item in docfile.items(docfile.section(text, heading)):
        first = item.split("\n", 1)[0]
        match = re.match(r"(Q\d+)\b", first)
        blocking = re.search(r"^(?:-\s*)?Blocking:\s*yes", item, re.M) is not None
        clarify = re.search(r"^(?:-\s*)?In clarification:\s*(.+)$", item, re.M)
        result.append(
            {
                "id": match.group(1) if match else "?",
                "line": first,
                "blocking": blocking,
                "clarify": clarify.group(1).strip() if clarify else None,
            }
        )
    return result


def arrived_results(root: str) -> list[str]:
    folder = paths.work(root, "clarify")
    if not os.path.isdir(folder):
        return []
    return sorted(
        name for name in os.listdir(folder) if os.path.isfile(os.path.join(folder, name, "result.md"))
    )


def open_checks(root: str) -> list[str]:
    """Manual checks without a result: `<ID> (<phase>)`, from every CHECKS.md."""
    folder = paths.work(root, "phases")
    found = []
    if not os.path.isdir(folder):
        return found
    for phase in sorted(os.listdir(folder)):
        text = docfile.strip_comments(docfile.read(os.path.join(folder, phase, "CHECKS.md")))
        for block in re.split(r"^## ", text, flags=re.M)[1:]:
            result = re.search(r"^- Result:\s*(.*)$", block, re.M)
            if result is None or result.group(1).strip().lower().startswith(("open", "does not fit")):
                found.append("%s (%s)" % (block.split()[0], phase))
    return found


def open_phases(root: str, milestone: str | None) -> list[str]:
    """Unchecked phases of one milestone's section in ROADMAP.md of the main checkout."""
    if not milestone:
        return []
    text = docfile.strip_comments(docfile.read(paths.project(root, "ROADMAP.md")))
    match = re.search(r"^## Milestone " + re.escape(milestone) + r"\b.*$", text, re.M)
    if not match:
        return []
    body = text[match.end():]
    end = re.search(r"^## ", body, re.M)
    body = body[: end.start()] if end else body
    return re.findall(r"^- \[ \] ([0-9]{2,}|[FB]\d+) ", body, re.M)


def approved_milestone(value: str | None) -> str | None:
    match = re.match(r"milestone\s+(\d+)", (value or "").strip(), re.I)
    return match.group(1) if match else None


def read_heartbeat(root: str) -> datetime.datetime | None:
    return parse_time(docfile.read(paths.work(root, "heartbeat")).strip())


def write_heartbeat(root: str) -> str:
    stamp = now().strftime("%Y-%m-%dT%H:%M:%SZ")
    docfile.write(paths.work(root, "heartbeat"), stamp + "\n")
    return stamp


def backlog_counts(root: str) -> dict:
    counts = {severity: 0 for severity in SEVERITIES}
    for line in docfile.strip_comments(docfile.read(paths.project(root, "BACKLOG.md"))).split("\n"):
        match = re.match(r"- \[ \] (\w+):", line)
        if match and match.group(1) in counts and "<" not in line:
            counts[match.group(1)] += 1
    return counts


def milestone_not_merged(root: str, branch: str | None) -> bool:
    """True when the milestone branch holds commits that project/plan lacks."""
    if not branch or branch == "-":
        return False
    exists = paths.git(["rev-parse", "--verify", "--quiet", branch], root)
    plan = paths.git(["rev-parse", "--verify", "--quiet", paths.PLAN_BRANCH], root)
    if exists.returncode != 0 or plan.returncode != 0:
        return False
    ancestor = paths.git(["merge-base", "--is-ancestor", branch, paths.PLAN_BRANCH], root)
    return ancestor.returncode == 1


def collect(root: str, hooks_status: str = "unknown") -> dict:
    state_text = docfile.read(paths.work(root, "STATE.md"))
    build_text = docfile.read(paths.work(root, "BUILD.md"))
    heartbeat = read_heartbeat(root)
    approved = approved_milestone(docfile.value(state_text, "Approved"))
    build = docfile.value(build_text, "Build") or "none"
    if build != "none" and docfile.value(build_text, "Milestone") != approved:
        build = "none"  # what BUILD.md says is about a milestone no longer approved
    alive = None
    if build == "running":
        alive = heartbeat is not None and (now() - heartbeat).total_seconds() < STALE_MINUTES * 60
    return {
        "root": root,
        "started": os.path.isdir(paths.project(root)),
        "wcc": os.path.isfile(paths.project(root, "STATUS.md")),
        "git": paths.git(["rev-parse", "--git-dir"], root).returncode == 0,
        "branch": paths.git(["branch", "--show-current"], root).stdout.strip(),
        "plugin_version": paths.plugin_version(),
        "project_version": project_version(root),
        "hooks": hooks_status,
        "mode": docfile.value(state_text, "Mode") or "Problem",
        "approved": docfile.value(state_text, "Approved") or "no",
        "approved_milestone": approved,
        "waiting": docfile.value(state_text, "Waiting for client") or "none",
        "questions": questions(state_text, "Questions"),
        "build": build,
        "build_alive": alive,
        "milestone": docfile.value(build_text, "Milestone") or "-",
        "milestone_branch": docfile.value(build_text, "Branch") or "-",
        "phase": docfile.value(build_text, "Phase") or "-",
        "last_phase": docfile.value(build_text, "Last finished phase") or "-",
        "stopped_for": docfile.value(build_text, "Stopped for") or "-",
        "build_questions": questions(build_text, "Questions for the client"),
        "checks": open_checks(root),
        "open_phases": open_phases(root, approved),
        "results": arrived_results(root),
        "backlog": backlog_counts(root),
        "merge_due": milestone_not_merged(root, docfile.value(build_text, "Branch")),
    }


def next_steps(info: dict) -> list[str]:
    """What the conversation does first, most urgent first."""
    if not info["started"]:
        return ["new project: set it up and start in Problem"]
    if info.get("wcc"):
        return ["wcc project: move it to this plugin first (references/wcc.md)"]
    steps = []
    if not info["project_version"]:
        steps.append("project rules missing: write CLAUDE.md from the template")
    elif version_tuple(info["project_version"]) < version_tuple(info["plugin_version"]):
        steps.append(
            "upgrade: project files are at %s, the plugin at %s"
            % (info["project_version"], info["plugin_version"])
        )
    if info["hooks"] in ("missing", "outdated"):
        steps.append("hooks: " + info["hooks"] + ", write them again")
    if info["build"] == "stopped":
        steps.append("build stopped: " + info["stopped_for"])
    elif info["build"] == "running" and info["build_alive"] is False:
        steps.append("build interrupted: no heartbeat for %d minutes, restart it" % STALE_MINUTES)
    if info["merge_due"]:
        steps.append("merge: %s has finished phases that %s lacks" % (info["milestone_branch"], paths.PLAN_BRANCH))
    if info["results"]:
        steps.append("clarification results arrived: " + ", ".join(info["results"]))
    if info["waiting"] not in ("none", "-", ""):
        steps.append("pending decision: " + info["waiting"])
    if info["build"] in ("done", "none") and info["open_phases"] and not info["merge_due"]:
        steps.append("build: phases %s of milestone %s wait, start /project:build"
                     % (", ".join(info["open_phases"]), info["approved_milestone"]))
    elif info["build"] in ("done", "none") and info["checks"]:
        steps.append("check: open manual checks: " + ", ".join(info["checks"]))
    elif info["build"] == "done":
        steps.append("delivery: milestone %s built and checked" % info["approved_milestone"])
    if not steps or all(s.startswith(("hooks", "merge")) for s in steps):
        steps.append("continue in mode " + info["mode"])
    return steps


def render(info: dict) -> str:
    lines = []
    if not info["started"]:
        lines.append("Project: none in " + paths.posix(info["root"]))
    else:
        lines.append("Project: " + paths.posix(info["root"]))
        lines.append("Versions: project %s, plugin %s" % (info["project_version"] or "-", info["plugin_version"]))
        lines.append("Git: %s" % (("branch " + (info["branch"] or "detached")) if info["git"] else "no repository"))
        lines.append("Hooks: " + info["hooks"])
        lines.append("Mode: %s; approved: %s; waiting for client: %s" % (info["mode"], info["approved"], info["waiting"]))
        if info["questions"]:
            lines.append("Questions: " + "; ".join(_question(q) for q in info["questions"]))
        build = "Build: " + info["build"]
        if info["build"] != "none":
            build += ", milestone %s on %s, phase %s, last finished %s" % (
                info["milestone"], info["milestone_branch"], info["phase"], info["last_phase"])
        if info["build"] == "running":
            build += ", heartbeat " + ("fresh" if info["build_alive"] else "stale")
        if info["build"] == "stopped":
            build += ", stopped for " + info["stopped_for"]
        lines.append(build)
        if info["build_questions"]:
            lines.append("Build questions: " + "; ".join(_question(q) for q in info["build_questions"]))
        if info["checks"]:
            lines.append("Open manual checks: %d" % len(info["checks"]))
        if info["results"]:
            lines.append("Clarification results: " + ", ".join(info["results"]))
        backlog = ", ".join("%d %s" % (n, s) for s, n in info["backlog"].items() if n)
        if backlog:
            lines.append("Backlog: " + backlog)
    for step in next_steps(info):
        lines.append("Next: " + step)
    return "\n".join(lines)


def _question(q: dict) -> str:
    text = q["line"]
    if q["blocking"]:
        text += " [blocking]"
    if q["clarify"]:
        text += " [in clarification]"
    return text
