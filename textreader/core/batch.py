"""Batch processing for multiple URLs or files."""

import asyncio
import concurrent.futures
from typing import List, Dict, Any, Callable, Optional
from pathlib import Path
from dataclasses import dataclass

from textreader.core.extractors import ExtractionManager, ExtractedContent
from textreader.utils.logging import get_logger


@dataclass
class BatchResult:
    """Result of a batch conversion."""
    
    source: str
    success: bool
    content: Optional[ExtractedContent] = None
    error: Optional[str] = None


class BatchProcessor:
    """Process multiple URLs or files in batch."""
    
    def __init__(self, 
                 max_workers: int = 3,
                 continue_on_error: bool = True):
        """Initialize batch processor.
        
        Args:
            max_workers: Maximum concurrent workers
            continue_on_error: Continue processing if one item fails
        """
        self.logger = get_logger(__name__)
        self.max_workers = max_workers
        self.continue_on_error = continue_on_error
        self.extraction_manager = ExtractionManager()
    
    def process_urls(self, 
                     urls: List[str],
                     progress_callback: Optional[Callable[[int, int, str], None]] = None) -> List[BatchResult]:
        """Process multiple URLs.
        
        Args:
            urls: List of URLs to process
            progress_callback: Optional callback(current, total, status)
            
        Returns:
            List of BatchResult objects
        """
        self.logger.info(f"Starting batch processing of {len(urls)} URLs")
        results = []
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_url = {
                executor.submit(self._process_single, url): url 
                for url in urls
            }
            
            completed = 0
            for future in concurrent.futures.as_completed(future_to_url):
                url = future_to_url[future]
                completed += 1
                
                try:
                    result = future.result()
                    results.append(result)
                    
                    if progress_callback:
                        status = "✓" if result.success else "✗"
                        progress_callback(completed, len(urls), f"{status} {url}")
                    
                except Exception as e:
                    self.logger.error(f"Unexpected error processing {url}: {e}")
                    results.append(BatchResult(
                        source=url,
                        success=False,
                        error=str(e)
                    ))
        
        success_count = sum(1 for r in results if r.success)
        self.logger.info(f"Batch processing complete: {success_count}/{len(urls)} successful")
        
        return results
    
    def _process_single(self, source: str) -> BatchResult:
        """Process a single source.
        
        Args:
            source: URL or file path
            
        Returns:
            BatchResult
        """
        try:
            self.logger.debug(f"Processing: {source}")
            content = self.extraction_manager.extract(source)
            
            return BatchResult(
                source=source,
                success=True,
                content=content
            )
            
        except Exception as e:
            self.logger.warning(f"Failed to process {source}: {e}")
            return BatchResult(
                source=source,
                success=False,
                error=str(e)
            )
    
    @staticmethod
    def load_urls_from_file(file_path: Path) -> List[str]:
        """Load URLs from a file.
        
        Args:
            file_path: Path to file containing URLs (one per line)
            
        Returns:
            List of URLs
        """
        urls = []
        
        with open(file_path, 'r') as f:
            for line in f:
                line = line.strip()
                # Skip empty lines and comments
                if line and not line.startswith('#'):
                    urls.append(line)
        
        return urls
