"""Reading and changing the Markdown files of a project.

The files hold `Key: value` lines and sections under `## ` headings with
`- ` items. HTML comments are notes for the reader and never data.
"""

from __future__ import annotations

import os
import re

COMMENT = re.compile(r"<!--.*?-->", re.S)


def read(path: str) -> str:
    if not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def strip_comments(text: str) -> str:
    return COMMENT.sub("", text)


def value(text: str, key: str) -> str | None:
    """The value of the first line `Key: value` outside comments."""
    match = re.search(r"^" + re.escape(key) + r":[ \t]*(.*)$", strip_comments(text), re.M)
    return match.group(1).strip() if match else None


def set_value(text: str, key: str, new: str) -> str:
    """Set `Key: value`; the line is added after the title if missing."""
    pattern = re.compile(r"^" + re.escape(key) + r":[ \t]*.*$", re.M)
    for match in pattern.finditer(text):
        if not _in_comment(text, match.start()):
            return text[: match.start()] + key + ": " + new + text[match.end():]
    lines = text.split("\n")
    insert = 1
    while insert < len(lines) and lines[insert].strip() == "":
        insert += 1
    lines.insert(insert, key + ": " + new)
    return "\n".join(lines)


def _in_comment(text: str, position: int) -> bool:
    return any(m.start() <= position < m.end() for m in COMMENT.finditer(text))


def section(text: str, heading: str) -> str:
    """The body of `## heading` up to the next heading of level one or two."""
    clean = strip_comments(text)
    match = re.search(r"^##[ \t]+" + re.escape(heading) + r"[ \t]*$", clean, re.M)
    if not match:
        return ""
    rest = clean[match.end():]
    end = re.search(r"^#{1,2}[ \t]", rest, re.M)
    return rest[: end.start()] if end else rest


def items(body: str) -> list[str]:
    """Top-level `- ` items of a section, with their indented lines; `none` is no item."""
    result: list[str] = []
    for line in body.split("\n"):
        if line.startswith("- "):
            result.append(line[2:].strip())
        elif result and line.startswith(" ") and line.strip():
            result[-1] += "\n" + line.strip()
    return [item for item in result if item.lower() not in ("none", "none.")]


def headings(text: str, level: int = 2) -> list[str]:
    prefix = "#" * level
    return [m.group(1).strip() for m in re.finditer(r"^" + prefix + r"[ \t]+(.+)$", strip_comments(text), re.M)]
