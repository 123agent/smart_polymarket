# Release v0.3

## Scope
- Add signal model and basic freshness/volume signal pipeline.
- Add `/signals`, `/monitor/signals-summary`, and `/admin/refresh-signals`.
- Harden DB initialization and websocket snapshot degradation.
- Extend control panel with signal views.

## Baseline
- polymarket_ng_clean v0.2

## Passed tests
- `pytest -q`
- `python -m compileall app`

## Known limitations
- Still no external market websocket ingestion.
- Signal pipeline is rank-based and not yet trading-grade.
- No execution/order management yet.
