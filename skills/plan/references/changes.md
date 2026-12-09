# Changes: going back, the next milestone, the backlog

## Working a change in

A change, an answer or a wish is worked into every document it touches,
the earlier one first:

1. **Idea** (goal, non-goal, target vision, constraint): IDEA.md first.
2. **Requirements, spec or architecture**: REQUIREMENTS.md, SPEC.md,
   ARCHITECTURE.md, UI-SPEC.md, ROADMAP.md. A new requirement gets a new
   ID, its acceptance, its level and a line in "Coverage"; a changed one
   keeps its ID. A change to documented behaviour names the affected
   documents in the phase that builds it.
3. A new library, API or tool goes to the `researcher` first (version by
   the rule in `design.md`). A change that adds a component or phases runs
   the `feasibility-checker` on what it adds and the `spec-reviewer` on the
   new and changed requirements and phases. An entry of EXPERIMENTS.md the
   change makes wrong is set to `superseded` with the reason.
4. Search every document for the terms, names and values the change
   affects and update each place: two documents, or two places in one,
   never contradict each other. ARCHITECTURE.md holds what other
   components build on, not how a component works inside.
5. Record it in DECISIONS.md (`Type: change`, `By: client` or `team`).
   Entries it revokes are deleted; the new one names them under
   `Replaces:`.
6. Say the cost honestly before applying it when code exists: an addition
   is a new phase or plan; a stack change rewrites code and gets its own
   phase; a target vision item the architecture cannot absorb needs a
   rebuild phase.

After the approval of a milestone, a change to what is built or being
built is shown to the client again in a short form: what changes, what it costs,
which phases. A change to the milestone being built reaches Build at its
next phase boundary; a phase already built is changed by a new phase.

## The next milestone

When a target vision item or a wish should be built and the last
milestone is delivered: move or write its requirements in REQUIREMENTS.md
under `## Milestone <n>`, add `## Milestone <n>: <title>` with its phases
to ROADMAP.md before "Later", remove the item from "Later", fill
"Coverage", and go through Elaboration again. It may be planned while the
current milestone is built; it is approved, and Build starts it, only
after the current one is delivered. A wish for the current milestone is a
phase of it.

## The backlog

BACKLOG.md is a parking lot; nothing in it is built unless the client
takes it in. `state` shows the count per severity; mention it once per
session when there is any, not every turn.

When the client asks for it: show the open items grouped by severity
(`security`, `data`, `bug`, `later`, `minor`), one line each, with your
recommendation per item: take in, keep or drop. Items taken in become one
phase `- [ ] B<n> Backlog: <short title>` (`next-id B`) in ROADMAP.md, in
the milestone being planned or the one being built (before its first
phase not started), with the items listed under the entry. Dropped items
are deleted; kept ones stay.
