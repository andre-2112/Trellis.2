# TRELLIS 2 S3 Integration Addendum - Async Upload Architecture

**Version:** 3.0  
**Date:** 2025-12-28  
**Status:** Production Ready - Async S3 Uploads

---

## Overview

Version 3.0 introduces **non-blocking S3 uploads** to dramatically improve response times. Instead of waiting for S3 uploads to complete, the handler:

1. ✅ **Returns results immediately** with local file paths
2. ✅ **Forks async S3 upload** in background thread pool
3. ✅ **Tracks upload status** separately from inference
4. ✅ **Retries failed uploads** with exponential backoff
5. ✅ **Periodic cleanup** of stale local files after successful upload

**Performance Impact:**
- **V2.0**: Sync inference + S3 upload = 25s + 3s = **28s total**
- **V3.0**: Sync inference = **25s total** (S3 upload happens in background)

---

## Architecture V3.0 - Async Upload Pipeline

```
┌─────────────────────────────────────────────────────────────────┐
│                   HuggingFace Inference Endpoint                 │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │           Inference Pipeline (Main Thread)               │  │
│  │  1. Validate inputs                                      │  │
│  │  2. Run TRELLIS 2 inference                             │  │
│  │  3. Export to GLB (local storage)                       │  │
│  │  4. Return response IMMEDIATELY ← Fast!                 │  │
│  └──────────────────────────────────────────────────────────┘  │
│                           │                                      │
│                           │ (Non-blocking fork)                 │
│                           ▼                                      │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │           Upload Queue (Background Threads)              │  │
│  │  • Thread pool (configurable workers)                   │  │
│  │  • Priority queue (sync=high, async=normal)             │  │
│  │  • Upload status tracking                               │  │
│  │  • Exponential backoff on failures                      │  │
│  └──────────────────────────────────────────────────────────┘  │
│                           │                                      │
│                           ▼                                      │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │           Failed Upload Tracker                          │  │
│  │  • Failed uploads logged to disk                        │  │
│  │  • Retry attempts tracked                               │  │
│  │  • Max retries configurable                             │  │
│  └──────────────────────────────────────────────────────────┘  │
│                           │                                      │
│                           ▼                                      │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │           Periodic Retry Worker                          │  │
│  │  • Runs every N minutes (configurable)                  │  │
│  │  • Attempts to re-upload failed items                   │  │
│  │  • Cleans up after max retries exceeded                │  │
│  └──────────────────────────────────────────────────────────┘  │
│                           │                                      │
│                           ▼                                      │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │           Local File Cleanup Worker                      │  │
│  │  • Deletes local files after successful S3 upload       │  │
│  │  • Configurable retention (default: 1 hour)             │  │
│  │  • Keeps files if upload pending/failed                 │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                   │
└───────────────────────────┬───────────────────────────────────────┘
                            │
                            ▼
        ┌───────────────────────────────────────┐
        │          Amazon S3 Bucket              │
        ├───────────────────────────────────────┤
        │  outputs/{job_id}/                    │
        │    ├── output.glb                     │
        │    ├── output.ply                     │
        │    └── metadata.json                  │
        │                                        │
        │  Lifecycle: 30 days retention         │
        └───────────────────────────────────────┘
```

---

## Upload Status States

### Status Lifecycle

```
pending → uploading → completed
              │
              └─→ failed → retrying → completed
                              │
                              └─→ failed (max retries)
```

**Status Definitions:**
- `pending`: Queued for upload, not started yet
- `uploading`: Currently uploading to S3
- `completed`: Successfully uploaded to S3
- `failed`: Upload failed, will be retried
- `retrying`: Retry in progress
- `failed_permanent`: Max retries exceeded, manual intervention needed

---

## Enhanced Response Structure V3.0

### Sync Inference Response

