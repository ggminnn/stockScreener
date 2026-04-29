import asyncio

import pandas as pd
import FinanceDataReader as fdr

# newsAgent·volumeAgent·orchestrator가 공유하는 종목코드 캐시
# 프로세스 수명 동안 한 번만 조회 (종목코드는 일별 변동 없음)
_lock = asyncio.Lock()
_cache: dict[str, str] | None = None


async def getCodeMap() -> dict[str, str]:
    """KOSPI + KOSDAQ 종목명 → 종목코드 매핑 반환 (첫 호출 시 캐시 생성)."""
    global _cache
    async with _lock:
        if _cache is None:
            _cache = await asyncio.to_thread(_fetchAll)
    return _cache


def _fetchAll() -> dict[str, str]:
    listing = pd.concat([
        fdr.StockListing('KOSPI')[['Code', 'Name']],
        fdr.StockListing('KOSDAQ')[['Code', 'Name']],
    ], ignore_index=True)
    return listing.set_index('Name')['Code'].to_dict()
