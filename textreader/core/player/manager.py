"""Playback manager for library items."""

from pathlib import Path
from typing import Optional, List, Callable
from dataclasses import dataclass

from .audio_player import AudioPlayer, PlayerState
from textreader.core.library import LibraryItem, LibraryStorage
from textreader.utils.logging import get_logger


@dataclass
class PlaybackSession:
    """Current playback session information."""
    
    item: LibraryItem
    current_file_index: int = 0
    position: float = 0.0
    total_files: int = 0


class PlaybackManager:
    """Manages playback of library items."""
    
    def __init__(self, library: LibraryStorage):
        """Initialize playback manager.
        
        Args:
            library: Library storage instance
        """
        self.logger = get_logger(__name__)
        self.library = library
        self.player = AudioPlayer()
        self.current_session: Optional[PlaybackSession] = None
    
    def play_item(self, 
                  item_id: str,
                  resume: bool = True,
                  update_callback: Optional[Callable[[PlaybackSession], None]] = None):
        """Play a library item.
        
        Args:
            item_id: Library item ID
            resume: Resume from saved position
            update_callback: Optional callback for playback updates
        """
        # Get item from library
        item = self.library.get(item_id)
        if not item:
            raise ValueError(f"Item not found: {item_id}")
        
        if not item.audio_files:
            raise ValueError("Item has no audio files")
        
        # Create session
        start_index = item.current_file_index if resume else 0
        start_pos = item.current_position if resume else 0.0
        
        self.current_session = PlaybackSession(
            item=item,
            current_file_index=start_index,
            position=start_pos,
            total_files=len(item.audio_files)
        )
        
        # Play files in sequence
        for i in range(start_index, len(item.audio_files)):
            file_path = Path(item.audio_files[i])
            
            if not file_path.exists():
                self.logger.warning(f"Audio file not found: {file_path}")
                continue
            
            self.logger.info(f"Playing file {i+1}/{len(item.audio_files)}: {file_path.name}")
            self.current_session.current_file_index = i
            
            # Load and play
            self.player.load(file_path)
            
            # Start from saved position for first file
            start_position = start_pos if i == start_index else 0.0
            self.player.play(start_position)
            
            # Wait for completion or manual stop
            def position_update(pos: float):
                self.current_session.position = pos
                if update_callback:
                    update_callback(self.current_session)
                
                # Periodically save position
                if int(pos) % 10 == 0:  # Every 10 seconds
                    self._save_position()
            
            self.player.wait_until_finished(update_callback=position_update)
            
            # Check if manually stopped
            if self.player.state == PlayerState.STOPPED:
                self._save_position()
                break
            
            # Reset position for next file
            start_pos = 0.0
        
        # Mark as played
        item.mark_played()
        self.library.update(item)
        
        self.logger.info(f"Finished playing: {item.title}")
        self.current_session = None
    
    def pause(self):
        """Pause current playback."""
        if self.current_session:
            self.player.pause()
            self._save_position()
            self.logger.info("Playback paused")
    
    def resume(self):
        """Resume paused playback."""
        if self.current_session:
            self.player.play()
            self.logger.info("Playback resumed")
    
    def stop(self):
        """Stop current playback."""
        if self.current_session:
            self.player.stop()
            self._save_position()
            self.logger.info("Playback stopped")
            self.current_session = None
    
    def set_volume(self, volume: float):
        """Set playback volume.
        
        Args:
            volume: Volume level (0.0 to 1.0)
        """
        self.player.set_volume(volume)
    
    def get_volume(self) -> float:
        """Get current volume.
        
        Returns:
            Volume level
        """
        return self.player.get_volume()
    
    def get_current_session(self) -> Optional[PlaybackSession]:
        """Get current playback session.
        
        Returns:
            PlaybackSession or None
        """
        return self.current_session
    
    def _save_position(self):
        """Save current playback position to library."""
        if not self.current_session:
            return
        
        item = self.current_session.item
        item.update_position(
            self.current_session.position,
            self.current_session.current_file_index
        )
        self.library.update(item)
    
    def cleanup(self):
        """Clean up resources."""
        self.player.cleanup()
