from typing import Optional, Dict, Any
from src.shared.db.db_adapter import DBType
from src.shared.models import Chat

class ChatRepository:
    def __init__(self, pgdb: DBType):
        self.pgdb = pgdb

    async def find_or_create_chat(
        self,
        user_id: str,
        instance_id: str,
        props: Optional[Dict[str, Any]] = None
    ) -> Chat:
        props = props or {}

        q_select = """
            SELECT 
                c.id::text,
                c.props,
                c.instance_id::text,
                c.user_id::text
            FROM chats c
            WHERE c.finished_at IS NULL
                AND c.user_id = $1::uuid 
                AND c.instance_id = $2::uuid
            LIMIT 1
        """
        active_chat = await self.pgdb.fetch_row(q_select, user_id, instance_id)
        
        if active_chat:
            return Chat(**active_chat)
        
        q_insert = """
            INSERT INTO chats (user_id, instance_id, props)
            VALUES ($1::uuid, $2::uuid, $3::jsonb)
            RETURNING id::text, props, instance_id::text, user_id::text
        """
        chat_row = await self.pgdb.fetch_row(q_insert, user_id, instance_id, props)

        return Chat(**chat_row)