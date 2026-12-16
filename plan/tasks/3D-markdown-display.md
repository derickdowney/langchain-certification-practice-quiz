# 3D: Markdown and code display

**Needs:** 1G
**Implements:** plan/spec/question-bank.md ("Questions and choices are written in Markdown"), plan/spec/architecture.md (technology stack)
**Who:** agent

## Goal
Prompts and choices are written in Markdown, often with code. One component shows both, with syntax highlighting, so that code looks the same in the quiz (3E), the results (5E) and the history (5G).

## Read first
- Completion notes of 1G
- `frontend/src/app/global.css`
- `content/README.md`: what authors may write
- `content/questions/placeholder-course-a/`: a code block in a prompt, inline code in choices, a list and bold text

## Decisions
- **react-markdown** turns the Markdown into React elements. It never renders raw HTML, so a prompt that mentions `<tool>` shows those characters. Don't add `rehype-raw`, which would change that.
- **lowlight**, used directly, highlights the code. The usual plugin, `rehype-highlight`, always brings 37 languages. Measured in December 2026, gzipped, on top of react-markdown's 40 kB:

  | | Adds | Time to render a prompt with one code block |
  |---|---|---|
  | `rehype-highlight` | 62 kB | 1.4 ms: it sets up every language again on each render |
  | `lowlight` with the languages below | about 13 kB | close to plain Markdown (0.2 ms) |

- **Languages:** `python`, `bash`, `json`, `yaml`, `ini` and `markdown`. Their short names work too: `py`, `sh`, `zsh`, `yml`, `toml` and `md`. Code in any other language, or with none named, is shown without colors.

## Steps
1. Run `npm install react-markdown lowlight hast-util-to-jsx-runtime "highlight.js@~11.11.0"`. `highlight.js` must be the version that lowlight uses, not the latest, or npm installs two copies. Check the range with `npm view lowlight dependencies`, and check that `npm ls highlight.js` shows a single version.
2. Create `src/shared/ui/MarkdownText.tsx`, which exports `MarkdownText({ children }: { children: string })`. It renders `<div className="markdown">` around `<ReactMarkdown components={{ code: Code }}>`.
   - Create the highlighter once, when the module loads: `createLowlight({ bash, ini, json, markdown, python, yaml })`. Import each language on its own, e.g. `import python from "highlight.js/lib/languages/python"`.
   - `Code` reads the language from its `className` (`language-python`). If there is one and `lowlight.registered(language)` is true, it renders `toJsxRuntime(lowlight.highlight(language, String(children)), { Fragment, jsx, jsxs })` inside the `<code>`. The last three come from `react/jsx-runtime`. Otherwise it renders `children` as they are. `lowlight.highlight` throws an error for a language it doesn't know, so check first.
3. Style it in `src/app/global.css`, in plain CSS:
   - No margin above the first element in `.markdown` or below the last, so that a one-line choice lines up with its radio button.
   - `pre` has a light background and `overflow-x: auto`. Long lines scroll inside the block instead of wrapping, because wrapping makes Python's indentation hard to read.
   - Inline code (`:not(pre) > code`) has the same light background and a little padding.
   - Colors for the classes that highlight.js sets. These all have a contrast of at least 5.7:1 on `#f6f8fa`:

     | Classes | Color |
     |---|---|
     | `.hljs-keyword`, `.hljs-literal` | `#a0111f` |
     | `.hljs-string` | `#0a3069` |
     | `.hljs-number`, `.hljs-attr`, `.hljs-built_in`, `.hljs-variable` | `#0550ae` |
     | `.hljs-title`, `.hljs-section`, `.hljs-meta` | `#6639ba` |
     | `.hljs-comment` | `#59636e` |

     Put the background on `pre`, not on `.hljs`: nothing sets that class here.
4. Write `MarkdownText.test.tsx`:
   - bold text, a list and inline code become the right elements
   - a `python` block has a `.hljs-keyword`, and its text, including line breaks and indentation, is unchanged
   - a block with no language, and one with an unknown language, show their text with no `<span>` in them
   - `Use <tool> and <img src=x>` shows as text, and there is no `<img>` element
5. In `content/README.md`, in the table row for `prompt`, or just below the table, list the languages that get colors. Say that a code block should name its language.

## Out of scope
- Showing questions on a page (3E)
- Tables and other GitHub-only Markdown. The study notes use none. If a real question needs one, add `remark-gfm` then.
- Dark mode and the visual design (an open question in plan/spec/scope.md)

## Done when
- `make check` passes. `make check-content` still reports 10 questions.
- `(cd frontend && npm ls highlight.js)` shows a single version.
- There is nothing to see in the app yet. 3E shows the component with the placeholder questions, and the owner looks at it then.

## Completion notes
- `MarkdownText` is in `src/shared/ui/MarkdownText.tsx`. Its child must be a single string: `<MarkdownText>{question.prompt}</MarkdownText>`.
- Versions: react-markdown 10.1.0, lowlight 3.3.0, highlight.js 11.11.2 (one copy).
- It renders a `<div>` with block elements such as `<p>` inside, which aren't valid HTML inside a `<button>`. A `<label>` officially allows only inline content too, but browsers handle it. 3E should decide how to connect a choice to its radio button.
- No page uses it yet, so the build leaves it out, and nobody has looked at the colors in a browser. Check both in 3E.
- `content/README.md` lists the languages. Change it together with the `createLowlight` call.
