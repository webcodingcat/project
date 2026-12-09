# project: development notes for Claude Code

This repository is a plugin for Claude Code. The person using it is the
client with an idea; Claude is the team lead who builds it with a team of
agents. This file is for whoever develops the plugin: how it is built and
why, so a change does not break the workflow by accident. The README is
for the people who use it. `docs/design.md` keeps the design as it was
discussed; where this file differs, this file holds.

The plugin succeeds wcc (`C:\dev\WebCodingCat\wcc`), whose agents,
templates and rules it took over. A project made with wcc is moved once
(see "Projects made with wcc"). Many rules below carry their reason from
wcc's reference projects; wcc's CLAUDE.md tells the incidents behind them.

## Words

| Word | Meaning |
|------|---------|
| Client | The person working with Claude: owns what and why, and every choice whose consequence lands on them. |
| Team lead | Claude in the plugin's sessions: owns how, delegates, decides technical matters, writes no code. |
| Team | The agents in `agents/`. |
| Mode | Problem, Design, Elaboration, Check, Delivery in the conversation; Build in its own session. Hints, not gates. |
| Milestone plan | What Elaboration shows the client for approval: phases, stack, tests, what they provide, the costly decisions. Called the offer before; renamed because the client approves a plan, not a sale. |
| Milestone | A version (`## Milestone <n>` in ROADMAP.md), built on `project/milestone-<n>`, merged into `main` and tagged `milestone-<n>` at Delivery. |
| Phase | A slice of a milestone that runs and can be checked: `01`, `F<n>` for fixes from Check, `B<n>` for backlog items. Branch `project/phase-<id>`. |
| Plan | One run of the `implementer` for one component (`03-02`), one to three tasks, a wave, a size. |
| Requirement | One checkable capability with an ID (`AUTH-03`), a test level and an `Accepted when:` line. |
| Test map | `TESTS.md` of a phase: one row per promise of a requirement. |

## The three skills

```
/project:plan     the conversation: Problem <-> Design <-> Elaboration,
                  Check, Delivery; the client's one command
/project:build    the team builds the approved milestone, unattended,
                  in its own worktree, in its own session
/project:clarify  one question in depth, in its own session, from a brief
```

They are cut by who is present and which context is needed, not by step.
A skill fixes in its header what a session cannot switch: model, tools,
hooks, who starts it. One skill for everything would carry Build's rules
through the conversation and the reverse. The client still types one
command in everyday work; the conversation names the other two when they
are due. wcc cut by step (idea, spec, prepare, phase, report, change,
release, ...); going back meant switching skills, and users could not
explain the line between report and change.

Where the host has a tool to start sessions (Claude Desktop), the
conversation starts Build itself, on the client's yes, and resumes it by
a message to the same session. A child session wakes its parent at every
turn end of the child; Build ends a turn only when it stops or is done,
so that wake-up is exactly the signal the conversation waits for. It is a
nudge, not a report: the conversation runs `state` and acts on what the
files say. Without such a tool the team lead tells the client which
command to start where. Clarification stays started by the client: it is
a conversation, every turn of it would wake the parent, and the client
has to switch to it anyway. First the skills started no sessions at all;
the client then wanted Build started and the conversation woken
automatically.

## Structure

```
.claude-plugin/          manifest; marketplace of its own name (next to wcc's)
skills/plan/             SKILL.md + references/ per mode, changes, upgrade,
                         migrations, wcc, project types, prototype
skills/build/            SKILL.md + references/ e2e, backlog, feedback, scaffold
skills/clarify/          SKILL.md
agents/                  planner, researcher, feasibility-checker, test-writer,
                         implementer, code-reviewer, doc-writer, verifier,
                         spec-reviewer, idea-gap-checker
templates/               every file a project gets, the project CLAUDE.md included
scripts/project.py       command line the skills call; scripts/projectlib/ its code
tests/                   unit tests of the script
docs/design.md           the design as discussed
```

## Files in a project

