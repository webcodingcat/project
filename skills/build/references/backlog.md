# Backlog

BACKLOG.md is a parking lot: work worth a plan that no phase asked for.
Nothing in it is built by itself; the client takes items in through the
conversation, which makes them a backlog phase.

## Taking items in

Reviewers, the verifier and agents report candidates. Write one to
BACKLOG.md only if it states what goes wrong for whom and has one of
these severities:

- `security`: a security problem
- `data`: data can be lost or corrupted
- `bug`: a likely bug in normal operation, outside the requirements of the
  plan
- `later`: something a named later phase will need

Drop the rest without writing it down: cases that need conditions the
software never creates, internal cleanups, matters of taste, and missing
tests for behaviour the requirements do not promise (a requirement
without its test is a blocker, not backlog). Most reviews add no item. A
finding that needs a change to the requirements or the architecture is a
decision, not backlog.

Format, appended at the end:

```
- [ ] <severity>: <component>: <what goes wrong for whom> (source: <phase> <plan> review)
```

## Backlog phases

A phase `B<n> Backlog: <title>` lists its items under its entry in
ROADMAP.md. Plan it like any phase:

1. Group the items by component into plans of a few items each, within
   the size limits of a plan. Documentation gaps go into the documentation
   plan. Items about the tests follow "Findings about the tests" in
   `feedback.md`.
2. An item gets a row in `TESTS.md` only if it changes behaviour a
   requirement promises or fixes a bug a test can show. Hardening, cleanup
   or documentation needs no new test; the existing tests stay green.
3. Its own reviews add only `security`, `data` and `bug` items.
4. Before the phase boundary, delete the worked items from BACKLOG.md.
