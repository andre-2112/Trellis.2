# TRELLIS 2 V4.0 - Input/Output Specification

**Version:** 4.0  
**Date:** 2025-12-28  
**Status:** Authoritative Reference

---

## Overview

Complete specification of how to pass input data (images, masks) and retrieve output data (3D models) in TRELLIS 2 V4.0.

**Key Changes in V4.0:**
- ✅ Input validation enforced (max/min dimensions)
- ✅ Parameter validation before processing
- ✅ Download works for both sync and async
- ✅ Unified job tracking with UUIDs
- ✅ Error codes for all failures

---

## Input Methods

### Method 1: Base64 (Embedded in JSON)

**Best For:** Simple integrations, small images (<10MB)

**Format:**
```json
{
  "inputs": {
    "image": "iVBORw0KGgo...(base64)...",
    "mode": "rgba"
  }
}
```

**Creating Base64:**
```python
from PIL import Image
import base64
from io import BytesIO

image = Image.open("object.png")
buffer = BytesIO()
image.save(buffer, format='PNG')
image_b64 = base64.b64encode(buffer.getvalue()).decode()
```

**Limits:**
- Recommended max: 10MB original
- Validation: Image decoded and checked before processing
- NEW in V4.0: Early validation prevents wasted compute

---

### Method 2: HTTP/HTTPS URL

**Best For:** Public images, CDN-hosted content

**Format:**
```json
{
  "inputs": {
    "image_url": "https://example.com/photo.jpg",
    "mode": "auto"
  }
}
```

**Requirements:**
- Must be publicly accessible
- Timeout: 30 seconds
- Supports: PNG, JPEG, WEBP

---

### Method 3: S3 URL

**Best For:** Private buckets, production systems

**Format:**
```json
{
  "inputs": {
    "image_url": "s3://bucket/images/object.jpg",
    "mask_url": "s3://bucket/masks/mask.png",
    "mode": "rgb+mask"
  }
}
```

**Requirements:**
- S3 credentials configured on endpoint
- Both s3:// and https://bucket.s3.region.amazonaws.com formats supported

---

## Input Modes

### Mode 1: RGBA (Single Image with Alpha)

**Single image, alpha channel = mask**

```json
{"inputs": {"image": "base64_rgba_data", "mode": "rgba"}}
```

**Requirements:**
- Image must be RGBA mode
- Alpha: 0=transparent, 255=opaque
- NEW: Validated before processing

---

### Mode 2: RGB + Auto Background Removal

**No mask needed, built-in removal**

```json
{"inputs": {"image": "base64_rgb_data", "mode": "auto"}}
```

**How it works:**
- Uses built-in rembg
- Adds ~0.5-1s processing time
- Works with any RGB image

---

### Mode 3: RGB + Separate Mask

**Two files: image + mask**

```json
{
  "inputs": {
    "image": "base64_rgb_data",
    "mask": "base64_mask_data",
    "mode": "rgb+mask"
  }
}
```

**Requirements:**
- RGB image (JPG/PNG)
- Grayscale mask (L mode)
- NEW in V4.0: Mask auto-converted if RGB

---

## Input Validation (NEW in V4.0)

### Size Limits

| Constraint | Value | Configurable |
|------------|-------|--------------|
| Max dimension | 4096px | MAX_INPUT_DIMENSION |
| Min dimension | 256px | MIN_INPUT_DIMENSION |
| Max file size (base64) | ~10MB | No (recommendation) |

### Format Requirements

**Supported:**
- PNG, JPEG, JPG, WEBP

**Unsupported:**
- BMP, TIFF, GIF, animated formats

### Validation Errors

```json
// Image too large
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

---

## Output Methods

### Option A: Immediate Download (NEW in V4.0 - Works for Both)

**Best For:**
- Small files (<5MB)
- Immediate processing
- Temporary results

**How it works:**
1. Inference completes → get job_id
2. Call download endpoint immediately
3. Receive base64 GLB (if <5MB)

**Example:**
```bash
# Step 1: Sync inference
RESPONSE=$(curl -s -X POST "$ENDPOINT_URL" \
  -d '{"operation": "sync", "inputs": {...}}')

JOB_ID=$(echo $RESPONSE | jq -r '.job_id')

# Step 2: Immediate download (NEW - works for sync AND async)
DOWNLOAD=$(curl -s -X POST "$ENDPOINT_URL" \
  -d "{\"operation\": \"download\", \"job_id\": \"$JOB_ID\"}")