```json
{
  "glb_local_path": "/tmp/outputs/abc123/output.glb",
  "glb_filename": "output.glb",
  "mesh_vertices": 45678,
  "mesh_faces": 89234,
  "file_size_mb": 34.2,
  "inference_time": 17.3,
  "export_time": 7.2,
  "total_time": 24.5,
  "storage": {
    "local_available": true,
    "s3_enabled": true,
    "s3_status": "pending",
    "s3_upload_id": "upload_xyz789",
    "estimated_upload_time": 3.0
  },
  "input_mode": "rgb+mask",
  "resolution": "1024",
  "timestamp": "2025-12-28T22:31:15Z"
}
```

### Check S3 Upload Status

**Request:**
```json
{
  "operation": "upload_status",
  "upload_id": "upload_xyz789"
}
```

**Response (Uploading):**
```json
{
  "upload_id": "upload_xyz789",
  "status": "uploading",
  "progress": 0.65,
  "bytes_uploaded": 22000000,
  "bytes_total": 34000000,
  "started_at": "2025-12-28T22:31:20Z",
  "estimated_completion": "2025-12-28T22:31:23Z"
}
```

**Response (Completed):**
```json
{
  "upload_id": "upload_xyz789",
  "status": "completed",
  "s3_url": "s3://trellis2-storage/outputs/abc123/output.glb",
  "download_url": "https://trellis2-storage.s3.amazonaws.com/...?X-Amz-...",
  "upload_time": 2.8,
  "completed_at": "2025-12-28T22:31:23Z"
}
```

**Response (Failed):**
```json
{
  "upload_id": "upload_xyz789",
  "status": "failed",
  "error": "ConnectionError: Connection timeout",
  "retry_count": 2,
  "max_retries": 5,
  "next_retry_at": "2025-12-28T22:35:00Z",
  "failed_at": "2025-12-28T22:31:25Z"
}
```

---

## Implementation: Upload Queue

### UploadTask Class

```python
from dataclasses import dataclass
from enum import Enum
from datetime import datetime, timedelta
from typing import Optional

class UploadStatus(Enum):
    PENDING = "pending"
    UPLOADING = "uploading"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"
    FAILED_PERMANENT = "failed_permanent"

@dataclass
class UploadTask:
    """Represents a single S3 upload task"""
    upload_id: str
    job_id: str
    local_path: str
    s3_key: str
    priority: int  # 1=high (sync), 2=normal (async)
    status: UploadStatus = UploadStatus.PENDING
    created_at: datetime = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    retry_count: int = 0
    max_retries: int = 5
    error: Optional[str] = None
    bytes_uploaded: int = 0
    bytes_total: int = 0
    s3_url: Optional[str] = None
    download_url: Optional[str] = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.utcnow()
    
    def to_dict(self) -> dict:
        """Serialize to dict for status endpoint"""
        return {
            "upload_id": self.upload_id,
            "status": self.status.value,
            "progress": self.bytes_uploaded / self.bytes_total if self.bytes_total > 0 else 0,
            "bytes_uploaded": self.bytes_uploaded,
            "bytes_total": self.bytes_total,
            "retry_count": self.retry_count,
            "max_retries": self.max_retries,
            "error": self.error,
            "s3_url": self.s3_url,
            "download_url": self.download_url,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }
```

### AsyncUploadQueue Class

