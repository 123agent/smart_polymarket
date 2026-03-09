import pytest


@pytest.mark.asyncio
async def test_signals_endpoints_work(client):
    sync_response = await client.post('/admin/sync-markets')
    assert sync_response.status_code in (200, 503)

    refresh = await client.post('/admin/refresh-signals')
    assert refresh.status_code == 200
    payload = refresh.json()
    assert payload['status'] in ('healthy', 'degraded')

    summary = await client.get('/monitor/signals-summary')
    assert summary.status_code == 200
    assert 'signal_count' in summary.json()

    listing = await client.get('/signals?limit=10')
    assert listing.status_code == 200
    assert isinstance(listing.json(), list)
