"""TTS Manager that coordinates all TTS engines."""

from pathlib import Path
from typing import List, Optional, Dict, Any
import hashlib

from .base import BaseTTSEngine, AudioSegment
from .pyttsx3_engine import Pyttsx3Engine
from .gtts_engine import GTTSEngine
from textreader.utils.logging import get_logger


class TTSManager:
    """Manages text-to-speech conversion with multiple engines."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize TTS manager.
        
        Args:
            config: Configuration dictionary
        """
        self.logger = get_logger(__name__)
        self.config = config
        
        # Initialize engines
        self.engines: Dict[str, BaseTTSEngine] = {}
        self._init_engines()
        
        # Get preferred engine
        self.engine_name = config.get('engine', 'local')
        self.local_engine_name = config.get('local_engine', 'pyttsx3')
    
    def _init_engines(self):
        """Initialize all available TTS engines."""
        # Local engines
        try:
            pyttsx3_engine = Pyttsx3Engine(self.config)
            if pyttsx3_engine.is_available():
                self.engines['pyttsx3'] = pyttsx3_engine
                self.logger.debug("pyttsx3 engine initialized")
        except Exception as e:
            self.logger.warning(f"Failed to initialize pyttsx3: {e}")
        
        try:
            gtts_engine = GTTSEngine(self.config)
            if gtts_engine.is_available():
                self.engines['gtts'] = gtts_engine
                self.logger.debug("gTTS engine initialized")
        except Exception as e:
            self.logger.warning(f"Failed to initialize gTTS: {e}")
    
    def get_engine(self, engine_name: Optional[str] = None) -> BaseTTSEngine:
        """Get a TTS engine by name.
        
        Args:
            engine_name: Engine name (pyttsx3, gtts, etc.)
            
        Returns:
            TTS engine instance
            
        Raises:
            ValueError: If engine not found or not available
        """
        if not engine_name:
            # Use configured engine
            if self.engine_name == 'local':
                engine_name = self.local_engine_name
            else:
                engine_name = self.engine_name
        
        if engine_name not in self.engines:
            available = ', '.join(self.engines.keys())
            raise ValueError(
                f"TTS engine '{engine_name}' not available. "
                f"Available engines: {available}"
            )
        
        return self.engines[engine_name]
    
    def list_engines(self) -> List[str]:
        """List available TTS engines.
        
        Returns:
            List of engine names
        """
        return list(self.engines.keys())
    
    def synthesize(self,
                   text: str,
                   output_path: Path,
                   engine_name: Optional[str] = None,
                   **kwargs) -> AudioSegment:
        """Synthesize text to audio.
        
        Args:
            text: Text to synthesize
            output_path: Path to save audio file
            engine_name: Optional engine name override
            **kwargs: Additional engine-specific options
            
        Returns:
            AudioSegment object
        """
        engine = self.get_engine(engine_name)
        self.logger.info(f"Using TTS engine: {engine.get_name()}")
        
        return engine.synthesize(text, output_path, **kwargs)
    
    def synthesize_long_text(self,
                            text: str,
                            output_dir: Path,
                            title: str = "audio",
                            max_chunk_size: int = 5000,
                            engine_name: Optional[str] = None,
                            **kwargs) -> List[AudioSegment]:
        """Synthesize long text by splitting into chunks.
        
        Args:
            text: Text to synthesize
            output_dir: Directory to save audio files
            title: Base name for audio files
            max_chunk_size: Maximum characters per chunk
            engine_name: Optional engine name override
            **kwargs: Additional engine-specific options
            
        Returns:
            List of AudioSegment objects
        """
        engine = self.get_engine(engine_name)
        
        # Split text into chunks
        chunks = engine.split_text(text, max_chunk_size)
        self.logger.info(f"Split text into {len(chunks)} chunks")
        
        # Ensure output directory exists
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Synthesize each chunk
        segments = []
        for i, chunk in enumerate(chunks, 1):
            # Generate filename
            chunk_hash = hashlib.md5(chunk.encode()).hexdigest()[:8]
            filename = f"{title}_part{i:03d}_{chunk_hash}.mp3"
            output_path = output_dir / filename
            
            self.logger.debug(f"Synthesizing chunk {i}/{len(chunks)}")
            segment = engine.synthesize(chunk, output_path, **kwargs)
            segments.append(segment)
        
        return segments
    
    def get_voices(self, engine_name: Optional[str] = None) -> List[str]:
        """Get available voices for an engine.
        
        Args:
            engine_name: Optional engine name
            
        Returns:
            List of voice identifiers
        """
        engine = self.get_engine(engine_name)
        return engine.get_voices()
