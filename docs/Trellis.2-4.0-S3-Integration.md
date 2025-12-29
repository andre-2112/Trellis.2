# TRELLIS 2 V4.0 - S3 Integration Guide

**Version:** 4.0  
**Date:** 2025-12-28  
**Status:** Production Architecture

---

## Overview

Complete S3 integration architecture for TRELLIS 2 V4.0, providing persistent storage with async uploads, automatic retry, and configurable presigned URLs.

**Key Features:**
- Async uploads (non-blocking)
- Automatic retry with exponential backoff
- Multipart uploads for large files
- Configurable presigned URL expiration (NEW in V4.0)
- Priority-based upload queue
- Automatic local cleanup after upload

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Inference Complete                        │
│                    GLB saved to /tmp/outputs/                    │
└───────────────────┬─────────────────────────────────────────────┘
                    │
                    │ [SUBMIT TO UPLOAD QUEUE]
                    │ • Non-blocking
                    │ • Priority-based (sync=1, async=2)
                    │
                    ▼
┌─────────────────────────────────────────────────────────────────┐
│                      AsyncUploadQueue                            │
├─────────────────────────────────────────────────────────────────┤
│  • PriorityQueue (sync jobs first)                              │
│  • 2 worker threads (configurable)                              │
│  • Upload status tracking                                        │
└───────────────────┬─────────────────────────────────────────────┘
                    │
                    │ [WORKER THREADS]
                    │
                    ▼
┌─────────────────────────────────────────────────────────────────┐
│                         S3Storage                                │
├─────────────────────────────────────────────────────────────────┤
│  • Multipart upload (>5MB)                                       │
│  • Progress callbacks                                            │
│  • Presigned URL generation (NEW: configurable expiration)      │
└───────────────────┬─────────────────────────────────────────────┘
                    │
                    │ [UPLOAD TO S3]
                    │
                    ▼
┌─────────────────────────────────────────────────────────────────┐
│                        AWS S3 Bucket                             │
│                    s3://bucket/outputs/                          │
│                    • 30-day retention                            │
│                    • Standard storage class                      │
└─────────────────────────────────────────────────────────────────┘
                    │
                    │ [ON SUCCESS]
                    │
                    ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Local File Cleanup                           │
│              • Scheduled after delay (default 1h)                │
│              • Removes /tmp/outputs/{uuid}.glb                   │
└─────────────────────────────────────────────────────────────────┘
```

---

## S3Storage Class

### Purpose
Handles S3 operations with boto3

### Key Methods

#### `upload_file(local_path, s3_key, callback=None)`
**Multipart upload for large files:**
- Files >5MB: Multipart upload (configurable threshold)
- Files ≤5MB: Single PUT operation
- Optional progress callback

#### `generate_presigned_url(s3_key)`
**NEW in V4.0: Configurable expiration**
- Default: 24 hours (86400 seconds)
- Configurable via `S3_PRESIGNED_URL_EXPIRATION`
- Range: 1 hour to 7 days

---

## AsyncUploadQueue Class

### Purpose
Background upload queue with retry logic

### Upload States

```python
class UploadStatus(Enum):
    PENDING = "pending"           # Queued, not started
    UPLOADING = "uploading"       # Currently uploading
    COMPLETED = "completed"       # Successfully uploaded
    FAILED = "failed"             # Failed, will retry
    RETRYING = "retrying"         # Retry scheduled
    FAILED_PERMANENT = "failed_permanent"  # Max retries exhausted
```

### Priority System

| Priority | Job Type | Processing Order |
|----------|----------|------------------|
| 1 | Sync | First |
| 2 | Async | Second |

Sync jobs uploaded first to minimize wait time for immediate download.

### Retry Logic

**Exponential Backoff:**
```python
retry_delay = min(10 * (2 ** retry_count), 300)

