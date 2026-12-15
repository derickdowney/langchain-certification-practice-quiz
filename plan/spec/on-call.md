# On-call and incident response

The owner is on call for the live site, the way a developer on a software team would be. PagerDuty handles the on-call side (see "On-call with PagerDuty" below).

- When a production alert fires, PagerDuty pages the person on call.
- The responder handles each incident in these steps:
  1. **Acknowledge** the page in PagerDuty, so it stops escalating.
  2. **Investigate:** open the alert's runbook and the linked Honeycomb board, and follow the failing traces to the cause.
  3. **Mitigate:** stop the harm to users first, for example by rolling back a deploy. A full fix can come later.
  4. **Resolve** the incident in PagerDuty once users are no longer affected.
  5. **Write a postmortem:** a short, blameless write-up of what happened, how it was found, how it was fixed and what will stop it happening again.
- Every alert that can page has a **runbook** in `docs/runbooks/`: what the alert means, what to check first and how to fix the usual causes. Postmortems go in `docs/postmortems/`. Both are tracked in git.
- **Game days:** a small site may rarely break on its own, so the owner also breaks it on purpose and responds as if it were real.
  - A fault-injection setting, off by default, can make chosen endpoints slow or return errors.
  - Other drills include cutting the app off from its database or deploying a broken build.
  - Each game day ends with a postmortem, like a real incident.

## On-call with PagerDuty
- **Honeycomb detects, PagerDuty notifies.** Honeycomb triggers and SLO burn alerts are the only source of pages. They reach PagerDuty through Honeycomb's built-in PagerDuty integration. PagerDuty decides who is paged, how, and who is next if nobody answers.
- **Page on symptoms, not causes.** Pages come from what users feel: errors and slowness on the main journeys, and SLOs burning their error budget. Causes such as high CPU may show on boards, but they do not page on their own.
- **Two levels of urgency:**
  - *High:* the site or a main journey is broken, or an SLO is burning its budget fast. PagerDuty pages right away, at any hour, by push notification and phone call.
  - *Low:* an SLO is burning slowly, or something is wrong that does not stop users. PagerDuty opens an incident to handle during the day, without waking anyone.
- **Set up as a team would be.** There is one PagerDuty service for the production app, with an escalation policy and an on-call schedule. The owner is the only person on the schedule at first, but others can join the rotation later without other changes.
- **Only production pages.** Only the production Honeycomb environment is connected to PagerDuty. Development alerts never page anyone.
- **Every page carries its context.** Each alert links to its runbook and to the Honeycomb board or query to start from.
- **Deploys are visible.** Each production deploy sends a PagerDuty change event and adds a Honeycomb marker, so a responder can quickly see whether a recent deploy lines up with the problem.
- PagerDuty keys are secrets, like the Honeycomb keys, and are never committed.
