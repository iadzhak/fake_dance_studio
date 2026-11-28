from langchain.agents.middleware import before_agent, Runtime

from src.ai.clock import can_answer
from src.ai.state import State


@before_agent(can_jump_to=['end'])
async def guard(state: State, runtime: Runtime):
    until_iso = state.get('handoff')
    if can_answer(until_iso):
        return {'handoff': None}
    return {'jump_to': 'end'}
