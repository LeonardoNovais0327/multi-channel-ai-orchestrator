import json
from typing import Any, Dict
from src.shared.models.user import User


def map_user(row: Dict[str, Any]) -> User:
    """Map a raw DB row from the `contacts` table to a User model."""
    props = row.get("props", {})
    if isinstance(props, str):
        props = json.loads(props)

    return User(
        id=row["id"],
        name=row.get("name"),
        email=row.get("email"),
        phoneNumber=row.get("phoneNumber") or row.get("phone_number"),
        companyId=row.get("companyId") or row.get("company_id"),
        companyName=row.get("companyName"),
        props=props,
        bannedAt=row.get("bannedAt") or row.get("banned_at"),
        deletedAt=row.get("deletedAt") or row.get("deleted_at"),
    )
