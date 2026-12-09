"""Moving a project made with wcc to this plugin.

wcc kept its state in `.project/STATUS.md`, its phase folders in
`.project/phases/`, clarification results in `.project/decisions/`, the
feasibility check in `.project/research/`, its options in OPTIONS.md, and
built on `wcc/*` branches with `wcc-milestone-<n>` tags. This module does
what needs no judgment; the conversation does the rest by
`skills/plan/references/wcc.md`. Every step can run again: a move whose
target exists is skipped, and the project stays a wcc project until
STATUS.md is gone, which is the last change before the commit.
"""

from __future__ import annotations

import datetime
import os
import re
import shutil

from . import docfile, paths, setup, state

STATUSES = ("IDEA", "IDEA_DONE", "SPEC_REVIEW", "READY", "IN_PROGRESS", "MANUAL_CHECK", "BLOCKED", "DONE")
OPTION_DEFAULTS = {
    "Accept assumptions": "yes",
    "Hide technical choices": "yes",
    "Parallel agents": "4",
    "Chain phases": "yes",
    "Manual checks": "at the end",
}
WCC_IGNORES = (".project/phases/", ".project/phases", ".project/research/experiments/", ".project/research/experiments")
DOCUMENTS = ("IDEA.md", "REQUIREMENTS.md", "SPEC.md", "ARCHITECTURE.md", "UI-SPEC.md", "ROADMAP.md",
             "DECISIONS.md", "BACKLOG.md", "EXPERIMENTS.md")
WHERE = {"idea": "problem", "spec": "design", "change": "design", "feedback": "check"}
CLARIFY_LINE = re.compile(r"(In clarification:\s*)(?:\.project/)?decisions/([^\s/]+?)\.md")


def is_wcc(root: str) -> bool:
    return os.path.isfile(paths.project(root, "STATUS.md"))


def _template(name: str) -> str:
    with open(os.path.join(paths.TEMPLATES, name), encoding="utf-8") as f:
        return f.read()


def _git_ok(root: str, *args) -> bool:
    return paths.git(list(args), root).returncode == 0


def _git_out(root: str, *args) -> str:
    result = paths.git(list(args), root)
    return result.stdout.strip() if result.returncode == 0 else ""


def _has_git(root: str) -> bool:
    return _git_ok(root, "rev-parse", "--verify", "--quiet", "HEAD")


def _tracked(root: str, relative: str) -> bool:
    return bool(_git_out(root, "ls-files", "--", relative))


# ---------------------------------------------------------------- reading


def read_status(root: str) -> dict:
    """The lines of wcc's STATUS.md that the move needs."""
    text = docfile.read(paths.project(root, "STATUS.md"))
    clean = docfile.strip_comments(text)
    match = re.search(r"^STATUS:\s*(\w+)", clean, re.M)

    def item(key):
        found = re.search(r"^(?:-\s*)?" + re.escape(key) + r":[ \t]*(.*)$", clean, re.M)
        value = found.group(1).strip() if found else ""
        return "" if value in ("", "-") else value

    return {
        "status": match.group(1) if match else "",
        "milestone": item("Milestone"),
        "phase": item("Phase"),
        "base": item("Base branch"),
        "last": item("Last done"),
        "reason": item("Reason"),
        "decision": item("Decision needed"),
        "decisions": _section_lines(text, "Open decisions"),
        "wcc_version": docfile.value(docfile.read(os.path.join(root, "CLAUDE.md")), "wcc version") or "",
    }


def _section_lines(text: str, heading: str) -> str:
    """The items of a section as written, without `- none`."""
    body = docfile.section(text, heading)
    if not docfile.items(body):
        return ""
    lines = [line.rstrip() for line in body.strip("\n").split("\n")]
    return "\n".join(line for line in lines if line.strip())


def milestone_number(root: str, info: dict) -> str | None:
    for value in (info["milestone"], info["base"]):
        match = re.search(r"(\d+)", value or "")
        if match:
            return match.group(1)
    roadmap = docfile.strip_comments(docfile.read(paths.project(root, "ROADMAP.md")))
    for number in re.findall(r"^## Milestone (\d+)\b", roadmap, re.M):
        if state.open_phases(root, number):
            return number
    return None


