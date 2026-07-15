# e-learning

Monorepo with `extractor/` (TOEIC PDF extraction MCP server), plus planned `backend/` and `frontend/`.

Managed as a uv workspace sharing one venv/lockfile at the root. Setup:

```
uv sync --all-packages
```

(`uv sync` alone only installs the root's dev dependencies, not workspace members' deps.)