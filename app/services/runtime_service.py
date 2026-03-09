from __future__ import annotations

from app.core.time import utc_now_naive
from sqlalchemy import select
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.runtime_state import RuntimeState


class RuntimeService:
    async def set_state(self, session: AsyncSession, component: str, status: str, detail: str | None = None) -> None:
        row = await session.scalar(select(RuntimeState).where(RuntimeState.component == component))
        if row is None:
            row = RuntimeState(component=component, status=status, detail=detail)
            session.add(row)
        else:
            row.status = status
            row.detail = detail
            row.updated_at = utc_now_naive()
        await session.commit()

    async def get_all(self, session: AsyncSession) -> list[RuntimeState]:
        try:
            rows = (await session.execute(select(RuntimeState).order_by(RuntimeState.component.asc()))).scalars().all()
            return list(rows)
        except OperationalError:
            return []
