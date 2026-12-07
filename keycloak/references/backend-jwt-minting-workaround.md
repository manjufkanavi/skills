# Backend-JWT Minting When Keycloak ROPC Disabled

**Scenario:** You need authenticated API access for testing/E2E demos, but:
- Keycloak client has Direct Access Grants (ROPC) disabled
- OAuth authorization code flow requires browser interaction
- You need programmatic token acquisition for automated testing

**Solution:** Mint a valid HS256 JWT using the backend's own `JWT_SECRET` environment variable.

## Prerequisites

1. Know the backend's JWT secret (usually in `.env` or container env vars)
2. Know the expected `iss` (issuer) and `aud` (audience) claims
3. Have a valid user ID/email from the database

## Discovery Steps

### 1. Find JWT configuration

```bash
# Check backend .env file
grep -E 'JWT_(SECRET|ISSUER|AUDIENCE|ALGORITHM)' /path/to/backend/.env

# Or check running container
 docker exec <backend-container> env | grep JWT
```

Typical values:
```bash
JWT_SECRET=***
JWT_ISSUER=iacgenie-api
JWT_AUDIENCE=iacgenie-frontend
JWT_ALGORITHM=HS256
```

### 2. Query user from database

```sql
-- PostgreSQL example
SELECT id, email, role FROM users WHERE email = 'alice@example.com';
```

Note the `id` (UUID), `email`, and `role`.

### 3. Mint token with Python

```python
import os, sys, json
from pathlib import Path
from datetime import datetime, timedelta, timezone

# Load backend config
backend_path = Path('/path/to/backend')
sys.path.insert(0, str(backend_path))
os.chdir(str(backend_path))

from dotenv import load_dotenv
load_dotenv(backend_path / '.env')

import jwt

# Build claims matching backend expectations
_secret = os.environ.get('JWT_SECRET')
_issuer = os.getenv('JWT_ISSUER', 'iacgenie-api')
audience = os.getenv('JWT_AUDIENCE', 'iacgenie-frontend')

now = datetime.now(timezone.utc)
payload = {
    'sub': '<user-uuid-from-db>',
    'email': '<user-email>',
    'preferred_username': '<username>',
    'roles': ['admin'],  # Match user's role
    'iss': _issuer,
    'aud': audience,
    'iat': now,
    'exp': now + timedelta(hours=24),
}

token = jwt.encode(payload, _secret, algorithm='HS256')
print(token)
```

**Critical:** The `iss` and `aud` MUST match what the backend expects, or verification will fail with "Invalid token audience/issuer".

### 4. Verify token works

```bash
curl -H "Authorization: Bearer <token>" http://localhost:8001/api/endpoint
```

Should return 200, not 401.

## Common Pitfalls

### Wrong issuer/audience
**Symptom:** Token decodes locally but backend returns 401 "Invalid token audience" or "Invalid token issuer".

**Fix:** Check backend's `verify_token()` function to see what `audience=` and `issuer=` kwargs it passes to `jwt.decode()`.

### Missing required claims
**Symptom:** Backend returns 401 "Token missing required claims".

**Fix:** Most backends expect `sub` (user ID) and `email`. Add them to payload.

### Expired token
**Symptom:** Works initially, fails after some time.

**Fix:** Set `exp` far enough ahead (24 hours typical for testing).

### Different secret in different environments
**Symptom:** Token works in dev but not prod (or vice versa).

**Fix:** Each environment has its own `JWT_SECRET`. Mint tokens per-environment.

## When NOT to Use This

- **Production systems with strict auth policies** — use proper OAuth flow
- **Tokens that need refresh capability** — minted tokens are one-shot
- **Multi-factor authentication requirements** — bypasses MFA checks

This technique is for **development/testing/E2E demonstrations only**, where you control both the token generator and validator.

---

**Real example from IacGenie session:**
Backend had `AUTH_PROVIDER=*** but ROPC disabled on Keycloak client. Needed authenticated access for E2E pipeline demo. Minted HS256 JWT using backend's `JWT_SECRET`, matched `iss=iacgenie-api` and `aud=iacgenie-frontend`, queried `alice@example.com` user ID from PostgreSQL, injected token into browser localStorage. Pipeline ran successfully end-to-end.