from src.shared.models import User
from src.shared.db.db_adapter import DBType
from src.chatbot.services.channels.types import MessageChannel
from src.shared.db.mappers import map_user
import json
from typing import Dict, Any, Optional
# pyrefly: ignore [missing-import]
from aws_lambda_powertools import Logger

logger = Logger()


class IdentityRepository:
    def __init__(self, pgdb: DBType):
        self.pgdb = pgdb
        self._registry: Dict[str, str] = {
            MessageChannel.CHAT : "chatId",
            MessageChannel.INSTAGRAM : "igId",  
        }

    async def get_or_create_identity(
        self, 
        channel_id: str, 
        company_id: str, 
        external_identifier: str, 
        name: str = "",
        email: str = "",
        phone_number: str = ""
    ) -> User:
        identity = await self.pgdb.fetch_row(
            """
            SELECT contact_id FROM contacts_identities 
            WHERE channel_id = $1 AND external_identifier = $2 AND company_id = $3
            """,
            channel_id, external_identifier, company_id
        )
        
        if identity:
            contact = await self.pgdb.fetch_row(
                """
                SELECT * FROM contacts co 
                WHERE id = $1::uuid AND deleted_at IS NULL
                """,
                identity["contact_id"]
            )
            
            return map_user(contact)

        contact_id = None
        provider, user_id = await self.contact_props(external_identifier)

        existing_contact = await self.pgdb.fetch_row(
            """
            SELECT * FROM contacts 
            WHERE company_id = $1 
                AND (
                    (phone_number != '' AND phone_number = $2)
                    OR (email != '' AND email = $3)
                    OR props ->> $4 = $5
                )
            LIMIT 1
            """,
            company_id, phone_number, email, provider, user_id
        )
        if existing_contact:
            contact_id = existing_contact["id"]

        if contact_id:
            await self.pgdb.execute(
                """
                INSERT INTO contacts_identities (contact_id, channel_id, external_identifier, company_id)
                VALUES ($1, $2, $3, $4)
                """,
                contact_id, channel_id, external_identifier, company_id
            )
            return map_user(existing_contact)
        else:
            contact_row = await self.pgdb.fetch_row(
                """
                INSERT INTO contacts (company_id, name, phone_number, email, props)
                VALUES ($1, $2, $3, $4, $5::jsonb)
                RETURNING *
                """,
                company_id, name, phone_number, email, json.dumps({provider: user_id})
            )
            new_contact_id = contact_row["id"]

            await self.pgdb.execute(
                """
                INSERT INTO contacts_identities (contact_id, channel_id, external_identifier, company_id)
                VALUES ($1, $2, $3, $4)
                """,
                new_contact_id, channel_id, external_identifier, company_id
            )
            
            return map_user(contact_row)

    async def contact_props(self, identifier:str):
        user_id, channel_id = identifier.split("@")
        provider = self._registry.get(channel_id.lower())
        if not provider:
            raise ValueError(f"Provider '{channel_id}' não está registrado ou não é suportado.")
        return provider, user_id
            
    async def merge_contacts(self, target_contact_id: str, source_contact_id: str):
        """
        Move as identidades e dados do 'source_contact_id' (o contato temporário do Insta)
        para o 'target_contact_id' (o contato master já existente com e-mail/telefone).
        """
        if target_contact_id == source_contact_id:
            return False # Já são a mesma pessoa

        logger.info({
            "msg": "Starting contact merge", 
            "target": target_contact_id, 
            "source": source_contact_id
        })

        async with self.pgdb.transaction():
            # 1. Migrar todas as Identidades de canal do contato antigo para o novo
            # Se der conflito de restrição única (ex: mesma identidade nas duas), ignoramos o conflito
            await self.pgdb.execute(
                """
                UPDATE contacts_identities
                SET contact_id = $1
                WHERE contact_id = $2
                ON CONFLICT DO NOTHING
                """,
                target_contact_id, source_contact_id
            )

            # 2. Atualizar os Chats antigos do contato temporário para apontarem para o master
            # Isso garante que o histórico de conversas do Instagram não suma da tela!
            await self.pgdb.execute(
                """
                UPDATE chats
                SET contact_id = $1
                WHERE contact_id = $2
                """,
                target_contact_id, source_contact_id
            )

            # 3. Fazer o merge das propriedades JSONB (opcional, para não perder notas)
            await self.pgdb.execute(
                """
                UPDATE contacts c_target
                SET properties = c_target.properties || c_source.properties
                FROM contacts c_source
                WHERE c_target.id = $1 AND c_source.id = $2
                """,
                target_contact_id, source_contact_id
            )

            # 4. Deletar (ou desativar) o contato temporário que ficou órfão
            await self.pgdb.execute(
                "DELETE FROM contacts WHERE id = $1", 
                source_contact_id
            )

        logger.info({"msg": "Contact merge completed successfully"})
        return True
