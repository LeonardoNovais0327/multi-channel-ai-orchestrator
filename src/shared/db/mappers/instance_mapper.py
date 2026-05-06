import json
from typing import Any, Dict
from src.shared.models.instance import Instance, InstanceProps


def map_instance(row: Dict[str, Any]) -> Instance:
    """Map a raw DB row from the `instances` table to an Instance model."""
    props = row.get("props", {})
    if isinstance(props, str):
        props = json.loads(props)

    return Instance(
        id=row["id"],
        name=row.get("name", ""),
        company_id=row["company_id"],
        master_prompt=row.get("master_prompt", ""),
        props=InstanceProps(**props),
    )
