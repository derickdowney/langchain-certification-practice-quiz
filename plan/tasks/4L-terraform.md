# 4L: The AWS setup, in Terraform

**Needs:** 4B, 4C, 4M
**Implements:** plan/spec/architecture.md ("Hosting")
**Who:** agent, with several steps for the owner

## Goal
Everything the site needs in AWS is written down in `infra/` and created from there. When this is done, https://langchain-quiz.com runs the image from 4B, and GitHub has a role it can use to deploy (4D). Nothing is set up by clicking in the AWS console.

## Read first
- Completion notes of 4B, 4C and 4M
- plan/spec/architecture.md, "Hosting"
- plan/CONVENTIONS.md, "Secrets"

## Before you start
- `brew install hashicorp/tap/terraform` (1.17 when this was written). Homebrew's own `terraform` formula isn't kept up to date.
- The owner signs in with `aws login --profile langchain-quiz`, in their own terminal. If Terraform can't use that profile, add a second one whose `credential_process` is `aws configure export-credentials --profile langchain-quiz --format process`, as AWS's documentation suggests.
- **Never run `terraform apply` or `destroy` without showing the owner the plan and getting a yes.** These commands change real things that cost money.

## What to create, in `us-east-1`
A setup like this passed `terraform validate` with AWS provider 6.75 when this file was written. It has never been applied.

| Part | Settings that matter |
|---|---|
| **State** | An S3 bucket, `langchain-quiz-tfstate-<account id>`, made once with the AWS CLI: versioned, encrypted, no public access. The backend uses `use_lockfile = true`, so no DynamoDB table is needed |
| **ECR** | Repository `langchain-quiz` with immutable tags. Keep the last 10 images: a Lambda version stops working once its image is gone, so this is also how far back a rollback can go. A repository policy lets `lambda.amazonaws.com` pull |
| **Logs** | The group `/aws/lambda/langchain-quiz`, kept 30 days. Create it before the function, or Lambda makes one that never expires |
| **App role** | `AWSLambdaBasicExecutionRole`, plus `ssm:GetParametersByPath` on `/langchain-quiz/production` and what's below it, nothing else |
| **Lambda** | `langchain-quiz`: an image, `arm64`, 1024 MB, a 29-second timeout (API Gateway stops at 30), `publish = true`. Environment: `PARAMETER_STORE_PATH=/langchain-quiz/production/` and `OTEL_EXPORTER_OTLP_ENDPOINT=https://api.honeycomb.io` |
| **Alias** | `live`, which points at one published version. Deploys and rollbacks only move this alias |
| **API Gateway** | An HTTP API with one `$default` route to the **alias**, payload format 2.0. Its own `execute-api` address is turned off. The `$default` stage allows 20 requests a second and bursts of 40, which keeps costs bounded. Beyond that, visitors get a `429`. No access log, because it would hold IP addresses |
| **Permission** | API Gateway may invoke the function, with `qualifier` set to the alias |
| **Domain** | A Route 53 zone, a certificate checked through DNS, the API's custom domain, and an `A` alias record. The domain is the variable `domain`, default `langchain-quiz.com`, and appears nowhere else |
| **GitHub** | The OIDC provider `https://token.actions.githubusercontent.com`, audience `sts.amazonaws.com`, no thumbprint. A role, `langchain-quiz-deploy` |
| **Deploy role may** | push to this ECR repository; read, update, publish and invoke this function and move its alias; `ssm:GetParameter` on `/langchain-quiz/deploy/*`. It can't read the app's secrets or change anything else |

Two settings are easy to get wrong:
- **Deploys change the image and the alias outside Terraform.** Add `lifecycle { ignore_changes = [image_uri] }` to the function and `ignore_changes = [function_version]` to the alias. Otherwise the next `apply` would put back an old version of the site.
- **The role's trust rule must match GitHub's subject exactly.** Repositories created after July 15, 2026 use a new format that includes ID numbers, and this repository's first commit is from December 2026. Most examples online show the old one. Expect `repo:<owner>@<owner id>/<repo>@<repo id>:environment:production`. GitHub's public API shows both IDs and the creation date: `curl -s https://api.github.com/repos/<owner>/<repo>`. Use `StringEquals`, with no wildcard.

## Steps
1. Write `infra/` (`main.tf`, or one file per part), and add `.terraform/` and `*.tfplan` to `.gitignore`. Commit `.terraform.lock.hcl`. Add Makefile targets `infra-init`, `infra-plan` and `infra-apply`, which work out the bucket's name from `aws sts get-caller-identity`, so that the account number isn't in the public repository.
2. Create the state bucket, with the owner's yes.
3. **First apply: only the ECR repository and the DNS zone** (`-target`). The rest can't work yet: Lambda needs an image that exists, and the certificate needs a working domain.
4. **Owner:** at Network Solutions, where the domain is registered, replace the name servers with the four that Terraform prints. Only the name servers change. The registration stays there. It can take a day: `dig +short NS langchain-quiz.com` shows when it's done.
5. Build and push the first image from the Mac. Its tag is the full commit SHA, which 4D relies on:
   ```bash
   docker buildx build --platform linux/arm64 --provenance=false --sbom=false --push --build-arg APP_VERSION=<sha> -t <repository url>:<sha> .
   ```
   Without the two `false` options, Docker adds extra records to the image and Lambda refuses it.
6. Run the migrations on Neon once, reading the direct address inside the command, as in 4C step 12. Otherwise the API has no tables until 4D.
7. **Second apply: everything.** Waiting for the certificate can take several minutes.
8. Write `infra/README.md`: what is here, how to plan and apply, that secrets never go in these files because they would end up in the state, and how to take it all down.
9. In plan/CONVENTIONS.md, add the three `make` commands.

## Out of scope
- Deploying from GitHub (4D), importing the questions (4E)
- `www.langchain-quiz.com`. Add it if someone asks.
- A CDN, a firewall, or anything in plan/spec/ecs-fargate.md

## Done when
- `terraform fmt -check` and `terraform validate` pass. `make infra-plan` reports no changes after the last apply.
- https://langchain-quiz.com shows the app with a valid certificate. The questions are missing until 4E, so the page says they couldn't be loaded.
- `curl -s https://langchain-quiz.com/api/health` answers `{"status":"ok","database":"ok"}`, also after 10 minutes without visits, when both Lambda and Neon have to start. Note how long that took.
- `curl -s --compressed -o /dev/null -D - https://langchain-quiz.com/` shows `content-encoding`. This is the first real test of the Lambda Web Adapter.
- The request from the health check is in Honeycomb's `production` environment within a few seconds, without another request after it. That shows 4M's flushing works. The owner looks, unless the Honeycomb tools are connected.
- The CloudWatch logs show no errors and no IP addresses.
- `git grep` finds neither the account number nor a secret in `infra/`.

## Completion notes
_Not started._
