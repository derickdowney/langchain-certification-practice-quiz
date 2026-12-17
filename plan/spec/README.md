# Spec: LangChain Certification Practice Quiz

> **What this folder is.** It explains what the project is for, what it does and what it is built with, in one file per area. It does not list build steps: those are the tasks in [plan/README.md](../README.md). The rules for organizing code are in [plan/CONVENTIONS.md](../CONVENTIONS.md).
>
> **Agents:** don't read this whole folder. When writing a task file, read the one or two files the map at the bottom points to. When doing a task, read a spec file only when your task file leaves a question open, and then only the files its *Implements* line names. **People:** start here and follow the map at the bottom.
>
> **When you change a spec file,** update the task files not yet done that implement it. `grep -l plan/spec/<file>.md plan/tasks/` lists them.

## Goal

Build a free, unofficial online practice quiz that prepares people for the LangChain Academy certification exam.

LangChain Academy offers a 20-question practice quiz. This project goes further. It has a bank of **hundreds of questions**, written to be **harder than the real exam**. It has two modes:
- **Exam Mode** presents every question, in the same four sections as the real exam: Build, Test, Deploy and Monitor.
- **Practice Mode** lets users choose which topics to work on.

Someone who passes this quiz consistently can be confident of passing the official 40-question certification.

The project is also a learning exercise for its owner. It gives hands-on experience with:
- running a website for outside users and monitoring it with **OpenTelemetry tracing in Honeycomb**
- being **on call** for that website with **PagerDuty**: getting paged when it breaks, responding to the incident and writing up what happened
- hosting a website on **AWS**, with its setup written as code in **Terraform**
- adding sign-in with **WorkOS**
- building a **LangChain deep agent** into a real product

### What success looks like
- Nobody mistakes the site for an official LangChain one: it says it is unofficial as soon as a visitor arrives, and on every page.
- Moving between questions is instant, with no loading and no network request for each question.
- Questions can be added, changed or removed without touching application code.
- The whole quiz works without signing in, in both modes. Signing in adds saved history.
- Any user action can be followed from start to finish in Honeycomb, from the click in the browser to the database query.
- When the live site breaks, the person on call is paged. The page links to a runbook and to the Honeycomb data needed to find the cause.

## Users

| User | What they do |
|---|---|
| Visitor | Takes quizzes in either mode without an account. Their history stays in their browser. |
| Signed-in learner | Takes quizzes too. Their history is saved to their account and is available on any device. |
| Content author | Writes and edits questions in content files (see [question-bank.md](question-bank.md)). |
| On-call responder | The project owner. Gets paged through PagerDuty when the live site has a problem, fixes it and writes up what happened (see [on-call.md](on-call.md)). |

## Map

| File | What it covers |
|---|---|
| [disclaimer.md](disclaimer.md) | The "unofficial" wording, where it appears, and asking LangChain for their blessing |
| [question-bank.md](question-bank.md) | Question types, difficulty, accuracy, topic paths and exam sections; drafts and finished questions in text files, and the import; the placeholder questions used for now |
| [quiz-modes.md](quiz-modes.md) | Exam Mode, Practice Mode, and what both modes share |
| [history.md](history.md) | Attempt history when signed in or not, and grading on the server |
| [sign-in.md](sign-in.md) | Optional sign-in with WorkOS, and the session cookie |
| [observability.md](observability.md) | Tracing to Honeycomb, custom attributes, boards and SLOs |
| [on-call.md](on-call.md) | PagerDuty, incident response, runbooks and game days |
| [study-coach.md](study-coach.md) | The future study coach agent |
| [bank-loading.md](bank-loading.md) | Loading the bank once, IndexedDB and background refresh |
| [architecture.md](architecture.md) | Database, code organization, hosting and technology stack |
| [ecs-fargate.md](ecs-fargate.md) | A possible future move to a bigger AWS setup. Not planned |
| [scope.md](scope.md) | What's not planned, and the open questions |
| [glossary.md](glossary.md) | Terms used across the project |
