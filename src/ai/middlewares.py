from langchain.agents.middleware import after_agent, before_agent, Runtime
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from src.repositories import ConfigRepo
from src.ai.clock import can_answer, set_handoff
from src.ai.state import State
from src.dependencies import container
from src.ml.classifier import classify_message
from src.core.logging import get_logger

logger = get_logger('AI')


@before_agent(can_jump_to=['end'])
async def guard(state: State, runtime: Runtime):
    until_iso = state.get('handoff')
    if can_answer(until_iso):
        return {'handoff': None}
    return {'jump_to': 'end'}


@before_agent(can_jump_to=['end'])
async def choose_topic(state: State, runtime: Runtime):
    topic = state.get('topic')
    if not topic:
        last_msg = state['messages'][-1]
        msg = last_msg if isinstance(last_msg, HumanMessage) else None
        if msg is not None:
            async with container() as c:
                conf = await c.get(ConfigRepo)
                clf = await conf.get_classifier()
                if clf:
                    topic, _ = classify_message(clf, msg.text)
    match topic:
        case 'booking':
            return {
                'topic': 'booking',
            }
        case _:
            return {
                'handoff': set_handoff(),
                'topic': None,
                'jump_to': 'end'
            }


@after_agent
async def publish_booking_result(state: State, runtime: Runtime):
    messages = state.get('messages', [])
    if messages:
        last = messages[-1]
        if isinstance(last, ToolMessage) and last.name == 'finish_booking' and last.status == 'success':
            return {'messages': [AIMessage(content=last.text)]}
