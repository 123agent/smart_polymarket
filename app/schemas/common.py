from pydantic import BaseModel


class SyncResult(BaseModel):
    ok: bool
    status: str
    source: str = 'gamma'
    reason: str | None = None
    markets_synced: int = 0
    cached_markets: int = 0
    used_cache: bool = False
