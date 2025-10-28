"""Create sample properties in the database"""

import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from app.models.property import Property, PropertyType, PropertyStatus
from app.core.config import get_settings
import sys
sys.path.append('.')

settings = get_settings()


async def create_sample_properties():
    """Create sample properties for testing"""

    # Create engine
    engine = create_async_engine(settings.DATABASE_URL)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        # Sample properties
        properties = [
            Property(
                title="Modern 3-Bedroom House in Sandton",
                description="Stunning modern house in secure estate with pool and garden. Perfect for families.",
                property_type=PropertyType.HOUSE,
                status=PropertyStatus.AVAILABLE,
                address="123 Main Road",
                suburb="Sandton",
                city="Johannesburg",
                province="Gauteng",
                postal_code="2196",
                price=3500000,
                rates_monthly=2500,
                levies_monthly=1800,
                bedrooms=3,
                bathrooms=2,
                parking_spaces=2,
                floor_size=180,
                land_size=400,
                features=["Pool", "Garden", "Security Estate", "Pet Friendly"],
                amenities=["Schools Nearby", "Shopping Mall", "Gym"],
                images=["https://example.com/image1.jpg"],
                agent_name="John Smith",
                agent_phone="+27821234567",
                agent_email="john@example.com"
            ),
            Property(
                title="Luxury Apartment in Cape Town CBD",
                description="High-rise apartment with ocean views. Modern finishes and secure parking.",
                property_type=PropertyType.APARTMENT,
                status=PropertyStatus.AVAILABLE,
                address="45 Beach Street",
                suburb="Cape Town CBD",
                city="Cape Town",
                province="Western Cape",
                postal_code="8001",
                price=2800000,
                rates_monthly=1200,
                levies_monthly=2200,
                bedrooms=2,
                bathrooms=2,
                parking_spaces=1,
                floor_size=95,
                features=["Ocean View", "Balcony", "Gym", "24h Security"],
                amenities=["Waterfront", "Restaurants", "Public Transport"],
                images=["https://example.com/image2.jpg"],
                agent_name="Sarah Johnson",
                agent_phone="+27827654321",
                agent_email="sarah@example.com"
            ),
            Property(
                title="Spacious Townhouse in Umhlanga",
                description="Beautiful 4-bedroom townhouse close to beach. Double garage and garden.",
                property_type=PropertyType.TOWNHOUSE,
                status=PropertyStatus.AVAILABLE,
                address="78 Ocean Drive",
                suburb="Umhlanga",
                city="Durban",
                province="KwaZulu-Natal",
                postal_code="4319",
                price=4200000,
                rates_monthly=2000,
                levies_monthly=1500,
                bedrooms=4,
                bathrooms=3,
                parking_spaces=2,
                floor_size=220,
                land_size=300,
                features=["Near Beach", "Garden", "Double Garage", "Study"],
                amenities=["Beach Access", "Shopping Centers", "Schools"],
                images=["https://example.com/image3.jpg"],
                agent_name="Michael Brown",
                agent_phone="+27831234567",
                agent_email="michael@example.com"
            )
        ]

        # Add to session
        for prop in properties:
            session.add(prop)

        # Commit
        await session.commit()

        print(f"✅ Created {len(properties)} sample properties!")


if __name__ == "__main__":
    asyncio.run(create_sample_properties())
