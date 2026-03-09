from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.session import get_db
from app.services.market_service import MarketService
from app.services.signal_service import SignalService
from app.services.paper_execution_service import ExecutionConfig, PaperExecutionService

router = APIRouter(prefix='/admin', tags=['admin'])


@router.post('/sync-markets')
async def sync_markets(session: AsyncSession = Depends(get_db)):
    svc = MarketService()
    result = await svc.sync_markets(session, limit=get_settings().default_market_limit)
    if result.status == 'failed':
        return JSONResponse(status_code=503, content=result.model_dump())
    return result.model_dump()


@router.post('/refresh-signals')
async def refresh_signals(session: AsyncSession = Depends(get_db)):
    svc = SignalService()
    return await svc.refresh_signals(session)


@router.post('/run-paper-cycle')
async def run_paper_cycle(top_n: int = 3, quantity: float = 1.0, min_score: float = 0.1, session: AsyncSession = Depends(get_db)):
    svc = PaperExecutionService()
    return await svc.run_cycle(session, ExecutionConfig(top_n=top_n, quantity=quantity, min_score=min_score))
