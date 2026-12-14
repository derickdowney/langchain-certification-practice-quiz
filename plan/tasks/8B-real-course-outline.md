# 8B: Add the real course outline next to the placeholders

**Needs:** 2B
**Implements:** plan/spec/question-bank.md
**Who:** agent; the owner confirms the outline

## Goal
Add the real course outline, built from the headings in `quiz-Q&A.md`, to `content/topics.yaml`, next to the placeholder outline. Real questions can then be added topic by topic (8C–8J, 8M and any added later), while the placeholders keep the app working. Task 8L removes the placeholder outline later.

## Read first
- Completion notes of 2A and 2B
- `content/topics.yaml`, and the outline rules in `content/README.md`
- The headings in `quiz-Q&A.md` (`grep -n '^#' quiz-Q\&A.md` lists them, along with some false matches explained below)

## Steps
1. Map the headings in `quiz-Q&A.md` to the outline: `#` is a course, `##` a module, `###` a topic and `####` a subtopic. Ignore `#` lines inside fenced code blocks: those are sample files, not headings.
2. Add the real courses to `content/topics.yaml`, above the placeholder courses and in the notes' order. When this task was planned (December 2026), the notes gave this outline: Building and Deploying Managed Agents → Module 1 → Managed Agents Overview, Context, Context Hub, Tools and Middleware (→ Tools, MCP, Human in the Loop, Middleware, Subagents). The notes may have grown since then, so use what they contain now.
3. If the notes have a topic that no phase 8 task in `plan/README.md` covers, add a task line for it.
4. Run `make check-content`.

## Out of scope
- Writing questions (8C and later)
- Removing the placeholder outline (8L)

## Done when
- `make check` passes.
- `content/topics.yaml` lists the real courses first, then the unchanged placeholder courses.
- The owner has confirmed that the outline matches the course.

## Completion notes
_Not started._
