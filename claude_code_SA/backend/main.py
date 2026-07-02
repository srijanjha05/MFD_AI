import os
from contextlib import asynccontextmanager
from dotenv import load_dotenv

load_dotenv(
    dotenv_path=os.path.join(os.path.dirname(__file__), '../.env'),
    override=True
)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers.sentiment import router as sentiment_router
from routers.jobs import router as jobs_router
from routers.scraper import router as scraper_router
from routers.email import router as email_router
from routers.news import router as news_router
from scheduler import create_scheduler

_scheduler = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _scheduler
    _scheduler = create_scheduler()
    _scheduler.start()
    print("[SC] Backend started on port 8002")
    print("[SC] Monitoring 3 entities: Compoundexpress, Investwell, RedVision")
    yield
    if _scheduler:
        _scheduler.shutdown()


app = FastAPI(
    title="MFD Competitive Sentiment API",
    description="Sentiment analysis for Compoundexpress and 6 competitors",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3002"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(sentiment_router, prefix="/api/sentiment")
app.include_router(jobs_router, prefix="/api/jobs")
app.include_router(scraper_router, prefix="/api/scraper")
app.include_router(email_router, prefix="/api/email")
app.include_router(news_router, prefix="/api/news")


@app.get("/api/health")
def health():
    from entities import ENTITY_NAMES
    return {
        "status": "ok",
        "service": "sc-sentiment",
        "port": 8002,
        "entities": ENTITY_NAMES
    }