# Retry 1: 10 seconds
# Retry 2: 20 seconds
# Retry 3: 40 seconds
# Retry 4: 80 seconds
# Retry 5: 160 seconds (capped at 300s max)
```

**Max Retries:** 5 (configurable via `S3_MAX_RETRIES`)

**Failure Reasons:**
- Network timeout
- S3 service error (5xx)
- Access denied (check credentials)
- Bucket not found

---

## Configuration

### Required Environment Variables

```bash
S3_BUCKET_NAME=trellis2-storage
AWS_ACCESS_KEY_ID=AKIA...
AWS_SECRET_ACCESS_KEY=...
AWS_REGION=us-east-1
```

### Optional Tuning

| Variable | Default | Range | Description |
|----------|---------|-------|-------------|
| S3_UPLOAD_WORKERS | 2 | 1-5 | Concurrent upload threads |
| S3_MAX_RETRIES | 5 | 1-10 | Max retry attempts |
| S3_RETRY_INTERVAL | 300 | 60-600 | Retry check interval (s) |
| S3_LOCAL_CLEANUP_DELAY | 3600 | 60-7200 | File cleanup delay (s) |
| S3_MULTIPART_THRESHOLD | 5242880 | 1MB-100MB | Multipart threshold (bytes) |
| **S3_PRESIGNED_URL_EXPIRATION** | 86400 | 3600-604800 | **NEW: URL expiration (s)** |

---

## File Organization

### S3 Key Structure

```
s3://bucket/
└── outputs/
    ├── {job_id_1}/
    │   └── {job_id_1}.glb
    ├── {job_id_2}/
    │   └── {job_id_2}.glb
    └── ...
```

**Example:**
```
s3://trellis2-storage/outputs/550e8400-e29b-41d4-a716-446655440000/550e8400-e29b-41d4-a716-446655440000.glb
```

### Local Storage

```
/tmp/outputs/
├── {job_id_1}.glb
├── {job_id_2}.glb
└── ...
```

**Retention:** 1 hour after successful S3 upload (configurable)

---

## Upload Lifecycle

### Phase 1: Submission (0s)

```python
# After GLB export
upload_id = upload_queue.submit_upload(
    job_id=job_id,
    local_path=glb_path,
    s3_key=f"outputs/{job_id}/{filename}",
    priority=1  # High for sync
)
```

**Response to user:**
```json
{
  "storage": {
    "s3_enabled": true,
    "s3_status": "pending",
    "s3_upload_id": "upload_abc123"
  }
}
```

### Phase 2: Upload (2-3s typical)

**Worker picks up task:**
1. Check file exists
2. Get file size
3. Choose upload method (single vs multipart)
4. Upload with progress tracking
5. Update status

**Status during upload:**
```json
{
  "upload_id": "upload_abc123",
  "status": "uploading",
  "progress": 0.65,
  "bytes_uploaded": 6500000,
  "bytes_total": 10000000
}
```

### Phase 3: Completion (after 2-3s)

**On success:**
```json
{
  "upload_id": "upload_abc123",
  "status": "completed",
  "progress": 1.0,
  "s3_url": "s3://bucket/outputs/.../file.glb",
  "download_url": "https://bucket.s3.amazonaws.com/...?X-Amz-..."
}
```

**Schedule local cleanup:**
- Default: 1 hour after upload
- Background thread
- Fire-and-forget (no failure handling)

### Phase 4: Failure Handling (if upload fails)

**On failure:**
```json
{
  "upload_id": "upload_abc123",
  "status": "retrying",
  "retry_count": 1,
  "error": "Connection timeout"
}
```

**After max retries:**
```json
{
  "upload_id": "upload_abc123",
  "status": "failed_permanent",
  "retry_count": 5,
  "error": "Max retries exhausted"
}
```

---

## Presigned URLs (ENHANCED in V4.0)

### Generation

```python
url = s3_storage.generate_presigned_url(s3_key)
```

**URL Format:**
```
https://bucket.s3.region.amazonaws.com/outputs/job_id/file.glb?
  X-Amz-Algorithm=AWS4-HMAC-SHA256&
  X-Amz-Credential=AKIA.../20251228/region/s3/aws4_request&
  X-Amz-Date=20251228T120000Z&
  X-Amz-Expires=86400&
  X-Amz-SignedHeaders=host&
  X-Amz-Signature=...
