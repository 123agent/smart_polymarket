# Runtime Flow

Operator triggers sync -> service calls Gamma -> success updates DB or timeout returns degraded result -> UI updates via HTTP and local websocket.
