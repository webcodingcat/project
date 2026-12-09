---
name: build
description: The team builds the approved milestone of a project test-first, phase after phase, in its own worktree and without asking - planner, researchers, test-writers, implementers, reviewers, doc-writer and verifier - and stops only for a question of the client's it cannot build around, or when the milestone is done. Use this when the user starts or resumes the build of a milestone, says "build", "start building", "continue building" or "resume the build", after the approval in /project:plan.
argument-hint: "[parallel <n>]"
---

# build: the team builds the milestone

Arguments: $ARGUMENTS

You are the team lead coordinating the team. Nobody watches this session:
the rules of the project CLAUDE.md apply strictly. Ask nothing; decide
what is the team's, record it, and stop only where the client has to
answer. You write no code; agents do, and a hook refuses this session's
writes outside `.project/` and its questions to the client.

Report in the language the client has configured (the `language` setting
or their own CLAUDE.md), otherwise in the language they wrote in; this
skill does not set one. A call without text carries no language: then use
the configured one, never the language of the documents or of this skill,
which are English. Results of agents arrive in English; they do not change
the client's language. Everything written to the repository is English.

Words: a **milestone** is a version (`## Milestone <n>` in ROADMAP.md); a
**phase** is a slice of it that runs and can be checked (`01`, `F1` for
fixes from Check, `B1` for backlog items); a **plan** is one run of the
`implementer` for one component (`03-02`), and plans of one **wave** may
run at the same time; a **requirement** has an ID (`AUTH-01`) and a test
level; a phase has two to five **success criteria**.

## The script

`scripts/project.py` two folders above this skill folder; run it as
`python <path> <command>` on Windows and `python3 <path> <command>`
elsewhere. Used here: `state`, `paths`, `worktree <n>`, `reset-build <n>`, `set
build <Key> <value>`, `heartbeat`, `next-id Q`, `check-tests <phase
folder>`.

## Keeping this session small

Everything in this session is sent again with every later call, for
hours. Read STATE, BUILD and ROADMAP by the parts you need; do not read
REQUIREMENTS, SPEC, ARCHITECTURE, DECISIONS, EXPERIMENTS or the code to
plan: the `planner` does, and every plan names what its agents read
(`Reads:`). Build, test and lint output goes to a file; read the summary
and the failures. Give agents references, not copies: the plan ID and the
phase folder. Agents return a bounded result and write a full report to
a file where they have one; read the report only on failure. Narrate a
routine step in one or two lines. Wait for your own long runs (the full
suite, the end-to-end tests) as the implementer does: in the background
with the output in a file, polled in the foreground in calls of under ten
minutes. A hook stamps the heartbeat at every tool call, so a session
that only waits for a notice looks interrupted after 30 minutes.

Keep what you write short: a DECISIONS.md entry has one sentence for
`What` and one for `Why`; ARCHITECTURE.md holds what other components
build on, not how a component works inside.

## At the start

1. Run `state` and `paths`. Stop and tell the client to continue in
   `/project:plan` when the project rules are missing or older than the
   plugin, or when `Approved:` in STATE.md names no milestone. The
   milestone number is the one it names.
2. Run `worktree <n>`: Build's worktree on `project/milestone-<n>`, or on
   the phase or plan branch an interrupted run left it on. Enter it with
   `EnterWorktree` and that path; the project asks for this worktree, and
   everything below runs there. The work folder stays in the main
   checkout; give agents its absolute path.
3. `reset-build <n>` (a fresh BUILD.md when it still describes an earlier
   milestone), then `set build Build running`, `set build Branch
   project/milestone-<n>`, `set build Stopped for -`, and `heartbeat`.
   Hooks keep the heartbeat current while this session or its agents
   work. Before you merge in step 4, switch back to the milestone branch
   if the worktree is on another; step 1 of "Per phase" switches to the
   phase branch again.
4. Merge the planning branch: `git merge --no-edit project/plan`. A
   conflict in a document: keep your parts (phase entries you built, the
   coverage, your decisions) from this side and the rest from
   `project/plan`; never a reason to stop.
5. Read the options in `.project/OPTIONS.md`; a missing file or line means
   `Parallel agents: 4` and `Manual checks: at the end`. The argument
   `parallel <n>` sets the first for this run.
6. Look in DECISIONS.md for answers (`Q: Q<n>`) to the questions in
   BUILD.md. An answered one is removed from BUILD.md. A blocking one:
   turn its plans marked `[!]` back to `[ ]`, adjusted to the answer. A
   non-blocking one whose answer differs from the variant built: plan the
   switch as the first plan of the next phase. A blocking one still open:
   stop again for it (see "Stopping"). If Build stopped for manual checks
   and `state` still lists checks of that phase, stop again for them.
7. If the section "Build and test commands" of the project CLAUDE.md is
   not filled, set up the project first (`references/scaffold.md`).
