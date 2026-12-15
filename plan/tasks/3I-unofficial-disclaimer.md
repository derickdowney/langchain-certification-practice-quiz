# 3I: Say clearly that the site is unofficial

**Needs:** 1G
**Implements:** plan/spec/disclaimer.md
**Who:** agent; the owner looks at the result

## Goal
Nobody should mistake this site for an official LangChain one. A dialog tells visitors as soon as they arrive, a banner repeats it on every page, and the titles, link previews and repository say it too. The site can't go live (4D) without this.

## Read first
- Completion notes of 1G
- plan/CONVENTIONS.md: "Frontend" and "Commands"
- `frontend/src/app/App.tsx`, `frontend/src/features/home/`, `frontend/src/test-setup.ts`, `frontend/vite.config.ts`, `backend/hosts/web.py`

## The wording
- `SITE_NAME`: An unofficial LangChain certification practice quiz
- `DISCLAIMER`: This website is free to use. All of these questions are based on the content within LangChain Academy, and not on the actual exam. This website has no affiliation with the actual certification exam or LangChain.

## Steps
1. Create `src/shared/disclaimer.ts`, which exports the two texts above as `SITE_NAME` and `DISCLAIMER`. The rest of the frontend imports them, so every page shows the same words.
2. Create `src/features/show_disclaimer/Disclaimer.tsx`, with the banner and the dialog:
   - **Banner:** an `<aside aria-label="Disclaimer">` with `SITE_NAME` and a "Read the disclaimer" button that opens the dialog. The banner can't be dismissed.
   - **Dialog:** a native `<dialog>`, opened with `showModal()`, which keeps the keyboard focus inside it. It shows `SITE_NAME` as its heading (linked with `aria-labelledby`), `DISCLAIMER`, and an "I understand" button that closes it.
   - It opens by itself unless the visitor has accepted it before in this browser. Accepting saves `disclaimer-accepted` in `localStorage`.
   - Escape must not close it. Set `closedby="none"`, and also call `preventDefault()` in `onCancel` for browsers without `closedby`.
   - `localStorage` throws an error in some browsers when storage is blocked. Catch it when reading and when writing: the dialog then shows on every visit, and the site still works.
   - Call `showModal()` only if the dialog isn't open yet. React's `StrictMode` runs effects twice in development.
3. Render `<Disclaimer />` in `src/app/App.tsx`, above `<RouterProvider>` and not inside a route. React Router replaces the whole route tree with its own page for an unknown address or a crash, and the banner must stay there too.
4. Style both in `src/app/global.css`, in plain CSS. The banner stands out from the page, and stays at the top while scrolling. The dialog has large, readable text and dims the page behind it (`::backdrop`). Both must be readable on a phone (320 px wide) and have strong contrast. Don't use LangChain's logo or colors.
5. Use `SITE_NAME` as the heading of `HomePage.tsx`, and update its test.
6. In `index.html`, use the placeholders `%SITE_NAME%` and `%DISCLAIMER%` for:
   - the `<title>`
   - `<meta name="description">`, with both texts
   - `og:title`, `og:description` and `og:type` (`website`)

   Fill them in with a small plugin in `vite.config.ts`, whose `transformIndexHtml` replaces both. Services that make link previews don't run JavaScript, so the text must be in the HTML itself. Import the texts with a relative path and the extension (`./src/shared/disclaimer.ts`): the `@/` alias doesn't work in that file.
7. In `src/test-setup.ts`, define `showModal` and `close` on `HTMLDialogElement.prototype`, each setting `this.open`. jsdom 31 has neither.
8. Write `Disclaimer.test.tsx`, clearing `localStorage` before each test:
   - on a first visit the dialog is open and shows both texts
   - "I understand" closes it, and it stays closed on the next visit
   - the banner's button opens it again
   - with `localStorage` throwing errors, the dialog opens and can be closed
9. Set the title in `backend/hosts/web.py` to "Unofficial LangChain Certification Practice Quiz".
10. Write a root `README.md`. It starts with `SITE_NAME` as its heading and `DISCLAIMER` as its first paragraph. Then say in a few lines what the project is, how to run it locally (the `make` targets and the two `.env.example` files), and link to `plan/README.md`.

## Out of scope
- What the disclaimer says while the live site has placeholder questions (4A)
- An end-to-end test that starts with the dialog (3H)
- The WorkOS sign-in page (6A)
- The email to LangChain (5L)
- The rest of the visual design, and a preview image

## Done when
- `make check` passes.
- `frontend/dist/index.html` has both texts and no `%SITE_NAME%` or `%DISCLAIMER%`.
- `git grep -n "LangChain Certification Quiz" -- frontend backend` finds nothing.
- In a real browser, with the dev server running in the background:
  - a first visit to `/` and to an unknown address such as `/no-such-page` both show the dialog and the banner
  - pressing Escape several times doesn't close the dialog
  - after "I understand", a reload shows only the banner
- The owner has looked at the dialog and the banner, on a wide window and a narrow one. Stop the servers you started.

## Completion notes
- `src/shared/disclaimer.ts` holds `SITE_NAME` and `DISCLAIMER`. The root `README.md` repeats both by hand, so change them there too.
- `src/features/show_disclaimer/Disclaimer.tsx` holds the banner and the dialog. `App.tsx` renders it outside the router, so it also shows on unknown addresses.
- The dialog opens unless `localStorage` has the key `disclaimer-accepted`. End-to-end tests (3H) and the synthetic check (7E) start with a clean browser, so they must click "I understand" first. If the wording ever changes in a way visitors should see again, rename the key.
- `src/test-setup.ts` adds simple versions of `showModal` and `close` to jsdom. They only set `open`, so unit tests can't show that Escape is blocked or that focus stays inside. That needs a real browser.
- The banner is sticky inside `#root`. Anything else that sticks to the top must sit below it.
- Checked in headless Chrome: the dialog shows on `/` and `/no-such-page`, Escape doesn't close it, it stays closed after a reload, and the banner stays at the top while scrolling. At 320 px wide nothing overflows sideways, and on a short phone the dialog scrolls to its button.
