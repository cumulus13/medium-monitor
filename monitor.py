#!/usr/bin/env python3

# File: monitor.py
# Author: Hadi Cahyadi <cumulus13@gmail.com>
# Date: 2026-01-17
# Description: Medium RSS Monitor - Production-ready monitoring system
# License: MIT

"""
Medium RSS Monitor - Production-ready monitoring system
Usage: python monitor.py [username]
"""

import sys
import time
import signal
from datetime import datetime
from typing import Dict, List, Optional
import json

import requests
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log
)
# from loguru import logger
from richcolorlog import setup_logging  # type: ignore
logger = setup_logging()
import schedule

from config import settings
from storage import storage
from notifier import notifier

class MediumRSSMonitor:
    """Main monitor class for Medium RSS feeds."""
    
    def __init__(self, username: Optional[str] = None):
        self.username = username or settings.MEDIUM_USERNAME
        self.running = False
        self.stats = {
            'checks': 0,
            'new_articles': 0,
            'errors': 0,
            'last_check': None,
            'start_time': datetime.now()
        }
        
        signal.signal(signal.SIGINT, self._shutdown)
        signal.signal(signal.SIGTERM, self._shutdown)
    
    def _build_rss_url(self) -> str:
        """Build the RSS2JSON API URL."""
        base_url = f"https://api.rss2json.com/v1/api.json"
        rss_url = f"https://medium.com/feed/@{self.username}"
        
        params = {
            'rss_url': rss_url,
            'api_key': settings.RSS2JSON_API_KEY
        }
        
        # Remove None values
        params = {k: v for k, v in params.items() if v is not None}
        
        return f"{base_url}?{'&'.join([f'{k}={v}' for k, v in params.items()])}"
    
    @retry(
        stop=stop_after_attempt(settings.MAX_RETRIES),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        retry=retry_if_exception_type(
            (requests.exceptions.Timeout, 
             requests.exceptions.ConnectionError)
        ),
        before_sleep=before_sleep_log(logger, "WARNING")
    )
    def _fetch_rss_feed(self) -> Optional[Dict]:
        """Fetch and parse RSS feed with retry logic."""
        url = self._build_rss_url()
        
        try:
            response = requests.get(
                url,
                timeout=settings.REQUEST_TIMEOUT,
                headers={
                    'User-Agent': 'MediumMonitor/1.0 (+https://github.com/your-repo)'
                }
            )
            response.raise_for_status()
            
            data = response.json()
            
            if data.get('status') != 'ok':
                logger.error(f"RSS2JSON API error: {data.get('message', 'Unknown error')}")
                return None
            
            return data
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed: {e}")
            raise
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON response: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            return None
    
    def _process_feed(self, feed_data: Dict) -> List[Dict]:
        """Process RSS feed data and extract articles."""
        if not feed_data or 'items' not in feed_data:
            return []
        
        articles = []
        for item in feed_data.get('items', []):
            article = {
                'title': item.get('title', 'Untitled'),
                'link': item.get('link', ''),
                'description': item.get('description', ''),
                'pubDate': item.get('pubDate', ''),
                'author': item.get('author', ''),
                'categories': item.get('categories', []),
                'guid': item.get('guid', '')
            }
            articles.append(article)
        
        return articles
    
    def check_for_new_articles(self):
        """Main check function to be scheduled."""
        logger.info(f"Checking for new articles from @{self.username}")
        
        try:
            # Fetch feed
            feed_data = self._fetch_rss_feed()
            
            if not feed_data:
                self.stats['errors'] += 1
                return
            
            # Process articles
            articles = self._process_feed(feed_data)
            
            # Find new articles
            new_articles = storage.get_new_articles(articles)
            
            # Send notifications for new articles
            # for article in new_articles:
            #     logger.info(f"New article found: {article['title']}")
            #     notifier.send_article_notification(article)
            #     storage.add_article(article)

            # Send notifications for new articles
            for i, article in enumerate(new_articles):
                logger.info(f"New article found: {article['title']}")
                notifier.send_article_notification(article)
                storage.add_article(article)
                
                # Small delay to avoid overwhelming Growl/Redis
                if i < len(new_articles) - 1:  # Don't delay after last article
                    time.sleep(0.5)
            
            # Update stats
            self.stats['checks'] += 1
            self.stats['new_articles'] += len(new_articles)
            self.stats['last_check'] = datetime.now().isoformat()
            
            logger.info(f"Check complete. Found {len(new_articles)} new articles")
            
            # Send periodic status update (every 10 checks)
            if self.stats['checks'] % 10 == 0:
                self._send_status_update()
                
        except Exception as e:
            logger.error(f"Check failed: {e}")
            self.stats['errors'] += 1
    
    def _send_status_update(self):
        """Send periodic status notification."""
        uptime = datetime.now() - self.stats['start_time']
        hours = uptime.total_seconds() / 3600
        
        message = f"""
        📊 Medium Monitor Status
        
        Username: @{self.username}
        Total checks: {self.stats['checks']}
        New articles found: {self.stats['new_articles']}
        Errors: {self.stats['errors']}
        Uptime: {hours:.1f} hours
        Last check: {self.stats['last_check']}
        """
        
        notifier.send_system_notification("Status Update", message.strip())
    
    def run(self):
        """Run the monitor continuously."""
        logger.info(f"Starting Medium RSS Monitor for @{self.username}")
        notifier.send_system_notification(
            "Monitor Started",
            f"Now monitoring @{self.username}'s Medium feed"
        )
        
        # Schedule checks
        schedule.every(settings.CHECK_INTERVAL_MINUTES).minutes.do(
            self.check_for_new_articles
        )
        
        # Initial check
        self.check_for_new_articles()
        
        self.running = True
        logger.info(f"Monitor started. Checking every {settings.CHECK_INTERVAL_MINUTES} minutes")
        
        # Main loop
        while self.running:
            try:
                schedule.run_pending()
                time.sleep(1)
            except KeyboardInterrupt:
                break
            except Exception as e:
                logger.error(f"Main loop error: {e}")
                time.sleep(60)
    
    def _shutdown(self, signum, frame):
        """Graceful shutdown handler."""
        logger.info("Shutting down Medium Monitor...")
        self.running = False
        
        notifier.send_system_notification(
            "Monitor Stopped",
            f"Stopped monitoring @{self.username}'s Medium feed"
        )
        
        # Cleanup old articles
        storage.cleanup_old_articles(days_old=7)
        
        sys.exit(0)

def main():
    """Main entry point."""
    # Get username from command line or environment
    username = None
    if len(sys.argv) > 1:
        username = sys.argv[1]
    
    monitor = MediumRSSMonitor(username)
    
    # Validate username
    if not monitor.username:
        logger.error("No Medium username provided!")
        logger.error("Usage: python monitor.py [username]")
        logger.error("Or set MEDIUM_USERNAME in .env file")
        sys.exit(1)
    
    # Run monitor
    try:
        monitor.run()
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()