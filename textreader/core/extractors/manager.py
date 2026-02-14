"""Text extraction manager that coordinates all extractors."""

from typing import Optional, List
from pathlib import Path

from .base import BaseExtractor, ExtractedContent
from .direct import DirectTextExtractor
from .web import WebExtractor
from .pdf import PDFExtractor
from .epub import EPUBExtractor
from .mobi import MOBIExtractor
from textreader.utils.logging import get_logger


class ExtractionManager:
    """Manages text extraction from various sources."""
    
    def __init__(self):
        """Initialize the extraction manager with all extractors."""
        self.logger = get_logger(__name__)
        
        # Register all extractors
        self.extractors: List[BaseExtractor] = [
            WebExtractor(),
            PDFExtractor(),
            EPUBExtractor(),
            MOBIExtractor(),
        ]
        
        # Direct text extractor is used explicitly
        self.direct_extractor = DirectTextExtractor()
    
    def extract(self, 
                source: str, 
                format: Optional[str] = None,
                title: Optional[str] = None,
                **kwargs) -> ExtractedContent:
        """Extract text from any source.
        
        Args:
            source: Source identifier (URL, file path, or text content)
            format: Explicit format hint ('text', 'markdown', 'html', 'pdf', 'epub', 'mobi', 'web')
            title: Optional title for the content
            **kwargs: Additional extractor-specific options
            
        Returns:
            ExtractedContent object
            
        Raises:
            ValueError: If no suitable extractor found
            Exception: If extraction fails
        """
        self.logger.info(f"Extracting from source: {source[:50]}...")
        
        # Handle explicit format for direct text input
        if format in ['text', 'markdown', 'html']:
            # Check if source is a file path
            try:
                path = Path(source)
                if path.exists() and path.is_file():
                    # Read file content
                    with open(path, 'r', encoding='utf-8') as f:
                        text_content = f.read()
                    return self.direct_extractor.extract(text_content, format=format, title=title, **kwargs)
            except Exception:
                pass
            
            # Treat as direct text input
            return self.direct_extractor.extract(source, format=format, title=title, **kwargs)
        
        # Try to find a suitable extractor
        for extractor in self.extractors:
            if extractor.can_extract(source):
                self.logger.debug(f"Using extractor: {extractor.__class__.__name__}")
                content = extractor.extract(source, **kwargs)
                
                # Override title if provided
                if title:
                    content.title = title
                
                return content
        
        # No extractor found
        raise ValueError(
            f"No suitable extractor found for source: {source}\n"
            f"Supported formats: URLs, PDF, EPUB, MOBI/AZW files, "
            f"or use --format for direct text/markdown/html input"
        )
    
    def can_extract(self, source: str) -> bool:
        """Check if any extractor can handle the source.
        
        Args:
            source: Source identifier
            
        Returns:
            True if any extractor can handle the source
        """
        return any(extractor.can_extract(source) for extractor in self.extractors)
    
    def get_supported_formats(self) -> List[str]:
        """Get list of supported formats.
        
        Returns:
            List of supported format names
        """
        return [
            'web (URLs)',
            'pdf',
            'epub',
            'mobi/azw (requires Calibre)',
            'text (direct input)',
            'markdown (direct input)',
            'html (direct input)'
        ]
