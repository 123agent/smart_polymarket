from app.db.session import SessionLocal
from app.services.ui_ws_service import UIWebSocketHub

_ui_hub = UIWebSocketHub(SessionLocal)


def get_ui_hub() -> UIWebSocketHub:
    return _ui_hub
