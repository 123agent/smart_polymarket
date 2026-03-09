from __future__ import annotations

from datetime import timedelta
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.time import utc_now_naive
from app.models.market import Market
from app.models.signal import Signal
from app.services.runtime_service import RuntimeService


class SignalService:
    def __init__(self, runtime: RuntimeService | None = None):
        self.runtime = runtime or RuntimeService()

    async def refresh_signals(self, session: AsyncSession) -> dict:
        settings = get_settings()
        cutoff = utc_now_naive() - timedelta(seconds=settings.book_freshness_seconds)
        markets = list((await session.execute(
            select(Market).where(
                Market.closed.is_(False),
                Market.resolved.is_(False),
                Market.asset_id.is_not(None),
                Market.last_sync_at.is_not(None),
                Market.last_sync_at >= cutoff,
            )
        )).scalars().all())
        await session.execute(delete(Signal))
        created = 0
        max_volume = max((m.volume_24h or 0.0) for m in markets) if markets else 0.0
        for market in markets:
            volume_component = ((market.volume_24h or 0.0) / max_volume) if max_volume > 0 else 0.0
            freshness_seconds = max((utc_now_naive() - (market.last_sync_at or utc_now_naive())).total_seconds(), 0.0)
            freshness_component = max(0.0, 1.0 - freshness_seconds / max(settings.book_freshness_seconds, 1))
            score = round((0.55 * volume_component + 0.45 * freshness_component), 6)
            confidence = round(min(1.0, 0.45 + 0.55 * freshness_component), 6)
            reference_price = min(max(float(market.reference_price or 0.5), 0.01), 0.99)
            recommended_side = 'buy_yes' if reference_price <= 0.5 else 'sell_yes'
            explanation = (
                f'demo-side={recommended_side}, ref={reference_price:.3f}, '
                f'volume={market.volume_24h or 0.0:.2f}, freshness={freshness_seconds:.1f}s'
            )
            session.add(Signal(
                market_id=market.market_id,
                signal_name='freshness_volume_rank',
                score=score,
                confidence=confidence,
                recommended_side=recommended_side,
                target_price=reference_price,
                explanation=explanation,
            ))
            created += 1
        await session.commit()
        status = 'healthy' if created > 0 else 'degraded'
        detail = f'refreshed {created} signals' if created > 0 else 'no fresh markets available for signals'
        await self.runtime.set_state(session, 'signal_pipeline', status, detail)
        return {'ok': created > 0, 'status': status, 'signals_created': created}

    async def list_signals(self, session: AsyncSession, limit: int = 50) -> list[Signal]:
        return list((await session.execute(select(Signal).order_by(Signal.score.desc(), Signal.updated_at.desc()).limit(limit))).scalars().all())

    async def summary(self, session: AsyncSession) -> dict:
        signals = await self.list_signals(session, limit=200)
        buy_yes = sum(1 for s in signals if s.recommended_side == 'buy_yes')
        sell_yes = sum(1 for s in signals if s.recommended_side == 'sell_yes')
        return {
            'signal_count': len(signals),
            'top_score': signals[0].score if signals else 0.0,
            'buy_yes_count': buy_yes,
            'sell_yes_count': sell_yes,
            'blockers': {
                'no_signals': len(signals) == 0,
            },
        }
