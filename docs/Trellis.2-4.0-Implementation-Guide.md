# TRELLIS 2 V4.0 - Implementation Guide

**Version:** 4.0  
**Date:** 2025-12-28  
**Status:** Authoritative Architecture Reference

---

## Executive Summary

TRELLIS 2 V4.0 is a production-ready 3D generation system with:
- **Unified job tracking** for sync and async
- **Complete parameter validation** before processing
- **Input size validation** with clear error messages
- **Error code system** with 20+ structured codes
- **Dual output paths** (immediate + S3)
- **Configurable S3 integration**

**Zero critical gaps** - Production ready.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER / CLIENT                            │
└───────────────────┬─────────────────────────────────────────────┘
                    │
                    │ [REQUESTS]
                    │ sync, async, status, upload_status, download
                    │
                    ▼
┌─────────────────────────────────────────────────────────────────┐
│                   EndpointHandler (V4.0)                         │
├─────────────────────────────────────────────────────────────────┤
│  [1] REQUEST VALIDATION                                          │
│      ├─ ParameterValidator (NEW) → Check all parameters         │
│      └─ ImageValidator (NEW) → Check image dimensions          │
│                                                                   │
│  [2] INPUT PREPROCESSING                                         │
│      └─ ImagePreprocessor → Decode, validate, combine RGB+mask  │
│                                                                   │
│  [3] JOB SUBMISSION                                              │
│      ├─ Sync: Submit to JobQueue with priority="high"           │
│      │       Wait for completion (blocking)                      │
│      └─ Async: Submit to JobQueue with priority="normal"        │
│                Return job_id immediately                         │
│                                                                   │
│  [4] JOB TRACKING (NEW - Unified)                               │
│      └─ JobQueue → Tracks both sync and async jobs              │
│                                                                   │
│  [5] INFERENCE                                                   │
│      └─ ModelCache → TRELLIS.2-4B pipeline                      │
│                                                                   │
│  [6] GLB EXPORT                                                  │
│      └─ Save to: /tmp/outputs/{UUID}.glb                        │
│                                                                   │
│  [7] DUAL OUTPUT PATH                                            │
│      ├─ Local: Immediate download (base64 if <5MB)              │
│      └─ S3: AsyncUploadQueue → Persistent storage               │
│                                                                   │
│  [8] ERROR HANDLING (NEW)                                        │
│      └─ ErrorCode enum → Structured errors with codes           │
└─────────────────────────────────────────────────────────────────┘
```

---

## Key Components

### 1. Parameter Validator (NEW in V4.0)

**Purpose:** Validate all parameters before inference

**Validated Parameters:**
- resolution: ["512", "1024", "1536"]
- seed: 0 to 2,147,483,647
- decimation_target: 10,000 to 10,000,000
- texture_size: [512, 1024, 2048, 4096]
- ss_steps, shape_steps, tex_steps: 1-50
- ss_guidance, shape_guidance, tex_guidance: 0.0-15.0

**See:** Trellis.2-4.0-Parameters-Reference.md

---

### 2. Image Validator (NEW in V4.0)

**Purpose:** Validate input image dimensions and format

**Validation:**
- Max dimension: 4096x4096 (configurable)
- Min dimension: 256x256 (configurable)
- Supported formats: PNG, JPEG, WEBP

**Early Rejection:** Invalid inputs rejected before consuming resources

---

### 3. Unified Job Queue (NEW in V4.0)

**Purpose:** Track both sync and async jobs in single system

**Key Changes from V3.1:**
- Sync jobs now submitted to JobQueue (was direct processing)
- Both use UUID job_ids (was 8-char for sync)
- Status endpoint works for both (was async-only)
- Download endpoint works for both (was sync-only)

**Priority System:**
- Sync jobs: priority=1 (high)
- Async jobs: priority=2 (normal)

---

### 4. Error Code System (NEW in V4.0)

**Purpose:** Structured, machine-readable errors

**Error Response Format:**
```json
{
  "error": "Human-readable message",
  "error_code": "MACHINE_CODE",
  "details": {"key": "value"},
  "suggestion": "How to fix"
}
```

**20+ Error Codes:**
- Input validation: 8 codes
- Parameter errors: 4 codes
- Processing errors: 4 codes
- Job/file errors: 4+ codes

**See:** Trellis.2-4.0-Error-Reference.md

---

## API Specifications

### Operations

| Operation | Sync/Async | Purpose |
|-----------|------------|---------|
| `health` | Sync | Check handler status |
| `sync` | Sync | Immediate inference (wait for result) |
| `async` | Async | Background inference (poll for result) |
| `status` | Sync | Check job status (NEW: works for sync) |
| `upload_status` | Sync | Check S3 upload status |
| `download` | Sync | Download GLB file (NEW: works for async) |

---

### Sync Inference

**Request:**
```json
{
  "operation": "sync",
  "inputs": {
    "image": "base64_data",
    "mode": "rgba"
  },
  "parameters": {
    "resolution": "1024",
    "seed": 42
  }
}
```

**Response (V4.0):**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "glb_filename": "550e8400-....glb",
  "total_time": 24.6,
  "storage": {
    "local_available": true,
    "local_path": "/tmp/outputs/550e8400-....glb",
    "local_retention_seconds": 3600,
    "s3_enabled": true,
    "s3_status": "pending",
    "s3_upload_id": "upload_abc123"
  },
  "download_endpoint": "/download/550e8400-...",
  "version": "4.0"
}
```

