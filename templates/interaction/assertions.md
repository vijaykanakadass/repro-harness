# Assertions

<!-- Runnable commands that verify the implementation is correct.
     Each must exit 0 on success, non-zero on failure.
     Focus on things easy to get wrong: SDK attribute names, import paths,
     API routes, return types. -->

## File Existence

```bash
test -f path/to/expected/file.py
test -f path/to/another/file.jsx
```

## Import Checks

```bash
python -c "from app.services.example import process"
```

## Build Checks

```bash
npm run build
# or: pip install -e . && python -m pytest --collect-only
```

## Content Checks

```bash
# Verify correct attribute name is used
grep -q "request_id" path/to/service.py
```

## API Checks

```bash
python -c "
from app.main import app
from fastapi.testclient import TestClient
client = TestClient(app)
assert client.get('/api/health').status_code == 200
"
```
