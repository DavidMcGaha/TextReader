"""PDF extractor using PyPDF2 and pdfplumber."""

import os
from pathlib import Path
from typing import Optional
import PyPDF2
import pdfplumber

from .base import BaseExtractor, ExtractedContent
from textreader.utils.logging import get_logger


class PDFExtractor(BaseExtractor):
    """Extractor for PDF files."""
    
    def __init__(self):
        """Initialize the PDF extractor."""
        self.logger = get_logger(__name__)
    
    def can_extract(self, source: str) -> bool:
        """Check if source is a PDF file.
        
        Args:
            source: File path
            
        Returns:
            True if file exists and has .pdf extension
        """
        try:
            path = Path(source)
            return path.exists() and path.suffix.lower() == '.pdf'
        except Exception:
            return False
    
    def extract(self, source: str, use_pdfplumber: bool = True, **kwargs) -> ExtractedContent:
        """Extract text from a PDF file.
        
        Args:
            source: Path to PDF file
            use_pdfplumber: Use pdfplumber (better) vs PyPDF2
            **kwargs: Additional options
            
        Returns:
            ExtractedContent object
        """
        path = Path(source)
        self.logger.info(f"Extracting content from PDF: {path}")
        
        try:
            if use_pdfplumber:
                text = self._extract_with_pdfplumber(path)
            else:
                text = self._extract_with_pypdf2(path)
        except Exception as e:
            self.logger.warning(f"Primary extraction failed: {e}, trying fallback")
            # Try the other method as fallback
            if use_pdfplumber:
                text = self._extract_with_pypdf2(path)
            else:
                text = self._extract_with_pdfplumber(path)
        
        # Clean the text
        text = self.clean_text(text)
        
        if not text:
            raise ValueError("No text content extracted from PDF")
        
        # Use filename as title
        title = path.stem.replace('_', ' ').replace('-', ' ').title()
        
        return ExtractedContent(
            text=text,
            title=title,
            source=str(path),
            source_type='pdf',
            metadata={
                'filename': path.name,
                'filepath': str(path.absolute())
            }
        )
    
    def _extract_with_pdfplumber(self, path: Path) -> str:
        """Extract text using pdfplumber.
        
        Args:
            path: Path to PDF file
            
        Returns:
            Extracted text
        """
        text_parts = []
        
        with pdfplumber.open(path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
        
        return '\n\n'.join(text_parts)
    
    def _extract_with_pypdf2(self, path: Path) -> str:
        """Extract text using PyPDF2.
        
        Args:
            path: Path to PDF file
            
        Returns:
            Extracted text
        """
        text_parts = []
        
        with open(path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            
            for page in pdf_reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
        
        return '\n\n'.join(text_parts)
