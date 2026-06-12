from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app.models import user  # noqa: F401
from app.models import saved  # noqa: F401 — register saved_searches + price_alerts tables
from app.routers import search, airports, auth, saves

# Create all tables on startup (safe — skips existing tables)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Chipta.uz API",
    description="Transparent flight price aggregator for Uzbekistan routes",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "null"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(search.router)
app.include_router(airports.router)
app.include_router(saves.router)


@app.get("/health")
async def health():
    return {"status": "ok"}
