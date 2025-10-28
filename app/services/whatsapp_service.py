"""WhatsApp Business API service using Twilio"""

from twilio.rest import Client
from twilio.base.exceptions import TwilioRestException
from typing import Optional, List
from loguru import logger
from app.core.config import get_settings

settings = get_settings()


class WhatsAppService:
    """Service for WhatsApp Business API integration"""

    def __init__(self):
        self.client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        self.whatsapp_number = settings.TWILIO_WHATSAPP_NUMBER

    async def send_message(
        self,
        to: str,
        body: str,
        media_url: Optional[str] = None
    ) -> dict:
        """
        Send a WhatsApp message

        Args:
            to: Recipient phone number (e.g., '+27821234567')
            body: Message text
            media_url: Optional media URL (image, video, document)

        Returns:
            dict: Message response with SID and status
        """
        try:
            # Ensure number is in WhatsApp format
            if not to.startswith("whatsapp:"):
                to = f"whatsapp:{to}"

            message_params = {
                "from_": self.whatsapp_number,
                "to": to,
                "body": body
            }

            if media_url:
                message_params["media_url"] = [media_url]

            message = self.client.messages.create(**message_params)

            logger.info(f"WhatsApp message sent to {to}: SID={message.sid}")

            return {
                "success": True,
                "message_sid": message.sid,
                "status": message.status,
                "to": to,
                "body": body
            }

        except TwilioRestException as e:
            logger.error(f"Failed to send WhatsApp message to {to}: {e}")
            return {
                "success": False,
                "error": str(e),
                "error_code": e.code,
                "to": to
            }

    async def send_template_message(
        self,
        to: str,
        template_name: str,
        variables: List[str]
    ) -> dict:
        """
        Send a WhatsApp template message (pre-approved by Meta)

        Args:
            to: Recipient phone number
            template_name: Name of the approved template
            variables: List of variables to inject into template

        Returns:
            dict: Message response
        """
        try:
            if not to.startswith("whatsapp:"):
                to = f"whatsapp:{to}"

            # Build content SID for template
            # Note: This requires template to be approved in Twilio
            message = self.client.messages.create(
                from_=self.whatsapp_number,
                to=to,
                content_sid=template_name,
                content_variables=variables
            )

            logger.info(f"WhatsApp template message sent to {to}: {template_name}")

            return {
                "success": True,
                "message_sid": message.sid,
                "status": message.status,
                "template": template_name
            }

        except TwilioRestException as e:
            logger.error(f"Failed to send template message: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    async def send_media(
        self,
        to: str,
        media_url: str,
        caption: str = ""
    ) -> dict:
        """
        Send media (image, video, document) via WhatsApp

        Args:
            to: Recipient phone number
            media_url: URL of the media file
            caption: Optional caption for the media

        Returns:
            dict: Message response
        """
        return await self.send_message(to, caption or "Media file", media_url)

    async def send_location(
        self,
        to: str,
        latitude: float,
        longitude: float,
        name: str,
        address: str
    ) -> dict:
        """
        Send location via WhatsApp

        Args:
            to: Recipient phone number
            latitude: Latitude
            longitude: Longitude
            name: Location name
            address: Location address

        Returns:
            dict: Message response
        """
        try:
            if not to.startswith("whatsapp:"):
                to = f"whatsapp:{to}"

            # Note: Location messages require special formatting
            # This is a simplified version - actual implementation may vary
            body = f"📍 {name}\n{address}\n\nhttps://maps.google.com/?q={latitude},{longitude}"

            message = self.client.messages.create(
                from_=self.whatsapp_number,
                to=to,
                body=body
            )

            return {
                "success": True,
                "message_sid": message.sid,
                "status": message.status
            }

        except TwilioRestException as e:
            logger.error(f"Failed to send location: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    async def get_message_status(self, message_sid: str) -> dict:
        """
        Get status of a sent message

        Args:
            message_sid: Twilio message SID

        Returns:
            dict: Message status information
        """
        try:
            message = self.client.messages(message_sid).fetch()

            return {
                "success": True,
                "status": message.status,
                "error_code": message.error_code,
                "error_message": message.error_message
            }

        except TwilioRestException as e:
            logger.error(f"Failed to fetch message status: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def format_property_message(self, property_data: dict) -> str:
        """
        Format a property listing for WhatsApp

        Args:
            property_data: Property information

        Returns:
            str: Formatted message
        """
        message = f"🏡 *{property_data['title']}*\n\n"
        message += f"💰 *Price:* R{property_data['price']:,}\n"
        message += f"📍 *Location:* {property_data['suburb']}, {property_data['province']}\n\n"
        message += f"🛏️ Bedrooms: {property_data['bedrooms']}\n"
        message += f"🚿 Bathrooms: {property_data['bathrooms']}\n"
        message += f"🚗 Parking: {property_data['parking_spaces']}\n\n"

        if property_data.get('description'):
            message += f"📝 {property_data['description'][:200]}...\n\n"

        if property_data.get('property_url'):
            message += f"🔗 View more: {property_data['property_url']}\n"

        return message

    def format_viewing_confirmation(
        self,
        property_address: str,
        date_time: str,
        agent_name: str,
        agent_phone: str
    ) -> str:
        """
        Format a viewing confirmation message

        Args:
            property_address: Property address
            date_time: Viewing date and time
            agent_name: Agent name
            agent_phone: Agent phone

        Returns:
            str: Formatted confirmation message
        """
        message = "✅ *Viewing Confirmed*\n\n"
        message += f"📍 *Property:* {property_address}\n"
        message += f"📅 *Date & Time:* {date_time}\n\n"
        message += f"👤 *Agent:* {agent_name}\n"
        message += f"📞 *Contact:* {agent_phone}\n\n"
        message += "We look forward to showing you this property!\n\n"
        message += "Reply CANCEL if you need to reschedule."

        return message