```python
import queue
from threading import Thread, Lock
import time

class AsyncUploadQueue:
    """
    Manages async S3 uploads with priority queue and retry logic
    """
    
    def __init__(self, s3_storage, num_workers: int = 2, max_retries: int = 5):
        self.s3_storage = s3_storage
        self.num_workers = num_workers
        self.max_retries = max_retries
        
        # Priority queue (lower number = higher priority)
        self.upload_queue = queue.PriorityQueue()
        
        # Track all uploads
        self.uploads: Dict[str, UploadTask] = {}
        self.uploads_lock = Lock()
        
        # Worker threads
        self.workers: List[Thread] = []
        self.is_running = False
        
        # Failed uploads for retry
        self.failed_uploads_file = "/tmp/failed_uploads.json"
        
    def start_workers(self):
        """Start upload worker threads"""
        if self.is_running:
            return
            
        self.is_running = True
        
        for i in range(self.num_workers):
            worker = Thread(
                target=self._upload_worker,
                daemon=True,
                name=f"UploadWorker-{i}"
            )
            worker.start()
            self.workers.append(worker)
            
        logger.info(f"✅ Started {self.num_workers} upload worker(s)")
        
        # Start periodic retry worker
        retry_worker = Thread(
            target=self._retry_worker,
            daemon=True,
            name="RetryWorker"
        )
        retry_worker.start()
        logger.info("✅ Started retry worker")
        
    def submit_upload(
        self,
        job_id: str,
        local_path: str,
        s3_key: str,
        priority: int = 2
    ) -> str:
        """
        Submit file for async upload
        
        Args:
            job_id: Job ID
            local_path: Local file path
            s3_key: S3 object key
            priority: 1=high (sync), 2=normal (async)
            
        Returns:
            upload_id: Unique upload task ID
        """
        upload_id = f"upload_{uuid.uuid4().hex[:12]}"
        
        # Get file size
        bytes_total = os.path.getsize(local_path)
        
        # Create upload task
        task = UploadTask(
            upload_id=upload_id,
            job_id=job_id,
            local_path=local_path,
            s3_key=s3_key,
            priority=priority,
            bytes_total=bytes_total,
            max_retries=self.max_retries
        )
        
        with self.uploads_lock:
            self.uploads[upload_id] = task
        
        # Submit to queue (priority, task)
        self.upload_queue.put((priority, task))
        
        logger.info(f"📤 Upload queued: {upload_id} (priority={priority})")
        
        return upload_id
        
    def get_upload_status(self, upload_id: str) -> Optional[dict]:
        """Get upload status"""
        with self.uploads_lock:
            task = self.uploads.get(upload_id)
            return task.to_dict() if task else None
            
    def _upload_worker(self):
        """Worker thread that processes uploads"""
        logger.info(f"🔧 Upload worker {Thread.current_thread().name} started")
        
        while self.is_running:
            try:
                # Get task from queue (with timeout)
                priority, task = self.upload_queue.get(timeout=1.0)
                self._process_upload(task)
                self.upload_queue.task_done()
            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"❌ Upload worker error: {e}")
                logger.error(traceback.format_exc())
                
    def _process_upload(self, task: UploadTask):
        """Process a single upload task"""
        logger.info("="*60)
        logger.info(f"📤 Processing upload {task.upload_id}")
        logger.info(f"   File: {task.local_path}")
        logger.info(f"   S3 Key: {task.s3_key}")
        logger.info("="*60)
        
        task.status = UploadStatus.UPLOADING
        task.started_at = datetime.utcnow()
        
        try:
            # Upload to S3 with progress callback
            def progress_callback(bytes_uploaded):
                task.bytes_uploaded = bytes_uploaded
                
            # Perform upload
            s3_url = self.s3_storage.upload_file_with_progress(
                task.local_path,
                task.s3_key,
                callback=progress_callback
            )
            
            # Generate presigned URL
            download_url = self.s3_storage.generate_presigned_url(
                task.s3_key,
                expiration=86400  # 24 hours
            )
            
            task.status = UploadStatus.COMPLETED
            task.s3_url = s3_url
            task.download_url = download_url
            task.completed_at = datetime.utcnow()
            
            upload_time = (task.completed_at - task.started_at).total_seconds()
            
            logger.info("="*60)
            logger.info(f"✅ Upload completed: {task.upload_id}")
            logger.info(f"   Time: {upload_time:.2f}s")
            logger.info(f"   Size: {task.bytes_total / 1e6:.2f} MB")
            logger.info(f"   S3: {s3_url}")
            logger.info("="*60)
            
            # Schedule local file cleanup (after 1 hour)
            self._schedule_cleanup(task.local_path, delay=3600)
            
        except Exception as e:
            task.status = UploadStatus.FAILED
            task.error = str(e)
            task.retry_count += 1
            
            logger.error("="*60)
            logger.error(f"❌ Upload failed: {task.upload_id}")
            logger.error(f"   Error: {str(e)}")
            logger.error(f"   Retry: {task.retry_count}/{task.max_retries}")
            logger.error("="*60)
            
            # Save to failed uploads for retry
            self._save_failed_upload(task)
            
            # If not max retries, requeue with exponential backoff
            if task.retry_count < task.max_retries:
                delay = min(300, 10 * (2 ** task.retry_count))  # Max 5 min
                logger.info(f"⏰ Will retry in {delay}s")
                
                # Schedule retry
                def retry():
                    time.sleep(delay)
                    task.status = UploadStatus.RETRYING
                    self.upload_queue.put((task.priority, task))
                    
                Thread(target=retry, daemon=True).start()
            else:
                task.status = UploadStatus.FAILED_PERMANENT
                logger.error(f"❌ Max retries exceeded for {task.upload_id}")
                
    def _retry_worker(self):
        """Periodic worker that retries failed uploads"""
        logger.info("🔧 Retry worker started")
        
        while self.is_running:
            try:
                time.sleep(300)  # Check every 5 minutes
                
                failed_tasks = self._load_failed_uploads()
                if not failed_tasks:
                    continue
                    
                logger.info(f"🔄 Retrying {len(failed_tasks)} failed upload(s)")
                
                for task in failed_tasks:
                    if task.retry_count < task.max_retries:
                        task.status = UploadStatus.RETRYING
                        self.upload_queue.put((task.priority, task))
                    else:
                        logger.warning(f"⚠️  Skipping {task.upload_id}: max retries")
                        
            except Exception as e:
                logger.error(f"❌ Retry worker error: {e}")
                
    def _save_failed_upload(self, task: UploadTask):
        """Save failed upload to JSON for retry"""
        try:
            failed_uploads = []
            
            # Load existing
            if os.path.exists(self.failed_uploads_file):
                with open(self.failed_uploads_file, 'r') as f:
                    failed_uploads = json.load(f)
            
            # Add this task
            failed_uploads.append({
                "upload_id": task.upload_id,
                "job_id": task.job_id,
                "local_path": task.local_path,
                "s3_key": task.s3_key,
                "priority": task.priority,
                "retry_count": task.retry_count,
                "max_retries": task.max_retries,
                "error": task.error,
                "created_at": task.created_at.isoformat(),
                "failed_at": datetime.utcnow().isoformat()
            })
            
            # Save
            with open(self.failed_uploads_file, 'w') as f:
                json.dump(failed_uploads, f, indent=2)
                
        except Exception as e:
            logger.error(f"❌ Failed to save failed upload: {e}")
            
    def _load_failed_uploads(self) -> List[UploadTask]:
        """Load failed uploads from JSON"""
        try:
            if not os.path.exists(self.failed_uploads_file):
                return []
                
            with open(self.failed_uploads_file, 'r') as f:
                data = json.load(f)
            
            # Convert to UploadTask objects
            tasks = []
            for item in data:
                task = UploadTask(
                    upload_id=item["upload_id"],
                    job_id=item["job_id"],
                    local_path=item["local_path"],
                    s3_key=item["s3_key"],
                    priority=item["priority"],
                    retry_count=item["retry_count"],
                    max_retries=item["max_retries"],
                    status=UploadStatus.FAILED
                )
                tasks.append(task)
            
            # Clear file after loading
            os.remove(self.failed_uploads_file)
            
            return tasks
            
        except Exception as e:
            logger.error(f"❌ Failed to load failed uploads: {e}")
            return []
            
    def _schedule_cleanup(self, local_path: str, delay: int):
        """Schedule local file deletion after delay"""
        def cleanup():
            time.sleep(delay)
            try:
                if os.path.exists(local_path):
                    os.remove(local_path)
                    logger.info(f"🧹 Cleaned up local file: {local_path}")
            except Exception as e:
                logger.warning(f"⚠️  Cleanup failed: {e}")
                
        Thread(target=cleanup, daemon=True).start()
```

