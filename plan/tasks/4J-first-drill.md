# 4J: First drill, and the first postmortem [you]

**Needs:** 4G, 4H, 4I
**Implements:** plan/spec/on-call.md ("Game days", and the five steps of handling an incident)
**Who:** the owner responds; an agent prepares the drill, breaks the site and helps write it up

## Goal
Break the question bank in production on purpose and handle the page as if it were real. This shows that the whole chain works, from a failing request to a ringing phone to a fixed site, before a real problem does. It ends with a short postmortem.

## Read first
- Completion notes of 4D, 4F, 4G, 4H and 4I
- plan/spec/on-call.md
- `docs/runbooks/`

## How the site is broken
A workflow, "Game day", publishes one extra Lambda version with `FAULT_INJECTION` set and puts it live. The fault is part of that version's settings. Going back to the version before it therefore fixes the site, exactly as with a bad deploy, and nothing is left behind for the next deploy to pick up.

## Steps
**Prepare (agent)**
1. Write `.github/workflows/game-day.yml`: `workflow_dispatch` with the required input `fault`, only on `main`, and the same environment, role and concurrency group as `rollback.yml`. Pass the input in through `env:`. The core of it:
   ```bash
   set_env() {
     aws lambda update-function-configuration --function-name "$FUNCTION" --environment "$1" > /dev/null
     aws lambda wait function-updated-v2 --function-name "$FUNCTION"
   }
   normal=$(aws lambda get-function-configuration --function-name "$FUNCTION" --query '{Variables: Environment.Variables}' --output json)
   set_env "$(jq -c --arg fault "$FAULT" '.Variables.FAULT_INJECTION = $fault' <<< "$normal")"
   version=$(aws lambda publish-version --function-name "$FUNCTION" --query Version --output text)
   set_env "$normal"
   ```
   - `--environment` replaces **all** the variables, which is why it starts from the current ones. Run `set_env "$normal"` in a `trap ... EXIT` as well, so that a run that fails halfway also cleans up.
   - Then wait for the version with `published-version-active`, invoke it with `infra/health-event.json` as the deploy does, and only then move the alias. A typo in the fault stops the app from starting (4G), and such a version must not go live.
   - It sends no marker to Honeycomb.
2. Write `docs/postmortems/README.md`: what a postmortem is for, that it is blameless, and a template with **Summary**, **Impact**, **Timeline** (with times), **What caused it**, **What went well**, **What didn't**, and **What we'll change** (each item a task in plan/README.md, or a commit).
3. Check with actionlint, hand over, commit what the owner staged, and ask the owner whether to push. The drill needs the workflow to be on GitHub.

**The drill (owner and agent together)**

4. Agree on a time with the owner. The live site doesn't work for new visitors during the drill, so plan about 30 minutes, and stop if something real happens.
5. **Owner:** start "Game day" on GitHub with `/api/question-bank=error`, and note the time.
6. **Owner:** open the site in a private window, as a new visitor would. It tries 4 times and then says that the questions couldn't be loaded. That is enough for the alert.
7. Wait for the page. It should come within about 4 minutes. If nothing has happened after 10, the drill has already found its first problem: roll back, then find out where the chain broke (the trace, the trigger, the integration, PagerDuty, the phone).
8. **Owner:** handle it using only the page, the runbook and Honeycomb: acknowledge, investigate, mitigate with "Roll back production", check the site, resolve. The agent doesn't help unless asked, and writes down the time of each step and anything that was unclear.

**Afterwards**

9. Write `docs/postmortems/<date>-first-drill.md` together, from the template. Say at the top that it was a drill.
10. Fix what is small, such as unclear steps in the runbook. Add a line to the index for anything bigger.

## Out of scope
- Cutting off the database (7F), and a deploy that is really broken (7G)

## Done when
- The phone rang because of the trigger, and the owner handled the incident to the end.
- The site works again: `curl -s -o /dev/null -w '%{http_code}\n' https://langchain-quiz.com/api/question-bank` prints `200`, and "Game day" left no `FAULT_INJECTION` behind: `aws lambda get-function-configuration --function-name langchain-quiz --query 'Environment.Variables'` doesn't list it.
- The postmortem has the real times: broken, first error, paged, acknowledged, fixed.
- What it says to change is done, or is in the index.

## Completion notes
_Not started._