| Where | What | Written by |
|-------|------|------------|
| `CLAUDE.md` | Project rules from `templates/project-CLAUDE.md`, `project version:` | conversation; Build fills the commands |
| `.project/IDEA.md` | What and why | conversation |
| `.project/REQUIREMENTS.md`, `SPEC.md`, `ARCHITECTURE.md`, `UI-SPEC.md` | What is built and how | conversation; Build marks coverage and records team decisions in ARCHITECTURE.md |
| `.project/ROADMAP.md` | Milestones and phases | conversation; Build shrinks the phases it built to one line |
| `.project/DECISIONS.md` | Every valid decision, `By: client` or `team` | both; `merge=union` |
| `.project/BACKLOG.md` | Parking lot | both; `merge=union` |
| `.project/EXPERIMENTS.md` | Facts checked by experiment, with evidence | both |
| `.project/work/STATE.md` | Mode, approval, pending decision, questions, threads | conversation |
| `.project/work/BUILD.md` | Build's status and questions for the client | Build |
| `.project/work/heartbeat` | Time of Build's last tool call or its agents' | a hook |
| `.project/work/phases/<id>/` | PLAN, TESTS, RESEARCH, CHECKS, reports | Build and its agents; the conversation writes `Result:` in CHECKS |
| `.project/work/clarify/<topic>/` | brief, result | conversation, clarification |
| `.project/work/experiments/`, `prototype/`, `sessions/` | Scratch, prototype, hook markers | agents, hooks |

`.project/work/` is not in git and lives only in the main checkout; Build
and agents get its absolute path. Planning documents are English, so
others can work on a project; the conversation follows the client.

## Branches and sessions

- `main` holds only delivered milestones.
- The main checkout stays on `project/plan`; the conversation commits
  there every turn that changed a document.
- Build works in `.claude/worktrees/build` on `project/milestone-<n>`,
  entered with `EnterWorktree`. Git does not let two worktrees hold one
  branch, and Build switches to phase branches, so it cannot share the
  conversation's checkout.
- Build merges `project/plan` at the start and at every phase boundary:
  that is where a change to the milestone takes effect, never inside a
  running phase. The conversation merges the milestone branch into
  `project/plan` when the state script says it holds more, so the main
  checkout runs what is built for Check.
- Ownership is split by file or section (table above), so merges rarely
  conflict; where both sides append (DECISIONS, BACKLOG) git's union
  driver keeps both. Build resolves what is left, keeping its parts.
- Rejected: Build reading the planning documents from the main checkout
  by absolute path. It saves the merge but leaves the milestone branch
  without the documents it was built against.

## The state

STATUS.md of wcc had one `STATUS:` value; with free modes and two sessions
one value cannot say where to go on. So only what cannot be derived is
stored, split by writer (STATE.md, BUILD.md), and `project.py state`
derives the rest: arrived clarification results (a `result.md`), open
manual checks (`Result: open` in a CHECKS.md), a due upgrade (`project
version:`), whether Build is alive (a heartbeat younger than 30 minutes),
phases of the approved milestone waiting for Build, a milestone branch not
merged into `project/plan`, the backlog per severity. BUILD.md counts only
while its milestone is the one `Approved:` names: after Delivery it is
ignored, and Build starts the next milestone with a fresh one, so the
conversation never writes Build's file. It prints `Next:` lines in a
fixed order, which every turn of the conversation acts on first.

Open manual checks were first a list in BUILD.md; then the conversation
would have written Build's file to record a result. They are derived from
CHECKS.md instead, which Build writes and the conversation completes.

## Who decides

The client is asked not by technical category (schema, format, API,
authentication, as wcc did) but by whether the consequence lands on them:
behaviour they or their users notice, cost or operation, data of people
or the law, lock-in that makes a later wish expensive. Worked out on a 3D
falling-block game: the save format is the team's (versioned, so a later
change loses no saved games); "saved games stay on one device", an online
high-score list, player names on it and how much protection against
cheating is worth are the client's.

The stack follows the same line. Language and platform, the storage
product, hosting and every part with running costs or a vendor tie are
the client's: they maintain, pay for or leave it. They are asked in
Design before SPEC and ARCHITECTURE build on them; libraries, test and
build tools stay the team's. First the team chose the whole stack and the
client saw it only in the milestone plan, when objecting meant redoing the
design. A file of stack preferences across projects was considered and
not taken: the constraint question in Problem and the stack question
cover it.

Inside Build: a reversible variant is built and the question waits for
the next meeting (`Blocking: no`); without one, running plans finish
cleanly, nothing new starts, and Build stops with the question as the
last thing in its session. Half a night lost while the client is away is
accepted; there is no notification. Reversible means a later switch costs
only the team's work.

wcc's "Discuss" step at the start of each phase is gone: what the client
would notice is settled in Design, what only the code notices the phase
decides and records. The planner therefore no longer drafts assumptions
to confirm; it decides and returns only the client's questions.

## Questions and clarification

