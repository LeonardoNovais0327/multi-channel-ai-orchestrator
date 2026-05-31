from typing import Optional, Dict, Any
from src.shared.db.db_adapter import DBType

class ContextFrameRepository:
    def __init__(self, pgdb: DBType):
        self.pgdb = pgdb

    async def get_chat_and_user_context(self, chat_id: str):
        # TODO Later: move user context to redis
        record = await self.pgdb.fetch_row(
            """
            SELECT c.context_document as user_doc, ch.context_document as chat_doc
            FROM chats ch
            JOIN contacts c ON ch.contact_id = c.id
            WHERE ch.id = $1
            """, 
            chat_id
        )

        if not record:
            return None
        
        return record
        