"""Sync service for coordinating library synchronization."""

import hashlib
import requests
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from datetime import datetime

from textreader.core.library import LibraryItem, LibraryStorage
from textreader.core.sync.device_registry import DeviceRegistry, Device
from textreader.utils.logging import get_logger


logger = get_logger(__name__)


class SyncDiff:
    """Represents the difference between two libraries."""
    
    def __init__(self):
        self.items_to_pull: List[str] = []  # Item IDs to download
        self.items_to_push: List[str] = []  # Item IDs to upload
        self.items_to_update: List[str] = []  # Item IDs with metadata changes
        self.conflicts: List[str] = []  # Item IDs with conflicts
    
    def has_changes(self) -> bool:
        """Check if there are any changes to sync."""
        return bool(self.items_to_pull or self.items_to_push or 
                   self.items_to_update or self.conflicts)


class SyncService:
    """Service for synchronizing libraries between devices."""
    
    def __init__(self, library: LibraryStorage, registry: DeviceRegistry):
        self.library = library
        self.registry = registry
        self.logger = get_logger(__name__)
    
    def compute_checksum(self, file_path: str) -> Optional[str]:
        """Compute MD5 checksum of a file.
        
        Args:
            file_path: Path to file
            
        Returns:
            MD5 checksum hex string or None if error
        """
        try:
            path = Path(file_path)
            if not path.exists():
                return None
            
            md5 = hashlib.md5()
            with open(path, 'rb') as f:
                for chunk in iter(lambda: f.read(8192), b''):
                    md5.update(chunk)
            return md5.hexdigest()
        except Exception as e:
            self.logger.error(f"Error computing checksum for {file_path}: {e}")
            return None
    
    def update_item_checksums(self, item: LibraryItem) -> LibraryItem:
        """Update checksums for an item's audio files.
        
        Args:
            item: Library item
            
        Returns:
            Updated item
        """
        if item.audio_files:
            # For simplicity, use checksum of first file as item checksum
            # In production, might want combined checksum of all files
            first_file = item.audio_files[0]
            item.checksum = self.compute_checksum(first_file)
        return item
    
    def compare_libraries(self, local_items: List[LibraryItem], 
                         remote_items: List[LibraryItem]) -> SyncDiff:
        """Compare local and remote libraries to determine sync actions.
        
        Args:
            local_items: Local library items
            remote_items: Remote library items
            
        Returns:
            SyncDiff object with sync actions
        """
        diff = SyncDiff()
        
        local_map = {item.id: item for item in local_items}
        remote_map = {item.id: item for item in remote_items}
        
        # Find items only on remote (need to pull)
        for item_id, remote_item in remote_map.items():
            if item_id not in local_map:
                diff.items_to_pull.append(item_id)
        
        # Find items only on local (need to push)
        for item_id, local_item in local_map.items():
            if item_id not in remote_map:
                diff.items_to_push.append(item_id)
        
        # Find items on both (check for updates/conflicts)
        for item_id in set(local_map.keys()) & set(remote_map.keys()):
            local_item = local_map[item_id]
            remote_item = remote_map[item_id]
            
            # Parse timestamps
            local_updated = datetime.fromisoformat(local_item.updated_at)
            remote_updated = datetime.fromisoformat(remote_item.updated_at)
            
            # Check for conflicts or updates
            if abs((local_updated - remote_updated).total_seconds()) < 1:
                # Same timestamp, already synced
                continue
            elif local_updated > remote_updated:
                # Local is newer, push update
                diff.items_to_push.append(item_id)
            elif remote_updated > local_updated:
                # Remote is newer, pull update
                diff.items_to_pull.append(item_id)
        
        return diff
    
    def resolve_conflict(self, local_item: LibraryItem, remote_item: LibraryItem,
                        strategy: str = "most_recent") -> LibraryItem:
        """Resolve conflict between local and remote versions of an item.
        
        Args:
            local_item: Local version
            remote_item: Remote version
            strategy: Conflict resolution strategy
            
        Returns:
            Resolved item
        """
        if strategy == "most_recent":
            local_updated = datetime.fromisoformat(local_item.updated_at)
            remote_updated = datetime.fromisoformat(remote_item.updated_at)
            return remote_item if remote_updated > local_updated else local_item
        elif strategy == "local":
            return local_item
        elif strategy == "remote":
            return remote_item
        else:
            # Default to most recent
            return self.resolve_conflict(local_item, remote_item, "most_recent")
    
    def fetch_remote_library(self, device: Device) -> Optional[List[Dict]]:
        """Fetch library metadata from remote device.
        
        Args:
            device: Remote device
            
        Returns:
            List of item dictionaries or None if error
        """
        try:
            url = f"{device.url}/api/sync/library"
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            self.logger.error(f"Error fetching library from {device.name}: {e}")
            return None
    
    def sync_with_device(self, device: Device, 
                        dry_run: bool = False) -> Tuple[bool, SyncDiff]:
        """Sync library with a specific device.
        
        Args:
            device: Device to sync with
            dry_run: If True, only compute diff without syncing
            
        Returns:
            Tuple of (success, diff)
        """
        self.logger.info(f"Syncing with device: {device.name} ({device.url})")
        
        # Fetch remote library
        remote_data = self.fetch_remote_library(device)
        if remote_data is None:
            return False, SyncDiff()
        
        # Convert to LibraryItem objects
        remote_items = [LibraryItem.from_dict(item) for item in remote_data]
        local_items = self.library.list_all()
        
        # Compare libraries
        diff = self.compare_libraries(local_items, remote_items)
        
        if dry_run:
            return True, diff
        
        # Perform sync operations
        # TODO: Implement actual push/pull operations in Task 2 & 3
        self.logger.info(f"Sync diff: {len(diff.items_to_pull)} to pull, "
                        f"{len(diff.items_to_push)} to push, "
                        f"{len(diff.conflicts)} conflicts")
        
        # Update last sync time
        self.registry.update_last_sync(device.id)
        
        return True, diff
    
    def sync_all_devices(self, dry_run: bool = False) -> Dict[str, Tuple[bool, SyncDiff]]:
        """Sync with all registered devices.
        
        Args:
            dry_run: If True, only compute diffs without syncing
            
        Returns:
            Dictionary of device_id -> (success, diff)
        """
        results = {}
        devices = self.registry.get_all_devices()
        
        for device in devices:
            success, diff = self.sync_with_device(device, dry_run)
            results[device.id] = (success, diff)
        
        return results
    
    def handshake_with_device(self, url: str) -> Optional[Dict]:
        """Perform handshake with a device to get its info.
        
        Args:
            url: Device URL
            
        Returns:
            Device info dict or None if error
        """
        try:
            response = requests.post(
                f"{url}/api/sync/handshake",
                json={
                    'device_id': self.registry.get_device_id(),
                    'device_name': self.registry.get_device_name()
                },
                timeout=10
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            self.logger.error(f"Error performing handshake with {url}: {e}")
            return None
