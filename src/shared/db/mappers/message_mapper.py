import json
from typing import Any, Dict
from src.shared.models.message import Message, MessageMetadata


def map_message(row: Dict[str, Any]) -> Message:
    """Map a raw DB row from the `messages` table or payload dict to a Message model."""
    metadata = row.get("metadata", {})
    if isinstance(metadata, str):
        metadata = json.loads(metadata)
        
    ai_metadata = row.get("ai_metadata", {})
    if isinstance(ai_metadata, str):
        ai_metadata = json.loads(ai_metadata)
        
    payload = row.get("payload", {})
    if isinstance(payload, str):
        payload = json.loads(payload)

    return Message(
        id=str(row["id"]),
        origin=row.get("origin") or row.get("from") or "",
        destiny=row.get("destiny") or row.get("to") or "",
        type=row.get("type", "text/plain"),
        content=row.get("content", ""),
        metadata=MessageMetadata(**metadata),
        actor=row.get("role") or row.get("actor") or "user",
        createdAt=str(row.get("created_at")) if row.get("created_at") else row.get("createdAt"),
    )
