# Problem: the requirements talk

IDEA.md is the client's document: the what and the why, never the how.
It is the only source for goals and non-goals; every later document
refers to it. Write it from `templates/IDEA.md` as the talk goes, about
one page, translated into English.

## What to work out

Each of these ends up answered or marked as an assumption:

- Problem: what is missing or annoying today
- Goals
- Scope of the first version
- Target vision: where the project is supposed to grow. Ask once,
  explicitly; the architecture is designed for it.
- Non-goals
- Constraints, with one question about stack or tool requirements. A wish
  to discuss the stack is discussed now.
- Success criterion: how the client notices that the first version is
  done. It must be checkable.
- Documentation, once for end users and once for developers: who has to
  use or work on the result without asking, and in which form (README,
  guide, reference, help inside the program, or none). Recommend by the
  project type.
- Repository and publication: only on this machine, a private repository
  on a host, or a public project with its licence; and whether versions
  are published (release artifacts, a package registry, a deployment, or
  not at all). A host brings a CI from the first phase on.
- Project type, with the questions of its section in
  `project-types.md`.
- Project name, when the idea is clear: two or three short names with the
  slug each would get as folder and package name, one recommended, and
  "keep a working title" (the heading of IDEA.md then ends in
  `(working title)`).

Options the client did not pick are neither goals nor non-goals: they go
under "Possible later", and the architecture must not rule them out.

## How to talk

- Work it out together: offer ideas, examine points, suggest simpler or
  more creative ways, say when something gets expensive. Ask an extra
  question only where a different answer changes the scope or the
  architecture.
- When the client cannot answer because they have never seen the thing,
  offer a prototype (`prototype.md`).
- A question about how it works inside is no question for the client:
  answer it in Design.

## When the idea holds

When every point above has an answer or a marked assumption, run the
`idea-gap-checker` once on IDEA.md. Take the guesses it calls relevant
back to the client as questions; the rest is left for Design.

If the client chose a name and the folder is not its slug, recommend
renaming the folder before Elaboration: later the repository, package
names and the remote make it expensive. This session cannot rename the
folder it runs in; give the steps (close the session, rename the folder,
start `/project:plan` in a new session there).

Then go on to Design.
