# Docker Compose Local Development — Build Context Alignment

## Symptom

Container crashes on startup with:
```
python: can't open file '/app/main.py': [Errno 2] No such file or directory
```

**Root cause:** The Dockerfile's build context and COPY paths are misaligned with the actual directory structure. When using multi-stage builds, each stage's `COPY . /app` copies from the build context (not the stage's WORKDIR), and the CMD must match the actual file location in the container.

## Diagnosis

```bash
# Check what files are actually in the container
docker exec <container> ls -la /app/ 2>/dev/null

# Check the Dockerfile's COPY and CMD
cat /path/to/Dockerfile | grep -E 'COPY|CMD|WORKDIR'

# Check the build context
docker compose config --format json | grep -A5 'build:'
```

## Fix options (in order of preference)

### 1. Fix the build context to match the Dockerfile's expectations

**Wrong:**
```yaml
backend:
  build:
    context: .  # Wrong: copies the entire parent directory
    dockerfile: backend/Dockerfile
```

**Correct:**
```yaml
backend:
  build:
    context: ./backend  # Must be the directory containing main.py
    dockerfile: Dockerfile
```

### 2. Fix the CMD to use the correct path

**If main.py is in a subdirectory:**
```dockerfile
# WRONG
CMD ["python", "main.py"]

# CORRECT
CMD ["python", "backend/main.py"]
```

### 3. Use explicit COPY paths instead of `COPY . /app`

**Wrong:**
```dockerfile
COPY . /app  # Copies everything from the build context
```

**Correct:**
```dockerfile
COPY requirements.txt /app/requirements.txt
COPY main.py /app/main.py
COPY app_factory.py /app/app_factory.py
COPY routers/ /app/routers/
```

## Prevention

When creating a multi-stage Dockerfile, always verify:
- The build context in docker-compose.yml matches the Dockerfile's expectations
- The CMD uses paths that exist in the container's filesystem
- `COPY . /app` copies from the build context, not the stage's WORKDIR

## Key rules

1. **Build context** = directory where docker compose runs from
2. **`COPY . /app`** = copies all files from that directory into container
3. **CMD paths** = relative to WORKDIR inside the container
4. **Use `./backend/` not `../backend/`** — build context is always relative to compose file, not Dockerfile
