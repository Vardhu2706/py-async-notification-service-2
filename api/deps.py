from motor.motor_asyncio import AsyncIOMotorClient
from typing import Optional
from fastapi import Header, HTTPException, status
from jose import jwt, JWTError
from datetime import datetime, timezone
from bson import ObjectId
from .settings import settings

from contextlib import asynccontextmanager
from sqlalchemy.ext.asyncio import AsyncSession
from db.models import SessionLocal

import aio_pika
from api.settings import settings

_mongo_client: AsyncIOMotorClient | None = None

async def get_mongo():
    global _mongo_client
    if _mongo_client is None:
        _mongo_client = AsyncIOMotorClient(settings.MONGO_URI)
    yield _mongo_client[settings.MONGO_DB]
    
async def get_current_user(authorization: Optional[str] = Header(default=None), db = get_mongo()):
    
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer token"
        )
    
    token = authorization.split(" ", 1)[1]
    
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALG])
        sub, role, exp = payload.get("sub"), payload.get("role"), payload.get("exp")
        
        if not sub or not role or not exp:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )
        if datetime.now(timezone.utc).timestamp() > exp:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token expired"
            )
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )
    
    user = await db["users"].find_one({"id": ObjectId(sub)})
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )
    return {
        "id": str(user["_id"]),
        "email": user["email"],
        "role": "admin" if "admin" in user.get("roles", []) else "user"
    }
    
def require_admin(user = get_current_user):
    if user["role"] != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin only"
        )
    
    return user

@asynccontextmanager
async def get_pg_session():
    session: AsyncSession = SessionLocal()
    try:
        yield session
        await session.commit()
    except:
        await session.rollback()
        raise
    finally:
        await session.close()
        
async def publish_message(queue_name: str, payload: dict):
    connection = await aio_pika.connect_robust(settings.RABBIT_URL)
    try:
        channel = await connection.channel()
        q = await channel.declare_queue(queue_name, duarble=True)
        msg = aio_pika.Message(body=str(payload).encode("utf-8"))
        await channel.default_exchange.publish(msg, routing_key=q.name)
    finally:
        await connection.close()