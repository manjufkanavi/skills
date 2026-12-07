# Vite Proxy Configuration Pitfalls

## Problem: API Calls Return 404/403 Due to Port Mismatch

### Symptom
Frontend makes requests to `/api/*` which should proxy to backend, but you see:
- `GET http://localhost:5173/api/projects → 404 Not Found`
- `POST http://localhost:5173/api/projects → 403 Forbidden`
- Browser console shows CORS errors or connection refused

### Root Cause
Vite dev server proxies `/api/*` to a DIFFERENT PORT than where backend actually runs.

Example mismatch:
```typescript
// vite.config.ts
server: {
  proxy: {
    '/api': {
      target: 'http://localhost:8000',  // ❌ Wrong port
      changeOrigin: true,
    }
  }
}
```

But backend runs on port **8001** (due to conflict with other services like Qwen 4/Splash on 8000).

### Diagnosis Steps

1. **Check backend port**:
   ```bash
   curl -sS http://localhost:<PORT>/api/health
   # Should return {"status":"ok"}
   ```

2. **Check Vite proxy config**:
   ```bash
   grep -A 5 "proxy:" platform/frontend/vite.config.ts
   # Look for target: 'http://localhost:<PROXY_PORT>'
   ```

3. **Compare ports** — if they don't match, that's the bug.

4. **Test direct backend call** (bypassing proxy):
   ```bash
   TOKEN=*** -sS http://localhost:<BACKEND_PORT>/api/auth/token/verify \
     -H 'Content-Type: application/json' \
     -d '{"token":"YOUR_JWT_HERE"}' | jq -r '.data.user.uid')
   
   curl -sS http://localhost:<BACKEND_PORT>/api/projects \
     -H "Authorization: Bearer $TOKEN"
   # If this works but /api/projects via frontend fails → proxy issue
   ```

### Fix

Update `vite.config.ts` to match actual backend port:

```typescript
server: {
  port: 5173,
  host: true,
  proxy: {
    '/api': {
      target: 'http://localhost:8001',  // ✅ Match backend port
      changeOrigin: true,
      secure: false,
      ws: true,  // Enable WebSocket proxying if needed
    }
  }
}
```

Then restart Vite dev server:
```bash
# Kill existing process
lsof -ti :5173 | xargs kill -9

# Restart
npm run dev
```

### Prevention Strategies

#### 1. Use Environment Variables for Ports
Avoid hardcoding ports in multiple places:

```typescript
// vite.config.ts
const BACKEND_PORT = process.env.BACKEND_PORT || '8001';

server: {
  proxy: {
    '/api': {
      target: `http://localhost:${BACKEND_PORT}`,
      changeOrigin: true,
    }
  }
}
```

```bash
# .env.local
BACKEND_PORT=8001
```

#### 2. Document Port Assignments
Maintain a `docs/ports.md` or README section:

```markdown
## Service Ports
- Backend API: 8001 (changed from 8000 due to Qwen 4 conflict)
- Frontend Dev Server: 5173
- PostgreSQL: 5432
- Redis: 6379
- Keycloak: 8083
```

#### 3. Add Startup Validation Script
Create `scripts/check-proxy-config.sh`:

```bash
#!/bin/bash
BACKEND_PORT=${BACKEND_PORT:-8001}
FRONTEND_PROXY_TARGET=$(grep -o "target: 'http://localhost:[0-9]*'" platform/frontend/vite.config.ts | grep -o '[0-9]*')

if [ "$BACKEND_PORT" != "$FRONTEND_PROXY_TARGET" ]; then
  echo "⚠️  WARNING: Backend port ($BACKEND_PORT) ≠ Vite proxy target ($FRONTEND_PROXY_TARGET)"
  echo "   All API calls will fail with 404/403"
  exit 1
fi

echo "✓ Proxy configuration valid"
```

Add to pre-start hook or CI pipeline.

#### 4. Use Docker Compose with Named Networks
Instead of port mapping, use service names:

```yaml
# docker-compose.yml
services:
  backend:
    ports:
      - "8001:8000"
  frontend:
    depends_on: [backend]
    environment:
      - VITE_API_BASE=http://backend:8000  # Internal Docker network
```

This eliminates port collision issues entirely in containerized environments.

### Related Issues

- **CORS errors after fixing proxy**: Backend may reject requests from `localhost:5173`. Update backend CORS config to allow frontend origin.
- **WebSocket connections fail**: Ensure `ws: true` is set in proxy config AND backend supports WebSockets.
- **Static assets 404**: If serving built frontend from backend, ensure static file middleware is configured correctly.

### When This Happens Most Often

- Multiple developers sharing same machine with different service assignments
- Changing backend port without updating frontend config
- Running multiple instances of same platform (dev/staging/prod) on one host
- Conflicts with other tools occupying default ports (Qwen 4, Splash, Jupyter, etc.)

### Quick Diagnostic Checklist

- [ ] Backend responds on expected port (`curl http://localhost:X/api/health`)
- [ ] Vite proxy target matches backend port
- [ ] No firewall blocking localhost connections
- [ ] Backend CORS allows frontend origin
- [ ] Authentication token valid and not expired
- [ ] Database seeded with test data (if expecting records)