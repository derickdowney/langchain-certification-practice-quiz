# Glossary

- **Question bank**: all published questions.
- **Placeholder question**: a stand-in question, not about LangChain, used to build and test the app until the real questions are written. Its ID starts with `placeholder-`.
- **Bank version**: a hash that identifies one exact state of the question bank.
- **Revision**: one version of one question. Editing a question creates a new revision.
- **Topic path**: where a question belongs: Course → Module → Topic → Subtopic.
- **Exam section**: one of the four parts of the real exam: Build, Test, Deploy or Monitor. Every question belongs to one.
- **Exam Mode**: a quiz of every published question, grouped into the four exam sections, with feedback only at the end.
- **Practice Mode**: a quiz of questions the user chooses by topic, in the order and length they choose, with feedback after each answer.
- **Attempt**: one run through a quiz: its mode, settings, questions, answers and score.
- **Missed question**: a question whose most recent answer, in any attempt, was wrong.
- **Slice**: one feature folder (see the vertical-slice rules in [plan/CONVENTIONS.md](../CONVENTIONS.md#architecture-vertical-slices)).
- **On call**: being the person who responds when the live site breaks.
- **Page**: an urgent alert that PagerDuty sends to the person on call.
- **Incident**: a production problem someone must respond to. PagerDuty tracks it from the first page until it is resolved.
- **Escalation policy**: PagerDuty's rule for who is paged, and who is paged next if nobody acknowledges in time.
- **Runbook**: instructions for responding to one specific alert.
- **Postmortem**: a blameless write-up after an incident: what happened, why, and what will prevent it next time.
- **Game day**: a planned exercise that breaks the site on purpose to practice incident response.
