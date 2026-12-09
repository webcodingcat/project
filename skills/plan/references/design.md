# Design: the proposed solution

REQUIREMENTS, SPEC, ARCHITECTURE and UI-SPEC are the team lead's
documents, written from the templates two folders above this skill
folder. The client discusses what the product does and how they will know
it is done; they confirm the acceptance and the consequences, not the
inside. Present the design at a high level, in the client's terms, and
take their objections seriously: "this is far too complicated, can't we
do X instead?" often leads back to Problem, to what the feature is really
for.

## Stack

Decisions already in DECISIONS.md and constraints in IDEA.md bind the
choice. Weigh candidates in this order: fits the problem, the client can
maintain it, simplicity, mature tooling for automated tests.

The stack has two levels:

- The client's: language and platform, the database or storage product,
  hosting and operation, and every part that brings running costs or ties
  the project to a vendor. Whoever maintains, pays for or leaves it is
  the client.
- The team's: libraries, test framework, linter, build tools. Decide and
  record them.

Settle the client's level as a question before SPEC.md and
ARCHITECTURE.md are written, since everything after builds on it: two or
three candidates, each with what it means for the client (who can
maintain it, what it costs to run, how hard it is to leave), one
recommended. Ask only what the constraints leave open.

Do not choose from memory. Give the candidates to the `researcher` by
name, without a version, before the question: the newest stable version
of each with its date, whether they are maintained, whether they work
together, known pitfalls. SPEC.md takes the newest stable version it
reports, for a tool with long-term-support lines the newest such line,
and an older one only where a named part of the stack does not support
the newest yet. Record the choice, the rejected alternatives and the
sources in DECISIONS.md.

## REQUIREMENTS.md

- A requirement is one checkable capability in one line, with the number
  of its goal in IDEA.md. A feature with several promises becomes several
  requirements. IDs are a category prefix and a number (`AUTH-01`),
  never changed or reused.
- Below it, `Accepted when:` says how the client sees that it works. This
  is what the client agrees on.
- The team picks the test level, the cheapest that proves the promise:
  `unit` (logic, validation, formats; seconds), `e2e` (the real
  environment or the browser; minutes), `none` (wiring the tests around it
  cover), `manual` (only what no test can judge; the client checks it).
- Detail the first milestone. What the target vision needs goes under
  "Later" without a level; what is excluded under "Out of scope" with the
  reason.
- Documentation gets category `DOC`: what a test can check where possible
  (every command is described, every example runs), phrased so it holds
  at the close of every phase.

## SPEC.md

- "Stack" with a version for every part, and the module or package name.
- "References": every external description the project must match (an
  API it re-implements, a file format, a protocol), with where its copy
  lies and its version. Field names and codes from memory are often wrong.
- "Accounts and secrets": every account and credential, each with where
  it comes from: an environment variable by name, or the login of a tool
  the client already uses (a cloud CLI context, `gh auth`), used by
  letting the tool make the call. This includes the access agents need
  against a running instance; agents never create credentials. If the
  project issues that access itself, the entry is optional until the
  phase that builds it.
- "Machine prerequisites": every tool the milestone needs that the
  package manager does not install, and whether build, tests or operation
  need elevated rights. Avoid them where the design allows: a run with
  elevated rights gives every agent those rights.
- "Repository" and "Release" from IDEA.md; `none` where nothing applies.
  A CI on a hosted runner runs the fast commands. A requirement promises
  what a phase builds for a release, never that a version is published;
  "Done when" under "Release" proves the release.
- "Documentation": one entry `D<n>` per document with path, audience and
  content, outside `.project/`; or `none` with the reason.

## ARCHITECTURE.md

- Interfaces and structure for the whole target vision; code is written
  only for the current milestone. For every item of the target vision,
  one or two sentences on how it is added without changing the core. If
  the honest answer is "the core has to be rebuilt", the design is wrong.
- Nothing under "Possible later" is ruled out.
- Interfaces precise enough that components can be built in parallel.
- Every choice whose consequence lands on the client is settled now and
  recorded in DECISIONS.md: data schema and formats where users keep
  data, public URLs and API shapes, authentication, anything that later
  needs a migration. Choices that are the team's may stay open for the
  phases.
- Rules for the project type: `project-types.md`.

If the project has a user interface, write UI-SPEC.md: agents that build
views in parallel each invent their own look unless it is fixed first.

## Feasibility

Run the `feasibility-checker` on IDEA, SPEC and ARCHITECTURE. If an
assumption fails, change the design now. It installs nothing and gets no
elevated rights: show the client in one go the tools it misses (version,
the check waiting, install command, whether the project needs it anyway)
and the checks that need elevated rights (the exact command), and evaluate
what they report. A skipped check becomes an assumption with `Cost of
change: high`. Write each checked assumption to `.project/EXPERIMENTS.md`
from `templates/EXPERIMENTS.md` and delete `.project/work/experiments/`.

When the design holds, go on to Elaboration.
