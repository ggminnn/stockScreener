import html

import pandas as pd

from app.config import settings

_MAX_LEN = 4096


def buildReport(
    df: pd.DataFrame,
    financialComment: str,
    trendComment: str,
    newsComment: str,
    volumeComment: str,
) -> list[str]:
    """분석 결과를 텔레그램 HTML 메시지 5개로 분리 반환."""
    filterLine = f"필터: PER≤{settings.perMax} / PBR≤{settings.pbrMax} / ROE≥{settings.roeMin}%"

    # 메시지 1: 종목 테이블
    if df.empty:
        tableBody = "오늘 조건을 충족하는 종목이 없습니다."
    else:
        cols = [c for c in ["Name", "PER", "PBR", "ROE", "Market"] if c in df.columns]
        rows = df[cols].head(10).to_string(index=False)
        tableBody = f"<pre>{html.escape(rows)}</pre>"

    msg1 = (
        f"<b>📊 주식 스크리너 결과 ({len(df)}종목 통과)</b>\n"
        f"{filterLine}\n\n"
        f"{tableBody}"
    )
    msg2 = f"<b>📈 [재무 분석]</b>\n\n{html.escape(financialComment)}"
    msg3 = f"<b>🔍 [추세·모멘텀 분석]</b>\n\n{html.escape(trendComment)}"
    msg4 = f"<b>📰 [뉴스 감성 분석]</b>\n\n{html.escape(newsComment)}"
    msg5 = f"<b>📊 [거래량 분석]</b>\n\n{html.escape(volumeComment)}"

    return [msg[:_MAX_LEN] for msg in (msg1, msg2, msg3, msg4, msg5)]
