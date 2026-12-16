# 4K: Connect Honeycomb to Claude Code [you]

**Needs:** 1E
**Implements:** plan/spec/observability.md
**Who:** the owner, guided by an agent

## Goal
Agents can look at traces themselves, instead of asking the owner to check each one in the browser. Many tasks from here on end with a check in Honeycomb, so this saves the owner time. It is optional: if it still isn't possible, write down why and tick the task anyway.

## Read first
- Completion notes of 1E (step 8 didn't work then)

## What is known
From Honeycomb's documentation, December 2026:
- Claude Code connects to Honeycomb's MCP server, at `https://mcp.honeycomb.io/mcp` for accounts in the US region, which this one is.
- It needs **Honeycomb Intelligence** to be on for the team. Only a **team owner** can do that, under Account → Team Settings → Team Details → Honeycomb Intelligence.
- The documentation doesn't say whether the Free plan includes it. 1E couldn't turn it on, and didn't record what the page said.

## Steps
1. **Owner:** open that page in Honeycomb and tell the agent exactly what it shows: a switch, a message about the plan, or nothing. If there is no switch, check under Team Settings that your role is Owner.
2. If it can't be turned on because of the plan, stop here. Write the exact message and the date in the completion notes, and tick the task. Don't upgrade for this: 7H decides about the plan.
3. If it can, read with the owner what it does with the data, then let them decide. This project's traces contain no personal data (plan/CONVENTIONS.md, "Telemetry").
4. **Owner:** turn it on.
5. Connect Claude Code. The Honeycomb plugin may already be installed: look for tools with `honeycomb` in their name. Otherwise use the `honeycomb:honeycomb-setup` skill, or run `claude mcp add honeycomb --transport http https://mcp.honeycomb.io/mcp`. The sign-in happens in the owner's browser. No key is needed, so none goes into a file.
6. Restart Claude Code if the tools don't appear.
7. Try it on a real question: find the latest `GET /api/health` trace in `development`, with its attributes. Make one with `make dev-backend` and `curl` if there is none.
8. In plan/CONVENTIONS.md, under "Telemetry", say that agents check traces themselves with these tools, and which environments they can see. Update the same sentence in tasks that aren't done yet only if it has become wrong: most already say "unless the Honeycomb tools are connected".

## Out of scope
- Letting agents create or change triggers, boards or keys
- Changing the Honeycomb plan (7H)

## Done when
- An agent has found the trace from step 7 without the owner's help. Or the completion notes say why it isn't possible, with the message that Honeycomb shows.
- `git status` shows no key in any file.

## Completion notes
_Not started._
