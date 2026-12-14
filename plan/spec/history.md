# Attempt history

Users never have to sign in.

| | Not signed in | Signed in |
|---|---|---|
| Where history is kept | This browser only | The user's account, on the server |
| Survives clearing browser data | No | Yes |
| Available on other devices | No | Yes |

- Each attempt records:
  - the date and time
  - the mode, and for Practice Mode the quiz settings (topics, order and length)
  - every question shown and the answer or answers chosen
  - whether each answer was right
  - the final score
- Flags are stored the same way as history: in the browser, or in the account when signed in. The list of missed questions isn't stored; it is worked out from history (see [quiz-modes.md](quiz-modes.md)).
- When a visitor signs in, the app offers to move the history stored in their browser into their account.
- The server grades saved attempts itself, using the answers the user chose. It does not trust a right or wrong result sent by the browser.
- History stays accurate when questions change later. Each attempt is linked to the exact version (revision) of each question the user saw.
