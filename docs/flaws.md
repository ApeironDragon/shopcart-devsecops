# ShopCart - initial flaws

Five deliberate flaws, documented before fixing. Each was exploited on our own
instance at http://localhost:8080. Screenshots are in docs/evidence/.

| ID | Where | Cause | Impact | OWASP Top 10:2025 | Fix (PR link) |
| --- | --- | --- | --- | --- | --- |
| F1 | `products()` in `app.py` | User input pasted into the SQL query with an f-string | Whole database readable, including password hashes, through the product search | A05 Injection | |
| F2 | `search()` in `app.py` | User input pasted into the HTML response unescaped | Attacker's script runs in the victim's browser (session/token theft) | A05 Injection | |
| F3 | `get_order()` in `app.py` | No check that the order belongs to the caller | Any customer reads other customers' orders and shipping details via /order/<id> | A01 Broken Access Control | |
| F4 | `JWT_SECRET` in `app.py` | Signing key hardcoded in the source | Anyone with the code forges a token for any user or role (full auth bypass) | A04 Cryptographic Failures | |
| F5 | `requirements.txt` | Outdated Flask, Werkzeug, gunicorn | 10 CVEs (1 CRITICAL: CVE-2026-102268 PyJWT auth bypass; HIGH: CVE-2024-1135 gunicorn smuggling, CVE-2023-25577 Werkzeug) | A03 Software Supply Chain Failures | |

## Exploit evidence

- **F1:** `GET /api/products?q=x' UNION SELECT id, username, password_hash, 0 FROM users-- ` returns all users and their pbkdf2 hashes.
- **F2:** `/search?q=<script>alert(document.domain)</script>` runs the script in the browser.
- **F3:** logged in as alice, opening `/order/2` (bob's) returns his address and email.
- **F4:** a JWT signed with the hardcoded key grants `/api/admin/users` with no account.
- **F5:** `trivy fs` on `app/` lists HIGH/CRITICAL CVEs in the pinned versions.
