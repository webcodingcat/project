# project

**You are the client. Claude is the team lead.**

A [Claude Code](https://claude.com/claude-code) plugin for building a
project from an idea. You talk your idea through with Claude until you
agree on what gets built and how you will know it works. Then a team of
agents builds it test-first, without asking you anything along the way.
You accept the result and release it.

## How it works

```
  you                              Claude, the team lead
  ───                              ─────────────────────
  /project:plan "I want …"   ──►   Problem: what for, for whom, what not
                                   Design: what it does, how you will know
                                   Elaboration: the milestone plan, your approval
  /project:build             ──►   the team builds the milestone, phase by
  (in a second session; Claude     phase, tests first, reviewed
  Desktop starts it for you)
  /project:plan              ──►   Check: walks you through what to try
                                   Delivery: merges and releases it
```

You decide what and why: goals, scope, priorities, acceptance, and every
choice you or your users would notice, that costs money or operation,
that touches people's data or the law, or that would make a later wish
expensive. Claude decides everything else, writes it down with the cost
of changing it later, and tells you the consequence in one line.

The conversation is not a fixed sequence. When a design discussion shows
that a feature is too complicated, Claude goes back to what it is really
for; when you notice something while checking, it goes back into the
plan and gets built like any other change.

## The three commands

| Command | When |
|---------|------|
| `/project:plan` | Always: to start, continue, change, check or release. It reads where the project stands and goes on from there. |
| `/project:build` | After you approved a milestone, in a new session in the same folder. In Claude Desktop the conversation starts this session for you and hears back when Build stops or is done. It builds the whole milestone and stops only for a question it cannot build around, or when it is done. |
| `/project:clarify <topic>` | When you want to work out one question in depth, in a session of its own. Claude writes a brief for it and tells you the command. |

You can keep talking in `/project:plan` while `/project:build` runs: plan
the next milestone, add a wish, report a finding. A change to the
milestone being built takes effect at the next phase.

## Words

| Word | Meaning |
|------|---------|
| **Milestone** | A version of your project. Delivered to `main` with a tag. |
| **Phase** | A slice of a milestone that runs and can be checked. |
| **Requirement** | One checkable capability, such as `AUTH-03 user can reset the password with a link from an email`, with how you will see that it works. |
| **Manual check** | Something no test can judge (a look, a feel); you check it with Claude's guidance. |

## Requirements

- Claude Code, the desktop app or the command line.
- git.
- Python 3.8 or newer (`python` on Windows, `python3` elsewhere), for the
  plugin's helper script and hooks. Nothing to install from it.

## Install

```
/plugin marketplace add webcodingcat/project
/plugin install project@webcodingcat-project
```

Then open an empty folder (or the folder of your idea) in Claude Code and
start with `/project:plan` and a sentence about your idea.

## What it writes into your project

- `CLAUDE.md`: the rules the team works by.
- `.project/`: the planning documents (idea, requirements, spec,
  architecture, roadmap, decisions, backlog), in English so others can
  work on the project, committed to git.
- `.project/work/`: working files of this machine (state, phase plans,
  clarifications), not in git.
- `.claude/settings.local.json`: the plugin's hooks for this machine, not
  in git.
- Branches: `main` gets delivered milestones only; the conversation works
  on `project/plan`, Build on `project/milestone-<n>` in its own worktree.

## Projects made with wcc

Open the project and run `/project:plan`. Claude sees that it was made
with wcc, says what changes, and moves it once you agree: your documents,
decisions and code stay, branches and working files get the plugin's
names, and you continue where you were. Finish a phase that is half built
with wcc first; Claude tells you which command.

## License

MIT
