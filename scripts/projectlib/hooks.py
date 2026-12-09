"""Hooks of the plugin, and writing them into a project's local settings.

A hook command is one fixed string for every operating system, and the
interpreter is `python` on Windows and `python3` elsewhere, so the hooks
cannot live in the plugin's hooks.json. The setup writes them with the
full path of the Python that runs this script into the project's
`.claude/settings.local.json`, which holds for this machine only.

A hook never blocks work by failing: every handler swallows its errors
and exits 0. Only the guard denies, and only by its JSON answer.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import sys

from . import docfile, paths

MARK = "project.py\" hook "
SKILLS = ("plan", "build", "clarify")
WARN_TOKENS = int(os.environ.get("PROJECT_CONTEXT_WARN", "250000"))
HANDOVER_TOKENS = int(os.environ.get("PROJECT_CONTEXT_HANDOVER", "300000"))
TAIL_BYTES = 256 * 1024
HEARTBEAT_SECONDS = 60
TEAM_LEAD_FILES = ("CLAUDE.md", ".gitignore", ".gitattributes", ".env.example",
                   ".claude/settings.json", ".claude/settings.local.json")


# ---------------------------------------------------------------- settings

def command(name: str) -> str:
    return '"%s" "%s" hook %s' % (paths.posix(sys.executable), paths.posix(paths.SCRIPT), name)


def wanted() -> dict:
    def entry(name, matcher=None):
        item = {"hooks": [{"type": "command", "command": command(name), "timeout": 10}]}
        if matcher is not None:
            item["matcher"] = matcher
        return item

    return {
        "UserPromptSubmit": [entry("prompt")],
        "PreToolUse": [entry("guard", "Write|Edit|MultiEdit|NotebookEdit|AskUserQuestion")],
        "PostToolUse": [entry("post", "*")],
        "SessionStart": [entry("compact", "compact")],
        "SessionEnd": [entry("end")],
    }


def settings_path(root: str) -> str:
    return os.path.join(root, ".claude", "settings.local.json")


def _ours(item: dict) -> bool:
    return any(MARK in hook.get("command", "") for hook in item.get("hooks", []))


def status(root: str) -> str:
    """`ok`, `missing` or `outdated` (another Python or plugin path)."""
    try:
        with open(settings_path(root), encoding="utf-8") as f:
            current = json.load(f).get("hooks", {})
    except (OSError, ValueError):
        return "missing"
    found = [item for items in current.values() for item in items if _ours(item)]
    if not found:
        return "missing"
    expected = wanted()
    for event, items in expected.items():
        mine = [item for item in current.get(event, []) if _ours(item)]
        if mine != items:
            return "outdated"
    return "ok"


def write(root: str) -> str:
    path = settings_path(root)
    try:
        with open(path, encoding="utf-8") as f:
            settings = json.load(f)
    except OSError:
        settings = {}
    except ValueError:
        raise SystemExit("%s is not valid JSON; fix it first" % path)
    hooks = settings.setdefault("hooks", {})
    for event in list(hooks):
        hooks[event] = [item for item in hooks[event] if not _ours(item)]
        if not hooks[event]:
            del hooks[event]
    for event, items in wanted().items():
        hooks.setdefault(event, []).extend(items)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(settings, f, indent=2)
        f.write("\n")
    return path


# ---------------------------------------------------------------- sessions

def marker_path(root: str, session_id: str) -> str:
    safe = re.sub(r"[^A-Za-z0-9_.-]", "_", session_id)
    return paths.work(root, "sessions", safe + ".json")


def read_marker(root: str, session_id: str) -> dict | None:
    try:
        with open(marker_path(root, session_id), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def write_marker(root: str, session_id: str, marker: dict) -> None:
    path = marker_path(root, session_id)
    if not os.path.isdir(paths.work(root)):
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(marker, f)


def register(root: str, session_id: str, skill: str) -> None:
    marker = read_marker(root, session_id) or {}
    if marker.get("skill") != skill:
        marker = {"skill": skill, "levels": []}
    write_marker(root, session_id, marker)


def skill_of_prompt(prompt: str) -> str | None:
    match = re.match(r"\s*/project:(plan|build|clarify)\b", prompt or "")
    return match.group(1) if match else None


def skill_of_tool(tool_input: dict) -> str | None:
    match = re.match(r"project:(plan|build|clarify)$", str((tool_input or {}).get("skill", "")))
    return match.group(1) if match else None


# ---------------------------------------------------------------- guard

def allowed(skill: str, relative: str) -> bool:
    """Whether the main session of a skill may write this path of the project."""
    relative = relative.replace("\\", "/")
    if skill == "clarify":
        return relative.startswith(".project/work/clarify/")
    return relative.startswith(".project/") or relative in TEAM_LEAD_FILES


def relative_to_checkout(path: str, cwd: str) -> str | None:
    """The path relative to the checkout it lies in, or None outside of one."""
    path = os.path.abspath(os.path.join(cwd, path))
    for top in _checkouts(cwd):
        try:
            relative = os.path.relpath(path, top)
        except ValueError:
            continue
        if not relative.startswith(".."):
            return relative.replace("\\", "/")
    return None


def _checkouts(cwd: str) -> list[str]:
    tops = []
    result = paths.git(["rev-parse", "--show-toplevel"], cwd)
    if result.returncode == 0:
        tops.append(os.path.normpath(result.stdout.strip()))
    root = paths.main_root(cwd)
    if root not in tops:
        tops.append(root)
    return sorted(tops, key=len, reverse=True)


def deny(reason: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                   "permissionDecision": "deny",
                                   "permissionDecisionReason": reason}}


def guard(event: dict) -> dict | None:
    if event.get("agent_id"):
        return None
    cwd = event.get("cwd") or os.getcwd()
    root = paths.main_root(cwd)
    marker = read_marker(root, event.get("session_id", ""))
    if not marker:
        return None
    if event.get("tool_name") == "AskUserQuestion":
        if marker["skill"] == "build":
            return deny("Build asks no questions. Decide what is the team's; put a question of the "
                        "client's under 'Questions for the client' in BUILD.md, as the skill says.")
        return None
    tool_input = event.get("tool_input") or {}
    target = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not target:
        return None
    relative = relative_to_checkout(target, cwd)
    if relative is None or allowed(marker["skill"], relative):
        return None
    if marker["skill"] == "clarify":
        reason = "A clarification session writes only its result file in .project/work/clarify/."
    else:
        reason = ("The team lead writes no code: %s is outside .project/. Give it to an agent "
                  "(the implementer, the test-writer or the doc-writer)." % relative)
    return deny(reason)


# ---------------------------------------------------------------- context budget

def context_tokens(lines) -> int | None:
    """Tokens of the context as of the last assistant entry of a transcript."""
    for line in reversed(list(lines)):
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if entry.get("type") != "assistant" or entry.get("isSidechain"):
            continue
        usage = (entry.get("message") or {}).get("usage")
        if not usage:
            continue
        return sum(int(usage.get(key) or 0) for key in
                   ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    return None


def transcript_tail(path: str) -> list[str]:
    with open(path, "rb") as f:
        f.seek(0, os.SEEK_END)
        size = f.tell()
        f.seek(max(0, size - TAIL_BYTES))
        lines = f.read().decode("utf-8", errors="replace").splitlines()
    return lines[1:] if size > TAIL_BYTES else lines


def budget_message(tokens: int, level: str, skill: str) -> str:
    thousands = tokens // 1000
    if level == "handover":
        return ("Context budget: about %dk tokens. Hand over now: finish the current step, persist "
                "everything that is not in the files yet into STATE.md, end the turn on a decision "
                "for the client and tell them to continue in a new session with /project:%s."
                % (thousands, skill))
    return ("Context budget: about %dk tokens. Keep STATE.md complete after every turn; a handover "
            "follows at about %dk." % (thousands, HANDOVER_TOKENS // 1000))


def post(event: dict) -> dict | None:
    cwd = event.get("cwd") or os.getcwd()
    root = paths.main_root(cwd)
    session = event.get("session_id", "")
    skill = skill_of_tool(event.get("tool_input")) if event.get("tool_name") == "Skill" else None
    if skill:
        register(root, session, skill)
    marker = read_marker(root, session)
    if marker and marker.get("skill") == "build":
        heartbeat(root)
        return None
    if not marker or marker.get("skill") not in ("plan", "clarify") or event.get("agent_id"):
        return None
    transcript = event.get("transcript_path")
    if not transcript or not os.path.exists(transcript):
        return None
    tokens = context_tokens(transcript_tail(transcript))
    if tokens is None:
        return None
    levels = marker.get("levels", [])
    reached = [name for name, limit in (("warn", WARN_TOKENS), ("handover", HANDOVER_TOKENS))
               if tokens >= limit and name not in levels]
    if not reached:
        return None
    marker["levels"] = levels + reached
    write_marker(root, session, marker)
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                   "additionalContext": budget_message(tokens, reached[-1], marker["skill"])}}


def heartbeat(root: str) -> None:
    """Stamp BUILD.md while Build runs, at most once a minute; also from its agents."""
    path = paths.work(root, "BUILD.md")
    text = docfile.read(path)
    if docfile.value(text, "Build") != "running":
        return
    now = datetime.datetime.now(datetime.timezone.utc)
    last = docfile.value(text, "Heartbeat") or ""
    try:
        previous = datetime.datetime.strptime(last, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
        if (now - previous).total_seconds() < HEARTBEAT_SECONDS:
            return
    except ValueError:
        pass
    docfile.write(path, docfile.set_value(text, "Heartbeat", now.strftime("%Y-%m-%dT%H:%M:%SZ")))


# ---------------------------------------------------------------- other events

def prompt(event: dict) -> None:
    skill = skill_of_prompt(event.get("prompt", ""))
    if skill:
        root = paths.main_root(event.get("cwd") or os.getcwd())
        register(root, event.get("session_id", ""), skill)
    return None


def compact(event: dict) -> dict | None:
    root = paths.main_root(event.get("cwd") or os.getcwd())
    session = event.get("session_id", "")
    marker = read_marker(root, session)
    if not marker:
        return None
    marker["levels"] = []
    write_marker(root, session, marker)
    skill_file = paths.posix(os.path.join(paths.PLUGIN_ROOT, "skills", marker["skill"], "SKILL.md"))
    text = ("The context was compacted. Before anything else, read %s again and run the state "
            "script it names; the files hold the state, not what you remember." % skill_file)
    return {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}}


def end(event: dict) -> None:
    root = paths.main_root(event.get("cwd") or os.getcwd())
    try:
        os.remove(marker_path(root, event.get("session_id", "")))
    except OSError:
        pass
    return None


HANDLERS = {"prompt": prompt, "guard": guard, "post": post, "compact": compact, "end": end}


def run(name: str, stdin) -> int:
    try:
        event = json.loads(stdin.read() or "{}")
        answer = HANDLERS[name](event)
        if answer:
            sys.stdout.write(json.dumps(answer))
    except Exception:  # a hook must never stop the session
        pass
    return 0
