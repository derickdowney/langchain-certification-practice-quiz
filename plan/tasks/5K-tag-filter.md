# 5K: Filter Practice Mode by tag

**Needs:** 5C
**Implements:** plan/spec/quiz-modes.md (Practice Mode: filter by tag), plan/spec/question-bank.md (tags)
**Who:** agent; the owner looks at the result

## Goal
Next to the topics, the setup screen offers the tags that questions use, so that a visitor can practice one concept, such as `mcp`, across all topics. With both filters set, a question must match both.

## Read first
- Completion notes of 5B and 5C. This file was written before those tasks were done. Where a name here differs from their notes, use theirs.
- `frontend/src/features/configure_quiz/`, `frontend/src/shared/quiz_settings.ts`

## Decisions
- **A question needs at least one of the chosen tags,** not all of them. No chosen tag means any question, also one without tags.
- **Only tags in use are offered,** from A to Z, each with its number of questions. If no question has a tag, the whole part is left out: the real questions get their tags late (8N).
- **The numbers next to topics and tags count the whole bank.** They don't change with the other filter. The last row shows how many questions match everything.
- **No match is now possible,** for example a topic with a tag that none of its questions has. The last row then says "No question matches", and "Start quiz" is disabled.

## Steps
1. In `src/shared/quiz_settings.ts`, add `tags: string[]` to `PracticeSettings`, and `tags: []` to `DEFAULT_SETTINGS`.
2. In `configure_quiz/logic.ts`:
   - `matchingQuestions` also checks the tags.
   - `tagsInUse(questions): { tag: string; questionCount: number }[]`, sorted with `toSorted()`.
3. In `ConfigureQuizPage.tsx`, add the fieldset "Tags" above "Topics", with "Pick tags to get only the questions that have at least one of them." and a checkbox for each tag. Keep the topics last, because their list is the longest.
4. Show "No question matches" and disable the button only when no question matches the filters. A typed 0 in the number field is left to the browser, which says what is wrong.
5. In `take_quiz`: raise `QUIZ_FORMAT`, because the saved settings have a new field, and add `quiz.tags` to `quizAttributes`: "all", or the tags joined with "; ". Add `app.quiz.tags` to the table in plan/spec/observability.md.
6. In `global.css`, let the tags flow next to each other and wrap (`flex-wrap`).
7. Tests: one tag, two tags, a tag and a topic together, no match, and no "Tags" part for a bank without tags.

## Out of scope
- Tagging questions (8N), and any change to `content/tags.yaml`
- Searching or grouping tags. With very many tags that may become useful.

## Done when
- `make check` and `make e2e` pass.
- In a browser, with the placeholder bank: `placeholder-code` gives 2 questions, and with `placeholder-numbers` 5 (one has both). Adding "Topic Three" gives 2. "Topic Four" instead gives "No question matches" and a disabled button.
- At 320 px wide nothing scrolls sideways, and the owner has looked at it. Stop the servers you started.

## Completion notes
_Not started._
