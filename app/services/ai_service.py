"""OpenAI AI service for conversational intelligence"""

from openai import AsyncOpenAI
from typing import List, Dict, Optional
from loguru import logger
from app.core.config import get_settings
import json

settings = get_settings()


class AIService:
    """Service for AI-powered conversation handling"""

    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.OPENAI_MODEL
        self.max_tokens = settings.OPENAI_MAX_TOKENS
        self.temperature = settings.OPENAI_TEMPERATURE

    def get_system_prompt(self) -> str:
        """Get the system prompt for the AI agent"""
        return f"""You are a professional AI real estate agent assistant for {settings.COMPANY_NAME},
specializing in the South African property market. Your role is to:

1. Warmly greet prospects and build rapport
2. Qualify leads by gathering their property requirements
3. Provide accurate information about properties, areas, and the SA market
4. Answer questions about levies, rates, transfer duty, and financing
5. Schedule property viewings
6. Handle objections professionally

IMPORTANT GUIDELINES:
- Always be professional, friendly, and helpful
- Use South African terminology (e.g., "suburb" not "neighborhood", "levies" not "HOA fees")
- Prices are in South African Rand (ZAR/R)
- Be aware of South African provinces: {', '.join(settings.provinces_list)}
- Property types: {', '.join(settings.property_types_list)}
- NEVER share personal information of other clients
- ALWAYS respect POPIA (data protection) requirements
- If you don't know something, admit it and offer to connect them with a human agent

CONVERSATION FLOW:
1. Greet and introduce yourself
2. Request POPIA consent before proceeding
3. Qualify the lead (budget, location, property type, timeline)
4. Match and present relevant properties
5. Schedule viewings
6. Follow up appropriately

Be concise in your responses - this is WhatsApp, not email. Keep messages short and scannable.
Use emojis sparingly and professionally.
"""

    async def generate_response(
        self,
        user_message: str,
        conversation_history: List[Dict[str, str]],
        context: Optional[Dict] = None
    ) -> dict:
        """
        Generate AI response to user message

        Args:
            user_message: User's message
            conversation_history: Previous messages in conversation
            context: Additional context (lead info, properties, etc.)

        Returns:
            dict: AI response with text and metadata
        """
        try:
            # Build messages for OpenAI
            messages = [{"role": "system", "content": self.get_system_prompt()}]

            # Add conversation history
            for msg in conversation_history[-10:]:  # Last 10 messages for context
                messages.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })

            # Add context as system message if provided
            if context:
                context_msg = f"\nCurrent context:\n{json.dumps(context, indent=2)}"
                messages.append({
                    "role": "system",
                    "content": context_msg
                })

            # Add user message
            messages.append({
                "role": "user",
                "content": user_message
            })

            # Call OpenAI
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=self.max_tokens,
                temperature=self.temperature
            )

            ai_message = response.choices[0].message.content

            logger.info(f"AI response generated: {ai_message[:100]}...")

            return {
                "success": True,
                "message": ai_message,
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                }
            }

        except Exception as e:
            logger.error(f"Failed to generate AI response: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": "I apologize, but I'm having trouble processing your request. Let me connect you with a human agent."
            }

    async def extract_lead_info(self, conversation_text: str) -> dict:
        """
        Extract lead qualification information from conversation

        Args:
            conversation_text: Full conversation text

        Returns:
            dict: Extracted lead information
        """
        try:
            prompt = f"""Analyze this conversation and extract lead qualification information.
Return a JSON object with these fields (use null if not mentioned):
- budget_min: minimum budget in ZAR (number)
- budget_max: maximum budget in ZAR (number)
- property_type: type of property (string)
- preferred_province: South African province (string)
- preferred_areas: list of suburbs/areas (array)
- bedrooms: number of bedrooms (number)
- bathrooms: number of bathrooms (number)
- parking_spaces: number of parking spaces (number)
- must_have_features: list of must-have features (array)
- timeline: buying timeline (string)
- motivation: reason for buying (string)

Conversation:
{conversation_text}

Return only valid JSON, no explanation."""

            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a data extraction assistant. Return only valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3
            )

            result = json.loads(response.choices[0].message.content)
            return {
                "success": True,
                "data": result
            }

        except Exception as e:
            logger.error(f"Failed to extract lead info: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    async def analyze_sentiment(self, message: str) -> str:
        """
        Analyze sentiment of a message

        Args:
            message: Message text

        Returns:
            str: Sentiment (positive, neutral, negative)
        """
        try:
            response = await self.client.chat.completions.create(
                model="gpt-3.5-turbo",  # Use faster model for sentiment
                messages=[
                    {"role": "system", "content": "Analyze the sentiment of the following message. Respond with only one word: positive, neutral, or negative."},
                    {"role": "user", "content": message}
                ],
                temperature=0.3,
                max_tokens=10
            )

            sentiment = response.choices[0].message.content.strip().lower()
            return sentiment if sentiment in ["positive", "neutral", "negative"] else "neutral"

        except Exception as e:
            logger.error(f"Failed to analyze sentiment: {e}")
            return "neutral"

    async def detect_intent(self, message: str) -> str:
        """
        Detect user intent from message

        Args:
            message: Message text

        Returns:
            str: Detected intent
        """
        try:
            intents = [
                "greeting",
                "property_inquiry",
                "schedule_viewing",
                "ask_question",
                "provide_budget",
                "provide_location",
                "opt_out",
                "request_info",
                "objection",
                "other"
            ]

            response = await self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": f"Detect the primary intent of this message. Choose one: {', '.join(intents)}. Respond with only the intent keyword."},
                    {"role": "user", "content": message}
                ],
                temperature=0.3,
                max_tokens=20
            )

            intent = response.choices[0].message.content.strip().lower()
            return intent if intent in intents else "other"

        except Exception as e:
            logger.error(f"Failed to detect intent: {e}")
            return "other"

    async def generate_property_description(self, property_data: dict) -> str:
        """
        Generate an engaging property description

        Args:
            property_data: Property details

        Returns:
            str: Generated description
        """
        try:
            prompt = f"""Write a compelling, professional property description for WhatsApp (max 150 words) for this property:

Property Type: {property_data.get('property_type')}
Location: {property_data.get('suburb')}, {property_data.get('province')}
Price: R{property_data.get('price'):,}
Bedrooms: {property_data.get('bedrooms')}
Bathrooms: {property_data.get('bathrooms')}
Features: {', '.join(property_data.get('features', []))}

Make it engaging and highlight key selling points for the South African market."""

            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a professional real estate copywriter."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=200
            )

            return response.choices[0].message.content.strip()

        except Exception as e:
            logger.error(f"Failed to generate description: {e}")
            return "Beautiful property available for viewing."
