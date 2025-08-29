from bson import ObjectId
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import APIRouter, Depends, HTTPException, Query, status
from .deps import get_current_user, get_pg_session, publish_message, get_mongo
from .schemes import CreateNotification, NotificationOut
from db.models import Notification, NotificationStatus
from hashlib import sha256
from uuid import UUID

router = APIRouter(prefix="/api", tags=["notifications"])

def compute_idem_key(user_id: str, payload: CreateNotification) -> str:
    base = f"{user_id}|{payload.channel}|{payload.to}|{payload.subject or ''}|{payload.body or ''}"
    return sha256(base.encode("utf-8")).hexdigest()

@router.post("/notify", response_model=NotificationOut)
async def create_notification(
    body: CreateNotification,
    user = Depends(get_current_user),
    session: AsyncSession = Depends(get_pg_session),
):
    idem = compute_idem_key(user["id"], body)
    exists = await session.scalar(select(Notification).where(Notification.idempotency_key == idem))
    if exists:
        # include created_by on response
        return NotificationOut(**exists.__dict__, created_by=user["email"])

    notif = Notification(
        user_id=user["id"],
        channel=body.channel,
        to=str(body.to),
        subject=body.subject,
        body=body.body,
        status=NotificationStatus.QUEUED,
        idempotency_key=idem,
    )
    session.add(notif)
    await session.flush()

    await publish_message("notifications", {"id": str(notif.id)})

    return NotificationOut(**notif.__dict__, created_by=user["email"])

@router.get("/status/{id}", response_model=NotificationOut)
async def get_status(
    id: UUID,
    user = Depends(get_current_user),
    session: AsyncSession = Depends(get_pg_session),
    mdb = Depends(get_mongo),
):
    notif = await session.get(Notification, id)
    if not notif:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    if user["role"] != "admin" and notif.user_id != user["id"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")

    creator = await mdb["users"].find_one({"_id": ObjectId(notif.user_id)})
    created_by = creator.get("email") if creator else None
    return NotificationOut(**notif.__dict__, created_by=created_by)

@router.get("/jobs", response_model=list[NotificationOut])
async def list_jobs(
    limit: int = Query(50, ge=1, le=200),
    user = Depends(get_current_user),
    session: AsyncSession = Depends(get_pg_session),
    mdb = Depends(get_mongo),
):
    stmt = select(Notification).order_by(Notification.created_at.desc()).limit(limit)
    if user["role"] != "admin":
        stmt = stmt.where(Notification.user_id == user["id"])
    rows = (await session.scalars(stmt)).all()

    # pull all creator emails in one shot
    user_ids = list({r.user_id for r in rows})
    id_map = {uid: ObjectId(uid) for uid in user_ids if len(uid) == 24}
    emails = {}
    if id_map:
        cursor = mdb["users"].find({"_id": {"$in": list(id_map.values())}}, {"email": 1})
        async for doc in cursor:
            emails[str(doc["_id"])] = doc.get("email")

    return [NotificationOut(**r.__dict__, created_by=emails.get(r.user_id)) for r in rows]
