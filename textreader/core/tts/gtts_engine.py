"""Google Text-to-Speech (gTTS) engine."""

from pathlib import Path
from typing import List, Optional, Dict, Any
from gtts import gTTS

from .base import BaseTTSEngine, AudioSegment
from textreader.utils.logging import get_logger


class GTTSEngine(BaseTTSEngine):
    """Google Text-to-Speech engine using gTTS."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize gTTS engine.
        
        Args:
            config: Configuration dictionary
        """
        super().__init__(config)
        self.logger = get_logger(__name__)
        self.language = config.get('language', 'en')
        self.slow = config.get('slow', False)
    
    def get_name(self) -> str:
        """Get engine name."""
        return "gtts"
    
    def is_available(self) -> bool:
        """Check if gTTS is available."""
        try:
            # Quick test
            gTTS(text="test", lang=self.language)
            return True
        except Exception as e:
            self.logger.error(f"gTTS not available: {e}")
            return False
    
    def get_voices(self) -> List[str]:
        """Get available voices (languages)."""
        # gTTS supports many languages
        return [
            'en (English)',
            'es (Spanish)',
            'fr (French)',
            'de (German)',
            'it (Italian)',
            'pt (Portuguese)',
            'ru (Russian)',
            'ja (Japanese)',
            'ko (Korean)',
            'zh (Chinese)',
            # Add more as needed
        ]
    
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
            voice: Optional language code (e.g., 'en', 'es')
            rate: Optional rate (ignored for gTTS, use slow flag)
            volume: Optional volume (ignored for gTTS)
            
        Returns:
            AudioSegment object
        """
        self.logger.debug(f"Synthesizing {len(text)} characters to {output_path}")
        
        # Use voice as language if provided
        lang = voice if voice else self.language
        
        # Ensure output directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Create TTS object and save
        tts = gTTS(text=text, lang=lang, slow=self.slow)
        tts.save(str(output_path))
        
        # Estimate duration (gTTS is roughly 150 wpm)
        duration = self.estimate_duration(text, 150)
        
        return AudioSegment(
            file_path=output_path,
            text=text,
            duration_seconds=duration,
            format='mp3',  # gTTS outputs MP3
            metadata={
                'engine': 'gtts',
                'language': lang,
                'slow': self.slow
            }
        )
