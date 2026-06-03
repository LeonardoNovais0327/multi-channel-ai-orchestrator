from src.shared.db.db_adapter import DBType
from types import SimpleNamespace
import json

class MCPRepository:
    def __init__(self, pgdb: DBType):
        self.pgdb = pgdb

    async def get_instance_mcp_servers(self, instance_id: str) -> list:
        q = """
            SELECT name, command, args, env 
            FROM mcp_servers ms
            JOIN mcp_instances mi ON ms.id = mi.mcp_server_id
            WHERE mi.instance_id = $1
        """
        rows = await self.pgdb.fetch_all(q, instance_id)
        servers = []
        for row in rows:
            args = row['args']
            if isinstance(args, str):
                args = json.loads(args)
            env = row['env']
            if isinstance(env, str):
                env = json.loads(env)
            servers.append(SimpleNamespace(
                name=row['name'],
                command=row['command'],
                args=args,
                env=env
            ))
        return servers