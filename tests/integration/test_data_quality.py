import pytest


@pytest.mark.asyncio
async def test_data_quality_shape(client):
    response = await client.get('/monitor/data-quality')
    assert response.status_code == 200
    body = response.json()
    assert 'signal_blockers' in body
    assert 'no_live_markets' in body['signal_blockers']
