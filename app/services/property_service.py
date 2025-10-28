"""Property matching and recommendation service"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from typing import List, Optional, Dict
from loguru import logger
from app.models.property import Property, PropertyStatus
from app.models.lead import Lead


class PropertyService:
    """Service for property matching and recommendations"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def match_properties(
        self,
        lead: Lead,
        limit: int = 5
    ) -> List[Property]:
        """
        Find properties matching lead's criteria

        Args:
            lead: Lead object with preferences
            limit: Maximum number of properties to return

        Returns:
            List of matching properties
        """
        try:
            query = select(Property).where(
                Property.status == PropertyStatus.AVAILABLE
            )

            # Filter by budget
            if lead.budget_min:
                query = query.where(Property.price >= lead.budget_min)
            if lead.budget_max:
                query = query.where(Property.price <= lead.budget_max)

            # Filter by property type
            if lead.property_type:
                from app.models.property import PropertyType
                property_type_enum = PropertyType[lead.property_type.upper().replace(" ", "_")]
                query = query.where(Property.property_type == property_type_enum)

            # Filter by location
            if lead.preferred_province:
                query = query.where(Property.province == lead.preferred_province)

            # Filter by bedrooms
            if lead.bedrooms:
                query = query.where(Property.bedrooms >= lead.bedrooms)

            # Filter by bathrooms
            if lead.bathrooms:
                query = query.where(Property.bathrooms >= lead.bathrooms)

            # Filter by parking
            if lead.parking_spaces:
                query = query.where(Property.parking_spaces >= lead.parking_spaces)

            # Order by price (ascending)
            query = query.order_by(Property.price.asc())

            # Limit results
            query = query.limit(limit)

            result = await self.db.execute(query)
            properties = result.scalars().all()

            # Score properties based on match quality
            scored_properties = []
            for prop in properties:
                score = await self._calculate_match_score(lead, prop)
                scored_properties.append((prop, score))

            # Sort by score (descending)
            scored_properties.sort(key=lambda x: x[1], reverse=True)

            logger.info(f"Found {len(scored_properties)} matching properties for lead {lead.phone_number}")

            return [prop for prop, score in scored_properties]

        except Exception as e:
            logger.error(f"Error matching properties: {e}")
            return []

    async def _calculate_match_score(self, lead: Lead, property: Property) -> float:
        """
        Calculate match score between lead and property

        Args:
            lead: Lead object
            property: Property object

        Returns:
            float: Match score (0-100)
        """
        score = 0.0

        # Budget match (30 points)
        if lead.budget_min and lead.budget_max:
            budget_mid = (lead.budget_min + lead.budget_max) / 2
            if lead.budget_min <= property.price <= lead.budget_max:
                # Perfect budget match
                price_diff = abs(property.price - budget_mid)
                budget_range = lead.budget_max - lead.budget_min
                score += 30 * (1 - (price_diff / budget_range))
            else:
                # Outside budget - penalize
                score += 0

        # Property type match (20 points)
        if lead.property_type:
            if lead.property_type.lower() == property.property_type.value.lower():
                score += 20

        # Location match (20 points)
        if lead.preferred_province:
            if lead.preferred_province.lower() == property.province.lower():
                score += 15

        if lead.preferred_areas and property.suburb:
            if property.suburb.lower() in [area.lower() for area in lead.preferred_areas]:
                score += 5

        # Bedrooms match (10 points)
        if lead.bedrooms:
            if property.bedrooms == lead.bedrooms:
                score += 10
            elif property.bedrooms == lead.bedrooms + 1:
                score += 7  # One extra bedroom is good
            elif property.bedrooms == lead.bedrooms - 1:
                score += 3  # One less bedroom is acceptable

        # Bathrooms match (10 points)
        if lead.bathrooms:
            if property.bathrooms >= lead.bathrooms:
                score += 10

        # Parking match (5 points)
        if lead.parking_spaces:
            if property.parking_spaces >= lead.parking_spaces:
                score += 5

        # Must-have features (5 points)
        if lead.must_have_features and property.features:
            property_features_lower = [f.lower() for f in property.features]
            matched_features = sum(
                1 for feature in lead.must_have_features
                if feature.lower() in property_features_lower
            )
            if lead.must_have_features:
                feature_match_ratio = matched_features / len(lead.must_have_features)
                score += 5 * feature_match_ratio

        return min(score, 100.0)  # Cap at 100

    async def get_property_by_id(self, property_id: str) -> Optional[Property]:
        """Get property by ID"""
        try:
            result = await self.db.execute(
                select(Property).where(Property.id == property_id)
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting property: {e}")
            return None

    async def search_properties(
        self,
        query: str,
        province: Optional[str] = None,
        min_price: Optional[int] = None,
        max_price: Optional[int] = None,
        property_type: Optional[str] = None,
        limit: int = 10
    ) -> List[Property]:
        """
        Search properties by keyword

        Args:
            query: Search query
            province: Filter by province
            min_price: Minimum price
            max_price: Maximum price
            property_type: Filter by property type
            limit: Maximum results

        Returns:
            List of properties
        """
        try:
            search = select(Property).where(
                Property.status == PropertyStatus.AVAILABLE
            )

            # Text search in title and description
            if query:
                search = search.where(
                    or_(
                        Property.title.ilike(f"%{query}%"),
                        Property.description.ilike(f"%{query}%"),
                        Property.suburb.ilike(f"%{query}%"),
                        Property.city.ilike(f"%{query}%")
                    )
                )

            # Apply filters
            if province:
                search = search.where(Property.province == province)

            if min_price:
                search = search.where(Property.price >= min_price)

            if max_price:
                search = search.where(Property.price <= max_price)

            if property_type:
                from app.models.property import PropertyType
                property_type_enum = PropertyType[property_type.upper()]
                search = search.where(Property.property_type == property_type_enum)

            search = search.order_by(Property.price.asc()).limit(limit)

            result = await self.db.execute(search)
            return result.scalars().all()

        except Exception as e:
            logger.error(f"Error searching properties: {e}")
            return []

    async def get_similar_properties(
        self,
        property_id: str,
        limit: int = 3
    ) -> List[Property]:
        """
        Get properties similar to a given property

        Args:
            property_id: Property ID
            limit: Maximum results

        Returns:
            List of similar properties
        """
        try:
            # Get the reference property
            ref_property = await self.get_property_by_id(property_id)
            if not ref_property:
                return []

            # Find similar properties
            query = select(Property).where(
                and_(
                    Property.status == PropertyStatus.AVAILABLE,
                    Property.id != property_id,
                    Property.province == ref_property.province,
                    Property.property_type == ref_property.property_type,
                    Property.price.between(
                        ref_property.price * 0.8,  # 20% lower
                        ref_property.price * 1.2   # 20% higher
                    )
                )
            )

            query = query.limit(limit)

            result = await self.db.execute(query)
            return result.scalars().all()

        except Exception as e:
            logger.error(f"Error getting similar properties: {e}")
            return []

    async def increment_property_views(self, property_id: str):
        """Increment property views count"""
        try:
            property = await self.get_property_by_id(property_id)
            if property:
                property.views_count += 1
                await self.db.commit()
        except Exception as e:
            logger.error(f"Error incrementing views: {e}")

    async def increment_property_enquiries(self, property_id: str):
        """Increment property enquiries count"""
        try:
            property = await self.get_property_by_id(property_id)
            if property:
                property.enquiries_count += 1
                await self.db.commit()
        except Exception as e:
            logger.error(f"Error incrementing enquiries: {e}")

    def calculate_transfer_duty(self, property_price: int) -> dict:
        """
        Calculate South African transfer duty

        Transfer duty rates (as of 2024):
        - R0 - R1,100,000: 0%
        - R1,100,001 - R1,512,500: 3% on amount above R1,100,000
        - R1,512,501 - R2,117,500: R12,375 + 6% on amount above R1,512,500
        - R2,117,501 - R2,722,500: R48,675 + 8% on amount above R2,117,500
        - R2,722,501 - R12,500,000: R97,075 + 11% on amount above R2,722,500
        - Above R12,500,000: R1,172,575 + 13% on amount above R12,500,000

        Args:
            property_price: Property price in ZAR

        Returns:
            dict: Transfer duty calculation details
        """
        if property_price <= 1_100_000:
            duty = 0
            rate = 0

        elif property_price <= 1_512_500:
            duty = (property_price - 1_100_000) * 0.03
            rate = 3

        elif property_price <= 2_117_500:
            duty = 12_375 + ((property_price - 1_512_500) * 0.06)
            rate = 6

        elif property_price <= 2_722_500:
            duty = 48_675 + ((property_price - 2_117_500) * 0.08)
            rate = 8

        elif property_price <= 12_500_000:
            duty = 97_075 + ((property_price - 2_722_500) * 0.11)
            rate = 11

        else:
            duty = 1_172_575 + ((property_price - 12_500_000) * 0.13)
            rate = 13

        return {
            "property_price": property_price,
            "transfer_duty": int(duty),
            "applicable_rate": rate,
            "formatted": f"R{int(duty):,}"
        }
