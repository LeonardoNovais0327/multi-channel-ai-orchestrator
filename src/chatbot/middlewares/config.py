from src.chatbot.middlewares import (
    m10_parseMessage,
    m20_identifyInstanceOrAttendant
)

MIDDLEWARE_STACK = [
    m10_parseMessage.middleware,
    m20_identifyInstanceOrAttendant.middleware,
]

def compose(middlewares):
    def final_step(ctx):
        return ctx
    chain = final_step
    for mw in middlewares:
        def make_link(mw, current_chain):
            return lambda ctx: mw(ctx, current_chain)
        chain = make_link(mw, chain)
    return chain        

PIPELINE = compose(MIDDLEWARE_STACK)