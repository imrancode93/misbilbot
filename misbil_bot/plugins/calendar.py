"""
Calendar Plugin - Google Calendar integration.

Provides calendar event queries and notifications.
"""

import asyncio
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)

try:
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    GOOGLE_CALENDAR_AVAILABLE = True
except ImportError:
    GOOGLE_CALENDAR_AVAILABLE = False
    logger.warning("Google Calendar API not available. Install with: pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib")

from misbil_bot.plugins.base import BasePlugin


class CalendarPlugin(BasePlugin):
    """Google Calendar plugin for event management."""
    
    def __init__(self, config: dict, event_bus):
        """Initialize calendar plugin.
        
        Config options:
            credentials_path: Path to Google service account credentials JSON
            project_id: GCP project ID (optional)
            calendar_id: Calendar ID to use (default: 'primary')
            check_interval: How often to check for upcoming events (seconds, default: 60)
            notification_advance: Minutes before event to notify (default: 15)
        """
        super().__init__(config, event_bus)
        # Get credentials path from plugin config or cloud config
        self.credentials_path = config.get('credentials_path', 'credentials.json')
        self.project_id = config.get('project_id', None)
        self.calendar_id = config.get('calendar_id', 'primary')
        self.check_interval = config.get('check_interval', 60)
        self.notification_advance = config.get('notification_advance', 15)
        
        self.service = None
        self._task = None
        self.last_checked = None
    
    async def initialize(self):
        """Initialize Google Calendar service."""
        if not GOOGLE_CALENDAR_AVAILABLE:
            logger.warning("Google Calendar API not available. Calendar plugin disabled.")
            self.initialized = True
            return
        
        if not Path(self.credentials_path).exists():
            logger.error(f"Credentials file not found: {self.credentials_path}")
            self.initialized = True
            return
        
        try:
            # Load credentials
            credentials = service_account.Credentials.from_service_account_file(
                self.credentials_path,
                scopes=['https://www.googleapis.com/auth/calendar.readonly']
            )
            
            # Build service
            self.service = build('calendar', 'v3', credentials=credentials)
            
            # Get service account email for sharing instructions
            service_account_email = credentials.service_account_email
            logger.info(f"📧 Service Account Email: {service_account_email}")
            
            # Test connection
            await self._test_connection()
            
            self.initialized = True
            logger.info("Calendar plugin initialized")
            
            # Subscribe to intent events
            self.event_bus.subscribe('intent_detected', self._on_intent)
            
        except Exception as e:
            logger.error(f"Failed to initialize calendar plugin: {e}", exc_info=True)
            self.service = None
            self.initialized = True
    
    async def _test_connection(self):
        """Test Google Calendar API connection."""
        try:
            # Try to get calendar list
            result = await asyncio.to_thread(
                lambda: self.service.calendarList().list().execute()
            )
            calendars = result.get('items', [])
            logger.info(f"Connected to Google Calendar. Found {len(calendars)} calendars.")
            
            if calendars:
                logger.info("Available calendars:")
                for cal in calendars:
                    cal_id = cal.get('id', 'unknown')
                    cal_summary = cal.get('summary', 'Untitled')
                    cal_access = cal.get('accessRole', 'unknown')
                    logger.info(f"  - {cal_summary} (ID: {cal_id}, Access: {cal_access})")
            else:
                logger.warning("⚠️  No calendars found! The service account needs to be shared with your calendar.")
                logger.warning(f"   Service account email: {self.service._http.credentials.service_account_email if hasattr(self.service._http, 'credentials') else 'check credentials.json'}")
                logger.warning("   To fix: Go to Google Calendar → Settings → Share with specific people")
                logger.warning("   → Add the service account email with 'See all event details' permission")
            
        except HttpError as e:
            logger.error(f"Google Calendar API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to test calendar connection: {e}")
            raise
    
    async def start(self):
        """Start calendar monitoring."""
        await super().start()
        
        if self.service:
            # Start background task to check for upcoming events
            self._task = asyncio.create_task(self._monitor_events())
    
    async def _monitor_events(self):
        """Monitor calendar for upcoming events."""
        while True:
            try:
                await self._check_upcoming_events()
                await asyncio.sleep(self.check_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error monitoring calendar: {e}")
                await asyncio.sleep(self.check_interval)
    
    async def _check_upcoming_events(self):
        """Check for upcoming events and send notifications."""
        try:
            # Use timezone-aware UTC timestamps to avoid naive/aware datetime math errors
            now = datetime.now(timezone.utc)
            time_min = now.isoformat().replace('+00:00', 'Z')
            time_max = (now + timedelta(minutes=self.notification_advance)).isoformat().replace('+00:00', 'Z')
            
            events = await self.get_events(time_min=time_min, time_max=time_max)
            
            for event in events:
                start_time = event.get('start', {}).get('dateTime') or event.get('start', {}).get('date')
                if start_time:
                    # Ensure event_dt is timezone-aware (UTC) for subtraction
                    event_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
                    if event_dt.tzinfo is None:
                        event_dt = event_dt.replace(tzinfo=timezone.utc)
                    minutes_until = (event_dt - now).total_seconds() / 60
                    
                    # Notify if event is starting soon
                    if 0 <= minutes_until <= self.notification_advance:
                        self.event_bus.publish('calendar_event_soon', {
                            'event': event,
                            'minutes_until': minutes_until
                        })
                        
                        # Send TTS notification
                        summary = event.get('summary', 'Event')
                        self.event_bus.publish('tts_request', {
                            'text': f"Reminder: {summary} in {int(minutes_until)} minutes"
                        })
            
            self.last_checked = now
            
        except Exception as e:
            logger.error(f"Error checking upcoming events: {e}")
    
    async def get_events(self, time_min: Optional[str] = None, time_max: Optional[str] = None, max_results: int = 10) -> List[Dict[str, Any]]:
        """Get calendar events.
        
        Args:
            time_min: Minimum time for events (ISO format)
            time_max: Maximum time for events (ISO format)
            max_results: Maximum number of events to return
            
        Returns:
            List of event dictionaries
        """
        if not self.service:
            logger.warning("Calendar service not initialized - cannot fetch events")
            return []
        
        try:
            if not time_min:
                time_min = datetime.utcnow().isoformat() + 'Z'
            
            logger.info(f"Fetching calendar events from {self.calendar_id} (timeMin: {time_min}, timeMax: {time_max})")
            
            result = await asyncio.to_thread(
                lambda: self.service.events().list(
                    calendarId=self.calendar_id,
                    timeMin=time_min,
                    timeMax=time_max,
                    maxResults=max_results,
                    singleEvents=True,
                    orderBy='startTime'
                ).execute()
            )
            
            events = result.get('items', [])
            logger.info(f"✅ Fetched {len(events)} events from calendar '{self.calendar_id}'")
            if events:
                for i, event in enumerate(events[:3]):  # Log first 3 events
                    summary = event.get('summary', 'Untitled')
                    start = event.get('start', {}).get('dateTime') or event.get('start', {}).get('date')
                    logger.info(f"  Event {i+1}: {summary} (start: {start})")
            
            return events
            
        except HttpError as e:
            logger.error(f"Google Calendar API error: {e}")
            logger.error(f"  Calendar ID: {self.calendar_id}")
            logger.error(f"  Error details: {e.error_details if hasattr(e, 'error_details') else 'N/A'}")
            return []
        except Exception as e:
            logger.error(f"Error getting calendar events: {e}", exc_info=True)
            return []
    
    async def get_upcoming_events(self, hours_ahead: int = 24) -> List[Dict[str, Any]]:
        """Get upcoming events in the next N hours.
        
        Args:
            hours_ahead: Number of hours to look ahead
            
        Returns:
            List of event dictionaries
        """
        time_min = datetime.utcnow().isoformat() + 'Z'
        time_max = (datetime.utcnow() + timedelta(hours=hours_ahead)).isoformat() + 'Z'
        return await self.get_events(time_min=time_min, time_max=time_max)
    
    async def _on_intent(self, event_data: dict):
        """Handle calendar-related intents."""
        intent = event_data.get('intent', {})
        intent_name = intent.get('name')
        params = intent.get('params', {})
        
        if intent_name == 'show_calendar' or intent_name == 'check_calendar':
            logger.info(f"📅 Handling calendar query: {intent_name}")
            
            # For "today", get events from now until end of today
            # For general calendar check, get next 24 hours
            now = datetime.utcnow()
            time_min = now.isoformat() + 'Z'
            # Get events for next 7 days to catch "today" events properly
            time_max = (now + timedelta(days=7)).isoformat() + 'Z'
            
            events = await self.get_events(time_min=time_min, time_max=time_max, max_results=20)
            
            if events:
                # Filter to today's events if user asked "today"
                today_events = []
                for event in events:
                    start = event.get('start', {}).get('dateTime') or event.get('start', {}).get('date')
                    if start:
                        try:
                            dt = datetime.fromisoformat(start.replace('Z', '+00:00'))
                            # Check if event is today (UTC)
                            if dt.date() == now.date():
                                today_events.append(event)
                        except:
                            pass
                
                # Use today's events if any, otherwise use all upcoming events
                display_events = today_events if today_events else events[:5]
                
                if display_events:
                    if today_events:
                        response = f"You have {len(today_events)} event{'s' if len(today_events) > 1 else ''} today:\n"
                    else:
                        response = f"You have {len(display_events)} upcoming event{'s' if len(display_events) > 1 else ''}:\n"
                    
                    for event in display_events:
                        summary = event.get('summary', 'Untitled Event')
                        start = event.get('start', {}).get('dateTime') or event.get('start', {}).get('date')
                        if start:
                            try:
                                dt = datetime.fromisoformat(start.replace('Z', '+00:00'))
                                response += f"- {summary} at {dt.strftime('%I:%M %p')}\n"
                            except:
                                response += f"- {summary}\n"
                    
                    logger.info(f"📅 Calendar response: {len(display_events)} events found")
                    self.event_bus.publish('llm_response_ready', {'response': response})
                    # Also publish for LCD display
                    self.event_bus.publish('show_calendar_events', {'events': display_events})
                else:
                    logger.info("📅 No events found for today")
                    self.event_bus.publish('llm_response_ready', {'response': "You have no events today."})
                    self.event_bus.publish('show_calendar_events', {'events': []})
            else:
                logger.warning("📅 No events returned from calendar API")
                self.event_bus.publish('llm_response_ready', {'response': "You have no upcoming events."})
                self.event_bus.publish('show_calendar_events', {'events': []})
        
        elif intent_name == 'next_event':
            events = await self.get_upcoming_events(hours_ahead=168)  # Next week
            if events:
                event = events[0]
                summary = event.get('summary', 'Untitled Event')
                start = event.get('start', {}).get('dateTime') or event.get('start', {}).get('date')
                if start:
                    try:
                        dt = datetime.fromisoformat(start.replace('Z', '+00:00'))
                        response = f"Your next event is {summary} at {dt.strftime('%I:%M %p on %B %d')}"
                    except:
                        response = f"Your next event is {summary}"
                else:
                    response = f"Your next event is {summary}"
                self.event_bus.publish('llm_response_ready', {'response': response})
            else:
                self.event_bus.publish('llm_response_ready', {'response': "You have no upcoming events."})
    
    async def shutdown(self):
        """Shutdown calendar plugin."""
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        
        await super().shutdown()

