# Unofficial site: the disclaimer

This site is a personal project. LangChain is a registered trademark of LangChain, Inc., and the site's name and address both contain it, so a visitor could easily take the site for an official one. The site therefore says clearly, and often, that it isn't.

## The wording
- **Short form,** used as the site's name: **An unofficial LangChain certification practice quiz**
- **Full form:**
  > This website is free to use. All of these questions are based on the content within LangChain Academy, and not on the actual exam. This website has no affiliation with the actual certification exam or LangChain.

**Live now: the "under construction" wording** (decided in task 4A). It replaces both forms everywhere until the real questions arrive, when task 8L puts the normal ones above back:
- **Short form:** An unofficial LangChain certification practice quiz (under construction)
- **Full form:**
  > This website is free to use. It is under construction: its questions are simple placeholders, not about LangChain, while the real ones are being written. The real questions will be based on the content within LangChain Academy, and not on the actual exam. This website has no affiliation with the actual certification exam or LangChain.

Keep both texts in one place in the frontend, so that every page shows the same words.

## Where it appears
- **On landing:** a dialog covers the page the first time someone visits in a browser, whichever page they land on. It shows both forms, and the visitor must choose "I understand" to go on. The browser remembers that, so the dialog doesn't come back on every visit.
- **On every page:** a banner at the top shows the short form, with a link that opens the full form again. It can't be dismissed.
- **The browser tab's title and the main heading** use the short form.
- **Search results and link previews:** the page's description and its Open Graph tags include both forms.
- **The repository:** a `README.md` at the root starts with both forms. The API's title says "unofficial" too.
- **The WorkOS sign-in page** (from task 6A): the app's name there says "unofficial".

## Rules that keep it true
- No question comes from the real exam, and none is written from anyone's memory of it.
- The site never uses LangChain's logo, or colors and styling that copy LangChain's own sites.
- Every question is free to everyone. The site doesn't promise that it will never take money, because it may accept donations one day (see "Donations" below), and it doesn't call itself a non-profit, which suggests a registered organization.
- While the bank holds placeholder questions, the full form's sentence about LangChain Academy isn't true. Until the real questions arrive, the live site is therefore public but marked as under construction: it shows that wording, and asks search engines not to list it (`noindex`). The owner chose this over hiding the site behind a password or waiting to go live (task 4A).

## LangChain's blessing
The owner will email LangChain a link and ask for their blessing once the site works (task 5L), before sharing it widely.
- The email says that the site is free, and asks about three things:
  - using the LangChain name in the site's name and address
  - basing the questions on LangChain Academy's content
  - accepting optional donations towards the running costs one day
- If LangChain objects to the name, the site changes it. The domain is a single Terraform variable and the site's name is in one place, so that stays a small job.
- A blessing doesn't make the site official. The disclaimer stays unless LangChain asks for different wording.

## Donations (future)
An idea for later, with no task in the plan. If the site becomes popular enough to cost real money, it could accept donations to help pay for its servers.
- Donations are optional, and the site says what they pay for.
- Nothing is locked behind them: everyone gets the same questions and features.
- There are no ads and no paid features.
- They start only after LangChain has been asked about them.
