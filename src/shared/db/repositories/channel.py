

from src.shared.db.db_adapter import DBType
from src.shared.db.mappers import map_channel
from src.shared.models import Channel

class ChannelRepository:
    def __init__(self, pgdb: DBType):
        self.pgdb = pgdb

    # TODO: Validate Websocket Channel
    # async def validate_websocket_channel(self, instance_external_identifier: str):
    #     q = """
    #         SELECT * FROM channels 
    #         WHERE props#>>'{id}'  = $1
    #        """
    #     channel = await self.pgdb.fetch_one(q, channel_type)
    #     if not channel:
    #         raise Exception("Channel not found")
    #     return map_channel(channel)

    async def get_by_id(self, id: str):
        q = """
            SELECT * FROM channels 
            WHERE id = $1
           """
        channel = await self.pgdb.fetch_row(q, id)
        if not channel:
            raise Exception("Channel not found")
        return map_channel(channel)
        

    async def validate_by_meta_token(self, meta_token: str) -> bool:
        q = """
            SELECT * FROM channels 
            WHERE credentials#>>'{verify_token}'  = $1
           """
        instance = await self.pgdb.fetch_row(q, meta_token)
        if not instance:
            raise Exception("Chanel Token not found")
        return True

    async def find_by_instagram_user_id(self, instagram_user_id: str) -> list[Channel]:
        q = """
            SELECT * FROM channels 
            WHERE credentials#>>'{userId}'  = $1
           """
        instance = await self.pgdb.fetch_all(q, instagram_user_id)
        if not instance:
            raise Exception("Chanel user not found")
        return [map_channel(c) for c in instance]