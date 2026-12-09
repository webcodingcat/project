# Prototype: build to learn, then throw away

Many questions cannot be answered about something nobody has seen yet. A
prototype exists to produce those answers; none of its code is carried
over.

1. Agree with the client in one round which open questions it has to
   answer, and record them as a thread in STATE.md.
2. Give it to a general-purpose agent with these rules: build in
   `.project/work/prototype/` and nowhere else; something the client can
   try after one to two hours of work; whatever stack gets there fastest,
   which says nothing about the project's stack; no planning documents, no
   tests, no reviews; install nothing system-wide; return how to start it
   and what to try, in a few lines.
3. Tell the client how to start it and what to try.
4. When they have tried it, ask what must stay exactly like this, what
   felt wrong and what was missing. Work the answers into IDEA.md and the
   design like any other answer, as decisions with the client's words.
5. Delete `.project/work/prototype/`. Never copy code from it into the
   project.
