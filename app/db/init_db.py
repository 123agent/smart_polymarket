import asyncio
from sqlalchemy import inspect, text

from app.db.session import engine
from app.db.base import Base
import app.models  # noqa: F401


async def init() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def _migrate_sqlite() -> None:
    async with engine.begin() as conn:
        def _table_columns(sync_conn, table_name: str) -> set[str]:
            inspector = inspect(sync_conn)
            if not inspector.has_table(table_name):
                return set()
            return {col['name'] for col in inspector.get_columns(table_name)}

        market_cols = await conn.run_sync(lambda sc: _table_columns(sc, 'markets'))
        if market_cols and 'reference_price' not in market_cols:
            await conn.execute(text("ALTER TABLE markets ADD COLUMN reference_price FLOAT DEFAULT 0.5"))

        signal_cols = await conn.run_sync(lambda sc: _table_columns(sc, 'signals'))
        if signal_cols:
            if 'recommended_side' not in signal_cols:
                await conn.execute(text("ALTER TABLE signals ADD COLUMN recommended_side VARCHAR(16)"))
            if 'target_price' not in signal_cols:
                await conn.execute(text("ALTER TABLE signals ADD COLUMN target_price FLOAT"))

        await conn.run_sync(Base.metadata.create_all)
        await conn.execute(text("INSERT OR IGNORE INTO runtime_state(component, status, detail, updated_at) VALUES ('app', 'healthy', 'initialized', CURRENT_TIMESTAMP)"))
        await conn.execute(text("INSERT OR IGNORE INTO runtime_state(component, status, detail, updated_at) VALUES ('market_sync', 'idle', 'not started', CURRENT_TIMESTAMP)"))
        await conn.execute(text("INSERT OR IGNORE INTO runtime_state(component, status, detail, updated_at) VALUES ('signal_pipeline', 'idle', 'not started', CURRENT_TIMESTAMP)"))
        await conn.execute(text("INSERT OR IGNORE INTO runtime_state(component, status, detail, updated_at) VALUES ('paper_execution', 'idle', 'not started', CURRENT_TIMESTAMP)"))


async def ensure_initialized() -> None:
    await init()
    await _migrate_sqlite()


if __name__ == '__main__':
    asyncio.run(init())
