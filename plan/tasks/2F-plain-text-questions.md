# 2F: Write questions as plain text instead of YAML

**Needs:** 2D, 2E, 3H
**Implements:** plan/spec/question-bank.md ("Questions are content, not code")
**Who:** agent; the owner closes the notes file before step 5, and reviews the result

## Goal
While taking the course, the owner writes questions down as `Q:`, `A:` and sometimes `W:` lines under headings. Today, each one would have to be rewritten as YAML and its topic added to `topics.yaml`. After this task the app reads the owner's format, and the notes live in `content/`. Unfinished questions are drafts, which the app leaves out. Claude finishes them in place later (8C), so nothing is ever converted or copied.

## Read first
- Completion notes of 2A, 2B, 2D, 2E and 3H
- Every file in `backend/features/import_questions/`, and `content/README.md`
- `quiz-Q&A.md`, only to see how the owner writes

## The format
The first question is a draft. The second is finished.

```
# Example Course

## Module 1

### Simple Sums

Q: What does `print(2 + 2)` show?
A: `4`

Q: Which of these equal 10?
A: 5 + 5
A: 12 - 2
W: 3 + 3
W: 20 - 5
id: sums-equal-to-ten
type: multiple_select
section: test
tags: arithmetic, python
source: https://docs.python.org/3/tutorial/introduction.html
```

- **`Q:` is a question, `A:` a right answer and `W:` a wrong one.** `F:` is a fact for Claude to write a question about. Capitals don't matter, and the words work too: the notes have five `Wrong:` lines. Any other line continues the text above it, empty lines included.
- **The details are `id`, `type`, `section`, `tags` and `source`.** Only `source` can be there more than once. They end the question. Other text after them and an empty line is only a note.
- **Headings are the outline,** from `#` for the course to `####` for a subtopic. The same heading in several places, or in several files, is one topic. Its first place sets the order.
- **Inside a code block, nothing is a heading, a field or a detail.** A block can start on a field's own line (`A: ```python`). As in Markdown, a fence of four backticks can hold one of three.
- **Types:** if the only answer is `A: True` or `A: False`, the question is `true_false`. A matching `W:`, small letters and a final dot are fine. Otherwise it's `single_choice`, unless `type` says `multiple_select`.

| In the file | What happens |
|---|---|
| A question with no `id` and no `section` | It's a draft |
| A question with only one of the two, or one that breaks a rule in step 2 | Error |
| An `A:` or `W:` below a question's details | It starts a new question, whose `Q:` is missing |
| An `id` or a `section` with no question above it | The same |
| A detail written twice, or an unknown line directly below the details | Error in a finished question, hint in a draft |
| A code block that never ends | Error on the line where it starts |
| A heading with text directly above it, or one that skips a level | Error. It's probably a sample file pasted without a code block |

## Decisions
These were tried in a scratch copy, with the owner's 164 questions and the 10 placeholders.
- **An `id` protects a question.** Claude only writes drafts (8C), so the owner can keep adding to one file, and no finished question is ever written again by accident. The import compares each question's `content_hash`, as today, so it only saves what changed.
- **Drafts never stop an import or a deploy.** Likely slips in them are hints. Only what could damage finished questions is an error.
- **Only topics with finished questions are published,** with the topics above them. New notes then leave the bank version alone, and browsers don't download the bank again. The placeholder "Topic Five" has no questions, so it goes away.
- **A finished "select all" question must say so.** If several `A:` lines were enough, a finished question that loses its `Q:` line could merge with the draft above it and still look valid.
- **Content without any finished question is an error,** because importing it would retire every question.
- **Tags move to `content/tags.txt`:** one per line, and whatever follows a `#` is a comment. Nothing else needs PyYAML then.

## Steps
1. In `schema.py`, replace the Pydantic models with `read_questions(text) -> QuestionFile`. It never fails. It returns every topic in order, every question with its line number, and the problems it found. To notice a missing end of a code block, also check the lines inside blocks: a fence with a language, or one on a field's line, starts a new block, so the one before it never ended.
2. In `handler.py`:
   - `validate_content(tags_text, question_files) -> Result[Bank, list[ContentProblem]]` checks the finished questions. `ContentProblem(file, line, message)` replaces `ContentError`. List every error at once, in line order.
   - Keep today's rules: 4 answers with one right, or 4–10 with at least one right and one wrong for `multiple_select`; no empty or equal answers; the form of an `id`, at most 80 characters, used once; one of the four sections; at least one source; tags from the list; at most 4 levels of topics; no questions in a topic that has subtopics with questions.
   - `review_drafts(question_files) -> DraftReport` counts the drafts in each topic and gives hints: no question, no answer, an empty answer, a missing colon (`Q What`, `W The`, `A; It`), or a likely missing `Q:` (an answer after an empty line, in a question that already has one). Don't report lines that start with `A `: that's ordinary English.
   - Don't change `plan_sync`, `bank_version`, `ImportQuestions` or what `content_hash` covers. Delete the YAML and outline code, and `slugify`.