def roadmap_section(root: str, milestone: str) -> str:
    text = docfile.strip_comments(docfile.read(paths.project(root, "ROADMAP.md")))
    match = re.search(r"^## Milestone " + re.escape(milestone) + r"\b.*$", text, re.M)
    if not match:
        return ""
    body = text[match.end():]
    end = re.search(r"^## ", body, re.M)
    return body[: end.start()] if end else body


def released(root: str, milestone: str | None) -> bool:
    """The milestone was released by `/wcc:release`: its roadmap section shrank to `Done:`."""
    if not milestone:
        return False
    body = roadmap_section(root, milestone)
    return bool(re.search(r"^Done:", body, re.M)) and not re.search(r"^- \[ \]", body, re.M)


def last_phase(root: str, milestone: str | None) -> str:
    if not milestone:
        return "-"
    done = re.findall(r"^- \[x\] ([0-9]{2,}|[FB]\d+) ", roadmap_section(root, milestone), re.M)
    return done[-1] if done else "-"


def target(status: str, milestone: str | None, is_released: bool, open_phases: list, open_checks: list,
           reason: str = "") -> dict:
    """STATE.md and BUILD.md for a wcc status."""
    if status == "IDEA":
        return {"mode": "Problem", "approved": "no", "build": None}
    if status == "IDEA_DONE":
        return {"mode": "Design", "approved": "no", "build": None}
    if status == "SPEC_REVIEW":
        return {"mode": "Elaboration", "approved": "no", "build": None}
    if not milestone or is_released:
        return {"mode": "Problem", "approved": "no", "build": None}
    if status == "BLOCKED":
        build, stopped = "stopped", reason or "the reason wcc gave, see the thread in STATE.md"
    elif open_phases:
        build, stopped = "none", "-"
    else:
        build, stopped = "done", "-"
    if status in ("MANUAL_CHECK", "DONE"):
        mode = "Check" if open_checks or open_phases else "Delivery"
    else:
        mode = "Elaboration"
    return {"mode": mode, "approved": "milestone " + milestone, "build": build, "stopped": stopped}


# ---------------------------------------------------------------- survey


def wcc_branches(root: str) -> list[str]:
    out = _git_out(root, "for-each-ref", "--format=%(refname:short)", "refs/heads/wcc/")
    return [line for line in out.split("\n") if line]


def new_branch_name(branch: str) -> str:
    rest = branch[len("wcc/"):]
    match = re.match(r"phase-([fb])(\d+)$", rest)
    if match:  # wcc named phase branches in lower case, Build looks for project/phase-F1
        rest = "phase-%s%s" % (match.group(1).upper(), match.group(2))
    return "project/" + rest


def blockers(root: str, info: dict) -> list[str]:
    """Reasons to move the project only at a phase boundary, with wcc's own steps."""
    found = []
    if info["status"] not in STATUSES:
        found.append("STATUS.md has no known `STATUS:` line; repair it with /wcc:status first")
    phases_dir = paths.project(root, "phases")
    roadmap = docfile.strip_comments(docfile.read(paths.project(root, "ROADMAP.md")))
    if os.path.isdir(phases_dir):
        for phase in sorted(os.listdir(phases_dir)):
            planned = os.path.isfile(os.path.join(phases_dir, phase, "PLAN.md"))
            if planned and re.search(r"^- \[[ !]\] " + re.escape(phase) + r" ", roadmap, re.M | re.I):
                found.append("phase %s is planned but not finished; finish it with /wcc:phase" % phase)
    if not _has_git(root):
        return found
    if _git_out(root, "status", "--porcelain", "--untracked-files=no"):
        found.append("tracked files have uncommitted changes; commit them first")
    if not _git_ok(root, "rev-parse", "--verify", "--quiet", "main"):
        current = _git_out(root, "branch", "--show-current")
        found.append("the repository has no branch main; rename the default branch with "
                     "`git branch -m <name> main` on the client's yes (the current branch is %s)"
                     % (current or "a detached HEAD"))
    base = base_branch(root, info, renamed=False)
    for branch in wcc_branches(root):
        if branch.startswith("wcc/milestone-") or not base:
            continue
        if not _git_ok(root, "merge-base", "--is-ancestor", branch, base):
            found.append("branch %s is not merged into %s; finish its phase with /wcc:phase" % (branch, base))
    worktrees = [line for line in _git_out(root, "worktree", "list", "--porcelain").split("\n")
                 if line.startswith("worktree ")]
    if len(worktrees) > 1:
        found.append("worktrees of a wcc run still exist (%s); finish the run with /wcc:phase"
                     % ", ".join(paths.posix(w[len("worktree "):]) for w in worktrees[1:]))
    return found


