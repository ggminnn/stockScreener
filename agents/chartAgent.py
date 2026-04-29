import anthropic
import pandas as pd

from app.config import settings

# 추세·모멘텀 분석 전용 에이전트
_client = anthropic.AsyncAnthropic(api_key=settings.anthropicApiKey)


async def run(df: pd.DataFrame) -> str:
    """섹터 특성·시장 환경 기반 단기 모멘텀 및 리스크 분석 코멘트 생성."""
    if df.empty:
        return "분석할 종목이 없습니다."

    cols = [c for c in ["Name", "Market", "PER", "PBR", "ROE"] if c in df.columns]
    topRows = df[cols].head(10).to_string(index=False)
    prompt = (
        f"다음 종목들은 재무 필터를 통과한 한국 상장주식입니다:\n\n"
        f"{topRows}\n\n"
        "각 종목을 아래 형식으로 작성해 주세요:\n"
        "• 종목명: 업종 특성·시장 환경(금리·환율·수급) 기반 단기 모멘텀 및 리스크 (1문장)\n\n"
        "모든 종목 작성 후 마지막에 '🌐 시장 분위기:' 로 시작하는 전반적 시장 요약 1문장을 추가해 주세요. "
        "불필요한 서두 없이 바로 목록부터 시작하세요."
    )

    message = await _client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2048,
        messages=[{"role": "user", "content": prompt}],
    )
    return message.content[0].text
