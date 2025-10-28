"""Conversation and Message models"""

from sqlalchemy import Column, String, Text, Boolean, ForeignKey, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from app.db.base import Base, TimestampMixin
import uuid
import enum


class MessageDirection(str, enum.Enum):
    """Message direction enum"""
    INBOUND = "inbound"
    OUTBOUND = "outbound"


class MessageStatus(str, enum.Enum):
    """Message status enum"""
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"
    FAILED = "failed"


class Conversation(Base, TimestampMixin):
    """Conversation model for tracking WhatsApp conversations"""

    __tablename__ = "conversations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Lead Reference
    lead_phone = Column(String(20), nullable=False, index=True)

    # Conversation State
    is_active = Column(Boolean, default=True, nullable=False)
    current_step = Column(String(100))  # consent, qualification, property_search, etc.
    context = Column(JSONB)  # Conversation context for AI

    # Metadata
    total_messages = Column(Integer, default=0)
    last_message_at = Column(String(50))

    # Messages relationship
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Conversation {self.lead_phone} - Step: {self.current_step}>"


class Message(Base, TimestampMixin):
    """Message model for individual WhatsApp messages"""

    __tablename__ = "messages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Conversation Reference
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("conversations.id"), nullable=False, index=True)
    conversation = relationship("Conversation", back_populates="messages")

    # Message Content
    direction = Column(SQLEnum(MessageDirection), nullable=False)
    content = Column(Text, nullable=False)

    # WhatsApp Metadata
    whatsapp_message_id = Column(String(255), unique=True, index=True)
    status = Column(SQLEnum(MessageStatus), default=MessageStatus.SENT)

    # Media
    media_url = Column(String(500))
    media_type = Column(String(50))  # image, video, document, audio

    # AI Context
    intent = Column(String(100))  # Detected intent
    entities = Column(JSONB)  # Extracted entities
    sentiment = Column(String(20))  # positive, neutral, negative

    # Error Handling
    error_message = Column(Text)

    def __repr__(self):
        return f"<Message {self.direction} - {self.content[:50]}>"
