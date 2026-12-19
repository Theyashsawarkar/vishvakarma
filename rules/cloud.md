---
paths:
  - "**/*.tf"
  - "**/{serverless,template,samconfig}*.y*ml"
  - "**/cdk.json"
  - "**/lib/**/*-stack.{ts,js}"
  - "**/.github/workflows/*.y*ml"
  - "**/infra/**"
---

# Cloud rules (pack: cloud)

- Name the AWS account on every command (`--profile work|personal`, per the global rules) and check
  `aws sts get-caller-identity` before anything that creates, changes or deletes.
- Least privilege: IAM policies scoped to the resources and actions used; no `*:*`; no long-lived
  access keys (SSO, roles, OIDC for CI).
- S3: block public access unless it's a site behind CloudFront with origin access control; encryption
  on; versioning for anything that matters.
- Everything as code (Terraform, CDK, SAM); plan/diff before apply; never change prod by hand without
  writing it back to code.
- Secrets in Secrets Manager or SSM Parameter Store (SecureString), never in code, state or CI logs.
- Tags for owner and project; budgets and alarms on new spend.
- CI deploys from main only after tests pass; preview before live for sites (the house rule).