Users of wcc often switched to a clarification session, to keep the main
conversation clean, and because a question did not say what it aimed at
or what an option meant. So every question stands alone (what is decided
and where, why now, what each option means for the client) and offers "I
want to clarify this in depth": the conversation writes a brief, the
client starts `/project:clarify <topic>` in another session, several may
run at once, the decision is made there. The result file is the signal,
never a message: a session the client talks to does not report back
reliably. Only the conversation works results into the documents. The
colleague's breakouts (one at a time, the parent waits) were considered
and not taken over.

## Handover

A long conversation loses attention with size, costs more every turn, and
Claude Code's compaction decides alone what survives. A hook measures the
context from the transcript (input plus cache tokens of the last
assistant entry; undocumented, checked on Windows in Claude Desktop) and
warns at about 250k tokens, asks for a handover at about 300k
(`PROJECT_CONTEXT_WARN`, `PROJECT_CONTEXT_HANDOVER` override them;
measure and adjust). A handover is nothing special: every turn persists
what it settled, STATE.md holds the rest, and the new session reads the
state as after any break. The step into Build is always one.

## Projects made with wcc

Decided first that wcc projects stay on wcc; the client then wanted them
moved, so one plugin serves every project. `.project/STATUS.md` marks a
wcc project: `state` then names only the move, since every other `Next:`
line would read files in wcc's form. `project.py migrate-wcc` does what
needs no judgment, `skills/plan/references/wcc.md` the rest.

- Only at a phase boundary: a planned but unfinished phase, an unmerged
  `wcc/*` branch or a leftover worktree blocks the move, and the client
  finishes it with wcc, which stays installed beside this plugin. A
  half-built wcc phase has wcc's PLAN.md, CONTEXT.md and branch layout,
  which Build would have to guess its way through.
- The state is mapped, not asked: IDEA, IDEA_DONE and SPEC_REVIEW become
  Problem, Design and Elaboration; a milestone in work becomes `Approved:
  milestone <n>` with BUILD.md set so `state` sends the client on (`none`
  with open phases, `done` when built, `stopped` for BLOCKED); a released
  milestone leaves nothing approved. Open decisions become questions in
  STATE.md, in the same form.
- Branches are renamed (`wcc/*` to `project/*`, wcc's lower-case
  `phase-f1` to `phase-F1`), tags added (`milestone-<n>` beside
  `wcc-milestone-<n>`, which stays, since a tag may have been pushed).
  `project/plan` starts from the milestone branch while it is not in
  `main`, because wcc committed the documents there.
- Clarification results in `decisions/` all become `result.md` folders in
  the work folder, also those wcc worked in: this plugin keeps no result
  files, and the conversation checks each against DECISIONS.md once.
- DECISIONS.md entries get `By:` and `Where:` from wcc's `Type:` and
  `Phase:`: approvals, changes and entries naming a `Q<n>` are the
  client's, the rest the team's. Content is not rewritten.
- `Accepted when:` lines wcc never had are drafted by the conversation
  and confirmed by the client; the script cannot write acceptance.
- OPTIONS.md goes; values that differ from the fixed ones are told to the
  client.

## Scripts and hooks

- Python, standard library only, 3.8 or newer, so no package and no
  particular shell or git distribution is needed. Go needs built programs
  per OS; Node and Python share the version problem, which a low minimum
  version and the standard library contain.
- The skills call `python` on Windows and `python3` elsewhere: on Windows
  `python3` is often the Microsoft Store stub.
- Mechanical work goes into the script: it costs no reasoning, returns
  little and holds where an instruction may be forgotten.
- Hooks: `prompt` and `post` register a session that runs one of the
  skills (marker in `.project/work/sessions/`); `guard` refuses the team
  lead's writes outside `.project/` and its rule files, the clarification
  session's outside its folder, and Build's questions; `post` also stamps
  Build's heartbeat (once a minute, also from its agents, so a long agent
  run does not look like a dead session; into a file of its own, so the
  hooks of parallel agents never rewrite BUILD.md while Build writes it)
  and measures the context of the
  conversation and clarification; `compact` tells the session to read its
  skill and the state again; `end` removes the marker.
- A hook command is one fixed string for every OS and the interpreter's
  name differs, so the hooks cannot live in the plugin's `hooks.json`.
  `project.py hooks write` puts them, with the full path of the Python
  that runs it and of the plugin, into the project's
  `.claude/settings.local.json`, which is not committed. The state script
  reports them `missing` or `outdated` (another Python, a plugin update),
  and the conversation writes them again. Claude Code reads hooks at
  session start, so new hooks hold from the next session.
