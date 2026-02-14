"""pyttsx3-based local TTS engine."""

import pyttsx3
from pathlib import Path
from typing import List, Optional, Dict, Any

from .base import BaseTTSEngine, AudioSegment
from textreader.utils.logging import get_logger


class Pyttsx3Engine(BaseTTSEngine):
    """Local TTS engine using pyttsx3."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize pyttsx3 engine.
        
        Args:
            config: Configuration dictionary
        """
        super().__init__(config)
        self.logger = get_logger(__name__)
        self._engine = None
        self._init_engine()
    
    def _init_engine(self):
        """Initialize the pyttsx3 engine."""
        try:
            self._engine = pyttsx3.init()
            self._engine.setProperty('rate', self.rate)
            self._engine.setProperty('volume', self.volume)
            
            # Set voice if specified
            if self.voice and self.voice != 'default':
                voices = self._engine.getProperty('voices')
                for voice in voices:
                    if self.voice in voice.id or self.voice in voice.name:
                        self._engine.setProperty('voice', voice.id)
                        break
        except Exception as e:
            self.logger.error(f"Failed to initialize pyttsx3: {e}")
            self._engine = None
    
    def get_name(self) -> str:
        """Get engine name."""
        return "pyttsx3"
    
    def is_available(self) -> bool:
        """Check if pyttsx3 is available."""
        return self._engine is not None
    
    def get_voices(self) -> List[str]:
        """Get available voices."""
        if not self._engine:
            return []
        
        try:
            voices = self._engine.getProperty('voices')
            return [f"{v.name} ({v.id})" for v in voices]
        except Exception as e:
            self.logger.error(f"Failed to get voices: {e}")
            return []
    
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
            rate: Optional rate override
            volume: Optional volume override
            
        Returns:
            AudioSegment object
        """
        if not self._engine:
            raise RuntimeError("pyttsx3 engine not available")
        
        self.logger.debug(f"Synthesizing {len(text)} characters to {output_path}")
        
        # Apply temporary overrides
        if rate:
            self._engine.setProperty('rate', rate)
        if volume:
            self._engine.setProperty('volume', volume)
        if voice:
            voices = self._engine.getProperty('voices')
            for v in voices:
                if voice in v.id or voice in v.name:
                    self._engine.setProperty('voice', v.id)
                    break
        
        # Ensure output directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Save to file
        self._engine.save_to_file(text, str(output_path))
        self._engine.runAndWait()
        
        # Reset to defaults
        if rate:
            self._engine.setProperty('rate', self.rate)
        if volume:
            self._engine.setProperty('volume', self.volume)
        
        # Estimate duration
        duration = self.estimate_duration(text, rate or self.rate)
        
        return AudioSegment(
            file_path=output_path,
            text=text,
            duration_seconds=duration,
            format='wav',  # pyttsx3 outputs WAV
            metadata={
                'engine': 'pyttsx3',
                'rate': rate or self.rate,
                'volume': volume or self.volume
            }
        )
