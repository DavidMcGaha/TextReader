"""FastAPI web application for TextReader."""

from fastapi import FastAPI, HTTPException, BackgroundTasks, UploadFile, File, Form, Depends, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
from typing import Optional, List
import os

from textreader.core.extractors import ExtractionManager
from textreader.core.audio_generator import AudioGenerator
from textreader.core.library import LibraryStorage, LibraryItem
from textreader.config.manager import Config
from textreader.utils.logging import get_logger
from textreader.core.jobs.auth import APIKeyManager
from textreader.web.auth import AuthManager, create_auth_dependency

# Initialize
config = Config()
logger = get_logger(__name__)

app = FastAPI(
    title="TextReader",
    description="Convert text to audio and manage your audio library",
    version="0.1.0"
)

# CORS middleware for mobile access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize authentication
keys_path = Path(config.get('api.keys_path', '~/.textreader/api_keys.json')).expanduser()
api_key_manager = APIKeyManager(str(keys_path))
auth_manager = AuthManager(config, api_key_manager)
verify_auth = create_auth_dependency(auth_manager)

# Mount static files
static_dir = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

# Initialize services
extraction_manager = ExtractionManager()
audio_generator = AudioGenerator(config.config)
library = LibraryStorage(
    config.get_metadata_path(),
    max_size_mb=config.get('library.max_total_size_mb', 500),
    auto_cleanup=config.get('library.auto_cleanup', True)
)

# Initialize sync services
from textreader.core.sync import DeviceRegistry, SyncService
device_registry = DeviceRegistry(str(config.get_device_registry_path()))
sync_service = SyncService(library, device_registry)

# Initialize job queue and processor

# Health check endpoint for Docker/Azure
@app.get("/health")
async def health_check():
    """Health check endpoint for container orchestration."""
    return {"status": "healthy", "service": "textreader"}
from textreader.core.jobs import JobQueue, JobProcessor, APIKeyManager
job_queue = JobQueue(str(config.config.get('api', {}).get('jobs_path', '~/.textreader/jobs.json')))
job_processor = JobProcessor(job_queue, library, config.config)
api_key_manager = APIKeyManager(str(config.config.get('api', {}).get('keys_path', '~/.textreader/api_keys.json')))

# Initialize RSS feed monitor
from textreader.core.feeds import FeedManager, FeedMonitor

def feed_conversion_callback(url: str, title: str, feed_id: str, engine: str) -> str:
    """Callback to queue feed entry conversions."""
    job_id = job_queue.create_job(
        job_type='url',
        source=url,
        title=title,
        metadata={'feed_id': feed_id},
        engine=engine
    )
    return job_id

feed_manager = FeedManager(Path(config.config.get('api', {}).get('feeds_path', '~/.textreader/feeds.json')).expanduser())
feed_monitor = FeedMonitor(feed_manager, conversion_callback=feed_conversion_callback)

# Start job processor and feed monitor
if config.get('api.enabled', True):
    job_processor.start()
    if config.get('feeds.enabled', True):
        feed_monitor.start()



@app.get("/")
async def root():
    """Serve the main page."""
    return FileResponse(static_dir / "index.html")


@app.get("/manifest.json")
async def manifest():
    """PWA manifest."""
    return {
        "name": "TextReader",
        "short_name": "TextReader",
        "description": "Convert text to audio",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#667eea",
        "theme_color": "#2563eb",
        "icons": [
            {
                "src": "data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>🎧</text></svg>",
                "sizes": "192x192",
                "type": "image/svg+xml"
            }
        ]
    }


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/api/library")
async def list_library(
    search: Optional[str] = None,
    source_type: Optional[str] = None,
    limit: Optional[int] = 100,
    current_user: Optional[str] = Depends(verify_auth)
):
    """List items in the library.
    
    Args:
        search: Search query
        source_type: Filter by source type
        limit: Maximum items to return
        current_user: Authenticated user (injected by dependency)
    """
    try:
        items = library.search(query=search, source_type=source_type)
        
        # Limit results
        items = items[:limit]
        
        # Convert to dict
        items_dict = [item.to_dict() for item in items]
        
        return {
            "items": items_dict,
            "count": len(items_dict)
        }
    except Exception as e:
        logger.error(f"Error listing library: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/library/{item_id}")
async def get_library_item(item_id: str):
    """Get a specific library item.
    
    Args:
        item_id: Item ID
    """
    item = library.get(item_id)
    
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    
    return item.to_dict()


