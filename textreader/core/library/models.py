"""Library item data model."""

from dataclasses import dataclass, field, asdict
from typing import Optional, List, Dict, Any
from datetime import datetime
from pathlib import Path
import uuid


@dataclass
class LibraryItem:
    """Represents an item in the audio library."""
    
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    title: str = ""
    author: Optional[str] = None
    source: Optional[str] = None
    source_type: Optional[str] = None
    
    # Audio files
    audio_files: List[str] = field(default_factory=list)
    total_duration_seconds: float = 0.0
    
    # Metadata
    tags: List[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    
    # Playback tracking
    last_played: Optional[str] = None
    play_count: int = 0
    current_position: float = 0.0  # seconds
    current_file_index: int = 0
    
    # Sync fields (Phase 7)
    device_id: Optional[str] = None  # Originating device
    synced_from: List[str] = field(default_factory=list)  # Device IDs that have this
    sync_status: str = "local_only"  # local_only, synced, conflict
    checksum: Optional[str] = None  # Audio file integrity
    
    # Additional metadata
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary.
        
        Returns:
            Dictionary representation
        """
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'LibraryItem':
        """Create from dictionary.
        
        Args:
            data: Dictionary data
            
        Returns:
            LibraryItem instance
        """
        return cls(**data)
    
    def update_timestamp(self):
        """Update the updated_at timestamp."""
        self.updated_at = datetime.now().isoformat()
    
    def mark_played(self):
        """Mark item as played."""
        self.last_played = datetime.now().isoformat()
        self.play_count += 1
        self.update_timestamp()
    
    def update_position(self, position: float, file_index: int = 0):
        """Update playback position.
        
        Args:
            position: Position in seconds
            file_index: Index of current file
        """
        self.current_position = position
        self.current_file_index = file_index
        self.update_timestamp()
    
    def add_tag(self, tag: str):
        """Add a tag.
        
        Args:
            tag: Tag to add
        """
        if tag not in self.tags:
            self.tags.append(tag)
            self.update_timestamp()
    
    def remove_tag(self, tag: str):
        """Remove a tag.
        
        Args:
            tag: Tag to remove
        """
        if tag in self.tags:
            self.tags.remove(tag)
            self.update_timestamp()
