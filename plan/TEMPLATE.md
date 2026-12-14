# Writing a task file

Write a task's file just before the task is done, so it matches the code as it is then. Read first:
- the task's line in [README.md](README.md)
- the spec files it implements, in [spec/](spec/README.md). Read only those, not the whole folder.
- the *Completion notes* of the tasks it needs
- the code it builds on

## Rules

- **Self-contained.** The agent doing the task reads only this file, the completion notes of the tasks it needs, and CONVENTIONS.md. Copy in the decisions it needs from the spec, rather than just linking to them.
- **Implements by path.** Name spec files by their full path (`plan/spec/quiz-modes.md`), so that `grep -l plan/spec/<file>.md plan/tasks/` finds every task a spec change affects.
- **Complete needs.** List in *Needs* every task whose code, setup or accounts this task uses directly, even when another needed task already depends on it. The check before starting a task looks only at its direct needs. If the line in the index is missing one, fix the index too.
- **Real names.** Check the code for the files, functions, tables and routes the task builds on, and use their actual names.
- **One commit.** If the steps won't fit in one reviewable commit, split the task and add the new keys to the index.
- **Concrete checks.** Each item under *Done when* is a command to run or something to look at, with the result to expect.
- **Clear edges.** *Out of scope* names the task that does each excluded piece of work.
- **Short.** Stay under about 150 lines.
- File name: `plan/tasks/<KEY>-<short-slug>.md`.

## Template

```markdown
# <KEY>: <Title>

**Needs:** <keys, or "nothing">
**Implements:** plan/spec/<file>.md
**Who:** agent | the owner, guided by an agent

## Goal
Why this task exists and what is true when it's finished. 2–4 sentences.

## Read first
- Completion notes of <keys>
- <existing code to copy patterns from>

## Steps
1. ...

## Out of scope
- <work> (<KEY>)

## Done when
- `make check` passes.
- <command> shows <result>.

## Completion notes
_Not started._
```