@app.get("/api/library/stats")
async def library_stats():
    """Get library statistics."""
    try:
        stats = library.get_stats()
        
        # Add size information
        total_size = library.get_total_size()
        stats['total_size_bytes'] = total_size
        stats['total_size_mb'] = total_size / (1024 * 1024)
        stats['max_size_mb'] = library.max_size_bytes / (1024 * 1024)
        stats['size_percentage'] = (total_size / library.max_size_bytes) * 100 if library.max_size_bytes > 0 else 0
        
        return stats
    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/library/cleanup")
async def cleanup_library(
    force: bool = False,
    current_user: Optional[str] = Depends(verify_auth)
):
    """Manually trigger library cleanup.
    
    Args:
        force: If True, cleanup even if under size limit
    """
    try:
        result = library.cleanup(force=force)
        return result
    except Exception as e:
        logger.error(f"Error cleaning up library: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/convert")
async def convert_to_audio(
    background_tasks: BackgroundTasks,
    url: Optional[str] = Form(None),
    text: Optional[str] = Form(None),
    format: str = Form("auto"),
    title: Optional[str] = Form(None),
    engine: Optional[str] = Form(None),
    current_user: Optional[str] = Depends(verify_auth)
):
    """Convert text or URL to audio.
    
    Args:
        url: URL to convert
        text: Direct text input
        format: Input format (auto, text, markdown, html)
        title: Custom title
        engine: TTS engine (pyttsx3, gtts)
    """
    if not url and not text:
        raise HTTPException(status_code=400, detail="Must provide url or text")
    
    try:
        # Extract content
        source = text if text else url
        actual_format = None if format == "auto" else format
        
        content = extraction_manager.extract(source, format=actual_format, title=title)
        
        # Generate audio
        output_dir = config.get_library_path() / "audio"
        output_dir.mkdir(parents=True, exist_ok=True)
        
        segments = audio_generator.generate_audio(
            content,
            output_dir,
            engine_name=engine
        )
        
        # Add to library
        total_duration = sum(s.duration_seconds or 0 for s in segments)
        
        item = LibraryItem(
            title=content.title,
            author=content.author,
            source=content.source,
            source_type=content.source_type,
            audio_files=[str(s.file_path) for s in segments],
            total_duration_seconds=total_duration,
            metadata=content.metadata
        )
        
        library.add(item)
        
        return {
            "success": True,
            "item": item.to_dict(),
            "message": f"Converted and added to library"
        }
        
    except Exception as e:
        logger.error(f"Conversion error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/batch")
async def batch_convert(
    urls: List[str],
    engine: Optional[str] = None,
    current_user: Optional[str] = Depends(verify_auth)
):
    """Batch convert multiple URLs.
    
    Args:
        urls: List of URLs to convert
        engine: TTS engine
    """
    if not urls:
        raise HTTPException(status_code=400, detail="No URLs provided")
    
    from textreader.core.batch import BatchProcessor
    
    try:
        processor = BatchProcessor(max_workers=config.get('batch.concurrent_downloads', 3))
        results = processor.process_urls(urls)
        
        # Convert successful items to audio
        converted_items = []
        for result in results:
            if result.success and result.content:
                try:
                    output_dir = config.get_library_path() / "audio"
                    segments = audio_generator.generate_audio(
                        result.content,
                        output_dir,
                        engine_name=engine
                    )
                    
                    total_duration = sum(s.duration_seconds or 0 for s in segments)
                    
                    item = LibraryItem(
                        title=result.content.title,
                        author=result.content.author,
                        source=result.content.source,
                        source_type=result.content.source_type,
                        audio_files=[str(s.file_path) for s in segments],
                        total_duration_seconds=total_duration,
                        metadata=result.content.metadata
                    )
                    
                    library.add(item)
                    converted_items.append(item.to_dict())
                except Exception as e:
                    logger.error(f"Failed to convert {result.source}: {e}")
        
        return {
            "success": True,
            "total": len(urls),
            "converted": len(converted_items),
            "items": converted_items
        }
        
    except Exception as e:
        logger.error(f"Batch conversion error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/audio/{item_id}/{file_index}")
async def get_audio_file(item_id: str, file_index: int = 0):
    """Get audio file for an item.
    
    Args:
        item_id: Library item ID
        file_index: Index of audio file (for multi-part items)
    """
    item = library.get(item_id)
    
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    
    if file_index >= len(item.audio_files):
        raise HTTPException(status_code=404, detail="File index out of range")
    
    audio_file = Path(item.audio_files[file_index])
    
    if not audio_file.exists():
        raise HTTPException(status_code=404, detail="Audio file not found")
    
    return FileResponse(
        audio_file,
        media_type="audio/mpeg",
        filename=audio_file.name
    )