**Changes from V3.1:**
- job_id is now UUID (was 8-char)
- Includes version field
- Local path for reference (not direct access)

---

### Status Endpoint (ENHANCED in V4.0)

**Purpose:** Check job status

**NEW:** Now works for sync jobs (was async-only)

**Request:**
```json
{
  "operation": "status",
  "job_id": "550e8400-..."
}
```

**Response:**
```json
{
  "job_id": "550e8400-...",
  "status": "completed",
  "result": {
    "job_id": "550e8400-...",
    "glb_path": "/tmp/outputs/...",
    "glb_filename": "..."
  },
  "uploads": {
    "glb": "upload_abc123"
  },
  "submitted_at": "2025-12-28T12:00:00Z",
  "started_at": "2025-12-28T12:00:01Z",
  "completed_at": "2025-12-28T12:00:25Z"
}
```

---

### Download Endpoint (ENHANCED in V4.0)

**Purpose:** Download GLB file directly

**NEW:** Now works for async jobs (was sync-only)

**Request:**
```json
{
  "operation": "download",
  "job_id": "550e8400-..."
}
```

**Response (Small File <5MB):**
```json
{
  "status": "success",
  "job_id": "550e8400-...",
  "size_mb": 3.2,
  "encoding": "base64",
  "data": "base64_glb_data..."
}
```

**Response (Large File >=5MB):**
```json
{
  "error": "File too large for immediate download: 45.3MB",
  "error_code": "FILE_TOO_LARGE",
  "suggestion": "Poll upload_status endpoint for S3 download URL"
}
```

---

## Configuration

### Environment Variables

#### S3 Configuration (Optional)
```bash
S3_BUCKET_NAME=trellis2-storage
AWS_ACCESS_KEY_ID=AKIA...
AWS_SECRET_ACCESS_KEY=...
AWS_REGION=us-east-1
```

#### Upload Queue Tuning
```bash
S3_UPLOAD_WORKERS=2
S3_MAX_RETRIES=5
S3_LOCAL_CLEANUP_DELAY=3600
S3_MULTIPART_THRESHOLD=5242880
```

#### NEW in V4.0
```bash
S3_PRESIGNED_URL_EXPIRATION=86400  # 24 hours
MAX_INPUT_DIMENSION=4096
MIN_INPUT_DIMENSION=256
```

---

## Performance Characteristics

### By Resolution

| Resolution | Time | GPU Memory | Output Size | Polygon Count |
|------------|------|------------|-------------|---------------|
| 512 | 3-5s | ~4GB | 2-5MB | 10K-50K |
| 1024 | 17-25s | ~8GB | 8-20MB | 50K-200K |
| 1536 | 60-90s | ~16GB | 30-80MB | 200K-500K |

### Concurrency

**GPU Memory Sharing:**
- Each job requires GPU memory based on resolution
- Concurrent jobs share GPU
- A10G (24GB): ~2-3 concurrent 1024 jobs
- A100 (40GB): ~4-5 concurrent 1024 jobs

