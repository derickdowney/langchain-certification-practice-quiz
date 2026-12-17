# 2E: Placeholder questions

**Needs:** 2D
**Implements:** plan/spec/question-bank.md ("Placeholder questions")
**Who:** agent

## Goal
The owner is still working through the LangChain Academy course, so the app is built and tested against 10 placeholder questions instead of real ones. They aren't about LangChain. What matters is that together they exercise every feature:
- all three question types and the edge cases of each
- all four exam sections
- code in prompts and in choices, and other Markdown
- topics at depths 3 and 4, across two courses
- questions with no tags, one tag and several tags

Real questions arrive in phase 8, and task 8L removes these.

## Read first
- Completion notes of 2A, 2B and 2D
- `content/README.md` (the file format and its rules), `content/topics.yaml` and `content/tags.yaml` (the placeholder outline and tags from 2B)

## Rules for every placeholder
- Its `id` starts with `placeholder-`.
- Its answer is obvious (simple arithmetic, colors, days of the week), so whoever is testing can answer right or wrong on purpose.
- It has `sources: [placeholder]`. The schema requires at least one source, and this one marks the question as not real.
- Its wording is short, except where the table asks for a long prompt.
- It has the tags listed under "Tags" below, and no others.

## The questions
Write one file per leaf topic, at the path the rules in `content/README.md` require, e.g. `content/questions/placeholder-course-a/module-1/topic-two/subtopic-alpha.yaml`. Topic Five gets no file, on purpose.

| # | Topic | id | Type | Section | What it exercises | Suggested question (answer) |
|---|---|---|---|---|---|---|
| 1 | A › Module 1 › Topic One | `placeholder-sky-color` | single_choice | build | The plain case: 4 choices | What color is a clear daytime sky? (Blue; Green, Red, Purple) |
| 2 | A › Module 1 › Topic One | `placeholder-even-numbers` | multiple_select | test | Several correct choices | Select all the even numbers. (2, 4; not 3, 7, 9) |
| 3 | A › Module 1 › Topic Two › Subtopic Alpha | `placeholder-python-print` | single_choice | build | A fenced code block in the prompt, inline code in the choices | What does this print? with `print(2 + 3)` in a `python` block (`5`; `23`, `2 + 3`, an error) |
| 4 | A › Module 1 › Topic Two › Subtopic Alpha | `placeholder-water-is-wet` | true_false | deploy | A true answer | Water is wet. (True) |
| 5 | A › Module 1 › Topic Two › Subtopic Beta | `placeholder-python-dict` | single_choice | deploy | Code in the choices | Which of these creates a Python dictionary? (`{"a": 1}`; `["a", 1]`, `("a", 1)`, `"a: 1"`) |
| 6 | A › Module 1 › Topic Two › Subtopic Beta | `placeholder-not-a-fruit` | single_choice | monitor | A **NOT** question | Which of these is **NOT** a fruit? (Carrot; Apple, Banana, Cherry) |
| 7 | A › Module 2 › Topic Three | `placeholder-greater-than-ten` | multiple_select | test | A multiple select with only one correct choice | Select all the numbers greater than 10. (12; not 3, 7, 9) |
| 8 | A › Module 2 › Topic Three | `placeholder-apples-left` | single_choice | build | A long scenario prompt with paragraphs, a bulleted list and bold text, to test layout | A short story about apples bought, eaten and given away, ending "How many apples are left?" |
| 9 | B › Module 1 › Topic Four | `placeholder-sun-is-cold` | true_false | deploy | A false answer | The sun is cold. (False) |
| 10 | B › Module 1 › Topic Four | `placeholder-weekend-days` | multiple_select | monitor | A second course, for filtering by course | Select all the weekend days. (Saturday, Sunday; not Monday, Wednesday, Friday) |

The totals are 5 single choice, 3 multiple select and 2 true/false, with Build 3, Test 2, Deploy 3 and Monitor 2. Every section has at least two questions, so Exam Mode shows all four.

**Tags:** questions with no line here have no `tags` key.
- `placeholder-python-print` (3): `placeholder-code` and `placeholder-numbers`. It has two tags.
- `placeholder-python-dict` (5): `placeholder-code`
- `placeholder-even-numbers` (2), `placeholder-greater-than-ten` (7) and `placeholder-apples-left` (8): `placeholder-numbers`

Both tags cover questions in more than one topic, so filtering by tag gives a different result from filtering by topic. `placeholder-unused` stays unused, to show that the app doesn't offer it.

In YAML, a choice text that starts with a backtick must be quoted, e.g. ``text: "`5`"``. When the text also contains double quotes, as in question 5, use single quotes: ``text: '`{"a": 1}`'``.

## Steps
1. Write the five question files (one each for Topic One, Subtopic Alpha, Subtopic Beta, Topic Three and Topic Four), using the table above.
2. Add a short note at the top of `content/README.md`: the questions in `content/` are placeholders until the owner finishes the course, and real questions are added in phase 8.
3. Run `make check-content`. Its summary must match the totals above.
4. Run `make import-questions` to load the questions into the development database.

## Out of scope
- Real questions, the real outline and the writing guide (phase 8)
- Serving the bank to the browser (3A)

## Done when
- `make check` passes, and `make check-content` reports 10 questions with the totals above.
- The import in step 4 reported `added 10` and a new bank version, and running `make import-questions` again reports no changes.

## Completion notes
- The questions follow the table. The right answers sit in different places in the files, so an app that forgets to shuffle isn't obvious from the first question alone: compare with the files.
- Questions 1, 4, 6, 9 and 10 have no tags. Number choices are quoted in the YAML, because they must be text.
- `placeholder-apples-left` is the longest prompt: four paragraphs and a list. Its answer is 5.
- `content/questions/.gitkeep` stays, so the folder still exists when 8L removes the placeholders.
- The development database holds all 10 questions, each at revision 1, as bank version `fc7313207e5e7c39`.
- Changed during 3B: `placeholder-python-dict` and `placeholder-not-a-fruit` now have 4 choices each, to fit the new limits (2A's notes). The bank version above is the one from before that.
- Changed in 2F: the same 10 questions are in `content/questions/placeholders.md`. `.gitkeep` is gone, and so is Topic Five, because only topics with questions are published now.