@app.delete("/api/library/{item_id}")
async def delete_item(item_id: str, delete_files: bool = False):
    """Delete a library item.
    
    Args:
        item_id: Item ID
        delete_files: Also delete audio files
    """
    item = library.get(item_id)
    
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    
    # Delete audio files if requested
    if delete_files:
        for audio_file in item.audio_files:
            try:
                Path(audio_file).unlink()
            except Exception as e:
                logger.warning(f"Failed to delete {audio_file}: {e}")
    
    library.delete(item_id)
    
    return {"success": True, "message": "Item deleted"}


@app.post("/api/library/{item_id}/position")
async def update_position(
    item_id: str,
    position: float,
    file_index: int = 0
):
    """Update playback position for an item.
    
    Args:
        item_id: Item ID
        position: Position in seconds
        file_index: Current file index
    """
    item = library.get(item_id)
    
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    
    item.update_position(position, file_index)
    library.update(item)
    
    return {"success": True, "position": position, "file_index": file_index}


@app.get("/api/engines")
async def list_tts_engines():
    """List available TTS engines."""
    from textreader.core.tts import TTSManager
    
    tts_manager = TTSManager(config.get('tts', {}))
    engines = tts_manager.list_engines()
    
    return {
        "engines": engines,
        "default": config.get('tts.engine', 'local')
    }


# Sync API Endpoints

@app.post("/api/sync/handshake")
async def sync_handshake(device_info: dict):
    """Handle device handshake for sync setup.
    
    Request body:
        {
            "device_id": "uuid",
            "device_name": "My Phone"
        }
    """
    try:
        remote_id = device_info.get('device_id')
        remote_name = device_info.get('device_name', 'Unknown Device')
        
        # Return our device info
        return {
            "device_id": device_registry.get_device_id(),
            "device_name": device_registry.get_device_name(),
            "success": True
        }
    except Exception as e:
        logger.error(f"Handshake error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/sync/library")
async def sync_get_library():
    """Get library metadata for sync (without audio files)."""
    try:
        items = library.list_all()
        # Return lightweight version without full audio file paths
        return [item.to_dict() for item in items]
    except Exception as e:
        logger.error(f"Error getting library for sync: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/sync/diff")
async def sync_diff(remote_library: List[dict]):
    """Compare local library with remote and return differences.
    
    Request body: List of remote library items (dicts)
    
    Returns:
        {
            "items_to_pull": ["id1", "id2"],
            "items_to_push": ["id3", "id4"],
            "items_to_update": ["id5"],
            "conflicts": []
        }
    """
    try:
        from textreader.core.library import LibraryItem
        
        # Convert remote data to LibraryItem objects
        remote_items = [LibraryItem.from_dict(item) for item in remote_library]
        local_items = library.list_all()
        
        # Compute diff
        diff = sync_service.compare_libraries(local_items, remote_items)
        
        return {
            "items_to_pull": diff.items_to_pull,
            "items_to_push": diff.items_to_push,
            "items_to_update": diff.items_to_update,
            "conflicts": diff.conflicts
        }
    except Exception as e:
        logger.error(f"Error computing sync diff: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/sync/pull")
async def sync_pull(item_ids: List[str]):
    """Download specific items from this device.
    
    Request body: List of item IDs to download
    
    Returns:
        List of complete item data including metadata
    """
    try:
        items = []
        for item_id in item_ids:
            item = library.get(item_id)
            if item:
                items.append(item.to_dict())
        return items
    except Exception as e:
        logger.error(f"Error pulling items: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/sync/push")
async def sync_push(items: List[dict]):
    """Upload items to this device's library.
    
    Request body: List of complete library item dicts
    
    Returns:
        {
            "added": count,
            "updated": count,
            "failed": count
        }
    """
    try:
        from textreader.core.library import LibraryItem
        
        added = 0
        updated = 0
        failed = 0
        
        for item_data in items:
            try:
                item = LibraryItem.from_dict(item_data)
                existing = library.get(item.id)
                
                if existing:
                    # Update existing
                    library.update(item.id, item.to_dict())
                    updated += 1
                else:
                    # Add new
                    library.add(item)
                    added += 1
            except Exception as e:
                logger.error(f"Error syncing item: {e}")
                failed += 1
        
        return {
            "added": added,
            "updated": updated,
            "failed": failed
        }
    except Exception as e:
        logger.error(f"Error pushing items: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/sync/devices")
