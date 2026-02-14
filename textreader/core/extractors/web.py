"""Web article extractor using newspaper3k and BeautifulSoup."""

import re
from typing import Optional
from urllib.parse import urlparse
import requests
from newspaper import Article
from bs4 import BeautifulSoup

from .base import BaseExtractor, ExtractedContent
from textreader.utils.logging import get_logger


class WebExtractor(BaseExtractor):
    """Extractor for web articles and pages."""
    
    def __init__(self, timeout: int = 30):
        """Initialize the web extractor.
        
        Args:
            timeout: Request timeout in seconds
        """
        self.logger = get_logger(__name__)
        self.timeout = timeout
    
    def can_extract(self, source: str) -> bool:
        """Check if source is a URL.
        
        Args:
            source: Source string
            
        Returns:
            True if source looks like a URL
        """
        try:
            result = urlparse(source)
            return all([result.scheme, result.netloc])
        except Exception:
            return False
    
    def extract(self, source: str, use_readability: bool = True, **kwargs) -> ExtractedContent:
        """Extract content from a web URL.
        
        Args:
            source: URL to extract from
            use_readability: Try newspaper3k first (better article extraction)
            **kwargs: Additional options
            
        Returns:
            ExtractedContent object
        """
        self.logger.info(f"Extracting content from URL: {source}")
        
        try:
            if use_readability:
                # Try newspaper3k first (better for articles)
                return self._extract_with_newspaper(source)
            else:
                # Fall back to simple BeautifulSoup extraction
                return self._extract_with_beautifulsoup(source)
        except Exception as e:
            self.logger.warning(f"Newspaper extraction failed: {e}, trying BeautifulSoup")
            return self._extract_with_beautifulsoup(source)
    
    def _extract_with_newspaper(self, url: str) -> ExtractedContent:
        """Extract article using newspaper3k.
        
        Args:
            url: URL to extract from
            
        Returns:
            ExtractedContent object
        """
        article = Article(url)
        article.download()
        article.parse()
        
        # Clean the text
        text = self.clean_text(article.text)
        
        if not text:
            raise ValueError("No text content extracted")
        
        return ExtractedContent(
            text=text,
            title=article.title or "Untitled",
            author=', '.join(article.authors) if article.authors else None,
            source=url,
            source_type='web',
            metadata={
                'url': url,
                'publish_date': article.publish_date.isoformat() if article.publish_date else None,
                'top_image': article.top_image,
                'method': 'newspaper3k'
            }
        )
    
    def _extract_with_beautifulsoup(self, url: str) -> ExtractedContent:
        """Extract content using BeautifulSoup (fallback method).
        
        Args:
            url: URL to extract from
            
        Returns:
            ExtractedContent object
        """
        # Fetch the page
        headers = {
            'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(url, headers=headers, timeout=self.timeout)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Try to extract title
        title = "Untitled"
        if soup.title:
            title = soup.title.string.strip()
        elif soup.find('h1'):
            title = soup.find('h1').get_text().strip()
        
        # Remove unwanted elements
        for element in soup(['script', 'style', 'nav', 'footer', 'header', 'aside', 'iframe']):
            element.decompose()
        
        # Try to find main content area
        main_content = None
        for selector in ['article', 'main', '[role="main"]', '.content', '#content', '.post', '.article']:
            main_content = soup.select_one(selector)
            if main_content:
                break
        
        # Extract text
        if main_content:
            text = main_content.get_text()
        else:
            text = soup.get_text()
        
        # Clean the text
        text = self.clean_text(text)
        
        if not text:
            raise ValueError("No text content extracted")
        
        return ExtractedContent(
            text=text,
            title=title,
            source=url,
            source_type='web',
            metadata={
                'url': url,
                'method': 'beautifulsoup'
            }
        )
