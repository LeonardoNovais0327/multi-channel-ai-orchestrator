# pyrefly: ignore [missing-import]
from aws_lambda_powertools.utilities.data_classes import SNSEvent
from typing import Any, Callable, Optional, List, Union, Dict
from pydantic import BaseModel, ConfigDict
from src.shared.db.db_adapter import DBType
import datetime

from src.shared.models import Chat, Message, Instance, User, Channel

class AgentContext(BaseModel):
    """
    Shared State for a single message execution
    Attributes populated as chain progresses
    """
    model_config: ConfigDict = ConfigDict(
        arbitrary_types_allowed=True
    )
    pgdb: DBType
    raw_record: Union[Dict[str, Any], Any]
    # m10
    sns_notification: Optional[SNSEvent] = None
    pre_resolved_ids: Optional[Dict[str, str]] = None
    message: Optional[Message] = None
    # m20
    channel: Optional[Channel] = None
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
    agent: Optional[Any] = None
    completion: Optional[Any] = None
    # m92
    replyMessage: Optional[str] = None

    existingMessages: Optional[list[Message]] = None


MiddlewareFunc = Callable[[AgentContext, Callable[[AgentContext], Any]], Any]