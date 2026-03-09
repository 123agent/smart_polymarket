from datetime import timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.time import utc_now_naive
from app.models.market import Market
from app.services.signal_service import SignalService


@pytest.mark.asyncio
async def test_refresh_signals_only_for_fresh_markets(session: AsyncSession):
    now = utc_now_naive()
    session.add(Market(market_id='fresh-1', question='Fresh', asset_id='a1', closed=False, resolved=False, accepting_orders=True, active=True, last_sync_at=now, volume_24h=100.0))
    session.add(Market(market_id='stale-1', question='Stale', asset_id='a2', closed=False, resolved=False, accepting_orders=True, active=True, last_sync_at=now - timedelta(hours=1), volume_24h=200.0))
    await session.commit()

    result = await SignalService().refresh_signals(session)

    assert result['signals_created'] == 1
    rows = await SignalService().list_signals(session)
    assert len(rows) == 1
    assert rows[0].market_id == 'fresh-1'
