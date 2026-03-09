from __future__ import annotations

from datetime import datetime, timedelta
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.clients.gamma import GammaClient
from app.core.config import get_settings
from app.core.errors import UpstreamBadPayloadError, UpstreamTimeoutError, UpstreamUnavailableError
from app.core.time import utc_now_naive
from app.models.market import Market
from app.schemas.common import SyncResult
from app.services.runtime_service import RuntimeService


class MarketService:
    def __init__(self, client: GammaClient | None = None, runtime: RuntimeService | None = None):
        self.client = client or GammaClient()
        self.runtime = runtime or RuntimeService()

    async def count_cached_live_markets(self, session: AsyncSession) -> int:
        stmt = select(func.count()).select_from(Market).where(Market.closed.is_(False), Market.resolved.is_(False), Market.asset_id.is_not(None))
        return int((await session.execute(stmt)).scalar_one())

    async def sync_markets(self, session: AsyncSession, limit: int) -> SyncResult:
        await self.runtime.set_state(session, 'market_sync', 'running', 'sync started')
        try:
            events = await self.client.list_events(limit=limit, active=True, closed=False)
            rows = self.client.normalize_markets(events)
            await session.execute(delete(Market))
            now = utc_now_naive()
            for item in rows:
                session.add(Market(**item, last_sync_at=now))
            await session.commit()
            await self.runtime.set_state(session, 'market_sync', 'healthy', f'synced {len(rows)} markets')
            return SyncResult(ok=True, status='healthy', markets_synced=len(rows), cached_markets=len(rows), used_cache=False)
        except (UpstreamTimeoutError, UpstreamUnavailableError, UpstreamBadPayloadError) as exc:
            cached = await self.count_cached_live_markets(session)
            if cached > 0:
                await self.runtime.set_state(session, 'market_sync', 'degraded', str(exc))
                return SyncResult(ok=False, status='degraded', reason=str(exc), markets_synced=0, cached_markets=cached, used_cache=True)
            await self.runtime.set_state(session, 'market_sync', 'failed', str(exc))
            return SyncResult(ok=False, status='failed', reason=str(exc), markets_synced=0, cached_markets=0, used_cache=False)

    async def list_markets(self, session: AsyncSession, active_only: bool = True, search: str | None = None) -> list[Market]:
        stmt = select(Market)
        if active_only:
            stmt = stmt.where(Market.closed.is_(False), Market.resolved.is_(False))
        if search:
            like = f'%{search}%'
            stmt = stmt.where((Market.question.ilike(like)) | (Market.slug.ilike(like)))
        stmt = stmt.order_by(Market.volume_24h.desc().nullslast(), Market.question.asc())
        return list((await session.execute(stmt)).scalars().all())

    async def data_quality(self, session: AsyncSession) -> dict:
        settings = get_settings()
        now = utc_now_naive()
        freshness_cutoff = now - timedelta(seconds=settings.book_freshness_seconds)
        markets = await self.list_markets(session, active_only=True)
        live_count = len(markets)
        fresh_count = sum(1 for m in markets if m.last_sync_at and m.last_sync_at >= freshness_cutoff)
        return {
            'live_markets': live_count,
            'fresh_markets': fresh_count,
            'stale_markets': max(live_count - fresh_count, 0),
            'signal_blockers': {
                'no_live_markets': live_count == 0,
                'no_fresh_markets': fresh_count == 0,
            },
            'freshness_cutoff_seconds': settings.book_freshness_seconds,
        }
