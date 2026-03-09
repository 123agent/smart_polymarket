import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import os
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession, create_async_engine

os.environ['DATABASE_URL'] = 'sqlite+aiosqlite:///./test_polymarket_ng_clean.db'
os.environ['ENVIRONMENT'] = 'test'

from app.main import app
from app.db.base import Base
from app.db.session import engine


@pytest_asyncio.fixture(scope='session', autouse=True)
async def setup_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)


@pytest_asyncio.fixture()
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url='http://testserver') as ac:
        yield ac


@pytest_asyncio.fixture()
async def session(tmp_path):
    db_url = f"sqlite+aiosqlite:///{tmp_path/'unit.db'}"
    unit_engine = create_async_engine(db_url)
    async with unit_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    Session = async_sessionmaker(unit_engine, expire_on_commit=False, class_=AsyncSession)
    async with Session() as sess:
        yield sess
    await unit_engine.dispose()
