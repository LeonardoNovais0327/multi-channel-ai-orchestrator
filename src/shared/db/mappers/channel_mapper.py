import json
from typing import Any, Dict
from src.shared.models import Channel


def map_channel(row: Dict[str, Any]) -> Channel:
    credentials = row.get("credentials", {})
    if isinstance(credentials, str):
        credentials = json.loads(credentials)
        
    return Channel(
        id=row["id"],
        company_id=row["company_id"],
        type=row["type"],
        provider=row["provider"],
        credentials=credentials,
        stamp=row.get("stamp", True),
        instance_id=row["instance_id"]
    )
