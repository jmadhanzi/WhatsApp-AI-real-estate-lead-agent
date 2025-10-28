"""WhatsApp webhook schemas"""

from pydantic import BaseModel
from typing import Optional


class WhatsAppMessage(BaseModel):
    """WhatsApp incoming message schema"""
    From: str  # WhatsApp number with 'whatsapp:' prefix
    To: str
    Body: str
    MessageSid: str
    NumMedia: Optional[str] = "0"
    MediaUrl0: Optional[str] = None
    MediaContentType0: Optional[str] = None


class WebhookResponse(BaseModel):
    """Webhook response schema"""
    success: bool
    message: str
    data: Optional[dict] = None
