import pytest
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.db.base import Base
from app.models.market import Market
from app.services.market_service import MarketService
from app.core.errors import UpstreamTimeoutError


class TimeoutClient:
    async def list_events(self, *args, **kwargs):
        raise UpstreamTimeoutError('gamma timeout')


@pytest.mark.asyncio
async def test_sync_degrades_with_cache(tmp_path):
    db_url = f"sqlite+aiosqlite:///{tmp_path/'svc.db'}"
    engine = create_async_engine(db_url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    Session = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    async with Session() as session:
        session.add(Market(market_id='m1', question='cached', asset_id='a1', active=True, closed=False, resolved=False, accepting_orders=True))
        await session.commit()
        result = await MarketService(client=TimeoutClient()).sync_markets(session, 10)
        assert result.status == 'degraded'
        assert result.used_cache is True
