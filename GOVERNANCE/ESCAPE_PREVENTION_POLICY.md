# Escape Prevention Policy

Escape means any of the following:
- adding features outside current iteration
- releasing without regression coverage
- shipping a baseline rollback
- exposing raw upstream failures to end users
- using polling as the primary realtime path

Any escape blocks release.
