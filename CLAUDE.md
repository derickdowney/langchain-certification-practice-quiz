# LangChain Certification Practice Quiz

- **Work is split into tasks** in [plan/](plan/). Read [plan/README.md](plan/README.md) before starting one. `/next-task` runs the next one.
- **Code architecture (vertical slices), conventions and commands:** [plan/CONVENTIONS.md](plan/CONVENTIONS.md).
- **What we're building and why:** [plan/spec/](plan/spec/README.md), one file per area. Read only the spec files your task names, never the whole folder.

## Rules
- `content/questions/langchain-academy.md` holds the owner's notes, next to finished questions. Read it, but only edit it in phase 8 tasks, and never commit it unless the owner has staged it.
- Until the owner finishes the course, the question bank holds about 10 placeholder questions. Don't write real questions except in phase 8 tasks.
- The owner stages every change so they can review it. Never run `git add`: list the changed files, wait until the owner has staged them, then commit what is staged (plan/README.md steps 9–10).
- Never commit secrets. Keys go in git-ignored `.env` files. The `.env.example` files list the variable names, with values left empty or set to local-only defaults, never a real key.
- Run the checks in plan/CONVENTIONS.md before calling a code change done.
