from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .auth import router as auth_router
from .routes import router as notif_router
from db.models import init_db

app = FastAPI(title="Notif V2")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(notif_router)

@app.on_event("startup")
async def _init():
    await init_db()

@app.get("/healthz")
async def healthz():
    return {"ok": True}