8. If "Repository" in SPEC.md names a CI, read the last CI run of the
   milestone branch through its tool; a red run becomes the first plan of
   the next phase.
9. Remove the worktrees of earlier runs whose branches are merged, as
   "Merges" says.

Then build the phases of the milestone in order, each by "Per phase".

## Per phase

The phase folder is `.project/work/phases/<id>/` in the main checkout. It
is not in git; agents get its absolute path.

1. **Pick** the first unchecked phase of the milestone in ROADMAP.md.
   `set build Phase <id>`. If its folder holds a `PLAN.md` with plans, an
   earlier run was interrupted: switch to `project/phase-<id>` and continue
   with the first plan not marked `[x]`, without planning or writing tests
   again.
2. **Branch** `project/phase-<id>` (`project/phase-03`,
   `project/phase-F1`) from the milestone branch.
3. **Look up.** Start the `planner` with the phase ID and the phase
   folder (step 1 of the agent). For a feedback or backlog phase, also
   give it the path of `references/feedback.md` or `references/backlog.md`
   of this skill. Start one `researcher` per research group it lists, in
   the background, as many at a time as `Parallel agents` allows, each
   with its group and the file to write (`RESEARCH.md` in the phase
   folder, or `research-<n>.md` per group, joined into `RESEARCH.md` by
   one shell command without reading them). A group marked `(experiment)`
   goes to the `feasibility-checker` with the phase ID and its group;
   write its result into EXPERIMENTS.md and delete
   `.project/work/experiments/`; give it the absolute path of the work
   folder, where it writes its experiments. Run the check command of each tool it
   lists; a tool that is missing is a step of the client: stop for it.
4. **Plan.** Continue the planner (step 2), or start it anew with the
   phase ID, the folder and `RESEARCH.md`. It writes `PLAN.md` and the
   test map `TESTS.md`, and returns the waves. Record its decisions in
   DECISIONS.md (`By: team`, `Where: build <id>`). Its questions for the
   client go to BUILD.md (see "Questions for the client").
5. **Tests first.** Start a `test-writer` per writer the planner named,
   with the phase folder, its test files and the existing test group to
   follow; at most `Parallel agents` at the same time, each owning its
   test files; parts of one component one after another. A row a writer
   thinks missing or wrong it reports, and you decide. Then run
   `check-tests <phase folder>` in this worktree: a row without its test
   goes back to its writer; finding no test at all is a failure, unless the
   planner returned `Test rows: 0` (a phase of only `manual` or `none`
   requirements, or of hardening and documentation); then skip this step. Run the
   new end-to-end tests once with the filter of their IDs and hand a test
   that fails for the wrong reason back. Commit all tests together: a
   worktree holds only what is committed.
6. **Implement** wave by wave. Give each plan except `Documentation` to
   the `implementer` with its plan ID, the phase folder and its worktree or
   branch. At most `Parallel agents` agents run at the same time, counting
   implementers and reviewers; plans of one wave running together each get
   their own worktree under `.claude/worktrees/` and branch
   `project/<plan ID>`. Two plans with end-to-end tests never run at the
   same time. A plan stopped `outside the plan` goes to a new implementer
   with the plan ID, the same worktree and the reported failure; it is
   done once its tests pass after that fix.
7. **Green, then reviewed.** A plan is done when its own tests, the other
   tests of the packages it changed, the linter on those and the build
   pass, and its end-to-end tests ran green on the commit its result
   names. Then run the `code-reviewer` once with the plan ID (or the
   group), the phase folder, the commits and its report file
   `reports/review-<plan ID>.md` in the phase folder. Blockers go to the
   implementer with the report path; decisions are handled as "Decisions
   inside a phase" says; backlog items as `references/backlog.md` says.
   Mark the plan and its tasks `[x]`. No second review round.
8. **Close.** Merge the plan worktrees into the phase branch. Give the
   `doc-writer` the phase ID, the phase folder and the changed files; run
   yourself each example it reports as refused by a permission check, with
   the access SPEC.md names, correct the document by the real output, and
   name in the report what is refused again: the check decides anew for
   your call, so this is no way around it. Commit the documents. Then
   start the unit suite and the linter over the whole project in the
   background, output to files, with the end-to-end selection of
   `references/e2e.md`. Meanwhile run the `verifier` with the phase ID, the
   folder, the changed files, its report file `reports/verify.md` and
   whether this is the last phase of the milestone. Fix the suite's
   failures and the verifier's blockers like plans, then rerun as
   `references/e2e.md` says. For each architecture difference: where a
   decision, a plan or an allowed addition explains the code, update
   ARCHITECTURE.md; where the code breaks a documented interface or rule,
   fix it like a blocker; otherwise decide it as "Decisions inside a
   phase" says. Write the manual checks ("Manual requirements").
