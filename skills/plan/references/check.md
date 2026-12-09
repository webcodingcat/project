# Check: acceptance with the client

The client looks at what the team built. You prepare everything a human
need not judge, and record each answer at once, so a session that ends
early loses nothing. Build writes each check with its guide to
`.project/work/phases/<id>/CHECKS.md`; `state` lists those whose `Result:`
is still `open`. This
checkout runs what is built once the milestone branch is merged into
`project/plan` (see "While the team builds" in the skill).

## Guided checks

One check at a time:

1. Prepare what you can: start the program with the command of the
   project CLAUDE.md, create the data or state the guide names, open the
   page. Do what needs no decision and changes nothing outside the
   project; leave the rest to the client with the exact step.
2. Show the steps and what should happen, briefly: "This is what should
   happen. Does it?"
3. Take the answer in the client's words: "fits" (or nothing) fits;
   "skip" stays open; "not now, because …" stays open with the reason; a
   description of something different is a finding; "would be nice if …"
   is a wish.
4. Write the result into `CHECKS.md` at once: `Result: fits`, `Result:
   open (not now: <reason>)`, or `Result: does not fit, see F<n>` for a
   finding. A check that does not fit stays open in `state` until the F
   phase has written its new check.

A milestone that changed start-up, migration or seed code gets one extra
check first: start from scratch and see that it comes up with real data.

## Findings

The client also brings findings without a check ("I noticed …"). Split a
report into findings, one per problem: what they did, what happened, what
they expected, which requirement it concerns. A screenshot is described
in words, since the team cannot see it. Look at the code and the
requirements to locate the cause, and run the program or a test if that
settles it quickly. Fix nothing here.

Sort them with the client, one line each with class, reason and where it
goes:

- **defect**: the project does not do what REQUIREMENTS.md or UI-SPEC.md
  says, or is plainly broken. It goes to a feedback phase.
- **minor**: within the requirements, cosmetic or nice to have. It goes to
  BACKLOG.md as `- [ ] minor: <component>: <what is wrong> (source:
  check)`, or into the feedback phase if the client wants it soon.
- **wish**: what the requirements do not say or say differently. Back to
  Problem or Design: work it into the documents by `changes.md`, then it
  is built like any other change.

## Feedback phases

Defects go into one phase `- [ ] F<n> Fixes from check` (`next-id F`)
in ROADMAP.md, in the milestone's section: after its last phase, or, when
Build stopped for the checks of a phase, right after that phase, so later
phases build on the fix. Build picks it up as the next phase. Under the entry, one line per finding with
what the client did, what happened, what the requirement expects and its
ID; the planner of that phase reads them from there. Add to an F phase
that has not started rather than opening another.

Commit ROADMAP.md on `project/plan` and tell the client to start
`/project:build` again in a new session for the fixes; it merges
`project/plan` first and builds the F phase like any other, and writes a
new check for every `manual` requirement it fixed. The milestone is accepted when no check is
open and no finding waits; then go on to Delivery.
