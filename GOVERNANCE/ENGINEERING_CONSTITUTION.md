# Engineering Constitution

1. Build from the core loop outward.
2. Event-driven paths are primary; polling is fallback only.
3. Empty is acceptable. Fake-normal is forbidden.
4. Schema changes require migration and tests.
5. New capability requires unit + integration coverage.
6. No release without regression checks.
7. Baseline UI must not silently regress.
8. External dependency failure must degrade gracefully.
