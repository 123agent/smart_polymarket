from __future__ import annotations

import asyncio
from fastapi import WebSocket
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession

from app.services.market_service import MarketService
from app.services.runtime_service import RuntimeService
from app.services.signal_service import SignalService
from app.services.paper_execution_service import PaperExecutionService


class UIWebSocketHub:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]):
        self._clients: set[WebSocket] = set()
        self._session_factory = session_factory
        self.market_service = MarketService()
        self.runtime_service = RuntimeService()
        self.signal_service = SignalService()
        self.paper_execution_service = PaperExecutionService()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._clients.add(websocket)
        await websocket.send_json({'type': 'connected', 'ok': True})
        await websocket.send_json({'type': 'snapshot', 'payload': await self._build_snapshot()})

    def disconnect(self, websocket: WebSocket) -> None:
        self._clients.discard(websocket)

    async def _build_snapshot(self) -> dict:
        try:
            async with self._session_factory() as session:
                runtime_rows = await self.runtime_service.get_all(session)
                dq = await self.market_service.data_quality(session)
                signal_summary = await self.signal_service.summary(session)
                paper_summary = await self.paper_execution_service.summary(session)
            runtime_payload = [{
                'component': r.component,
                'status': r.status,
                'detail': r.detail,
                'updated_at': r.updated_at.isoformat() if r.updated_at else None,
            } for r in runtime_rows] or [{
                'component': 'app',
                'status': 'degraded',
                'detail': 'runtime state unavailable',
                'updated_at': None,
            }]
            return {
                'runtime': runtime_payload,
                'data_quality': dq,
                'signal_summary': signal_summary,
                'paper_summary': paper_summary,
                'degraded': False,
            }
        except OperationalError as exc:
            return {
                'runtime': [{
                    'component': 'database',
                    'status': 'degraded',
                    'detail': f'database unavailable: {exc.__class__.__name__}',
                    'updated_at': None,
                }],
                'data_quality': {
                    'live_markets': 0,
                    'fresh_markets': 0,
                    'stale_markets': 0,
                    'signal_blockers': {
                        'no_live_markets': True,
                        'no_fresh_markets': True,
                    },
                    'freshness_cutoff_seconds': 0,
                },
                'signal_summary': {
                    'signal_count': 0,
                    'top_score': 0.0,
                    'blockers': {'no_signals': True},
                },
                'paper_summary': {
                    'orders': 0,
                    'fills': 0,
                    'open_positions': 0,
                    'gross_turnover': 0.0,
                    'realized_pnl': 0.0,
                    'unrealized_pnl': 0.0,
                    'net_pnl': 0.0,
                },
                'degraded': True,
            }

    async def broadcast_snapshot(self) -> None:
        if not self._clients:
            return
        payload = {'type': 'snapshot', 'payload': await self._build_snapshot()}
        stale: list[WebSocket] = []
        for ws in list(self._clients):
            try:
                await ws.send_json(payload)
            except Exception:
                stale.append(ws)
        for ws in stale:
            self._clients.discard(ws)

    async def run_periodic_broadcast(self, interval_seconds: float) -> None:
        while True:
            await asyncio.sleep(interval_seconds)
            await self.broadcast_snapshot()
