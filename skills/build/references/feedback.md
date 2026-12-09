# Feedback phases

A phase `F<n> Fixes from check` fixes defects the client found in Check,
and minor findings they did not want to wait for. Its entry in ROADMAP.md
lists the findings: what the client did, what happened, what the
requirement expects, its ID.

1. One plan per finding, or per group with the same cause.
2. Every finding a test can show gets a row in `TESTS.md` with its
   requirement ID, and a test that fails now. A finding without a
   requirement is a defect of the requirement whose behaviour it breaks.
   A finding no test can show (a look, a feel) gets none. At the close,
   every finding on a `manual` requirement, and every finding no test can
   show, gets a new check in `CHECKS.md`, so the client confirms the fix;
   the old check that did not fit gets `Result: replaced by F<n>`.
3. A finding that turns out to need a change to the requirements is the
   client's: a question in BUILD.md, by the rule of the project CLAUDE.md.
4. Implement, review and close like any phase, with the documentation plan
   if a fix changes what users or developers see.

## Findings about the tests

A finding can concern the tests rather than the product: the end-to-end
run takes too long, a test is flaky, the harness lacks something. The
proof that such a change is right is that the existing tests stay green
with the same coverage, plus a measurement where the finding is about run
time or flakiness.

- New logic in the harness (a limiter, the synchronisation of a shared
  step, a fixture with state) gets tests like any code.
- No tests that read the test sources or fix how tests are structured.
- Plan the change with its measurement: the command, the value before,
  and where the result is noted ("Close" in the phase's `PLAN.md`). Where
  tests are restructured, `TESTS.md` lists for every requirement its test
  before and after, so the review sees that none was lost or weakened.
