from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext
from datetime import datetime, timedelta, timezone
from jose import jwt
from bson import ObjectId
from .settings import settings
from .deps import get_mongo

router = APIRouter(prefix="/auth", tags=["auth"])
pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")

class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    sub: str
    role: str
    exp: int
    
def _hash(p: str) -> str: return pwd_ctx.hash(p)
def _verify(p: str, h: str) -> bool: return pwd_ctx.verify(p, h)

async def seed_users(db):
    
    users = db["users"]
    await users.create_index("email", unique=True)
    
    if not await users.find_one({"email": "admin@example.com"}):
        await users.insert_one({
            "email": "admin@example.com", 
            "password_hash": _hash("admin123"),
            "roles": ["admin"],
            "created_at": datetime.now(timezone.utc)
        })
    
    if not await users.find_one({"email": "user@example.com"}):
        await users.insert_one({
            "email": "user@example.com", 
            "password_hash": _hash("user123"),
            "roles": ["user"],
            "created_at": datetime.now(timezone.utc)
        })
        
@router.on_event("startup")
async def _seed():
    from .deps import get_mongo
    async for db in get_mongo():
        await seed_users(db); break
    
@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, db=Depends(get_mongo)):
    
    users = db["users"]
    doc = await users.find_one({"email": payload.email})
    
    if not doc or not _verify(payload.password, doc["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
        
    role = "admin" if "admin" in doc.get("roles", []) else "user"
    exp = datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    
    token = jwt.encode({
        "sub": str(doc["_id"]),
        "role": role,
        "exp": exp,
        },
        settings.JWT_SECRET,
        algorithm=settings.JWT_ALG
    )
    
    return TokenResponse(
        access_token=token,
        sub=str(doc["_id"]),
        role=role,
        exp=int(exp.timestamp())
    )