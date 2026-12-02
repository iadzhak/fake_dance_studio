import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.telegram.bot import app as client, sending_messages
from src.worker import TGInboxWorker
from src.uow import UnitOfWork
from src.core.db import SessionLocal
from src.ai.agent import agent


@asynccontextmanager
async def lifespan(app: FastAPI):
    await client.start(use_qr=True)
    app.state.tg_client = client
    uow = UnitOfWork(SessionLocal)
    inbox = TGInboxWorker(uow, agent)
    inbox_task = asyncio.create_task(inbox.run())
    send_task = asyncio.create_task(sending_messages())
    yield
    inbox_task.cancel()
    send_task.cancel()
    await asyncio.gather(inbox_task, send_task, return_exceptions=True)
    await client.stop()
