# Migrations

One entry per plugin version whose change needs something in an existing
project. Every entry says how to detect that it is still needed, so it can
be checked on any project, whatever version it claims. Changes to rules
in the project CLAUDE.md need no entry: the upgrade compares it with the
template anyway.

Format:

```
## <version> <short title>

- Detect: <what in the project shows that the entry is still needed>
- Do: <what the upgrade changes>
```

Newest entries first.

No entries yet: 0.1.0 is the first version.