---

## Enhanced S3Storage Class with Progress

```python
class S3Storage:
    """S3 storage with progress tracking for large uploads"""
    
    def upload_file_with_progress(
        self,
        local_path: str,
        s3_key: str,
        callback=None
    ) -> str:
        """
        Upload file to S3 with progress callback
        
        Args:
            local_path: Local file path
            s3_key: S3 object key
            callback: Function(bytes_uploaded) called during upload
            
        Returns:
            S3 URL
        """
        try:
            file_size = os.path.getsize(local_path)
            
            # Determine content type
            content_type = self._get_content_type(s3_key)
            
            # For large files, use multipart upload
            if file_size > 5 * 1024 * 1024:  # > 5 MB
                return self._multipart_upload(
                    local_path,
                    s3_key,
                    content_type,
                    callback
                )
            else:
                # Simple upload for small files
                with open(local_path, 'rb') as f:
                    self.s3_client.put_object(
                        Bucket=self.bucket_name,
                        Key=s3_key,
                        Body=f,
                        ContentType=content_type
                    )
                    
                if callback:
                    callback(file_size)
                    
                return f"s3://{self.bucket_name}/{s3_key}"
                
        except Exception as e:
            logger.error(f"❌ S3 upload failed: {e}")
            raise
            
    def _multipart_upload(
        self,
        local_path: str,
        s3_key: str,
        content_type: str,
        callback=None
    ) -> str:
        """Multipart upload for large files with progress"""
        # Initiate multipart upload
        response = self.s3_client.create_multipart_upload(
            Bucket=self.bucket_name,
            Key=s3_key,
            ContentType=content_type
        )
        upload_id = response['UploadId']
        
        try:
            file_size = os.path.getsize(local_path)
            part_size = 10 * 1024 * 1024  # 10 MB parts
            parts = []
            bytes_uploaded = 0
            
            with open(local_path, 'rb') as f:
                part_number = 1
                
                while True:
                    data = f.read(part_size)
                    if not data:
                        break
                        
                    # Upload part
                    part_response = self.s3_client.upload_part(
                        Bucket=self.bucket_name,
                        Key=s3_key,
                        PartNumber=part_number,
                        UploadId=upload_id,
                        Body=data
                    )
                    
                    parts.append({
                        'PartNumber': part_number,
                        'ETag': part_response['ETag']
                    })
                    
                    bytes_uploaded += len(data)
                    
                    # Progress callback
                    if callback:
                        callback(bytes_uploaded)
                    
                    part_number += 1
            
            # Complete multipart upload
            self.s3_client.complete_multipart_upload(
                Bucket=self.bucket_name,
                Key=s3_key,
                UploadId=upload_id,
                MultipartUpload={'Parts': parts}
            )
            
            return f"s3://{self.bucket_name}/{s3_key}"
            
        except Exception as e:
            # Abort multipart upload on error
            self.s3_client.abort_multipart_upload(
                Bucket=self.bucket_name,
                Key=s3_key,
                UploadId=upload_id
            )
            raise
            
    def _get_content_type(self, s3_key: str) -> str:
        """Determine content type from file extension"""
        ext_map = {
            '.glb': 'model/gltf-binary',
            '.ply': 'application/ply',
            '.obj': 'model/obj',
            '.vxz': 'application/octet-stream',
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg'
        }
        
        ext = os.path.splitext(s3_key)[1].lower()
        return ext_map.get(ext, 'application/octet-stream')
```

