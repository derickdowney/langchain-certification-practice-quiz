# 8C: The `/write-questions` skill, and the first real questions (MCP)

**Needs:** 8A, 2F
**Implements:** plan/spec/question-bank.md
**Who:** agent; the owner agrees on the tags and reviews the questions

## Goal
One command turns the owner's drafts for a topic into finished questions. Write the rules for hard and accurate questions, the list of tags, and a skill that the owner starts with `/write-questions MCP`. Then use it on MCP, the first real topic. Every other topic follows the same path (8D), so quality matters more than speed here.

## Read first
- Completion notes of 2D, 2F and 8A
- `content/README.md` and `content/SECTIONS.md`
- `content/questions/langchain-academy.md`: its headings, the owner's wishes under `# NOTES`, and the `#### MCP` part, which had 11 drafts in December 2026
- `.claude/skills/next-task/SKILL.md`, as an example of a skill

## Decisions
- **A question is written once.** The skill only takes drafts, so running it again on a topic costs only what is new. `/write-questions <id>` writes one finished question again, and keeps its `id`.
- **At most 15 drafts per run,** because the owner reviews every one. Running it again goes on with the rest.
- **The notes are committed first.** Finished questions replace them, and the originals then stay in git.
- **The docs win, but not silently.** If the docs contradict a draft, or say nothing about it, it stays a draft and the owner hears why.
- **The tags are agreed on once,** for all topics in the notes. Later runs rarely add one, and never go back over finished questions.

## Steps
1. Replace the last section of `content/README.md` with these rules, which come from plan/spec/question-bank.md:
   - **Keep the meaning.** Make the question and its right answer clear and exact, but ask about the same fact as the draft. Follow the owner's wishes under `# NOTES`. An `F:` line becomes a question about that fact.
   - **Short answers.** Cut a long right answer down to the fact that is asked.
   - **Lists** make good "select all that apply" questions, with one `A:` for each part. Aim for roughly 60% single choice, 25% multiple select and 15% true/false in the whole bank.
   - **Believable wrong answers:** take them from related concepts. Examples: skill metadata vs. skill instructions, `.env` vs. `instructions.md`, `include_tools` vs. `interrupt_on`. Make them the same length and style as the right answer, because a longer, more careful one gives the answer away. Keep the owner's own `W:` lines if they fit.
   - **Exact details matter:** file names, argument names and default values, such as the 85% summarization threshold.
   - **Varied forms:** some scenarios ("Your agent does X. Why?") and some "Which of these is **NOT** true?" questions, with the NOT in bold.
   - **Multiple select gives no partial credit,** so each answer must be clearly right or clearly wrong on its own.
   - **No "all of the above" or "none of the above":** the app shuffles the answers, which breaks them.
   - **True/false:** don't let absolute words like "always" or "never" give the answer away.
   - **Code** goes in a code block with a language.
   - **`id`:** name the fact being tested (`mcp-tool-name-prefix`). Never use one again, even after deleting its question.
   - **`section`:** follow `content/SECTIONS.md`.
   - **Never from the real exam:** don't copy a question from the certification exam, or write one from anyone's memory of it. The site promises visitors this (plan/spec/disclaimer.md).
   - **Accuracy:** check that the right answers are right, and that the wrong ones are wrong, in the official LangChain docs or course material, not just the notes. Put the link in `source`.
2. Propose the real tags for `content/tags.txt`, next to the placeholder tags. Base them on all the topics in the notes, and keep the list short: each tag should fit questions in more than one topic. The owner agrees on the list before you go on.
3. Write `.claude/skills/write-questions/SKILL.md`, with a topic or an `id` as its argument and `disable-model-invocation: true`, so only the owner can start it. It says to:
   1. Stop if `git status` shows changes in `content/`, and ask the owner to stage them for a commit first.
   2. Run `make import-questions`, so that the database matches the files.
   3. Find the topic with `grep -n '^#'`, and read only that part of the file, plus `# NOTES`, `content/README.md` and `content/SECTIONS.md`.
   4. Finish each draft in place by following the rules. Every page of the docs has a text version, `https://docs.langchain.com/<path>.md`, and https://docs.langchain.com/llms.txt lists them.
   5. Change nothing else in the file: not a question with an `id`, not another topic.
   6. Run `make check-content`, then `make import-questions` again. It must report only added questions: 0 revised, retagged and retired. That proves no finished question changed.
   7. Report what it finished, which drafts are left and why, and every place where the notes and the docs disagree. Then hand over for review and commit as in plan/README.md, steps 9 and 10, with a message such as `Questions: MCP`.
4. In CLAUDE.md and plan/CONVENTIONS.md, allow the skill to edit the notes, next to phase 8 tasks.
5. Follow the skill for MCP. Take particular care with the draft "When working with MCP, who is the host and who is the client?". It says that the MCP server is the host. In the MCP specification, the host is the AI application, such as the program that runs the agent. The client is the connector inside it, and the server provides the tools. Find out what the LangChain course says before you finish it.

## Out of scope
- Other topics (8D)
- Removing the placeholder questions (8L)

## Done when
- `make check` passes, and `make import-questions` has reported only added questions.
- Every MCP draft is finished, or on the list for the owner with the reason.
- Every finished question has at least one official source.
- With one new draft under MCP, running the skill again finishes that one and leaves every other line of the file as it was (`git diff` shows it). Remove the test question before the hand-over.
- The owner has agreed on the tags, and has reviewed the questions and the list of disagreements.

## Completion notes
_Not started._
