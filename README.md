# ShopCart DevSecOps

A small e-commerce web application secured across its whole life cycle, from the source code to detection in production. The application has real vulnerabilities on purpose. The goal of the project is the security built around it: an automated pipeline that rejects insecure code, a hardened Kubernetes deployment, managed secrets, dynamic testing, and attack detection with a tested incident response.

ING-5 S-SSIR-D, TEK-UP University, 2026 - 2027.

!\[ShopCart storefront](docs/screenshot.png)

## The application

ShopCart is a gaming gear shop. It is deliberately small so the security work stays readable.

|Part|Technology|
|-|-|
|Backend|Python 3.12, Flask, gunicorn|
|Database|PostgreSQL|
|Authentication|JWT (HS256), two roles: customer and admin|
|Container|Multi-stage image on `python:3.12-slim`, runs as a non-root user|

## Security controls

### CI pipeline

The pipeline (`.github/workflows/ci.yml`) runs on every pull request and fails the build on a serious finding, following a written policy in `docs/security-policy.md`.

|Job|Tool|Fails the build when|
|-|-|-|
|`secrets`|Gitleaks|A secret is found anywhere in the history|
|`sast`|Semgrep (community rules + 3 custom rules)|An ERROR-level finding|
|`dependencies`|Trivy|A HIGH or CRITICAL CVE that has a fix|
|`iac`|Checkov|A manifest check fails without a documented exception|
|`image`|Trivy + `docker inspect`|A fixable CRITICAL CVE, an embedded secret, or a root user|
|`deploy-and-dast`|OWASP ZAP|An authenticated scan of the running app raises a High alert (runs on `main`)|

### Runtime hardening

The application runs on a local Kubernetes cluster (`kind`). The `k8s/` manifests enforce:

* Pod Security Admission set to `restricted`, so an unsafe pod is refused at deployment.
* A security context with no root, a read-only filesystem, no Linux capabilities, and resource limits.
* RBAC with least privilege: the app has no Kubernetes API token, and the deploy account cannot read secrets.
* Network policies that deny all traffic first, then allow only the flows the app needs.

### Secrets

All secrets (JWT signing key, database password, admin password) are generated at deploy time and stored only in a Kubernetes Secret. None is written in the code or the image. `scripts/rotate-jwt.sh` rotates the signing key and invalidates every token signed with the old one.

### Observability and response

The application writes structured JSON logs with a request id, exposes security metrics on `/metrics`, and a detector (`observability/detect.py`) raises alerts on attack patterns. The incident response plan is in `docs/incident-response.md`.

## Initial vulnerabilities

Five flaws were added on purpose, documented before fixing, and all remediated. Details are in `docs/flaws.md`.

|ID|Weakness|OWASP Top 10:2025|Status|
|-|-|-|-|
|F1|SQL injection|A05 Injection|Fixed|
|F2|Reflected XSS|A05 Injection|Fixed|
|F3|IDOR on orders|A01 Broken Access Control|Fixed|
|F4|Hardcoded JWT signing key|A04 Cryptographic Failures|Fixed|
|F5|Vulnerable dependencies|A03 Software Supply Chain Failures|Fixed|

## Repository layout

```
app/                 Flask application, observability, Dockerfile
k8s/                 kind cluster, namespace, RBAC, database, app, network policies
scripts/             deploy, create secrets, rotate key, ZAP scan
observability/       log detector and attack replay
.github/workflows/   CI pipeline
.semgrep/            custom SAST rules
zap/                 ZAP scan plan and API description
docs/                flaws, threat model, security policy, secrets, incident response, post-mortem, evidence
```

## Running it

Requirements: Docker, `kind`, `kubectl`, and `jq`.

```bash
bash scripts/deploy.sh
```

This builds the image, loads it into the cluster, creates the secrets, applies every manifest, and waits until the app answers on its health endpoint. The shop is then available at `http://localhost:8080`.

To run the dynamic scan against the deployed app:

```bash
bash scripts/zap-scan.sh
```

## Team

|Part|Member|Scope|
|-|-|-|
|A|Mohamed Ali Kaabi|Application, flaws, CI pipeline, fixes|
|B|Khouloud Aljane|Kubernetes hardening|
|C|Mohamed Aziz Mettichi|Secrets management, dynamic testing|
|D|Ayoub Kouas|Observability, detection, incident response|



