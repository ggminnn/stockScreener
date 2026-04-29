import asyncio

import anthropic
import pandas as pd
import requests

from agents.stockUtils import getCodeMap
from app.config import settings

_client = anthropic.AsyncAnthropic(api_key=settings.anthropicApiKey)
_NEWS_API = "https://m.stock.naver.com/api/news/stock/{code}?pageSize=5&page=1"
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Referer": "https://m.stock.naver.com/",
}
_TOP_N = 5


def _fetchHeadlines(code: str) -> list[str]:
    """네이버 모바일 증권 API에서 종목 뉴스 헤드라인 수집."""
    try:
        resp = requests.get(_NEWS_API.format(code=code), headers=_HEADERS, timeout=5)
        data = resp.json()
        titles = []
        for group in data:
            for item in group.get("items", []):
                title = item.get("titleFull") or item.get("title", "")
                if title:
                    titles.append(title)
        return titles[:5]
    except Exception:
        return []


async def run(df: pd.DataFrame) -> str:
    """종목별 뉴스 헤드라인 수집 후 Claude로 감성 분석 코멘트 생성."""
    if df.empty:
        return "분석할 종목이 없습니다."

    topNames = df["Name"].head(_TOP_N).tolist()
    codeMap = await getCodeMap()

    newsLines: list[str] = []
    for name in topNames:
        code = codeMap.get(name)
        if not code:
            continue
        headlines = await asyncio.to_thread(_fetchHeadlines, code)
        if headlines:
            newsLines.append(f"{name}: {' | '.join(headlines)}")

    if not newsLines:
        return "뉴스 데이터를 가져올 수 없습니다."

    prompt = (
        f"다음은 주식 스크리너를 통과한 종목들의 최근 뉴스 헤드라인입니다:\n\n"
        f"{chr(10).join(newsLines)}\n\n"
        "각 종목별로 뉴스 감성(긍정/중립/부정)을 판단하고 아래 형식으로 작성해 주세요:\n"
        "• 종목명 [긍정/중립/부정]: 주요 뉴스 요약 및 투자 시사점 (1문장)\n\n"
        "마지막에 '📰 뉴스 종합:' 으로 시작하는 전체 요약 1문장을 추가해 주세요. "
        "불필요한 서두 없이 바로 목록부터 시작하세요."
    )

    message = await _client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2048,
        messages=[{"role": "user", "content": prompt}],
    )
    return message.content[0].text
