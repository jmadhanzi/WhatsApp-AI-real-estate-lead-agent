"""Google Calendar integration for appointment scheduling"""

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from typing import Optional, List, Dict
from datetime import datetime, timedelta
from loguru import logger
from app.core.config import get_settings
import pytz

settings = get_settings()


class CalendarService:
    """Service for Google Calendar integration"""

    def __init__(self):
        self.calendar_id = settings.GOOGLE_CALENDAR_ID
        self.tz = pytz.timezone(settings.DEFAULT_TIMEZONE)

    def _get_service(self):
        """Get Google Calendar service"""
        try:
            # Note: In production, you'd implement proper OAuth flow
            # This is a simplified version
            creds = Credentials(
                token=None,
                refresh_token=None,
                token_uri="https://oauth2.googleapis.com/token",
                client_id=settings.GOOGLE_CLIENT_ID,
                client_secret=settings.GOOGLE_CLIENT_SECRET
            )

            service = build('calendar', 'v3', credentials=creds)
            return service

        except Exception as e:
            logger.error(f"Error getting Calendar service: {e}")
            return None

    async def get_available_slots(
        self,
        date: str,
        duration_minutes: int = 60
    ) -> List[Dict]:
        """
        Get available time slots for a given date

        Args:
            date: Date in YYYY-MM-DD format
            duration_minutes: Appointment duration

        Returns:
            List of available time slots
        """
        try:
            # Define working hours (9 AM to 5 PM)
            start_hour = 9
            end_hour = 17

            # Parse date
            target_date = datetime.fromisoformat(date)
            target_date = self.tz.localize(target_date)

            # Generate time slots
            slots = []
            current_time = target_date.replace(hour=start_hour, minute=0, second=0)
            end_time = target_date.replace(hour=end_hour, minute=0, second=0)

            while current_time < end_time:
                slot_end = current_time + timedelta(minutes=duration_minutes)

                if slot_end <= end_time:
                    slots.append({
                        "start": current_time.isoformat(),
                        "end": slot_end.isoformat(),
                        "formatted": current_time.strftime("%I:%M %p")
                    })

                # Move to next slot (30-minute intervals)
                current_time += timedelta(minutes=30)

            # In production, you would check against existing events
            # and remove booked slots

            return slots

        except Exception as e:
            logger.error(f"Error getting available slots: {e}")
            return []

    async def create_viewing_appointment(
        self,
        lead_name: str,
        lead_phone: str,
        lead_email: Optional[str],
        property_address: str,
        start_time: str,
        end_time: str,
        agent_name: str,
        agent_email: str
    ) -> Optional[str]:
        """
        Create a property viewing appointment

        Args:
            lead_name: Lead's name
            lead_phone: Lead's phone
            lead_email: Lead's email (optional)
            property_address: Property address
            start_time: Start time (ISO format)
            end_time: End time (ISO format)
            agent_name: Agent's name
            agent_email: Agent's email

        Returns:
            str: Event ID
        """
        try:
            service = self._get_service()
            if not service:
                return None

            # Create event
            event = {
                'summary': f'Property Viewing - {property_address}',
                'location': property_address,
                'description': f"""Property Viewing Appointment

Property: {property_address}
Client: {lead_name}
Phone: {lead_phone}
Email: {lead_email or 'Not provided'}

Agent: {agent_name}
""",
                'start': {
                    'dateTime': start_time,
                    'timeZone': settings.DEFAULT_TIMEZONE,
                },
                'end': {
                    'dateTime': end_time,
                    'timeZone': settings.DEFAULT_TIMEZONE,
                },
                'attendees': [
                    {'email': agent_email},
                ],
                'reminders': {
                    'useDefault': False,
                    'overrides': [
                        {'method': 'email', 'minutes': 24 * 60},  # 1 day before
                        {'method': 'popup', 'minutes': 60},  # 1 hour before
                    ],
                },
            }

            # Add lead email if provided
            if lead_email:
                event['attendees'].append({'email': lead_email})

            # Insert event
            event_result = service.events().insert(
                calendarId=self.calendar_id,
                body=event
            ).execute()

            event_id = event_result['id']
            logger.info(f"Created viewing appointment: {event_id}")

            return event_id

        except Exception as e:
            logger.error(f"Error creating appointment: {e}")
            return None

    async def cancel_appointment(self, event_id: str) -> bool:
        """
        Cancel an appointment

        Args:
            event_id: Google Calendar event ID

        Returns:
            bool: Success status
        """
        try:
            service = self._get_service()
            if not service:
                return False

            service.events().delete(
                calendarId=self.calendar_id,
                eventId=event_id
            ).execute()

            logger.info(f"Cancelled appointment: {event_id}")
            return True

        except Exception as e:
            logger.error(f"Error cancelling appointment: {e}")
            return False

    async def reschedule_appointment(
        self,
        event_id: str,
        new_start_time: str,
        new_end_time: str
    ) -> bool:
        """
        Reschedule an appointment

        Args:
            event_id: Google Calendar event ID
            new_start_time: New start time (ISO format)
            new_end_time: New end time (ISO format)

        Returns:
            bool: Success status
        """
        try:
            service = self._get_service()
            if not service:
                return False

            # Get existing event
            event = service.events().get(
                calendarId=self.calendar_id,
                eventId=event_id
            ).execute()

            # Update times
            event['start']['dateTime'] = new_start_time
            event['end']['dateTime'] = new_end_time

            # Update event
            service.events().update(
                calendarId=self.calendar_id,
                eventId=event_id,
                body=event
            ).execute()

            logger.info(f"Rescheduled appointment: {event_id}")
            return True

        except Exception as e:
            logger.error(f"Error rescheduling appointment: {e}")
            return False
