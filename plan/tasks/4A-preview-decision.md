# 4A: Decide how the live site looks until the real questions arrive [you]

**Needs:** 3I
**Implements:** plan/spec/disclaimer.md, plan/spec/scope.md (first open question)
**Who:** the owner decides; an agent writes it down and changes the wording

## Goal
The site goes live in this phase, but its questions stay placeholders until phase 8. The disclaimer says "All of these questions are based on the content within LangChain Academy", which isn't true of them. Decide what visitors see until then, so that nothing on the live site is false.

## Read first
- Completion notes of 3I
- plan/spec/disclaimer.md
- `frontend/src/shared/disclaimer.ts`, `frontend/index.html`, the root `README.md`

## The choice
Explain these to the owner and let them choose:

| Option | What visitors see | Work | For | Against |
|---|---|---|---|---|
| **Preview** (recommended) | The whole site, marked as a preview in the banner and the dialog, and hidden from search engines | Small, in this task | The deploys, alerts and drills of phase 4 run against a real public site | Someone who finds the address sees silly questions |
| **Hidden** | A password prompt | A new task | Nobody sees placeholders | The synthetic check (7E) and the drills must get past the password too |
| **Wait** | Nothing: 4D waits until the real questions are in | None | Nothing to explain to anyone | Phases 4 to 7 can't be practiced until the course is finished |

## Steps
1. Ask the owner to choose. Also ask them to approve or change the preview wording below, if they choose the preview.
2. Record the answer in plan/spec/disclaimer.md (the last of the "Rules that keep it true") and remove the open question from plan/spec/scope.md.
3. **If they choose the preview:**
   - In `src/shared/disclaimer.ts`, change the texts. The rest of the frontend and the link previews follow by themselves. Draft:
     - `SITE_NAME`: An unofficial LangChain certification practice quiz (preview)
     - `DISCLAIMER`: This website is free to use. It is a preview: its questions are simple placeholders, not about LangChain, while the real ones are being written. The real questions will be based on the content within LangChain Academy, and not on the actual exam. This website has no affiliation with the actual certification exam or LangChain.
   - Keep the normal texts in plan/spec/disclaimer.md, and note there which ones are live now.
   - Add `<meta name="robots" content="noindex" />` to `frontend/index.html`.
   - Make the same change by hand at the top of the root `README.md`.
   - In plan/README.md, add to the 8L line: "Put the normal disclaimer back, remove `noindex`, and rename the `disclaimer-accepted` key so that everyone sees the new text (4A)".
4. **If they choose hidden,** add a task for the password to the index, with the next free letter in phase 4, and add it to 4D's needs. Don't build it here.
5. **If they choose to wait,** say so in the 4D line of the index, and stop phase 4 before 4D. 4B, 4C, 4F, 4G, 4K and 4M can still be done.

## Out of scope
- A password or sign-in for the whole site
- The real questions (phase 8), and asking LangChain for their blessing (5L)

## Done when
- The owner has chosen, and plan/spec/disclaimer.md and plan/spec/scope.md say what was decided.
- For the preview: `make check` passes, `frontend/dist/index.html` has the new texts and `noindex`, and the owner has seen the banner and the dialog in a browser. Clear the site's data first, or the dialog won't come back.

## Completion notes
- The owner chose the **Preview** option (December 2026), but the texts say "under construction" instead of the draft's "preview", which could suggest that the questions are already about LangChain. Don't call the site a preview in anything visitors see.
- The "under construction" texts are live in `src/shared/disclaimer.ts` and, by hand, in the root `README.md`. The normal ones are kept in plan/spec/disclaimer.md. Task 8L puts them back: its index line lists what to undo.
- `noindex` is a meta tag in `frontend/index.html`, so any host that serves the built page has it. Link previews still work. Don't block crawlers in a `robots.txt` as well: they must be able to load the page to see the tag.
- The `disclaimer-accepted` key didn't change, because the site has no visitors yet. A browser that accepted the old text must clear the site's data to see the new dialog.
