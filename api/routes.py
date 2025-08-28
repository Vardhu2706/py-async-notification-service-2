from fastapi import APIRouter, Depends, HTTPException, Query, status
from uuid import UUID
from hashlib import sha256
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from db.models import Notification, NotificationStatus
from .schemes import CreateNotification, NotificationOut
from .deps import get_current_user, require_admin, get_pg_session, publish_message

router = APIRouter(prefix="/api", tags=["notifications"])

QUEUE_NAME = "notifications"

def compute_idem_key(user_id: str, payload: CreateNotification) -> str:
    base = f"{user_id}|{payload.channel}|{payload.to}|{payload.subject or ''}|{payload.body or ''}"
    return sha256(base.encode("utf-8")).hexdigest()

@router.post("/notify", response_model=NotificationOut)
async def create_notification(
    body: CreateNotification,
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_pg_session)
):
    idem = compute_idem_key(user["_id"], body)
    exists = await session.scalar(select(Notification).where(Notification.idempotency_key == idem))
    
    if exists:
        return NotificationOut(**exists.__dict__)
    
    notif = Notification(
        user_id=user["id"],
        channel=body.channel,
        to=str(body.to),
        subject=body.subject,
        body=body.body,
        status=NotificationStatus.QUEUED,
        idempotency_key=idem
    )
    session.add(notif)
    await session.flush() # Get ID
    
    # Publish to queue
    await publish_message(QUEUE_NAME, {"id": str(notif.id)})
    
    return NotificationOut(**notif.__dict__)

@router.get("/status/{id}", response_model=NotificationOut)
async def get_status(
    id: UUID,
    user=Depends(get_current_user),
    session: AsyncSession=Depends(get_pg_session),
):
    notif = await session.get(Notification, id)
    
    if not notif:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Not found"
        )
    
    if user["role"] != "admin" and notif.user_id != user["_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden"
        ) 
    
    return NotificationOut(**notif.__dict__)

@router.get("/jobs", reponse_model=list[NotificationOut])
async def list_jobs(
    limit: int=Query(50, ge=1, le=200),
    user=Depends(get_current_user),
    session: AsyncSession= Depends(get_pg_session),
):
    stmt = select(Notification).order_by(Notification.created_at.desc()).limit(limit)
    if user["role"] != "admin":
        stmt = stmt.where(Notification.user_id == user["_id"])
    rows = (await session.scalars(stmt)).all()
    return [NotificationOut(**r.__dict__) for r in rows]