async def sync_list_devices():
    """List all registered devices."""
    try:
        devices = device_registry.get_all_devices()
        return {
            "this_device": {
                "id": device_registry.get_device_id(),
                "name": device_registry.get_device_name()
            },
            "devices": [d.to_dict() for d in devices]
        }
    except Exception as e:
        logger.error(f"Error listing devices: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/sync/devices")
async def sync_add_device(device_info: dict):
    """Add a new device to the registry.
    
    Request body:
        {
            "name": "My Phone",
            "url": "http://192.168.1.100:5000"
        }
    """
    try:
        name = device_info.get('name')
        url = device_info.get('url')
        
        if not name or not url:
            raise HTTPException(status_code=400, detail="Missing name or url")
        
        # Try to handshake with the device first
        remote_info = sync_service.handshake_with_device(url)
        if not remote_info:
            raise HTTPException(status_code=400, 
                              detail="Could not connect to device")
        
        # Add device
        device = device_registry.add_device(name, url)
        return device.to_dict()
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error adding device: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/sync/devices/{device_id}")
async def sync_remove_device(device_id: str):
    """Remove a device from the registry."""
    try:
        success = device_registry.remove_device(device_id)
        if not success:
            raise HTTPException(status_code=404, detail="Device not found")
        return {"success": True}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error removing device: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/sync/audio/{item_id}/{file_index}")
async def sync_get_audio_file(item_id: str, file_index: int = 0):
    """Get audio file for sync purposes with checksum verification.
    
    Args:
        item_id: Library item ID
        file_index: Index of audio file
        
    Headers returned:
        X-Checksum: MD5 checksum of the file
    """
    item = library.get(item_id)
    
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    
    if file_index >= len(item.audio_files):
        raise HTTPException(status_code=404, detail="File index out of range")
    
    audio_file = Path(item.audio_files[file_index])
    
    if not audio_file.exists():
        raise HTTPException(status_code=404, detail="Audio file not found")
    
    # Compute checksum
    checksum = sync_service.compute_checksum(str(audio_file))
    
    # Return file with checksum header
    from fastapi.responses import FileResponse as FR
    response = FR(
        audio_file,
        media_type="audio/mpeg",
        filename=audio_file.name
    )
    if checksum:
        response.headers["X-Checksum"] = checksum
    
    return response


@app.post("/api/sync/audio/{item_id}/{file_index}")
async def sync_upload_audio_file(
    item_id: str, 
    file_index: int,
    file: UploadFile = File(...),
    checksum: Optional[str] = Form(None)
):
    """Upload audio file for an item during sync.
    
    Args:
        item_id: Library item ID
        file_index: Index where this audio file belongs
        file: Audio file to upload
        checksum: Optional MD5 checksum for verification
    """
    try:
        import hashlib
        import shutil
        
        item = library.get(item_id)
        if not item:
            raise HTTPException(status_code=404, detail="Item not found")
        
        # Determine target path
        library_path = config.get_library_path() / "audio"
        library_path.mkdir(parents=True, exist_ok=True)
        
        # Generate filename (use existing or create new)
        if file_index < len(item.audio_files):
            target_path = Path(item.audio_files[file_index])
        else:
            filename = f"{item.title}_part{file_index+1:03d}.mp3"
            target_path = library_path / filename
        
        # Save file and verify checksum
        md5 = hashlib.md5()
        with open(target_path, 'wb') as f:
            while chunk := await file.read(8192):
                md5.update(chunk)
                f.write(chunk)
        
        computed_checksum = md5.hexdigest()
        
        # Verify checksum if provided
        if checksum and checksum != computed_checksum:
            target_path.unlink()  # Delete corrupted file
            raise HTTPException(status_code=400, 
                              detail=f"Checksum mismatch: expected {checksum}, got {computed_checksum}")
        
        # Update item's audio files list
        if file_index >= len(item.audio_files):
            item.audio_files.append(str(target_path))
        else:
            item.audio_files[file_index] = str(target_path)
        
        library.update(item_id, item.to_dict())
        
        return {
            "success": True,
            "checksum": computed_checksum,
            "path": str(target_path)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading audio file: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Webhook and Job API Endpoints

from fastapi import Header, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

security = HTTPBearer(auto_error=False)


async def verify_api_key(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)):
    """Verify API key from Authorization header."""
    if not config.get('api.auth_required', False):
        return None  # Auth not required
    
    if not credentials:
        raise HTTPException(status_code=401, detail="API key required")
    
    api_key = credentials.credentials
    key_obj = api_key_manager.validate_key(api_key)
    
    if not key_obj:
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    return key_obj


