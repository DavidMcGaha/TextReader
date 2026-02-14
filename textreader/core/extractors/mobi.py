"""MOBI/AZW extractor using external tools (calibre ebook-convert)."""

import subprocess
import tempfile
from pathlib import Path
from typing import Optional

from .base import BaseExtractor, ExtractedContent
from .epub import EPUBExtractor
from textreader.utils.logging import get_logger


class MOBIExtractor(BaseExtractor):
    """Extractor for MOBI/AZW files using Calibre's ebook-convert."""
    
    def __init__(self):
        """Initialize the MOBI extractor."""
        self.logger = get_logger(__name__)
        self.epub_extractor = EPUBExtractor()
    
    def can_extract(self, source: str) -> bool:
        """Check if source is a MOBI/AZW file.
        
        Args:
            source: File path
            
        Returns:
            True if file exists and has .mobi or .azw* extension
        """
        try:
            path = Path(source)
            suffix = path.suffix.lower()
            return path.exists() and (suffix == '.mobi' or suffix.startswith('.azw'))
        except Exception:
            return False
    
    def _check_calibre_installed(self) -> bool:
        """Check if Calibre's ebook-convert is available.
        
        Returns:
            True if ebook-convert is available
        """
        try:
            subprocess.run(['ebook-convert', '--version'], 
                          capture_output=True, 
                          check=True,
                          timeout=5)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
            return False
    
    def extract(self, source: str, **kwargs) -> ExtractedContent:
        """Extract text from a MOBI/AZW file.
        
        Args:
            source: Path to MOBI/AZW file
            **kwargs: Additional options
            
        Returns:
            ExtractedContent object
        """
        path = Path(source)
        self.logger.info(f"Extracting content from MOBI/AZW: {path}")
        
        # Check if Calibre is installed
        if not self._check_calibre_installed():
            raise RuntimeError(
                "Calibre's 'ebook-convert' tool is required to extract MOBI/AZW files. "
                "Please install Calibre: https://calibre-ebook.com/download"
            )
        
        # Create temporary EPUB file
        with tempfile.NamedTemporaryFile(suffix='.epub', delete=False) as tmp_file:
            temp_epub_path = Path(tmp_file.name)
        
        try:
            # Convert MOBI to EPUB using Calibre
            self.logger.debug(f"Converting {path} to EPUB")
            subprocess.run([
                'ebook-convert',
                str(path),
                str(temp_epub_path),
                '--no-inline-toc'
            ], check=True, capture_output=True, timeout=300)
            
            # Extract from the temporary EPUB
            content = self.epub_extractor.extract(str(temp_epub_path))
            
            # Update source information
            content.source = str(path)
            content.source_type = 'mobi'
            content.metadata['filename'] = path.name
            content.metadata['filepath'] = str(path.absolute())
            content.metadata['converted_from'] = path.suffix.lower()
            
            return content
            
        finally:
            # Clean up temporary file
            if temp_epub_path.exists():
                temp_epub_path.unlink()
