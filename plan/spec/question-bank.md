# Question bank

## What the questions are like
- Questions come from the notes that the owner takes during the course, in [langchain-academy.md](../../content/questions/langchain-academy.md). Each note is a question with its right answer, and sometimes a wrong one. Each becomes one exam-style question.
- Question types:
  - **Single choice**: exactly one correct answer among 4 choices.
  - **Multiple select**: "select all that apply". The answer counts as correct only if the user picks exactly the right set. It has 4 to 10 choices.
  - **True / false**: 2 choices.
  - **Code**: any of the types above where the question or the choices contain code, e.g. "Which `define_deep_agent` call is valid?"
- Questions and choices are written in Markdown, so code blocks are shown with syntax highlighting.
- **Hard on purpose:**
  - Wrong choices are believable. They come from related concepts, such as skill metadata vs. skill instructions, or `.env` vs. `instructions.md`.
  - Exact details matter: file names, argument names such as `interrupt_on`, and default values such as the 85% summarization threshold.
  - Some questions describe a scenario ("Your agent does X. Why?"). Others ask "Which of these is NOT true?"
  - Multiple-select questions give no partial credit.
- **Accuracy:** every correct answer is checked against official LangChain course material and docs, not just the notes.
- **Never from the real exam:** no question is copied from the certification exam or written from anyone's memory of it. The site's [disclaimer](disclaimer.md) promises this to visitors.
- Every question has a **topic path** that follows the headings in the notes: Course → Module → Topic → Subtopic. Example: *Building and Deploying Managed Agents → Module 1 → Tools and Middleware → MCP*.
- Every question also belongs to one **exam section**: Build, Test, Deploy or Monitor. These are the four sections of the real certification exam, and Exam Mode groups questions by them. The section is set separately from the topic path, because the notes are not organized by section. For example, Module 1 covers both building and deploying agents.
- A question can also have **tags**: zero or more short names for the concepts it touches besides its topic, such as `mcp` on a Human in the Loop question. Practice Mode can filter by them.
  - Every tag comes from an approved list, `content/tags.txt`. Any other tag is an error. Otherwise the same idea would end up under several names, such as `mcp` and `mcp-server`, and a filter would miss questions.
  - Tags help people find a question but don't change what it asks, so changing them doesn't create a new revision. It does give the bank a new version, so browsers download the new tags.
  - A question gets its tags when it's finished: Claude picks them from the list, and the owner reviews them (task 8C).

## Placeholder questions (for now)
- The owner is still working through the LangChain Academy course, so the real questions come later. Until then, the whole app is built and tested against about 10 **placeholder questions** under a placeholder course outline.
- The placeholders aren't about LangChain. Their answers are obvious (simple arithmetic, colors), so whoever is testing can answer right or wrong on purpose. Their IDs start with `placeholder-`.
- Together they exercise every feature: all three question types, all four exam sections, code in prompts and in choices, topics at depths 3 and 4 across two courses, and questions with no tags, one tag and several tags.
- Real questions are added topic by topic next to the placeholders. When the real bank is ready, the placeholder file is deleted and the import retires its questions. End-to-end tests have their own copy of the placeholders from the start (task 3H), so neither the real questions nor the removal affects them.

## Questions are content, not code
- Questions live in text files under `content/questions/`, as `Q:`, `A:` and `W:` lines under headings. The headings are the course outline. The files are tracked in git, so every change has a history and can be reviewed. [content/README.md](../../content/README.md) describes the format.
- **Drafts and finished questions share a file.** The owner writes a draft in a few seconds, without leaving the course. Claude finishes it in place: it checks the answer, improves the wording, and adds wrong answers, an ID, an exam section, tags and sources. The owner reviews the result.
- **A question is finished once.** Claude only works on drafts. It leaves a question that has an ID as it is, however often the file changes, unless the owner asks for that one again.
- An **import command** checks every finished question and syncs them into the database. The app serves whatever is in the database. Drafts stay out of it, and a mistake in a draft never stops an import or a deploy.
- To change questions, edit the file and run the import. No code change or redeploy is needed.
- Only topics with finished questions are published, together with the topics above them.
- Each question has a permanent ID:
  - Editing a question creates a new revision. Changing only its tags doesn't.
  - Removing it from the files retires it. A retired question is left out of new quizzes but kept for history.
- A web screen for editing questions may come later. It would write to the same tables.

Example (illustrative only), with a draft below a finished question:

```
# Building and Deploying Managed Agents

## Module 1

### Tools and Middleware

#### MCP

Q: Your agent connects to two MCP servers that both offer a tool called `search`. How does a managed deep agent keep the two tools apart?
A: Each tool's name gets its server's name as a prefix
W: The second server's `search` tool is skipped
W: You must rename one of the tools with `include_tools`
W: The tool from the server defined first in `tools/mcp.py` wins
id: mcp-tool-name-prefix
section: build
tags: mcp
source: https://docs.langchain.com/langsmith/python/managed-agents-mcp-connectors

Q: Where do you declare an MCP server?
A: `tools/mcp.py`
```
