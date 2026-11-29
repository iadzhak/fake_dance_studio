import asyncio
from pprint import pprint

from dotenv import load_dotenv

load_dotenv()

from src.dependencies import container
from src.uow import UnitOfWork
from src.domain.messenger import MessengerType


async def tg_worker():
    async with container() as c:
        uow = await c.get(UnitOfWork)
        async with uow:
            chat_ids = await uow.inbox.get_debounce_chat_ids(MessengerType.TG)
            for chat_id in chat_ids:
                key = f'{MessengerType.TG}:{chat_id}'
                if not await uow.get_advisory_lock(key):
                    continue
                messages = await uow.inbox.get_by_messenger_chat_id(MessengerType.TG, chat_id)
                for message in messages:
                    pprint(message.payload)
                ids = [m.id for m in messages]
                await uow.inbox.mark_success(ids)
                break
            await uow.commit()


async def main():
    while True:
        await tg_worker()
        await asyncio.sleep(5)


if __name__ == '__main__':
    asyncio.run(main())
