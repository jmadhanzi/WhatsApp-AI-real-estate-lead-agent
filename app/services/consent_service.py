"""POPIA Consent management service"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional
from datetime import datetime, timedelta
from loguru import logger
from app.models.consent import Consent, ConsentType, ConsentStatus
from app.models.lead import Lead
from app.core.config import get_settings
import pytz

settings = get_settings()


class ConsentService:
    """Service for POPIA compliance and consent management"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.tz = pytz.timezone(settings.DEFAULT_TIMEZONE)

    async def request_consent(
        self,
        phone_number: str,
        consent_type: ConsentType = ConsentType.DATA_PROCESSING
    ) -> str:
        """
        Generate consent request message

        Args:
            phone_number: Lead phone number
            consent_type: Type of consent

        Returns:
            str: Consent request message
        """
        if consent_type == ConsentType.DATA_PROCESSING:
            message = f"""📋 *POPIA Consent Request*

Before we continue, {settings.COMPANY_NAME} needs your consent to process your personal information according to South Africa's POPIA (Protection of Personal Information Act).

We will use your information to:
• Help you find suitable properties
• Schedule property viewings
• Send you relevant property listings
• Contact you about your property search

Your rights:
• You can withdraw consent anytime
• You can request your data
• You can request data deletion

Type *YES* to give consent, or *NO* to decline.

For our full privacy policy, visit:
{settings.COMPANY_WEBSITE}/privacy"""

        elif consent_type == ConsentType.MARKETING:
            message = f"""📧 *Marketing Communications*

Would you like to receive marketing communications from {settings.COMPANY_NAME}?

This includes:
• New property listings
• Market updates
• Special offers
• Property investment tips

Type *YES* to subscribe, or *NO* to decline.

You can unsubscribe anytime by typing STOP."""

        else:
            message = "Do you consent to the processing of your information? Reply YES or NO."

        return message

    async def record_consent(
        self,
        phone_number: str,
        consent_type: ConsentType,
        status: ConsentStatus,
        consent_text: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> Consent:
        """
        Record consent in database

        Args:
            phone_number: Lead phone number
            consent_type: Type of consent
            status: Consent status
            consent_text: Exact consent text
            ip_address: IP address
            user_agent: User agent

        Returns:
            Consent object
        """
        try:
            now = datetime.now(self.tz).isoformat()

            consent = Consent(
                lead_phone=phone_number,
                consent_type=consent_type,
                status=status,
                consent_text=consent_text,
                ip_address=ip_address,
                user_agent=user_agent,
                verification_method="whatsapp",
                purpose=f"Real estate property search and communication via {settings.COMPANY_NAME}"
            )

            if status == ConsentStatus.GRANTED:
                consent.granted_at = now
            elif status == ConsentStatus.DENIED:
                consent.denied_at = now
            elif status == ConsentStatus.REVOKED:
                consent.revoked_at = now

            # Add to audit log
            consent.audit_log = [{
                "timestamp": now,
                "action": status.value,
                "method": "whatsapp"
            }]

            self.db.add(consent)
            await self.db.commit()
            await self.db.refresh(consent)

            logger.info(f"Consent recorded for {phone_number}: {consent_type.value} - {status.value}")

            return consent

        except Exception as e:
            logger.error(f"Error recording consent: {e}")
            await self.db.rollback()
            raise

    async def has_valid_consent(
        self,
        phone_number: str,
        consent_type: ConsentType = ConsentType.DATA_PROCESSING
    ) -> bool:
        """
        Check if lead has valid consent

        Args:
            phone_number: Lead phone number
            consent_type: Type of consent to check

        Returns:
            bool: True if has valid consent
        """
        try:
            result = await self.db.execute(
                select(Consent).where(
                    Consent.lead_phone == phone_number,
                    Consent.consent_type == consent_type,
                    Consent.status == ConsentStatus.GRANTED
                ).order_by(Consent.created_at.desc())
            )

            consent = result.scalar_one_or_none()

            if not consent:
                return False

            # Check if consent has expired (if expiration was set)
            if consent.expires_at:
                expiry_date = datetime.fromisoformat(consent.expires_at)
                if datetime.now(self.tz) > expiry_date:
                    return False

            return True

        except Exception as e:
            logger.error(f"Error checking consent: {e}")
            return False

    async def revoke_consent(
        self,
        phone_number: str,
        consent_type: Optional[ConsentType] = None
    ) -> bool:
        """
        Revoke consent(s) for a lead

        Args:
            phone_number: Lead phone number
            consent_type: Specific consent type, or None for all

        Returns:
            bool: Success status
        """
        try:
            query = select(Consent).where(
                Consent.lead_phone == phone_number,
                Consent.status == ConsentStatus.GRANTED
            )

            if consent_type:
                query = query.where(Consent.consent_type == consent_type)

            result = await self.db.execute(query)
            consents = result.scalars().all()

            now = datetime.now(self.tz).isoformat()

            for consent in consents:
                consent.status = ConsentStatus.REVOKED
                consent.revoked_at = now

                # Update audit log
                if not consent.audit_log:
                    consent.audit_log = []
                consent.audit_log.append({
                    "timestamp": now,
                    "action": "revoked",
                    "method": "whatsapp"
                })

            # Also update lead
            lead_result = await self.db.execute(
                select(Lead).where(Lead.phone_number == phone_number)
            )
            lead = lead_result.scalar_one_or_none()

            if lead:
                lead.opted_out = True
                lead.opted_out_date = now

            await self.db.commit()

            logger.info(f"Consent revoked for {phone_number}")
            return True

        except Exception as e:
            logger.error(f"Error revoking consent: {e}")
            await self.db.rollback()
            return False

    async def get_consent_history(self, phone_number: str) -> list:
        """
        Get full consent history for a lead

        Args:
            phone_number: Lead phone number

        Returns:
            list: Consent history
        """
        try:
            result = await self.db.execute(
                select(Consent).where(
                    Consent.lead_phone == phone_number
                ).order_by(Consent.created_at.desc())
            )

            return result.scalars().all()

        except Exception as e:
            logger.error(f"Error getting consent history: {e}")
            return []

    async def cleanup_expired_consents(self) -> int:
        """
        Clean up expired consents (for scheduled task)

        Returns:
            int: Number of consents cleaned up
        """
        try:
            now = datetime.now(self.tz).isoformat()

            result = await self.db.execute(
                select(Consent).where(
                    Consent.status == ConsentStatus.GRANTED,
                    Consent.expires_at.isnot(None)
                )
            )

            consents = result.scalars().all()
            cleaned = 0

            for consent in consents:
                if consent.expires_at:
                    expiry_date = datetime.fromisoformat(consent.expires_at)
                    if datetime.now(self.tz) > expiry_date:
                        consent.status = ConsentStatus.REVOKED
                        consent.revoked_at = now
                        cleaned += 1

            await self.db.commit()

            logger.info(f"Cleaned up {cleaned} expired consents")
            return cleaned

        except Exception as e:
            logger.error(f"Error cleaning up consents: {e}")
            await self.db.rollback()
            return 0

    def get_opt_out_confirmation_message(self) -> str:
        """Get opt-out confirmation message"""
        return f"""✅ *Consent Withdrawn*

Your consent has been revoked and you've been removed from our communication list.

Your rights under POPIA:
• Your data will be retained for {settings.DATA_RETENTION_DAYS} days for legal compliance
• You can request a copy of your data
• You can request permanent deletion after the retention period

To request your data or deletion, contact:
📧 {settings.COMPANY_EMAIL}
📞 {settings.COMPANY_PHONE}

You can opt back in anytime by messaging us again.

Thank you for your time."""
