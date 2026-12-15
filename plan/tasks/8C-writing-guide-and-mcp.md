# 8C: Guide for writing questions, and the first real topic file (MCP)

**Needs:** 8A, 8B, 2D
**Implements:** plan/spec/question-bank.md
**Who:** agent; the owner reviews the questions

## Goal
Write the guide for writing hard, accurate questions, then use it to write the first real topic file: MCP. Every later content task copies this file as its example, so quality matters more than speed. The placeholder questions stay in `content/` alongside it until task 8L removes them.

## Read first
- Completion notes of 2A, 2D, 8A and 8B
- `content/README.md`, `content/SECTIONS.md`, `content/topics.yaml`
- The `#### MCP` part of `quiz-Q&A.md`, which has 11 notes

## Steps
1. Replace the "Writing questions" placeholder in `content/README.md` with these rules, which come from plan/spec/question-bank.md:
   - **Coverage:** every note in `quiz-Q&A.md` becomes at least one question, and every note in the topic is covered.
   - **Mix of types:** roughly 60% single choice, 25% multiple select and 15% true/false.
   - **Believable wrong choices:** take them from related concepts. Examples: skill metadata vs. skill instructions, `.env` vs. `instructions.md`, `include_tools` vs. `interrupt_on`. Make them the same length and style as the right answer, because a longer, more careful choice gives the answer away.
   - **Exact details matter:** file names, argument names and default values, such as the 85% summarization threshold.
   - **Varied forms:** write some scenarios ("Your agent does X. Why?") and some "Which of these is **NOT** true?" questions, with the NOT in bold.
   - **Multiple select gives no partial credit,** so each choice must be clearly right or clearly wrong on its own.
   - **No "all of the above" or "none of the above":** choices are shuffled, which breaks them.
   - **True/false:** don't let absolute words like "always" or "never" give the answer away.
   - **Code:** use fenced code blocks with a language, e.g. ```` ```python ````.
   - **IDs:** kebab-case, naming the fact being tested (`mcp-tool-name-prefix`). Never reuse an ID, even after deleting its question.
   - **Section:** follow `content/SECTIONS.md`.
   - **Tags:** leave `tags` out when writing a question. Task 8N adds them to the whole bank at once, so that every topic uses the same tags for the same ideas.
   - **Never from the real exam:** don't copy a question from the certification exam, or write one from anyone's memory of it. The site promises visitors this (plan/spec/disclaimer.md).
   - **Accuracy:**
     - Check every correct answer against official LangChain docs or course material, not just the notes, and put the link in `sources`.
     - If the notes and the docs disagree, follow the docs and tell the owner.
     - If you can't verify an answer, leave the question out and list it for the owner.
2. Write `content/questions/building-and-deploying-managed-agents/module-1/tools-and-middleware/mcp.yaml`:
   - Cover all 11 MCP notes, which will probably take 12–18 questions.
   - Include at least one question of each type, one code question, one scenario and one NOT question.
   - Check one note with particular care: "When working with MCP, who is the host and who is the client?" The notes answer "The MCP server is the host and your agent is the client". In the MCP specification, though, the host is the application that runs the agent, the client is the connector inside that host, and the server provides the tools. Find what the LangChain course and docs say before writing this question, and report what you find to the owner.
3. Run `make check-content`, then `make import-questions` to load the file into the development database.
4. List for the owner:
   - each note, with the question IDs that cover it
   - every place where the notes and the docs disagree
   - any question you left out because you couldn't verify it

## Out of scope
- Other topics (8D–8J, 8M and any added later)
- Removing the placeholder questions (8L)
- Tags (8N)

## Done when
- `make check` passes, and `make import-questions` reports the new questions.
- Every MCP note is covered, and the note-to-question map is in the completion notes.
- Every question has at least one official source.
- The owner has reviewed the questions and the list of disagreements.

## Completion notes
_Not started._
