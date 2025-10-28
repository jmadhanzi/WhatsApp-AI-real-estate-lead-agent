"""CRM integration service (HubSpot and Zoho)"""

from typing import Optional, Dict
from loguru import logger
from app.core.config import get_settings
import httpx

settings = get_settings()


class HubSpotService:
    """HubSpot CRM integration"""

    def __init__(self):
        self.api_key = settings.HUBSPOT_API_KEY
        self.base_url = "https://api.hubapi.com"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    async def create_contact(self, lead_data: dict) -> Optional[str]:
        """
        Create a contact in HubSpot

        Args:
            lead_data: Lead information

        Returns:
            str: HubSpot contact ID
        """
        try:
            async with httpx.AsyncClient() as client:
                # Prepare contact properties
                properties = {
                    "phone": lead_data.get("phone_number"),
                    "firstname": lead_data.get("first_name"),
                    "lastname": lead_data.get("last_name"),
                    "email": lead_data.get("email"),
                }

                # Add custom properties
                if lead_data.get("budget_min"):
                    properties["budget_min"] = lead_data["budget_min"]
                if lead_data.get("budget_max"):
                    properties["budget_max"] = lead_data["budget_max"]
                if lead_data.get("property_type"):
                    properties["property_type"] = lead_data["property_type"]
                if lead_data.get("preferred_province"):
                    properties["preferred_province"] = lead_data["preferred_province"]

                response = await client.post(
                    f"{self.base_url}/crm/v3/objects/contacts",
                    headers=self.headers,
                    json={"properties": properties}
                )

                if response.status_code == 201:
                    result = response.json()
                    contact_id = result["id"]
                    logger.info(f"Created HubSpot contact: {contact_id}")
                    return contact_id
                else:
                    logger.error(f"Failed to create HubSpot contact: {response.text}")
                    return None

        except Exception as e:
            logger.error(f"Error creating HubSpot contact: {e}")
            return None

    async def update_contact(self, contact_id: str, lead_data: dict) -> bool:
        """
        Update a contact in HubSpot

        Args:
            contact_id: HubSpot contact ID
            lead_data: Updated lead information

        Returns:
            bool: Success status
        """
        try:
            async with httpx.AsyncClient() as client:
                properties = {}

                # Update fields that are present
                if "first_name" in lead_data:
                    properties["firstname"] = lead_data["first_name"]
                if "last_name" in lead_data:
                    properties["lastname"] = lead_data["last_name"]
                if "email" in lead_data:
                    properties["email"] = lead_data["email"]
                if "budget_min" in lead_data:
                    properties["budget_min"] = lead_data["budget_min"]
                if "budget_max" in lead_data:
                    properties["budget_max"] = lead_data["budget_max"]

                response = await client.patch(
                    f"{self.base_url}/crm/v3/objects/contacts/{contact_id}",
                    headers=self.headers,
                    json={"properties": properties}
                )

                if response.status_code == 200:
                    logger.info(f"Updated HubSpot contact: {contact_id}")
                    return True
                else:
                    logger.error(f"Failed to update HubSpot contact: {response.text}")
                    return False

        except Exception as e:
            logger.error(f"Error updating HubSpot contact: {e}")
            return False

    async def create_note(self, contact_id: str, note_body: str) -> bool:
        """
        Add a note to a contact

        Args:
            contact_id: HubSpot contact ID
            note_body: Note content

        Returns:
            bool: Success status
        """
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/crm/v3/objects/notes",
                    headers=self.headers,
                    json={
                        "properties": {
                            "hs_note_body": note_body
                        },
                        "associations": [{
                            "to": {"id": contact_id},
                            "types": [{"associationCategory": "HUBSPOT_DEFINED", "associationTypeId": 202}]
                        }]
                    }
                )

                return response.status_code == 201

        except Exception as e:
            logger.error(f"Error creating HubSpot note: {e}")
            return False


