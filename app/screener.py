from io import StringIO

import pandas as pd
import requests

from app.config import settings

_NAVER_SISE = "https://finance.naver.com/sise"
_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)


def _makeNaverSession(sosok: int) -> requests.Session:
    """PER/PBR/ROE 컬럼 활성화 쿠키 세팅 후 세션 반환."""
    session = requests.Session()
    session.headers["User-Agent"] = _USER_AGENT
    returnUrl = f"{_NAVER_SISE}/sise_market_sum.nhn?sosok={sosok}"
    session.post(
        f"{_NAVER_SISE}/field_submit.nhn",
        data=[
            ("menu", "market_sum"),
            ("returnUrl", returnUrl),
            ("fieldIds", "per"),
            ("fieldIds", "pbr"),
            ("fieldIds", "roe"),
        ],
    )
    return session


def _fetchNaverPage(session: requests.Session, sosok: int, page: int) -> pd.DataFrame:
    resp = session.get(
        f"{_NAVER_SISE}/sise_market_sum.nhn",
        params={"sosok": sosok, "page": page},
        timeout=10,
    )
    resp.encoding = "euc-kr"

    try:
        tables = pd.read_html(StringIO(resp.text))
    except ValueError:
        return pd.DataFrame()

    if len(tables) < 2:
        return pd.DataFrame()

    df = tables[1]

    # 네이버 금융 테이블 0번 컬럼은 순번('#'), 1번이 종목명
    nameCandidates = [c for c in df.columns if "종목" in str(c)]
    nameCol = nameCandidates[0] if nameCandidates else df.columns[1]

    df = df.dropna(subset=[nameCol])
    if nameCol != df.columns[0]:
        df = df.drop(columns=[df.columns[0]])  # 순번 컬럼 제거

    return df.rename(columns={nameCol: "Name"})


def fetchFundamentals() -> pd.DataFrame:
    """KOSPI + KOSDAQ PER/PBR/ROE 수집."""
    allDfs = []
    for sosok, market in [(0, "KOSPI"), (1, "KOSDAQ")]:
        session = _makeNaverSession(sosok)
        for page in range(1, 200):
            df = _fetchNaverPage(session, sosok, page)
            if df.empty:
                break
            df["Market"] = market
            allDfs.append(df)

    if not allDfs:
        return pd.DataFrame()

    combined = pd.concat(allDfs, ignore_index=True)

    for col in ["PER", "PBR", "ROE"]:
        if col in combined.columns:
            combined[col] = pd.to_numeric(combined[col], errors="coerce")

    return combined


def applyFilters(df: pd.DataFrame) -> pd.DataFrame:
    """PER / PBR / ROE 조건으로 종목 필터링."""
    filtered = df[
        (df["PER"] > 0) & (df["PER"] <= settings.perMax) &
        (df["PBR"] > 0) & (df["PBR"] <= settings.pbrMax) &
        (df["ROE"] >= settings.roeMin)
    ].dropna(subset=["PER", "PBR", "ROE"]).copy()
    return filtered.reset_index(drop=True)


def runScreening() -> pd.DataFrame:
    df = fetchFundamentals()
    return applyFilters(df)
