import pytest
from app.main import app
from app.services.market_service import MarketService
from app.schemas.common import SyncResult


@pytest.mark.asyncio
async def test_admin_sync_returns_structured_failure(client, monkeypatch):
    async def fake_sync(self, session, limit):
        return SyncResult(ok=False, status='failed', reason='gamma timeout', markets_synced=0, cached_markets=0, used_cache=False)

    monkeypatch.setattr(MarketService, 'sync_markets', fake_sync)
    response = await client.post('/admin/sync-markets')
    assert response.status_code == 503
    assert response.json()['reason'] == 'gamma timeout'
