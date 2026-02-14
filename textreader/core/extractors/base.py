"""Base extractor interface for text extraction."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, Dict, Any
from pathlib import Path


@dataclass
class ExtractedContent:
    """Container for extracted content with metadata."""
    
    text: str
    title: Optional[str] = None
    author: Optional[str] = None
    source: Optional[str] = None
    source_type: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    
    def __post_init__(self):
        """Initialize default values."""
        if self.metadata is None:
            self.metadata = {}


class BaseExtractor(ABC):
    """Base class for all text extractors."""
    
    @abstractmethod
    def can_extract(self, source: str) -> bool:
        """Check if this extractor can handle the given source.
        
        Args:
            source: Source identifier (URL, file path, etc.)
            
        Returns:
            True if this extractor can handle the source
        """
        pass
    
    @abstractmethod
    def extract(self, source: str, **kwargs) -> ExtractedContent:
        """Extract text from the source.
        
        Args:
            source: Source identifier (URL, file path, etc.)
            **kwargs: Additional extractor-specific options
            
        Returns:
            ExtractedContent object with text and metadata
            
        Raises:
            Exception: If extraction fails
        """
        pass
    
    def clean_text(self, text: str) -> str:
        """Clean and normalize extracted text.
        
        Args:
            text: Raw extracted text
            
        Returns:
            Cleaned text
        """
        # Remove excessive whitespace
        lines = [line.strip() for line in text.split('\n')]
        lines = [line for line in lines if line]
        
        # Join with single newlines
        cleaned = '\n'.join(lines)
        
        # Remove multiple spaces
        import re
        cleaned = re.sub(r' +', ' ', cleaned)
        
        return cleaned.strip()
