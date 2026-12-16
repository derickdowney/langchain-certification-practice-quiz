# 4F: Set up PagerDuty [you]

**Needs:** 1E
**Implements:** plan/spec/on-call.md ("On-call with PagerDuty")
**Who:** the owner, guided by an agent

## Goal
When something in production breaks, the owner's phone rings. PagerDuty is set up the way a team would do it, with a service, a schedule and an escalation policy, and Honeycomb can send alerts to it. The first alert itself comes in 4H.

## Read first
- plan/spec/on-call.md
- Completion notes of 1E

## What the Free plan includes
Read from PagerDuty's pricing page and documentation in December 2026. Check it again when signing up.

| | Free plan |
|---|---|
| People, schedules, escalation policies | 5, 1 and 1, which is enough here |
| Push notifications and email | Included |
| Phone calls and SMS | 100 a month in total |
| High and low urgency | Yes. An alert's severity decides: `critical` and `error` are high, `warning` and `info` are low |
| **Change events** | **Not included.** They need the AIOps add-on |

Without change events, PagerDuty can't show deploys. Honeycomb's markers do (4I), and each runbook says to check for a recent deploy first.

## Steps
The owner does these in the browser and on their phone. The agent explains each one and waits. The owner never pastes the integration key into the chat.

1. Sign up at pagerduty.com. It may start as a trial of a paid plan. Check that it changes to Free at the end, and put the date in the completion notes.
2. Install the PagerDuty app on the phone, sign in and allow notifications. On an iPhone, also allow **Critical Alerts**, which make a sound in silent mode. On Android, allow the app to override Do Not Disturb.
3. Add a phone number to the profile. Save PagerDuty's numbers as a contact that may ring at any time.
4. Set the notification rules in the profile:
   - **High urgency:** a push notification and a phone call at once, and the call again after 5 minutes
   - **Low urgency:** a push notification or an email, with no call
5. Create the on-call schedule, "Primary", with the owner on call all the time.
6. Create the escalation policy, "LangChain quiz": notify the schedule "Primary". If nobody acknowledges within 10 minutes, notify it again, and repeat a few times. With one person there is nobody else to escalate to.
7. Create the service, "LangChain quiz (production)", with that escalation policy. Under "How should responders be notified?", choose the option based on the alert's severity. If the Free plan doesn't offer it, choose high urgency for everything and write that down.
8. On the service's Integrations tab, add an integration of the type **Honeycomb**, and copy its integration key.
9. In Honeycomb, go to Team Settings → Integrations, add an integration with the provider PagerDuty, and paste the key. Name it "PagerDuty: production". In Honeycomb this belongs to the whole team and not to one environment, so the name is the reminder: only triggers in the `production` environment may use it.
10. Test PagerDuty on its own: create an incident by hand on the service, with high urgency. The phone should get the push and the call. Acknowledge it on the phone, then resolve it.
11. The agent updates plan/spec/on-call.md. Under "Deploys are visible", deploys show up as Honeycomb markers, because PagerDuty's Free plan has no change events. Also correct anything else that turned out differently.

## Out of scope
- The first trigger, and testing the way from Honeycomb to the phone (4H)
- Slack, status pages and PagerDuty's paid features
- Alerts from `development`, which never page anyone

## Done when
- The test incident rang the owner's phone, and the owner acknowledged and resolved it there.
- The integration is listed in Honeycomb's Team Settings.
- The schedule shows the owner on call right now. This matters: Honeycomb's documentation says PagerDuty creates no incident when nobody is on call.
- plan/spec/on-call.md matches what the plan includes.

## Completion notes
_Not started._
