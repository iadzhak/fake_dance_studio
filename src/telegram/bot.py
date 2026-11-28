from pyrogram import Client, filters
from pyrogram.types import Message

from src.core.settings import settings
from src.dependencies import container
from src.repositories.client import ClientRepo

app = Client(
    name='client',
    api_id=settings.tg_api_id,
    api_hash=settings.tg_api_hash,
    skip_updates=False
)


@app.on_message(filters=filters.private | filters.bot)  # TODO: only private for production code
async def handle_message(client, message: Message) -> None:
    print(str(message))
    print()
    print(repr(message))
    async with container() as c:
        repo = await c.get(ClientRepo)
        student = await repo.get_by_tg(message.chat.username)
        if message.outgoing and student is None:  # case we don't have client and we wrote
            return
        if student is None:  # client wrote us and we need to create it
            student = await repo.create_with_tg(
                name=message.from_user.first_name,
                surname=message.from_user.last_name,
                phone=message.from_user.phone_number,
                tg_username=message.from_user.username
            )
        if not student.ai_response:  # client is not using ai response
            # don't respond
            return

        # debounce here


if __name__ == '__main__':
    app.run()