def base_branch(root: str, info: dict, renamed: bool = True) -> str | None:
    """The branch wcc built on: the milestone branch while it is not in main, else main."""
    number = milestone_number(root, info)
    if number:
        branch = ("project/milestone-%s" if renamed else "wcc/milestone-%s") % number
        if _git_ok(root, "rev-parse", "--verify", "--quiet", branch):
            in_main = _git_ok(root, "rev-parse", "--verify", "--quiet", "main") and _git_ok(
                root, "merge-base", "--is-ancestor", branch, "main")
            if not in_main:
                return branch
    return "main" if _git_ok(root, "rev-parse", "--verify", "--quiet", "main") else None


def survey(root: str) -> dict:
    info = read_status(root)
    number = milestone_number(root, info)
    is_released = released(root, number)
    open_ph = state.open_phases(root, number) if number else []
    checks = _open_checks(root)
    result = {
        "info": info,
        "milestone": number,
        "released": is_released,
        "open_phases": open_ph,
        "checks": checks,
        "target": target(info["status"], number, is_released, open_ph, checks, info["reason"]),
        "blockers": blockers(root, info),
        "phase_folders": _list(paths.project(root, "phases")),
        "results": [name[:-3] for name in _list(paths.project(root, "decisions")) if name.endswith(".md")],
        "pending": [],
        "options": _options(root),
        "feedback": os.path.isfile(paths.project(root, "FEEDBACK.md")),
        "branches": wcc_branches(root) if _has_git(root) else [],
        "other_refs": _other_refs(root),
    }
    result["pending"] = [topic for topic in _clarify_topics(info["decisions"]) if topic not in result["results"]]
    return result


def _list(folder: str) -> list[str]:
    return sorted(os.listdir(folder)) if os.path.isdir(folder) else []


def _open_checks(root: str) -> list[str]:
    found = []
    folder = paths.project(root, "phases")
    for phase in _list(folder):
        text = docfile.strip_comments(docfile.read(os.path.join(folder, phase, "CHECKS.md")))
        for block in re.split(r"^## ", text, flags=re.M)[1:]:
            result = re.search(r"^- Result:\s*(.*)$", block, re.M)
            if result is None or result.group(1).strip().lower().startswith(("open", "does not fit")):
                found.append("%s (%s)" % (block.split()[0], phase))
    return found


def _clarify_topics(text: str) -> list[str]:
    return [m.group(2) for m in CLARIFY_LINE.finditer(text or "")]


def _options(root: str) -> list[str]:
    """Options of OPTIONS.md that differ from the values the plugin fixed."""
    text = docfile.read(paths.project(root, "OPTIONS.md"))
    differ = []
    for key, default in OPTION_DEFAULTS.items():
        value = docfile.value(text, key)
        if value and value.lower() != default:
            differ.append("%s: %s" % (key, value))
    return differ


def _other_refs(root: str) -> list[str]:
    """Tracked files outside the planning documents and CI that name wcc's branches or tags."""
    if not _has_git(root):
        return []
    out = _git_out(root, "grep", "-l", "-I", "-e", "wcc/milestone-", "-e", "wcc/phase-", "-e", "wcc-milestone-")
    return [f for f in out.split("\n") if f and not f.startswith((".project/", ".github/")) and f != "CLAUDE.md"]


