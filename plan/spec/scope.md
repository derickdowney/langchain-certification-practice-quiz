# Scope

## Not planned for now
- A time limit for Exam Mode
- A written explanation for each answer
- A web screen for editing questions (content files are used instead)
- Stopping users from looking up answers (see [bank-loading.md](bank-loading.md))
- Free-text search of the questions (Practice Mode filters by topic and tag instead)
- Native mobile apps (the site should work in a phone's browser)
- Leaderboards, ads, paid features or social features
- Optional donations towards the running costs (an idea for later: see [disclaimer.md](disclaimer.md#donations-future))
- Moving to ECS Fargate, a bigger AWS setup that costs about $50 a month (an idea for later: see [ecs-fargate.md](ecs-fargate.md))

## Open questions
- Whether the live site should be hidden, or marked as a preview, while it still serves placeholder questions (task 4A; see [question-bank.md](question-bank.md)). The disclaimer says that every question is based on LangChain Academy's content, which isn't true of the placeholders.
- Whether LangChain is happy with the site's name, address and questions, and with optional donations (task 5L; see [disclaimer.md](disclaimer.md)).
- Whether to show a passing score, i.e. a "ready for the exam" mark, overall or for each exam section.
- Whether picking a choice in Exam Mode submits it right away, as in Practice Mode. There is no feedback there, so nobody would notice a slip (task 5D; see [quiz-modes.md](quiz-modes.md)).
- Whether browser telemetry goes straight to Honeycomb or through an OpenTelemetry Collector.
- Which Honeycomb plan to use, which sets how many SLOs and triggers there can be (task 7H; see [observability.md](observability.md)).
- How end-to-end tests sign in without going through WorkOS's hosted sign-in page (task 6J).
- How to keep alerts reliable on a site with little traffic. Real traffic may be too sparse for SLOs to mean much, so a scheduled synthetic check that runs the main journeys may be needed (task 7E).
- How the study coach appears in the app (chat, a report after each attempt, or both), and how its usage is limited.
- The visual design and the styling library.
