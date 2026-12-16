# 4H: First paging alert

**Needs:** 3A, 4E, 4F
**Implements:** plan/spec/on-call.md, plan/spec/observability.md
**Who:** agent, with the owner for the steps in Honeycomb and on the phone

## Goal
When visitors can't load the questions, the owner is paged within a few minutes. The page leads to a runbook that says what to check first. Without its questions the site is useless, which makes this the right first alert. The drill in 4J tries it out.

## Read first
- Completion notes of 1F, 3A, 4D, 4E and 4F
- plan/spec/on-call.md
- `docs/runbooks/roll-back.md` (from 4D)

## The alert
A Honeycomb trigger in the **production** environment, on the dataset `langchain-quiz-api`:

| Setting | Value | Why |
|---|---|---|
| Name | Question bank is failing | It is the title of the page |
| Query | `COUNT` where `http.route` = `/api/question-bank` and `http.status_code` >= `500` | Only a request's main span has both attributes, so each failed request counts once |
| Time range | the last 6 minutes | At most 4 times the frequency is allowed |
| Runs | every 2 minutes | Quick enough, and not on the 1-minute minimum |
| Threshold | `COUNT` >= 3 | The browser tries 4 times (3C), so one visitor who can't load the questions is enough. One single failed request isn't |
| Alerts | only when it starts and when it is over ("Limited alerts") | One page per problem, not one every 2 minutes |
| Recipient | "PagerDuty: production", severity **Critical** | Critical means high urgency: a phone call at any hour |
| Description | What it means in one sentence, then the full GitHub link to the runbook | Honeycomb includes it in the notification |

The Free plan has 2 triggers. This uses the first. 7E will probably need the second.

**What it can't see:** if the app doesn't start at all, or API Gateway turns requests away, no trace is sent and this alert stays quiet. 7E's synthetic check covers that. The runbook says so too.

## Steps
1. Write `docs/runbooks/README.md`: what a runbook is for, the list of them, and the sections that each one has: **What it means**, **What visitors see**, **Check first**, **Likely causes and fixes**, **When it's over**.
2. Write `docs/runbooks/question-bank-errors.md`. It must work for someone who was just woken up: short steps, with links, and commands that can be copied.
   - **What visitors see:** new visitors can't start a quiz. People who have been here before don't notice, because their browser has a copy (3C).
   - **Check first:** open https://langchain-quiz.com/api/health and the failing traces in Honeycomb (give the query). Was there a deploy just before it started? Then roll back first, and look for the cause afterwards (`roll-back.md`).
   - **Likely causes,** each with how to recognize it and what to do:
     - a bad deploy: the errors start with a new `service.version`
     - the database can't be reached: `/api/health` says `"database":"unreachable"`. Look at Neon's status page and console
     - Neon's free hours have run out: connections fail with `53000`. Upgrade to the pay-as-you-go plan in Neon's console. Nothing is lost
     - no bank was published: the answer is a `503` that says so. Start the deploy again, which runs the import (4E)
     - a drill: the traces have `app.fault.injected`
3. **Owner:** create the trigger in Honeycomb with the settings above. The agent gives them one at a time. The columns `http.route` and `http.status_code` only appear in the list once production has received a request for the bank.
4. **Owner:** send a test notification from the trigger. The phone should ring. Check together:
   - whether the link to the runbook is in the page, and opens on the phone. If it isn't there, put it in the description of the PagerDuty service too
   - whether the incident closes by itself when Honeycomb reports that the problem is over. Honeycomb's documentation doesn't say. Write the answer in the runbook, under "When it's over"
5. Copy the trigger's final settings into the runbook. Honeycomb's setup isn't in git, so this is the only record of it.

## Out of scope
- Breaking the site to see the alert fire (4J)
- Alerts for slowness, and other journeys (phase 7)
- Creating triggers through Terraform

## Done when
- The owner got the test page on their phone and opened the runbook from it, or from the PagerDuty service.
- The trigger is on and shows no error. Over the last day, its query finds no errors, or ones that are explained.
- Every link in both runbooks opens, and the owner has read the new one and would know what to do.

## Completion notes
_Not started._
