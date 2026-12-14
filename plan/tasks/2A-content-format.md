# 2A: Question file format and validation

**Needs:** 1A
**Implements:** plan/spec/question-bank.md
**Who:** agent

## Goal
Define the YAML format for the course outline and the question files. Then write the pure validation that turns those files into a checked, normalized question bank, or into a list of clear errors. Authors depend on these errors to fix their files, so each one names the file, the question and the problem.

## Read first
- Completion notes of 1A
- plan/CONVENTIONS.md "Backend"
- plan/spec/question-bank.md: the requirements this format serves

## The format

**Course outline:** `content/topics.yaml`. Topics appear in course order, and that order is the one "By topic" quizzes use.
```yaml
- name: Building and Deploying Managed Agents
  children:
    - name: Module 1
      children:
        - name: Context
        - name: Tools and Middleware
          children:
            - name: MCP
```

**Question files:** `content/questions/**/*.yaml`, one per leaf topic:
```yaml
topic: [Building and Deploying Managed Agents, Module 1, Tools and Middleware, MCP]
questions:
  - id: mcp-tool-name-prefix
    type: single_choice          # single_choice | multiple_select | true_false
    section: build               # build | test | deploy | monitor
    prompt: |
      Your agent connects to two MCP servers that both offer a tool called `search`. ...
    choices:                     # single_choice and multiple_select only
      - text: Each tool's name gets its server's name as a prefix
        correct: true
      - text: The second server's `search` tool is skipped
      - text: ...
    sources:                     # where the correct answer was checked; at least one
      - https://docs.langchain.com/...
  - id: hitl-saves-progress
    type: true_false
    section: deploy
    prompt: While waiting for a human's approval, the deployment saves the run's progress.
    answer: true                 # true_false only
    sources: [...]
```

## Validation rules
Collect every error rather than stopping at the first one.
- **Outline:**
  - Each topic has a non-empty `name` and optional `children`. If `children` is present, it lists at least one topic.
  - Sibling names are unique, and so are their slugs (see *File path* below). Otherwise two topics, such as `C++` and `C`, would share one question file.
  - The outline is at most 4 levels deep.
  - Questions can only belong to leaf topics, which are topics with no children.
- **Question file:** exactly the keys `topic` and `questions`.
  - `topic` must be the full path of a leaf topic in the outline.
  - `questions` must not be empty.
- **File path:** it must equal the slugified topic path plus `.yaml`.
  - To slugify a name: lowercase it, turn every run of characters other than `a-z` and `0-9` into `-`, and trim any `-` from the ends.
  - Example: `[Building and Deploying Managed Agents, Module 1, Tools and Middleware, Human in the Loop]` → `building-and-deploying-managed-agents/module-1/tools-and-middleware/human-in-the-loop.yaml`.
- **Each question:**
  - `id` matches `^[a-z0-9]+(-[a-z0-9]+)*$`, is at most 80 characters long, and is unique across all files.
  - `type` and `section` are one of the listed values.
  - `prompt` is not empty.
  - `single_choice`: 3–6 choices, with exactly one `correct: true`.
  - `multiple_select`: 4–8 choices, with at least one correct and at least one not.
  - `true_false`: has `answer: true` or `answer: false`, and no `choices`. No other type may have `answer`.
  - Each choice has a non-empty `text`. `correct` defaults to `false`. Choice texts are unique within a question.
  - `sources` lists at least one non-empty string.
- **Unknown keys are errors** everywhere, using Pydantic's `extra="forbid"`. This catches typos like `corect:`.
- A YAML value that isn't a string, such as `text: No` (read as false) or `text: 42`, is an error. Pydantic v2 already refuses to turn those into `str`. The error message tells the author to quote the value.

## Steps
1. `uv add pydantic pyyaml` and `uv add --dev types-PyYAML` (PyYAML ships no types of its own, and Pyrefly needs them). Pydantic may already be installed through `pydantic-settings`, but this slice uses it directly, so it's listed itself.
2. In `features/import_questions/`:
   - `schema.py`: Pydantic models for the two file formats, all with `extra="forbid"`. Use one question model with a validator for each type: its messages are clearer than a discriminated union's.
   - `handler.py`:
     - `validate_content(outline_yaml: str, question_files: dict[str, str]) -> Result[Bank, list[ContentError]]`. The inputs are raw YAML text, and the keys of `question_files` are paths relative to `content/questions/`, with `/` separators. The function is pure: it reads no files, because the CLI in 2B does that. Parse with `yaml.safe_load`.
     - `ContentError(file, question_id, message)`. `file` is the path from the content folder, so authors can find it: `topics.yaml`, or `questions/` followed by the `question_files` key. `question_id` is `None` when the error isn't about one question. Use the question's position, such as `questions[3]`, when it has no valid `id`.
     - The normalized result types, as frozen dataclasses:
       - `Bank(topics, questions)`
       - `Topic(path: tuple[str, ...], position: int)`: every outline node, numbered from 0 in the order they appear in the file, so a parent comes before its children
       - `Question(id, type, section, topic, prompt, choices, sources, content_hash)`
       - `Choice(id: int, text: str, correct: bool)`
   - Normalization:
     - A choice's `id` is its 0-based position in the file.
     - `true_false` becomes two choices with the texts `True` (id 0) and `False` (id 1), with the right one marked correct.
     - Strip leading and trailing whitespace from the prompt and from each choice text.
     - Questions are ordered by topic position, then by their order in the file.
   - `content_hash` is the SHA-256 hex digest of the canonical JSON (`sort_keys=True`, compact separators) of `type`, `section`, `topic`, `prompt`, `choices` and `sources`. Any change gives a new hash, and task 2D turns each new hash into a new revision.
3. Write `test_handler.py` with inline YAML strings:
   - one valid outline with two files that cover all three types, checking the normalized result and the hashes
   - one failing test for each rule above, checking that the message names the file and the question
4. Write `content/README.md` for content authors:
   - where the files go
   - both formats, each with a full example
   - every rule, in plain words
   - YAML tips: use `|` blocks for prompts that contain code, and quote text that starts with a special character or looks like `yes`, `no`, `true`, `false`, a number or `null`
   - a placeholder heading, "Writing questions", saying that task 8C adds that section

## Out of scope
- Reading files and the CLI (2B)
- The database (2C, 2D)
- Content: the placeholder outline (2B) and placeholder questions (2E); real questions (phase 8)
- What each exam section covers (8A)

## Done when
- `make check` passes, with a test for every rule.
- `content/README.md` documents the formats and every rule.

## Completion notes
_Not started._
