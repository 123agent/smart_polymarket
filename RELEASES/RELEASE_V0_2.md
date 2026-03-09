# Release v0.2

## Scope
- Auto-initialize database on app startup
- Degrade UI websocket snapshot when DB tables are unavailable
- Add plain requirements files for easier local setup

## Passed tests
- `pytest -q` -> 8 passed
- `python -m compileall app`

## Known limitations
- No trading execution yet
- No external market websocket ingestion yet
- UI remains a minimal control panel
