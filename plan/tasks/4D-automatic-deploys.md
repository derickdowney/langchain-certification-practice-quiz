# 4D: Deploy `main` automatically

**Needs:** 1I, 3H, 3I, 4A, 4L
**Implements:** plan/spec/architecture.md ("Deploys", "Migrations and imports", "Rolling back")
**Who:** agent, with two steps for the owner

## Goal
Every push to `main` that passes CI goes live by itself: migrations first, then the new version of the app. A bad version never gets traffic if it can't answer a health check, and going back to the previous version is one button on GitHub.

## Read first
- Completion notes of 1I, 3H, 3I, 4A, 4B, 4C and 4L
- `.github/workflows/ci.yml`, `Makefile`, `Dockerfile`, `infra/`
- plan/CONVENTIONS.md, "Deploys". Its rules apply from this commit on.

## How it works
- The `deploy` job is part of `ci.yml` and needs every other job, so nothing is deployed that CI hasn't passed. It only runs for `main`, never for pull requests.
- **GitHub signs in to AWS without a stored key,** through OIDC and the role from 4L. The role only trusts jobs that use the GitHub environment `production`.
- **The repository is public, so its logs are too.** Mask the database address, and send the output of AWS commands that print settings to `/dev/null`.
- **What is live decides what to deploy.** The job compares the commit with the one that is live, not with the previous push. A change is then never skipped because an earlier run failed or was replaced, and commits that only touch `plan/` or `content/` don't release a new version.

## Steps
1. **Owner,** on GitHub, under Settings → Environments: create `production`, and allow deployments only from the branch `main`. Add two environment *variables* (not secrets): `AWS_DEPLOY_ROLE`, the role's address that Terraform prints, and `VITE_HONEYCOMB_API_KEY`, the `browser-prod` key from 4C. It ends up in the public JavaScript anyway.
2. Add the `deploy` job to `ci.yml`:
   - `needs:` all the other jobs, `if: github.ref == 'refs/heads/main' && github.event_name != 'pull_request'`, `runs-on: ubuntu-24.04-arm` (the image is for ARM), `environment: production`, `permissions:` `contents: read` and `id-token: write`, and `concurrency:` group `production` with `cancel-in-progress: false`, so that a deploy is never cut off halfway
   - also add `workflow_dispatch:` to the workflow, to deploy again by hand
3. Its steps, in this order:
   1. `actions/checkout@v7` with `fetch-depth: 0`, and `setup-uv` as in the backend job.
   2. `aws-actions/configure-aws-credentials@v6` with `role-to-assume: ${{ vars.AWS_DEPLOY_ROLE }}`, `aws-region: us-east-2` and `mask-aws-account-id: true`.
   3. Find out if the app changed. The live image's tag is its commit:
      ```bash
      live=$(aws lambda get-function --function-name langchain-quiz --qualifier live --query Code.ImageUri --output text)
      if git diff --quiet "${live##*:}" HEAD -- backend frontend Dockerfile .dockerignore; then ...
      ```
      An unknown commit makes `git diff` fail, which counts as changed.
   4. If it changed: `aws-actions/amazon-ecr-login@v2`, `docker/setup-buildx-action@v4` and `docker/build-push-action@v7`, with `platforms: linux/arm64`, `provenance: false`, `sbom: false`, the tag `${{ github.sha }}`, the build arguments `APP_VERSION` and `VITE_HONEYCOMB_API_KEY`, and the `gha` cache. Build before migrating, so that a failed build changes nothing. ECR's tags can't be replaced, so a second run for the same commit must skip the push if the image is already there (`aws ecr describe-images`).
   5. Migrate: read `/langchain-quiz/deploy/DATABASE_URL` with `aws ssm get-parameter --with-decryption`, mask it with `echo "::add-mask::$DATABASE_URL"`, then run `uv run alembic upgrade head`. This runs every time. Without new migrations it does nothing.
   6. If the app changed, release it:
      - `aws lambda update-function-code --image-uri ... --publish --query Version --output text` gives the new version's number
      - `aws lambda wait published-version-active --qualifier "$version"`
      - invoke that version directly with the event in `infra/health-event.json`, and stop unless its `statusCode` is 200. It has no visitors yet.
      - `aws lambda update-alias --name live --function-version "$version"`. From now on it has.
   7. `curl --fail --retry 5 --retry-all-errors https://langchain-quiz.com/api/health`.
4. Write `infra/health-event.json`: an API Gateway HTTP API event (payload format 2.0) for `GET /api/health`. Start from the example in AWS's documentation ("Create AWS Lambda proxy integrations for HTTP APIs"). Try it with `aws lambda invoke` against the version from 4L before relying on it. This wasn't tested when the file was planned.
5. Write `.github/workflows/rollback.yml`, "Roll back production": `workflow_dispatch` with an optional `version`, the same environment, role and concurrency group. Without a version it picks the highest one below the live one. It skips versions with `FAULT_INJECTION` set, which are the deliberately broken ones from game days (4J):
   ```bash
   aws lambda list-versions-by-function --function-name langchain-quiz --output json |
     jq -r --argjson live "$live" '[.Versions[] | select(.Environment.Variables.FAULT_INJECTION == null) | .Version | select(. != "$LATEST") | tonumber | select(. < $live)] | max'
   ```
   It only moves the alias, so it takes seconds. It doesn't undo migrations, which is why those must work with the old code too (plan/CONVENTIONS.md, "Deploys").
6. Check both workflows with `docker run --rm -v "$PWD":/repo -w /repo rhysd/actionlint:latest`.
7. Write `docs/runbooks/roll-back.md`: how to do it on GitHub (also from a phone), the AWS command that does the same, and that the next push to `main` deploys the newest code again, so the fix must be in it.
8. Like 1I, this task commits before its last checks. Ask the owner whether to push. Fix problems in commits named `4D: Fix the deploy`, staged by the owner as always.

## Out of scope
- Importing the questions (4E), markers in Honeycomb (4I)
- Alerts (4H). Until then, nobody is told when the site breaks.

## Done when
- `make check` passes, and actionlint reports nothing.
- After a push, the owner sees all jobs pass on GitHub, and the `service.version` of new traces in Honeycomb's `production` environment is the pushed commit.
- A push that changes only `plan/` runs the job but releases no new version.
- "Roll back production" puts the previous version live within a minute, and running the deploy again by hand brings the new one back.
- The log of a deploy shows no database address, no key and no account number.

## Completion notes
_Not started._
