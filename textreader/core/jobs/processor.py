"""Job processor for executing conversion jobs."""

import threading
import time
import requests
from typing import Optional

from textreader.core.jobs.queue import Job, JobStatus, JobQueue
from textreader.core.extractors import ExtractionManager
from textreader.core.audio_generator import AudioGenerator
from textreader.core.library import LibraryStorage, LibraryItem
from textreader.utils.logging import get_logger


logger = get_logger(__name__)


class JobProcessor:
    """Processes jobs from the queue."""
    
    def __init__(self,
                 job_queue: JobQueue,
                 library: LibraryStorage,
                 config: dict):
        """Initialize job processor.
        
        Args:
            job_queue: Job queue instance
            library: Library storage instance
            config: Configuration dictionary
        """
        self.job_queue = job_queue
        self.library = library
        self.config = config
        
        self.extraction_manager = ExtractionManager()
        self.audio_generator = AudioGenerator(config)
        
        self.running = False
        self.worker_thread: Optional[threading.Thread] = None
        
        logger.info("JobProcessor initialized")
    
    def process_job(self, job: Job):
        """Process a single job.
        
        Args:
            job: Job to process
        """
        try:
            logger.info(f"Processing job {job.job_id} ({job.job_type})")
            
            # Update status
            job.status = JobStatus.RUNNING
            job.started_at = time.strftime("%Y-%m-%dT%H:%M:%S")
            job.progress = 10
            self.job_queue.update_job(job)
            
            # Extract text based on job type
            if job.job_type == 'url':
                content = self.extraction_manager.extract(
                    source=job.source,
                    format='url',
                    title=job.title
                )
            elif job.job_type == 'text':
                content = self.extraction_manager.extract(
                    source=job.source,
                    format=job.format or 'text',
                    title=job.title
                )
            elif job.job_type == 'file':
                content = self.extraction_manager.extract(
                    source=job.source,
                    format=job.format,
                    title=job.title
                )
            else:
                raise ValueError(f"Unknown job type: {job.job_type}")
            
            if not content or not content.text.strip():
                raise ValueError("No text extracted from source")
            
            job.progress = 40
            self.job_queue.update_job(job)
            
            # Generate audio
            from pathlib import Path
            output_dir = Path(self.config.get('library', {}).get('storage_path', '~/textreader/library')).expanduser() / "audio"
            
            audio_segments = self.audio_generator.generate_audio(
                content=content,
                output_dir=output_dir,
                engine_name=job.engine
            )
            
            if not audio_segments:
                raise ValueError("No audio generated")
            
            job.progress = 80
            self.job_queue.update_job(job)
            
            # Add to library
            item = LibraryItem(
                title=content.title,
                source=job.source[:500],  # Truncate if too long
                source_type=job.job_type,
                audio_files=[seg.file_path for seg in audio_segments],
                total_duration_seconds=sum(seg.duration for seg in audio_segments),
                metadata={
                    'job_id': job.job_id,
                    'engine': job.engine,
                    **job.metadata
                }
            )
            
            self.library.add(item)
            
            # Update job as completed
            job.status = JobStatus.COMPLETED
            job.completed_at = time.strftime("%Y-%m-%dT%H:%M:%S")
            job.progress = 100
            job.result = {
                'item_id': item.id,
                'title': item.title,
                'duration': item.total_duration_seconds,
                'files': len(item.audio_files)
            }
            self.job_queue.update_job(job)
            
            logger.info(f"Job {job.job_id} completed successfully")
            
            # Call webhook if specified
            if job.callback_url:
                self._call_webhook(job)
            
        except Exception as e:
            logger.error(f"Job {job.job_id} failed: {e}", exc_info=True)
            
            job.status = JobStatus.FAILED
            job.completed_at = time.strftime("%Y-%m-%dT%H:%M:%S")
            job.error = str(e)
            self.job_queue.update_job(job)
            
            # Still call webhook on failure
            if job.callback_url:
                self._call_webhook(job)
    
    def _call_webhook(self, job: Job):
        """Call webhook with job result.
        
        Args:
            job: Completed job
        """
        try:
            logger.info(f"Calling webhook for job {job.job_id}: {job.callback_url}")
            
            response = requests.post(
                job.callback_url,
                json=job.to_dict(),
                timeout=10
            )
            
            if response.status_code != 200:
                logger.warning(f"Webhook returned status {response.status_code}")
            else:
                logger.info(f"Webhook called successfully for job {job.job_id}")
                
        except Exception as e:
            logger.error(f"Error calling webhook for job {job.job_id}: {e}")
    
    def worker(self):
        """Background worker that processes pending jobs."""
        logger.info("Job worker started")
        
        while self.running:
            try:
                # Get pending jobs
                pending = self.job_queue.get_pending_jobs()
                
                if pending:
                    # Process first pending job
                    job = pending[0]
                    self.process_job(job)
                else:
                    # No jobs, sleep a bit
                    time.sleep(2)
                    
            except Exception as e:
                logger.error(f"Worker error: {e}", exc_info=True)
                time.sleep(5)
        
        logger.info("Job worker stopped")
    
    def start(self):
        """Start the background worker."""
        if self.running:
            logger.warning("Worker is already running")
            return
        
        self.running = True
        self.worker_thread = threading.Thread(target=self.worker, daemon=True)
        self.worker_thread.start()
        
        logger.info("Job processor started")
    
    def stop(self):
        """Stop the background worker."""
        if not self.running:
            return
        
        logger.info("Stopping job processor...")
        self.running = False
        
        if self.worker_thread:
            self.worker_thread.join(timeout=10)
        
        logger.info("Job processor stopped")
    
    def get_stats(self) -> dict:
        """Get processor statistics.
        
        Returns:
            Statistics dictionary
        """
        all_jobs = self.job_queue.list_jobs(limit=1000)
        
        return {
            'running': self.running,
            'total_jobs': len(all_jobs),
            'pending': len([j for j in all_jobs if j.status == JobStatus.PENDING]),
            'running_jobs': len([j for j in all_jobs if j.status == JobStatus.RUNNING]),
            'completed': len([j for j in all_jobs if j.status == JobStatus.COMPLETED]),
            'failed': len([j for j in all_jobs if j.status == JobStatus.FAILED]),
            'cancelled': len([j for j in all_jobs if j.status == JobStatus.CANCELLED])
        }