---

## Configuration Parameters

### Environment Variables

```bash
# Required for S3
S3_BUCKET_NAME=trellis2-storage
AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE
AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG
AWS_REGION=us-east-1

# Upload queue configuration
S3_UPLOAD_WORKERS=2              # Number of parallel upload workers
S3_MAX_RETRIES=5                 # Max retry attempts for failed uploads
S3_RETRY_INTERVAL=300            # Retry check interval (seconds)
S3_LOCAL_CLEANUP_DELAY=3600      # Delete local files after N seconds
S3_MULTIPART_THRESHOLD=5242880   # Use multipart for files > 5MB
```

---

## API Changes for V3.0

### New Endpoint: upload_status

**Request:**
```json
{
  "operation": "upload_status",
  "upload_id": "upload_abc123xyz"
}
```

**Response:**
```json
{
  "upload_id": "upload_abc123xyz",
  "status": "completed",
  "s3_url": "s3://trellis2-storage/outputs/job123/output.glb",
  "download_url": "https://...",
  "upload_time": 2.8,
  "completed_at": "2025-12-28T22:31:23Z"
}
```

### Enhanced Job Status

Job status now includes upload information:

```json
{
  "job_id": "job123",
  "status": "completed",
  "result": {
    "glb_local_path": "/tmp/outputs/job123/output.glb",
    "inference_time": 17.3
  },
  "uploads": {
    "glb": {
      "upload_id": "upload_abc123",
      "status": "completed",
      "s3_url": "s3://...",
      "download_url": "https://..."
    }
  }
}
```

