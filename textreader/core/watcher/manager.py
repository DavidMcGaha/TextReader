"""Watcher manager for coordinating file watching and conversions."""

import os
import signal
from pathlib import Path
from typing import Optional

from textreader.core.watcher.file_watcher import FileWatcher
from textreader.core.extractors import ExtractionManager
from textreader.core.audio_generator import AudioGenerator
from textreader.core.library import LibraryStorage
from textreader.utils.logging import get_logger


logger = get_logger(__name__)


class WatcherManager:
    """Manage file watcher and coordinate conversions."""
    
    def __init__(self, config: dict, library: LibraryStorage):
        """Initialize watcher manager.
        
        Args:
            config: Configuration dictionary
            library: Library storage instance
        """
        self.config = config
        self.library = library
        self.watcher: Optional[FileWatcher] = None
        
        # Initialize conversion components
        self.extraction_manager = ExtractionManager()
        self.audio_generator = AudioGenerator(config)
        
        logger.info("WatcherManager initialized")
    
    def _convert_file(self, file_path: Path):
        """Convert a file to audio and add to library.
        
        Args:
            file_path: Path to file to convert
        """
        try:
            logger.info(f"Converting file: {file_path}")
            
            # Detect format
            format_map = {
                '.pdf': 'pdf',
                '.epub': 'epub',
                '.mobi': 'mobi',
                '.txt': 'text',
                '.md': 'markdown',
                '.html': 'html'
            }
            
            file_format = format_map.get(file_path.suffix.lower(), 'auto')
            title = file_path.stem
            
            # Extract text
            content = self.extraction_manager.extract(
                source=str(file_path),
                format=file_format,
                title=title
            )
            
            if not content or not content.text.strip():
                logger.warning(f"No text extracted from {file_path}")
                return
            
            # Generate audio
            engine_name = self.config.get('tts', {}).get('engine', 'gtts')
            output_dir_str = self.config.get('library', {}).get('storage_path', '~/textreader/library/audio')
            output_dir = Path(output_dir_str).expanduser() / "audio"
            
            audio_segments = self.audio_generator.generate_audio(
                content=content,
                output_dir=output_dir,
                engine_name=engine_name
            )
            
            if not audio_segments:
                logger.warning(f"No audio generated for {file_path}")
                return
            
            # Add to library
            from textreader.core.library import LibraryItem
            
            item = LibraryItem(
                title=content.title,
                source=str(file_path),
                source_type=file_format,
                audio_files=[seg.file_path for seg in audio_segments],
                total_duration_seconds=sum(seg.duration for seg in audio_segments)
            )
            
            self.library.add(item)
            logger.info(f"✓ Converted and added to library: {content.title}")
            
            # Optionally move or delete source file
            if self.config.get('watcher', {}).get('move_to_processed', False):
                processed_path = Path(self.config.get('watcher', {}).get('processed_path', '~/textreader/processed')).expanduser()
                processed_path.mkdir(parents=True, exist_ok=True)
                target = processed_path / file_path.name
                file_path.rename(target)
                logger.info(f"Moved to: {target}")
            elif self.config.get('watcher', {}).get('delete_after_convert', False):
                file_path.unlink()
                logger.info(f"Deleted source file: {file_path}")
            
        except Exception as e:
            logger.error(f"Error converting {file_path}: {e}", exc_info=True)
    
    def start(self, scan_existing: bool = False):
        """Start the file watcher.
        
        Args:
            scan_existing: Whether to scan and process existing files
        """
        if self.watcher and self.watcher.is_running:
            logger.warning("Watcher is already running")
            return
        
        watcher_config = self.config.get('watcher', {})
        
        if not watcher_config.get('enabled', False):
            logger.warning("Watcher is disabled in configuration")
            return
        
        watch_paths = watcher_config.get('watch_paths', [])
        if not watch_paths:
            logger.error("No watch paths configured")
            return
        
        file_types = watcher_config.get('file_types', ['pdf', 'epub', 'txt', 'md'])
        
        # Create watcher
        self.watcher = FileWatcher(
            watch_paths=watch_paths,
            allowed_extensions=file_types,
            conversion_callback=self._convert_file,
            recursive=watcher_config.get('recursive', False),
            debounce_seconds=watcher_config.get('debounce_seconds', 2.0)
        )
        
        # Start watching
        self.watcher.start()
        
        # Optionally scan existing files
        if scan_existing:
            self.watcher.scan_existing_files()
        
        logger.info("File watcher started successfully")
    
    def stop(self):
        """Stop the file watcher."""
        if self.watcher:
            self.watcher.stop()
            self.watcher = None
            logger.info("File watcher stopped")
    
    def get_status(self) -> dict:
        """Get watcher status.
        
        Returns:
            Status dictionary
        """
        if not self.watcher:
            return {
                'running': False,
                'message': 'Watcher not initialized'
            }
        
        return self.watcher.get_status()
    
    def run_daemon(self):
        """Run watcher as a daemon (blocking)."""
        self.start(scan_existing=True)
        
        # Register signal handlers
        def signal_handler(sig, frame):
            logger.info("Received shutdown signal")
            self.stop()
            exit(0)
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        logger.info("Watcher daemon running. Press Ctrl+C to stop.")
        
        # Keep alive
        try:
            while self.watcher and self.watcher.is_running:
                import time
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("Keyboard interrupt received")
            self.stop()
