import anthropic
import pandas as pd

from app.config import settings

# 재무 지표 분석 전용 에이전트
_client = anthropic.AsyncAnthropic(api_key=settings.anthropicApiKey)


async def run(df: pd.DataFrame) -> str:
    """PER/PBR/ROE 재무 지표 기반 종목 분석 코멘트 생성."""
    if df.empty:
        return "오늘 조건을 충족하는 종목이 없습니다."

    topRows = df.head(10).to_string(index=False)
    prompt = (
        f"다음은 오늘 PER/PBR/ROE 조건을 통과한 한국 상장 종목 목록입니다.\n\n"
        f"{topRows}\n\n"
        "각 종목을 아래 형식으로 작성해 주세요:\n"
        "• 종목명: 재무 지표 기반 투자 관점 코멘트 (1~2문장)\n\n"
        "모든 종목 작성 후 마지막에 '📝 종합 요약:' 으로 시작하는 전체 요약 2문장을 추가해 주세요. "
        "불필요한 서두 없이 바로 목록부터 시작하세요."
    )

    message = await _client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2048,
        messages=[{"role": "user", "content": prompt}],
    )
    return message.content[0].text
