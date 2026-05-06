from aws_lambda_powertools.utilities.data_classes import SQSRecord
from typing import Any, Callable, Dict, Optional, List
from pydantic import BaseModel, ConfigDict
from src.shared.db.db_adapter import DBType
import datetime

from src.shared.models import Chat, Message, Instance, User

class AgentContext(BaseModel):
    """
    Shared State for a single message execution
    Attributes populated as chain progresses
    """
    model_config: ConfigDict = ConfigDict(
        arbitrary_types_allowed=True
    )
    pgdb: DBType
    record: SQSRecord
    # m10
    sns_notification: Optional[SNSMessage] = None
    message: Optional[Message] = None
    # m20
    instance: Optional[Instance] = None
    botMessagingId: Optional[str] = None
    isAttendant: Optional[bool] = None
    # m40
    user: Optional[User] = None
    chat: Optional[Chat] = None
    userIdentifier: Optional[str] = None
    originalIdentifier: Optional[str] = None
    # m60
    existingMessages: Optional[List[Message]] = None
    startedProcessingAt: Optional[datetime] = None
    # m70
    chat_messages: Optional[List[Message]] = None
    # m80
    completion: Optional[Completion] = None

    

    existingMessages: Optional[list[Message]] = None

    def __init__(self, raw_record: Dict[str, Any]):
        self.raw_record = raw_record
        # Pop by 10-parseMessage
        self.message = None
        self.user = None
        self.session = None
        self.chat = None
        self.intent = None
        self.entities = None
        self.response = None
        self.metadata = {}


MiddlewareFunc = Callable[[AgentContext, Callable[[AgentContext], Any]], Any]