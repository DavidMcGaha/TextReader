"""Base TTS engine interface."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, List, Any, Dict
from pathlib import Path


@dataclass
class AudioSegment:
    """Represents a segment of audio with metadata."""
    
    file_path: Path
    text: str
    duration_seconds: Optional[float] = None
    format: str = 'mp3'
    metadata: Optional[Dict[str, Any]] = None
    
    def __post_init__(self):
        """Initialize defaults."""
        if self.metadata is None:
            self.metadata = {}


class BaseTTSEngine(ABC):
    """Base class for all TTS engines."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize the TTS engine.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.rate = config.get('rate', 150)
        self.volume = config.get('volume', 1.0)
        self.voice = config.get('voice', 'default')
    
    @abstractmethod
    def get_name(self) -> str:
        """Get the engine name.
        
        Returns:
            Engine name
        """
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if the engine is available on this system.
        
        Returns:
            True if the engine can be used
        """
        pass
    
    @abstractmethod
    def get_voices(self) -> List[str]:
        """Get list of available voices.
        
        Returns:
            List of voice identifiers
        """
        pass
    
    @abstractmethod
    def synthesize(self, 
                   text: str, 
                   output_path: Path,
                   voice: Optional[str] = None,
                   rate: Optional[int] = None,
                   volume: Optional[float] = None) -> AudioSegment:
        """Synthesize text to audio file.
        
        Args:
            text: Text to synthesize
            output_path: Path to save audio file
            voice: Optional voice override
            rate: Optional rate override (words per minute)
            volume: Optional volume override (0.0 to 1.0)
            
        Returns:
            AudioSegment object
            
        Raises:
            Exception: If synthesis fails
        """
        pass
    
    def split_text(self, text: str, max_chars: int = 5000) -> List[str]:
        """Split text into chunks for processing.
        
        Args:
            text: Text to split
            max_chars: Maximum characters per chunk
            
        Returns:
            List of text chunks
        """
        # Split by paragraphs first
        paragraphs = text.split('\n\n')
        
        chunks = []
        current_chunk = []
        current_length = 0
        
        for para in paragraphs:
            para_length = len(para)
            
            if current_length + para_length > max_chars and current_chunk:
                # Start new chunk
                chunks.append('\n\n'.join(current_chunk))
                current_chunk = [para]
                current_length = para_length
            else:
                current_chunk.append(para)
                current_length += para_length
        
        # Add remaining
        if current_chunk:
            chunks.append('\n\n'.join(current_chunk))
        
        return chunks
    
    def estimate_duration(self, text: str, rate: Optional[int] = None) -> float:
        """Estimate audio duration in seconds.
        
        Args:
            text: Text to estimate
            rate: Words per minute (defaults to configured rate)
            
        Returns:
            Estimated duration in seconds
        """
        rate = rate or self.rate
        word_count = len(text.split())
        minutes = word_count / rate
        return minutes * 60
