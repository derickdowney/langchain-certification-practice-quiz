# Quiz modes

Every quiz runs in one of two modes. The user picks the mode before starting.

| | Exam Mode | Practice Mode |
|---|---|---|
| Questions | Every published question | Only questions that match the chosen topics and tags |
| Order | Grouped into the four exam sections, in order: Build, Test, Deploy, Monitor | Shuffled, or grouped by topic |
| Length | All questions | All matching questions, or a set number |
| Right/wrong feedback | At the end, in the results | After each answer |
| Results | Overall score, score per section and score per topic | Overall score and score per topic |

## Exam Mode
- Follows the layout of the real certification exam. Every published question appears, grouped into four sections in the exam's order: Build, Test, Deploy, Monitor.
- Questions are shuffled within each section.
- There are no filters. The point is to test everything.
- Like the real exam, it gives no right/wrong feedback along the way. At the end, the results show the score for each section, so the user can see which part of the exam needs work. They also show every question with its correct answer.

## Practice Mode
- **Filter by topic:** pick one or more topics at any level, from a whole course down to a single subtopic.
- **Filter by tag:** pick one or more tags to get the questions that have at least one of them. With both filters set, a question must match both: one of the chosen topics and one of the chosen tags. Only tags that a published question uses are offered.
- **Choose the order:**
  - *Shuffled*: all the matching questions are mixed together.
  - *By topic*: questions are grouped by topic, and topics appear in course order. Questions are shuffled within each topic.
- **Choose the length:** all matching questions, or a set number of them. A set number is picked at random from the matching questions, then put in the chosen order.
- **Answering:** in single choice and true/false questions, picking a choice submits it right away. Multiple select has a "Submit" button. An answer can't be changed. On the keyboard, the arrow keys only move between the choices, and Enter or Space picks one.
- After each answer, the user sees whether they were right and what the correct answer is.
- **Retry:** start a quiz made only of flagged questions, or only of questions answered wrong before. Wrong answers in either mode count, so an Exam Mode run can be followed by a Practice Mode retry of just the misses.
  - A question counts as **missed** if the most recent answer the user gave to it, in any attempt, was wrong. Answering it right takes it off the list.

## Both modes
- Answer choices are shuffled every time (except true/false), so users can't memorize where the right answer sits.
- A quiz in progress survives a page refresh or a closed tab. This matters most in Exam Mode, which runs to hundreds of questions.
- **Flag questions** to come back to later.
