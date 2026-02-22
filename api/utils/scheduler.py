import asyncio
import logging
from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
from dateutil.parser import isoparse

logger = logging.getLogger(__name__)


def send_reminders():
    """Synchronous wrapper that runs the async reminder logic in an event loop."""
    asyncio.run(_send_reminders_async())


async def _send_reminders_async():
    from api.db import astronomical_events
    from api.utils.email import send_subscription_email

    tomorrow_date = (datetime.utcnow() + timedelta(days=1)).date()

    events = astronomical_events.find({
        "$or": [
            {"start_time": {"$exists": True}},
            {"event_date": {"$exists": True}}
        ]
    })

    for event in events:
        raw_date = event.get("start_time") or event.get("event_date")
        if not raw_date:
            continue

        try:
            event_datetime = isoparse(raw_date) if isinstance(raw_date, str) else raw_date
            if event_datetime.date() == tomorrow_date:
                for email in event.get("subscribers", []):
                    await send_subscription_email(email, event["title"])
        except Exception as e:
            logger.error(f"Failed to process event {event.get('_id')}: {e}")


def start_scheduler():
    scheduler = BackgroundScheduler()
    scheduler.add_job(send_reminders, "cron", hour=12)
    scheduler.start()
    logger.info("Scheduler started.")
