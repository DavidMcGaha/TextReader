"""Audio player using pygame mixer."""

import pygame
from pathlib import Path
from typing import Optional, Callable
from enum import Enum
import time

from textreader.utils.logging import get_logger


class PlayerState(Enum):
    """Player states."""
    STOPPED = "stopped"
    PLAYING = "playing"
    PAUSED = "paused"


class AudioPlayer:
    """Audio player with playback controls."""
    
    def __init__(self):
        """Initialize audio player."""
        self.logger = get_logger(__name__)
        self._init_pygame()
        
        self.state = PlayerState.STOPPED
        self.current_file: Optional[Path] = None
        self.start_time: float = 0
        self.pause_time: float = 0
        self.volume: float = 1.0
    
    def _init_pygame(self):
        """Initialize pygame mixer."""
        try:
            pygame.mixer.init()
            self.logger.debug("pygame mixer initialized")
        except Exception as e:
            self.logger.error(f"Failed to initialize pygame: {e}")
            raise
    
    def load(self, file_path: Path) -> bool:
        """Load an audio file.
        
        Args:
            file_path: Path to audio file
            
        Returns:
            True if loaded successfully
        """
        try:
            if not file_path.exists():
                raise FileNotFoundError(f"Audio file not found: {file_path}")
            
            pygame.mixer.music.load(str(file_path))
            self.current_file = file_path
            self.state = PlayerState.STOPPED
            self.logger.info(f"Loaded audio file: {file_path.name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to load audio: {e}")
            return False
    
    def play(self, start_pos: float = 0.0):
        """Start or resume playback.
        
        Args:
            start_pos: Starting position in seconds
        """
        if not self.current_file:
            raise RuntimeError("No audio file loaded")
        
        if self.state == PlayerState.PAUSED:
            # Resume from pause
            pygame.mixer.music.unpause()
            self.start_time = time.time() - self.pause_time
            self.state = PlayerState.PLAYING
            self.logger.debug("Resumed playback")
        else:
            # Start fresh
            pygame.mixer.music.play(start=start_pos)
            self.start_time = time.time() - start_pos
            self.state = PlayerState.PLAYING
            self.logger.info(f"Started playback at {start_pos:.1f}s")
    
    def pause(self):
        """Pause playback."""
        if self.state == PlayerState.PLAYING:
            pygame.mixer.music.pause()
            self.pause_time = time.time() - self.start_time
            self.state = PlayerState.PAUSED
            self.logger.debug("Paused playback")
    
    def stop(self):
        """Stop playback."""
        pygame.mixer.music.stop()
        self.state = PlayerState.STOPPED
        self.start_time = 0
        self.pause_time = 0
        self.logger.debug("Stopped playback")
    
    def set_volume(self, volume: float):
        """Set playback volume.
        
        Args:
            volume: Volume level (0.0 to 1.0)
        """
        volume = max(0.0, min(1.0, volume))
        pygame.mixer.music.set_volume(volume)
        self.volume = volume
        self.logger.debug(f"Set volume to {volume:.1f}")
    
    def get_volume(self) -> float:
        """Get current volume.
        
        Returns:
            Volume level (0.0 to 1.0)
        """
        return self.volume
    
    def get_position(self) -> float:
        """Get current playback position in seconds.
        
        Returns:
            Current position in seconds
        """
        if self.state == PlayerState.PLAYING:
            return time.time() - self.start_time
        elif self.state == PlayerState.PAUSED:
            return self.pause_time
        else:
            return 0.0
    
    def is_playing(self) -> bool:
        """Check if currently playing.
        
        Returns:
            True if playing
        """
        return self.state == PlayerState.PLAYING and pygame.mixer.music.get_busy()
    
    def is_finished(self) -> bool:
        """Check if playback has finished.
        
        Returns:
            True if finished
        """
        return self.state == PlayerState.PLAYING and not pygame.mixer.music.get_busy()
    
    def wait_until_finished(self, update_callback: Optional[Callable[[float], None]] = None):
        """Wait until playback finishes.
        
        Args:
            update_callback: Optional callback called with position every 0.5s
        """
        while self.is_playing():
            if update_callback:
                update_callback(self.get_position())
            time.sleep(0.5)
    
    def cleanup(self):
        """Clean up resources."""
        self.stop()
        pygame.mixer.quit()
        self.logger.debug("Player cleaned up")
