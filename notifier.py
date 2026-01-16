#!/usr/bin/env python3

# File: notifier.py
# Author: Hadi Cahyadi <cumulus13@gmail.com>
# Date: 2026-01-17
# Description: 
# License: MIT

import socket
from typing import Dict, List
# from loguru import logger
from richcolorlog import setup_logging  # type: ignore
logger = setup_logging()
from tenacity import retry, stop_after_attempt, wait_exponential
from pathlib3 import Path  # type: ignore

try:
    from gntplib import GrowlNotifier  # type: ignore
    GROWL_AVAILABLE = True
except ImportError:
    GROWL_AVAILABLE = False
    logger.warning("Growl notifier not available")

from config import settings

class NotificationManager:
    """Manage all notification methods."""
    
    def __init__(self):
        self.growl = None
        self.registered = False
        
        if GROWL_AVAILABLE:
            self._init_growl()
    
    def _init_growl(self):
        """Initialize Growl notifier."""
        try:
            self.growl = GrowlNotifier(
                applicationName=settings.GROWL_APP_NAME,
                notifications=["New Article", "Monitor Status"],
                defaultNotifications=["New Article"],
                hostname=settings.GROWL_SERVER,
                port=settings.GROWL_PORT,
                password=settings.GROWL_PASSWORD,
                icon=str(Path(__file__).parent / 'medium.png')
            )
            
            # Register with Growl server
            if self._test_growl_connection():
                self.growl.register()
                self.registered = True
                logger.info("Growl notifier initialized")
        except Exception as e:
            logger.error(f"Failed to initialize Growl: {e}")
            self.growl = None
    
    def _test_growl_connection(self) -> bool:
        """Test connection to Growl server."""
        try:
            sock = socket.create_connection(
                (settings.GROWL_SERVER, settings.GROWL_PORT),
                timeout=5
            )
            sock.close()
            return True
        except (socket.timeout, ConnectionRefusedError):
            logger.warning(f"Growl server not reachable at {settings.GROWL_SERVER}:{settings.GROWL_PORT}")
            return False
        except Exception as e:
            logger.error(f"Growl connection test failed: {e}")
            return False
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10)
    )
    def send_growl_notification(
        self,
        title: str,
        message: str,
        notification_type: str = "New Article",
        priority: int = 0,
        sticky: bool = False
    ) -> bool:
        """Send notification via Growl."""
        if not self.growl or not self.registered:
            logger.warning("Growl notifier not available")
            return False
        
        try:
            self.growl.notify(
                noteType=notification_type,
                title=title,
                description=message,
                priority=priority,
                sticky=sticky,
                icon=str(Path(__file__).parent / 'medium.png')
            )
            logger.debug(f"Growl notification sent: {title}")
            return True
        except Exception as e:
            logger.error(f"Failed to send Growl notification: {e}")
            raise
    
    def send_article_notification(self, article: Dict):
        """Send notification for a new article."""
        title = f"📝 New Medium Article: {article.get('title', 'Untitled')}"
        
        # Truncate long messages
        description = article.get('description', '')
        if len(description) > 200:
            description = description[:197] + "..."
        
        message = f"""
{article.get('title', 'Untitled')}

{description}

Published: {article.get('pubDate', 'Unknown date')}
Link: {article.get('link', '#')}
"""
        
        return self.send_growl_notification(
            title=title,
            message=message.strip(),
            notification_type="New Article",
            priority=1,
            sticky=False
        )
    
    def send_system_notification(self, title: str, message: str):
        """Send system/status notification."""
        return self.send_growl_notification(
            title=f"🤖 Medium Monitor: {title}",
            message=message,
            notification_type="Monitor Status",
            priority=0,
            sticky=False
        )

notifier = NotificationManager()