"""Audio format conversion utilities."""

from pathlib import Path
from typing import Optional
from pydub import AudioSegment as PydubSegment

from textreader.utils.logging import get_logger


class AudioConverter:
    """Convert and manipulate audio files."""
    
    def __init__(self):
        """Initialize audio converter."""
        self.logger = get_logger(__name__)
    
    def convert_to_mp3(self,
                       input_path: Path,
                       output_path: Optional[Path] = None,
                       bitrate: str = '128k') -> Path:
        """Convert audio file to MP3.
        
        Args:
            input_path: Path to input audio file
            output_path: Optional output path (defaults to same name with .mp3)
            bitrate: MP3 bitrate (e.g., '128k', '192k', '320k')
            
        Returns:
            Path to output MP3 file
        """
        if output_path is None:
            output_path = input_path.with_suffix('.mp3')
        
        self.logger.debug(f"Converting {input_path} to MP3")
        
        # Load audio file
        audio = PydubSegment.from_file(str(input_path))
        
        # Export as MP3
        audio.export(
            str(output_path),
            format='mp3',
            bitrate=bitrate
        )
        
        self.logger.debug(f"Converted to {output_path}")
        return output_path
    
    def get_duration(self, audio_path: Path) -> float:
        """Get audio file duration in seconds.
        
        Args:
            audio_path: Path to audio file
            
        Returns:
            Duration in seconds
        """
        audio = PydubSegment.from_file(str(audio_path))
        return len(audio) / 1000.0  # pydub returns milliseconds
    
    def combine_audio_files(self,
                           input_paths: list[Path],
                           output_path: Path,
                           format: str = 'mp3') -> Path:
        """Combine multiple audio files into one.
        
        Args:
            input_paths: List of audio file paths
            output_path: Path to output file
            format: Output format
            
        Returns:
            Path to combined audio file
        """
        self.logger.debug(f"Combining {len(input_paths)} audio files")
        
        # Load first file
        combined = PydubSegment.from_file(str(input_paths[0]))
        
        # Append remaining files
        for path in input_paths[1:]:
            audio = PydubSegment.from_file(str(path))
            combined += audio
        
        # Export
        combined.export(str(output_path), format=format)
        
        self.logger.debug(f"Combined audio saved to {output_path}")
        return output_path
