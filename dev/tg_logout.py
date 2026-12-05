import asyncio

from dotenv import load_dotenv

from pyrogram.errors import RPCError

load_dotenv()


async def main():
    from src.telegram.bot import app
    try:
        async with app:
            await app.log_out()
    except RPCError as e:
        print(e)
    else:
        print('Logout completed')


if __name__ == "__main__":
    asyncio.run(main())
