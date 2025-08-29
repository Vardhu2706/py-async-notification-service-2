import asyncio, json, os, random
from datetime import datetime, timezone
from uuid import UUID
import aio_pika
import os, aiosmtplib
from sqlalchemy.ext.asyncio import AsyncSession
from db.models import SessionLocal, Notification, NotificationStatus
from api.settings import settings
from email.message import EmailMessage
from dotenv import load_dotenv
load_dotenv()

MAX_ATTEMPTS = 5
QUEUE_NAME = "notifications"

async def get_session() -> AsyncSession:
    return SessionLocal()

async def process_notification(session, notif) -> bool:
    # Mock success for non-email channels
    if notif.channel != "email":
        return True

    from_addr = os.getenv("DEFAULT_FROM", "demo@notifv2.local")
    to_addr = (notif.to or "").strip()  # be safe

    # Build a proper email
    msg = EmailMessage()
    msg["Subject"] = (notif.subject or "Hello").strip()
    msg["From"] = from_addr
    msg["To"] = to_addr
    msg.set_content((notif.body or "").strip())

    try:
        await aiosmtplib.send(
            msg,
            recipients=[to_addr],
            hostname=settings.SMTP_HOST,                 
            port=int(settings.SMTP_PORT or 2525),
            username=settings.SMTP_USER,
            password=settings.SMTP_PASS,
            start_tls=True,
        )
        return True
    except Exception as e:
        notif.last_error = str(e)[:500]
        return False

async def handle_message(body: bytes):
    payload = json.loads(body.decode("utf-8"))
    notif_id = UUID(payload["id"])

    async with SessionLocal() as session:
        notif = await session.get(Notification, notif_id)
        if not notif:
            return
        # idempotency at worker: don't resend terminal states
        if notif.status in (NotificationStatus.SENT, NotificationStatus.DLQ):
            return

        ok = await process_notification(session, notif)
        notif.attempts += 1
        notif.updated_at = datetime.now(timezone.utc)

        if ok:
            notif.status = NotificationStatus.SENT
            notif.last_error = None
        else:
            if notif.attempts >= MAX_ATTEMPTS:
                notif.status = NotificationStatus.DLQ
                if not notif.last_error:
                    notif.last_error = "max attempts exceeded"
            else:
                notif.status = NotificationStatus.RETRYING
                if not notif.last_error:
                    notif.last_error = "transient failure"

        await session.commit()

        # retry with exponential backoff + jitter
        if not ok and notif.status != NotificationStatus.DLQ:
            attempt = notif.attempts
            delay = min(60, (2 ** attempt)) + random.uniform(-0.3, 0.3)
            await asyncio.sleep(delay)
            await publish_again({"id": str(notif.id)})

async def publish_again(payload: dict):
    conn = await aio_pika.connect_robust(settings.RABBIT_URL)
    try:
        ch = await conn.channel()
        await ch.declare_queue(QUEUE_NAME, durable=True)
        msg = aio_pika.Message(body=json.dumps(payload).encode("utf-8"))
        await ch.default_exchange.publish(msg, routing_key=QUEUE_NAME)
    finally:
        await conn.close()

async def main():
    connection = await aio_pika.connect_robust(settings.RABBIT_URL)
    channel = await connection.channel()
    queue = await channel.declare_queue(QUEUE_NAME, durable=True)
    async with queue.iterator() as qit:
        async for message in qit:
            async with message.process():
                await handle_message(message.body)

if __name__ == "__main__":
    asyncio.run(main())