from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.services.signal_service import SignalService

router = APIRouter(prefix='/signals', tags=['signals'])


@router.get('')
async def list_signals(limit: int = 50, session: AsyncSession = Depends(get_db)) -> list[dict]:
    rows = await SignalService().list_signals(session, limit=limit)
    return [{
        'market_id': r.market_id,
        'signal_name': r.signal_name,
        'score': r.score,
        'confidence': r.confidence,
        'recommended_side': r.recommended_side,
        'target_price': r.target_price,
        'explanation': r.explanation,
        'updated_at': r.updated_at.isoformat() if r.updated_at else None,
    } for r in rows]
