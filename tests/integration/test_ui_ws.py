from fastapi.testclient import TestClient
from app.main import app


def test_ui_ws_handshake_and_snapshot():
    with TestClient(app) as client:
        with client.websocket_connect('/ws') as ws:
            first = ws.receive_json()
            second = ws.receive_json()
            assert first['type'] == 'connected'
            assert second['type'] == 'snapshot'
            assert 'runtime' in second['payload']
            assert 'data_quality' in second['payload']
            assert second['payload']['degraded'] is False
