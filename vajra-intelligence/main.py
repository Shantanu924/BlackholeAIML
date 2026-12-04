"""
main.py — FastAPI application entry point for the VAJRA Intelligence Layer.

Run with:
    uvicorn main:app --reload --port 8100

API docs:  http://localhost:8100/docs
Health:    http://localhost:8100/intelligence/health
Adapters:  http://localhost:8100/intelligence/adapters
"""
from __future__ import annotations

import logging
import sys
import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Ensure the package root is on sys.path so sub-packages resolve correctly
sys.path.insert(0, str(Path(__file__).parent))

from api.routes import router
from config import settings
from intelligence.evidence import init_db
from intelligence.correlation import init_db as init_incident_db
from polling import poll_once

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%SZ",
)
logger = logging.getLogger("vajra.intelligence.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(
        "VAJRA Intelligence Layer starting (mode=%s).",
        "LIVE" if settings.vajra_live else "SIMULATED",
    )
    init_db()
    init_incident_db()
    logger.info("Advisory evidence DB initialised.")
    stop = asyncio.Event()
    async def poll_loop() -> None:
        while not stop.is_set():
            try:
                await asyncio.to_thread(poll_once, settings.POLL_BATCH_SIZE)
            except Exception:
                logger.exception("Background source polling failed")
            try:
                await asyncio.wait_for(stop.wait(), timeout=settings.POLL_INTERVAL_SECONDS)
            except asyncio.TimeoutError:
                pass
    task = asyncio.create_task(poll_loop())
    yield
    stop.set()
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)
    logger.info("VAJRA Intelligence Layer shutting down.")


app = FastAPI(
    title="VAJRA Intelligence Layer",
    description=(
        "AI/ML + Blockchain intelligence layer that attaches to the real VAJRA runtime.\n\n"
        "**AI decisions are ADVISORY only.** Cybersecurity enforcement authority is VAJRA.\n\n"
        "All adapters show **LIVE** or **SIMULATED** status — never fakes live data.\n\n"
        "Set `VAJRA_INTERNAL_URL` in `.env` to flip from SIMULATED → LIVE mode."
    ),
    version=settings.SERVICE_VERSION,
    lifespan=lifespan,
)

# CORS — allow dashboard and external clients
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in settings.CORS_ORIGINS.split(",")
        if origin.strip()
    ],
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Accept", "Content-Type", "Authorization"],
)

app.include_router(router)


@app.get("/", include_in_schema=False)
def root() -> dict:
    return {
        "service": settings.SERVICE_NAME,
        "version": settings.SERVICE_VERSION,
        "docs": "/docs",
        "health": "/intelligence/health",
        "adapters": "/intelligence/adapters",
        "mode": "LIVE" if settings.vajra_live else "SIMULATED",
    }


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True,
    )
