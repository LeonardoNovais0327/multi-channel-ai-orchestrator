from middlewares.m00_base import AgentContext
from aws_lambda_powertools import Logger

logger = Logger()

async def middleware(ctx: AgentContext, next_step: callable):
    logger.append_keys(request_id=ctx.raw_record.get("messageId"))
    instance = ctx.instance
    if not instance:
        logger.error("No instance found in context")
        raise ValueError("No instance found in context")
    messages = ctx.chat_messages
    if not messages:
        logger.error("No messages found in context")
        raise ValueError("No messages found in context")
    
    if not ctx.chat:
        logger.error("No chat found in context")
        raise ValueError("No chat found in context")
    
    try:
        orchestrator = AgentFactory.create_orchestrator(ctx)
    
        # We ask the brain to 'process' the situation
        response = await orchestrator.run()
        
        ctx.ai_response = response
        # completion = await generate_ai_completion(
        #     tools=getInstanceTools(instance),
        #     messages=messages,
        #     chat_id=ctx.chat.id,
        #     user_id=ctx.user.id,
        # )
        # ctx.completion = completion
        # messages.append(completion.response.messages)
        # ctx.chat_messages = messages
        logger.info({
            "msg": "Completion generated successfully",
            "chat_id": str(ctx.chat.id),
            "user_id": str(ctx.user.id),
            "completion": response
        })
    except Exception as e:
        logger.error(f"Error generating completion: {e}")
        raise ValueError(f"Failed to generate completion: {e}")
    return next_step(ctx)

        
            