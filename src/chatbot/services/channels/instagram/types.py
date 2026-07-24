from typing import TypedDict, Union, Dict, Any, Optional, Protocol, runtime_checkable
from enum import StrEnum


class InstagramAttachmentPayload(TypedDict):
    url: str


class InstagramAttachment(TypedDict):
    type: str
    payload: InstagramAttachmentPayload


class InstagramQuickReply(TypedDict):
    payload: str


class InstagramReplyToStory(TypedDict):
    url: str
    id: str


class InstagramReplyToStoryWrapper(TypedDict):
    story: InstagramReplyToStory


class InstagramReplyToMidWrapper(TypedDict):
    mid: str


InstagramReplyTo = Union[InstagramReplyToMidWrapper, InstagramReplyToStoryWrapper]


class InstagramMessageType(TypedDict, total=False):
    mid: str
    text: Optional[str]
    is_deleted: Optional[bool]
    is_echo: Optional[bool]
    is_unsupported: Optional[bool]
    attachments: Optional[list[InstagramAttachment]]
    quick_reply: Optional[InstagramQuickReply]
    reply_to: Optional[InstagramReplyTo]


class MetaWebhookSenderRecipient(TypedDict):
    id: str


class InstagramReferralProduct(TypedDict):
    id: str


class InstagramReferralProductWrapper(TypedDict):
    product: InstagramReferralProduct


class InstagramAdsContextData(TypedDict):
    ad_title: str
    photo_url: str
    video_url: str


class InstagramReferralAds(TypedDict):
    ref: str
    ad_id: str
    source: str
    type: str
    ads_context_data: InstagramAdsContextData


InstagramReferral = Union[InstagramReferralProductWrapper, InstagramReferralAds]


class InstagramReaction(TypedDict):
    mid: str
    action: str
    emoji: str
    reaction: str


class InstagramPostback(TypedDict):
    mid: str
    title: str
    payload: str


class InstagramRead(TypedDict):
    mid: str


class InstagramMessagingItem(TypedDict, total=False):
    sender: MetaWebhookSenderRecipient
    recipient: MetaWebhookSenderRecipient
    timestamp: int
    message: Optional[InstagramMessageType]
    referral: Optional[InstagramReferral]
    reaction: Optional[InstagramReaction]
    postback: Optional[InstagramPostback]
    read: Optional[InstagramRead]


class MetaInstagramEntry(TypedDict):
    id: str
    time: int
    messaging: list[InstagramMessagingItem]


class MetaInstagramWebhookPayload(TypedDict):
    object: str
    entry: list[MetaInstagramEntry]