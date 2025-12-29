# TRELLIS 2 - Complete Error Reference

**Version:** 4.0  
**Date:** 2025-12-28  
**Status:** Authoritative Reference

---

## Overview

TRELLIS 2 V4.0 uses a structured error code system. All errors return:
- **error**: Human-readable message
- **error_code**: Machine-readable code (UPPERCASE_WITH_UNDERSCORES)
- **details**: Additional context (optional)
- **suggestion**: How to fix (optional)

---

## Error Response Format

```json
{
  "error": "Human-readable error message",
  "error_code": "MACHINE_READABLE_CODE",
  "details": {
    "key": "value",
    "context": "information"
  },
  "suggestion": "How to fix this error"
}
```

---

## Error Catalog

### Operation Errors (Client)

#### INVALID_OPERATION
**HTTP Status:** 400  
**Cause:** Unknown or unsupported operation  
**Example:**
```json
{
  "error": "Unknown operation: inference",
  "error_code": "INVALID_OPERATION",
  "details": {
    "valid_operations": ["sync", "async", "status", "upload_status", "download", "health"]
  },
  "suggestion": "Use one of the valid operations"
}
```
**Solution:** Use valid operation name

---

### Input Validation Errors (Client)

#### INVALID_IMAGE_FORMAT
**HTTP Status:** 400  
**Cause:** Unsupported image format  
**Example:**
```json
{
  "error": "Unsupported image format: BMP",
  "error_code": "INVALID_IMAGE_FORMAT",
  "details": {
    "supported_formats": ["PNG", "JPEG", "JPG", "WEBP"],
    "provided": "BMP"
  },
  "suggestion": "Convert image to PNG, JPEG, or WEBP"
}
```
**Solution:** Convert to PNG, JPEG, or WEBP

---

#### IMAGE_DECODE_ERROR
**HTTP Status:** 400  
**Cause:** Cannot decode base64 or corrupted image  
**Example:**
```json
{
  "error": "Failed to decode image",
  "error_code": "IMAGE_DECODE_ERROR",
  "suggestion": "Check base64 encoding is valid and image is not corrupted"
}
```
**Solutions:**
1. Verify base64 encoding (no line breaks, proper padding)
2. Test image opens in image viewer
3. Re-encode with fresh base64 encoder

---

#### IMAGE_TOO_LARGE
**HTTP Status:** 400  
**Cause:** Image exceeds maximum dimensions  
**Example:**
```json
{
  "error": "Image too large: 5000x5000",
  "error_code": "IMAGE_TOO_LARGE",
  "details": {
    "max_dimension": 4096,
    "provided_width": 5000,
    "provided_height": 5000
  },
  "suggestion": "Downscale image to maximum 4096x4096"
}
```
**Solution:** Downscale image to 4096x4096 or smaller

---

#### IMAGE_TOO_SMALL
**HTTP Status:** 400  
**Cause:** Image below minimum dimensions  
**Example:**
```json
{
  "error": "Image too small: 100x100",
  "error_code": "IMAGE_TOO_SMALL",
  "details": {
    "min_dimension": 256,
    "provided_width": 100,
    "provided_height": 100
  },
  "suggestion": "Use image at least 256x256"
}
```
**Solution:** Use larger image (minimum 256x256)

---

#### INVALID_MODE
**HTTP Status:** 400  
**Cause:** Unknown input mode  
**Example:**
```json
{
  "error": "Invalid mode: background_removal",
  "error_code": "INVALID_MODE",
  "details": {
    "valid_modes": ["rgba", "auto", "rgb+mask"],
    "provided": "background_removal"
  },
  "suggestion": "Use mode='auto' for automatic background removal"
}
```
**Solution:** Use "rgba", "auto", or "rgb+mask"

---

#### MISSING_IMAGE
**HTTP Status:** 400  
**Cause:** No image provided in request  
**Example:**
```json
{
  "error": "No image provided",
  "error_code": "MISSING_IMAGE",
  "suggestion": "Include 'image' or 'image_url' in inputs"
}
```
**Solution:** Provide image as base64 or URL

