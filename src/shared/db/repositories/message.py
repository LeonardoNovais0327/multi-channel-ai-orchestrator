from src.shared.db.mappers import map_message
import json
from typing import Optional, Dict, Any, List
from src.shared.db.db_adapter import DBType
from src.shared.models.message import Message


class MessageRepository:
    def __init__(self, pgdb: DBType):
        self.pgdb = pgdb

    async def save_message_from_dict(self, chat_id: str, message: dict) -> dict:
        q_insert = """
            INSERT INTO messages (chat_id, role, origin, destiny, content, metadata)
            VALUES (
                $1::uuid,
                $2,
                $3,
                $4,
                $5,
                $6::jsonb
            )
            RETURNING id, role, origin, destiny, content, metadata, created_at
        """
        metadata_json = json.dumps(message.get("metadata", {}))
        
        row = await self.pgdb.fetch_row(
            q_insert,
            chat_id,
            message.get("actor"),
            message.get("from"),
            message.get("to"),
            message.get("content"),
            metadata_json,
        )
        return row

    async def save_message(self, chat_id: str, message: Message) -> dict:
        q_insert = """
            INSERT INTO messages (chat_id, role, origin, destiny, content, metadata)
            VALUES (
                $1::uuid,
                $2,
                $3,
                $4,
                $5,
                $6::jsonb
            )
            RETURNING id, role, origin, destiny, content, metadata, created_at
        """
        metadata_json = json.dumps(message.metadata.model_dump())
        
        row = await self.pgdb.fetch_row(
            q_insert,
            chat_id,
            message.actor,
            message.origin,
            message.destiny,
            message.content,
            metadata_json,
        )
        return row

    async def fetch_messages(
        self,
        chat_id: str,
    ) -> List[Message]:
        q_select = """
            SELECT 
                id::text,
                role,
                origin AS "from",
                destiny AS "to",
                content,
                metadata,
                created_at
            FROM messages
            WHERE chat_id = $1::uuid
            ORDER BY created_at ASC
        """
        rows = await self.pgdb.fetch_all(q_select, chat_id)
        return [map_message(row) for row in rows]
