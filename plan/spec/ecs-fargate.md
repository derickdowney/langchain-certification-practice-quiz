# Moving to ECS Fargate (future)

An idea for later, with no task in the plan. The site runs on Lambda and Neon (see "Hosting" in [architecture.md](architecture.md)) because that costs about $1 a month. ECS Fargate costs about $50 a month, but it is a common way for companies to run web apps on AWS, so the owner may want the experience.

## What it would look like

```
Browser ─► Route 53 ─► Application Load Balancer ─► ECS Fargate ─► RDS for PostgreSQL
                       (HTTPS, ACM certificate)     (React + API)  (private network)
```

| Part | Today | On ECS |
|---|---|---|
| App | Lambda | ECS Fargate, running the same container image |
| Front door | API Gateway | Application Load Balancer |
| Database | Neon | RDS for PostgreSQL, in private subnets |
| Network | None to manage | A VPC, with security groups as the firewall |

Route 53, ECR, Parameter Store, Terraform and deploys through GitHub's OIDC stay the same.

## Cost
`us-east-1` list prices, December 2026, for one small container that is always on:

| Item | Per month |
|---|---|
| Load balancer | $16.43, plus a little for traffic |
| Database: `db.t4g.micro`, one zone, 20 GB | $13.98 |
| Public IPv4 addresses: 2 for the load balancer, 1 for the container | $10.95 |
| Container: 0.25 vCPU and 512 MB, ARM | $7.21 |
| DNS, images and logs | $1–2 |
| **Total** | **about $50** |

Leave out a NAT gateway, which many tutorials include: it adds about $33 a month. Run the container in a public subnet instead, with a security group that accepts traffic only from the load balancer.

## What would have to change
- **Health check:** `/api/health` returns 503 when the database is down. If ECS used it, a database outage would make ECS keep replacing healthy containers. ECS needs a second check that doesn't touch the database.
- **Migrations and question imports:** GitHub Actions can't reach a private database, so both would run as one-off ECS tasks.
- **Data:** users and their history would have to move from Neon to RDS.
- **What goes away:** the slow first visit, and Neon's monthly limit on database hours.

## Ways to get there
- **For a day, as practice:** create it with Terraform next to the live site, try it out, then run `terraform destroy`. A full day costs under $2. The live site isn't touched.
- **For good,** if the site outgrows the free limits or the budget allows it.

Avoid AWS App Runner, which older guides recommend for apps like this. It closed to new customers in April 2026.