class ZohoService:
    """Zoho CRM integration"""

    def __init__(self):
        self.client_id = settings.ZOHO_CLIENT_ID
        self.client_secret = settings.ZOHO_CLIENT_SECRET
        self.refresh_token = settings.ZOHO_REFRESH_TOKEN
        self.datacenter = settings.ZOHO_DATACENTER
        self.base_url = f"https://www.zohoapis.{self.datacenter}/crm/v3"
        self.access_token = None

    async def _get_access_token(self) -> Optional[str]:
        """Get or refresh access token"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"https://accounts.zoho.{self.datacenter}/oauth/v2/token",
                    data={
                        "refresh_token": self.refresh_token,
                        "client_id": self.client_id,
                        "client_secret": self.client_secret,
                        "grant_type": "refresh_token"
                    }
                )

                if response.status_code == 200:
                    self.access_token = response.json()["access_token"]
                    return self.access_token
                else:
                    logger.error(f"Failed to get Zoho access token: {response.text}")
                    return None

        except Exception as e:
            logger.error(f"Error getting Zoho access token: {e}")
            return None

    async def create_contact(self, lead_data: dict) -> Optional[str]:
        """
        Create a contact in Zoho CRM

        Args:
            lead_data: Lead information

        Returns:
            str: Zoho contact ID
        """
        try:
            if not self.access_token:
                await self._get_access_token()

            async with httpx.AsyncClient() as client:
                contact_data = {
                    "data": [{
                        "Phone": lead_data.get("phone_number"),
                        "First_Name": lead_data.get("first_name"),
                        "Last_Name": lead_data.get("last_name"),
                        "Email": lead_data.get("email"),
                        "Lead_Source": "WhatsApp"
                    }]
                }

                response = await client.post(
                    f"{self.base_url}/Contacts",
                    headers={
                        "Authorization": f"Zoho-oauthtoken {self.access_token}",
                        "Content-Type": "application/json"
                    },
                    json=contact_data
                )

                if response.status_code == 201:
                    result = response.json()
                    contact_id = result["data"][0]["details"]["id"]
                    logger.info(f"Created Zoho contact: {contact_id}")
                    return contact_id
                else:
                    logger.error(f"Failed to create Zoho contact: {response.text}")
                    return None

        except Exception as e:
            logger.error(f"Error creating Zoho contact: {e}")
            return None

    async def update_contact(self, contact_id: str, lead_data: dict) -> bool:
        """
        Update a contact in Zoho CRM

        Args:
            contact_id: Zoho contact ID
            lead_data: Updated lead information

        Returns:
            bool: Success status
        """
        try:
            if not self.access_token:
                await self._get_access_token()

            async with httpx.AsyncClient() as client:
                update_data = {"data": [{"id": contact_id}]}

                if "first_name" in lead_data:
                    update_data["data"][0]["First_Name"] = lead_data["first_name"]
                if "last_name" in lead_data:
                    update_data["data"][0]["Last_Name"] = lead_data["last_name"]
                if "email" in lead_data:
                    update_data["data"][0]["Email"] = lead_data["email"]

                response = await client.put(
                    f"{self.base_url}/Contacts",
                    headers={
                        "Authorization": f"Zoho-oauthtoken {self.access_token}",
                        "Content-Type": "application/json"
                    },
                    json=update_data
                )

                return response.status_code == 200

        except Exception as e:
            logger.error(f"Error updating Zoho contact: {e}")
            return False


class CRMService:
    """Unified CRM service"""

    def __init__(self):
        self.hubspot = HubSpotService() if settings.HUBSPOT_API_KEY else None
        self.zoho = ZohoService() if settings.ZOHO_CLIENT_ID else None

    async def sync_lead(self, lead_data: dict, crm_type: str = "hubspot") -> Optional[str]:
        """
        Sync lead to CRM

        Args:
            lead_data: Lead information
            crm_type: CRM type (hubspot or zoho)

        Returns:
            str: CRM contact ID
        """
        if crm_type == "hubspot" and self.hubspot:
            return await self.hubspot.create_contact(lead_data)
        elif crm_type == "zoho" and self.zoho:
            return await self.zoho.create_contact(lead_data)
        else:
            logger.warning(f"CRM type {crm_type} not configured")
            return None

    async def update_lead(
        self,
        crm_id: str,
        lead_data: dict,
        crm_type: str = "hubspot"
    ) -> bool:
        """
        Update lead in CRM

        Args:
            crm_id: CRM contact ID
            lead_data: Updated lead information
            crm_type: CRM type

        Returns:
            bool: Success status
        """
        if crm_type == "hubspot" and self.hubspot:
            return await self.hubspot.update_contact(crm_id, lead_data)
        elif crm_type == "zoho" and self.zoho:
            return await self.zoho.update_contact(crm_id, lead_data)
        else:
            return False

    async def log_conversation(
        self,
        crm_id: str,
        conversation: str,
        crm_type: str = "hubspot"
    ) -> bool:
        """
        Log conversation in CRM

        Args:
            crm_id: CRM contact ID
            conversation: Conversation text
            crm_type: CRM type

        Returns:
            bool: Success status
        """
        if crm_type == "hubspot" and self.hubspot:
            return await self.hubspot.create_note(crm_id, conversation)
        else:
            # Zoho note creation would be similar
            return False
