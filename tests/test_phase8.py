#!/usr/bin/env python3
"""
Comprehensive testing script for Phase 8 features.
Tests file watcher, webhooks, job queue, and RSS feeds.
"""

import sys
import os
import time
import json
import tempfile
import shutil
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from textreader.core.watcher import FileWatcher, WatcherManager
from textreader.core.jobs import JobQueue, JobProcessor, APIKeyManager
from textreader.core.feeds import FeedManager, FeedMonitor
from textreader.config.manager import Config

class TestResults:
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.tests = []
    
    def record(self, name, passed, message=""):
        self.tests.append({
            'name': name,
            'passed': passed,
            'message': message
        })
        if passed:
            self.passed += 1
            print(f"✓ {name}")
        else:
            self.failed += 1
            print(f"✗ {name}: {message}")
    
    def summary(self):
        total = self.passed + self.failed
        print(f"\n{'='*60}")
        print(f"Test Results: {self.passed}/{total} passed")
        print(f"{'='*60}")
        if self.failed > 0:
            print("\nFailed tests:")
            for test in self.tests:
                if not test['passed']:
                    print(f"  ✗ {test['name']}: {test['message']}")
        return self.failed == 0


def test_file_watcher(results):
    """Test file watcher functionality."""
    print("\n=== Testing File Watcher ===\n")
    
    # Create temporary directory
    test_dir = tempfile.mkdtemp()
    processed_dir = tempfile.mkdtemp()
    
    try:
        # Test 1: Initialize FileWatcher (correct parameters)
        try:
            from textreader.core.watcher.file_watcher import ConversionHandler
            processed_files = set()
            handler = ConversionHandler(
                allowed_extensions={'.txt', '.md'},
                conversion_callback=lambda p: None,
                processed_files=processed_files,
                debounce_seconds=2.0
            )
            results.record("FileWatcher (ConversionHandler) initialization", True)
        except Exception as e:
            results.record("FileWatcher (ConversionHandler) initialization", False, str(e))
            return
        
        # Test 2: File type filtering
        try:
            # Create actual files for testing
            txt_file = Path(test_dir) / "test.txt"
            md_file = Path(test_dir) / "test.md"
            jpg_file = Path(test_dir) / "test.jpg"
            
            # Write some content so files aren't too small
            txt_file.write_text("This is test content " * 20)
            md_file.write_text("# Test Markdown " * 20)
            jpg_file.write_text("fake jpg content " * 20)
            
            txt_result = handler.should_process(txt_file)
            md_result = handler.should_process(md_file)
            jpg_result = handler.should_process(jpg_file)
            
            assert txt_result, f".txt file should be processed, got {txt_result}"
            assert md_result, f".md file should be processed, got {md_result}"
            assert not jpg_result, f".jpg file should NOT be processed, got {jpg_result}"
            results.record("File type filtering", True)
        except AssertionError as e:
            results.record("File type filtering", False, str(e))
        except Exception as e:
            results.record("File type filtering", False, str(e))
        
        # Test 3: WatcherManager initialization
        try:
            config = Config()
            from textreader.core.library import LibraryStorage
            lib_path = Path(tempfile.mktemp(suffix='.json'))
            library = LibraryStorage(lib_path)
            manager = WatcherManager(
                config=config.config,
                library=library
            )
            results.record("WatcherManager initialization", True)
        except Exception as e:
            results.record("WatcherManager initialization", False, str(e))
        
    finally:
        # Cleanup
        shutil.rmtree(test_dir, ignore_errors=True)
        shutil.rmtree(processed_dir, ignore_errors=True)


