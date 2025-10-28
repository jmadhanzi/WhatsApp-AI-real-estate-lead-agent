"""WhatsApp webhook endpoints"""

from fastapi import APIRouter, Depends, Form, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from loguru import logger

from app.db.session import get_db
from app.schemas.webhook import WebhookResponse
from app.services.conversation_orchestrator import ConversationOrchestrator

router = APIRouter()


@router.post("/whatsapp", response_model=WebhookResponse)
async def whatsapp_webhook(
    background_tasks: BackgroundTasks,
    From: str = Form(...),
    To: str = Form(...),
    Body: str = Form(...),
    MessageSid: str = Form(...),
    NumMedia: Optional[str] = Form("0"),
    MediaUrl0: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db)
):
    """
    WhatsApp incoming message webhook

    This endpoint receives messages from Twilio WhatsApp Business API
    """
    try:
        logger.info(f"Received WhatsApp message from {From}: {Body[:50]}")

        # Clean phone number (remove 'whatsapp:' prefix)
        phone_number = From.replace("whatsapp:", "")

        # Process message in background to respond quickly to Twilio
        orchestrator = ConversationOrchestrator(db)

        # Handle the message
        result = await orchestrator.handle_incoming_message(
            phone_number=phone_number,
            message_text=Body,
            whatsapp_message_id=MessageSid
        )

        if result["success"]:
            return WebhookResponse(
                success=True,
                message="Message processed successfully",
                data={"action": result.get("action")}
            )
        else:
            logger.error(f"Error processing message: {result.get('error')}")
            return WebhookResponse(
                success=False,
                message=result.get("error", "Unknown error")
            )

    except Exception as e:
        logger.error(f"Webhook error: {e}", exc_info=True)
        return WebhookResponse(
            success=False,
            message="Internal server error"
        )


@router.get("/whatsapp/status")
async def whatsapp_status_webhook(
    MessageSid: str,
    MessageStatus: str
):
    """
    WhatsApp message status webhook

    Receives delivery status updates from Twilio
    """
    logger.info(f"Message {MessageSid} status: {MessageStatus}")

    # In production, you would update message status in database

    return {"status": "received"}
