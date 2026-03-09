from __future__ import annotations

from dataclasses import dataclass
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.fill import Fill
from app.models.market import Market
from app.models.order import Order
from app.models.position import Position
from app.models.signal import Signal
from app.services.runtime_service import RuntimeService


@dataclass
class ExecutionConfig:
    top_n: int = 3
    quantity: float = 1.0
    min_score: float = 0.10


class PaperExecutionService:
    def __init__(self, runtime: RuntimeService | None = None):
        self.runtime = runtime or RuntimeService()

    async def run_cycle(self, session: AsyncSession, config: ExecutionConfig | None = None) -> dict:
        cfg = config or ExecutionConfig()
        await self.runtime.set_state(session, 'paper_execution', 'running', 'paper cycle started')
        signal_rows = list((await session.execute(
            select(Signal, Market)
            .join(Market, Market.market_id == Signal.market_id)
            .where(Signal.score >= cfg.min_score)
            .order_by(Signal.score.desc(), Signal.updated_at.desc())
            .limit(cfg.top_n)
        )).all())
        if not signal_rows:
            await self.runtime.set_state(session, 'paper_execution', 'degraded', 'no eligible signals for paper execution')
            return {'ok': False, 'status': 'degraded', 'orders_created': 0, 'fills_created': 0, 'positions_updated': 0}

        orders_created = 0
        fills_created = 0
        touched_positions: set[tuple[str, str | None]] = set()
        for signal, market in signal_rows:
            price = min(max(float(signal.target_price or market.reference_price or 0.5), 0.01), 0.99)
            qty = max(float(cfg.quantity), 0.01)
            order = Order(
                client_order_id=f'paper-{uuid4().hex[:12]}',
                market_id=market.market_id,
                asset_id=market.asset_id,
                side=signal.recommended_side or 'buy_yes',
                order_type='paper_market',
                status='created',
                quantity=qty,
                requested_price=price,
                signal_score=signal.score,
                reason=signal.explanation,
            )
            session.add(order)
            await session.flush()
            order.status = 'submitted'
            order.fill_price = price
            order.notional = round(qty * price, 6)
            fill = Fill(
                order_id=order.id,
                market_id=market.market_id,
                asset_id=market.asset_id,
                side=order.side,
                quantity=qty,
                price=price,
                notional=round(qty * price, 6),
                fee=0.0,
            )
            session.add(fill)
            await session.flush()
            order.status = 'filled'
            await self._apply_fill_to_position(session, market, fill)
            orders_created += 1
            fills_created += 1
            touched_positions.add((market.market_id, market.asset_id))

        await session.commit()
        await self.runtime.set_state(session, 'paper_execution', 'healthy', f'paper cycle filled {fills_created} orders')
        return {
            'ok': True,
            'status': 'healthy',
            'orders_created': orders_created,
            'fills_created': fills_created,
            'positions_updated': len(touched_positions),
        }

    async def _apply_fill_to_position(self, session: AsyncSession, market: Market, fill: Fill) -> None:
        position = await session.scalar(
            select(Position).where(Position.market_id == market.market_id, Position.asset_id == market.asset_id)
        )
        if position is None:
            position = Position(
                market_id=market.market_id,
                asset_id=market.asset_id,
                question=market.question,
                quantity=0.0,
                avg_price=float(fill.price),
                mark_price=float(market.reference_price or fill.price),
                realized_pnl=0.0,
                unrealized_pnl=0.0,
                turnover=0.0,
            )
            session.add(position)
            await session.flush()

        trade_qty = float(fill.quantity) if fill.side == 'buy_yes' else -float(fill.quantity)
        price = float(fill.price)
        old_qty = float(position.quantity)
        old_avg = float(position.avg_price)
        realized = float(position.realized_pnl)

        if old_qty == 0 or (old_qty > 0 and trade_qty > 0) or (old_qty < 0 and trade_qty < 0):
            new_qty = old_qty + trade_qty
            if new_qty != 0:
                position.avg_price = ((abs(old_qty) * old_avg) + (abs(trade_qty) * price)) / abs(new_qty)
            else:
                position.avg_price = price
        else:
            closing_qty = min(abs(old_qty), abs(trade_qty))
            if old_qty > 0:
                realized += (price - old_avg) * closing_qty
            else:
                realized += (old_avg - price) * closing_qty
            new_qty = old_qty + trade_qty
            if new_qty == 0:
                position.avg_price = price
            elif (old_qty > 0 and new_qty < 0) or (old_qty < 0 and new_qty > 0):
                position.avg_price = price

        position.quantity = new_qty
        position.realized_pnl = round(realized, 6)
        position.mark_price = float(market.reference_price or price)
        position.unrealized_pnl = round((position.mark_price - float(position.avg_price)) * float(position.quantity), 6)
        position.turnover = round(float(position.turnover) + abs(float(fill.notional)), 6)

    async def list_orders(self, session: AsyncSession, limit: int = 100) -> list[Order]:
        return list((await session.execute(select(Order).order_by(Order.created_at.desc()).limit(limit))).scalars().all())

    async def list_fills(self, session: AsyncSession, limit: int = 100) -> list[Fill]:
        return list((await session.execute(select(Fill).order_by(Fill.created_at.desc()).limit(limit))).scalars().all())

    async def list_positions(self, session: AsyncSession, limit: int = 100) -> list[Position]:
        return list((await session.execute(select(Position).order_by(Position.updated_at.desc()).limit(limit))).scalars().all())

    async def summary(self, session: AsyncSession) -> dict:
        positions = await self.list_positions(session, limit=500)
        order_count = int((await session.execute(select(func.count()).select_from(Order))).scalar_one())
        fill_count = int((await session.execute(select(func.count()).select_from(Fill))).scalar_one())
        gross_turnover = round(sum(float(p.turnover or 0.0) for p in positions), 6)
        realized = round(sum(float(p.realized_pnl or 0.0) for p in positions), 6)
        unrealized = round(sum(float(p.unrealized_pnl or 0.0) for p in positions), 6)
        open_positions = sum(1 for p in positions if abs(float(p.quantity or 0.0)) > 1e-9)
        return {
            'orders': order_count,
            'fills': fill_count,
            'open_positions': open_positions,
            'gross_turnover': gross_turnover,
            'realized_pnl': realized,
            'unrealized_pnl': unrealized,
            'net_pnl': round(realized + unrealized, 6),
        }