def test_job_queue(results):
    """Test job queue and processor."""
    print("\n=== Testing Job Queue & Webhooks ===\n")
    
    # Create temporary files
    jobs_file = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
    jobs_file.close()
    
    try:
        # Test 1: JobQueue initialization
        try:
            queue = JobQueue(jobs_file.name)
            results.record("JobQueue initialization", True)
        except Exception as e:
            results.record("JobQueue initialization", False, str(e))
            return
        
        # Test 2: Create job
        try:
            job = queue.create_job(
                job_type='url',
                source='https://example.com',
                title='Test Article',
                engine='gtts'
            )
            assert job is not None
            job_id = job.job_id
            results.record("Job creation", True)
        except Exception as e:
            results.record("Job creation", False, str(e))
            job_id = None
            return
        
        # Test 3: Get job
        try:
            job = queue.get_job(job_id)
            assert job is not None, f"Job not found: {job_id}"
            assert job.job_id == job_id
            from textreader.core.jobs.queue import JobStatus
            assert job.status == JobStatus.PENDING
            results.record("Job retrieval", True)
        except Exception as e:
            results.record("Job retrieval", False, str(e))
            job_id = None  # Mark as failed for later tests
        
        # Test 4: Update job
        try:
            if job_id:
                job = queue.get_job(job_id)
                from textreader.core.jobs.queue import JobStatus
                job.status = JobStatus.RUNNING
                job.progress = 50
                queue.update_job(job)
                updated_job = queue.get_job(job_id)
                assert updated_job.status == JobStatus.RUNNING
                assert updated_job.progress == 50
                results.record("Job status update", True)
            else:
                results.record("Job status update", False, "Previous test failed")
        except Exception as e:
            results.record("Job status update", False, str(e))
        
        # Test 5: List jobs
        try:
            jobs = queue.list_jobs()
            assert len(jobs) >= 1
            assert any(j.job_id == job_id for j in jobs) if job_id else True
            results.record("Job listing", True)
        except Exception as e:
            results.record("Job listing", False, str(e))
        
        # Test 6: Job persistence
        try:
            # Create new queue instance with same file
            from textreader.core.jobs.queue import JobQueue as JQ
            queue2 = JQ(jobs_file.name)
            if job_id:
                job = queue2.get_job(job_id)
                assert job is not None
                results.record("Job persistence", True)
            else:
                results.record("Job persistence", False, "No job to check")
        except Exception as e:
            results.record("Job persistence", False, str(e))
        
        # Test 7: Cancel job
        try:
            if job_id:
                success = queue.cancel_job(job_id)
                assert success, "Job cancellation returned False"
                cancelled_job = queue.get_job(job_id)
                from textreader.core.jobs.queue import JobStatus
                assert cancelled_job.status == JobStatus.CANCELLED
                results.record("Job cancellation", True)
            else:
                results.record("Job cancellation", False, "No job to cancel")
        except Exception as e:
            results.record("Job cancellation", False, str(e))
        
    finally:
        # Cleanup
        try:
            os.unlink(jobs_file.name)
        except:
            pass


def test_api_keys(results):
    """Test API key management."""
    print("\n=== Testing API Keys ===\n")
    
    # Create temporary file
    keys_file = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
    keys_file.close()
    
    try:
        # Test 1: APIKeyManager initialization
        try:
            key_manager = APIKeyManager(keys_file.name)
            results.record("APIKeyManager initialization", True)
        except Exception as e:
            results.record("APIKeyManager initialization", False, str(e))
            return
        
        # Test 2: Create API key
        try:
            raw_key, api_key = key_manager.create_key("Test Key")
            key_id = api_key.key_id
            assert key_id is not None
            assert raw_key.startswith('tr_')
            results.record("API key creation", True)
        except Exception as e:
            results.record("API key creation", False, str(e))
            return
        
        # Test 3: Validate API key
        try:
            is_valid = key_manager.validate_key(raw_key)
            assert is_valid
            results.record("API key validation (valid)", True)
        except Exception as e:
            results.record("API key validation (valid)", False, str(e))
        
        # Test 4: Invalid key validation
        try:
            is_valid = key_manager.validate_key("invalid_key")
            assert not is_valid
            results.record("API key validation (invalid)", True)
        except Exception as e:
            results.record("API key validation (invalid)", False, str(e))
        
        # Test 5: List keys
        try:
            keys = key_manager.list_keys()
            assert len(keys) == 1
            assert keys[0].key_id == key_id
            results.record("API key listing", True)
        except Exception as e:
            results.record("API key listing", False, str(e))
        
        # Test 6: Revoke key
        try:
            key_manager.revoke_key(key_id)
            is_valid = key_manager.validate_key(raw_key)
            assert not is_valid
            results.record("API key revocation", True)
        except Exception as e:
            results.record("API key revocation", False, str(e))
        
    finally:
        # Cleanup
        try:
            os.unlink(keys_file.name)
        except:
            pass


