from typing import Optional, Dict, Any
from src.shared.db.db_adapter import DBType
from src.shared.db.mappers import map_chat
from src.shared.models import Chat

class ChatRepository:
    def __init__(self, pgdb: DBType):
        self.pgdb = pgdb

    async def find_or_create_chat(
        self,
        contact_id: str,
        instance_id: str,
        channel_id: str,
        props: Optional[Dict[str, Any]] = None
    ) -> Chat:
        props = props or {}

        q_select = """
            SELECT 
                c.id::text,
                c.props,
                c.instance_id::text,
                c.contact_id::text,
                c.status
            FROM chats c
            WHERE c.status != 'Closed'
                AND c.contact_id = $1::uuid 
                AND c.instance_id = $2::uuid
                AND c.channel_id = $3::uuid
            LIMIT 1
        """
        active_chat = await self.pgdb.fetch_row(q_select, contact_id, instance_id, channel_id)
        
        if active_chat:
            return map_chat(active_chat)
        
        q_insert = """
            INSERT INTO chats (contact_id, instance_id, channel_id, status, props)
            VALUES ($1::uuid, $2::uuid, $3::uuid, 'Open', $4::jsonb)
            RETURNING id::text, props, instance_id::text, contact_id::text, status
        """
        import json
        chat_row = await self.pgdb.fetch_row(q_insert, contact_id, instance_id, channel_id, json.dumps(props))

        return map_chat(chat_row)