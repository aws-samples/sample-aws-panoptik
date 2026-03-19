<div align="center">
  <img src="github-header.png" alt="AWS PanOpTik" width="400">
</div>

# AWS Panoptik

> **Disclaimer:** This is sample code for demonstration and educational purposes only. It is not intended for use in a production environment. You should thoroughly review, test, and modify this code to meet your specific requirements before any production deployment. Use at your own risk.

**Your AWS account has thousands of resources scattered across dozens of services and regions. That's a lot of tabs to keep open.**

Panoptik (pan-OP-tik, "the all-seeing") is a monitoring dashboard that puts your entire AWS footprint on a single screen. World map with heat-map overlays, click-to-drill-down resource explorer, dependency graphs that actually make sense, and unified panels for cost, logs, security, and compliance -- all in one place.

No more tab-juggling between 14 AWS consoles. No more "wait, which region was that in?" No more surprise bills from resources you forgot about three sprints ago.

<div align="center">
  <img src="demo.gif" alt="AWS PanOpTik" width="auto">
</div>

## Features

### Dashboard and Map
- Interactive world map with heat-map visualization by region
- Region drill-down with resource counts, alarms, and service cards
- Time Travel -- 30-day slider with play/pause and speed control
- Resizable panels and fullscreen mode

### Resource Detail Panel
- **Metrics** -- CloudWatch metrics for 14+ resource types (ECS, Lambda, RDS, OpenSearch, EC2, S3, DynamoDB, CloudFront, EFS, and more)
- **Logs** -- CloudWatch log viewer with severity filtering (ERROR/WARN/INFO), deduplication, and time range selector
- **AI Analysis** -- Claude Sonnet 4.6 via Amazon Bedrock for log root cause analysis
- **Cost** -- Service-level cost breakdown with 30-day trend charts (20+ service mappings)
- **Security** -- Security Hub findings, encryption status, public access checks, IAM roles, security groups
- **Dependencies** -- Cytoscape.js graph with VPC compound nodes and ELK hierarchical layout
- **Blast Radius** -- Downstream impact analysis with criticality scoring and severity ranking
- **Network Path** -- VPC, Subnet, Security Group, and Resource hierarchy tracing
- **History** -- AWS Config history with diff view
- **Drift** -- CloudFormation drift detection with red/green diff highlighting

### Security Dashboard
- Security Hub and GuardDuty findings aggregation
- Severity, source, region, and status filters with pagination
- Security heatmap overlay on map

### Compliance Dashboard
- AWS Security Hub managed compliance standards (CIS, PCI-DSS, AWS Foundational)
- Per-standard pass/fail rates with category breakdown
- CSV export

### Containers
- ECS cluster, service, and task hierarchy navigation
- Container logs with AI analysis
- Service-level and task-level log viewing

### Log Intelligence
- Severity filters, deduplication, and summary panel
- Manual AI analysis via Amazon Bedrock

### Additional Pages
- **DR Readiness** -- Scorecard with gap analysis
- **Capacity** -- Planning alerts and utilization tracking
- **FinOps** -- Rightsizing recommendations with potential savings
- **Incidents** -- Correlation with AI root cause analysis
- **Network Topology** -- VPC grouping and resource mapping

### Container Security
- Drop ALL Linux capabilities
- Read-only root filesystem
- Non-root user (uid 1001)
- ECS Exec disabled
- Least-privilege IAM (82 actions, audited)

## Prerequisites

### AWS Services Required

- **AWS Config** -- Must be enabled in each region you want to monitor. AWS Config records resource inventory and configuration changes.
  > **Cost Warning:** AWS Config charges per configuration item recorded. Enabling it across all regions on accounts with many resources can incur significant costs. Start with a few key regions and expand as needed.

- **AWS Security Hub** -- Required for the Security tab. Aggregates security findings from Config rules, GuardDuty, Inspector, etc.

- **AWS Compute Optimizer** -- Required for FinOps recommendations. Provides rightsizing recommendations for EC2, EBS, Lambda, and ECS.

- **Amazon Cognito** -- User authentication. A Cognito User Pool is provisioned by the CloudFormation stack.

### Local Development Requirements

- Node.js 20+
- Python 3.12+
- Docker and Docker Compose (for Redis)
- AWS CLI configured with credentials

## Architecture

```
CloudFront (WAF) --> S3 (Vite+React SPA)
        |
        v HTTPS
ALB --> ECS Fargate (FastAPI + uvicorn)
        |
   +---------+---------+
   |         |         |
 Redis    DynamoDB   Background Workers (APScheduler)
(cache)   (config)         |
              +------------+------------+
              |            |            |
         AWS Config   Cost Explorer  CloudWatch/Security Hub
         (via boto3 + STS AssumeRole)
```

## Local Development

```bash
# Start Redis
docker compose up -d

# Backend (FastAPI on :8000)
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn src.main:app --reload

# Frontend (Vite on :5173)
cd frontend
npm install
npm run dev
```

## Verification

```bash
# Backend
cd backend && source .venv/bin/activate
ruff check src/
mypy src/
pytest -q

# Frontend
cd frontend
npm run typecheck
npm run test -- --run
npm run build
```

## Deployment

| Script | When | What |
|--------|------|------|
| `scripts/deploy.sh <env>` | Full deploy | Infrastructure + backend + frontend |
| `scripts/deploy-frontend.sh <env>` | Frontend only | Build + S3 + CloudFront invalidation |
| `scripts/deploy-backend.sh <env>` | Backend only | Docker build + ECR + ECS update (updates CFN ImageTag parameter) |

Supported environments: `dev`, `staging`, `prod`.

## Tech Stack

- **Frontend:** Vite + React 19 + TypeScript + shadcn/ui + Tailwind CSS v4
- **Map:** MapLibre GL JS
- **Graph:** Cytoscape.js + ELK.js
- **Charts:** Recharts
- **Tables:** TanStack Table (headless, virtualized)
- **Server State:** TanStack Query v5
- **Client State:** Zustand v5
- **Animations:** Motion (Framer Motion)
- **AI:** Claude Sonnet 4.6 via Amazon Bedrock
- **Backend:** Python 3.12 + FastAPI + boto3
- **Cache:** Redis (ElastiCache in production)
- **IaC:** CloudFormation (nested stacks)
- **Auth:** Cognito + IAM Identity Center (SSO)

## Security

See [CONTRIBUTING](CONTRIBUTING.md#security-issue-notifications) for more information.

## License

This library is licensed under the MIT-0 License. See the LICENSE file.