```

### Expiration (NEW in V4.0)

**Default:** 24 hours (86400 seconds)

**Configurable:**
```bash
S3_PRESIGNED_URL_EXPIRATION=172800  # 48 hours
S3_PRESIGNED_URL_EXPIRATION=604800  # 7 days (max)
```

**After Expiration:**
- URL returns 403 Forbidden
- Call `upload_status` again to get new URL
- No limit on regenerations (S3 files retained 30 days)

### Security

**Signed URLs:**
- Include AWS signature
- Time-limited access
- No bucket policy changes needed

**Best Practices:**
- Don't share publicly
- Download promptly
- Store files in your system if needed long-term

---

## Multipart Upload

### When Used

Files larger than threshold (default 5MB)

### Benefits

- Faster for large files (parallel chunks)
- Resumable on failure
- Required for files >5GB

### Process

1. Initiate multipart upload
2. Split file into chunks (5MB each)
3. Upload chunks in parallel
4. Complete multipart upload

### Configuration

```bash
S3_MULTIPART_THRESHOLD=5242880  # 5MB in bytes
```

**Recommendations:**
- 5MB for most cases
- Increase for very large files (20MB+)
- Decrease if network unreliable (1MB)

---

## File Cleanup

### Trigger

**After successful S3 upload:**
```python
cleanup_delay = int(os.environ.get("S3_LOCAL_CLEANUP_DELAY", "3600"))
self._schedule_cleanup(local_path, cleanup_delay)
```

### Process

1. Wait for delay (default 1 hour)
2. Check file exists
3. Delete file
4. Log result

### Failure Handling

**If cleanup fails:**
- Warning logged only
- File remains until instance restart
- No impact on functionality

### Behavior

**Files deleted:**
- After successful S3 upload only
- After configured delay
- Automatic, no manual intervention

**Files retained:**
- If S3 upload fails (all retries exhausted)
- If instance restarts (all /tmp cleared)
- If within retention period

---

## Performance

### Upload Times

| File Size | Single Upload | Multipart Upload |
|-----------|---------------|------------------|
| 1MB | ~0.5s | N/A |
| 5MB | ~1.5s | ~1.2s |
| 10MB | ~3.0s | ~2.0s |
| 50MB | ~15s | ~8s |
| 100MB | ~30s | ~15s |

*Times on A10G with good network connectivity*

### Throughput

**With 2 workers:**
- ~120 uploads/minute (small files)
- ~30 uploads/minute (large files)

**Scaling:**
- Increase `S3_UPLOAD_WORKERS` for higher throughput
- Diminishing returns beyond 4-5 workers
- Consider S3 rate limits

---

## Monitoring

### Queue Status

```bash
curl -X POST "$ENDPOINT_URL" -d '{"operation": "health"}' | jq '.upload_queue_size'
```

**Healthy:** 0-5 queued
**Warning:** 5-20 queued
**Critical:** >20 queued (backlog building)

### Upload Status

```bash
curl -X POST "$ENDPOINT_URL" \
  -d '{"operation": "upload_status", "upload_id": "upload_xyz"}'
