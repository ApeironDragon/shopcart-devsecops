# Threat model (STRIDE)

## Scope and data flow

Browser/attacker -> (HTTP, NodePort 8080) -> shopcart-app pods -> (TCP 5432) -> postgres.
Trust boundaries: Internet -> cluster, app -> database, CI -> registry -> cluster.

## Assets
Customer PII (emails, addresses), orders, product prices, password hashes,
JWT signing key, database password, the CI pipeline.

## STRIDE analysis

| STRIDE | Threat on ShopCart | Entry point | Flaw | OWASP 2025 | Control that answers it |
| --- | --- | --- | --- | --- | --- |
| Spoofing | Forge an admin token with the leaked signing key | any Bearer route | F4 | A04 Cryptographic Failures | key from K8s Secret + rotation; Gitleaks in CI |
| Spoofing | Brute-force a password | /api/login | - | A07 Authentication Failures | login_failed detection rule |
| Tampering | Inject SQL through product search | /api/products, /search | F1 | A05 Injection | parameterized queries; Semgrep; ZAP |
| Repudiation | Attacker denies actions, no trace | all routes | - | A09 Logging & Alerting Failures | JSON logs with request_id and user |
| Information disclosure | Read other customers' orders and addresses | /api/orders/{id} | F3 | A01 Broken Access Control | ownership check; ZAP; authz tests |
| Information disclosure | Steal a session token via script injection | /search | F2 | A05 Injection | output escaping + CSP; ZAP |
| Denial of service | Flood login or search | /api/login | - | A02 Security Misconfiguration | resource limits (B); detection (D) |
| Elevation of privilege | Register with role=admin | /api/register (legacy) | - | A01 Broken Access Control | role forced server-side |
| Elevation of privilege | Compromised pod pivots to DB or API server | pods | - | A02 Security Misconfiguration | NetworkPolicy, no SA token, PodSecurity |
| Supply chain | Vulnerable dependency ships a known CVE | requirements.txt | F5 | A03 Software Supply Chain Failures | Trivy in CI; pinned patched versions |