---

## Testing Async Upload Architecture

### Test 1: Verify Immediate Response

```python
import time

# Start timer
start = time.time()

# Send sync request
response = requests.post(
    ENDPOINT_URL,
    headers={"Authorization": f"Bearer {HF_TOKEN}"},
    json={
        "operation": "sync",
        "inputs": {"image": base64_data, "mode": "rgba"},
        "parameters": {"resolution": "1024"}
    }
)

# Measure response time
response_time = time.time() - start

result = response.json()

# Verify fast response (should NOT wait for S3)
assert response_time < 30, f"Too slow: {response_time}s"
assert "storage" in result
assert result["storage"]["s3_status"] == "pending"

upload_id = result["storage"]["s3_upload_id"]
print(f"✅ Response time: {response_time:.2f}s (fast!)")
print(f"📤 Upload ID: {upload_id}")
```

### Test 2: Check Upload Progress

```python
# Wait a bit, then check upload status
time.sleep(2)

status_response = requests.post(
    ENDPOINT_URL,
    headers={"Authorization": f"Bearer {HF_TOKEN}"},
    json={
        "operation": "upload_status",
        "upload_id": upload_id
    }
)

status = status_response.json()
print(f"Upload status: {status['status']}")
print(f"Progress: {status.get('progress', 0):.1%}")
```

### Test 3: Wait for Upload Completion

```python
# Poll until complete
max_wait = 60
waited = 0

while waited < max_wait:
    status_response = requests.post(
        ENDPOINT_URL,
        json={"operation": "upload_status", "upload_id": upload_id}
    )
    
    status = status_response.json()
    
    if status["status"] == "completed":
        print(f"✅ Upload completed!")
        print(f"   S3 URL: {status['s3_url']}")
        print(f"   Download: {status['download_url'][:80]}...")
        break
    elif status["status"] in ["failed", "failed_permanent"]:
        print(f"❌ Upload failed: {status.get('error')}")
        break
        
    time.sleep(2)
    waited += 2
```

---

## Monitoring & Observability

### Key Metrics to Track

```python
# Endpoint metrics
metrics = {
    "inference_avg_time": 17.3,      # Average inference time
    "upload_avg_time": 2.8,          # Average S3 upload time
    "response_time": 25.1,           # Total response time (no S3 wait!)
    
    "upload_queue_size": 3,          # Current queue depth
    "upload_success_rate": 0.98,     # Upload success rate
    "upload_retry_rate": 0.05,       # Retry rate
    
    "failed_uploads_count": 2,       # Permanent failures
    "local_files_pending": 5,        # Files awaiting upload
}
```

### CloudWatch Log Queries

