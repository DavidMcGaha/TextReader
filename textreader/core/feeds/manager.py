"""Feed subscription and storage management."""

import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class Feed:
    """Represents an RSS feed subscription."""
    
    def __init__(
        self,
        feed_id: str,
        url: str,
        title: str,
        tags: List[str] = None,
        enabled: bool = True,
        last_checked: Optional[str] = None,
        last_entry_date: Optional[str] = None,
        check_interval: int = 3600,
        auto_convert: bool = True,
        engine: str = "gtts",
        created_at: Optional[str] = None
    ):
        self.feed_id = feed_id
        self.url = url
        self.title = title
        self.tags = tags or []
        self.enabled = enabled
        self.last_checked = last_checked
        self.last_entry_date = last_entry_date
        self.check_interval = check_interval
        self.auto_convert = auto_convert
        self.engine = engine
        self.created_at = created_at or datetime.utcnow().isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert feed to dictionary."""
        return {
            'feed_id': self.feed_id,
            'url': self.url,
            'title': self.title,
            'tags': self.tags,
            'enabled': self.enabled,
            'last_checked': self.last_checked,
            'last_entry_date': self.last_entry_date,
            'check_interval': self.check_interval,
            'auto_convert': self.auto_convert,
            'engine': self.engine,
            'created_at': self.created_at
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Feed':
        """Create feed from dictionary."""
        return cls(**data)


class FeedManager:
    """Manages feed subscriptions and storage."""
    
    def __init__(self, storage_path: Path):
        self.storage_path = Path(storage_path).expanduser()
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self._feeds: Dict[str, Feed] = {}
        self._load()
    
    def _load(self):
        """Load feeds from storage."""
        if not self.storage_path.exists():
            self._save()
            return
        
        try:
            with open(self.storage_path, 'r') as f:
                data = json.load(f)
                for feed_data in data.get('feeds', []):
                    feed = Feed.from_dict(feed_data)
                    self._feeds[feed.feed_id] = feed
            logger.info(f"Loaded {len(self._feeds)} feeds from {self.storage_path}")
        except Exception as e:
            logger.error(f"Error loading feeds: {e}")
            self._feeds = {}
    
    def _save(self):
        """Save feeds to storage."""
        try:
            data = {
                'feeds': [feed.to_dict() for feed in self._feeds.values()],
                'updated_at': datetime.utcnow().isoformat()
            }
            with open(self.storage_path, 'w') as f:
                json.dump(data, f, indent=2)
            logger.debug(f"Saved {len(self._feeds)} feeds to {self.storage_path}")
        except Exception as e:
            logger.error(f"Error saving feeds: {e}")
    
    def add_feed(
        self,
        url: str,
        title: str,
        tags: List[str] = None,
        check_interval: int = 3600,
        auto_convert: bool = True,
        engine: str = "gtts"
    ) -> Feed:
        """Add a new feed subscription."""
        import hashlib
        feed_id = hashlib.md5(url.encode()).hexdigest()[:12]
        
        if feed_id in self._feeds:
            raise ValueError(f"Feed already exists: {url}")
        
        feed = Feed(
            feed_id=feed_id,
            url=url,
            title=title,
            tags=tags or [],
            check_interval=check_interval,
            auto_convert=auto_convert,
            engine=engine
        )
        
        self._feeds[feed_id] = feed
        self._save()
        logger.info(f"Added feed: {title} ({url})")
        return feed
    
    def remove_feed(self, feed_id: str) -> bool:
        """Remove a feed subscription."""
        if feed_id not in self._feeds:
            return False
        
        feed = self._feeds.pop(feed_id)
        self._save()
        logger.info(f"Removed feed: {feed.title}")
        return True
    
    def get_feed(self, feed_id: str) -> Optional[Feed]:
        """Get feed by ID."""
        return self._feeds.get(feed_id)
    
    def list_feeds(
        self,
        enabled_only: bool = False,
        tag: Optional[str] = None
    ) -> List[Feed]:
        """List all feeds with optional filtering."""
        feeds = list(self._feeds.values())
        
        if enabled_only:
            feeds = [f for f in feeds if f.enabled]
        
        if tag:
            feeds = [f for f in feeds if tag in f.tags]
        
        return feeds
    
    def update_feed(
        self,
        feed_id: str,
        **kwargs
    ) -> Optional[Feed]:
        """Update feed properties."""
        feed = self._feeds.get(feed_id)
        if not feed:
            return None
        
        for key, value in kwargs.items():
            if hasattr(feed, key):
                setattr(feed, key, value)
        
        self._save()
        logger.debug(f"Updated feed: {feed.title}")
        return feed
    
    def update_last_checked(
        self,
        feed_id: str,
        last_entry_date: Optional[str] = None
    ):
        """Update feed's last checked timestamp."""
        feed = self._feeds.get(feed_id)
        if feed:
            feed.last_checked = datetime.utcnow().isoformat()
            if last_entry_date:
                feed.last_entry_date = last_entry_date
            self._save()
    
    def get_feeds_to_check(self) -> List[Feed]:
        """Get feeds that need to be checked."""
        from datetime import timedelta
        
        now = datetime.utcnow()
        feeds_to_check = []
        
        for feed in self._feeds.values():
            if not feed.enabled:
                continue
            
            if not feed.last_checked:
                feeds_to_check.append(feed)
                continue
            
            last_checked = datetime.fromisoformat(feed.last_checked)
            elapsed = (now - last_checked).total_seconds()
            
            if elapsed >= feed.check_interval:
                feeds_to_check.append(feed)
        
        return feeds_to_check
    
    def get_stats(self) -> Dict[str, Any]:
        """Get feed statistics."""
        enabled = sum(1 for f in self._feeds.values() if f.enabled)
        disabled = len(self._feeds) - enabled
        
        return {
            'total_feeds': len(self._feeds),
            'enabled': enabled,
            'disabled': disabled,
            'feeds': [
                {
                    'feed_id': f.feed_id,
                    'title': f.title,
                    'enabled': f.enabled,
                    'last_checked': f.last_checked
                }
                for f in self._feeds.values()
            ]
        }
