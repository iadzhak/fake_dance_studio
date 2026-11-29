from pyrogram import Client, filters
from pyrogram.types import Message

from src.core.settings import settings
from src.dependencies import container
from src.uow import UnitOfWork
from src.domain.messenger import MessengerType
from src.domain import MessageEvent

app = Client(
    name='client',
    api_id=settings.tg_api_id,
    api_hash=settings.tg_api_hash,
    skip_updates=False
)


@app.on_message(filters=filters.private | filters.bot)  # TODO: only private for production code
async def handle_message(client, message: Message) -> None:
    async with container() as c:
        uow = await c.get(UnitOfWork)
        async with uow:
            student = await uow.clients.get_by_tg(message.chat.username)
            if message.outgoing and student is None:  # case we don't have client and we wrote
                return
            if student is None:  # client wrote us and we need to create it
                student = await uow.clients.create_with_tg(
                    name=message.from_user.first_name,
                    surname=message.from_user.last_name,
                    phone=message.from_user.phone_number,
                    tg_username=message.from_user.username
                )
            if not student.ai_response:  # client is not using ai response
                # don't respond
                return

            if not message.text:
                # message without text
                return

            # save message
            event = MessageEvent(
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


if __name__ == '__main__':
    app.run()
