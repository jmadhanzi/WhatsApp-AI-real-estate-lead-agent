"""Property model"""

from sqlalchemy import Column, String, Integer, Float, Boolean, Text, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.db.base import Base, TimestampMixin
import uuid
import enum


class PropertyStatus(str, enum.Enum):
    """Property status enum"""
    AVAILABLE = "available"
    UNDER_OFFER = "under_offer"
    SOLD = "sold"
    RENTED = "rented"
    OFF_MARKET = "off_market"


class PropertyType(str, enum.Enum):
    """Property type enum"""
    HOUSE = "house"
    TOWNHOUSE = "townhouse"
    APARTMENT = "apartment"
    FLAT = "flat"
    FARM = "farm"
    COMMERCIAL = "commercial"
    LAND = "land"


class Property(Base, TimestampMixin):
    """Property model for storing property listings"""

    __tablename__ = "properties"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Basic Information
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    property_type = Column(SQLEnum(PropertyType), nullable=False, index=True)
    status = Column(SQLEnum(PropertyStatus), default=PropertyStatus.AVAILABLE, nullable=False, index=True)

    # Location
    address = Column(String(255), nullable=False)
    suburb = Column(String(100), nullable=False, index=True)
    city = Column(String(100), nullable=False, index=True)
    province = Column(String(100), nullable=False, index=True)
    postal_code = Column(String(10))
    latitude = Column(Float)
    longitude = Column(Float)

    # Pricing
    price = Column(Integer, nullable=False, index=True)  # In ZAR
    rates_monthly = Column(Integer)  # Municipal rates
    levies_monthly = Column(Integer)  # HOA/Body corporate levies

    # Property Details
    bedrooms = Column(Integer, nullable=False, index=True)
    bathrooms = Column(Integer, nullable=False)
    parking_spaces = Column(Integer, default=0)
    floor_size = Column(Integer)  # In square meters
    land_size = Column(Integer)  # In square meters

    # Features
    features = Column(JSONB)  # Pool, garden, security estate, etc.
    amenities = Column(JSONB)  # Nearby schools, hospitals, shopping, etc.

    # Media
    images = Column(JSONB)  # List of image URLs
    video_url = Column(String(500))
    virtual_tour_url = Column(String(500))
    brochure_url = Column(String(500))

    # Agent Information
    agent_name = Column(String(100))
    agent_phone = Column(String(20))
    agent_email = Column(String(255))

    # External References
    external_id = Column(String(100), index=True)  # MLS or external system ID
    property_url = Column(String(500))

    # Metadata
    year_built = Column(Integer)
    pet_friendly = Column(Boolean, default=False)
    furnished = Column(Boolean, default=False)

    # Search Optimization
    keywords = Column(JSONB)  # Searchable keywords

    # Analytics
    views_count = Column(Integer, default=0)
    enquiries_count = Column(Integer, default=0)
    viewings_count = Column(Integer, default=0)

    def __repr__(self):
        return f"<Property {self.title} - R{self.price:,}>"

    @property
    def price_formatted(self) -> str:
        """Get formatted price"""
        return f"R{self.price:,}"

    @property
    def monthly_costs(self) -> int:
        """Calculate total monthly costs"""
        total = 0
        if self.rates_monthly:
            total += self.rates_monthly
        if self.levies_monthly:
            total += self.levies_monthly
        return total

    @property
    def full_address(self) -> str:
        """Get full formatted address"""
        return f"{self.address}, {self.suburb}, {self.city}, {self.province}"
