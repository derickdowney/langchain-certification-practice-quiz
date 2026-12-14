# Load every question once, then work locally

- On the first visit, the browser downloads the whole published question bank as one JSON file. A few hundred questions come to well under 1 MB.
- Each question in the file carries the ID of its current revision, so an attempt can record exactly which revision the user saw (see [history.md](history.md)).
- The bank is stored in the browser's **IndexedDB**. Compared with localStorage, IndexedDB holds far more than about 5 MB, stores structured data, and does not freeze the page while it reads or writes.
- Each bank has a version, which is a hash of its contents. On later visits:
  - The app starts right away from the stored copy.
  - In the background, it asks the server whether a newer version exists, using an HTTP `ETag`. The server answers `304 Not Modified` if nothing changed.
  - A newer version downloads without interrupting the user. A quiz in progress keeps the version it started with.
- The file also has a **format number**, which goes up whenever a code change alters the file's shape. The format number is part of the `ETag`, and a stored copy in an older format is thrown away. Otherwise a browser could keep a copy it can no longer read, because the server answers `304` while the content is unchanged.
- Everything else runs in the browser: building the question list for either mode, filtering, shuffling, moving between questions and right/wrong feedback. The server is needed only to load the bank, save history for signed-in users, and handle sign-in.
- **Accepted trade-off:** the downloaded file includes the correct answers, so a determined user could find them with the browser's developer tools. That is acceptable for a practice quiz, and the server still grades saved history itself.
