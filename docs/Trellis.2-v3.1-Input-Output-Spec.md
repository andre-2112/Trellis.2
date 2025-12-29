# TRELLIS 2 Input/Output Data Flow Specification

**Version:** 3.1  
**Date:** 2025-12-28  
**Status:** Production Ready - Complete Data Flow

---

## Overview

This document provides a comprehensive explanation of how input data (images, masks) is passed to TRELLIS 2 and how output data (3D models) is retrieved, covering all supported methods and architectures.

**Key Changes in V3.1:**
- ✅ Added direct download endpoint for immediate GLB retrieval
- ✅ Clarified that local_path is not directly accessible to users
- ✅ Documented complete input/output data flow
- ✅ S3 serves as persistent storage, local download for immediate access

---

## Architecture V3.1 - Complete Data Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                        USER / CLIENT                             │
└─────────────────────────────────────────────────────────────────┘
                            │
                            │ [INPUT OPTIONS]
                            │ 1. Base64 image data (embedded in JSON)
                            │ 2. HTTP/HTTPS URL (public)
                            │ 3. S3 URL (private with credentials)
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                   HuggingFace Inference Endpoint                 │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  [INPUT PROCESSING]                                              │
│  • Base64 → decode → PIL Image                                  │
│  • HTTP URL → download → PIL Image                              │
│  • S3 URL → download via boto3 → PIL Image                      │
│  • Validate & preprocess (combine RGB+mask if needed)           │
│                                                                   │
│  [INFERENCE]                                                     │
│  • Run TRELLIS 2 pipeline                                       │
│  • Generate mesh + latents                                      │
│                                                                   │
│  [OUTPUT GENERATION]                                             │
│  • Export to GLB (local: /tmp/outputs/{job_id}/output.glb)     │
│  • Generate job_id for tracking                                 │
│                                                                   │
│  [DUAL OUTPUT PATH]                                              │
│  ┌─────────────────────┬─────────────────────┐                 │
│  │   Local Storage     │    S3 Storage       │                 │
│  │   (Immediate)       │    (Persistent)     │                 │
│  ├─────────────────────┼─────────────────────┤                 │
│  │ /tmp/outputs/...    │ Async upload        │                 │
│  │ Available: Now      │ Available: 2-3s     │                 │
│  │ Retention: 1 hour   │ Retention: 30 days  │                 │
│  │ Access: /download   │ Access: presigned   │                 │
│  └─────────────────────┴─────────────────────┘                 │
│                                                                   │
└───────────────────────────┬───────────────────────────────────────┘
                            │
                            │ [OUTPUT OPTIONS]
                            │ 1. Direct download: GET /download/{job_id}
                            │ 2. S3 presigned URL (after upload complete)
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                        USER / CLIENT                             │
│  • Download GLB immediately via /download/{job_id}              │
│  • OR wait 2-3s and download via S3 presigned URL              │
└─────────────────────────────────────────────────────────────────┘
```

---

## Input Methods

### Method 1: Base64 Encoded Image (Embedded in JSON)

**Use Case:** Small images, simple integrations, no external storage

**Format:**
```json
{
  "operation": "sync",
  "inputs": {
    "image": "iVBORw0KGgoAAAANSUhEUg...(base64 data)...",
    "mode": "rgba"
  },
  "parameters": {
    "resolution": "1024"
  }
}
```

**Creating Base64 Image:**

**Python:**
```python
from PIL import Image
import base64
from io import BytesIO

# Load image
image = Image.open("input.png")

# Convert to base64
buffer = BytesIO()
image.save(buffer, format='PNG')
image_b64 = base64.b64encode(buffer.getvalue()).decode('utf-8')

print(image_b64)
```

**Bash:**
```bash
# Single image
IMAGE_B64=$(base64 -w 0 input.png)

# Use in curl
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"operation\": \"sync\",
    \"inputs\": {
      \"image\": \"$IMAGE_B64\",
      \"mode\": \"rgba\"
    }
  }"
