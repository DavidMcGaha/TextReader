"""Library storage using JSON."""

import json
import os
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime

from .models import LibraryItem
from textreader.utils.logging import get_logger


class LibraryStorage:
    """JSON-based storage for library items."""
    
    def __init__(self, metadata_path: Path, max_size_mb: int = 500, auto_cleanup: bool = True):
        """Initialize library storage.
        
        Args:
            metadata_path: Path to JSON metadata file
            max_size_mb: Maximum total library size in MB (default: 500)
            auto_cleanup: Automatically cleanup old files when limit exceeded (default: True)
        """
        self.logger = get_logger(__name__)
        self.metadata_path = metadata_path
        self.max_size_bytes = max_size_mb * 1024 * 1024
        self.auto_cleanup = auto_cleanup
        self._ensure_storage()
    
    def _ensure_storage(self):
        """Ensure storage file and directory exist."""
        self.metadata_path.parent.mkdir(parents=True, exist_ok=True)
        
        if not self.metadata_path.exists():
            self._save_all([])
    
    def _load_all(self) -> List[LibraryItem]:
        """Load all items from storage.
        
        Returns:
            List of LibraryItem objects
        """
        try:
            with open(self.metadata_path, 'r') as f:
                data = json.load(f)
            
            return [LibraryItem.from_dict(item) for item in data]
        except Exception as e:
            self.logger.error(f"Failed to load library: {e}")
            return []
    
    def _save_all(self, items: List[LibraryItem]):
        """Save all items to storage.
        
        Args:
            items: List of LibraryItem objects
        """
        try:
            data = [item.to_dict() for item in items]
            
            with open(self.metadata_path, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            self.logger.error(f"Failed to save library: {e}")
            raise
    
    def add(self, item: LibraryItem) -> LibraryItem:
        """Add item to library.
        
        Args:
            item: LibraryItem to add
            
        Returns:
            Added item
        """
        items = self._load_all()
        items.append(item)
        self._save_all(items)
        
        self.logger.info(f"Added item to library: {item.title} ({item.id})")
        
        # Check and cleanup if needed
        if self.auto_cleanup:
            self._check_and_cleanup()
        
        return item
    
    def get(self, item_id: str) -> Optional[LibraryItem]:
        """Get item by ID.
        
        Args:
            item_id: Item ID
            
        Returns:
            LibraryItem or None if not found
        """
        items = self._load_all()
        
        for item in items:
            if item.id == item_id:
                return item
        
        return None
    
    def update(self, item: LibraryItem):
        """Update item in library.
        
        Args:
            item: LibraryItem to update
        """
        items = self._load_all()
        
        for i, existing_item in enumerate(items):
            if existing_item.id == item.id:
                items[i] = item
                items[i].update_timestamp()
                self._save_all(items)
                self.logger.debug(f"Updated item: {item.id}")
                return
        
        raise ValueError(f"Item not found: {item.id}")
    
    def delete(self, item_id: str):
        """Delete item from library.
        
        Args:
            item_id: Item ID
        """
        items = self._load_all()
        items = [item for item in items if item.id != item_id]
        self._save_all(items)
        
        self.logger.info(f"Deleted item: {item_id}")
    
    def list_all(self) -> List[LibraryItem]:
        """List all items.
        
        Returns:
            List of all LibraryItem objects
        """
        return self._load_all()
    
    def search(self, 
               query: Optional[str] = None,
               tags: Optional[List[str]] = None,
               source_type: Optional[str] = None) -> List[LibraryItem]:
        """Search items.
        
        Args:
            query: Search query (searches title, author, source)
            tags: Filter by tags
            source_type: Filter by source type
            
        Returns:
            List of matching LibraryItem objects
        """
        items = self._load_all()
        results = []
        
        for item in items:
            # Query filter
            if query:
                query_lower = query.lower()
                if not any([
                    query_lower in (item.title or "").lower(),
                    query_lower in (item.author or "").lower(),
                    query_lower in (item.source or "").lower(),
                ]):
                    continue
            
            # Tags filter
            if tags:
                if not any(tag in item.tags for tag in tags):
                    continue
            
            # Source type filter
            if source_type:
                if item.source_type != source_type:
                    continue
            
            results.append(item)
        
        return results
    
    def get_stats(self) -> Dict[str, Any]:
        """Get library statistics.
        
        Returns:
            Dictionary of statistics
        """
        items = self._load_all()
        
        total_duration = sum(item.total_duration_seconds for item in items)
        
        return {
            'total_items': len(items),
            'total_duration_seconds': total_duration,
            'total_duration_hours': total_duration / 3600,
            'by_source_type': self._count_by_field(items, 'source_type'),
            'total_plays': sum(item.play_count for item in items),
        }
    
    def _count_by_field(self, items: List[LibraryItem], field: str) -> Dict[str, int]:
        """Count items by field value.
        
        Args:
            items: List of items
            field: Field name
            
        Returns:
            Dictionary of counts
        """
        counts = {}
        for item in items:
            value = getattr(item, field, None)
            if value:
                counts[value] = counts.get(value, 0) + 1
        return counts
    
    def get_total_size(self) -> int:
        """Calculate total size of all audio files in bytes.
        
        Returns:
            Total size in bytes
        """
        items = self._load_all()
        total_size = 0
        
        for item in items:
            for audio_file in item.audio_files:
                audio_path = Path(audio_file)
                if audio_path.exists():
                    total_size += audio_path.stat().st_size
        
        return total_size
    
    def _check_and_cleanup(self):
        """Check library size and cleanup old files if needed."""
        total_size = self.get_total_size()
        
        if total_size <= self.max_size_bytes:
            return
        
        # Size exceeded, cleanup needed
        size_mb = total_size / (1024 * 1024)
        max_mb = self.max_size_bytes / (1024 * 1024)
        self.logger.warning(
            f"Library size ({size_mb:.1f} MB) exceeds limit ({max_mb:.1f} MB). "
            f"Starting cleanup..."
        )
        
        self._cleanup_old_files(total_size - self.max_size_bytes)
    
    def _cleanup_old_files(self, bytes_to_free: int):
        """Delete oldest files until enough space is freed.
        
        Args:
            bytes_to_free: Number of bytes to free up
        """
        items = self._load_all()
        
        # Sort by created_at (oldest first)
        items_sorted = sorted(items, key=lambda x: x.created_at)
        
        freed_bytes = 0
        deleted_items = []
        
        for item in items_sorted:
            if freed_bytes >= bytes_to_free:
                break
            
            # Calculate item size
            item_size = 0
            for audio_file in item.audio_files:
                audio_path = Path(audio_file)
                if audio_path.exists():
                    item_size += audio_path.stat().st_size
            
            # Delete audio files
            for audio_file in item.audio_files:
                audio_path = Path(audio_file)
                if audio_path.exists():
                    try:
                        audio_path.unlink()
                        self.logger.debug(f"Deleted audio file: {audio_path}")
                    except Exception as e:
                        self.logger.error(f"Failed to delete {audio_path}: {e}")
            
            # Mark for metadata deletion
            deleted_items.append(item.id)
            freed_bytes += item_size
            
            self.logger.info(
                f"Cleaned up: {item.title} ({item_size / (1024 * 1024):.1f} MB)"
            )
        
        # Remove deleted items from metadata
        items = [item for item in items if item.id not in deleted_items]
        self._save_all(items)
        
        freed_mb = freed_bytes / (1024 * 1024)
        self.logger.info(
            f"Cleanup complete. Deleted {len(deleted_items)} items, "
            f"freed {freed_mb:.1f} MB"
        )
    
    def cleanup(self, force: bool = False) -> Dict[str, Any]:
        """Manually trigger cleanup.
        
        Args:
            force: If True, cleanup even if under limit
            
        Returns:
            Dictionary with cleanup results
        """
        total_size = self.get_total_size()
        size_mb = total_size / (1024 * 1024)
        max_mb = self.max_size_bytes / (1024 * 1024)
        
        if total_size <= self.max_size_bytes and not force:
            return {
                'cleaned': False,
                'reason': 'under_limit',
                'current_size_mb': size_mb,
                'max_size_mb': max_mb
            }
        
        items_before = len(self._load_all())
        self._cleanup_old_files(total_size - self.max_size_bytes)
        items_after = len(self._load_all())
        
        new_size = self.get_total_size()
        new_size_mb = new_size / (1024 * 1024)
        
        return {
            'cleaned': True,
            'items_deleted': items_before - items_after,
            'size_freed_mb': size_mb - new_size_mb,
            'old_size_mb': size_mb,
            'new_size_mb': new_size_mb,
            'max_size_mb': max_mb
        }
