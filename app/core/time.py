from datetime import datetime, UTC


def utc_now_naive() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)
