from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger


def create_scheduler():
    scheduler = BackgroundScheduler(timezone="UTC")

    def daily():
        print("[SC Scheduler] Starting daily collection for all 5 entities...")
        from backend.sa.pipeline.runner import Runner
        Runner().run()

    def weekly():
        print("[SC Scheduler] Recomputing weekly summaries...")
        from backend.sa.pipeline.runner import Runner
        Runner().recompute_all_summaries()

    # Daily at 10:30am IST (05:00 UTC)
    scheduler.add_job(
        daily,
        CronTrigger(hour=5, minute=0),
        id="sc_daily",
        name="SC Daily Collection (all entities)"
    )

    # Every Monday at 11am IST (05:30 UTC)
    scheduler.add_job(
        weekly,
        CronTrigger(day_of_week="mon", hour=5, minute=30),
        id="sc_weekly",
        name="SC Weekly Summary Recompute"
    )

    return scheduler
