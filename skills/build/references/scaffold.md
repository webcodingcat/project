# Setting up the project

Before the first phase, the project needs a scaffold whose build,
linter and tests run. The client provided tools, accounts and the remote
at the approval; this step builds what is code.

1. Write `.project/work/phases/00/PLAN.md` with one plan `00-01 Project
   setup`, `Reads:` "Stack", "Repository", "Machine prerequisites" and
   "Documentation" of SPEC.md and "Overview" of ARCHITECTURE.md, and these
   tasks:
   - the scaffold as SPEC.md and ARCHITECTURE.md describe it: package
     manifest with the module or package name, test framework, linter,
     build, and one trivial test that passes, with the versions of SPEC.md;
     no feature code. A `.gitignore` fitting the stack, keeping the lines
     already there.
   - a section "Prerequisites and setup" in the README, so someone
     without this plugin can set up their machine.
   - if "Repository" names a CI: its workflow with the fast commands and
     the tool versions of SPEC.md, on pushes to `main` and
     `project/milestone-*` and on pull requests.
2. Give it to the `implementer`, on the milestone branch. It returns the
   exact commands it ran.
3. Write them into "Build and test commands" of the project CLAUDE.md:
   build, linter, fast tests, each also for one package, module or
   directory (for example `go test ./internal/store/...`); and, if some
   tests need the real environment or a browser and take long, a command
   of their own for the end-to-end tests that logs each test as it starts
   and ends, with a time limit of about twice the expected run and how to
   append a filter by test name (for example `-run <regexp>`).
4. Run build, linter and tests once yourself to confirm the commands.
   Commit. With a remote, push the milestone branch and read the CI run
   of that commit; what fails on the hosted runner goes back to the
   implementer, without changing what a test checks.

A package that cannot be installed, or does not exist under the name in
SPEC.md, stops Build for the client. Never try a similar name: a near
miss may be malicious.
