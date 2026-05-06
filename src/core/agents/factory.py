from src.core.models.agent_context import AgentContext
from src.core.agents.base import BaseAgent
from src.core.agents.subagents import AGENT_MAP, SupervisorAgent

class AgentFactory:
    @staticmethod
    async def create_agent(ctx: AgentContext) -> BaseAgent:
        agent_type = ctx.chat.props.current_agent or "SUPERVISOR"

        agent_class = AGENT_MAP.get(agent_type, SupervisorAgent)
        agent = agent_class(ctx)

        # Initialize (load tools/prompts) before returning
        await agent.initialize()

        return agent