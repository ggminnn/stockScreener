import httpx

from app.config import settings

_TELEGRAM_URL = "https://api.telegram.org/bot{token}/sendMessage"


async def sendTelegram(text: str) -> None:
    url = _TELEGRAM_URL.format(token=settings.telegramBotToken)
    payload = {
        "chat_id": settings.telegramChatId,
        "text": text,
        "parse_mode": "HTML",
    }
    async with httpx.AsyncClient() as client:
        response = await client.post(url, json=payload, timeout=10)
        if not response.is_success:
            raise RuntimeError(f"Telegram {response.status_code}: {response.text}")
        response.raise_for_status()