# Step 3: Decode and save
echo $DOWNLOAD | jq -r '.data' | base64 -d > output.glb
```

**Response (Small File):**
```json
{
  "status": "success",
  "job_id": "550e8400-...",
  "size_mb": 3.2,
  "encoding": "base64",
  "data": "base64_glb_data..."
}
```

**Response (Large File):**
```json
{
  "error": "File too large for immediate download: 45.3MB",
  "error_code": "FILE_TOO_LARGE",
  "suggestion": "Poll upload_status endpoint for S3 download URL"
}
```

---

### Option B: S3 Download (Persistent Storage)

**Best For:**
- Large files (>=5MB)
- Persistent storage (30 days)
- Sharing results
- Async jobs

**How it works:**
1. Inference completes → get upload_id
2. Poll upload_status (2-3 seconds)
3. Download from S3 presigned URL

**Example:**
```python
# Step 1: Get upload_id
upload_id = sync_response['storage']['s3_upload_id']

# Step 2: Poll until complete
while True:
    status = requests.post(url, json={
        "operation": "upload_status",
        "upload_id": upload_id
    }).json()
    
    if status['status'] == 'completed':
        download_url = status['download_url']
        break
    time.sleep(1)

# Step 3: Download from S3
glb_data = requests.get(download_url).content
```

**Presigned URL:**
- Valid for: 24 hours (default, configurable)
- Can regenerate: Call upload_status again
- NEW in V4.0: Configurable via S3_PRESIGNED_URL_EXPIRATION

---

## Workflow Decision Matrix (NEW)

### When to Use Sync vs Async?

**Use Sync when:**
- ✅ Single images
- ✅ Need immediate results
- ✅ Resolution ≤ 1024
- ✅ Client can wait 20-30s

**Use Async when:**
- ✅ Batch processing
- ✅ High resolution (1536)
- ✅ Background processing
- ✅ Don't need immediate results

### When to Use Immediate vs S3 Download?

**Use Immediate Download when:**
- ✅ File <5MB
- ✅ Need instant access
- ✅ Processing in pipeline
- ✅ Temporary results

**Use S3 Download when:**
- ✅ File >=5MB
- ✅ Need persistent storage
- ✅ Sharing with others
- ✅ Archival purposes

---

## Complete Examples

### Example 1: Sync with Immediate Download

```python
import requests
import base64
from PIL import Image
from io import BytesIO

# Encode image
image = Image.open("object.png")
buffer = BytesIO()
image.save(buffer, format='PNG')
image_b64 = base64.b64encode(buffer.getvalue()).decode()

# Sync inference
response = requests.post(
    ENDPOINT_URL,
    headers={"Authorization": f"Bearer {HF_TOKEN}"},
    json={
        "operation": "sync",
        "inputs": {"image": image_b64, "mode": "rgba"},
        "parameters": {"resolution": "1024", "seed": 42}
    }
)

result = response.json()

# Check for validation errors
if "error_code" in result:
    print(f"Error: {result['error_code']}")
    print(f"Details: {result.get('details', {})}")
    exit(1)

job_id = result['job_id']

# Immediate download
download_response = requests.post(
    ENDPOINT_URL,
    headers={"Authorization": f"Bearer {HF_TOKEN}"},
    json={"operation": "download", "job_id": job_id}
)

download_result = download_response.json()

if download_result['status'] == 'success':
    # Small file - decode base64
    glb_data = base64.b64decode(download_result['data'])
    with open('output.glb', 'wb') as f:
        f.write(glb_data)
    print(f"✅ Downloaded: {download_result['size_mb']:.2f}MB")
else:
    # Large file - use S3
    print("File too large, using S3 download...")
    # ... (see Example 2)
```

---

### Example 2: Sync with S3 Download

```python
import requests
import time

# Sync inference (same as Example 1)
response = requests.post(
    ENDPOINT_URL,
    headers={"Authorization": f"Bearer {HF_TOKEN}"},
    json={
        "operation": "sync",
        "inputs": {"image_url": "https://example.com/photo.jpg", "mode": "auto"},
        "parameters": {"resolution": "1536"}
    }
)

result = response.json()
upload_id = result['storage']['s3_upload_id']

# Poll upload status
print("Waiting for S3 upload...")
while True:
    status = requests.post(
        ENDPOINT_URL,
        headers={"Authorization": f"Bearer {HF_TOKEN}"},
        json={"operation": "upload_status", "upload_id": upload_id}
    ).json()
    
    if status['status'] == 'completed':
        download_url = status['download_url']
        print("✅ S3 upload complete!")
        break
    elif status['status'] in ['failed', 'failed_permanent']:
        print(f"❌ Upload failed: {status.get('error')}")
        exit(1)
    
    time.sleep(1)

# Download from S3
glb_response = requests.get(download_url)
with open('output.glb', 'wb') as f:
    f.write(glb_response.content)

