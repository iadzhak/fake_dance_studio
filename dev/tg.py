import asyncio

from pyrogram import Client
from pyrogram.types import Message

app = Client(
    'Stella Artois',
)

chat_id = 390739712


@app.on_message()
async def read(client, message: Message):
    global chat_id
    print('>>>', message.text)


def get_input() -> str:
    return input()


async def send_message():
    while msg := await asyncio.to_thread(get_input):
        await app.send_message(chat_id, msg)


async def main():
    async with app:
        await send_message()


if __name__ == '__main__':
    asyncio.run(main())