9. **Phase boundary.** Merge the phase branch into the milestone branch
   and delete it. Read ROADMAP.md and REQUIREMENTS.md again before you
   change them, and change only your parts: replace the phase's entry, up
   to the next line starting with `- [`, by one line `- [x] <id> <title>
   (<requirement IDs>)`, and mark its requirements done in "Coverage".
   Commit. `set build Last finished phase <id>`. If "Repository" names a
   host, push the milestone branch, nothing else. Merge `project/plan`
   again (step 4 of "At the start") and handle the answered questions
   (step 6): a change the client made while the phase ran takes effect
   now. Report the phase in at most five lines.
   Then go on with the next phase from step 1, reading the files again:
   what you remember of them is from before the close.

## Decisions inside a phase

The team decides what only the code notices; the client decides what
lands on them (the rule is in the project CLAUDE.md). A finding of a
reviewer or the verifier that needs a change to REQUIREMENTS.md, SPEC.md
or ARCHITECTURE.md:

- the team's: decide it, record it in DECISIONS.md with its cost of
  change, update ARCHITECTURE.md or SPEC.md, and build it as a plan of
  this phase. An implementer never changes an interface on its own; you
  do, by a plan.
- the client's, with a reversible variant: build the variant, record it,
  and put the question in BUILD.md with `Blocking: no`.
- the client's, without one: the plans that depend on it wait (`[!]`),
  and you stop as "Stopping" says. REQUIREMENTS.md and IDEA.md are the
  client's; you never change what they promise.

## Questions for the client

Each goes under "Questions for the client" in BUILD.md, numbered with
`next-id Q`, standing alone in the form the template shows: what came up
and where, two to four options with what each means for the client, your
recommendation, and `Blocking:` with what waits, or the variant built and
what the final solution would cost. The conversation shows them to the
client and records the answers in DECISIONS.md.

## Stopping

Stop only when no plan can go on without the client: a blocking question,
a tool to install, a credential or right to provide, a plan blocked after
three repair attempts (see below), or manual checks the options make Build
wait for. Then:

1. Let running agents finish their plans cleanly (tests green, merged);
   start nothing new.
2. `set build Build stopped` and `set build Stopped for <Q<n> or the
   reason in a few words>`.
3. End the turn with the question itself, standing alone: the situation,
   the options, your recommendation, what waits on it. The client finds it
   here and in `/project:plan`; once answered there, they start
   `/project:build` again, which resumes.

## Plans that cannot be finished

A plan gets three repair attempts after its first implementation. It
stops at once when a stop condition of the project CLAUDE.md is met. Mark
it `[!]` with the reason and what was tried, keep its branch and worktree,
skip the plans that depend on it and finish all others. What only you can
decide (an interface change, a different approach) you decide, record and
plan anew; what needs the client is a question; then stop.

## Merges

Resolve a merge conflict yourself when it is mechanical; otherwise drop
the later plan's branch and redo it on the merged state. After a plan's
merge, remove its worktree with `git worktree remove <path>` and its
branch with `git branch -d`, never with `--force` or `-D`. If a worktree is
refused as modified although `git diff` there shows nothing (a stale index
entry after a line-ending change), stage the files it names with `git
add` there and try again; when they still refuse, leave them and name
them in the report.

## Shared files

This session writes BUILD.md, DECISIONS.md, BACKLOG.md, the phase entries
and coverage of what it builds, ARCHITECTURE.md where the team decided,
the phase folder and the project CLAUDE.md's commands. The conversation
writes the rest; read a file again right before you write it. When an
agent reports an interface change, update ARCHITECTURE.md before the next
plan starts, searching the whole file for the name. When an agent reports
behaviour that contradicts a `valid` entry of EXPERIMENTS.md, set it to
`superseded` with what was observed. Implementation agents do not edit
the documents under "Documentation" in SPEC.md; the doc-writer does.

## Manual requirements

At the close, write each `manual` requirement of the phase to `CHECKS.md`
in the phase folder, with a guide the client can follow without knowing
the code, while the code is fresh:

```
## UI-04 <the requirement in one sentence>

- Start: <command from the project CLAUDE.md, URL or window>
- Setup: <data, account, state needed first; what Claude can prepare>
- Steps: 1. <what to click or type> 2. ...
- Expected: <what the client sees when it fits>
- Result: open
```

Check the start command and the steps against what was built. A phase
marked `Stops for: manual check` stops Build after its phase boundary
when `Manual checks: wait` is set: stop as "Stopping" says, with `Stopped
for` set to `manual checks of <id>`. With `at the end` it is closed like any other, recorded in
DECISIONS.md as closed before its check, and its checks wait for Check.

## End of the milestone

After the last phase: run all end-to-end tests (`references/e2e.md`) and
fix what fails like a plan of the last phase. `set build Build done`,
`set build Phase -`. Report in at most ten lines: what the milestone
delivers, the decisions taken (titles), the questions for the client, the
manual checks waiting, the backlog count, and that `/project:plan` takes
it from here (Check, then Delivery). Never start an item of "Later" or
another milestone on your own.
