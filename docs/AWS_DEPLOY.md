# Deploying TravelMate AI on AWS

Status: written from the repo's own `docs/DEPLOYMENT.md` and the AWS services involved. **NOT RUN on AWS** (the build sandbox has no AWS account or Docker). Expect small fixes on first boot, and check current prices in the AWS Pricing Calculator before you start.

## Which option

| Option | Good for | Effort |
|---|---|---|
| **A. One EC2 server with Docker Compose** (recommended to start) | A portfolio or small launch. Uses the repo as it is (`docker-compose.prod.yml` + Caddy) | Low |
| B. ECS Fargate + RDS (PostgreSQL) + ElastiCache (Redis) | Managed databases, more scaling | High (new task definitions, load balancer, networking) |

This guide covers **A**. For B, keep the same container images and move `DATABASE_URL` and `REDIS_URL` to RDS and ElastiCache.

## Before you start (once)
1. Create an AWS account. Turn on **MFA** for the root user, then make a normal IAM user for daily work.
2. Set a **billing alarm** (Billing > Budgets) so a mistake cannot run up a bill.
3. Pick a region near your users. For India: **Asia Pacific (Mumbai) `ap-south-1`**.
4. Have a domain name (Route 53 or any registrar).

## A. EC2 step by step
1. **Launch an instance** (EC2 > Launch instance): Ubuntu 24.04 LTS, at least **2 vCPU and 4 GB RAM** (Streamlit, API, worker, Postgres and Redis share it; a 1 GB machine will run out of memory), a 30 GB gp3 disk, and a new key pair (keep the `.pem` safe, never commit it).
2. **Security group:** allow 80 and 443 from anywhere, and **22 (SSH) only from your own IP**. Open nothing else. Postgres and Redis must never be public (the compose file already keeps them private).
3. **Elastic IP:** allocate one and attach it, so the address does not change on restart.
4. **DNS:** create an `A` record for your domain pointing at the Elastic IP.
5. **Install Docker** on the server:
   ```sh
   ssh -i key.pem ubuntu@<elastic-ip>
   curl -fsSL https://get.docker.com | sudo sh
   sudo usermod -aG docker ubuntu     # log out and in again
   ```
6. **On your PC** create the production settings (never commit this file):
   ```powershell
   python scripts\generate_env.py --production
   ```
   Edit `.env.production`: `DOMAIN`, `ACME_EMAIL`, `NOMINATIM_USER_AGENT` (a real contact), `LLM_ENABLED=true`, and your own keys (`OPENAI_API_KEY`, `SERPAPI_API_KEY`). Keys go only in this file on the server, never in chat or git.
7. **Copy the project and `.env.production`** to the server (`scp` or `rsync`), then on the server:
   ```sh
   chmod 600 .env.production
   docker compose -f docker-compose.prod.yml --env-file .env.production up -d --build
   docker compose -f docker-compose.prod.yml --env-file .env.production ps
   docker compose -f docker-compose.prod.yml --env-file .env.production logs -f migrate backend worker caddy
   ```
8. Open `https://<your-domain>`. Caddy gets the HTTPS certificate by itself (ports 80 and 443 must be open and DNS must already point at the server).
9. Register, create a trip, press plan. Create an admin with `scripts/create_admin.py` if you need one.

## Backups
- `sh scripts/backup_db.sh` on a schedule (cron), then copy the file to an **S3 bucket** with private access and versioning on. Example: `aws s3 cp backups/<file>.sql.gz s3://<your-bucket>/`.
- Also turn on a daily **EBS snapshot** (Data Lifecycle Manager).
- Rehearse one restore (`scripts/restore_db.sh`) before you rely on it.

## Safety checklist
- [ ] Root account has MFA; daily work uses an IAM user
- [ ] Billing alarm set
- [ ] SSH only from your IP; only 80 and 443 open to the world
- [ ] `.env.production` is mode 600, not in git, not in any image
- [ ] OpenAI spend limit set in your OpenAI account; SerpApi plan matches your search budget
- [ ] `ENVIRONMENT=production` (the app refuses weak or default secrets)
- [ ] A backup exists off the server and a restore was tried
- [ ] Payments stay in Razorpay **test** mode (live keys are refused by the code on purpose)

## Known limits
- One frontend replica only (sessions live in Streamlit's memory; a restart signs everyone out).
- One EC2 instance is a single point of failure. Move the database to RDS if you need more.
- Updates: set `APP_VERSION`, rebuild with `up -d --build`, take a backup first (see `docs/DEPLOYMENT.md`).
