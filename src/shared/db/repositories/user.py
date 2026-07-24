import logging
from typing import Optional, TypedDict

from src.shared.db.db_adapter import DBType
from src.shared.db.mappers import map_user
from src.shared.models import User

logger = logging.getLogger(__name__)

class PersonExtras(TypedDict, total=False):
    id: Optional[str]
    name: Optional[str]
    email: Optional[str]
    phoneNumber: Optional[str]

class UserRepository:
    def __init__(self, pgdb: DBType):
        self.pgdb = pgdb

    async def find_or_create_user(
        self,
        identifier: Optional[str],
        company_id: str,
        original_identifier: Optional[str] = None,
        extras: Optional[PersonExtras] = None
    ) -> User:
        extras = extras or {}
        
        logger.info(
            "Finding or creating person",
            extra={
                "identifier": identifier,
                "company_id": company_id,
                "originalIdentifier": original_identifier,
                "extras": extras,
            }
        )

        linted_phone_number = None
        if original_identifier and "wa.gw.msging.net" in original_identifier:
            linted_phone_number = original_identifier.split("@")[0]
            
        if not linted_phone_number and extras.get("phoneNumber"):
            linted_phone_number = extras["phoneNumber"]
            
        phone_number = extras.get("phoneNumber") or linted_phone_number
        user_id = extras.get("id")

        q = """
            SELECT c.id::text,
                c.name,
                c.phone_number as "phoneNumber",
                c.email,
                c.props,
                c.created_at as "createdAt",
                c.updated_at as "updatedAt",
                c.deleted_at as "deletedAt",
                co.id::text as "companyId",
                co.name as "companyName",
                c.banned_at as "bannedAt"
            FROM contacts c
            INNER JOIN companies co ON c.company_id = co.id
            WHERE (
                ($1::text IS NOT NULL AND c.props ->> 'messagingIdentifier' = $1)
                OR ($2::text IS NOT NULL AND c.props ->> 'originalIdentifier' = $2)
                OR ($3::uuid IS NOT NULL AND c.id = $3::uuid)
                OR ($4::text IS NOT NULL AND c.phone_number = $4)
                OR ($5::text IS NOT NULL AND c.phone_number = $5)
            )
            AND co.id = $6::uuid
            AND c.deleted_at IS NULL
            ORDER BY c.created_at DESC
            LIMIT 1
        """
        
        existing_user = await self.pgdb.fetch_row(
            q,
            identifier,             # $1
            original_identifier,    # $2
            user_id,                # $3
            linted_phone_number,    # $4
            phone_number,           # $5
            company_id              # $6
        )

        existing_user_id = existing_user.get("id") if existing_user else None
        logger.info("Existing person result", extra={"existing_user": existing_user_id})

        if existing_user:
            user_obj = map_user(existing_user)
            
            current_identifier = user_obj.props.messagingIdentifier
            if identifier and current_identifier != identifier:
                logger.info(
                    "Updating person identifier",
                    extra={
                        "identifier": identifier,
                        "originalIdentifier": original_identifier,
                        "existing_user_id": existing_user_id,
                    }
                )
                
                update_q = """
                    UPDATE contacts
                    SET props = COALESCE(props, '{}'::jsonb)
                        || jsonb_build_object('messagingIdentifier', $1::text)
                        || (CASE 
                            WHEN $2::text IS NOT NULL 
                                THEN jsonb_build_object('originalIdentifier', $2::text)
                            ELSE '{}'::jsonb
                            END)
                    WHERE id = $3::uuid
                """
                await self.pgdb.execute(update_q, identifier, original_identifier, existing_user_id)
                
                user_obj.props.messagingIdentifier = identifier
                if original_identifier:
                    user_obj.props.originalIdentifier = original_identifier
            
            return user_obj

        # Insert Person logic
        return await self._insert_user(
            name=extras.get("name"),
            email=extras.get("email"),
            phone_number=phone_number,
            company_id=company_id,
            identifier=identifier,
            original_identifier=original_identifier
        )

    async def _insert_user(
        self,
        name: Optional[str],
        email: Optional[str],
        phone_number: Optional[str],
        company_id: str,
        identifier: Optional[str],
        original_identifier: Optional[str]
    ) -> User:
        insert_q = """
            WITH new_contact AS (
                INSERT INTO contacts (name, email, phone_number, company_id, props)
                VALUES ($1, $2, $3, $4::uuid, $5::jsonb)
                RETURNING id, name, phone_number, email, props,
                          created_at, updated_at, deleted_at,
                          company_id, banned_at
            )
            SELECT c.id::text,
                   c.name,
                   c.phone_number as "phoneNumber",
                   c.email,
                   c.props,
                   c.created_at as "createdAt",
                   c.updated_at as "updatedAt",
                   c.deleted_at as "deletedAt",
                   co.id::text as "companyId",
                   co.name as "companyName",
                   c.banned_at as "bannedAt"
            FROM new_contact c
            INNER JOIN companies co ON c.company_id = co.id
        """
        props = {}
        if identifier:
            props["messagingIdentifier"] = identifier
        if original_identifier:
            props["originalIdentifier"] = original_identifier
            
        import json
        new_user_row = await self.pgdb.fetch_row(
            insert_q,
            name,               # $1
            email,              # $2
            phone_number,       # $3
            company_id,         # $4
            json.dumps(props)   # $5
        )
        
        return map_user(new_user_row)


    async def find_or_create_person_by_instagram_user_id(self, personIdentifier: str):
        contact_identity = await self.get_or_create_contact_identity(personIdentifier)
        query = """
                SELECT * FROM
            """



    # AUX
    def get_or_create_contact_identity(self, external_identifier: str):
        contact_identity = self.pgdb.fetch_row(
            """
                SELECT * FROM contact_identities WHERE external_identifier = $1
            """,
            external_identifier
        )
        
        if contact_identity:
            return map_contact_identity(contact_identity)