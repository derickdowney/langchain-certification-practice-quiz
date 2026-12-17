# An unofficial LangChain certification practice quiz (under construction)

This website is free to use. It is under construction: its questions are simple placeholders, not about LangChain, while the real ones are being written. The real questions will be based on the content within LangChain Academy, and not on the actual exam. This website has no affiliation with the actual certification exam or LangChain.

## What it is

A practice quiz for people preparing for the LangChain Academy certification exam. It is still being built, and for now it uses placeholder questions that aren't about LangChain.

It has a React frontend, a FastAPI backend and a PostgreSQL database, with every user action traced in Honeycomb.

## Run it locally

You need Docker, [uv](https://docs.astral.sh/uv/) and Node 26.

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env.local
(cd frontend && npm install)
make db-up
make migrate
```

Then start each of these in its own terminal, and open http://localhost:5173:

```bash
make dev-backend
make dev-frontend
```

Tracing is optional: without Honeycomb keys in the two env files, the app runs and sends nothing.

`make check` runs every check that CI runs.

## How it's built

[plan/README.md](plan/README.md) has the build plan, and [plan/spec/](plan/spec/README.md) explains what the site does and why.
