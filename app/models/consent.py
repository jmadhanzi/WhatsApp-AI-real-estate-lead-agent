"""POPIA Consent model"""

from sqlalchemy import Column, String, Boolean, Text, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.db.base import Base, TimestampMixin
import uuid
import enum


class ConsentType(str, enum.Enum):
    """Consent type enum"""
    MARKETING = "marketing"
    DATA_PROCESSING = "data_processing"
    THIRD_PARTY_SHARING = "third_party_sharing"


class ConsentStatus(str, enum.Enum):
    """Consent status enum"""
    PENDING = "pending"
    GRANTED = "granted"
    DENIED = "denied"
    REVOKED = "revoked"


class Consent(Base, TimestampMixin):
    """POPIA Consent model for tracking user consents"""

    __tablename__ = "consents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Lead Reference
    lead_phone = Column(String(20), nullable=False, index=True)

    # Consent Details
    consent_type = Column(SQLEnum(ConsentType), nullable=False)
    status = Column(SQLEnum(ConsentStatus), default=ConsentStatus.PENDING, nullable=False, index=True)

    # Consent Text
    consent_text = Column(Text, nullable=False)  # The exact text user consented to

    # Timestamps
    granted_at = Column(String(50))
    denied_at = Column(String(50))
    revoked_at = Column(String(50))

    # Verification
    ip_address = Column(String(45))
    user_agent = Column(String(500))
    verification_method = Column(String(50))  # whatsapp, sms, email

    # Metadata
    purpose = Column(Text)  # Why consent was requested
    expires_at = Column(String(50))  # Optional expiration date

    # Audit Trail
    audit_log = Column(JSONB)  # Full audit trail of consent changes

    def __repr__(self):
        return f"<Consent {self.lead_phone} - {self.consent_type}: {self.status}>"