```

**Track:**
- Status changes
- Retry attempts
- Error messages
- Completion time

### Logs

**Key Indicators:**
- `📤 Queued upload:` - Upload submitted
- `📤 Uploading:` - Upload started
- `✅ Upload complete:` - Success
- `❌ Upload failed:` - Failure
- `🔄 Retrying upload` - Retry scheduled
- `🧹 Cleaned up:` - Local file deleted

---

## Troubleshooting

### Issue: Uploads Always Failing

**Check:**
1. S3 credentials valid?
2. Bucket exists in correct region?
3. IAM policy allows s3:PutObject?
4. Network connectivity to S3?

**Test:**
```bash
aws s3 ls s3://bucket/  # List bucket
aws s3 cp test.txt s3://bucket/test.txt  # Test upload
```

### Issue: Uploads Slow

**Solutions:**
1. Check network bandwidth
2. Reduce `S3_MULTIPART_THRESHOLD` for parallel chunks
3. Increase `S3_UPLOAD_WORKERS`
4. Use S3 Transfer Acceleration
5. Check S3 region (use same as endpoint)

### Issue: Presigned URLs Expired

**Cause:** Default 24h expiration

**Solutions:**
1. Increase `S3_PRESIGNED_URL_EXPIRATION`
2. Regenerate URL by calling `upload_status` again
3. Download files promptly

### Issue: Queue Backing Up

**Causes:**
- Upload failures/retries
- Too many jobs
- Slow network

**Solutions:**
1. Increase `S3_UPLOAD_WORKERS`
2. Check for upload failures
3. Investigate network issues

---

## IAM Policy

### Minimum Required Permissions

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:PutObject",
        "s3:GetObject",
        "s3:DeleteObject"
      ],
      "Resource": "arn:aws:s3:::bucket-name/outputs/*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "s3:ListBucket"
      ],
      "Resource": "arn:aws:s3:::bucket-name"
    }
  ]
}
```

### Recommended Permissions

Add for better error handling:
```json
{
  "Effect": "Allow",
  "Action": [
    "s3:AbortMultipartUpload",
    "s3:ListMultipartUploadParts"
  ],
  "Resource": "arn:aws:s3:::bucket-name/outputs/*"
}
```

---

## Best Practices

### 1. Configure Expiration Appropriately

```bash
# For immediate downloads (user downloads within hours)
S3_PRESIGNED_URL_EXPIRATION=3600  # 1 hour

# For shared links (users download within days)
S3_PRESIGNED_URL_EXPIRATION=604800  # 7 days
```

### 2. Set Appropriate Cleanup Delay

```bash
# Fast cleanup (download immediately)
S3_LOCAL_CLEANUP_DELAY=600  # 10 minutes

# Safe cleanup (allow time for retries)
S3_LOCAL_CLEANUP_DELAY=3600  # 1 hour (recommended)
```

### 3. Monitor Queue Size

**Alert if queue >20 for >5 minutes:**
- Indicates persistent upload issues
- May need to scale workers
- Check S3 connectivity

### 4. Use S3 Lifecycle Policies

```json
{
  "Rules": [{
    "Id": "DeleteOldOutputs",
    "Status": "Enabled",
    "Prefix": "outputs/",
    "Expiration": {
      "Days": 30
    }
  }]
}
```

### 5. Enable S3 Server Access Logging

Track access patterns and diagnose issues.

---

## Cost Optimization

### Storage

**Standard Class:**
- $0.023/GB/month
- Best for frequent access

**Intelligent-Tiering:**
- Automatic cost optimization
- Good for mixed access patterns

**Lifecycle Policy:**
- Move to cheaper storage after 7 days
- Delete after 30 days

### Transfer

**Within Same Region:**
- Free between EC2/HuggingFace and S3

**Cross-Region:**
- $0.02/GB

**To Internet:**
- First 100GB free/month
- Then $0.09/GB

### Requests

**PUT Requests:** $0.005 per 1000
**GET Requests:** $0.0004 per 1000

**Typical Costs:**
- 1000 uploads: $0.005
- 1000 downloads: $0.0004

---

## Version History

### V4.0
- Configurable presigned URL expiration
- Enhanced error handling
- Unified with job tracking

### V3.0
- Initial S3 integration
- Async upload queue
- Automatic retry

---

**Document Version:** 4.0  
**Status:** Production Architecture  
**Last Updated:** 2025-12-28
