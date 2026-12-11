from celery import Celery
from celery.schedules import crontab
from config import Config

celery_app = Celery(
    "trekmate",
    broker=Config.CELERY_BROKER_URL,
    backend=Config.CELERY_RESULT_BACKEND,
    include=["tasks.jobs"],
)

celery_app.conf.update(
    timezone="Asia/Kolkata",
    enable_utc=True,
    beat_schedule={
        "daily-upcoming-trek-reminders": {
            "task": "tasks.jobs.send_daily_trek_reminders",
            "schedule": crontab(hour=8, minute=0),
        },
        "monthly-admin-activity-report": {
            "task": "tasks.jobs.generate_monthly_activity_report",
            "schedule": crontab(day_of_month=1, hour=9, minute=0),
        },
    },
)