print(f"✅ Downloaded from S3: {len(glb_response.content)/1e6:.2f}MB")
```

---

### Example 3: Async Job with S3

```python
# Submit async job
async_response = requests.post(
    ENDPOINT_URL,
    headers={"Authorization": f"Bearer {HF_TOKEN}"},
    json={
        "operation": "async",
        "inputs": {
            "image_url": "s3://my-bucket/inputs/object.jpg",
            "mask_url": "s3://my-bucket/inputs/mask.png",
            "mode": "rgb+mask"
        },
        "parameters": {"resolution": "1024"}
    }
)

job_id = async_response.json()['job_id']
print(f"📋 Job submitted: {job_id}")

# Poll job status (NEW in V4.0 - unified tracking)
while True:
    job_status = requests.post(
        ENDPOINT_URL,
        headers={"Authorization": f"Bearer {HF_TOKEN}"},
        json={"operation": "status", "job_id": job_id}
    ).json()
    
    if job_status['status'] == 'completed':
        upload_id = job_status['uploads']['glb']
        break
    elif job_status['status'] == 'failed':
        print(f"❌ Job failed: {job_status.get('error')}")
        exit(1)
    
    print(f"⏳ Status: {job_status['status']}")
    time.sleep(2)

# Get S3 download URL (same as sync)
upload_status = requests.post(
    ENDPOINT_URL,
    headers={"Authorization": f"Bearer {HF_TOKEN}"},
    json={"operation": "upload_status", "upload_id": upload_id}
).json()

download_url = upload_status['download_url']

# Download
glb_data = requests.get(download_url).content
with open('output.glb', 'wb') as f:
    f.write(glb_data)
```

---

## Parameter Validation (NEW)

All parameters validated before inference. See **Trellis.2-4.0-Parameters-Reference.md** for complete specifications.

**Common Validation Errors:**

```python
# Invalid resolution
{"resolution": "2048"}  # ERROR: INVALID_RESOLUTION

# Seed out of range
{"seed": -1}  # ERROR: PARAMETER_OUT_OF_RANGE

# Invalid texture size
{"texture_size": 3000}  # ERROR: INVALID_PARAMETER
```

---

## Error Handling

See **Trellis.2-4.0-Error-Reference.md** for complete error catalog.

**All errors include:**
- error_code: Machine-readable
- error: Human-readable
- details: Context dictionary
- suggestion: How to fix

**Example Error Handling:**
```python
response = requests.post(url, json=payload)
result = response.json()

if "error_code" in result:
    print(f"Error: {result['error_code']}")
    print(f"Message: {result['error']}")
    print(f"Details: {result.get('details', {})}")
    print(f"Suggestion: {result.get('suggestion', 'N/A')}")
    
    # Handle specific errors
    if result['error_code'] == 'IMAGE_TOO_LARGE':
        # Downscale and retry
        pass
    elif result['error_code'] == 'INVALID_RESOLUTION':
        # Fix resolution and retry
        pass
```

---

## Migration from V3.1

### Breaking Changes

**Job IDs:** Sync jobs now use UUIDs (was 8-char)
```python
# V3.1
job_id = "abc12345"  # 8 characters

# V4.0
job_id = "550e8400-e29b-41d4-a716-446655440000"  # UUID
```

**Error Format:** Now includes error_code
```python
# V3.1
{"error": "Invalid resolution"}

# V4.0
{
  "error": "Invalid resolution: 2048",
  "error_code": "INVALID_RESOLUTION",
  "details": {...},
  "suggestion": "..."
}
```

### Compatible Changes

- Download endpoint now works for async jobs
- Status endpoint now works for sync jobs
- S3 URL expiration configurable
- Input validation catches errors early

---

## Best Practices

### 1. Always Validate Before Sending
```python
# Check image size
if max(image.size) > 4096:
    image.thumbnail((4096, 4096), Image.LANCZOS)

# Validate parameters
valid_resolutions = ["512", "1024", "1536"]
assert resolution in valid_resolutions
```

### 2. Handle Both Download Methods
```python
# Try immediate download first
download_response = requests.post(url, json={"operation": "download", "job_id": job_id})

if download_response.json().get('status') == 'success':
    # Small file - use base64
    glb_data = base64.b64decode(download_response.json()['data'])
else:
    # Large file - use S3
    # ... poll upload_status
```

### 3. Implement Retry Logic
```python
from requests.adapters import HTTPAdapter
from requests.packages.urllib3.util.retry import Retry

session = requests.Session()
retry = Retry(total=5, backoff_factor=1, status_forcelist=[500, 502, 503, 504])
adapter = HTTPAdapter(max_retries=retry)
session.mount('https://', adapter)
```

### 4. Parse Error Codes
```python
if "error_code" in response:
    if response['error_code'] in CLIENT_ERRORS:
        # Fix request and retry
        fix_request()
    elif response['error_code'] in SERVER_ERRORS:
        # Retry with backoff
        retry_with_backoff()
```

---

**Document Version:** 4.0  
**Status:** Authoritative Reference  
**Last Updated:** 2025-12-28