def render_survey(found: dict) -> str:
    info, goal = found["info"], found["target"]
    lines = ["wcc project: status %s, wcc version %s" % (info["status"] or "-", info["wcc_version"] or "-")]
    approved = goal["approved"]
    build = goal.get("build")
    lines.append("Becomes: mode %s, approved %s%s" % (
        goal["mode"], approved, (", Build %s" % build) if build else ""))
    if found["phase_folders"]:
        lines.append("Phase folders to move: " + ", ".join(found["phase_folders"]))
    if found["results"]:
        lines.append("Clarification results to work in: " + ", ".join(found["results"]))
    if found["pending"]:
        lines.append("Clarifications without result, need a brief: " + ", ".join(found["pending"]))
    if found["branches"]:
        lines.append("Branches to rename: " + ", ".join(found["branches"]))
    if found["options"]:
        lines.append("Options that differ from the fixed values: " + "; ".join(found["options"]))
    if found["feedback"]:
        lines.append("FEEDBACK.md holds findings to sort in Check")
    if found["other_refs"]:
        lines.append("Files that still name wcc branches or tags: " + ", ".join(found["other_refs"]))
    for reason in found["blockers"]:
        lines.append("Blocked: " + reason)
    return "\n".join(lines)


# ---------------------------------------------------------------- converting documents


def convert_rules(text: str, version: str) -> tuple[str, bool]:
    """The project CLAUDE.md with the plugin's rules in place of wcc's.

    Returns the text and whether wcc's rules were found and replaced. The
    section "Build and test commands" keeps the project's content.
    """
    template = docfile.set_value(_template("project-CLAUDE.md"), "project version", version)
    commands = docfile.section(text, "Build and test commands").strip()
    if commands and not re.fullmatch(r"<[^<>]*>", commands):
        template = re.sub(r"<filled in when Build sets up the project>", lambda _: commands, template)
    if re.match(r"\s*# Project rules \(wcc\)", text):
        return template, True
    heading = re.search(r"^## wcc rules[ \t]*$", text, re.M)
    body = template.split("\n", 1)[1].lstrip("\n")
    if heading:
        return text[: heading.start()] + "## Project rules\n\n" + body, True
    return text.rstrip("\n") + "\n\n## Project rules\n\n" + body, False


def convert_decisions(text: str) -> str:
    """Template header; `Phase:` becomes `By:` and `Where:` in every entry."""
    first = re.search(r"^## \d{4}-\d{2}-\d{2}", text, re.M)
    entries = text[first.start():] if first else ""
    blocks = re.split(r"(?=^## )", entries, flags=re.M)
    out = []
    for block in blocks:
        if not block.strip():
            continue
        if not re.search(r"^- By:", block, re.M):
            kind = re.search(r"^- Type:\s*(\w+)", block, re.M)
            kind = kind.group(1).lower() if kind else ""
            by = "client" if kind in ("approval", "change") or re.search(r"\bQ\d+\b", block) else "team"
            phase = re.search(r"^- Phase:[ \t]*(.*)$", block, re.M)
            if phase:
                block = block[: phase.start()] + "- By: %s\n- Where: %s" % (
                    by, _where(phase.group(1).strip(), kind)) + block[phase.end():]
            else:
                type_line = re.search(r"^- Type:.*$", block, re.M)
                at = type_line.end() if type_line else block.find("\n")
                block = block[:at] + "\n- By: " + by + block[at:]
        out.append(block)
    header = _template("DECISIONS.md").rstrip("\n") + "\n\n"
    return header + "".join(out)


def _where(phase: str, kind: str) -> str:
    match = re.match(r"phase\s+(\S+)", phase, re.I)
    if match:
        return "build " + match.group(1)
    if phase.lower() == "spec" and kind == "approval":
        return "elaboration"
    return WHERE.get(phase.lower(), phase)


def convert_roadmap(text: str) -> str:
    template_comment = docfile.COMMENT.search(_template("ROADMAP.md"))
    first_heading = re.search(r"^## ", text, re.M)
    comment = docfile.COMMENT.search(text)
    if template_comment and comment and (not first_heading or comment.start() < first_heading.start()):
        text = text[: comment.start()] + template_comment.group(0) + text[comment.end():]
    text = re.sub(r"^[ \t]*Stops for: manual check\.?[ \t]*\n", "", text, flags=re.M)
    text = re.sub(r"[ \t]*Stops for: manual check\.?", "", text)
    return text.replace("wcc-milestone-", "milestone-")