```

**Limits:**
- Max recommended: 10MB original (~13.3MB base64)
- Larger images may cause timeout or payload size limits

---

### Method 2: HTTP/HTTPS URL (Public)

**Use Case:** Images hosted on public web servers, CDNs

**Format:**
```json
{
  "operation": "sync",
  "inputs": {
    "image_url": "https://example.com/images/object.png",
    "mode": "rgba"
  },
  "parameters": {
    "resolution": "1024"
  }
}
```

**Curl Example:**
```bash
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "operation": "sync",
    "inputs": {
      "image_url": "https://example.com/object.png",
      "mode": "auto"
    },
    "parameters": {
      "resolution": "512"
    }
  }'
```

**Requirements:**
- URL must be publicly accessible (no authentication)
- Must return image with proper Content-Type
- Supports: PNG, JPG, JPEG, WEBP
- Timeout: 30 seconds for download

---

### Method 3: S3 URL (Private with Credentials)

**Use Case:** Private buckets, secure storage, large files

**Format:**
```json
{
  "operation": "sync",
  "inputs": {
    "image_url": "s3://my-bucket/inputs/object.jpg",
    "mask_url": "s3://my-bucket/inputs/mask.png",
    "mode": "rgb+mask"
  },
  "parameters": {
    "resolution": "1024"
  }
}
```

**Requirements:**
- Endpoint must have S3_BUCKET_NAME, AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY configured
- Bucket must allow access from endpoint's IAM credentials
- Supports both s3:// URLs and https://bucket.s3.region.amazonaws.com URLs

**Curl Example:**
```bash
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "operation": "sync",
    "inputs": {
      "image_url": "s3://my-images/product.jpg",
      "mask_url": "s3://my-images/mask.png",
      "mode": "rgb+mask"
    },
    "parameters": {
      "resolution": "1024"
    }
  }'
```

---

### Input Method Comparison

| Method | Payload Size | Setup Complexity | Speed | Max File Size | Best For |
|--------|--------------|------------------|-------|---------------|----------|
| Base64 | Large (~33% overhead) | Low | Fast | ~10MB | Small files, simple integration |
| HTTP URL | Small | Low | Medium | Unlimited | Public images, CDN |
| S3 URL | Small | Medium | Fast | Unlimited | Private data, production |

---

## Input Modes (How to Pass Mask)

### Mode 1: RGBA (Single Image with Alpha Channel)

**Single base64 image:**
```json
{
  "inputs": {
    "image": "base64_rgba_png_data",
    "mode": "rgba"
  }
}
```

**Single URL:**
```json
{
  "inputs": {
    "image_url": "https://example.com/object_rgba.png",
    "mode": "rgba"
  }
}
```

**Requirements:**
- Image must be PNG with RGBA mode
- Alpha channel = mask (0 = transparent, 255 = opaque)

---

### Mode 2: RGB + Auto Background Removal

**No mask needed:**
```json
{
  "inputs": {
    "image": "base64_rgb_jpg_data",
    "mode": "auto"
  }
}
```

**Or with URL:**
```json
{
  "inputs": {
    "image_url": "https://example.com/photo.jpg",
    "mode": "auto"
  }
}
```

**How it works:**
- Built-in rembg removes background automatically
- Slightly slower (adds ~0.5-1s)
- Works with RGB images (JPG, PNG)

---

### Mode 3: RGB + Separate Mask

**Two base64 images:**
```json
{
  "inputs": {
    "image": "base64_rgb_data",
    "mask": "base64_mask_data",
    "mode": "rgb+mask"
  }
}
```

**Two URLs (can mix):**
```json
{
  "inputs": {
    "image_url": "https://example.com/photo.jpg",
    "mask_url": "s3://my-bucket/masks/mask.png",
    "mode": "rgb+mask"
  }
}
```

**Requirements:**
- RGB image: JPG or PNG (no alpha)
- Mask: Grayscale PNG (L mode)
- Sizes must match (or mask will be resized)

---

## Output Methods (V3.1 - Two Options)

### Option A: Immediate Download (Local Storage)

**Best for:** Sync inference, immediate processing, temporary files

**Flow:**
1. Send sync inference request
2. Receive response with `job_id`
3. **Immediately** download GLB via `/download/{job_id}`

**Step 1: Sync Inference**
```bash
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "operation": "sync",
    "inputs": {"image": "base64_data", "mode": "rgba"},
    "parameters": {"resolution": "1024"}
  }' \
  -o response.json
