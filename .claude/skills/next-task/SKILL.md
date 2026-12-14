---
name: next-task
description: Do the next task from the project's build plan in plan/, or the task whose key is given (e.g. 3B).
argument-hint: "[task key, e.g. 3B]"
disable-model-invocation: true
---

Task key given by the owner: "$ARGUMENTS" (empty means: pick the next task).

1. Read `plan/README.md` and follow its "How to do a task" steps exactly. They cover picking the task, writing its file if it doesn't exist yet, doing it, checking it, writing completion notes, ticking it, handing the changes to the owner to stage, and committing what they staged. Never stage files yourself.
2. Do only one task. If you need something from the owner (an answer, a check only they can make, or a step in their own accounts), ask and wait for the reply, then carry on with the same task. Wait while the owner reviews and stages the changes. When the task is committed, or when you've written a missing task file and shown it to the owner, stop. Don't start another task.