3. In `cli.py`, read `tags.txt` and every `.md` file under `questions/`. Start each message with `content/questions/<file>:<line>:`, which editors can open. After its summary, `--check` lists the drafts per topic and the hints, and still returns 0.
4. Rewrite the slice's tests for the new format. Keep what the sync and hash tests guarantee, and cover every row of the table above. Adding drafts to a file must give exactly the same `Bank`.
5. Ask the owner to save and close `quiz-Q&A.md`, and wait for the answer. The owner has agreed to moving it, in spite of the rule in CLAUDE.md. Then convert the content:
   - Move the notes, unchanged, to `content/questions/langchain-academy.md`. Use `mv`, because `git mv` stages.
   - In `session.vim`, the owner's Neovim session, change the old path in its 4 lines. Otherwise Neovim opens an empty file at the old place, and notes written there are never read.
   - Put the placeholder questions in `content/questions/placeholders.md`, with the same order, wording and sources. Delete the YAML files and `.gitkeep`.
   - Do the same in `frontend/e2e/content/`.
   - Rewrite `content/README.md`: how to write down a question comes first, then checking, finished questions and tags. Say what the `id` protects. Keep a last section for 8C's writing rules.
6. Run `uv remove pyyaml` and `uv remove --dev types-pyyaml` in `backend/`.
7. Update the rules and the spec. `grep -rnE "YAML|yaml|quiz-Q&A" CLAUDE.md plan/*.md plan/spec backend/shared` finds most places. In `plan/spec/question-bank.md`, also change that each note becomes one or more questions (now one), that a placeholder topic has no questions, and that 8N adds the tags. The rule about the owner's notes becomes: "`content/questions/langchain-academy.md` holds the owner's notes, next to finished questions. Read it, but only edit it in phase 8 tasks, and never commit it unless the owner has staged it." Add a line to the completion notes of 2A, 2B and 2E that 2F replaced the YAML.
8. Update the later tasks:
   - **4E:** the first import has 11 topics. **5B:** `topicTree` doesn't have to leave out topics without questions. **5K:** the tags are in `tags.txt`, and questions get theirs in 8C. **8A:** the new path of the notes.
   - **5L:** "questions that I write myself" isn't quite true. Make it "questions that I write from my own course notes, with help from an AI model".
   - **8B and 8N:** remove them. Headings are the outline, and a question gets its tags when it's finished.
   - **8C:** rewrite it as described below. It needs 8A and 2F.
   - **8D:** "Finish the drafts of every other topic with `/write-questions`, one topic per commit". Remove 8E–8J and 8M, and the sentence above the list about adding a task for each new topic.
   - **8L:** there is no placeholder outline any more.

### What 8C becomes
A skill that the owner starts with `/write-questions MCP`, its writing rules, and MCP as the first real topic.
- Before it starts, the notes must be committed, because finished questions replace them. The originals then stay in git.
- It reads only that topic's part of the file, and finishes only drafts. `/write-questions <id>` writes one finished question again, and keeps its `id`.
- For each draft, it checks the right answer against the docs, improves the wording without changing the meaning, and adds the wrong answers and the details. If the docs disagree, or don't say, the question stays a draft and the owner gets a list of them.
- It runs `make import-questions` before it starts and again at the end. The second time, it must report only added questions: 0 revised, retagged and retired. That proves no finished question changed.
- Keep 8C's rules about hard and fair questions, which move to `content/README.md`. Drop "leave `tags` out". Instead, the first run proposes the whole tag list, based on every topic in the notes, so later runs rarely add a tag and never go back over finished questions.

## Out of scope
- Finishing real questions, and the skill itself (8C). Don't change the notes, not even to fix a mistake.
- A web page for writing questions

## Done when
- `make check` and `make e2e` pass.
- `uv run python -m bootstrap.cli import-questions --dry-run` in `backend/` reports `revised 0`, `unchanged 10` and, for topics, `retired 1` (Topic Five). Run it before `make import-questions`.
- `make check-content` shows 10 questions, and counts every question in the notes as a draft (164 in December 2026). Every hint points at a real slip.
- With one more question at the end of the notes, the dry run still reports `unchanged 10`. Without the `section` line of one placeholder, `make check-content` fails and names its line. Undo both.
- `find content frontend/e2e/content -name "*.y*ml"` finds nothing.
- The owner has opened Neovim from the session, added a note, and seen `make check-content` count it.

## Completion notes
- `schema.py` reads the files and never fails, `handler.py` checks finished questions (`validate_content`) and reports on drafts (`review_drafts`), and `cli.py` prints both.
- Messages name each file from the root of the repository, so those about the end-to-end tests' copy start with `frontend/e2e/content/`. Misnamed files and mistakes in questions are now listed together.
- The 10 questions kept their ids, hashes and tags. The development database has 11 topics and bank version `f41a50c840e74abb`.
- The notes had 164 drafts when they moved, 11 of them about MCP, and no hints.
- Finishing one draft in a copy of the notes gave `added 1`, and 0 revised, retagged and retired.
- Tried with about 18,000 single slips in a file with drafts and finished questions. Only two kinds change other questions without an error or a hint: a changed `id:`, and a heading that is changed, deleted or pasted in. The import shows them as `retired` or `revised`, so 8C must look at those numbers.
- PyYAML is still in `uv.lock`, because uvicorn needs it.
