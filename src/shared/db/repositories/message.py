import json
from typing import Optional, Dict, Any, List
from src.shared.db.db_adapter import DBType
from src.shared.models.message import Message


class MessageRepository:
    def __init__(self, pgdb: DBType):
        self.pgdb = pgdb

    async def save_message(self, chat_id: str, message: Dict[str, Any]) -> dict:
        q_insert = """
            INSERT INTO messages (id, chat_id, role, origin, destiny, content, metadata)
            VALUES (
                $1::uuid,
                $2::uuid,
                $3,
                $4,
                $5,
                $6,
                $7::jsonb
            )
            RETURNING id::text, role, origin, destiny, content, metadata, created_at
        """
        metadata = message.get("metadata", {})
        if isinstance(metadata, dict):
            metadata = json.dumps(metadata)

        row = await self.pgdb.fetch_row(
            q_insert,
            message["id"],
            chat_id,
            message.get("actor", "user"),
            message.get("from", ""),
            message.get("to", ""),
            message.get("content", ""),
            metadata,
        )
        return row

    async def fetch_messages(
        self,
        chat_id: str,
        limit: int = 50,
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
            LIMIT $2
        """
        rows = await self.pgdb.fetch_all(q_select, chat_id, limit)
        return [Message(**row) for row in rows]
