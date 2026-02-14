"""Job queue system for async text-to-audio conversions."""

import uuid
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any
from enum import Enum

from textreader.utils.logging import get_logger


logger = get_logger(__name__)


class JobStatus(str, Enum):
    """Job status enumeration."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Job:
    """Represents a conversion job."""
    
    def __init__(self,
                 job_id: str,
                 job_type: str,
                 source: str,
                 title: Optional[str] = None,
                 format: str = "auto",
                 engine: str = "gtts",
                 callback_url: Optional[str] = None,
                 metadata: Optional[Dict[str, Any]] = None):
        """Initialize a job.
        
        Args:
            job_id: Unique job identifier
            job_type: Type of job (url, text, file)
            source: Source URL, text, or file path
            title: Optional custom title
            format: Input format
            engine: TTS engine to use
            callback_url: Optional URL to call when complete
            metadata: Additional metadata
        """
        self.job_id = job_id
        self.job_type = job_type
        self.source = source
        self.title = title
        self.format = format
        self.engine = engine
        self.callback_url = callback_url
        self.metadata = metadata or {}
        
        self.status = JobStatus.PENDING
        self.created_at = datetime.utcnow().isoformat()
        self.started_at: Optional[str] = None
        self.completed_at: Optional[str] = None
        self.error: Optional[str] = None
        self.result: Optional[Dict[str, Any]] = None
        self.progress: int = 0  # 0-100
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            'job_id': self.job_id,
            'job_type': self.job_type,
            'source': self.source[:100] if self.job_type == 'text' else self.source,  # Truncate text
            'title': self.title,
            'format': self.format,
            'engine': self.engine,
            'callback_url': self.callback_url,
            'metadata': self.metadata,
            'status': self.status,
            'created_at': self.created_at,
            'started_at': self.started_at,
            'completed_at': self.completed_at,
            'error': self.error,
            'result': self.result,
            'progress': self.progress
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'Job':
        """Create from dictionary."""
        job = cls(
            job_id=data['job_id'],
            job_type=data['job_type'],
            source=data['source'],
            title=data.get('title'),
            format=data.get('format', 'auto'),
            engine=data.get('engine', 'gtts'),
            callback_url=data.get('callback_url'),
            metadata=data.get('metadata', {})
        )
        job.status = data.get('status', JobStatus.PENDING)
        job.created_at = data.get('created_at', job.created_at)
        job.started_at = data.get('started_at')
        job.completed_at = data.get('completed_at')
        job.error = data.get('error')
        job.result = data.get('result')
        job.progress = data.get('progress', 0)
        return job


class JobQueue:
    """Manages job queue with persistent storage."""
    
    def __init__(self, storage_path: str):
        """Initialize job queue.
        
        Args:
            storage_path: Path to jobs storage file
        """
        self.storage_path = Path(storage_path)
        self.jobs: Dict[str, Job] = {}
        self._load()
        logger.info(f"JobQueue initialized with {len(self.jobs)} job(s)")
    
    def _load(self):
        """Load jobs from storage."""
        if self.storage_path.exists():
            try:
                with open(self.storage_path, 'r') as f:
                    data = json.load(f)
                    for job_data in data.get('jobs', []):
                        job = Job.from_dict(job_data)
                        self.jobs[job.job_id] = job
            except Exception as e:
                logger.error(f"Error loading jobs: {e}")
    
    def _save(self):
        """Save jobs to storage."""
        try:
            self.storage_path.parent.mkdir(parents=True, exist_ok=True)
            data = {
                'jobs': [job.to_dict() for job in self.jobs.values()]
            }
            with open(self.storage_path, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving jobs: {e}")
    
    def create_job(self,
                   job_type: str,
                   source: str,
                   title: Optional[str] = None,
                   format: str = "auto",
                   engine: str = "gtts",
                   callback_url: Optional[str] = None,
                   metadata: Optional[Dict[str, Any]] = None) -> Job:
        """Create a new job.
        
        Args:
            job_type: Type of job (url, text, file)
            source: Source URL, text, or file path
            title: Optional custom title
            format: Input format
            engine: TTS engine
            callback_url: Optional callback URL
            metadata: Additional metadata
            
        Returns:
            Created job
        """
        job_id = str(uuid.uuid4())
        job = Job(
            job_id=job_id,
            job_type=job_type,
            source=source,
            title=title,
            format=format,
            engine=engine,
            callback_url=callback_url,
            metadata=metadata
        )
        
        self.jobs[job_id] = job
        self._save()
        logger.info(f"Created job {job_id} ({job_type})")
        
        return job
    
    def get_job(self, job_id: str) -> Optional[Job]:
        """Get a job by ID."""
        return self.jobs.get(job_id)
    
    def update_job(self, job: Job):
        """Update a job."""
        self.jobs[job.job_id] = job
        self._save()
    
    def get_pending_jobs(self) -> List[Job]:
        """Get all pending jobs."""
        return [job for job in self.jobs.values() if job.status == JobStatus.PENDING]
    
    def get_jobs_by_status(self, status: JobStatus) -> List[Job]:
        """Get jobs by status."""
        return [job for job in self.jobs.values() if job.status == status]
    
    def list_jobs(self, 
                  status: Optional[JobStatus] = None,
                  limit: int = 100,
                  offset: int = 0) -> List[Job]:
        """List jobs with optional filtering.
        
        Args:
            status: Filter by status
            limit: Maximum number of jobs to return
            offset: Offset for pagination
            
        Returns:
            List of jobs
        """
        jobs = list(self.jobs.values())
        
        if status:
            jobs = [j for j in jobs if j.status == status]
        
        # Sort by created_at descending
        jobs.sort(key=lambda x: x.created_at, reverse=True)
        
        return jobs[offset:offset + limit]
    
    def cancel_job(self, job_id: str) -> bool:
        """Cancel a job.
        
        Args:
            job_id: Job ID to cancel
            
        Returns:
            True if cancelled, False if not found or not cancellable
        """
        job = self.get_job(job_id)
        if not job:
            return False
        
        if job.status in [JobStatus.PENDING, JobStatus.RUNNING]:
            job.status = JobStatus.CANCELLED
            job.completed_at = datetime.utcnow().isoformat()
            self.update_job(job)
            logger.info(f"Cancelled job {job_id}")
            return True
        
        return False
    
    def cleanup_old_jobs(self, days: int = 7):
        """Remove completed/failed jobs older than specified days.
        
        Args:
            days: Number of days to keep
        """
        from datetime import timedelta
        
        cutoff = datetime.utcnow() - timedelta(days=days)
        cutoff_iso = cutoff.isoformat()
        
        jobs_to_remove = []
        for job_id, job in self.jobs.items():
            if job.status in [JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED]:
                if job.completed_at and job.completed_at < cutoff_iso:
                    jobs_to_remove.append(job_id)
        
        for job_id in jobs_to_remove:
            del self.jobs[job_id]
        
        if jobs_to_remove:
            self._save()
            logger.info(f"Cleaned up {len(jobs_to_remove)} old job(s)")