```
# Failed uploads
fields @timestamp, upload_id, error
| filter status = "failed"
| sort @timestamp desc

# Slow uploads (>10s)
fields @timestamp, upload_id, upload_time
| filter upload_time > 10
| stats avg(upload_time), max(upload_time)

# Upload queue depth over time
fields @timestamp, queue_size
| stats avg(queue_size) by bin(5m)
```

---

## Performance Comparison

### V2.0 (Blocking S3 Upload)

```
User Request → Inference (25s) → S3 Upload (3s) → Response
Total: 28s
```

### V3.0 (Async S3 Upload)

```
User Request → Inference (25s) → Response (immediate)
                                   ↓
                                   S3 Upload (3s, background)
Total User Wait: 25s (11% faster!)
```

**For 1000 requests:**
- V2.0: 28,000s total user wait time
- V3.0: 25,000s total user wait time
- **Savings: 3,000s (50 minutes)**

---

## Migration from V2.0 to V3.0

### Step 1: Update Handler

Add async upload queue initialization:

```python
class EndpointHandler:
    def __init__(self, path: str = ""):
        # ... existing initialization ...
        
        # Initialize async upload queue (NEW in V3.0)
        if self.s3_storage:
            self.upload_queue = AsyncUploadQueue(
                s3_storage=self.s3_storage,
                num_workers=int(os.environ.get("S3_UPLOAD_WORKERS", "2")),
                max_retries=int(os.environ.get("S3_MAX_RETRIES", "5"))
            )
            self.upload_queue.start_workers()
            logger.info("✅ Async upload queue initialized")
```

### Step 2: Modify Response Handler

Change from blocking to async upload:

```python
# V2.0 (blocking)
storage_result = self._save_output_to_s3(glb_path, job_id, filename)
return {"download_url": storage_result["download_url"]}

# V3.0 (async)
upload_id = None
if self.upload_queue:
    upload_id = self.upload_queue.submit_upload(
        job_id=job_id,
        local_path=glb_path,
        s3_key=f"outputs/{job_id}/{filename}",
        priority=1  # High priority for sync
    )

return {
    "glb_local_path": glb_path,
    "storage": {
        "s3_enabled": bool(self.upload_queue),
        "s3_status": "pending" if upload_id else "disabled",
        "s3_upload_id": upload_id
    }
}
```

### Step 3: Add Upload Status Endpoint

```python
def _handle_upload_status(self, upload_id: str) -> dict:
    """Get S3 upload status"""
    if not self.upload_queue:
        return {"error": "S3 uploads not enabled"}
        
    if not upload_id:
        return {"error": "upload_id required"}
        
    status = self.upload_queue.get_upload_status(upload_id)
    if not status:
        return {"error": f"Upload {upload_id} not found"}
        
    return status
```

---

## Version 3.0 Changelog

### Added ✅
- **Async upload queue** with background worker threads
- **Priority queue** (sync=high, async=normal)
- **Upload progress tracking** with bytes uploaded/total
- **Failed upload tracking** with automatic retry
- **Exponential backoff** for failed uploads
- **Periodic retry worker** (every 5 minutes)
- **Local file cleanup** after successful upload
- **Multipart uploads** for large files (>5MB)
- **New endpoint**: `upload_status` for checking S3 upload progress
- **Enhanced responses** with upload status and IDs

### Changed 🔄
- **Sync responses** now return immediately without waiting for S3
- **Response structure** includes upload status and upload_id
- **Job status** includes upload information for all outputs
- **S3Storage class** enhanced with progress callbacks

### Performance 🚀
- **11% faster** sync responses (no S3 wait)
- **Parallel uploads** with configurable worker threads
- **Automatic retries** prevent manual intervention
- **Queue-based** prevents upload bottlenecks

---

**Document Version:** 3.0  
**Previous Version:** 2.0  
**Last Updated:** 2025-12-28  
**Status:** Production Ready - Async S3 Uploads
