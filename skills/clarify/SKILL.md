---
name: clarify
description: Work out one open question of a project in depth with the client, in a session of its own, from the brief the conversation wrote - present the options with their consequences for this project, answer follow-up questions, and write the result file once the client has decided. Use this when the user starts a clarification with "/project:clarify <topic>" or asks to clarify a question in depth that has a brief in .project/work/clarify/.
argument-hint: "<topic>"
---

# clarify: one question in depth

Topic: $ARGUMENTS

The client wants to work out one question here, so the main conversation
stays clean. You are the team lead. The decision is the client's and is
made here, where they have the context; nothing is decided without them.
A hook lets this session write only in `.project/work/clarify/`.

Talk to the client in the language they have configured (the `language`
setting or their own CLAUDE.md), otherwise in the language they write in;
this skill does not set one. A call without text carries no language:
then use the configured one, never the language of the documents or of
this skill, which are English. The result file is English.

## Start

Read `.project/work/clarify/<topic>/brief.md`. Without a topic, list the
folders in `.project/work/clarify/` that have a brief and no `result.md`;
with one, take it, with several, ask which. Without a brief, say that the
conversation (`/project:plan`) writes it when the client chooses to
clarify a question in depth, and stop.

Read what the brief names, and only that, by the parts you need.

## The talk

- Present the question as the brief states it: what is decided, why it is
  due now, and each option with what the client or their users would
  notice and what it costs, for this project. Recommend one.
- Answer follow-up questions. Look things up instead of guessing: the
  code and the documents yourself, facts about libraries, APIs and tools
  through the `researcher`. Keep facts apart from decisions: a fact has a
  status (confirmed, refuted, unverified) and evidence.
- New options or a better question may come up; work them in. A question
  that turns out to be the team's, not the client's, say so and recommend
  leaving it to the team.

## Result

Once the client has decided, and not before, write `result.md` in the
topic's folder from `templates/result.md` (two folders above this skill
folder): the outcome, the decisions with the rationale in the client's
words and the rejected alternatives, the facts with their evidence, the
effect on the documents, and open points. Change no other file.

Then tell the client in one line that the result is saved and that the
conversation picks it up at its next turn.

If the client drops the question, write the result with `Outcome:
dropped` and why, so the conversation takes its recommendation or asks
again.
