"""File system watcher for automatic text-to-audio conversion."""

import time
from pathlib import Path
from typing import List, Set, Callable, Optional
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileCreatedEvent, FileModifiedEvent
import threading

from textreader.utils.logging import get_logger


logger = get_logger(__name__)


class ConversionHandler(FileSystemEventHandler):
    """Handle file system events and trigger conversions."""
    
    def __init__(self, 
                 allowed_extensions: Set[str],
                 conversion_callback: Callable,
                 processed_files: Set[str],
                 debounce_seconds: float = 2.0):
        """Initialize the handler.
        
        Args:
            allowed_extensions: Set of allowed file extensions (e.g., {'.pdf', '.epub'})
            conversion_callback: Function to call with file path for conversion
            processed_files: Set to track already processed files
            debounce_seconds: Wait time before processing (avoid partial files)
        """
        super().__init__()
        self.allowed_extensions = allowed_extensions
        self.conversion_callback = conversion_callback
        self.processed_files = processed_files
        self.debounce_seconds = debounce_seconds
        self.pending_files = {}  # file_path -> timer
        self.lock = threading.Lock()
    
    def should_process(self, file_path: Path) -> bool:
        """Check if file should be processed."""
        # Check extension
        if file_path.suffix.lower() not in self.allowed_extensions:
            return False
        
        # Check if already processed
        file_key = str(file_path.absolute())
        if file_key in self.processed_files:
            return False
        
        # Check if file exists and is readable
        if not file_path.exists() or not file_path.is_file():
            return False
        
        # Ignore hidden files and temp files
        if file_path.name.startswith('.') or file_path.name.startswith('~'):
            return False
        
        # Ignore files that are too small (likely empty or partial)
        try:
            if file_path.stat().st_size < 100:
                return False
        except:
            return False
        
        return True
    
    def schedule_conversion(self, file_path: Path):
        """Schedule a conversion after debounce period."""
        file_key = str(file_path.absolute())
        
        with self.lock:
            # Cancel existing timer if any
            if file_key in self.pending_files:
                self.pending_files[file_key].cancel()
            
            # Schedule new conversion
            timer = threading.Timer(
                self.debounce_seconds,
                self._process_file,
                args=(file_path,)
            )
            timer.start()
            self.pending_files[file_key] = timer
    
    def _process_file(self, file_path: Path):
        """Process a file after debounce period."""
        file_key = str(file_path.absolute())
        
        # Remove from pending
        with self.lock:
            self.pending_files.pop(file_key, None)
        
        # Double-check file still needs processing
        if not self.should_process(file_path):
            return
        
        # Mark as processed
        self.processed_files.add(file_key)
        
        # Trigger conversion
        logger.info(f"Processing file: {file_path}")
        try:
            self.conversion_callback(file_path)
        except Exception as e:
            logger.error(f"Error processing {file_path}: {e}")
            # Remove from processed so it can be retried
            self.processed_files.discard(file_key)
    
    def on_created(self, event):
        """Handle file created event."""
        if event.is_directory:
            return
        
        file_path = Path(event.src_path)
        if self.should_process(file_path):
            logger.debug(f"File created: {file_path}")
            self.schedule_conversion(file_path)
    
    def on_modified(self, event):
        """Handle file modified event."""
        if event.is_directory:
            return
        
        file_path = Path(event.src_path)
        if self.should_process(file_path):
            logger.debug(f"File modified: {file_path}")
            self.schedule_conversion(file_path)


class FileWatcher:
    """Watch directories for new files and auto-convert them."""
    
    def __init__(self,
                 watch_paths: List[str],
                 allowed_extensions: List[str],
                 conversion_callback: Callable,
                 recursive: bool = False,
                 debounce_seconds: float = 2.0):
        """Initialize file watcher."""
        self.watch_paths = [Path(p).expanduser().absolute() for p in watch_paths]
        self.allowed_extensions = {f'.{ext.lower().lstrip(".")}' for ext in allowed_extensions}
        self.conversion_callback = conversion_callback
        self.recursive = recursive
        self.debounce_seconds = debounce_seconds
        
        self.observer = Observer()
        self.processed_files: Set[str] = set()
        self.handler = None
        self.is_running = False
        
        logger.info(f"FileWatcher initialized for {len(self.watch_paths)} path(s)")
    
    def start(self):
        """Start watching directories."""
        if self.is_running:
            logger.warning("FileWatcher is already running")
            return
        
        # Create handler
        self.handler = ConversionHandler(
            allowed_extensions=self.allowed_extensions,
            conversion_callback=self.conversion_callback,
            processed_files=self.processed_files,
            debounce_seconds=self.debounce_seconds
        )
        
        # Schedule watches
        for watch_path in self.watch_paths:
            if not watch_path.exists():
                logger.warning(f"Watch path does not exist: {watch_path}")
                watch_path.mkdir(parents=True, exist_ok=True)
                logger.info(f"Created watch directory: {watch_path}")
            
            self.observer.schedule(
                self.handler,
                str(watch_path),
                recursive=self.recursive
            )
            logger.info(f"Watching: {watch_path} (recursive={self.recursive})")
        
        # Start observer
        self.observer.start()
        self.is_running = True
        logger.info("FileWatcher started")
    
    def stop(self):
        """Stop watching directories."""
        if not self.is_running:
            return
        
        logger.info("Stopping FileWatcher...")
        self.observer.stop()
        self.observer.join()
        self.is_running = False
        logger.info("FileWatcher stopped")
    
    def get_status(self) -> dict:
        """Get watcher status."""
        return {
            'running': self.is_running,
            'watch_paths': [str(p) for p in self.watch_paths],
            'allowed_extensions': list(self.allowed_extensions),
            'recursive': self.recursive,
            'processed_count': len(self.processed_files)
        }
    
    def scan_existing_files(self):
        """Scan existing files in watch directories and process them."""
        logger.info("Scanning existing files...")
        count = 0
        
        for watch_path in self.watch_paths:
            if not watch_path.exists():
                continue
            
            # Get all files
            if self.recursive:
                files = watch_path.rglob('*')
            else:
                files = watch_path.glob('*')
            
            for file_path in files:
                if file_path.is_file() and self.handler.should_process(file_path):
                    self.handler.schedule_conversion(file_path)
                    count += 1
        
        logger.info(f"Scheduled {count} existing file(s) for processing")
        return count
