# Project types

Problem asks the questions of the project's type; Design follows its
rules for the architecture and the tests. For developer documentation
the recommendation is the same everywhere: a README with setup, tests and
a short overview if only the client works on the code; a developer guide
(`docs/dev/`) as soon as others do.

## API / infrastructure tool

Questions in Problem:

- Is there an existing API or tool it must be compatible with? Which clients
  have to work unchanged?
- On which real environment must it run and be tested (hypervisor, cloud, OS)?
- Documentation, recommended: a reference of every endpoint or resource
  with examples, plus a guide for installation and operation.

Rules in Design:

- One shared core (API layer, state store, driver for the real environment)
  and one module per resource type, all with the same interface. A new
  resource type is a new module, never a change to the core.
- If compatibility with an existing API is a goal, the real client tools are
  part of the test harness.
- Requirements are almost entirely `unit`; `e2e` only where the real
  environment or the real client tools are the point, and behaviour all
  resource types share is one requirement, not one per type.
- Documentation: the reference is generated from the API description
  (for example OpenAPI) where the stack allows it, or checked against it by
  a test: every endpoint or resource type appears in the reference.

## Web app

Questions in Problem:

- Who uses it: only the client, a small group, the public?
- Is a login needed, and against what (own accounts, SSO)?
- Look and feel: is there a reference the client likes? Offer to show one or two
  screen drafts before Build starts.
- Documentation, recommended: none for users if only the client works with
  it; a short user guide per main workflow for a group or the public, plus
  an operation guide (installation, configuration, backup) if someone else
  runs it.

Rules in Design:

- Requirements about the client interface are verified with a
  browser-driven test tool (`e2e`), the logic behind them with `unit`.
- Write UI-SPEC.md. Look and feel cannot be tested, so it is fixed in
  writing instead. If the client wanted screen drafts in Problem, have one
  or two made in Design as a prototype (`prototype.md`), show them for
  approval and update UI-SPEC.md from the result.
- Keep business logic out of the UI layer so it can be tested without a browser.
- Documentation: the client guide uses the names of views and buttons from
  UI-SPEC.md, so a test can check that every view it mentions exists.
  Screenshots age with every phase; use them only where text cannot
  explain a view.

## Game

Questions in Problem:

- What is the core loop, in one sentence: what does the player do again and again?
- Are the rules fixed (clone of a known game) or still to be discovered?
- If the rules are not fixed: recommend a throwaway prototype
  (`prototype.md`) before Design and ask whether the client wants one.
- Documentation, recommended: controls and rules, inside the game or in the
  README; more only if the game is published.

Rules in Design:

- Game logic is separated from rendering and input. The logic runs without
  graphics and is deterministic for a given seed, so it can be tested like any
  other code.
- Write UI-SPEC.md for menus, HUD and visual style.
- All tuning values (speeds, costs, durations) live in configuration files, so
  the client can adjust them after a play session without a phase.
- Every milestone ends with a play session by the client in Check
  (`manual`); keep milestones small so play sessions come often. Expect
  IDEA.md to change afterwards more often than for other project types.
- Documentation: controls and rules are read from the same configuration
  as the game where possible (key bindings, tuning values), so they cannot
  drift apart.

## CLI / library

Questions in Problem:

- Who calls it: the client by hand, scripts, other programs?
- What does a typical call look like? Ask for one example.
- Documentation, recommended: `--help` for every command, a README with
  installation and typical calls, and for a library a reference of the
  public interface from doc comments.

Rules in Design:

- The public interface (commands, flags, function signatures) is specified
  with examples in ARCHITECTURE.md and tested through that interface.
- Documentation: the examples in the README and the reference run as tests
  (doctests, or a test that executes them), and a test checks that every
  command in `--help` is described.
