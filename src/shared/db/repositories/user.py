import logging
from typing import Optional, TypedDict

from src.shared.db.db_adapter import DBType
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
        partner_id: str,
        original_identifier: Optional[str] = None,
        extras: Optional[PersonExtras] = None
    ) -> User:
        extras = extras or {}
        
        logger.info(
            "Finding or creating person",
            extra={
                "identifier": identifier,
                "partnerId": partner_id,
                "originalIdentifier": original_identifier,
                "extras": extras,
            }
        )

        linted_phone_number = None
        if original_identifier and "wa.gw.msging.net" in original_identifier:
            # Replicating lintPhoneNumber behavior for WhatsApp IDs
            linted_phone_number = original_identifier.split("@")[0]
            
        if not linted_phone_number and extras.get("phoneNumber"):
            linted_phone_number = extras["phoneNumber"]
            
        phone_number = extras.get("phoneNumber") or linted_phone_number
        user_id = extras.get("id")

        q = """
            SELECT u.id::text,
                u.name,
                u.phone_number as "phoneNumber",
                u.email,
                u.props,
                u.created_at as "createdAt",
                u.updated_at as "updatedAt",
                u.deleted_at as "deletedAt",
                pr.id::text as "partnerId",
                pr.name as "partnerName",
                u.banned_at as "bannedAt"
            FROM users u
            INNER JOIN partners pr ON u.partner_id = pr.id
            WHERE (
                ($1::text IS NOT NULL AND u.props ->> 'messagingIdentifier' = $1)
                OR ($2::text IS NOT NULL AND u.props ->> 'originalIdentifier' = $2)
                OR ($3::uuid IS NOT NULL AND u.id = $3::uuid)
                OR ($4::text IS NOT NULL AND u.phone_number = $4)
                OR ($5::text IS NOT NULL AND u.phone_number = $5)
            )
            AND pr.id = $6::uuid
            AND u.deleted_at IS NULL
            ORDER BY u.created_at DESC
            LIMIT 1
        """
        
        existing_user = await self.pgdb.fetch_row(
            q,
            identifier,             # $1
            original_identifier,    # $2
            user_id,                # $3
            linted_phone_number,    # $4
            phone_number,           # $5
            partner_id              # $6
        )

        existing_user_id = existing_user.get("id") if existing_user else None
        logger.info("Existing person result", extra={"existing_user": existing_user_id})

        if existing_user:
            user_obj = User(**existing_user)
            
            current_identifier = existing_user.get("props", {}).get("messagingIdentifier")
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
                    UPDATE users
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
            
            # TODO: Integrate telemetry tracking parity here if telemetry_client is configured
            return user_obj

        # Insert Person logic
        return await self._insert_user(
            name=extras.get("name"),
            email=extras.get("email"),
            phone_number=phone_number,
            partner_id=partner_id,
            identifier=identifier,
            original_identifier=original_identifier
        )

    async def _insert_user(
        self,
        name: Optional[str],
        email: Optional[str],
        phone_number: Optional[str],
        partner_id: str,
        identifier: Optional[str],
        original_identifier: Optional[str]
    ) -> User:
        insert_q = """
            WITH new_user AS (
                INSERT INTO users (name, email, phone_number, partner_id, props)
                VALUES ($1, $2, $3, $4::uuid, $5::jsonb)
                RETURNING id, name, phone_number, email, props,
                          created_at, updated_at, deleted_at,
                          partner_id, banned_at
            )
            SELECT u.id::text,
                   u.name,
                   u.phone_number as "phoneNumber",
                   u.email,
                   u.props,
                   u.created_at as "createdAt",
                   u.updated_at as "updatedAt",
                   u.deleted_at as "deletedAt",
                   pr.id::text as "partnerId",
                   pr.name as "partnerName",
                   u.banned_at as "bannedAt"
            FROM new_user u
            INNER JOIN partners pr ON u.partner_id = pr.id
        """
        props = {}
        if identifier:
            props["messagingIdentifier"] = identifier
        if original_identifier:
            props["originalIdentifier"] = original_identifier
            
        new_user_row = await self.pgdb.fetch_row(
            insert_q,
            name,               # $1
            email,              # $2
            phone_number,       # $3
            partner_id,         # $4
            props               # $5 (assuming db_adapter passes dict properly -> jsonb)
        )
        
        return User(**new_user_row)