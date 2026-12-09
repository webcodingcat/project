# wcc: move a project made with wcc to this plugin

`state` says `wcc project` when `.project/STATUS.md` exists: the project
was made with wcc, this plugin's predecessor. Its decisions, documents
and code stay; their form and the state change. The script does what
needs no judgment; you do the rest, in this turn, before anything else.

## 1. Look, changing nothing

Run `migrate-wcc --check`. It prints the wcc status, what the project
becomes (mode, approved milestone, Build), and what it would move.

- `Blocked:` lines: the project is moved only at a phase boundary,
  because a half-built phase of wcc cannot be resumed by Build. Tell the
  client in plain words what is unfinished and the wcc command that
  finishes it (wcc stays installed beside this plugin), then stop. A
  missing `main` is asked as for a new project.
- If the client still runs a wcc session in this folder, it ends first.

## 2. The client agrees once

Say in a few lines what changes for them: from now on `/project:plan`
replaces every wcc command and `/project:build` builds; where the
project stands afterwards; options they had set that are now fixed; that
nothing they decided is lost. Ask once.

## 3. Move

Run `migrate-wcc`. It renames the `wcc/*` branches to `project/*`, tags
each `wcc-milestone-<n>` again as `milestone-<n>`, creates
`project/plan` from the branch wcc built on and switches to it, moves the
phase folders, the experiments and the clarification results into
`.project/work/`, writes STATE.md and BUILD.md from STATUS.md, replaces
wcc's rules in CLAUDE.md (keeping "Build and test commands"), brings
DECISIONS, ROADMAP, REQUIREMENTS, BACKLOG and IDEA into this plugin's
form, writes the hooks, and commits. It prints `Done:` and `Follow-up:`
lines.

## 4. Follow-ups

Work through the `Follow-up:` lines, then commit on `project/plan`:

- **CLAUDE.md**: compare with the version before the move (`git show
  HEAD~1:CLAUDE.md`). Lines that name something of this project (a path,
  a command, a service) go back into the section they stood in; a line
  you cannot place goes to the client as a question.
- **Clarification results**: each folder in `.project/work/clarify/` with
  a `result.md` is worked in as "Questions" in the skill says. Results
  wcc already worked in are in DECISIONS.md; check that, then delete the
  folder. `prototype-learnings` goes into IDEA.md and the design like an
  answer.
- **Clarifications without a result**: write the brief from the question
  in STATE.md, and tell the client to start `/project:clarify <topic>`.
- **Findings** in `.project/work/wcc-FEEDBACK.md`: sort them with the
  client as in Check, then delete the file.
- **Accepted when**: wcc's requirements have none. Run `check-docs`; for
  every requirement of the approved and later milestones it names,
  draft the line from the phase's success criteria and the requirement,
  and let the client confirm the list at once (Design). A requirement
  already done needs none.
- **Files that name wcc's branches or tags** outside the documents: a
  plan of the next phase changes them; note it as a thread, Build is told
  by ROADMAP.md (add it to the next phase's entry).

Record one decision: `Moved from wcc to the plugin project`, `Type:
change`, `By: client`, `Where:` the mode, with the wcc version. Tell the
client that the hooks take effect from the next session. Then run `state`
again and act on its `Next:` lines.