```

**Response:**
```json
{
  "job_id": "abc123ef",
  "glb_filename": "output_abc123ef.glb",
  "total_time": 24.6,
  "storage": {
    "local_available": true,
    "local_retention_seconds": 3600,
    "s3_enabled": true,
    "s3_status": "pending",
    "s3_upload_id": "upload_xyz789"
  }
}
```

**Step 2: Immediate Download** (NEW in V3.1)
```bash
# Extract job_id
JOB_ID=$(cat response.json | jq -r '.job_id')

# Download GLB immediately (no S3 wait!)
curl -X GET "$ENDPOINT_URL/download/$JOB_ID" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -o output.glb

# File is ready immediately!
ls -lh output.glb
```

**Characteristics:**
- ✅ **Immediate** - no waiting for S3 upload
- ✅ **Fast** - served from local SSD
- ✅ **Simple** - single GET request
- ⚠️ **Temporary** - deleted after 1 hour
- ⚠️ **Session-only** - not persistent across endpoint restarts

---

### Option B: S3 Download (Persistent Storage)

**Best for:** Async inference, persistent storage, sharing, long-term access

**Flow:**
1. Send sync/async inference request
2. Receive response with `upload_id`
3. Poll `upload_status` until complete (2-3 seconds)
4. Download via S3 presigned URL

**Step 1: Sync Inference** (same as above)

**Step 2: Wait for S3 Upload**
```bash
UPLOAD_ID=$(cat response.json | jq -r '.storage.s3_upload_id')

# Poll until upload complete (2-3 seconds)
while true; do
  STATUS=$(curl -s -X POST "$ENDPOINT_URL" \
    -H "Authorization: Bearer $HF_TOKEN" \
    -H "Content-Type: application/json" \
    -d "{\"operation\": \"upload_status\", \"upload_id\": \"$UPLOAD_ID\"}" \
    | jq -r '.status')
  
  echo "Upload status: $STATUS"
  
  if [ "$STATUS" = "completed" ]; then
    break
  fi
  
  sleep 1
done
```

**Step 3: Get S3 Download URL**
```bash
# Get presigned URL
DOWNLOAD_URL=$(curl -s -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"operation\": \"upload_status\", \"upload_id\": \"$UPLOAD_ID\"}" \
  | jq -r '.download_url')

# Download from S3
curl -X GET "$DOWNLOAD_URL" -o output.glb

# Or share URL directly (valid for 24 hours)
echo "Download URL: $DOWNLOAD_URL"
```

**Characteristics:**
- ✅ **Persistent** - 30 day retention
- ✅ **Shareable** - presigned URL works for anyone
- ✅ **Durable** - survives endpoint restarts
- ✅ **No endpoint load** - served from S3
- ⚠️ **Wait required** - 2-3 seconds for upload
- ⚠️ **S3 costs** - storage and transfer fees

---

## Complete Examples

### Example 1: Sync with Immediate Download (Fastest)

**Python:**
```python
import requests
import base64
from PIL import Image
from io import BytesIO

# Prepare image
image = Image.open("object.png")
buffer = BytesIO()
image.save(buffer, format='PNG')
image_b64 = base64.b64encode(buffer.getvalue()).decode()

# Sync inference
response = requests.post(
    f"{ENDPOINT_URL}",
    headers={"Authorization": f"Bearer {HF_TOKEN}"},
    json={
        "operation": "sync",
        "inputs": {"image": image_b64, "mode": "rgba"},
        "parameters": {"resolution": "1024"}
    }
)

result = response.json()
job_id = result['job_id']

