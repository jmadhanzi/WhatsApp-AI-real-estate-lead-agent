"""Conversation orchestrator - handles conversation flow and state"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional, Dict
from loguru import logger
from datetime import datetime
import pytz

from app.models.lead import Lead, LeadStatus, LeadSource
from app.models.conversation import Conversation, Message, MessageDirection
from app.models.consent import ConsentType, ConsentStatus
from app.services.ai_service import AIService
from app.services.whatsapp_service import WhatsAppService
from app.services.consent_service import ConsentService
from app.services.property_service import PropertyService
from app.services.crm_service import CRMService
from app.core.config import get_settings

settings = get_settings()


class ConversationOrchestrator:
    """Orchestrates conversation flow between lead and AI"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.ai_service = AIService()
        self.whatsapp_service = WhatsAppService()
        self.consent_service = ConsentService(db)
        self.property_service = PropertyService(db)
        self.crm_service = CRMService()
        self.tz = pytz.timezone(settings.DEFAULT_TIMEZONE)

    async def handle_incoming_message(
        self,
        phone_number: str,
        message_text: str,
        whatsapp_message_id: str
    ) -> dict:
        """
        Handle incoming WhatsApp message

        Args:
            phone_number: Sender's phone number
            message_text: Message text
            whatsapp_message_id: WhatsApp message ID

        Returns:
            dict: Response with success status
        """
        try:
            # Clean phone number (remove 'whatsapp:' prefix if present)
            phone_number = phone_number.replace("whatsapp:", "")

            logger.info(f"Processing message from {phone_number}: {message_text[:50]}")

            # Get or create lead
            lead = await self._get_or_create_lead(phone_number)

            # Check for opt-out commands
            if message_text.upper() in ["STOP", "UNSUBSCRIBE", "OPT OUT", "OPTOUT"]:
                return await self._handle_opt_out(lead)

            # Get or create conversation
            conversation = await self._get_or_create_conversation(phone_number)

            # Save incoming message
            await self._save_message(
                conversation.id,
                MessageDirection.INBOUND,
                message_text,
                whatsapp_message_id
            )

            # Check if lead has opted out
            if lead.opted_out:
                response_text = f"""You have previously opted out of communications from {settings.COMPANY_NAME}.

Would you like to opt back in? Reply YES to continue."""
                await self.whatsapp_service.send_message(
                    f"whatsapp:{phone_number}",
                    response_text
                )
                return {"success": True, "action": "opted_out_check"}

            # Handle based on conversation step
            current_step = conversation.current_step or "greeting"

            if current_step == "greeting":
                response = await self._handle_greeting(lead, conversation, message_text)

            elif current_step == "consent":
                response = await self._handle_consent(lead, conversation, message_text)

            elif current_step == "qualification":
                response = await self._handle_qualification(lead, conversation, message_text)

            elif current_step == "property_search":
                response = await self._handle_property_search(lead, conversation, message_text)

            elif current_step == "viewing_schedule":
                response = await self._handle_viewing_schedule(lead, conversation, message_text)

            else:
                # Default: use AI to handle
                response = await self._handle_with_ai(lead, conversation, message_text)

            # Send response via WhatsApp
            if response.get("message"):
                await self.whatsapp_service.send_message(
                    f"whatsapp:{phone_number}",
                    response["message"]
                )

                # Save outgoing message
                await self._save_message(
                    conversation.id,
                    MessageDirection.OUTBOUND,
                    response["message"]
                )

            # Send media if present
            if response.get("media_url"):
                await self.whatsapp_service.send_media(
                    f"whatsapp:{phone_number}",
                    response["media_url"],
                    response.get("media_caption", "")
                )

            # Update conversation step if changed
            if response.get("next_step"):
                conversation.current_step = response["next_step"]
                await self.db.commit()

            # Sync to CRM
            if lead.crm_id:
                await self._sync_to_crm(lead, message_text)

            return {"success": True, "action": response.get("action")}

        except Exception as e:
            logger.error(f"Error handling message: {e}", exc_info=True)
            return {"success": False, "error": str(e)}

    async def _get_or_create_lead(self, phone_number: str) -> Lead:
        """Get existing lead or create new one"""
        result = await self.db.execute(
            select(Lead).where(Lead.phone_number == phone_number)
        )
        lead = result.scalar_one_or_none()

        if not lead:
            lead = Lead(
                phone_number=phone_number,
                status=LeadStatus.NEW,
                source=LeadSource.WHATSAPP,
                last_interaction=datetime.now(self.tz).isoformat()
            )
            self.db.add(lead)
            await self.db.commit()
            await self.db.refresh(lead)
            logger.info(f"Created new lead: {phone_number}")

        return lead

    async def _get_or_create_conversation(self, phone_number: str) -> Conversation:
        """Get active conversation or create new one"""
        result = await self.db.execute(
            select(Conversation).where(
                Conversation.lead_phone == phone_number,
                Conversation.is_active == True
            ).order_by(Conversation.created_at.desc())
        )
        conversation = result.scalar_one_or_none()

        if not conversation:
            conversation = Conversation(
                lead_phone=phone_number,
                is_active=True,
                current_step="greeting",
                context={}
            )
            self.db.add(conversation)
            await self.db.commit()
            await self.db.refresh(conversation)
            logger.info(f"Created new conversation for: {phone_number}")

        return conversation

    async def _save_message(
        self,
        conversation_id: str,
        direction: MessageDirection,
        content: str,
        whatsapp_message_id: Optional[str] = None
    ):
        """Save message to database"""
        message = Message(
            conversation_id=conversation_id,
            direction=direction,
            content=content,
            whatsapp_message_id=whatsapp_message_id
        )

        # Analyze with AI if inbound
        if direction == MessageDirection.INBOUND:
            message.sentiment = await self.ai_service.analyze_sentiment(content)
            message.intent = await self.ai_service.detect_intent(content)

        self.db.add(message)
        await self.db.commit()

    async def _handle_greeting(
        self,
        lead: Lead,
        conversation: Conversation,
        message: str
    ) -> dict:
        """Handle initial greeting"""

        greeting = f"""👋 Hi there! Welcome to {settings.COMPANY_NAME}!

I'm your AI property assistant, here to help you find your perfect home in South Africa 24/7.

Before we start, I need your consent to process your information according to POPIA (Protection of Personal Information Act).

{await self.consent_service.request_consent(lead.phone_number)}"""

        return {
            "message": greeting,
            "next_step": "consent",
            "action": "greeting_sent"
        }

    async def _handle_consent(
        self,
        lead: Lead,
        conversation: Conversation,
        message: str
    ) -> dict:
        """Handle POPIA consent"""

        message_upper = message.upper().strip()

        if message_upper in ["YES", "Y", "AGREE", "ACCEPT", "CONSENT"]:
            # Record consent
            await self.consent_service.record_consent(
                phone_number=lead.phone_number,
                consent_type=ConsentType.DATA_PROCESSING,
                status=ConsentStatus.GRANTED,
                consent_text=message
            )

            # Update lead
            lead.consent_given = True
            lead.consent_date = datetime.now(self.tz).isoformat()
            lead.status = LeadStatus.CONTACTED
            await self.db.commit()

            response = f"""✅ Thank you! Your consent has been recorded.

Now, let's find you the perfect property! I can help you with:
• Finding properties that match your budget and preferences
• Answering questions about areas, levies, and transfer costs
• Scheduling property viewings
• Connecting you with our expert agents

To get started, could you tell me:
1. What's your budget range? (e.g., R1.5M - R2.5M)
2. What type of property are you looking for? (House, Townhouse, Apartment, etc.)
3. Which province/area are you interested in?"""

            return {
                "message": response,
                "next_step": "qualification",
                "action": "consent_granted"
            }

        elif message_upper in ["NO", "N", "DECLINE", "DENY"]:
            # Record denial
            await self.consent_service.record_consent(
                phone_number=lead.phone_number,
                consent_type=ConsentType.DATA_PROCESSING,
                status=ConsentStatus.DENIED,
                consent_text=message
            )

            response = f"""I understand. Without your consent, I cannot proceed with processing your information.

If you change your mind, feel free to message us again anytime.

For more information, visit: {settings.COMPANY_WEBSITE}

Have a great day!"""

            # Mark conversation as inactive
            conversation.is_active = False
            await self.db.commit()

            return {
                "message": response,
                "next_step": "ended",
                "action": "consent_denied"
            }

        else:
            # Unclear response
            response = """I need a clear YES or NO for consent.

Please reply:
• YES - to give consent and continue
• NO - to decline"""

            return {
                "message": response,
                "next_step": "consent",
                "action": "consent_unclear"
            }

    async def _handle_qualification(
        self,
        lead: Lead,
        conversation: Conversation,
        message: str
    ) -> dict:
        """Handle lead qualification"""

        # Use AI to extract information and generate response
        conversation_history = await self._get_conversation_history(conversation.id)

        # Extract lead info from conversation
        full_conversation = "\n".join([
            f"{msg['role']}: {msg['content']}"
            for msg in conversation_history
        ])

        extraction_result = await self.ai_service.extract_lead_info(full_conversation)

        if extraction_result["success"]:
            lead_info = extraction_result["data"]

            # Update lead with extracted info
            if lead_info.get("budget_min"):
                lead.budget_min = lead_info["budget_min"]
            if lead_info.get("budget_max"):
                lead.budget_max = lead_info["budget_max"]
            if lead_info.get("property_type"):
                lead.property_type = lead_info["property_type"]
            if lead_info.get("preferred_province"):
                lead.preferred_province = lead_info["preferred_province"]
            if lead_info.get("preferred_areas"):
                lead.preferred_areas = lead_info["preferred_areas"]
            if lead_info.get("bedrooms"):
                lead.bedrooms = lead_info["bedrooms"]
            if lead_info.get("bathrooms"):
                lead.bathrooms = lead_info["bathrooms"]

            lead.status = LeadStatus.QUALIFIED
            await self.db.commit()

        # Generate AI response
        ai_response = await self.ai_service.generate_response(
            user_message=message,
            conversation_history=conversation_history,
            context={"lead_info": lead.__dict__}
        )

        # Check if we have enough info to search properties
        has_enough_info = lead.budget_max and lead.property_type and lead.preferred_province

        if has_enough_info:
            # Search for matching properties
            properties = await self.property_service.match_properties(lead, limit=3)

            if properties:
                response = ai_response["message"] + "\n\n🏡 *I found some properties for you!*\n\n"

                for prop in properties[:3]:
                    response += self.whatsapp_service.format_property_message({
                        "title": prop.title,
                        "price": prop.price,
                        "suburb": prop.suburb,
                        "province": prop.province,
                        "bedrooms": prop.bedrooms,
                        "bathrooms": prop.bathrooms,
                        "parking_spaces": prop.parking_spaces,
                        "description": prop.description,
                        "property_url": prop.property_url
                    }) + "\n\n---\n\n"

                response += "Would you like to schedule a viewing for any of these properties?"

                return {
                    "message": response,
                    "next_step": "viewing_schedule",
                    "action": "properties_sent"
                }

        return {
            "message": ai_response["message"],
            "next_step": "qualification",
            "action": "qualification_ongoing"
        }

    async def _handle_property_search(
        self,
        lead: Lead,
        conversation: Conversation,
        message: str
    ) -> dict:
        """Handle property search and recommendations"""
        # Similar to qualification but focused on property matching
        properties = await self.property_service.match_properties(lead, limit=5)

        if properties:
            response = "Here are properties matching your criteria:\n\n"

            for prop in properties:
                response += self.whatsapp_service.format_property_message({
                    "title": prop.title,
                    "price": prop.price,
                    "suburb": prop.suburb,
                    "province": prop.province,
                    "bedrooms": prop.bedrooms,
                    "bathrooms": prop.bathrooms,
                    "parking_spaces": prop.parking_spaces,
                    "description": prop.description,
                    "property_url": prop.property_url
                }) + "\n\n"

            response += "Would you like to schedule viewings? Reply with property numbers."

            return {
                "message": response,
                "next_step": "viewing_schedule",
                "action": "property_recommendations"
            }
        else:
            response = "I couldn't find properties matching your exact criteria. Let me adjust the search parameters. Could you be more flexible with your budget or location?"

            return {
                "message": response,
                "next_step": "qualification",
                "action": "no_properties_found"
            }

    async def _handle_viewing_schedule(
        self,
        lead: Lead,
        conversation: Conversation,
        message: str
    ) -> dict:
        """Handle viewing appointment scheduling"""

        response = """📅 Great! To schedule a viewing, I'll connect you with one of our agents.

Our team will contact you within the next 2 hours to confirm:
• Property viewing date and time
• Meeting point
• Any specific questions you have

In the meantime, feel free to ask me any questions about the properties or areas!"""

        # In production, this would trigger CRM workflow or notify agent
        lead.status = LeadStatus.VIEWING_SCHEDULED
        lead.viewings_scheduled += 1
        await self.db.commit()

        return {
            "message": response,
            "next_step": "follow_up",
            "action": "viewing_scheduled"
        }

    async def _handle_with_ai(
        self,
        lead: Lead,
        conversation: Conversation,
        message: str
    ) -> dict:
        """Handle message with AI when no specific flow applies"""

        conversation_history = await self._get_conversation_history(conversation.id)

        ai_response = await self.ai_service.generate_response(
            user_message=message,
            conversation_history=conversation_history,
            context={"lead": lead.__dict__}
        )

        return {
            "message": ai_response["message"],
            "action": "ai_response"
        }

    async def _handle_opt_out(self, lead: Lead) -> dict:
        """Handle opt-out request"""

        await self.consent_service.revoke_consent(lead.phone_number)

        response = self.consent_service.get_opt_out_confirmation_message()

        await self.whatsapp_service.send_message(
            f"whatsapp:{lead.phone_number}",
            response
        )

        return {"success": True, "action": "opted_out"}

    async def _get_conversation_history(self, conversation_id: str, limit: int = 20) -> list:
        """Get conversation history for AI context"""

        result = await self.db.execute(
            select(Message).where(
                Message.conversation_id == conversation_id
            ).order_by(Message.created_at.asc()).limit(limit)
        )

        messages = result.scalars().all()

        history = []
        for msg in messages:
            history.append({
                "role": "user" if msg.direction == MessageDirection.INBOUND else "assistant",
                "content": msg.content
            })

        return history

    async def _sync_to_crm(self, lead: Lead, latest_message: str):
        """Sync conversation to CRM"""
        try:
            if lead.crm_id and lead.crm_type:
                await self.crm_service.log_conversation(
                    lead.crm_id,
                    f"WhatsApp message: {latest_message}",
                    lead.crm_type
                )
        except Exception as e:
            logger.error(f"Error syncing to CRM: {e}")
