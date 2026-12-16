# Seer Agent Guide & Invariants

Seer is a SQLite-powered script discovery, management, and execution suite. It enables fuzzy-finding, full-text search, and real-time execution of project scripts across three interface layers:
1. **Fish Shell CLI** (`scripts/seer.fish`): `fzf` + `sqlite3` fuzzy-finder interface.
2. **Python Backend & Tools** (`scripts/`): FastAPI REST API server (port 8888), file watcher, FTS5 indexer, Ollama embeddings generator, and Chronos backup vault.
3. **Astral Dashboard** (`seer-dashboard/` & `scripts/seer-gui.py`): Modern dark-mode GUI built with CustomTkinter and React/Tauri.

## Single Source of Truth
`AGENTS.md` is canonical; `CLAUDE.md`, `GEMINI.md`, and `.cursorrules` are symlinks pointing directly to it.

## Verification Commands
```bash
# Run automated regression tests
pytest tests/

# Verify script syntax
python3 -m py_compile scripts/*.py
fish -n scripts/*.fish
```

## Toolchain & Runtime Operations
```bash
# Initialize SQLite database schema
python3 scripts/init_db.py

# Re-scan and index filesystem scripts
python3 scripts/seer-index.py

# Run schema migrations
python3 scripts/migrate_db.py

# Launch FastAPI REST backend (defaults to loopback 127.0.0.1:8888)
python3 scripts/seer-api.py

# Opt-in LAN bind (requires SEER_API_TOKEN; clients pass Authorization: Bearer <token> or X-Seer-Token)
SEER_API_HOST=0.0.0.0 SEER_API_TOKEN=replace-me python3 scripts/seer-api.py

# Build React / Tauri dashboard
cd seer-dashboard && npm run build
```
