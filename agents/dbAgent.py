import asyncio
from datetime import date

import asyncpg

from app.config import settings

_pool: asyncpg.Pool | None = None
_lock = asyncio.Lock()


async def _getPool() -> asyncpg.Pool:
    """커넥션 풀 반환 (첫 호출 시 생성 + 테이블 초기화)."""
    global _pool
    async with _lock:
        if _pool is None:
            _pool = await asyncpg.create_pool(settings.databaseUrl)
            await _initTable(_pool)
    return _pool


async def _initTable(pool: asyncpg.Pool) -> None:
    """테이블 및 인덱스 생성 (없을 때만)."""
    async with pool.acquire() as conn:
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS stockReport (
                id               SERIAL PRIMARY KEY,
                date             DATE NOT NULL,
                ticker           TEXT NOT NULL,
                name             TEXT NOT NULL,
                financialComment TEXT,
                trendComment     TEXT,
                newsComment      TEXT,
                volumeComment    TEXT,
                createdAt        TIMESTAMPTZ DEFAULT NOW()
            )
        """)
        await conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_ticker ON stockReport(ticker)"
        )
        await conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_date ON stockReport(date)"
        )


async def save(records: list[dict]) -> None:
    """종목별 분석 결과 저장.

    records 항목: {ticker, name, financialComment, trendComment, newsComment, volumeComment}
    """
    today = date.today()
    pool = await _getPool()
    async with pool.acquire() as conn:
        await conn.executemany(
            """
            INSERT INTO stockReport
                (date, ticker, name, financialComment, trendComment, newsComment, volumeComment)
            VALUES ($1, $2, $3, $4, $5, $6, $7)
            """,
            [
                (
                    today,
                    r["ticker"],
                    r["name"],
                    r["financialComment"],
                    r["trendComment"],
                    r["newsComment"],
                    r["volumeComment"],
                )
                for r in records
            ],
        )


async def getHistory(ticker: str, limit: int = 30) -> list[dict]:
    """특정 종목코드의 최근 분석 이력 조회."""
    pool = await _getPool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT * FROM stockReport WHERE ticker = $1 ORDER BY date DESC LIMIT $2",
            ticker,
            limit,
        )
    return [dict(r) for r in rows]


async def closePool() -> None:
    """앱 종료 시 커넥션 풀 정리."""
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None
