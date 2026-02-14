"""Audio conversion and generation utilities."""

from pathlib import Path
from typing import List, Optional, Dict, Any
import hashlib

from textreader.core.extractors import ExtractedContent
from textreader.core.tts import TTSManager, AudioSegment
from textreader.utils.audio import AudioConverter
from textreader.utils.logging import get_logger


class AudioGenerator:
    """Generate audio files from extracted content."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize audio generator.
        
        Args:
            config: Configuration dictionary
        """
        self.logger = get_logger(__name__)
        self.config = config
        self.tts_manager = TTSManager(config.get('tts', {}))
        self.audio_converter = AudioConverter()
        
        # Get audio settings
        self.audio_format = config.get('audio', {}).get('format', 'mp3')
        self.bitrate = config.get('audio', {}).get('bitrate', '128k')
        self.max_file_size_mb = config.get('audio', {}).get('max_file_size_mb', 50)
        
        # Estimate max chars per file (rough calculation)
        # Assuming ~150 words per minute, ~5 chars per word, ~1MB per minute of MP3
        self.max_chars_per_file = self._estimate_max_chars()
    
    def _estimate_max_chars(self) -> int:
        """Estimate maximum characters per file based on size limit."""
        # Very rough estimate: 1MB per minute at 128k, 150 wpm, 5 chars/word
        minutes = self.max_file_size_mb
        words = minutes * 150
        chars = words * 5
        return int(chars)
    
    def generate_audio(self,
                      content: ExtractedContent,
                      output_dir: Path,
                      engine_name: Optional[str] = None,
                      combine_parts: bool = False) -> List[AudioSegment]:
        """Generate audio file(s) from extracted content.
        
        Args:
            content: Extracted content to convert
            output_dir: Directory to save audio files
            engine_name: Optional TTS engine override
            combine_parts: Whether to combine multiple parts into one file
            
        Returns:
            List of AudioSegment objects
        """
        self.logger.info(f"Generating audio for: {content.title}")
        
        # Create safe filename from title
        safe_title = self._sanitize_filename(content.title or "untitled")
        
        # Synthesize text (may create multiple files if long)
        segments = self.tts_manager.synthesize_long_text(
            text=content.text,
            output_dir=output_dir,
            title=safe_title,
            max_chunk_size=self.max_chars_per_file,
            engine_name=engine_name
        )
        
        # Convert to MP3 if needed
        if self.audio_format == 'mp3':
            segments = self._convert_segments_to_mp3(segments)
        
        # Optionally combine parts
        if combine_parts and len(segments) > 1:
            combined_path = output_dir / f"{safe_title}_combined.mp3"
            self.logger.info(f"Combining {len(segments)} parts into one file")
            
            segment_paths = [s.file_path for s in segments]
            combined_file = self.audio_converter.combine_audio_files(
                segment_paths,
                combined_path,
                format=self.audio_format
            )
            
            # Get actual duration
            duration = self.audio_converter.get_duration(combined_file)
            
            # Create combined segment
            combined_segment = AudioSegment(
                file_path=combined_file,
                text=content.text,
                duration_seconds=duration,
                format=self.audio_format,
                metadata={
                    'title': content.title,
                    'parts': len(segments),
                    'combined': True
                }
            )
            
            # Clean up individual parts
            for segment in segments:
                if segment.file_path.exists():
                    segment.file_path.unlink()
            
            return [combined_segment]
        
        return segments
    
    def _convert_segments_to_mp3(self, segments: List[AudioSegment]) -> List[AudioSegment]:
        """Convert audio segments to MP3 format.
        
        Args:
            segments: List of audio segments
            
        Returns:
            List of converted segments
        """
        converted = []
        
        for segment in segments:
            if segment.format != 'mp3':
                self.logger.debug(f"Converting {segment.file_path} to MP3")
                mp3_path = self.audio_converter.convert_to_mp3(
                    segment.file_path,
                    bitrate=self.bitrate
                )
                
                # Remove original if different
                if mp3_path != segment.file_path:
                    segment.file_path.unlink()
                
                # Update segment
                segment.file_path = mp3_path
                segment.format = 'mp3'
            
            converted.append(segment)
        
        return converted
    
    def _sanitize_filename(self, filename: str) -> str:
        """Sanitize filename for filesystem.
        
        Args:
            filename: Original filename
            
        Returns:
            Safe filename
        """
        # Remove or replace invalid characters
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            filename = filename.replace(char, '_')
        
        # Limit length
        if len(filename) > 100:
            filename = filename[:100]
        
        return filename.strip()
