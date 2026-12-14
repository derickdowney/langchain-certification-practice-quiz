# Writing a task file

Write a task's file just before the task is done, so it matches the code as it is then. Read first:
- the task's line in [README.md](README.md)
- the map in [spec/README.md](spec/README.md), to find the spec files that cover the task (usually one or two). Read only those, not the whole folder.
- the *Completion notes* of the tasks it needs
- [CONVENTIONS.md](CONVENTIONS.md), if the task touches code
- the code it builds on

## Rules

- **Self-contained.** The agent doing the task reads only this file, what its *Read first* section lists, and CONVENTIONS.md. Copy in the decisions it needs from the spec, rather than just linking to them.
- **Implements by path.** Name spec files by their full path (`plan/spec/quiz-modes.md`), so that `grep -l plan/spec/<file>.md plan/tasks/` finds every task a spec change affects.
- **Needs and Read first.** *Needs* lists the tasks this one builds on directly. A task can't be ticked before its own needs are, so a task needed only through another listed task can be left out. *Read first* lists the completion notes of every task in *Needs*, plus those of any other task whose decisions this one uses (for example, 1H reads 1E's notes to learn the Honeycomb region). If the index line's needs differ from *Needs*, fix the index too.
- **Real names.** Check the code for the files, functions, tables and routes the task builds on, and use their actual names.
- **Current tools.** Flags, defaults and package versions change. Check every command and option you write against the version that will be installed (`<tool> --help`, `npm view <package>`, or the docs and types in `node_modules/` or `.venv/`), not against memory. Try anything that changes files in a scratch folder outside the repo, so that the task file is the only change you leave. When packages must agree on versions, say which versions to install and how to check them (e.g. `npm ls <package>`).
- **Nothing interactive.** The agent's shell can't answer prompts, and a server started in the foreground never returns. Give commands with the flags that skip prompts (e.g. `docker compose exec -T`), say to run servers in the background, and say to stop them afterwards.
- **Safe to deploy.** From task 4D on, a push to `main` deploys. If the task adds a setting the backend needs at startup, include the step from "Deploys" in CONVENTIONS.md.
- **One commit.** If the steps won't fit in one reviewable commit, split the task and add the new keys to the index.
- **Concrete checks.** Each item under *Done when* is a command to run or something to look at, with the result to expect. If only the owner can check it (a page in a browser, the Honeycomb UI, a CI run on GitHub), say so.
- **Clear edges.** *Out of scope* names the task that does each excluded piece of work.
- **Short.** Stay under about 150 lines.
- File name: `plan/tasks/<KEY>-<short-slug>.md`.

## Template

```markdown
# <KEY>: <Title>

**Needs:** <keys, or "nothing">
**Implements:** plan/spec/<file>.md
**Who:** agent | agent, with one step for the owner | the owner, guided by an agent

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
