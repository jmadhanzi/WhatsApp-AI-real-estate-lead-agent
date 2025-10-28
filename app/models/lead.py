"""Lead model"""

from sqlalchemy import Column, String, Integer, Float, Boolean, Text, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.db.base import Base, TimestampMixin
import uuid
import enum


class LeadStatus(str, enum.Enum):
    """Lead status enum"""
    NEW = "new"
    CONTACTED = "contacted"
    QUALIFIED = "qualified"
    VIEWING_SCHEDULED = "viewing_scheduled"
    VIEWING_COMPLETED = "viewing_completed"
    NEGOTIATING = "negotiating"
    CONVERTED = "converted"
    LOST = "lost"
    OPTED_OUT = "opted_out"


class LeadSource(str, enum.Enum):
    """Lead source enum"""
    WHATSAPP = "whatsapp"
    FACEBOOK = "facebook"
    INSTAGRAM = "instagram"
    WEBSITE = "website"
    REFERRAL = "referral"
    OTHER = "other"


class Lead(Base, TimestampMixin):
    """Lead model for storing prospect information"""

    __tablename__ = "leads"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Contact Information
    phone_number = Column(String(20), unique=True, nullable=False, index=True)
    first_name = Column(String(100))
    last_name = Column(String(100))
    email = Column(String(255))

    # Lead Status
    status = Column(SQLEnum(LeadStatus), default=LeadStatus.NEW, nullable=False, index=True)
    source = Column(SQLEnum(LeadSource), default=LeadSource.WHATSAPP, nullable=False)

    # Qualification Data
    budget_min = Column(Integer)  # In ZAR
    budget_max = Column(Integer)  # In ZAR
    property_type = Column(String(50))  # House, Townhouse, Apartment, etc.
    preferred_province = Column(String(100))
    preferred_areas = Column(JSONB)  # List of preferred suburbs/areas
    bedrooms = Column(Integer)
    bathrooms = Column(Integer)
    parking_spaces = Column(Integer)

    # Additional Preferences
    must_have_features = Column(JSONB)  # Pool, garden, security, etc.
    timeline = Column(String(50))  # Immediately, 1-3 months, 3-6 months, etc.
    motivation = Column(Text)  # Why they're buying

    # CRM Integration
    crm_id = Column(String(100), index=True)  # External CRM ID
    crm_type = Column(String(50))  # hubspot, zoho

    # Lead Score (0-100)
    lead_score = Column(Integer, default=0)

    # POPIA Compliance
    consent_given = Column(Boolean, default=False, nullable=False)
    consent_date = Column(String(50))
    opted_out = Column(Boolean, default=False, nullable=False)
    opted_out_date = Column(String(50))

    # Metadata
    language_preference = Column(String(10), default="en")
    notes = Column(Text)
    tags = Column(JSONB)  # Custom tags

    # Engagement Metrics
    total_messages = Column(Integer, default=0)
    last_interaction = Column(String(50))
    properties_viewed = Column(Integer, default=0)
    viewings_scheduled = Column(Integer, default=0)
    viewings_completed = Column(Integer, default=0)

    def __repr__(self):
        return f"<Lead {self.phone_number} - {self.status}>"

    @property
    def full_name(self) -> str:
        """Get full name"""
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.first_name or self.last_name or "Unknown"

    @property
    def budget_range_formatted(self) -> str:
        """Get formatted budget range"""
        if self.budget_min and self.budget_max:
            return f"R{self.budget_min:,} - R{self.budget_max:,}"
        elif self.budget_min:
            return f"R{self.budget_min:,}+"
        elif self.budget_max:
            return f"Up to R{self.budget_max:,}"
        return "Not specified"