**Job Queue:**
- Priority-based processing (sync > async)
- Single worker thread (configurable)
- Unlimited queue depth

---

## Migration Guide V3.1 → V4.0

### Breaking Changes

1. **Job IDs:** Sync now uses UUIDs
   ```python
   # V3.1
   job_id = "abc12345"  # 8-char
   
   # V4.0
   job_id = "550e8400-e29b-41d4-a716-446655440000"  # UUID
   ```

2. **Error Format:** Now includes error_code
   ```python
   # V3.1
   {"error": "Invalid resolution"}
   
   # V4.0
   {
     "error": "Invalid resolution: 2048",
     "error_code": "INVALID_RESOLUTION",
     "details": {...}
   }
   ```

3. **Early Validation:** Invalid requests rejected before inference
   ```python
   # V3.1: Error during inference (wasted compute)
   # V4.0: Error before inference (no wasted compute)
   ```

### Compatible Changes

- Download endpoint now works for async
- Status endpoint now works for sync
- S3 URL expiration configurable
- All existing valid requests still work

---

## Monitoring & Observability

### Health Check

```bash
curl -X POST "$ENDPOINT_URL" -d '{"operation": "health"}'
```

**Metrics:**
- model_loaded: Boolean
- s3_enabled: Boolean
- upload_queue_size: Integer
- version: String

### Logging

**Endpoint logs show:**
- Request received: operation, parameters
- Validation results: pass/fail
- Model loading: time, status
- Inference: resolution, time, mesh stats
- Upload: status, retries, completion

**Key Indicators:**
- "✅" = Success
- "❌" = Error
- "⚠️" = Warning
- "🔄" = Processing

---

## Troubleshooting

### Common Issues

**1. Model Not Loading**
- Check GPU memory available
- Verify network access to HuggingFace Hub
- Check CUDA compatibility
- See logs for detailed error

**2. Validation Errors**
- Check parameter values against reference
- Verify image dimensions
- See Error-Reference.md for error codes

**3. S3 Upload Failures**
- Verify S3 credentials
- Check bucket permissions
- Review IAM policy
- Check network connectivity

**4. Slow Performance**
- Use lower resolution
- Reduce sampling steps
- Check GPU utilization
- Review concurrent requests

**5. Download Timeouts**
- Use S3 for large files (>=5MB)
- Check local file expiration (>1 hour)
- Verify endpoint not overloaded

---

## Security Considerations

### Input Validation
- All inputs validated before processing
- Image size limits enforced
- Format validation prevents malicious files

### S3 Access
- Uses IAM credentials (not bucket policies)
- Presigned URLs time-limited (24h default)
- No public bucket access required

### Error Messages
- Don't leak internal paths in production
- Error codes don't reveal system details
- Suggestions focus on user actions

---

## Cost Estimation

### Compute Costs

**HuggingFace Inference Endpoint:**
- A10G (24GB): ~$1.00/hour
- A100 (40GB): ~$4.00/hour

**Throughput (A10G):**
- 512 resolution: ~720 jobs/hour
- 1024 resolution: ~150 jobs/hour
- 1536 resolution: ~40 jobs/hour

### Storage Costs

**S3 Storage:**
- Standard: $0.023/GB/month
- Average output: ~10MB
- 1000 models: ~$0.23/month

**S3 Transfer:**
- First 100GB free
- Then: $0.09/GB

---

## Further Reading

### Related Documents

- **Deployment:** Trellis.2-4.0-Deployment-Plan.md
- **Testing:** Trellis.2-4.0-Testing-Guide.md
- **Parameters:** Trellis.2-4.0-Parameters-Reference.md
- **Errors:** Trellis.2-4.0-Error-Reference.md
- **I/O:** Trellis.2-4.0-Input-Output-Spec.md
- **S3:** Trellis.2-4.0-S3-Integration.md

### External Resources

- **TRELLIS 2 GitHub:** https://github.com/microsoft/TRELLIS.2
- **Model Card:** https://huggingface.co/microsoft/TRELLIS.2-4B
- **O-Voxel:** https://github.com/hzxie/O-Voxel

---

**Document Version:** 4.0  
**Status:** Authoritative Architecture Guide  
**Last Updated:** 2025-12-28
