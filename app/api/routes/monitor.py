from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.services.market_service import MarketService
from app.services.runtime_service import RuntimeService
from app.services.signal_service import SignalService
from app.services.paper_execution_service import PaperExecutionService

router = APIRouter(prefix='/monitor', tags=['monitor'])


@router.get('/data-quality')
async def data_quality(session: AsyncSession = Depends(get_db)) -> dict:
    return await MarketService().data_quality(session)


@router.get('/runtime')
async def runtime(session: AsyncSession = Depends(get_db)) -> list[dict]:
    rows = await RuntimeService().get_all(session)
    return [{
        'component': r.component,
        'status': r.status,
        'detail': r.detail,
        'updated_at': r.updated_at.isoformat() if r.updated_at else None,
    } for r in rows]


@router.get('/signals-summary')
async def signals_summary(session: AsyncSession = Depends(get_db)) -> dict:
    return await SignalService().summary(session)


@router.get('/paper-summary')
async def paper_summary(session: AsyncSession = Depends(get_db)) -> dict:
    return await PaperExecutionService().summary(session)
