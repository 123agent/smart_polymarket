from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.services.runtime_service import RuntimeService

router = APIRouter(tags=['health'])


@router.get('/health')
async def health(session: AsyncSession = Depends(get_db)) -> dict:
    runtime = await RuntimeService().get_all(session)
    return {
        'ok': True,
        'service': 'polymarket-ng-clean',
        'runtime': [{
            'component': r.component,
            'status': r.status,
            'detail': r.detail,
        } for r in runtime],
    }
