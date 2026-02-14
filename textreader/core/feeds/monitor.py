"""RSS feed monitoring with periodic polling."""

import feedparser
import logging
import threading
import time
from pathlib import Path
from typing import Optional, Dict, Any, List, Callable
from datetime import datetime

from .manager import FeedManager

logger = logging.getLogger(__name__)


class FeedMonitor:
    """Monitors RSS feeds and triggers conversions for new entries."""
    
    def __init__(
        self,
        feed_manager: FeedManager,
        conversion_callback: Optional[Callable] = None,
        check_interval: int = 300
    ):
        """
        Initialize feed monitor.
        
        Args:
            feed_manager: FeedManager instance for feed data
            conversion_callback: Function to call when new entry found
                                 Should accept (url, title, feed_id, engine)
            check_interval: Default check interval in seconds (5 minutes)
        """
        self.feed_manager = feed_manager
        self.conversion_callback = conversion_callback
        self.default_check_interval = check_interval
        
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
    
    def start(self, daemon: bool = True):
        """Start monitoring feeds in background thread."""
        if self._running:
            logger.warning("Feed monitor already running")
            return
        
        self._running = True
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._monitor_loop, daemon=daemon)
        self._thread.start()
        logger.info("Feed monitor started")
    
    def stop(self):
        """Stop monitoring feeds."""
        if not self._running:
            return
        
        self._running = False
        self._stop_event.set()
        
        if self._thread:
            self._thread.join(timeout=5)
        
        logger.info("Feed monitor stopped")
    
    def is_running(self) -> bool:
        """Check if monitor is running."""
        return self._running
    
    def _monitor_loop(self):
        """Main monitoring loop."""
        logger.info("Feed monitor loop started")
        
        while self._running and not self._stop_event.is_set():
            try:
                self.check_all_feeds()
            except Exception as e:
                logger.error(f"Error in monitor loop: {e}", exc_info=True)
            
            # Wait for next check (use event for interruptible sleep)
            self._stop_event.wait(timeout=60)  # Check every minute for feeds that need checking
    
    def check_all_feeds(self):
        """Check all feeds that are due for checking."""
        feeds_to_check = self.feed_manager.get_feeds_to_check()
        
        if not feeds_to_check:
            return
        
        logger.info(f"Checking {len(feeds_to_check)} feeds")
        
        for feed in feeds_to_check:
            if not self._running:
                break
            
            try:
                self.check_feed(feed.feed_id)
            except Exception as e:
                logger.error(f"Error checking feed {feed.title}: {e}", exc_info=True)
    
    def check_feed(self, feed_id: str) -> Dict[str, Any]:
        """
        Check a specific feed for new entries.
        
        Returns:
            Dictionary with check results:
            - checked: bool
            - new_entries: int
            - entries: List of entry dicts
            - error: Optional error message
        """
        feed = self.feed_manager.get_feed(feed_id)
        if not feed:
            return {'checked': False, 'error': 'Feed not found'}
        
        if not feed.enabled:
            return {'checked': False, 'error': 'Feed disabled'}
        
        logger.info(f"Checking feed: {feed.title} ({feed.url})")
        
        try:
            # Parse the feed
            parsed_feed = feedparser.parse(feed.url)
            
            if parsed_feed.bozo and hasattr(parsed_feed, 'bozo_exception'):
                error = str(parsed_feed.bozo_exception)
                logger.error(f"Error parsing feed {feed.title}: {error}")
                return {'checked': False, 'error': error}
            
            # Get new entries
            new_entries = self._get_new_entries(feed, parsed_feed.entries)
            
            # Update last checked timestamp
            last_entry_date = None
            if new_entries:
                # Get the most recent entry date
                entry = new_entries[0]
                if hasattr(entry, 'published_parsed') and entry.published_parsed:
                    last_entry_date = time.strftime('%Y-%m-%dT%H:%M:%SZ', entry.published_parsed)
                elif hasattr(entry, 'updated_parsed') and entry.updated_parsed:
                    last_entry_date = time.strftime('%Y-%m-%dT%H:%M:%SZ', entry.updated_parsed)
            
            self.feed_manager.update_last_checked(feed_id, last_entry_date)
            
            # Process new entries
            processed_entries = []
            for entry in new_entries:
                if not self._running:
                    break
                
                try:
                    result = self._process_entry(entry, feed)
                    processed_entries.append(result)
                except Exception as e:
                    logger.error(f"Error processing entry: {e}", exc_info=True)
            
            logger.info(f"Feed {feed.title}: found {len(new_entries)} new entries")
            
            return {
                'checked': True,
                'new_entries': len(new_entries),
                'entries': processed_entries
            }
        
        except Exception as e:
            logger.error(f"Error checking feed {feed.title}: {e}", exc_info=True)
            return {'checked': False, 'error': str(e)}
    
    def _get_new_entries(self, feed, entries: List) -> List:
        """Filter entries to find new ones since last check."""
        if not entries:
            return []
        
        # If never checked, return all entries (up to 10 most recent)
        if not feed.last_entry_date:
            return entries[:10]
        
        try:
            last_date = datetime.fromisoformat(feed.last_entry_date.replace('Z', '+00:00'))
        except:
            return entries[:10]
        
        new_entries = []
        for entry in entries:
            entry_date = None
            
            # Try to get entry date
            if hasattr(entry, 'published_parsed') and entry.published_parsed:
                entry_date = datetime(*entry.published_parsed[:6])
            elif hasattr(entry, 'updated_parsed') and entry.updated_parsed:
                entry_date = datetime(*entry.updated_parsed[:6])
            
            if entry_date and entry_date > last_date:
                new_entries.append(entry)
        
        return new_entries
    
    def _process_entry(self, entry, feed) -> Dict[str, Any]:
        """Process a single feed entry."""
        title = entry.get('title', 'Untitled')
        link = entry.get('link', '')
        
        logger.info(f"Processing entry: {title}")
        
        result = {
            'title': title,
            'link': link,
            'feed_id': feed.feed_id,
            'feed_title': feed.title,
            'processed': False
        }
        
        if not link:
            result['error'] = 'No link found'
            return result
        
        # Trigger conversion if callback provided and auto_convert enabled
        if feed.auto_convert and self.conversion_callback:
            try:
                job_id = self.conversion_callback(
                    url=link,
                    title=title,
                    feed_id=feed.feed_id,
                    engine=feed.engine
                )
                result['processed'] = True
                result['job_id'] = job_id
                logger.info(f"Queued conversion for: {title} (job: {job_id})")
            except Exception as e:
                result['error'] = str(e)
                logger.error(f"Error queuing conversion: {e}")
        
        return result
    
    def check_feed_validity(self, url: str) -> Dict[str, Any]:
        """
        Check if a feed URL is valid.
        
        Returns:
            Dictionary with validation results:
            - valid: bool
            - title: Feed title if valid
            - entry_count: Number of entries
            - error: Error message if invalid
        """
        try:
            parsed = feedparser.parse(url)
            
            if parsed.bozo and hasattr(parsed, 'bozo_exception'):
                return {
                    'valid': False,
                    'error': str(parsed.bozo_exception)
                }
            
            if not parsed.entries:
                return {
                    'valid': False,
                    'error': 'No entries found in feed'
                }
            
            title = parsed.feed.get('title', 'Untitled Feed')
            
            return {
                'valid': True,
                'title': title,
                'entry_count': len(parsed.entries),
                'latest_entry': parsed.entries[0].get('title') if parsed.entries else None
            }
        
        except Exception as e:
            return {
                'valid': False,
                'error': str(e)
            }
    
    def get_status(self) -> Dict[str, Any]:
        """Get monitor status."""
        return {
            'running': self._running,
            'total_feeds': len(self.feed_manager.list_feeds()),
            'enabled_feeds': len(self.feed_manager.list_feeds(enabled_only=True)),
            'feeds_due': len(self.feed_manager.get_feeds_to_check())
        }