print(f"✅ Inference complete in {result['total_time']:.2f}s")
print(f"📥 Downloading immediately...")

# Immediate download (NEW in V3.1)
glb_response = requests.get(
    f"{ENDPOINT_URL}/download/{job_id}",
    headers={"Authorization": f"Bearer {HF_TOKEN}"}
)

with open('output.glb', 'wb') as f:
    f.write(glb_response.content)

print(f"✅ Downloaded: output.glb ({len(glb_response.content)/1e6:.2f} MB)")
```

---

### Example 2: Sync with S3 Download (Persistent)

**Python:**
```python
import requests
import time

# Sync inference (same as Example 1)
response = requests.post(
    f"{ENDPOINT_URL}",
    headers={"Authorization": f"Bearer {HF_TOKEN}"},
    json={
        "operation": "sync",
        "inputs": {"image_url": "https://example.com/photo.jpg", "mode": "auto"},
        "parameters": {"resolution": "512"}
    }
)

result = response.json()
upload_id = result['storage']['s3_upload_id']

print(f"✅ Inference complete")
print(f"⏳ Waiting for S3 upload...")

# Poll upload status
while True:
    status_response = requests.post(
        f"{ENDPOINT_URL}",
        headers={"Authorization": f"Bearer {HF_TOKEN}"},
        json={"operation": "upload_status", "upload_id": upload_id}
    )
    
    status = status_response.json()
    
    if status['status'] == 'completed':
        download_url = status['download_url']
        print(f"✅ S3 upload complete!")
        print(f"📥 Download URL: {download_url[:80]}...")
        break
    elif status['status'] in ['failed', 'failed_permanent']:
        print(f"❌ Upload failed: {status.get('error')}")
        break
    
    time.sleep(1)

# Download from S3
glb_response = requests.get(download_url)
with open('output.glb', 'wb') as f:
    f.write(glb_response.content)

print(f"✅ Downloaded from S3: output.glb")
```

---

### Example 3: Async Job with S3 Retrieval

**Python:**
```python
import requests
import time

# Submit async job
response = requests.post(
    f"{ENDPOINT_URL}",
    headers={"Authorization": f"Bearer {HF_TOKEN}"},
    json={
        "operation": "async",
        "inputs": {
            "image_url": "s3://my-bucket/inputs/object.jpg",
            "mask_url": "s3://my-bucket/inputs/mask.png",
            "mode": "rgb+mask"
        },
        "parameters": {"resolution": "1536"}
    }
)

job_id = response.json()['job_id']
print(f"📋 Job submitted: {job_id}")

# Poll job status
while True:
    status_response = requests.post(
        f"{ENDPOINT_URL}",
        headers={"Authorization": f"Bearer {HF_TOKEN}"},
        json={"operation": "status", "job_id": job_id}
    )
    
    job_status = status_response.json()
    
    if job_status['status'] == 'completed':
        upload_id = job_status['uploads']['glb']
        print(f"✅ Job completed!")
        break
    elif job_status['status'] == 'failed':
        print(f"❌ Job failed: {job_status.get('error')}")
        exit(1)
    
    print(f"⏳ Status: {job_status['status']}")
    time.sleep(2)

# Get S3 download URL
upload_status = requests.post(
    f"{ENDPOINT_URL}",
    headers={"Authorization": f"Bearer {HF_TOKEN}"},
    json={"operation": "upload_status", "upload_id": upload_id}
).json()

download_url = upload_status['download_url']

# Download
glb_response = requests.get(download_url)
with open('output.glb', 'wb') as f:
    f.write(glb_response.content)

print(f"✅ Downloaded: output.glb")
```

---

### Example 4: All Three Input Modes

**Bash Script:**
```bash
#!/bin/bash

ENDPOINT_URL="your-endpoint-url"
HF_TOKEN="your-token"

echo "Testing All Three Input Modes"
echo "=============================="

# Mode 1: RGBA
echo -e "\n[1/3] Mode 1: RGBA (single file with alpha)"
IMAGE_B64=$(base64 -w 0 rgba_image.png)

