from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.telegram.bot import app as client


@asynccontextmanager
async def lifespan(app: FastAPI):
    await client.start(use_qr=True)
    app.state.tg_client = client
    yield
    await client.stop()
