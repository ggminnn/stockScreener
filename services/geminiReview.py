import os
import sys
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

_API_KEY = os.getenv("GEMINI_API_KEY")
_GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta"
    "/models/gemini-2.0-flash:generateContent?key={key}"
)
_AGENTS_DIR = Path(__file__).parent.parent / "agents"
# 파일 간 요청 사이 대기 시간 (free tier RPM 제한 방지)
_REQUEST_INTERVAL = 5


def collectFiles() -> list[tuple[str, str]]:
    """agents/ 폴더의 모든 .py 파일을 (파일명, 코드) 리스트로 반환."""
    return [
        (path.name, path.read_text(encoding="utf-8"))
        for path in sorted(_AGENTS_DIR.glob("*.py"))
    ]


def callGemini(fileName: str, code: str) -> str:
    """단일 파일에 대해 Gemini API 코드 리뷰 요청."""
    prompt = (
        f"다음은 Python 주식 스크리너 프로젝트의 `{fileName}` 파일입니다.\n"
        "아래 항목으로 한국어로 코드 리뷰를 작성해주세요.\n\n"
        "1. 🐛 버그 가능성: 잠재적 버그, 예외 처리 미흡 부분\n"
        "2. 🔤 camelCase 준수 여부: 변수명·함수명은 camelCase, 클래스는 PascalCase, 상수는 UPPER_SNAKE_CASE\n"
        "3. ✨ 개선점: 성능·가독성·구조 개선 제안\n\n"
        f"```python\n{code}\n```"
    )

    # 429 시 최대 3회 exponential backoff 재시도
    for attempt in range(3):
        resp = requests.post(
            _GEMINI_URL.format(key=_API_KEY),
            json={"contents": [{"parts": [{"text": prompt}]}]},
            timeout=60,
        )
        if resp.status_code == 429 and attempt < 2:
            wait = 30 * (2 ** attempt)
            print(f"  ⏳ Rate limit — {wait}초 후 재시도 ({attempt + 1}/3)...")
            time.sleep(wait)
            continue
        resp.raise_for_status()
        return resp.json()["candidates"][0]["content"]["parts"][0]["text"]


def main() -> None:
    if not _API_KEY:
        print("❌ GEMINI_API_KEY 가 .env 에 없습니다.")
        sys.exit(1)

    files = collectFiles()
    print(f"📂 agents/ 파일 {len(files)}개를 파일별로 순차 리뷰합니다.\n")

    results: list[str] = []
    for i, (fileName, code) in enumerate(files):
        print(f"🤖 [{i + 1}/{len(files)}] {fileName} 리뷰 중...")
        try:
            review = callGemini(fileName, code)
            results.append(f"## {fileName}\n\n{review}")
        except Exception as e:
            results.append(f"## {fileName}\n\n❌ 오류: {e}")

        # 마지막 파일이 아니면 요청 간 대기
        if i < len(files) - 1:
            time.sleep(_REQUEST_INTERVAL)

    print("\n" + "=" * 60)
    print("📋 Gemini 코드 리뷰 결과")
    print("=" * 60 + "\n")
    print("\n\n---\n\n".join(results))


if __name__ == "__main__":
    main()
