import asyncio
from pprint import pprint

from langchain.messages import AIMessage, HumanMessage
from dotenv import load_dotenv

load_dotenv()

from src.dependencies import container
from src.uow import UnitOfWork
from src.domain.message_event import MessageOutgoing
from src.domain.messenger import MessengerType
from src.ai.agent import agent
from src.ai.clock import can_answer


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
                agent_messages = []

                for message in messages:
                    m = message.payload
                    if m['outgoing']:
                        agent_messages.append(AIMessage(m['text']))
                    else:
                        agent_messages.append(HumanMessage(m['text']))

                response = await agent.ainvoke(
                    {'messages': agent_messages},
                    {'configurable': {'thread_id': messages[-1].payload['client_id']}}
                )

                if can_answer(response['handoff']):
                    msg = MessageOutgoing(chat_id=chat_id, text=response['messages'][-1].text)
                    await uow.outbox.create(MessengerType.TG, msg.as_dict())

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