---

#### MISSING_MASK
**HTTP Status:** 400  
**Cause:** Mode rgb+mask but no mask provided  
**Example:**
```json
{
  "error": "Mode 'rgb+mask' requires mask",
  "error_code": "MISSING_MASK",
  "details": {
    "provided_mode": "rgb+mask",
    "mask_provided": false
  },
  "suggestion": "Provide mask or use mode='auto' for automatic background removal"
}
```
**Solution:** Provide mask or change to mode="auto"

---

#### SIZE_MISMATCH
**HTTP Status:** 400  
**Cause:** Image and mask have different dimensions  
**Note:** This is a warning - handler will resize mask automatically  
**Example:**
```json
{
  "warning": "Mask resized to match image",
  "image_size": [1024, 1024],
  "mask_size": [512, 512]
}
```
**Best Practice:** Ensure dimensions match to avoid resizing artifacts

---

### URL Errors (Client/Network)

#### INVALID_URL
**HTTP Status:** 400  
**Cause:** Malformed URL  
**Solution:** Check URL format (must start with http://, https://, or s3://)

---

#### URL_DOWNLOAD_FAILED
**HTTP Status:** 400  
**Cause:** Cannot download from URL  
**Solutions:**
1. Check URL is accessible
2. Verify no authentication required
3. Check network connectivity

---

#### URL_DOWNLOAD_TIMEOUT
**HTTP Status:** 408  
**Cause:** URL download exceeded 30s  
**Solution:** Host image on faster CDN or use base64

---

### Parameter Errors (Client)

#### INVALID_PARAMETER
**HTTP Status:** 400  
**Cause:** Parameter not in valid set  
**Example:**
```json
{
  "error": "Invalid texture_size: 3000",
  "error_code": "INVALID_PARAMETER",
  "details": {
    "valid_values": [512, 1024, 2048, 4096],
    "provided": 3000
  }
}
```
**Solution:** Use valid parameter value

---

#### INVALID_RESOLUTION
**HTTP Status:** 400  
**Cause:** Resolution not in ["512", "1024", "1536"]  
**Example:**
```json
{
  "error": "Invalid resolution: 2048",
  "error_code": "INVALID_RESOLUTION",
  "details": {
    "valid_values": ["512", "1024", "1536"],
    "provided": "2048"
  },
  "suggestion": "Use: 512, 1024, or 1536"
}
```
**Solution:** Use "512", "1024", or "1536"

---

#### PARAMETER_OUT_OF_RANGE
**HTTP Status:** 400  
**Cause:** Parameter value outside valid range  
**Example:**
```json
{
  "error": "Invalid seed: -5",
  "error_code": "PARAMETER_OUT_OF_RANGE",
  "details": {
    "min": 0,
    "max": 2147483647,
    "provided": -5
  },
  "suggestion": "Seed must be integer between 0 and 2147483647"
}
```
**Solution:** Provide value in valid range

---

### Processing Errors (Server)

#### MODEL_NOT_LOADED
**HTTP Status:** 503  
**Cause:** Model failed to load or not ready  
**Solutions:**
1. Check endpoint logs
2. Restart endpoint
3. Verify model files accessible

---

#### INFERENCE_FAILED
**HTTP Status:** 500  
**Cause:** Error during 3D generation  
**Solutions:**
1. Try simpler image (less complex scene)
2. Check image quality (not blurry, good lighting)
3. Try different seed value
4. Lower resolution

---

#### GPU_OUT_OF_MEMORY
**HTTP Status:** 500  
**Cause:** Insufficient GPU memory  
**Solutions:**
1. Use `resolution="512"` instead of "1024"
2. Reduce `decimation_target` and `texture_size`
3. Wait for other requests to complete
4. Restart endpoint to clear memory
5. Upgrade to larger GPU instance

---

#### EXPORT_FAILED
**HTTP Status:** 500  
**Cause:** GLB export error  
**Solutions:**
1. Check mesh validity
2. Retry request
3. Try lower `decimation_target`

---

### Job Errors (Client/Tracking)

#### JOB_NOT_FOUND
**HTTP Status:** 404  
**Cause:** Invalid job_id for status check  
**Example:**
```json
{
  "error": "Job not found: invalid-id",
  "error_code": "JOB_NOT_FOUND"
}
```
**Solutions:**
1. Verify job_id matches response
2. Check job_id is UUID format
3. Job may have been cleaned up (old)

---

#### JOB_FAILED
**HTTP Status:** 500  
**Cause:** Job processing failed  
**Example:**
```json
{
  "error": "Job failed: Inference error",
  "error_code": "JOB_FAILED",
  "details": {
    "job_id": "550e8400-...",
    "error": "GPU out of memory"
  }
}
```
**Solution:** See error details for specific failure reason

---

#### JOB_TIMEOUT
**HTTP Status:** 504  
**Cause:** Job exceeded timeout (300s for sync)  
**Solutions:**
1. Use lower resolution
2. Use async for complex scenes
3. Simplify input image

---

### File Errors (Client)

#### FILE_NOT_FOUND
**HTTP Status:** 404  
**Cause:** GLB file not found for download  
**Example:**
```json
{
  "error": "File not found for job_id: abc-123",
  "error_code": "FILE_NOT_FOUND",
  "details": {
    "job_id": "abc-123"
  },
  "suggestion": "File may have expired (1 hour retention) or use S3 download for persistent storage"
}
```
**Solutions:**
1. Check job_id is correct
2. File may have expired (>1 hour old)
3. Use S3 download for persistent access

---

#### FILE_EXPIRED
**HTTP Status:** 404  
**Cause:** Local file older than retention period  
**Solution:** Use S3 download (30-day retention)

---

#### FILE_TOO_LARGE
**HTTP Status:** 413  
**Cause:** File >5MB, too large for base64 download  
**Example:**
```json
{
  "error": "File too large for immediate download: 45.3MB",
  "error_code": "FILE_TOO_LARGE",
  "details": {
    "file_size_mb": 45.3,
    "threshold_mb": 5.0
  },
  "suggestion": "Poll upload_status endpoint for S3 download URL (2-3 seconds)"
}
```
**Solution:** Use S3 download via upload_status endpoint

---

### S3 Errors (Server/Configuration)

#### S3_NOT_ENABLED
**HTTP Status:** 400  
**Cause:** S3 operations requested but not configured  
**Example:**
```json
{
  "error": "S3 uploads not enabled",
  "error_code": "S3_NOT_ENABLED"
}
```
**Solution:** Configure S3 environment variables

---

#### S3_ACCESS_DENIED
**HTTP Status:** 403  
**Cause:** Cannot access S3 bucket/object  
**Solutions:**
1. Check AWS credentials
2. Verify bucket permissions
3. Check IAM policy

---

#### S3_UPLOAD_FAILED
**HTTP Status:** 500  
**Cause:** S3 upload error  
**Solutions:**
1. Check S3 credentials
2. Verify bucket exists
3. Check network connectivity
4. Will auto-retry (max 5 times)

---

#### UPLOAD_NOT_FOUND
**HTTP Status:** 404  
**Cause:** Invalid upload_id  
**Example:**
```json
{
  "error": "Upload not found: upload_xyz",
  "error_code": "UPLOAD_NOT_FOUND"
}
```
**Solution:** Verify upload_id from original response

---

## Error Categories

### Client Errors (400-series)
Fix by adjusting request:
- INVALID_OPERATION
- INVALID_IMAGE_FORMAT
- IMAGE_TOO_LARGE
- IMAGE_TOO_SMALL
- INVALID_MODE
- MISSING_IMAGE
- MISSING_MASK
- INVALID_PARAMETER
- INVALID_RESOLUTION
- PARAMETER_OUT_OF_RANGE

### Server Errors (500-series)
May be transient, retry may help:
- MODEL_NOT_LOADED
- INFERENCE_FAILED
- GPU_OUT_OF_MEMORY
- EXPORT_FAILED
- JOB_FAILED
- S3_UPLOAD_FAILED

### Not Found Errors (404)
Resource doesn't exist or expired:
- JOB_NOT_FOUND
- FILE_NOT_FOUND
- FILE_EXPIRED
- UPLOAD_NOT_FOUND

---

## Troubleshooting Flowchart

```
Error occurred
    │
    ├─ 400-series? → Fix request (check details and suggestion)
    │
    ├─ 404? → Check IDs are correct, resource may be expired
    │
    ├─ 500? → Transient? → Retry with exponential backoff
    │       └─ GPU_OUT_OF_MEMORY? → Reduce resolution/parameters
    │
    └─ 503? → Service unavailable → Check endpoint status, wait and retry
```

---

## Common Error Scenarios

### Scenario 1: "IMAGE_TOO_LARGE"
```python
# Problem
response = {"error_code": "IMAGE_TOO_LARGE", "details": {"max_dimension": 4096}}

# Solution
from PIL import Image
img = Image.open("large.jpg")
if max(img.size) > 4096:
    img.thumbnail((4096, 4096), Image.LANCZOS)
    img.save("resized.jpg")
```

### Scenario 2: "INVALID_RESOLUTION"
```python
# Problem
params = {"resolution": 2048}  # Wrong!

# Solution
params = {"resolution": "1024"}  # Must be string
```

### Scenario 3: "GPU_OUT_OF_MEMORY"
```python
# Problem
params = {"resolution": "1536", "decimation_target": 10000000}

# Solution - Reduce memory usage
params = {
    "resolution": "1024",  # Lower resolution
    "decimation_target": 1000000,  # Lower target
    "texture_size": 2048  # Lower texture size
}
```

### Scenario 4: "FILE_TOO_LARGE"
```python
# Problem
download_response = {"error_code": "FILE_TOO_LARGE"}

# Solution - Use S3 instead
upload_id = sync_response['storage']['s3_upload_id']
# Poll upload_status for S3 download URL
```

### Scenario 5: "JOB_TIMEOUT"
```python
# Problem - Sync request timed out

# Solution - Use async
response = requests.post(url, json={"operation": "async", ...})
job_id = response.json()['job_id']
# Poll status endpoint
```

---

## Error Handling Best Practices

### 1. Always Check error_code
```python
response = requests.post(url, json=payload)
if "error_code" in response.json():
    handle_error(response.json())
else:
    process_result(response.json())
```

### 2. Use Exponential Backoff for Retries
```python
def retry_with_backoff(func, max_retries=5):
    for i in range(max_retries):
        try:
            return func()
        except ServerError:
            if i == max_retries - 1:
                raise
            wait = min(10 * (2 ** i), 300)
            time.sleep(wait)
```

### 3. Log Error Details
```python
if "error_code" in response:
    logger.error(f"Error: {response['error_code']}")
    logger.error(f"Details: {response.get('details', {})}")
    logger.error(f"Suggestion: {response.get('suggestion', 'N/A')}")
```

### 4. Handle Different Error Categories
```python
error_code = response.get('error_code')

if error_code in CLIENT_ERRORS:
    # Fix request and retry
    fix_request(payload, response['details'])
    retry()
elif error_code in SERVER_ERRORS:
    # Transient - retry with backoff
    retry_with_backoff()
elif error_code in NOT_FOUND_ERRORS:
    # Don't retry - resource doesn't exist
    handle_not_found()
```

---

## Testing Error Handling

### Test Invalid Parameters
```bash
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -d '{"operation": "sync", "parameters": {"resolution": "2048"}}'
# Expected: INVALID_RESOLUTION error
```

### Test Image Too Large
```bash
# Create 5000x5000 image and encode to base64
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -d '{"operation": "sync", "inputs": {"image": "$LARGE_IMAGE"}}'
# Expected: IMAGE_TOO_LARGE error
```

### Test Missing Image
```bash
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -d '{"operation": "sync", "inputs": {"mode": "rgba"}}'
# Expected: MISSING_IMAGE error
```

---

**Document Version:** 4.0  
**Status:** Authoritative Reference  
**Last Updated:** 2025-12-28
