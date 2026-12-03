from dishka.integrations.base import wrap_injection, FromDishka
from dotenv import load_dotenv

load_dotenv()
from repositories import TeacherRepo
from src.dependencies import container


def inject(func):
    return wrap_injection(
        func=func,
        is_async=True,
        container_getter=lambda args, kwargs: container,
        manage_scope=True
    )


if __name__ == '__main__':
    import asyncio


    async def main(service: FromDishka[TeacherRepo]):
        print(await service.get_all())


    asyncio.run(main())
