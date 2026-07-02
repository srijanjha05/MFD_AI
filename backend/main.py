import logging
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.alerts import webhook_handler
from backend.routers import ai, alerts, analytics, auth, company_posts, competitors, digest, follow_status, ingest, jobs, mfd_accounts, settings
# clients/campaigns routers retired in V2 pivot — do not re-enable (reference old table names)
from backend.scheduler import shutdown_scheduler, start_scheduler

load_dotenv()

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    start_scheduler()
    yield
    shutdown_scheduler()


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(mfd_accounts.router, prefix="/api")
app.include_router(auth.router, prefix="/api")
app.include_router(ingest.router, prefix="/api")
app.include_router(ai.router, prefix="/api")
app.include_router(settings.router, prefix="/api")
app.include_router(jobs.router, prefix="/api")
app.include_router(webhook_handler.router, prefix="/api")
app.include_router(alerts.router, prefix="/api")
app.include_router(company_posts.router, prefix="/api")
app.include_router(follow_status.router, prefix="/api")
app.include_router(competitors.router, prefix="/api")
app.include_router(digest.router, prefix="/api")
app.include_router(analytics.router, prefix="/api")


@app.get("/health")
def health():
    return {"status": "ok", "service": "mfd-ai-platform"}
