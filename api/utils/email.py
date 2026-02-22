from datetime import datetime, timedelta
import os
import logging
from fastapi import APIRouter
from fastapi_mail import FastMail, MessageSchema, ConnectionConfig, MessageType
from dotenv import load_dotenv
from typing import cast
from pydantic import SecretStr, EmailStr

from api.models import EmailSchema

load_dotenv()

def env_required(name: str) -> str:
    v = os.getenv(name)
    if not v:
        raise ValueError(f"{name} must be set in environment variables")
    return v

MAIL_USERNAME: str = env_required("MAIL_USERNAME")
MAIL_PASSWORD: SecretStr = SecretStr(env_required("MAIL_PASSWORD"))
MAIL_FROM = cast(str, env_required("MAIL_FROM"))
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

async def send_subscription_email(user_email: str, event_title: str):
    email = EmailSchema(
        email=user_email,
        subject="Subscription to Astronomical Event",
        body=f"Hello from the Cosmorum team! You've successfully subscribed to the event: {event_title}"
    )
    await send_email(email)


async def send_event_reminders():
    """Send reminder emails for events happening tomorrow."""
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
            body = f"Reminder: '{title}' is happening on {date_str}.\n\nMore info: {link}"
            await send_email(EmailSchema(
                email=subscriber_email,
                subject="Reminder: Upcoming Astronomical Event Tomorrow",
                body=body
            ))


@router.get("/send-reminders")
async def trigger_reminders():
    await send_event_reminders()
    return {"message": "Reminder emails sent."}
