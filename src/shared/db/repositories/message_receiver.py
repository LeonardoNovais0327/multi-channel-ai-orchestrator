from src.shared.models import Channel
from src.shared.db.mappers import map_channel, map_instance, map_chat
from types import SimpleNamespace
from src.shared.db.db_adapter import DBType
# pyrefly: ignore [missing-import]
from aws_lambda_powertools import Logger
import json

logger = Logger(service="MessageReceiverRepository")

class MessageReceiverRepository:
    def __init__(self, pgdb: DBType):
        self.pgdb = pgdb

    async def ingress_logic(self, user_external_identifier, original_identifier, instance_external_identifier, channel_type):
        instance = await self.get_instance(instance_external_identifier)
        if not instance:
            raise Exception("Instance not found")

        channel = await self.get_channel(channel_type, instance.company_id, instance_external_identifier)
        if not channel:
            raise Exception(f"Channel {channel_type} not found for instance {instance.id}, company {instance.company_id}, ext_identifier {instance_external_identifier}")

        user_id = await self.find_or_create_user(channel.id, user_external_identifier, original_identifier, instance.company_id)
        if not user_id:
            raise Exception(f"unable to process contact {user_external_identifier}")
        
        chat_id = await self.find_or_create_chat(user_id, instance.id, channel.id)
        if not chat_id:
            raise Exception(f"unable to process chat for contact {user_external_identifier}")
        
        await self.pgdb.execute(
            "UPDATE chats SET last_message = NOW() WHERE id = $1", chat_id
        )

        return SimpleNamespace(channel=channel, instance=instance, user_id=user_id, chat_id=chat_id)

    async def ingress_logic_instagram(self, channel: Channel, external_identifier: str):
        instance = await self.get_instance_by_id(channel.instance_id)
        if not instance:
            raise Exception("Instance not found")

        original_identifier = external_identifier.split("@")[0]
        user_id = await self.find_or_create_user(channel.id, external_identifier, original_identifier, instance.company_id)
        if not user_id:
            raise Exception(f"unable to process contact {external_identifier}")
        
        chat_id = await self.find_or_create_chat(user_id, instance.id, channel.id)
        if not chat_id:
            raise Exception(f"unable to process chat for contact {original_identifier}")
        
        await self.pgdb.execute(
            "UPDATE chats SET last_message = NOW() WHERE id = $1", chat_id
        )

        return SimpleNamespace(channel=channel, instance=instance, user_id=user_id, chat_id=chat_id)

    async def get_instance(self, instance_id):
        q = """
            SELECT id, company_id FROM instances 
            WHERE props#>>'{chat,id}'  = $1
           """
        instance = await self.pgdb.fetch_row(q, instance_id)
        if not instance:
            return None

        # logger.info({"msg": "Instance found", "instance": instance})
        return map_instance(instance)

    async def get_instance_by_id(self, instance_id: str):
        q = """
            SELECT * FROM instances 
            WHERE id = $1
           """
        instance = await self.pgdb.fetch_row(q, instance_id)
        if not instance:
            return None

        # logger.info({"msg": "Instance found", "instance": instance})
        return map_instance(instance)

    async def get_channel(self, channel_type, company_id, instance_id):
        q = """
            SELECT * FROM channels 
            WHERE company_id = $1 
            AND type = $2 
            AND credentials->>'id' = $3
           """
        # TODO: Add authentication later
        channel = await self.pgdb.fetch_row(q, company_id, channel_type, instance_id)
        if not channel:
            return None
        return map_channel(channel)

    async def find_or_create_user(self, channel_id, user_external_identifier, original_identifier, company_id):
        contact_identity = await self.pgdb.fetch_row(
            "SELECT contact_id FROM contacts_identities WHERE channel_id = $1 AND external_identifier = $2",
            channel_id, user_external_identifier
        )
        if not contact_identity:
            contact = await self.pgdb.fetch_row(
                """
                SELECT id FROM contacts c
                WHERE 
                    c.company_id = $1 AND 
                    (
                        c.props ->> 'messagingIdentifier' = $2
                        OR c.props ->> 'originalIdentifier' = $3
                    )
                """,
                company_id, user_external_identifier, original_identifier
            )
            if not contact:
                contact_props = {
                    "messagingIdentifier": user_external_identifier,
                    "originalIdentifier": user_external_identifier,
                }
                contact = await self.pgdb.fetch_row(
                    "INSERT INTO contacts (company_id, props) VALUES ($1, $2) RETURNING id",
                    company_id, json.dumps(contact_props)
                )

            await self.pgdb.execute(
                "INSERT INTO contacts_identities (channel_id, external_identifier, contact_id, company_id) VALUES ($1, $2, $3, $4)",
                channel_id, user_external_identifier, contact["id"], company_id
            )
            return contact["id"]

        return contact_identity["contact_id"]

    async def find_or_create_chat(self, contact_id, instance_id, channel_id):
        chat = await self.pgdb.fetch_row(
            "SELECT id FROM chats WHERE contact_id = $1 AND instance_id = $2 AND status = 'Open'", contact_id, instance_id
        )
        if not chat:
            chat = await self.pgdb.fetch_row(
                "INSERT INTO chats (contact_id, instance_id, status, props, channel_id) VALUES ($1, $2, $3, '{}'::jsonb, $4) RETURNING id",
                contact_id, instance_id, "Open", channel_id
            )

        return chat["id"]