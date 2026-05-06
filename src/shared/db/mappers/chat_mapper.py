import json
from typing import Any, Dict
from src.shared.models.chat import Chat


def map_chat(row: Dict[str, Any]) -> Chat:
    """Map a raw DB row from the `chats` table to a Chat model."""
    props = row.get("props", {})
    if isinstance(props, str):
        props = json.loads(props)

    return Chat(
        id=row["id"],
        instance_id=row["instance_id"],
        contact_id=row["contact_id"],
        status=row.get("status", "Open"),
        props=props,
    )
