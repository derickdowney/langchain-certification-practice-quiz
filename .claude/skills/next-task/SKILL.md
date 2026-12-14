---
name: next-task
description: Do the next task from the project's build plan in plan/, or the task whose key is given (e.g. 3B).
argument-hint: "[task key, e.g. 3B]"
disable-model-invocation: true
---

Task key given by the owner: "$ARGUMENTS" (empty means: pick the next task).

1. Read `plan/README.md` and follow its "How to do a task" steps exactly. They cover picking the task, writing its file if it doesn't exist yet, doing it, checking it, writing completion notes, ticking it and committing.
2. Do only one task. When it's finished, or when you stop to ask the owner something, end the session's work there. Don't start another task.