RESPONSE=$(curl -s -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"operation\": \"sync\",
    \"inputs\": {\"image\": \"$IMAGE_B64\", \"mode\": \"rgba\"},
    \"parameters\": {\"resolution\": \"512\"}
  }")

JOB_ID=$(echo $RESPONSE | jq -r '.job_id')
curl -X GET "$ENDPOINT_URL/download/$JOB_ID" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -o mode1_output.glb

echo "✅ Mode 1 complete: mode1_output.glb"

# Mode 2: Auto
echo -e "\n[2/3] Mode 2: Auto background removal"
curl -s -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "operation": "sync",
    "inputs": {"image_url": "https://example.com/photo.jpg", "mode": "auto"},
    "parameters": {"resolution": "512"}
  }' | jq -r '.job_id' | xargs -I {} \
  curl -X GET "$ENDPOINT_URL/download/{}" \
    -H "Authorization: Bearer $HF_TOKEN" \
    -o mode2_output.glb

echo "✅ Mode 2 complete: mode2_output.glb"

# Mode 3: RGB + Mask
echo -e "\n[3/3] Mode 3: RGB + separate mask"
RGB_B64=$(base64 -w 0 rgb_image.jpg)
MASK_B64=$(base64 -w 0 mask.png)

RESPONSE=$(curl -s -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"operation\": \"sync\",
    \"inputs\": {
      \"image\": \"$RGB_B64\",
      \"mask\": \"$MASK_B64\",
      \"mode\": \"rgb+mask\"
    },
    \"parameters\": {\"resolution\": \"1024\"}
  }")

JOB_ID=$(echo $RESPONSE | jq -r '.job_id')
curl -X GET "$ENDPOINT_URL/download/$JOB_ID" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -o mode3_output.glb

echo "✅ Mode 3 complete: mode3_output.glb"

echo -e "\n=============================="
echo "All modes tested successfully!"
```

---

## Output Comparison: Local vs S3

| Feature | Local Download (/download/{job_id}) | S3 Download (presigned URL) |
|---------|-----------------------------------|----------------------------|
| **Availability** | Immediate (0s) | After upload (2-3s) |
| **Speed** | Very fast (local SSD) | Fast (S3 bandwidth) |
| **Retention** | 1 hour | 30 days |
| **Persistence** | Temporary | Durable |
| **Sharing** | Not shareable | Shareable URL |
| **Cost** | Included | S3 storage + transfer |
| **Best For** | Immediate processing | Long-term storage, sharing |

---

## Decision Matrix

### When to Use Local Download:
- ✅ Need immediate access
- ✅ Processing in pipeline (no storage needed)
- ✅ Temporary results
- ✅ Minimize costs

### When to Use S3 Download:
- ✅ Need persistent storage
- ✅ Sharing results with others
- ✅ Archiving outputs
- ✅ Async inference (no local guarantee)

### Recommended: Use Both!
```python
# Best practice: Try local first, fall back to S3

# 1. Try immediate local download
try:
    glb = requests.get(f"{ENDPOINT_URL}/download/{job_id}", timeout=5)
    if glb.status_code == 200:
        return glb.content
except:
    pass

# 2. Fall back to S3 if local failed
upload_id = result['storage']['s3_upload_id']
# ... poll upload_status and download from S3
```

---

## Architecture Changes: V3.0 → V3.1

### V3.0 Issues:
- ❌ Sync response included `glb_local_path` user couldn't access
- ❌ Only S3 download available (2-3s wait)
- ❌ No immediate download option

### V3.1 Improvements:
- ✅ Added `/download/{job_id}` endpoint for immediate retrieval
- ✅ Sync response includes `job_id` (user-actionable)
- ✅ Dual download path: immediate local OR persistent S3
- ✅ S3 remains as durable backup
- ✅ Clear documentation of data flow

---

**Document Version:** 3.1  
**Status:** Production Ready - Complete Input/Output Specification  
**Last Updated:** 2025-12-28