def test_rss_feeds(results):
    """Test RSS feed management."""
    print("\n=== Testing RSS Feed Monitor ===\n")
    
    # Create temporary file
    feeds_file = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
    feeds_file.close()
    
    try:
        # Test 1: FeedManager initialization
        try:
            feed_manager = FeedManager(feeds_file.name)
            results.record("FeedManager initialization", True)
        except Exception as e:
            results.record("FeedManager initialization", False, str(e))
            return
        
        # Test 2: Add feed
        try:
            feed = feed_manager.add_feed(
                url='https://hnrss.org/newest',
                title='Hacker News',
                tags=['tech', 'news']
            )
            assert feed is not None
            assert feed.title == 'Hacker News'
            results.record("Feed addition", True)
        except Exception as e:
            results.record("Feed addition", False, str(e))
            return
        
        # Test 3: List feeds
        try:
            feeds = feed_manager.list_feeds()
            assert len(feeds) == 1
            assert feeds[0].title == 'Hacker News'
            results.record("Feed listing", True)
        except Exception as e:
            results.record("Feed listing", False, str(e))
        
        # Test 4: Get feed
        try:
            retrieved_feed = feed_manager.get_feed(feed.feed_id)
            assert retrieved_feed is not None
            assert retrieved_feed.feed_id == feed.feed_id
            results.record("Feed retrieval", True)
        except Exception as e:
            results.record("Feed retrieval", False, str(e))
        
        # Test 5: Update feed
        try:
            feed_manager.update_feed(feed.feed_id, enabled=False)
            updated_feed = feed_manager.get_feed(feed.feed_id)
            assert not updated_feed.enabled
            results.record("Feed update", True)
        except Exception as e:
            results.record("Feed update", False, str(e))
        
        # Test 6: FeedMonitor initialization
        try:
            monitor = FeedMonitor(feed_manager)
            results.record("FeedMonitor initialization", True)
        except Exception as e:
            results.record("FeedMonitor initialization", False, str(e))
            return
        
        # Test 7: Feed validation
        try:
            validation = monitor.check_feed_validity('https://hnrss.org/newest')
            assert validation['valid']
            assert 'title' in validation
            results.record("Feed validation (valid)", True)
        except Exception as e:
            results.record("Feed validation (valid)", False, str(e))
        
        # Test 8: Invalid feed validation
        try:
            validation = monitor.check_feed_validity('https://example.com/notafeed')
            assert not validation['valid']
            results.record("Feed validation (invalid)", True)
        except Exception as e:
            results.record("Feed validation (invalid)", False, str(e))
        
        # Test 9: Feed stats
        try:
            stats = feed_manager.get_stats()
            assert stats['total_feeds'] == 1
            assert stats['enabled'] == 0  # We disabled it
            assert stats['disabled'] == 1
            results.record("Feed statistics", True)
        except Exception as e:
            results.record("Feed statistics", False, str(e))
        
        # Test 10: Remove feed
        try:
            success = feed_manager.remove_feed(feed.feed_id)
            assert success
            feeds = feed_manager.list_feeds()
            assert len(feeds) == 0
            results.record("Feed removal", True)
        except Exception as e:
            results.record("Feed removal", False, str(e))
        
    finally:
        # Cleanup
        try:
            os.unlink(feeds_file.name)
        except:
            pass


def main():
    """Run all tests."""
    print("="*60)
    print("TextReader Phase 8 Comprehensive Testing")
    print("="*60)
    
    results = TestResults()
    
    # Run test suites
    test_file_watcher(results)
    test_job_queue(results)
    test_api_keys(results)
    test_rss_feeds(results)
    
    # Print summary
    success = results.summary()
    
    return 0 if success else 1


if __name__ == '__main__':
    sys.exit(main())
