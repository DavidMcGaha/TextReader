"""Direct text input extractor for plain text, Markdown, and HTML."""

import re
from typing import Optional
from bs4 import BeautifulSoup
import markdown2

from .base import BaseExtractor, ExtractedContent
from textreader.utils.logging import get_logger


class DirectTextExtractor(BaseExtractor):
    """Extractor for direct text input (plain text, Markdown, HTML)."""
    
    def __init__(self):
        """Initialize the direct text extractor."""
        self.logger = get_logger(__name__)
    
    def can_extract(self, source: str) -> bool:
        """Direct text extractor always returns False for can_extract.
        
        This extractor is used explicitly with format specification.
        """
        return False
    
    def extract(self, source: str, format: str = 'text', title: Optional[str] = None, **kwargs) -> ExtractedContent:
        """Extract text from direct input.
        
        Args:
            source: The text content
            format: Input format ('text', 'markdown', 'html')
            title: Optional title for the content
            **kwargs: Additional options
            
        Returns:
            ExtractedContent object
        """
        self.logger.debug(f"Extracting direct input as {format}")
        
        if format == 'text':
            text = source
        elif format == 'markdown':
            text = self._extract_from_markdown(source)
        elif format == 'html':
            text = self._extract_from_html(source)
        else:
            raise ValueError(f"Unknown format: {format}")
        
        # Clean the text
        text = self.clean_text(text)
        
        # Auto-generate title from first line if not provided
        if not title:
            first_line = text.split('\n')[0]
            title = first_line[:50] + ('...' if len(first_line) > 50 else '')
        
        return ExtractedContent(
            text=text,
            title=title,
            source='direct_input',
            source_type=format,
            metadata={'format': format}
        )
    
    def _extract_from_markdown(self, markdown_text: str) -> str:
        """Convert Markdown to plain text.
        
        Args:
            markdown_text: Markdown content
            
        Returns:
            Plain text
        """
        # Convert Markdown to HTML first
        html = markdown2.markdown(markdown_text)
        
        # Then extract text from HTML
        return self._extract_from_html(html)
    
    def _extract_from_html(self, html_content: str) -> str:
        """Extract text from HTML content.
        
        Args:
            html_content: HTML content
            
        Returns:
            Plain text
        """
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Remove script and style elements
        for element in soup(['script', 'style', 'nav', 'footer', 'header']):
            element.decompose()
        
        # Get text
        text = soup.get_text()
        
        return text
