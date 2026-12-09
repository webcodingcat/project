"""Checks of the documents and of a phase's test map that need no judgment."""

from __future__ import annotations

import os
import re

from . import docfile, paths

PLACEHOLDER = re.compile(r"<[^<>\n]{3,}>")
REQUIREMENT = re.compile(r"^- ([A-Z]+-\d{2,})\b(.*)$")
LEVEL = re.compile(r"\[(unit|e2e|none|manual)\]\s*$")
PHASE = re.compile(r"^- \[[ x!]\] ([0-9]{2,}|[FB]\d+) ")

IDEA_SECTIONS = (
    "Idea", "Project type", "Problem", "Goals", "Scope of the first version",
    "Target vision (final scope)", "Non-goals", "Constraints",
    "Repository and publication", "Documentation", "Success criterion",
)
SPEC_SECTIONS = (
    "Stack", "References", "Accounts and secrets", "Machine prerequisites",
    "Repository", "Release", "Documentation",
)


def placeholders(text: str) -> list[str]:
    return [m.group(0) for m in PLACEHOLDER.finditer(docfile.strip_comments(text))]


def check_idea(root: str) -> list[str]:
    text = docfile.read(paths.project(root, "IDEA.md"))
    if not text:
        return ["IDEA.md is missing"]
    problems = []
    present = docfile.headings(text)
    for name in IDEA_SECTIONS:
        if name not in present:
            problems.append("IDEA.md: section '%s' is missing" % name)
        elif not docfile.section(text, name).strip():
            problems.append("IDEA.md: section '%s' is empty" % name)
    for found in placeholders(text):
        problems.append("IDEA.md: placeholder left: " + found)
    return problems


def milestone_requirements(text: str) -> tuple[dict, list[str]]:
    """Requirements under `## Milestone <n>` sections: ID -> line, and problems."""
    found: dict = {}
    problems = []
    current = None
    lines = docfile.strip_comments(text).split("\n")
    for index, line in enumerate(lines):
        heading = re.match(r"^## (.+)$", line)
        if heading:
            current = heading.group(1) if heading.group(1).startswith("Milestone") else None
            continue
        if current is None:
            continue
        match = REQUIREMENT.match(line)
        if not match:
            continue
        rid = match.group(1)
        if rid in found:
            problems.append("REQUIREMENTS.md: %s appears twice" % rid)
        found[rid] = line
        following_index = index + 1
        while (following_index < len(lines) and lines[following_index].startswith("  ")
               and not lines[following_index].lstrip().startswith("- ")):
            line += " " + lines[following_index].strip()
            following_index += 1
        if not LEVEL.search(line):
            problems.append("REQUIREMENTS.md: %s has no test level [unit|e2e|none|manual] at the end" % rid)
        following = lines[following_index] if following_index < len(lines) else ""
        if not rid.startswith("DOC-") and "Accepted when:" not in following:
            problems.append("REQUIREMENTS.md: %s has no 'Accepted when:' line below it" % rid)
    return found, problems


def roadmap_phases(text: str) -> list[dict]:
    """Phase entries with their requirement IDs and success criteria."""
    phases = []
    current = None
    for line in docfile.strip_comments(text).split("\n"):
        match = PHASE.match(line)
        if match:
            current = {"id": match.group(1), "text": line, "done": line.startswith("- [x]")}
            phases.append(current)
        elif line.startswith("## ") or (line.startswith("- ") and current is not None):
            current = None
        elif current is not None:
            current["text"] += "\n" + line
    for phase in phases:
        req = re.search(r"Requirements:\s*([^.\n]*(?:\n\s+[^.\n]*)*)", phase["text"])
        phase["requirements"] = re.findall(r"[A-Z]+-\d{2,}", req.group(1)) if req else []
        criteria = phase["text"].split("Success criteria:", 1)
        phase["criteria"] = len(re.findall(r"^\s+\d+\.\s", criteria[1], re.M)) if len(criteria) > 1 else 0
    return phases


