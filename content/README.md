# Writing quiz content

**For now, every question here is a placeholder.** They let us build and test the app until the owner finishes the LangChain Academy course. Real questions are added in phase 8 of the [plan](../plan/README.md).

This folder holds the question bank. There are three kinds of files:

| File | What it holds |
|---|---|
| `topics.yaml` | The course outline: every topic, in course order |
| `tags.yaml` | Every tag that questions may use |
| `questions/**/*.yaml` | The questions, one file per topic |

To check the files, run `make check-content` from the root of the repository. It needs no database, and `make check` and CI run it too. To load the files into your local database, run `make import-questions`. It checks them first, and saves nothing if there is a problem.

When something is wrong, the check lists every problem it finds, with the file and the question's `id`. If a question has no valid `id`, the check gives its position instead, counting from 0: `questions[0]` is the first question in the file.

## The course outline

Topics appear in course order. Quizzes sorted by topic use the same order. A topic can have `children`, which are its subtopics.

```yaml
- name: Example Course
  children:
    - name: Module 1
      children:
        - name: Simple Sums
        - name: Colors & Shapes
          children:
            - name: Warm Colors
```

Rules:
- Every topic has a `name`. It needs at least one letter from a to z, or a number.
- `children` is optional. If you write it, list at least one topic under it.
- Topics with the same parent need different names. Names that differ only in punctuation or capitals, such as `C` and `C++`, count as the same, because they would share a file name. The same name under different parents is fine.
- The outline is at most 4 levels deep.
- Only a topic with no children can have questions. A topic with no questions yet is fine.

## The tag list

Tags name the concepts a question touches besides its topic. For example, a question under Human in the Loop that also involves MCP could have the tag `mcp`. People can then find it by that concept too.

`tags.yaml` lists every tag that questions may use:

```yaml
- arithmetic
- python
```

Rules:
- A tag has lowercase letters, numbers and single hyphens, such as `human-in-the-loop`. At most 40 characters.
- List each tag once.
- A list with no tags yet is written `[]`.

Before adding a tag, check that the list doesn't already have one for the same idea. With both `mcp` and `mcp-servers`, people searching by one would miss questions that have the other.

## Question files

Each topic's questions go in one file. Its path comes from the topic's full path in the outline, with one folder per level. To turn a name into a folder or file name, write it in lowercase, replace everything other than `a-z` and `0-9` with `-`, and drop any `-` at the start or end. For example, `[Example Course, Module 1, Colors & Shapes, Warm Colors]` goes in:

```
questions/example-course/module-1/colors-shapes/warm-colors.yaml
```

If the path is wrong, the error message gives the right one.

This file, `questions/example-course/module-1/simple-sums.yaml`, has one question of each type:

```yaml
topic: [Example Course, Module 1, Simple Sums]
questions:
  - id: sums-code-output
    type: single_choice
    section: build
    prompt: |
      What does this code print?

      ```python
      print(2 + 2)
      ```
    choices:
      - text: "4"
        correct: true
      - text: "22"
      - text: "`2 + 2`"
      - text: It raises an error
    sources:
      - https://docs.python.org/3/tutorial/introduction.html
    tags: [arithmetic, python]

  - id: sums-equal-to-ten
    type: multiple_select
    section: test
    prompt: Which of these equal 10?
    choices:
      - text: 5 + 5
        correct: true
      - text: 12 - 2
        correct: true
      - text: 3 + 3
      - text: 20 - 5
    sources:
      - Any arithmetic textbook

  - id: sums-order-matters
    type: true_false
    section: deploy
    prompt: 2 + 3 and 3 + 2 give different results.
    answer: false
    sources:
      - Any arithmetic textbook
```

### Rules for the file
- It has exactly two keys: `topic` and `questions`.
- `topic` is the full path of a topic in `topics.yaml`, with the names written exactly the same way. That topic has no children.
- `questions` lists at least one question.

### Rules for every question

| Key | Rule |
|---|---|
| `id` | Lowercase letters, numbers and single hyphens, such as `sums-code-output`. At most 80 characters. No other question in any file has the same `id` |
| `type` | `single_choice`, `multiple_select` or `true_false` |
| `section` | The exam section: `build`, `test`, `deploy` or `monitor` |
| `prompt` | The question, in Markdown. It can't be empty |
| `choices` | For `single_choice` and `multiple_select` only. See below |
| `answer` | For `true_false` only: `true` or `false`, without quotes |
| `sources` | Where you checked the correct answer, such as a link. List at least one |
| `tags` | Optional. Zero or more tags from `tags.yaml`, each listed once. Their order doesn't matter |

Name the language of each code block in a prompt, as in ` ```python `, so that it's shown in color. These languages have colors: `python` (or `py`), `bash` (`sh`, `zsh`), `json`, `yaml` (`yml`), `ini` (`toml`) and `markdown` (`md`). Code in any other language is shown without colors.

An `id` is permanent. Saved quiz results refer to it, so don't change it when you edit the question.

Changing a question's tags doesn't count as editing the question, because it still asks the same thing.

### Rules for each type
- **`single_choice`**: exactly 4 choices, and exactly one has `correct: true`.
- **`multiple_select`**: 4 to 10 choices. At least one has `correct: true`, and at least one doesn't.
- **`true_false`**: has `answer`, and no `choices`. The app shows two: True and False.

### Rules for choices
- Each choice has a `text`, in Markdown. It can't be empty.
- Add `correct: true` to the right choices. Leave `correct` out of the others, or write `correct: false`.
- No two choices in a question have the same text.

Keys that aren't listed here are errors, in `topics.yaml` and in question files. This catches typos such as `corect:`.

## YAML tips
- **Use a `|` block for a prompt with code or several lines,** as in the first example above. It keeps the line breaks. Indent every line of the prompt by the same amount.
- **Put quotes around text that YAML would read as something else.** Without quotes, `yes`, `no`, `true`, `false`, `null`, numbers such as `42` and dates such as `2026-01-31` aren't text. Write `text: "No"`, not `text: No`.
- **Put quotes around text that starts with a special character,** such as `` ` ``, `*`, `&`, `!`, `%`, `@`, `{`, `[`, `#`, `>` or `|`. For example: ``text: "`instructions.md`"``.
- **Put quotes around text that contains `: ` or ` #`.** YAML reads the first as a key and its value, and the second as the start of a comment, which silently drops the rest of the line.
- In double quotes, a backslash is special. Use single quotes for text that contains one: `'C:\temp'`.
- **Don't write the same key twice** in one question. YAML keeps only the last one, and the check can't see the other.

## Writing questions

Task 8C adds this section: how to write questions that are hard and fair.
