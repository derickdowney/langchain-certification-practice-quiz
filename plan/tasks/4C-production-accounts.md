# 4C: Create the production accounts and secrets [you]

**Needs:** 1E
**Implements:** plan/spec/architecture.md ("Hosting"), plan/spec/observability.md
**Who:** the owner, guided by an agent

## Goal
Create everything that production needs and that only the owner can create: a safe AWS account with a spending alert, the Neon database, and the production Honeycomb keys. The secrets then sit in AWS Parameter Store, where the app (4M) and the deploy (4D) read them.

## Read first
- Completion notes of 1B and 1E
- plan/spec/architecture.md, "Hosting"

## Rules for this task
- The owner does these steps in the browser and in **their own terminal window**. Not with `!` in this chat, because its output would land in the conversation.
- The owner never pastes a secret into the chat. The agent checks names, never values.

## Steps
**AWS account**
1. Sign up at aws.amazon.com, or use an existing account. Choose the **Paid** plan, or upgrade under Billing. On the Free plan AWS closes the account, and the site with it, after 6 months or when the credits run out, whichever comes first. The Paid plan gets the same sign-up credits, and this project costs about $1 a month.
2. Turn on MFA for the root user. Then sign in as root only for tasks that need it.
3. Create a budget before anything else: Billing → Budgets → a monthly cost budget of $5, with emails at 50% and 100% of the actual cost and at 100% of the forecast. It warns, but doesn't stop spending.
4. In IAM, create a user for daily work with console access, MFA and the `AdministratorAccess` policy. Create **no access keys**.
5. `brew install awscli`, then `aws login --profile langchain-quiz` with the region `us-east-1`. This signs in through the browser with the user from step 4. It needs AWS CLI 2.32 or later, stores only temporary credentials, and lasts up to 12 hours. `aws sts get-caller-identity --profile langchain-quiz` should name that user, not `root`.

**Neon**

6. Sign up at neon.com on the Free plan. Create a project named `langchain-quiz` with Postgres 18 in **AWS US East (N. Virginia)**. The region can't be changed later. Name the database `quiz`.
7. In the settings of its compute, set the smallest size as the maximum too (0.25 CU), if the Free plan allows it. The 100 free CU-hours then last 400 hours awake, against 50 at the default maximum of 2 CU.
8. Open "Connect" and keep both connection strings ready. Change `postgresql://` to `postgresql+psycopg://` at the start of each, and keep `sslmode=require`.
   - **Pooled** (its host name contains `-pooler`): for the app, because many Lambda copies may connect at once
   - **Direct**: for migrations and imports, which need a whole database session to themselves

**Honeycomb**

9. In the `production` environment, create two ingest keys that may create datasets, `backend-prod` and `browser-prod`, as in 1E. A full key is the Key ID followed directly by the Key Secret.

**Parameter Store**

10. Store the three secrets. Copy each value, then run this in your own terminal, so that the value never appears in the shell history:
    ```bash
    aws ssm put-parameter --profile langchain-quiz --type SecureString --name <name> --value "$(pbpaste)"
    ```

    | Name | Value | Read by |
    |---|---|---|
    | `/langchain-quiz/production/DATABASE_URL` | the pooled string | the app |
    | `/langchain-quiz/production/OTEL_EXPORTER_OTLP_HEADERS` | `x-honeycomb-team=<backend-prod key>` | the app |
    | `/langchain-quiz/deploy/DATABASE_URL` | the direct string | GitHub Actions |

    The two folders keep the app and the deploy from reading each other's secrets (4L). `browser-prod` isn't a secret, because it ends up in the public JavaScript. Keep it in a password manager until 4D.

**Checks by the agent,** with the owner signed in from step 5

11. List the names: `aws ssm get-parameters-by-path --profile langchain-quiz --path /langchain-quiz --recursive --query 'Parameters[].[Name,Type]' --output text`. Never add `--with-decryption`, which prints the values.
12. Test both database addresses without showing them. Read the value inside the command, as here for the direct one:
    ```bash
    (cd backend && DATABASE_URL=$(aws ssm get-parameter --profile langchain-quiz --name /langchain-quiz/deploy/DATABASE_URL --with-decryption --query Parameter.Value --output text) uv run python -c "
    from bootstrap.settings import Settings; from shared.db import make_engine; from sqlalchemy import text
    print(make_engine(Settings().database_url).connect().scalar(text('show server_version')))")
    ```
13. Record in plan/spec/architecture.md, under "Database hours", what Neon does when the free hours run out. Neon's documentation said this in December 2026: the database is suspended until the next month or until the plan is upgraded, connections fail (SQLSTATE `53000`), no data is lost, and **no warning is sent on the Free plan**. The same happens after 5 GB of traffic in a month. Ask the owner where the console shows the hours used, and note that too.

## Out of scope
- Creating anything in AWS besides the user, the budget and the parameters (4L)
- The Honeycomb key for deploy markers (4I), and WorkOS (6A)

## Done when
- The owner confirms: the account is on the Paid plan, MFA is on for root and for the daily user, and the budget exists.
- Step 11 lists exactly the three names, each a `SecureString`.
- Step 12 prints version 18 for both addresses.
- `git status` shows no new file with a secret in it.

## Completion notes
_Not started._
