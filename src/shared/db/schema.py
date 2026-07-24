from sqlalchemy import MetaData, Table, Column, String, DateTime, Boolean, Text, ForeignKey, event, DDL, text, func
from sqlalchemy.dialects.postgresql import UUID, JSONB

metadata = MetaData()

def timestamp_columns():
    return [
        Column("created_at", 
            DateTime, 
            nullable=False,
            server_default=func.now()
        ),
        Column("updated_at", 
            DateTime, 
            nullable=False, 
            server_default=func.now()
        ),
    ]


instances = Table(
    "instances",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")),
    Column("name", String(255), nullable=False, server_default='Unnamed Instance'),
    Column("company_id", UUID(as_uuid=True), ForeignKey("companies.id"), nullable=False),
    Column("master_prompt", Text, nullable=False, server_default=''),
    Column("props", JSONB, nullable=False, server_default='{}'),
    *timestamp_columns()
)

company = Table(
    "companies",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")),
    Column("name", String(255), nullable=False),
    Column("avatar", String(255), nullable=True),
    Column("props", JSONB, nullable=False, server_default='{}'),
    *timestamp_columns()
)

channels = Table(
    "channels",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")),
    Column("company_id", UUID(as_uuid=True), ForeignKey("companies.id"), nullable=False),
    Column("instance_id", UUID(as_uuid=True), ForeignKey("instances.id", ondelete="SET NULL"), nullable=True, index=True),
    Column("type", String(255), nullable=False), # TODO: Set as ENUM
    Column("provider", String(255), nullable=False), # TODO: Set as ENUM
    Column("credentials", JSONB, nullable=False, server_default='{}'),
    Column("stamp", Boolean, nullable=False, server_default='true'),
    *timestamp_columns()
)

contacts = Table(
    "contacts",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")),
    Column("name", String(255), nullable=True),
    Column("email", String(255), nullable=True),
    Column("phone_number", String(255), nullable=True),
    Column("company_id", UUID(as_uuid=True), ForeignKey("companies.id"), nullable=True),
    Column("props", JSONB, nullable=False, server_default='{}'),
    Column("memory", JSONB, nullable=False, server_default='{}'),
    Column("banned_at", DateTime, nullable=True),
    Column("deleted_at", DateTime, nullable=True),
    *timestamp_columns()
)
# Links contacts through different channels (Setting up for latter multi-channel support) have to figure out how to not duplicate contacts
contacts_identities = Table(
    "contacts_identities",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")),
    Column("contact_id", UUID(as_uuid=True), ForeignKey("contacts.id"), nullable=False),
    Column("channel_id", UUID(as_uuid=True), ForeignKey("channels.id"), nullable=False),
    Column("external_identifier", String(255), nullable=False),
    Column("company_id", UUID(as_uuid=True), ForeignKey("companies.id"), nullable=False),
    *timestamp_columns()
)

chats = Table(
    "chats",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")),
    Column("instance_id", UUID(as_uuid=True), ForeignKey("instances.id"), nullable=False),
    Column("channel_id", UUID(as_uuid=True), ForeignKey("channels.id"), nullable=False),
    Column("contact_id", UUID(as_uuid=True), ForeignKey("contacts.id"), nullable=False),
    Column("status", String(255), nullable=False), # TODO: Set as ENUM (Open, Closed, InQueue, Attendant, AttendantClosed)
    Column("last_message", DateTime, nullable=True),
    Column("props", JSONB, nullable=False, server_default='{}'),
    Column("memory", JSONB, nullable=False, server_default='{}'),
    *timestamp_columns()
)

message = Table(
    "messages",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")),
    Column("chat_id", UUID(as_uuid=True), ForeignKey("chats.id"), nullable=False),
    Column("role", String(255), nullable=False), # TODO: Set as ENUM user, assistant, system, tool
    Column("origin", String(255), nullable=False), # From -> Game Store
    Column("destiny", String(255), nullable=False), # To -> Game
    Column("content", Text, nullable=False),
    Column("payload", JSONB, nullable=True, server_default='{}'),
    Column("metadata", JSONB, nullable=False, server_default='{}'),
    Column("ai_metadata", JSONB, nullable=False, server_default='{}'),
    Column("delivered_at", DateTime, nullable=True),
    Column("memory", JSONB, nullable=False, server_default='{}'),
    Column("read_at", DateTime, nullable=True),
    Column("sent_at", DateTime, nullable=True),
    *timestamp_columns()
)

mcp_servers = Table(
    "mcp_servers",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")),
    Column("name", String(255), nullable=False, unique=True),
    Column("command", String(255), nullable=False),
    Column("args", JSONB, nullable=False, server_default='[]'),
    Column("env", JSONB, nullable=False, server_default='{}'),
    *timestamp_columns()
)

mcp_instances = Table(
    "mcp_instances",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")),
    Column("instance_id", UUID(as_uuid=True), ForeignKey("instances.id"), nullable=False),
    Column("mcp_server_id", UUID(as_uuid=True), ForeignKey("mcp_servers.id"), nullable=False),
    *timestamp_columns()
)

# Updated_At TRIGGER
create_func = DDL("""
    CREATE OR REPLACE FUNCTION update_updated_at_column()
    RETURNS TRIGGER AS $$
    BEGIN
        NEW.updated_at = now();
        RETURN NEW;
    END;
    $$ language 'plpgsql';
""")

event.listen(metadata, "after_create", create_func)

def setup_triggers(metadata):
    for table_name, table_obj in metadata.tables.items():
        if "updated_at" in table_obj.columns:
            trigger_ddl = DDL(f"""
                CREATE TRIGGER trg_update_updated_at_{table_name}
                BEFORE UPDATE ON {table_name}
                FOR EACH ROW
                EXECUTE PROCEDURE update_updated_at_column();
            """)
            
            event.listen(
                table_obj, 
                "after_create", 
                trigger_ddl.execute_if(dialect='postgresql')
            )

setup_triggers(metadata)