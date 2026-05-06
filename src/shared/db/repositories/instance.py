from src.shared.db.db_adapter import DBType
from src.shared.db.mappers import map_instance
from src.shared.models import Instance
from src.shared.utils.phone import isValidPhone

class InstanceRepository:
    def __init__(self, pgdb: DBType):
        self.pgdb = pgdb

    async def get_instance_for_contact(self, bot_id: str, contact_id: str, should_skip_phone: bool = False) -> Instance:
        
        instances = await self.get_instances_by_channel(bot_id)
        if len(instances) == 0:
            # logger.info(f"No instance found for bot_id: {bot_id}")
            return None
        
        if not should_skip_phone:
            phone = contact_id
            if isValidPhone(phone):
                instance = next((instance for instance in instances if self.isContactAllowed(instance, phone)), None)
                return instance
        
        if len(instances) == 1:
            return instances[0]

        return None


    # AUX Calls
    async def get_instances_by_channel(self, bot_identifier: str) -> list[Instance]:
        q = """
            SELECT * FROM instances 
            WHERE props#>>'{chat,id}'  = $1
           """
        instances = await self.pgdb.fetch_all(q, bot_identifier)
        if not instances:
            raise Exception("Instance not found")
        return [map_instance(row) for row in instances]

    def isContactAllowed(self, instance: Instance, phone: str) -> bool:
        if not instance.props.whitelist or not hasattr(instance.props.whitelist, "__len__"):
            return True
        
        return phone in instance.props.whitelist