def convert_requirements(text: str) -> str:
    """The intro of the template, up to the first section."""
    template = _template("REQUIREMENTS.md")
    intro = template[template.index("\n") + 1: template.index("\n## ")]
    start = text.find("\n")
    section = re.search(r"^## ", text, re.M)
    if start < 0 or not section:
        return text
    return text[: start + 1] + intro + "\n" + text[section.start():]


def convert_backlog(text: str) -> str:
    template = _template("BACKLOG.md")
    header = template[: template.index("\n- [")] + "\n"
    first = re.search(r"^- \[", text, re.M)
    return header + "\n" + text[first.start():] if first else template


def convert_idea(text: str) -> tuple[str, bool]:
    """`Open for the SPEC` becomes `Open for the design`; an empty `In clarification` goes.

    Returns the text and whether an `In clarification` section with entries stays.
    """
    text = re.sub(r"^## Open for the SPEC[ \t]*$", "## Open for the design", text, flags=re.M)
    match = re.search(r"^## In clarification[ \t]*\n", text, re.M)
    if not match:
        return text, False
    if docfile.items(docfile.section(text, "In clarification")):
        return text, True
    rest = text[match.end():]
    end = re.search(r"^## ", rest, re.M)
    return text[: match.start()] + (rest[end.start():] if end else ""), False


def state_text(goal: dict, questions: str, threads: list[str]) -> str:
    text = _template("STATE.md")
    text = docfile.set_value(text, "Mode", goal["mode"])
    text = docfile.set_value(text, "Approved", goal["approved"])
    if questions:
        text = _replace_none(text, "## Questions", questions)
    if threads:
        text = _replace_none(text, "## Threads", "\n".join("- " + t for t in threads))
    return text


def build_text(goal: dict, milestone: str, last: str) -> str:
    text = _template("BUILD.md")
    for key, value in (("Build", goal["build"]), ("Milestone", milestone),
                       ("Branch", "project/milestone-" + milestone), ("Last finished phase", last),
                       ("Stopped for", goal.get("stopped", "-"))):
        text = docfile.set_value(text, key, value)
    return text


def _replace_none(text: str, heading: str, new: str) -> str:
    at = text.index(heading)
    none = text.index("\n- none", at)
    return text[: none + 1] + new + text[none + len("\n- none"):]


def rewrite_questions(text: str) -> str:
    return CLARIFY_LINE.sub(lambda m: "%s.project/work/clarify/%s/" % (m.group(1), m.group(2)), text)


# ---------------------------------------------------------------- applying


def _move(root: str, source: str, target_path: str) -> bool:
    """Move a file or folder; through git when it is tracked. False if the target exists."""
    if not os.path.exists(source) or os.path.exists(target_path):
        return False
    os.makedirs(os.path.dirname(target_path), exist_ok=True)
    relative = os.path.relpath(source, root).replace("\\", "/")
    if _has_git(root) and _tracked(root, relative) and os.path.isfile(source):
        paths.git(["mv", "--", relative, os.path.relpath(target_path, root).replace("\\", "/")], root, check=True)
    else:
        if _has_git(root) and _tracked(root, relative):
            paths.git(["rm", "-r", "-q", "--cached", "--", relative], root, check=True)
        shutil.move(source, target_path)
    return True


def _remove(root: str, path: str) -> None:
    relative = os.path.relpath(path, root).replace("\\", "/")
    if _has_git(root) and _tracked(root, relative):
        paths.git(["rm", "-r", "-q", "--", relative], root, check=True)
    elif os.path.isdir(path):
        shutil.rmtree(path)
    elif os.path.exists(path):
        os.remove(path)


def _rewrite(path: str, convert) -> bool:
    text = docfile.read(path)
    if not text:
        return False
    new = convert(text)
    if new != text:
        docfile.write(path, new)
        return True
    return False