@app.post("/api/webhook/convert")
async def webhook_convert(
    request_data: dict,
    api_key: Optional = Depends(verify_api_key)
):
    """Webhook endpoint for triggering conversions.
    
    Request body:
        {
            "type": "url|text|file",
            "source": "URL, text content, or file path",
            "title": "Optional custom title",
            "format": "auto|text|markdown|html|pdf|epub",
            "engine": "gtts|pyttsx3",
            "callback_url": "Optional URL to call when complete"
        }
    """
    try:
        job_type = request_data.get('type', 'url')
        source = request_data.get('source')
        
        if not source:
            raise HTTPException(status_code=400, detail="Source is required")
        
        # Create job
        job = job_queue.create_job(
            job_type=job_type,
            source=source,
            title=request_data.get('title'),
            format=request_data.get('format', 'auto'),
            engine=request_data.get('engine', 'gtts'),
            callback_url=request_data.get('callback_url'),
            metadata=request_data.get('metadata', {})
        )
        
        return {
            "success": True,
            "job_id": job.job_id,
            "status": job.status,
            "message": "Job queued for processing"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating webhook job: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/jobs/{job_id}")
async def get_job_status(
    job_id: str,
    api_key: Optional = Depends(verify_api_key)
):
    """Get job status and result."""
    job = job_queue.get_job(job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return job.to_dict()


@app.get("/api/jobs")
async def list_jobs(
    status: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    api_key: Optional = Depends(verify_api_key)
):
    """List jobs with optional filtering."""
    try:
        from textreader.core.jobs import JobStatus
        
        status_filter = None
        if status:
            status_filter = JobStatus(status)
        
        jobs = job_queue.list_jobs(status=status_filter, limit=limit, offset=offset)
        
        return {
            "jobs": [job.to_dict() for job in jobs],
            "count": len(jobs),
            "limit": limit,
            "offset": offset
        }
        
    except Exception as e:
        logger.error(f"Error listing jobs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/jobs/{job_id}")
async def cancel_job(
    job_id: str,
    api_key: Optional = Depends(verify_api_key)
):
    """Cancel a job."""
    success = job_queue.cancel_job(job_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="Job not found or not cancellable")
    
    return {"success": True, "message": "Job cancelled"}


@app.get("/api/jobs/stats")
async def get_job_stats(api_key: Optional = Depends(verify_api_key)):
    """Get job processor statistics."""
    return job_processor.get_stats()


# API Key Management Endpoints

@app.post("/api/apikeys")
async def create_api_key(request_data: dict):
    """Create a new API key.
    
    Request body:
        {
            "name": "Key name/description"
        }
    """
    try:
        name = request_data.get('name', 'Unnamed Key')
        raw_key, api_key = api_key_manager.create_key(name)
        
        return {
            "success": True,
            "api_key": raw_key,
            "key_id": api_key.key_id,
            "name": api_key.name,
            "created_at": api_key.created_at,
            "message": "Save this API key securely. It will not be shown again."
        }
        
    except Exception as e:
        logger.error(f"Error creating API key: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/apikeys")
async def list_api_keys():
    """List all API keys (without showing actual keys)."""
    keys = api_key_manager.list_keys()
    
    return {
        "keys": [
            {
                "key_id": key.key_id,
                "name": key.name,
                "created_at": key.created_at,
                "last_used": key.last_used,
                "revoked": key.revoked
            }
            for key in keys
        ]
    }


@app.delete("/api/apikeys/{key_id}")
async def revoke_api_key(key_id: str):
    """Revoke an API key."""
    success = api_key_manager.revoke_key(key_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="API key not found")
    
    return {"success": True, "message": "API key revoked"}


# RSS Feed Management endpoints

@app.post("/api/feeds")
async def add_feed(
    url: str = Form(...),
    title: Optional[str] = Form(None),
    tags: Optional[List[str]] = Form(None),
    check_interval: int = Form(3600),
    auto_convert: bool = Form(True),
    engine: str = Form("gtts")
):
    """Add a new RSS feed subscription."""
    try:
        # Validate feed first
        validation = feed_monitor.check_feed_validity(url)
        if not validation['valid']:
            raise HTTPException(status_code=400, detail=validation['error'])
        
        # Use detected title if not provided
        if not title:
            title = validation['title']
        
        feed = feed_manager.add_feed(
            url=url,
            title=title,
            tags=tags or [],
            check_interval=check_interval,
            auto_convert=auto_convert,
            engine=engine
        )
        
        return {
            "success": True,
            "feed": feed.to_dict(),
            "validation": validation
        }
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error adding feed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/feeds")
async def list_feeds(enabled_only: bool = False, tag: Optional[str] = None):
    """List all RSS feed subscriptions."""
    feeds = feed_manager.list_feeds(enabled_only=enabled_only, tag=tag)
    
    return {
        "feeds": [feed.to_dict() for feed in feeds],
        "total": len(feeds)
    }


@app.get("/api/feeds/status")
async def feed_monitor_status():
    """Get feed monitor status."""
    return feed_monitor.get_status()


@app.get("/api/feeds/stats")
async def feed_stats():
    """Get feed statistics."""
    return feed_manager.get_stats()


@app.post("/api/feeds/check-all")
async def check_all_feeds():
    """Check all enabled feeds for new entries."""
    feeds = feed_manager.list_feeds(enabled_only=True)
    results = []
    
    for feed in feeds:
        result = feed_monitor.check_feed(feed.feed_id)
        results.append({
            'feed_id': feed.feed_id,
            'title': feed.title,
            'result': result
        })
    
    return {
        "checked": len(results),
        "results": results
    }


@app.get("/api/feeds/{feed_id}")
async def get_feed(feed_id: str):
    """Get details of a specific feed."""
    feed = feed_manager.get_feed(feed_id)
    
    if not feed:
        raise HTTPException(status_code=404, detail="Feed not found")
    
    return feed.to_dict()


@app.delete("/api/feeds/{feed_id}")
async def remove_feed(feed_id: str):
    """Remove a feed subscription."""
    success = feed_manager.remove_feed(feed_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="Feed not found")
    
    return {"success": True, "message": "Feed removed"}


@app.patch("/api/feeds/{feed_id}")
async def update_feed(
    feed_id: str,
    enabled: Optional[bool] = None,
    title: Optional[str] = None,
    tags: Optional[List[str]] = None,
    check_interval: Optional[int] = None,
    auto_convert: Optional[bool] = None,
    engine: Optional[str] = None
):
    """Update feed settings."""
    updates = {}
    if enabled is not None:
        updates['enabled'] = enabled
    if title is not None:
        updates['title'] = title
    if tags is not None:
        updates['tags'] = tags
    if check_interval is not None:
        updates['check_interval'] = check_interval
    if auto_convert is not None:
        updates['auto_convert'] = auto_convert
    if engine is not None:
        updates['engine'] = engine
    
    feed = feed_manager.update_feed(feed_id, **updates)
    
    if not feed:
        raise HTTPException(status_code=404, detail="Feed not found")
    
    return {"success": True, "feed": feed.to_dict()}


@app.post("/api/feeds/{feed_id}/check")
async def check_feed(
    feed_id: str,
    current_user: Optional[str] = Depends(verify_auth)
):
    """Manually check a feed for new entries."""
    result = feed_monitor.check_feed(feed_id)
    
    if not result['checked']:
        raise HTTPException(status_code=400, detail=result.get('error', 'Failed to check feed'))
    
    return result


# Authentication management endpoints

@app.get("/api/auth/status")
async def auth_status():
    """Get authentication status."""
    return {
        "enabled": auth_manager.enabled,
        "require_api_auth": auth_manager.require_auth_for_api,
        "require_web_auth": auth_manager.require_auth_for_web,
        "users_configured": len(auth_manager.allowed_users) > 0,
        "api_keys_enabled": True
    }


@app.post("/api/auth/verify")
async def verify_authentication(current_user: Optional[str] = Depends(verify_auth)):
    """Verify current authentication (test endpoint)."""
    if auth_manager.enabled:
        return {
            "authenticated": current_user is not None,
            "user": current_user
        }
    return {
        "authenticated": False,
        "message": "Authentication not enabled"
    }


if __name__ == "__main__":
    import uvicorn
    
    host = config.get('web.host', '0.0.0.0')
    port = config.get('web.port', 5000)
    
    uvicorn.run(app, host=host, port=port)