- Hooks never fail a tool call: every handler swallows its errors.

## No options

wcc had five options. Three belonged to steps that are gone (the
assumptions of "Discuss", hiding technical choices, chaining phases).
The client always ran the other two at the same value, so they are fixed:

- Four agents at the same time. Measured in wcc: two agents finished a
  phase in two thirds of the time with fewer tokens; four has not been
  measured. Change it in `skills/build/SKILL.md` if it proves too much.
- Manual checks wait for Check at the end of the milestone; Build never
  stops for them. Stopping would leave an unattended Build standing until
  the client returns. What later phases build on and only a human can
  judge (a look every screen takes over) is settled before Build, in
  Design, with a prototype or a screen draft; a check that does not fit
  becomes an F phase like any change.

## Agents

Mostly as in wcc. Changes:

- The reviewer and the verifier write their full result to a report file
  in the phase folder and return a bounded verdict (counts and at most
  five lines); Build reads the report only on failure. The colleague
  measured this as the main lever on an orchestrator's context, not more
  delegation. For this they have `Write`, limited by their instructions
  to their report file.
- The planner's step 1 lists only research and tools; its step 2 decides
  what is the team's and returns the client's questions.
- Agents never ask the client; questions go through Build to BUILD.md.

## Design principles kept from wcc

Keep these when editing; the reasons are in wcc's CLAUDE.md.

- Requirements are atomic, with a test level and an acceptance line; test
  what they promise, once, at the cheapest level, planned in a test map
  before a separate agent writes the tests without seeing the code.
- Research comes before choosing and planning; versions come from the
  release page, never from memory; facts of an outside system come from a
  reference or research, never from the planner.
- Plans are small (one component, one to three tasks, ~400 lines), waves
  computed when planning.
- Only what a change can break runs during development; all end-to-end
  tests run at the end of the milestone. Every waiting step has its own
  deadline.
- Repairing and adding is allowed, changing and replacing is decided by
  the team lead, never by an implementer alone; three repair attempts,
  then block late; a failure from outside the plan goes to a fresh
  implementer.
- No debug access in the product, no way around a protection.
- Missing credentials and rights are reasons to stop, not bugs; agents
  never create credentials; tools are checked while the client is there.
- The backlog is a parking lot; at most two items per review.
- What is finished is deleted, not filed: phase folders go at Delivery,
  DECISIONS.md holds only what is valid.
- Git rules for parallel agents: stage by name, no stash, no reset, one
  branch per plan, worktrees removed without force.
- No falling back to a similar package name.

## Testing changes

```
python -m unittest discover -s tests
```

Then try the skills with `claude --plugin-dir .` in an empty test project,
or in Claude Desktop with the plugin installed from this folder; reload
the plugins after editing a skill or agent. Check the manifest and the
frontmatter of skills and agents by hand.

## Conventions when editing

- Everything in this repository is English. The plugin sets no
  conversation language; every skill says to use the configured one.
- The `description` of a skill decides when it triggers; keep the English
  trigger phrases.
- State a rule once, with its reason here, in the place that uses it. Do
  not add incidents to skills or agents.
- Keep every `SKILL.md` short; what applies only in one mode goes into
  `references/`.
- Terms in the templates are keys the skills, agents and the script search
  for (`Mode:`, `Approved:`, `Waiting for client:`, `Build:`,
  `Stopped for:`, `Result:`, `Accepted when:`, `Blocking:`,
  `In clarification:`, `Q<n>`, `F<n>`, `B<n>`, `Requirements:`,
  `Success criteria:`, `project version:`,
  section names). Whoever renames one changes it everywhere, the script
  and its tests included.
- Raise `version` in `plugin.json` with every change of behaviour, and add
  an entry to `skills/plan/references/migrations.md` when existing
  projects need a change of their files.

## Open points

1. Nothing has run in a project yet.
2. To try: that hooks in `settings.local.json` fire (the folder must be
   trusted); that the command with the full Python path starts on every
   OS; that subagent tool calls carry the parent's `session_id` (the
   heartbeat relies on it); that the transcript measure holds with
   parallel clarification sessions; that `EnterWorktree` with a path
   enters Build's worktree; that a Build session started by the
   conversation without a worktree of the app's own registers through the
   `prompt` hook and wakes the conversation when it stops.
3. The thresholds of the context budget are the colleague's values.
