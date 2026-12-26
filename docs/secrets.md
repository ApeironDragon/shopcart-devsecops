# Secrets management

All secrets are generated at deploy time and live only in the Kubernetes Secret
`shopcart-secrets`. None is written to a file, the code, or the image.

| Secret | Used for | Stored in | How to replace it |
| --- | --- | --- | --- |
| JWT_SECRET | signing login tokens | Kubernetes Secret | scripts/rotate-jwt.sh (logs everyone out) |
| DB_PASSWORD | app to database | Kubernetes Secret | delete the Secret, redeploy, restart Postgres |
| ADMIN_PASSWORD | admin account seed | Kubernetes Secret | same as above |
| GITHUB_TOKEN | CI push (if used) | GitHub, auto-generated per run | expires after each job |

## The leaked key

The original app hardcoded JWT_SECRET in the source (flaw F4). That value is in
git history in the v0-vulnerable commit, so Gitleaks flags it and the pipeline's
`secrets` check stays red until history is purged. The procedure is "revoke
first, purge second": the running app already uses a new random key from the
Secret, so the leaked value is worthless; purging history is the cleanup.
