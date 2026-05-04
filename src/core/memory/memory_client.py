from src.shared.models.message import Message
from typing import List
from src.shared.db import DBType
class MemoryClient:
    def __init__(self, chat_id: str, user_id: str, pgdb: DBType):
        self.pgdb = pgdb
        self.user_id = user_id
        self.chat_id = chat_id

    async def assemble_memory(self, system_prompt: str, chat_messages: List[Message], new_input: Message):
        pass