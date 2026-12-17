# 5B: Practice Mode question selection

**Needs:** 3E
**Implements:** plan/spec/quiz-modes.md (Practice Mode: filter by topic, order and length)
**Who:** agent

## Goal
Given the bank and what a visitor chose, work out which questions a Practice Mode quiz asks, and in which order. Also work out what the topic picker shows and what a click on it changes. This is pure logic with tests. 5C builds the screen on top of it.

## Read first
- Completion notes of 3C, 3E and 3F
- `frontend/src/features/take_quiz/logic.ts`, `frontend/src/shared/question_bank/bank.ts`

## The settings
Create `src/shared/quiz_settings.ts`. It is in `shared/` because the setup screen (5C), the quiz, its telemetry and the saved attempts (5F) all use it:
```ts
/** What a visitor chose for a Practice Mode quiz. It is saved with the quiz and with its attempt. */
export interface PracticeSettings {
  /** The chosen topics, at any level. Each includes everything below it. None means every topic. */
  topics: string[][];
  order: "shuffled" | "by_topic";
  /** The most questions to ask, or `null` for all that match. */
  length: number | null;
}

/** Every question, shuffled. The setup screen starts from these. */
export const DEFAULT_SETTINGS: PracticeSettings = { topics: [], order: "shuffled", length: null };
```
Write tests with `{ ...DEFAULT_SETTINGS, order: "by_topic" }` rather than with all the fields. 5K and 5I each add a field, and then only the defaults change.

## Steps
1. Create the slice `src/features/configure_quiz/` with `logic.ts`:
   - `Random` and `shuffle`, copied from `take_quiz/logic.ts`. 5C removes the originals.
   - `matchingQuestions(questions, { topics = [] }: Partial<PracticeSettings>)`: the questions that fit the filters, in the bank's order. A question fits a chosen topic if its path is that topic or lies below it.
   - `practiceQuestions(bank, settings, random = Math.random)`: the questions to ask, in order. Shuffle the matching questions and keep the first `length`, so a set number is a random pick. For `by_topic`, then sort them by the position of their topic in `bank.topics`, which is the course order. `toSorted` keeps the shuffled order of questions with the same topic. Last, shuffle each question's choices, except in true/false questions, where True always comes first.
2. Add the logic of the topic picker, a tree of checkboxes:
   - `TopicNode`: `{ path, questionCount, children }`. The count includes everything below the topic.
   - `topicTree(bank): TopicNode[]`: the topics as a tree in course order. Every topic in the bank has questions, or subtopics that have them (2F).
   - `tickOf(path, chosen): "all" | "some" | "none"`: ticked, half ticked or empty.
   - `toggleTopic(tree, chosen, clicked): string[][]`: the chosen topics after a click. A half-ticked topic becomes ticked. The result is as short as it can be: a topic stands for its children when all of them are ticked, and unticking one child leaves its siblings chosen.
3. Compare paths name by name, never as joined text: "Module 1" must not match "Module 10", and several courses have a "Module 1".
4. Write `logic.test.ts` with its own small bank. With a `random` that always gives 0, a shuffle moves the first item to the end, so the order is known. Cover:
   - topics: none, a course, a topic with subtopics, one subtopic, two that overlap, and the same name in two courses
   - order and length: shuffled, by topic, 2 of 5, and more than there are
   - choices: shuffled, except in true/false questions, and the bank itself isn't changed
   - the tree: counts, the order, and no topics without questions
   - clicks: a parent ticks its children, unticking one child half-ticks the parent, and ticking the last child ticks the parent, up to the course

## Out of scope
- The screen (5C), tags (5K), Exam Mode (5D), flagged and missed questions (5I)

## Done when
- `make check` passes.
- `grep -rn "configure_quiz" frontend/src --include='*.tsx'` finds nothing yet: no screen uses the logic before 5C.

## Completion notes
_Not started._
