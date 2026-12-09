# Upgrade: project files after a plugin update

The project CLAUDE.md is a copy of the template and does not change when
the plugin does; the documents may lack what a newer version looks for.
An upgrade changes the form of the files, never their decisions.

1. The installed version is `version` in `.claude-plugin/plugin.json`
   two folders above this skill folder; the project's is `project
   version:` in its CLAUDE.md. If the project's is newer, say the plugin
   is older than the project, recommend updating it, and stop.
2. If `state` says Build is running, wait: Build reads the rules. Tell the
   client to upgrade once Build stopped or is done.
3. Read `migrations.md`. Check every entry by its `Detect:` line, not only
   the newer ones: a project may have been upgraded in part.
4. Compare the project CLAUDE.md with `templates/project-CLAUDE.md`
   section by section: take the template's wording of its rules; keep
   "Build and test commands" and every line that names something of this
   project; a line you cannot place goes to the client as a question.
5. Show the list of changes once, in a few lines, and apply it on the
   client's yes. Set `project version:` to the installed version, run
   `hooks write`, and commit on `project/plan`.
