from src.chatbot.middlewares import (
    m10_parseMessage,
    m20_identifyChannel,
    m21_identifyInstanceOrAttendant,
    m40_identifyPersonAndChat,
    m60_fetchExistingMessages,
    m70_buildChatMessages,
    m80_AiCompletion,
    m90_processFunctionCalls,
    m92_chatMessageValidation,
    # m99_checkNewerMessages,
    m100_sendSaveReply
)

MIDDLEWARE_STACK = [
    m10_parseMessage.middleware,
    m20_identifyChannel.middleware,
    m21_identifyInstanceOrAttendant.middleware,
    m40_identifyPersonAndChat.middleware,
    m60_fetchExistingMessages.middleware,
    m70_buildChatMessages.middleware,
    m80_AiCompletion.middleware,
    m90_processFunctionCalls.middleware,
    m92_chatMessageValidation.middleware,
    # m99_checkNewerMessages.middleware,
    m100_sendSaveReply.middleware,
]

import asyncio

def compose(middlewares):
    async def final_step(ctx):
        return ctx
    chain = final_step
    for mw in reversed(middlewares):
        def make_link(mw, current_chain):
            async def link_wrapper(ctx):
                result = await mw(ctx, current_chain)
                while asyncio.iscoroutine(result):
                    result = await result
                return result
            return link_wrapper
        chain = make_link(mw, chain)
    return chain        

PIPELINE = compose(MIDDLEWARE_STACK)