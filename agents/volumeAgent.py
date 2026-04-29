import asyncio
from datetime import datetime, timedelta

import pandas as pd
import FinanceDataReader as fdr

from agents.stockUtils import getCodeMap

_TOP_N = 5
_SURGE_THRESHOLD = 2.0  # 전일 대비 2배 이상을 급등으로 정의


def _fetchVolume(code: str) -> pd.DataFrame:
    """최근 거래일 거래량 데이터 수집 (주말·공휴일 포함 여유 기간 조회)."""
    start = (datetime.today() - timedelta(days=20)).strftime("%Y-%m-%d")
    df = fdr.DataReader(code, start=start)
    return df[["Volume"]].dropna().tail(5)


def _calcRatio(volDf: pd.DataFrame) -> float:
    """최근 완료 거래일 기준 전일 대비 거래량 비율 계산."""
    if len(volDf) < 2:
        return 1.0
    prev = volDf["Volume"].iloc[-2]
    latest = volDf["Volume"].iloc[-1]
    if prev == 0:
        return 1.0
    return latest / prev


async def run(df: pd.DataFrame) -> str:
    """전일 대비 거래량 2배 이상 급등 종목 감지 코멘트 생성."""
    if df.empty:
        return "분석할 종목이 없습니다."

    topNames = df["Name"].head(_TOP_N).tolist()
    codeMap = await getCodeMap()

    results: list[str] = []
    for name in topNames:
        code = codeMap.get(name)
        if not code:
            results.append(f"• {name}: 코드 조회 실패")
            continue
        try:
            volDf = await asyncio.to_thread(_fetchVolume, code)
            ratio = _calcRatio(volDf)
            label = "🔥 급등" if ratio >= _SURGE_THRESHOLD else "➡ 보통"
            pct = int((ratio - 1) * 100)
            results.append(f"• {name} [{label}]: 전일 대비 {ratio:.1f}배 ({pct:+d}%)")
        except Exception:
            results.append(f"• {name}: 데이터 조회 실패")

    surgeCount = sum(1 for r in results if "급등" in r)
    summary = f"\n📊 거래량 요약: {len(results)}개 종목 중 {surgeCount}개 급등 감지"
    return "\n".join(results) + summary
