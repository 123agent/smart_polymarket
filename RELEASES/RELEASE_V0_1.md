# Release 0.1

Baseline: clean-room new project

Scope:
- active/open market sync
- graceful Gamma timeout degradation
- local operator UI
- local UI websocket

Passed tests:
- governance audit
- client/service/route/ui websocket tests

Known limitations:
- no trading or order entry
- no external market websocket ingestion yet

Rollback note:
- replace directory with prior archive; database file is isolated
