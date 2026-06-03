from src.core.models.agent_context import AgentContext
from src.core.agents.base import BaseAgent
from src.core.agents.subagents import AGENT_MAP, BasicAgent
# pyrefly: ignore [missing-import]
from aws_lambda_powertools import Logger

logger = Logger()

class AgentFactory:
    @staticmethod
    async def create_agent(ctx: AgentContext) -> BaseAgent:
        agent_type = ctx.chat.props.current_agent or "BASIC"

        agent_class = AGENT_MAP.get(agent_type, BasicAgent)
        agent = agent_class(ctx)
        # logger.info(f"Agent created: {agent_type}")
        # Initialize (load tools/prompts) before returning
        await agent.initialize()
        # logger.info(f"Tools Loaded: {agent.enabled_tools}")

        return agent