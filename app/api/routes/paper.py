from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.services.paper_execution_service import PaperExecutionService

router = APIRouter(tags=['paper'])


@router.get('/orders')
async def list_orders(limit: int = Query(100, ge=1, le=500), session: AsyncSession = Depends(get_db)) -> list[dict]:
    rows = await PaperExecutionService().list_orders(session, limit=limit)
    return [{
        'client_order_id': r.client_order_id,
        'market_id': r.market_id,
        'asset_id': r.asset_id,
        'side': r.side,
        'status': r.status,
        'quantity': r.quantity,
        'requested_price': r.requested_price,
        'fill_price': r.fill_price,
        'notional': r.notional,
        'signal_score': r.signal_score,
        'reason': r.reason,
        'created_at': r.created_at.isoformat() if r.created_at else None,
    } for r in rows]


@router.get('/fills')
async def list_fills(limit: int = Query(100, ge=1, le=500), session: AsyncSession = Depends(get_db)) -> list[dict]:
    rows = await PaperExecutionService().list_fills(session, limit=limit)
    return [{
        'order_id': r.order_id,
        'market_id': r.market_id,
        'asset_id': r.asset_id,
        'side': r.side,
        'quantity': r.quantity,
        'price': r.price,
        'notional': r.notional,
        'fee': r.fee,
        'created_at': r.created_at.isoformat() if r.created_at else None,
    } for r in rows]


@router.get('/positions')
async def list_positions(limit: int = Query(100, ge=1, le=500), session: AsyncSession = Depends(get_db)) -> list[dict]:
    rows = await PaperExecutionService().list_positions(session, limit=limit)
    return [{
        'market_id': r.market_id,
        'asset_id': r.asset_id,
        'question': r.question,
        'quantity': r.quantity,
        'avg_price': r.avg_price,
        'mark_price': r.mark_price,
        'realized_pnl': r.realized_pnl,
        'unrealized_pnl': r.unrealized_pnl,
        'turnover': r.turnover,
        'updated_at': r.updated_at.isoformat() if r.updated_at else None,
    } for r in rows]
