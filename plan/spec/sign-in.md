# Sign-in

- Sign-in is optional. It uses WorkOS AuthKit, which provides a hosted sign-in page.
- Users can sign out at any time.

## Sign-in flow
- FastAPI runs the WorkOS AuthKit flow with the WorkOS Python SDK. It redirects the user to WorkOS, handles the callback and starts a session.
- The session lives in a secure, httpOnly, encrypted ("sealed") cookie, so JavaScript in the browser never handles tokens.
- The frontend and the API are served from the same site, with the API under `/api`, which keeps the cookie setup simple. In development, the Vite dev server passes `/api` to the backend, so the WorkOS callback URL goes through it (`http://localhost:5173/api/...`).
- The question bank endpoint is public. The history, flag and import endpoints require a session.
- The database stores the WorkOS user ID and only the profile data needed for display.
