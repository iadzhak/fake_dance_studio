import asyncio
import random

from pyrogram import Client, filters
from pyrogram.types import Message
from pyrogram.errors import RPCError, FloodWait

from src.core.settings import settings
from src.dependencies import container
from src.uow import UnitOfWork
from src.domain.messenger import MessengerType
from src.domain import MessageIncoming
from src.telegram.storage import AsyncPostgresStorage
from src.core.logging import get_logger

logger = get_logger('Telegram')

app = Client(
    name=settings.tg_session_name,
    api_id=settings.tg_api_id,
    api_hash=settings.tg_api_hash,
    bot_token=settings.tg_bot_token,
    skip_updates=False,
    storage_engine=AsyncPostgresStorage(settings.tg_session_name)
)


@app.on_message(filters=filters.private)
async def handle_message(client, message: Message) -> None:
    if message.outgoing:
        logger.info('Перехваченное сообщение для %s', message.chat.id)
    else:
        logger.info('Входящее сообщение от %s', message.chat.id)
        print(type(message.chat.id))
    async with container() as c:
        uow = await c.get(UnitOfWork)
        async with uow:
            student = await uow.clients.get_by_tg(message.chat.id)
            if message.outgoing and student is None:  # case we don't have client and we wrote
                return
            if student is None:  # client wrote us and we need to create it
                student = await uow.clients.create_with_tg(
                    name=message.from_user.first_name,
                    surname=message.from_user.last_name,
                    phone=message.from_user.phone_number,
                    tg_id=message.from_user.id
                )
            if not student.ai_response:  # client is not using ai response
                # don't respond
                await uow.commit()
                return

            if not message.text:
                # message without text
                return

            # save message
            event = MessageIncoming(
                client_id=student.id,
                text=message.text,
                outgoing=message.outgoing
            )
            await uow.inbox.create(
                messenger=MessengerType.TG,
                chat_id=str(message.chat.id),
                message_id=str(message.id),
                payload=event.as_dict()
            )
            await uow.commit()


async def outbox_worker():
    async with container() as c:
        uow = await c.get(UnitOfWork)
        async with uow:
            event = await uow.outbox.get_one_pending(MessengerType.TG)
            if event is None:
                return
            try:
                await app.send_message(
                    chat_id=int(event.payload['chat_id']),
                    text=event.payload['text']
                )
                logger.info('Сообщение %s успешно отправлено в чат %s', event.id, event.payload['chat_id'])
                await uow.outbox.mark_success(event.id)
                await uow.commit()
            except RPCError as e:
                logger.error('Ошибка отправки сообщения %s: %s', event.id, e)
                await uow.outbox.mark_failed(event.id, str(e))
                await uow.commit()
            except Exception as e:
                raise


async def sending_messages():
    while True:
        try:
            await outbox_worker()
            await asyncio.sleep(random.randint(5, 10))  # jitter sleep
        except Exception as e:
            logger.error(e)
        except asyncio.CancelledError:
            break