def check_plan(root: str) -> list[str]:
    problems = []
    req_text = docfile.read(paths.project(root, "REQUIREMENTS.md"))
    road_text = docfile.read(paths.project(root, "ROADMAP.md"))
    spec_text = docfile.read(paths.project(root, "SPEC.md"))
    for name, text in (("REQUIREMENTS.md", req_text), ("ROADMAP.md", road_text), ("SPEC.md", spec_text),
                       ("ARCHITECTURE.md", docfile.read(paths.project(root, "ARCHITECTURE.md")))):
        if not text:
            problems.append(name + " is missing")
        else:
            problems += ["%s: placeholder left: %s" % (name, p) for p in placeholders(text)]
    if spec_text:
        present = docfile.headings(spec_text)
        problems += ["SPEC.md: section '%s' is missing" % s for s in SPEC_SECTIONS if s not in present]
    requirements, found = milestone_requirements(req_text)
    problems += found
    phases = roadmap_phases(road_text)
    covered: dict = {}
    for phase in phases:
        if phase["done"]:
            continue
        if not phase["id"].startswith(("F", "B")) and not 2 <= phase["criteria"] <= 5:
            problems.append("ROADMAP.md: phase %s has %d success criteria, not 2 to 5" % (phase["id"], phase["criteria"]))
        for rid in phase["requirements"]:
            covered.setdefault(rid, []).append(phase["id"])
            if rid not in requirements:
                problems.append("ROADMAP.md: phase %s names %s, which no milestone section of REQUIREMENTS.md holds" % (phase["id"], rid))
    for rid, line in requirements.items():
        if rid.startswith("DOC-"):
            continue
        where = covered.get(rid, [])
        if not where and not _coverage_done(req_text, rid):
            problems.append("ROADMAP.md: %s is in no phase" % rid)
        elif len(where) > 1:
            problems.append("ROADMAP.md: %s is in several phases: %s" % (rid, ", ".join(where)))
    return problems


def _coverage_done(req_text: str, rid: str) -> bool:
    row = re.search(r"^\|\s*" + re.escape(rid) + r"\s*\|[^|]*\|\s*(\S[^|]*)\|", req_text, re.M)
    return bool(row and row.group(1).strip())


def check_documents(root: str) -> list[str]:
    return check_idea(root) + check_plan(root)


def test_rows(phase_folder: str) -> list[dict]:
    rows = []
    text = docfile.read(os.path.join(phase_folder, "TESTS.md"))
    for line in text.split("\n"):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 5 or not re.match(r"[A-Z]+-\d{2,}$", cells[0]):
            continue
        test = cells[3]
        if ":" not in test:
            rows.append({"requirement": cells[0], "file": None, "name": test})
            continue
        file_part, name = test.split(":", 1)
        rows.append({"requirement": cells[0], "file": file_part.strip(), "name": name.strip()})
    return rows


def check_tests(phase_folder: str, checkout: str) -> list[str]:
    """Every row's test exists in its file; finding none at all is a failure."""
    rows = test_rows(phase_folder)
    if not rows:
        return ["TESTS.md in %s has no rows" % phase_folder]
    problems = []
    for row in rows:
        if not row["file"]:
            problems.append("%s: no file in '%s'" % (row["requirement"], row["name"]))
            continue
        path = os.path.join(checkout, row["file"])
        text = docfile.read(path)
        if not text:
            problems.append("%s: test file %s is missing" % (row["requirement"], row["file"]))
            continue
        name = row["name"]
        candidates = {name, name.split("/")[-1].strip(), name.split(">")[-1].strip()}
        if not any(candidate and candidate in text for candidate in candidates):
            problems.append("%s: %s not found in %s" % (row["requirement"], name.split("/")[-1].strip(), row["file"]))
    return problems


def next_id(root: str, prefix: str) -> str:
    """The next free number for Q, F or B across the files that use it."""
    if prefix == "Q":
        files = [paths.work(root, "STATE.md"), paths.work(root, "BUILD.md"), paths.project(root, "DECISIONS.md")]
    else:
        files = [paths.project(root, "ROADMAP.md")]
    highest = 0
    for path in files:
        for match in re.finditer(r"\b" + prefix + r"(\d+)\b", docfile.strip_comments(docfile.read(path))):
            highest = max(highest, int(match.group(1)))
    return "%s%d" % (prefix, highest + 1)