def migrate(root: str) -> tuple[list[str], list[str]]:
    """Move the project; returns what was done and the follow-ups for the conversation."""
    found = survey(root)
    if found["blockers"]:
        raise SystemExit("\n".join("blocked: " + b for b in found["blockers"]))
    info, goal, number = found["info"], found["target"], found["milestone"]
    done: list[str] = []
    follow: list[str] = []
    git_before = _has_git(root)

    # branches and tags first, so the planning branch starts from the renamed base
    if git_before:
        for branch in found["branches"]:
            new = new_branch_name(branch)
            if _git_ok(root, "rev-parse", "--verify", "--quiet", new):
                follow.append("branch %s kept: %s exists already" % (branch, new))
                continue
            paths.git(["branch", "-m", branch, new], root, check=True)
            done.append("branch %s -> %s" % (branch, new))
        for tag in [t for t in _git_out(root, "tag", "-l", "wcc-milestone-*").split("\n") if t]:
            new = tag[len("wcc-"):]
            if not _git_ok(root, "rev-parse", "--verify", "--quiet", "refs/tags/" + new):
                paths.git(["tag", new, tag + "^{commit}"], root, check=True)
                done.append("tag %s on the commit of %s" % (new, tag))
        base = base_branch(root, info)
        if base and not _git_ok(root, "rev-parse", "--verify", "--quiet", paths.PLAN_BRANCH):
            paths.git(["branch", paths.PLAN_BRANCH, base], root, check=True)
            done.append("branch %s from %s" % (paths.PLAN_BRANCH, base))

    done += setup.init_git(root)  # on project/plan before any file changes
    ignore = os.path.join(root, ".gitignore")
    text = docfile.read(ignore)
    kept = [line for line in text.split("\n") if line.strip() not in WCC_IGNORES]
    if "\n".join(kept) != text:
        docfile.write(ignore, "\n".join(kept))
        done.append(".gitignore: wcc's lines removed")
    done += setup.init_work(root)

    # working files into .project/work/
    for phase in found["phase_folders"]:
        if _move(root, paths.project(root, "phases", phase), paths.work(root, "phases", phase)):
            done.append("phase folder %s -> .project/work/phases/" % phase)
        else:
            follow.append("phase folder %s left in .project/phases/: the target exists" % phase)
    if os.path.isdir(paths.project(root, "phases")) and not os.listdir(paths.project(root, "phases")):
        os.rmdir(paths.project(root, "phases"))
    if _move(root, paths.project(root, "research", "EXPERIMENTS.md"), paths.project(root, "EXPERIMENTS.md")):
        done.append("research/EXPERIMENTS.md -> EXPERIMENTS.md")
    if _move(root, paths.project(root, "research", "experiments"), paths.work(root, "experiments", "wcc")):
        done.append("research/experiments/ -> .project/work/experiments/wcc/")
    research = paths.project(root, "research")
    if os.path.isdir(research) and not os.listdir(research):
        os.rmdir(research)
    for topic in found["results"]:
        source = paths.project(root, "decisions", topic + ".md")
        target_file = paths.work(root, "clarify", topic, "result.md")
        if not os.path.exists(target_file):
            os.makedirs(os.path.dirname(target_file), exist_ok=True)
            shutil.copyfile(source, target_file)
        _remove(root, source)
        done.append("decisions/%s.md -> .project/work/clarify/%s/result.md" % (topic, topic))
    decisions_dir = paths.project(root, "decisions")
    if os.path.isdir(decisions_dir) and not os.listdir(decisions_dir):
        os.rmdir(decisions_dir)
    for topic in found["pending"]:
        os.makedirs(paths.work(root, "clarify", topic), exist_ok=True)
        follow.append("clarification %s has no result: write its brief from the question" % topic)
    threads = ["Moved from wcc %s on %s at status %s%s" % (
        info["wcc_version"] or "?", datetime.date.today().isoformat(), info["status"],
        ("; last done: " + info["last"]) if info["last"] else "")]
    if info["status"] == "BLOCKED" and (info["reason"] or info["decision"]):
        threads.append("wcc stopped for: %s%s" % (info["reason"] or "-",
                                                  ("; decision needed: " + info["decision"]) if info["decision"] else ""))
    if found["feedback"]:
        _move(root, paths.project(root, "FEEDBACK.md"), paths.work(root, "wcc-FEEDBACK.md"))
        threads.append("Findings reported under wcc wait in .project/work/wcc-FEEDBACK.md: sort them as in Check")
        follow.append("findings of FEEDBACK.md: sort them as in Check, then delete .project/work/wcc-FEEDBACK.md")
    if os.path.exists(paths.project(root, "OPTIONS.md")):
        _remove(root, paths.project(root, "OPTIONS.md"))
        done.append("OPTIONS.md removed: the plugin has no options")
        if found["options"]:
            follow.append("the client had set %s; the plugin fixes these, tell them in one line"
                          % "; ".join(found["options"]))

    # the state
    docfile.write(paths.work(root, "STATE.md"), state_text(goal, rewrite_questions(info["decisions"]), threads))
    done.append("STATE.md: mode %s, approved %s" % (goal["mode"], goal["approved"]))
    if goal["build"]:
        docfile.write(paths.work(root, "BUILD.md"), build_text(goal, number, last_phase(root, number)))
        done.append("BUILD.md: Build %s, milestone %s" % (goal["build"], number))

    # the documents
    version = paths.plugin_version()
    rules = os.path.join(root, "CLAUDE.md")
    new_rules, replaced = convert_rules(docfile.read(rules), version)
    docfile.write(rules, new_rules)
    done.append("CLAUDE.md: the plugin's rules, project version %s" % version)
    follow.append("CLAUDE.md: compare with the version before the move (git) and keep the lines that "
                  "name something of this project")
    if not replaced:
        follow.append("CLAUDE.md: wcc's rules were not found by their heading; remove them by hand")
    for name, convert in (("DECISIONS.md", convert_decisions), ("ROADMAP.md", convert_roadmap),
                          ("REQUIREMENTS.md", convert_requirements), ("BACKLOG.md", convert_backlog)):
        if _rewrite(paths.project(root, name), convert):
            done.append(name + " in the plugin's form")
    idea_path = paths.project(root, "IDEA.md")
    idea_text = docfile.read(idea_path)
    if idea_text:
        new_idea, open_clarify = convert_idea(idea_text)
        if new_idea != idea_text:
            docfile.write(idea_path, new_idea)
            done.append("IDEA.md in the plugin's form")
        if open_clarify:
            follow.append("IDEA.md: questions under 'In clarification' become questions in STATE.md")
    ci_files = []
    if _has_git(root):
        for name in [f for f in _git_out(root, "ls-files", ".github").split("\n") if f]:
            if _rewrite(os.path.join(root, name), _rewrite_refs):
                ci_files.append(name)
                done.append("%s: wcc's branch and tag names replaced" % name)
    for name in found["other_refs"]:
        follow.append("%s names wcc's branches or tags; a plan of the next phase changes it" % name)
    if found["results"]:
        follow.append("clarification results arrived: work each in as `state` shows them")
    if goal["approved"] != "no" or info["status"] == "SPEC_REVIEW":
        follow.append("requirements without 'Accepted when:' (check-docs lists them): draft them and "
                      "let the client confirm")

    _remove(root, paths.project(root, "STATUS.md"))
    done.append("STATUS.md removed")

    if _has_git(root):
        names = ["CLAUDE.md", ".gitignore", ".gitattributes"] + ci_files + [
            ".project/" + name for name in DOCUMENTS if os.path.exists(paths.project(root, name))]
        paths.git(["add", "--"] + [n for n in names if os.path.exists(os.path.join(root, n))], root, check=True)
        if not _git_ok(root, "diff", "--cached", "--quiet"):
            paths.git(["commit", "-q", "-m", "Move the project from wcc to the plugin project"], root, check=True)
            done.append("committed on " + paths.PLAN_BRANCH)
    return done, follow


def _rewrite_refs(text: str) -> str:
    for old, new in (("wcc/milestone-", "project/milestone-"), ("wcc/phase-", "project/phase-"),
                     ("wcc-milestone-", "milestone-")):
        text = text.replace(old, new)
    return text
