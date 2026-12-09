# Elaboration: the offer and the approval

The offer says what the client gets, in which milestones, and what they
have to provide. Its approval is the one fixed stop before anything is
built.

## ROADMAP.md

Write it from `templates/ROADMAP.md`. A milestone is a version; a phase
is a slice of it that runs and can be checked.

- Plan the milestone in phases; the target vision stays under "Later".
- Every phase delivers something that runs, names its requirements, and
  has two to five success criteria the client can observe, not tasks.
- Phase 01 is a walking skeleton including the test harness against the
  real environment (real database, real browser, real hypervisor). Build
  creates the bare project scaffold before it.
- Every requirement of the milestone is in exactly one phase; fill
  "Coverage" in REQUIREMENTS.md.
- Mark a phase whose `manual` requirements later phases depend on with
  `Stops for: manual check`.
- Phase numbers continue from the highest, counting the `Done:` lines of
  finished milestones.

## Checks before the offer

1. Run `check-docs`. It checks what needs no judgment: sections,
   placeholders, test levels, acceptance lines, coverage, success
   criteria. Fix what it reports.
2. Run the `spec-reviewer` once (for a later milestone, with the new and
   changed requirement IDs and phases). Fix its blockers; fix its notes now
   if cheap, otherwise drop them.
3. Check every decision of DECISIONS.md taken in this round against what
   the client said and against IDEA.md.

A finding that shows the idea itself is unclear sends the loop back to
Problem, not to a question of its own.

## The offer

At most ten lines, in the client's terms:

- what the milestone delivers, phase by phase, one line each
- the stack, with one line of reasoning
- the documentation: which documents for whom, or none
- the tests in the client's terms ("38 requirements are checked in code
  in seconds, 12 against the real environment in about 15 minutes, 4 you
  check by hand"), and when Build waits for them; list the `manual`
  requirements below
- what the client has to provide before Build: accounts, keys, tools,
  elevated rights
- the decisions with `Cost of change: high` and the most consequential
  assumptions, at most five; more go into a list below

Then ask for the approval, with the two agreements of OPTIONS.md if they
are not settled yet (write `.project/OPTIONS.md` from
`templates/OPTIONS.md` only when one differs from the default):

- how many agents run at the same time (one to four, default four; each
  costs the client's usage limit)
- whether manual checks wait until the end of the milestone (default) or
  Build stops after a phase marked for them

Changes the client asks for are worked in by `changes.md`; then the offer
is shown again. The approval is recorded in DECISIONS.md with `Type:
approval` and `By: client`, and `set state Approved milestone <n>`.

## Setup, with the client present

A Build run must not stop halfway for something the client could have
provided now. After the approval:

1. **Machine.** Check every tool of "Stack" and "Machine prerequisites" by
   running it (version). If elevated rights are needed, check whether
   this session has them (`net session` on Windows, `id -u` elsewhere).
   Name what is missing with its install command and wait for the client;
   install nothing yourself and never try to obtain elevated rights.
2. **Name.** If the folder is not the slug of the project name, or IDEA.md
   still has a working title, ask now: later a rename drags the remote and
   package names with it. If SPEC.md names no package name, ask.
3. **Repository.** If "Repository" names a host, check the login of its
   tool with a read-only call. Show what will be created (name, host,
   private) and create the remote on the client's yes, private, through
   the tool (`gh repo create <owner>/<name> --private --source . --remote
   origin`), or add `origin` if the client created it. Making it public is
   the client's step. Add the licence text as `LICENSE`.
4. **Accounts and secrets.** For each environment variable: `.env.example`
   lists its name without a value; check that it is set and not empty,
   never print or copy its value. For a tool's login, check it with a
   read-only call through the tool. Tell the client exactly what is
   missing and where it goes; the client enters secrets themselves. Add
   `Read(./.env)` and `Read(./.env.local)` to `permissions.deny` in
   `.claude/settings.json`. For the access agents need against a running
   instance through a tool, add an allow rule for exactly that tool and
   context there, and give the client a ready entry for
   `autoMode.environment` in their own `~/.claude/settings.json` naming
   the context, the service and that it is a local development instance,
   and the command that starts and stops it; the client adds it, since a
   project cannot grant itself trust.
5. **References.** Every reference under "References" in SPEC.md is
   readable at its path; fetch the copy if the setup has to.
6. Commit the documents and these files on `project/plan`.

## Handing over to Build

The step into Build is always a handover. Set `Mode` to `Check` only once
Build is done; for now leave it at `Elaboration` with a thread line
"Build of milestone <n> started". Tell the client in two or three lines:
open a new session in this folder and start `/project:build` there; this
conversation stays open for anything else, and Build stops only for a
question it cannot build around or when the milestone is done.
