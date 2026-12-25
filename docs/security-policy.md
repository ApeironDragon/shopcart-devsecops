# Blocking policy

The pipeline's security stage breaks the build according to these rules. Every
threshold is justified; an arbitrary one would be penalized.

| Check | Tool | Build breaks when | Why this threshold |
| --- | --- | --- | --- |
| Source code | Semgrep | Any ERROR finding | ERROR rules are high-confidence injection or crypto issues (F1, F2, F4). WARNING is reported but not blocking, to avoid alert fatigue. |
| Dependencies | Trivy fs | HIGH or CRITICAL with a fix available | The fix is a version bump, so it is cheap. Unfixed CVEs cannot be acted on; they are tracked, not blocking. |
| Container image | Trivy image | CRITICAL with a fix, or an embedded secret | Base-image OS CVEs are many and mostly unreachable; a fixable CRITICAL means we rebuild on a newer base. |
| Image runs as root | docker inspect | Image User is empty, root, or 0 | Requirement 4.1: the container must not run as root. |
| Secrets | Gitleaks | Any finding, anywhere in history | A leaked secret is exploitable immediately and cannot be "accepted". Zero tolerance. |
| Deployment files | Checkov | Any failed check without a written exception | Manifest misconfigurations are cheap to fix and directly reachable. |

## Exceptions

- **Trivy:** add the CVE to `.trivyignore.yaml` with a reason, owner, and an `expired_at` date (30 days max). After that date it blocks again.
- **Checkov:** a `checkov.io/skip` annotation on the resource, with a reason. The k8s manifests carry 7 documented exceptions (image digest pinning, pull policy, and env-var secrets), each accepted for a local lab.
- **Secrets:** no exception, ever.
