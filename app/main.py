import asyncio
import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from fastapi import FastAPI

from agents import dbAgent
from agents.orchestrator import runOrchestration
from app.config import settings
from app.notifier import sendTelegram
from app.screener import runScreening

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="stockScreener")
scheduler = AsyncIOScheduler(timezone="Asia/Seoul")


async def runJob() -> None:
    logger.info("스크리닝 잡 시작")
    df = runScreening()
    messages = await runOrchestration(df)
    for message in messages:
        await sendTelegram(message)
    logger.info(f"스크리닝 완료: {len(df)}종목 발송")


@app.on_event("startup")
async def startupEvent() -> None:
    scheduler.add_job(
        runJob,
        CronTrigger(
            hour=settings.scheduleHour,
            minute=settings.scheduleMinute,
            timezone="Asia/Seoul",
        ),
        id="dailyScreening",
        replace_existing=True,
    )
    scheduler.start()
    logger.info(
        f"스케줄러 등록: 매일 {settings.scheduleHour:02d}:{settings.scheduleMinute:02d} KST"
    )


@app.on_event("shutdown")
async def shutdownEvent() -> None:
    scheduler.shutdown()
    await dbAgent.closePool()


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@app.post("/run")
async def manualRun() -> dict:
    """수동 스크리닝 트리거 (개발/테스트용)."""
    asyncio.create_task(runJob())
    return {"status": "triggered"}
