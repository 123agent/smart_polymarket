from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.services.market_service import MarketService

router = APIRouter(tags=['markets'])


@router.get('/markets')
async def list_markets(
    active_only: bool = Query(True),
    search: str | None = Query(default=None),
    session: AsyncSession = Depends(get_db),
):
    rows = await MarketService().list_markets(session, active_only=active_only, search=search)
    return [{
        'market_id': m.market_id,
        'slug': m.slug,
        'question': m.question,
        'category': m.category,
        'asset_id': m.asset_id,
        'end_date': m.end_date.isoformat() if m.end_date else None,
        'volume_24h': m.volume_24h,
        'last_sync_at': m.last_sync_at.isoformat() if m.last_sync_at else None,
    } for m in rows]
