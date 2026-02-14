"""EPUB extractor using ebooklib."""

from pathlib import Path
from typing import Optional
import ebooklib
from ebooklib import epub
from bs4 import BeautifulSoup

from .base import BaseExtractor, ExtractedContent
from textreader.utils.logging import get_logger


class EPUBExtractor(BaseExtractor):
    """Extractor for EPUB ebook files."""
    
    def __init__(self):
        """Initialize the EPUB extractor."""
        self.logger = get_logger(__name__)
    
    def can_extract(self, source: str) -> bool:
        """Check if source is an EPUB file.
        
        Args:
            source: File path
            
        Returns:
            True if file exists and has .epub extension
        """
        try:
            path = Path(source)
            return path.exists() and path.suffix.lower() == '.epub'
        except Exception:
            return False
    
    def extract(self, source: str, **kwargs) -> ExtractedContent:
        """Extract text from an EPUB file.
        
        Args:
            source: Path to EPUB file
            **kwargs: Additional options
            
        Returns:
            ExtractedContent object
        """
        path = Path(source)
        self.logger.info(f"Extracting content from EPUB: {path}")
        
        # Read the EPUB
        book = epub.read_epub(str(path))
        
        # Extract metadata
        title = book.get_metadata('DC', 'title')
        title = title[0][0] if title else path.stem.replace('_', ' ').replace('-', ' ').title()
        
        author = book.get_metadata('DC', 'creator')
        author = author[0][0] if author else None
        
        # Extract text from all chapters
        text_parts = []
        
        for item in book.get_items():
            if item.get_type() == ebooklib.ITEM_DOCUMENT:
                # Parse HTML content
                soup = BeautifulSoup(item.get_content(), 'html.parser')
                
                # Remove script and style elements
                for element in soup(['script', 'style']):
                    element.decompose()
                
                # Get text
                chapter_text = soup.get_text()
                if chapter_text.strip():
                    text_parts.append(chapter_text)
        
        # Combine all text
        text = '\n\n'.join(text_parts)
        
        # Clean the text
        text = self.clean_text(text)
        
        if not text:
            raise ValueError("No text content extracted from EPUB")
        
        return ExtractedContent(
            text=text,
            title=title,
            author=author,
            source=str(path),
            source_type='epub',
            metadata={
                'filename': path.name,
                'filepath': str(path.absolute()),
                'language': book.get_metadata('DC', 'language')
            }
        )
