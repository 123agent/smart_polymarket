# System Context

This project is a single-node control plane for Polymarket market discovery and local operator visibility.

First release scope:
- sync active/open markets from Gamma events
- normalize tradable markets
- cache them locally in SQLite
- expose operator APIs
- expose local UI and local UI websocket
- degrade cleanly when Gamma is unavailable
