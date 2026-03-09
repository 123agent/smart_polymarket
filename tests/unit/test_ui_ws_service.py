from unittest.mock import AsyncMock
from sqlalchemy.exc import OperationalError

from app.services.ui_ws_service import UIWebSocketHub


async def _raise_operational_error(*args, **kwargs):
    raise OperationalError('select 1', {}, Exception('boom'))


class DummyFactory:
    def __call__(self):
        class _Ctx:
            async def __aenter__(self):
                return object()
            async def __aexit__(self, exc_type, exc, tb):
                return False
        return _Ctx()


async def test_build_snapshot_degrades_when_db_unavailable():
    hub = UIWebSocketHub(DummyFactory())
    hub.runtime_service.get_all = AsyncMock(side_effect=_raise_operational_error)
    snapshot = await hub._build_snapshot()
    assert snapshot['degraded'] is True
    assert snapshot['runtime'][0]['component'] == 'database'
    assert snapshot['data_quality']['signal_blockers']['no_live_markets'] is True
