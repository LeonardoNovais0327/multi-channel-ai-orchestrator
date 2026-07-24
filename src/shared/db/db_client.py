from src.shared.db.db_adapter import DBType
import os
import asyncpg
from typing import Any

from asyncpg import Connection


DB_URL = os.getenv("DATABASE_URL")

class EngineWrapper:
    def __init__(self, conn: Connection):
        self.conn = conn

    async def fetch_row(self,query:str, *args: Any):
        return await self.conn.fetchrow(query, *args)

    async def fetch_all(self,query:str, *args: Any):
        return await self.conn.fetch(query, *args)

    async def execute(self,query:str, *args: Any):
        return await self.conn.execute(query, *args)

    async def close(self):
        await self.conn.close()

    async def transaction(self):
        await self.conn.transaction()



async def get_connection() -> DBType:
    try:
        conn = await asyncpg.connect(DB_URL)
        return EngineWrapper(conn)
    except Exception as e:
        raise Exception(f"Failed to connect to database: {e}")