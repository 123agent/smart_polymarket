import pytest
from app.clients.gamma import GammaClient
from app.core.errors import UpstreamTimeoutError


@pytest.mark.asyncio
async def test_normalize_filters_non_live_markets():
    events = [{
        'id': 'e1',
        'markets': [
            {'id': 'm1', 'question': 'Live?', 'active': True, 'closed': False, 'resolved': False, 'clobTokenIds': ['yes1', 'no1']},
            {'id': 'm2', 'question': 'Resolved', 'resolved': True, 'clobTokenIds': ['yes2', 'no2']},
        ],
    }]
    rows = GammaClient.normalize_markets(events)
    assert len(rows) == 1
    assert rows[0]['market_id'] == 'm1'


@pytest.mark.asyncio
async def test_client_timeout_maps(monkeypatch):
    client = GammaClient()

    async def boom(*args, **kwargs):
        raise UpstreamTimeoutError('gamma timeout on /events')

    monkeypatch.setattr(client, 'get', boom)
    with pytest.raises(UpstreamTimeoutError):
        await client.list_events()
