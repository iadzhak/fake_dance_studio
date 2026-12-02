import asyncio

from langchain.messages import AIMessage, HumanMessage
from langgraph.config import RunnableConfig
from langgraph.graph.state import CompiledStateGraph

from src.dependencies import container
from src.uow import UnitOfWork
from src.domain.message_event import MessageOutgoing
from src.domain.messenger import MessengerType
from src.ai.agent import agent
from src.ai.clock import can_answer, set_handoff
from src.core.logging import get_logger
from src.ai.state import State

logger = get_logger('Inbox')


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

                state = {}
                for message in messages:
                    m = message.payload
                    if m['outgoing']:
                        agent_messages.append(AIMessage(m['text']))
                        state['handoff'] = set_handoff()  # set handoff if it is outgoing
                    else:
                        agent_messages.append(HumanMessage(m['text']))

                state['messages'] = agent_messages
                response = await agent.ainvoke(
                    state,
                    {'configurable': {'thread_id': messages[-1].payload['client_id']}}
                )

                if can_answer(response['handoff']):
                    msg = MessageOutgoing(chat_id=chat_id, text=response['messages'][-1].text)
                    await uow.outbox.create(MessengerType.TG, msg.as_dict())

                ids = [m.id for m in messages]
                await uow.inbox.mark_success(ids)
                break
            await uow.commit()


async def inbox_worker():
    while True:
        try:
            await tg_worker()
            await asyncio.sleep(5)
        except Exception as e:
            logger.error(e)
        except asyncio.CancelledError:
            break


class InboxWorker:
    TIMEOUT: int = 5

    def __init__(self, uow: UnitOfWork, agent: CompiledStateGraph, timeout: int = TIMEOUT):
        self._uow = uow
        self._agent = agent
        self._timeout = timeout

    async def _run_once(self):
        chat_id = await self._get_chat_id()
        if not chat_id:
            return
        logger.info('Обработка чата: %s', chat_id)
        messages = await self._uow.inbox.get_by_messenger_chat_id(MessengerType.TG, chat_id)
        message_ids = [m.id for m in messages]
        try:
            response = await self._generate_response(chat_id, messages)
        except Exception as e:
            logger.error('Ошибка обработки чата: %s. %s', chat_id, e)
            await self._uow.inbox.mark_failed(message_ids, str(e))
            return
        if response is not None:
            msg = MessageOutgoing(chat_id=int(chat_id), text=response)
            await self._uow.outbox.create(MessengerType.TG, msg.as_dict())
        await self._uow.inbox.mark_success(message_ids)

    async def run(self):
        while True:
            try:
                async with self._uow:
                    await self._run_once()
                    await self._uow.commit()
            except Exception as e:
                logger.error('Ошибка работы воркера: %s', e)
            await asyncio.sleep(self._timeout)

    async def _get_chat_id(self) -> str | None:
        chat_ids = await self._uow.inbox.get_debounce_chat_ids(MessengerType.TG)
        for chat_id in chat_ids:
            key = f'{MessengerType.TG}:{chat_id}'
            if not await self._uow.get_advisory_lock(key):
                continue
            return chat_id
        return None

    def _make_state_and_config(self, messages) -> tuple[State, RunnableConfig]:
        state: State = {'messages': []}
        for message in messages:
            m = message.payload
            if m['outgoing']:
                state['messages'].append(AIMessage(m['text']))
                state['handoff'] = set_handoff()  # set handoff if it is outgoing
            else:
                state['messages'].append(HumanMessage(m['text']))
        config: RunnableConfig = {'configurable': {'thread_id': messages[-1].payload['client_id']}}
        return state, config

    async def _generate_response(self, chat_id, messages) -> str | None:
        state, config = self._make_state_and_config(messages)
        response = await self._agent.ainvoke(state, config)
        if can_answer(response['handoff']) and response['messages'][-1].text:
            logger.info('Ответ сгенерирован для чата: %s', chat_id)
            return response['messages'][-1].text
        logger.info('Не отвечаем в чате: %s', chat_id)
        return None
