import asyncio

import pandas as pd

from agents import chartAgent, dbAgent, newsAgent, reportAgent, screenerAgent, volumeAgent
from agents.stockUtils import getCodeMap


async def _buildRecords(
    df: pd.DataFrame,
    financialComment: str,
    trendComment: str,
    newsComment: str,
    volumeComment: str,
) -> list[dict]:
    """상위 10개 종목에 대한 DB 저장용 레코드 생성."""
    # getCodeMap()은 이미 newsAgent/volumeAgent에서 캐시됐으므로 즉시 반환
    codeMap = await getCodeMap()
    return [
        {
            "ticker": codeMap.get(row["Name"], "UNKNOWN"),
            "name": row["Name"],
            "financialComment": financialComment,
            "trendComment": trendComment,
            "newsComment": newsComment,
            "volumeComment": volumeComment,
        }
        for _, row in df.head(10).iterrows()
    ]


async def runOrchestration(df: pd.DataFrame) -> list[str]:
    """4개 에이전트 병렬 실행 → DB 저장 → 텔레그램 메시지 생성."""
    financialComment, trendComment, newsComment, volumeComment = await asyncio.gather(
        screenerAgent.run(df),
        chartAgent.run(df),
        newsAgent.run(df),
        volumeAgent.run(df),
    )

    records = await _buildRecords(df, financialComment, trendComment, newsComment, volumeComment)
    await dbAgent.save(records)

    return reportAgent.buildReport(df, financialComment, trendComment, newsComment, volumeComment)
