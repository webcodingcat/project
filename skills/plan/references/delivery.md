# Delivery: release the accepted milestone

The milestone is accepted: no manual check is open, no finding waits,
Build is done. Tidying is the team's job; the client reads and approves
the version and the release notes, since a published tag cannot be taken
back.

## 1. Preconditions

- `state` says `delivery`. Otherwise name what is still open and go there.
- The working tree of the main checkout has no uncommitted changes to
  tracked files, and `project/plan` holds the milestone branch (merge it
  as "While the team builds" says).

## 2. Collect, changing nothing

1. **Phase folders** in `.project/work/phases/` of this milestone. They
   are not in git and are deleted for good; what holds stands in
   DECISIONS.md, ARCHITECTURE.md, EXPERIMENTS.md and the documentation.
2. **Roadmap**: the section of the milestone, whose phase lines are
   replaced by one line.
3. **Branches**: `project/phase-*` and plan branches merged into the
   milestone branch (`git branch --merged project/milestone-<n>`);
   unmerged ones are named and kept.
4. **Worktrees**: `git worktree list`; Build's worktree goes once the
   milestone is merged.
5. **Stray files**: untracked files `.gitignore` does not cover, each with
   path and size, looked into before you name them.
6. **Release**: the section "Release" in SPEC.md. With `none`, nothing is
   published. Otherwise check its tools and remote, and propose the
   version by its rule; a version tag that exists is never reused. Draft
   the release notes in English for people who use the project: what they
   can do now, from the milestone's requirements in their terms; how to
   install or update, from the user documentation; known limitations. No
   requirement IDs, phase numbers or commit lists.

## 3. The client approves once

Show the version, the release notes in full, each step that leaves this
machine (the push of `main`, the tag, what the tag starts), and the stray
files with a question each whether to delete it. Tidying itself needs no
approval; name it in one line. Ask once.

## 4. Tidy and merge

1. Delete the milestone's phase folders by their full paths.
2. In ROADMAP.md replace the milestone's phase lines by one line:
   `Done: phases <lowest>–<highest>, <F and B phases as ranges>; tag
   milestone-<n>` and the version, if one is published. New phases are
   numbered on from it.
3. Commit on `project/plan`: `Close milestone <n>`.
4. Merge `project/plan` into the milestone branch in Build's worktree
   (`git -C <worktree> merge --no-edit project/plan`), so it holds the
   closing commit; then remove the worktree with `git worktree remove
   <path>`, never with `--force`, and `git worktree prune`.
5. Merge into `main`: `git switch main`, `git merge --no-ff
   project/milestone-<n> -m "Milestone <n>"`, tag `milestone-<n>` there,
   `git switch project/plan` and `git merge --no-edit main`. On a
   conflict, abort the merge, name the files and stop.
6. Delete the merged branches with `git branch -d`, never `-D`; the
   milestone branch stays for later fixes.
7. Delete the stray files the client agreed to, and
   `.project/work/experiments/` if it exists.
8. `set state Approved no`. BUILD.md stays as it is: `state` ignores it
   once its milestone is no longer approved, and Build starts the next
   milestone with a fresh one.

## 5. Publish

Only with a release the client approved; otherwise leave the push to
them. Follow the section "Release" of SPEC.md, from `main`:

1. Push `main` to its remote. Push nothing else: no `milestone-*` tag,
   never `--all` or `--tags`.
2. If it names a check before the tag (CI green on the pushed commit), wait
   for it inside your turn with a time limit of about twice its usual run.
   If it fails, stop before the tag and report what failed.
3. Create the version tag as an annotated tag on that commit with the
   approved notes as its message, and push it alone, by name.
4. Wait for what the tag starts, then run the check under "Done when". A
   pushed tag is never moved or deleted; a repaired release takes the next
   version.

## 6. Report

At most five lines: what reached `main`, the version and where it was
published, what was kept and why. Then back to Problem: the next
milestone, the backlog (`changes.md`), or nothing if the project is done;
`set state Mode Problem`.
