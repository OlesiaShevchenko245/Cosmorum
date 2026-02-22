from datetime import datetime, timedelta
import os
import logging
from fastapi import APIRouter
from fastapi_mail import FastMail, MessageSchema, ConnectionConfig, MessageType
from dotenv import load_dotenv
from typing import cast
from pydantic import SecretStr

from api.models import EmailSchema

load_dotenv()


def env_required(name: str) -> str:
    v = os.getenv(name)
    if not v:
        raise ValueError(f"{name} must be set in environment variables")
    return v


MAIL_USERNAME: str = env_required("MAIL_USERNAME")
MAIL_PASSWORD: SecretStr = SecretStr(env_required("MAIL_PASSWORD"))
MAIL_FROM: str = env_required("MAIL_FROM")
MAIL_SERVER: str = os.getenv("MAIL_SERVER", "smtp.gmail.com")
MAIL_PORT: int = int(os.getenv("MAIL_PORT", "587"))

conf = ConnectionConfig(
    MAIL_USERNAME=MAIL_USERNAME,
    MAIL_PASSWORD=MAIL_PASSWORD,
    MAIL_FROM=MAIL_FROM,
    MAIL_PORT=MAIL_PORT,
    MAIL_SERVER=MAIL_SERVER,
    MAIL_FROM_NAME="Cosmorum",
    MAIL_STARTTLS=True,
    MAIL_SSL_TLS=False,
    USE_CREDENTIALS=True,
    VALIDATE_CERTS=True,
)

router = APIRouter()


async def send_email(email: EmailSchema) -> None:
    try:
        message = MessageSchema(
            subject=email.subject,
            recipients=cast(list, [str(email.email)]),
            body=email.body,
            subtype=MessageType.plain,
        )
        fm = FastMail(conf)
        await fm.send_message(message)
        logging.info(f"Email sent to {email.email}")
    except Exception as e:
        logging.error(f"Failed to send email to {email.email}: {e}")


async def send_subscription_email(user_email: str, event_title: str) -> None:
    await send_email(EmailSchema(
        email=user_email,
        subject="Subscription to Astronomical Event",
        body=f"Hello from the Cosmorum team! You've successfully subscribed to the event: {event_title}"
    ))


async def send_event_notifications() -> None:
    """
    Send reminder emails for events happening tomorrow.
    Moved here from db.py to avoid circular imports.
    """
    from api.db import astronomical_events

    today = datetime.utcnow()
    tomorrow = today + timedelta(days=1)
    start_of_day = tomorrow.replace(hour=0, minute=0, second=0, microsecond=0)
    end_of_day = tomorrow.replace(hour=23, minute=59, second=59, microsecond=999999)

    upcoming_events = astronomical_events.find({
        "event_date": {"$gte": start_of_day, "$lt": end_of_day}
    })

    for event in upcoming_events:
        title = event.get("title", "Event")
        for subscriber in event.get("subscribers", []):
            await send_email(EmailSchema(
                email=subscriber,
                subject=f"Reminder: Upcoming Event - {title}",
                body=(
                    "Dear subscriber,\n\n"
                    f"This is a reminder about the upcoming event: {title}\n\n"
                    f"Event Date: {event.get('event_date', 'N/A')}\n"
                    f"Description: {event.get('description', 'N/A')}\n\n"
                    f"For more details, visit: {event.get('source_url', 'N/A')}\n\n"
                    "Best regards,\nCosmorum Team"
                )
            ))


async def send_event_reminders() -> None:
    """Send reminder emails for events with start_time happening tomorrow."""
    from api.db import astronomical_events

    tomorrow = datetime.utcnow().date() + timedelta(days=1)
    start = datetime.combine(tomorrow, datetime.min.time())
    end = datetime.combine(tomorrow, datetime.max.time())

    events = astronomical_events.find({
        "start_time": {"$gte": start.isoformat(), "$lte": end.isoformat()},
        "subscribers": {"$exists": True, "$ne": []}
    })

    for event in events:
        title = event.get("title", "Astronomical Event")
        date_str = event.get("start_time", "")
        link = event.get("link", "")

        for subscriber_email in event.get("subscribers", []):
            await send_email(EmailSchema(
                email=subscriber_email,
                subject="Reminder: Upcoming Astronomical Event Tomorrow",
                body=f"Reminder: '{title}' is happening on {date_str}.\n\nMore info: {link}"
            ))


@router.get("/send-reminders")
async def trigger_reminders():
    await send_event_reminders()
    return {"message": "Reminder emails sent."}