# TRELLIS 2 Production Testing Guide

**Version:** 3.1  
**Date:** 2025-12-28  
**Status:** Production Ready - Comprehensive Testing

---

## Overview

This guide provides complete testing procedures for TRELLIS 2 deployments on HuggingFace Inference Endpoints. It covers:

- ✅ **Minimalist test handler** for initial verification
- ✅ **Full production handler** testing
- ✅ **All three input modes** (RGBA, RGB+auto, RGB+mask)
- ✅ **S3 integration** testing
- ✅ **Performance benchmarking**
- ✅ **Curl commands** for CLI testing
- ✅ **Python test scripts** for automation

---



---

## Input/Output Quick Reference

**📖 For complete documentation, see:** `TRELLIS2_Input_Output_Specification_v3.1.md`

### How to Encode Image Input

**Python:**
```python
from PIL import Image
import base64
from io import BytesIO

# Load and encode image
image = Image.open("object.png")
buffer = BytesIO()
image.save(buffer, format='PNG')
image_b64 = base64.b64encode(buffer.getvalue()).decode()

# Use in request
payload = {
    "operation": "sync",
    "inputs": {"image": image_b64, "mode": "rgba"},
    "parameters": {"resolution": "1024"}
}
```

**Bash:**
```bash
# Encode image to base64
IMAGE_B64=$(base64 -w 0 object.png)

# Use in curl
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \\"operation\\": \\"sync\\",
    \\"inputs\\": {\\"image\\": \\"$IMAGE_B64\\", \\"mode\\": \\"rgba\\"},
    \\"parameters\\": {\\"resolution\\": \\"1024\\"}
  }"
```

### How to Decode GLB Output (NEW in V3.1)

**Method 1: Immediate Download (Small Files <5MB)**

```python
import requests
import base64

# Get job_id from sync response
job_id = response.json()['job_id']

# Request download
download_response = requests.post(
    ENDPOINT_URL,
    headers={"Authorization": f"Bearer {HF_TOKEN}"},
    json={"operation": "download", "job_id": job_id}
)

result = download_response.json()

if result['status'] == 'success':
    # Decode base64 and save
    glb_data = base64.b64decode(result['data'])
    with open('output.glb', 'wb') as f:
        f.write(glb_data)
    print(f"✅ Downloaded: {result['size_mb']:.2f} MB")
else:
    # File too large, use S3 instead
    print("File requires S3 download")
```

**Bash:**
```bash
# Get job_id from response
JOB_ID=$(cat response.json | jq -r '.job_id')

# Download
RESPONSE=$(curl -s -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\\"operation\\": \\"download\\", \\"job_id\\": \\"$JOB_ID\\"}")

STATUS=$(echo $RESPONSE | jq -r '.status')

if [ "$STATUS" = "success" ]; then
  # Decode and save
  echo $RESPONSE | jq -r '.data' | base64 -d > output.glb
  echo "✅ Downloaded output.glb"
fi
```

**Method 2: S3 Download (Large Files or Persistent Storage)**

```python
import requests
import time

# Get upload_id from sync response
upload_id = response.json()['storage']['s3_upload_id']

# Poll until upload complete
while True:
    status = requests.post(
        ENDPOINT_URL,
        headers={"Authorization": f"Bearer {HF_TOKEN}"},
        json={"operation": "upload_status", "upload_id": upload_id}
    ).json()
    
    if status['status'] == 'completed':
        download_url = status['download_url']
        break
    time.sleep(1)

# Download from S3
glb_data = requests.get(download_url).content
with open('output.glb', 'wb') as f:
    f.write(glb_data)
```

---

## Table of Contents

1. [Testing Strategy](#testing-strategy)
2. [Phase 1: Minimalist Handler Testing](#phase-1-minimalist-handler-testing)
3. [Phase 2: Production Handler Testing](#phase-2-production-handler-testing)
4. [Test Payloads Reference](#test-payloads-reference)
5. [Curl Commands Reference](#curl-commands-reference)
6. [Python Test Scripts](#python-test-scripts)
7. [Performance Benchmarking](#performance-benchmarking)
8. [Troubleshooting Test Failures](#troubleshooting-test-failures)

---

## Testing Strategy

### Two-Phase Testing Approach

**Phase 1: Minimalist Handler (`handler_test_v3.0.py`)**
- Purpose: Verify environment setup and model installation
- Duration: ~5-10 minutes
- Scope: Basic functionality only
- When: First deployment, after dependency changes

**Phase 2: Production Handler (`handler_v3.0.py`)**
- Purpose: Full feature testing including S3
- Duration: ~15-30 minutes
- Scope: All features and integrations
- When: Before production, after code changes

---

## Phase 1: Minimalist Handler Testing

### Setup

Deploy the minimalist test handler:

```bash
# Copy test handler
cp handler_test_v3.0.py handler.py

# Deploy to HuggingFace with requirements_v3.0.txt
# (Use HuggingFace UI or CLI)
```

---

### Test 1.1: Health Check

**Purpose:** Verify handler is loaded and ready

**Curl Command:**
```bash
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "health"}'
```

**Expected Response:**
```json
{
  "status": "healthy",
  "handler": "minimalist-test",
  "version": "3.0-test",
  "model_loaded": true,
  "device": "cuda",
  "cuda_available": true,
  "test_operations": [
    "test_model_load",
    "test_inference",
    "test_mode1",
    "test_mode2",
    "test_mode3"
  ]
}
```

**Success Criteria:**
- ✅ status = "healthy"
- ✅ model_loaded = true
- ✅ cuda_available = true

---

### Test 1.2: Model Loading

**Purpose:** Verify TRELLIS 2 can be downloaded and loaded

**Curl Command:**
```bash
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "test_model_load"}' \
  -o test_model_load.json

cat test_model_load.json | jq '.'
```

**Expected Response:**
```json
{
  "status": "success",
  "test": "model_load",
  "model_loaded": true,
  "device": "cuda",
  "load_time": 105.3,
  "message": "✅ Model loaded successfully"
}
```

**Success Criteria:**
- ✅ status = "success"
- ✅ model_loaded = true
- ✅ load_time < 180s (first time includes download)

**If First Load:**
- Model download: ~2-5 minutes (16.2GB)
- Model loading: ~105s
- Total: ~3-7 minutes

**If Cached:**
- Model loading: ~2-5s (using cache)

---

### Test 1.3: Basic Inference (512³)

**Purpose:** Verify inference works at low resolution

**Curl Command:**
```bash
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "test_inference", "resolution": "512"}' \
  -o test_inference_512.json

cat test_inference_512.json | jq '.'
```

**Expected Response:**
```json
{
  "status": "success",
  "test": "inference",
  "resolution": "512",
  "inference_time": 3.8,
  "mesh": {
    "vertices": 12456,
    "faces": 23891
  },
  "output": {
    "path": "/tmp/test_output.glb",
    "size_mb": 2.1
  },
  "message": "✅ Inference completed in 3.8s"
}
```

**Success Criteria:**
- ✅ status = "success"
- ✅ inference_time < 10s (A10G), < 5s (A100)
- ✅ mesh has vertices and faces
- ✅ output GLB file created

---

### Test 1.4: Standard Inference (1024³)

**Purpose:** Verify inference at production resolution

**Curl Command:**
```bash
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "test_inference", "resolution": "1024"}' \
  -o test_inference_1024.json
```

**Expected Response:**
```json
{
  "status": "success",
  "test": "inference",
  "resolution": "1024",
  "inference_time": 17.3,
  "mesh": {
    "vertices": 45678,
    "faces": 89234
  },
  "output": {
    "path": "/tmp/test_output.glb",
    "size_mb": 8.5
  },
  "message": "✅ Inference completed in 17.3s"
}
```

**Success Criteria:**
- ✅ status = "success"
- ✅ inference_time < 30s (A10G), < 20s (A100)
- ✅ Higher vertex/face count than 512³

---

### Test 1.5: Mode 1 (RGBA)

**Purpose:** Verify RGBA input mode

**Curl Command:**
```bash
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "test_mode1"}' \
  -o test_mode1.json
```

**Expected Response:**
```json
{
  "status": "success",
  "test": "mode1_rgba",
  "input_mode": "RGBA",
  "image_size": [512, 512],
  "alpha_range": [0, 255],
  "inference_time": 3.5,
  "mesh": {
    "vertices": 12345,
    "faces": 23456
  },
  "message": "✅ Mode 1 (RGBA) test passed"
}
```

**Success Criteria:**
- ✅ status = "success"
- ✅ input_mode = "RGBA"
- ✅ alpha_range shows variation [0, 255]

---

### Test 1.6: Mode 2 (Auto Background Removal)

**Purpose:** Verify auto background removal

**Curl Command:**
```bash
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "test_mode2"}' \
  -o test_mode2.json
```

**Expected Response:**
```json
{
  "status": "success",
  "test": "mode2_auto",
  "input_mode": "RGB + auto removal",
  "image_size": [512, 512],
  "preprocess_image": true,
  "inference_time": 4.2,
  "mesh": {
    "vertices": 11234,
    "faces": 21345
  },
  "message": "✅ Mode 2 (auto removal) test passed"
}
```

**Success Criteria:**
- ✅ status = "success"
- ✅ preprocess_image = true
- ✅ Slightly longer inference time (includes rembg)

---

### Test 1.7: Mode 3 (RGB + Mask)

**Purpose:** Verify RGB + separate mask mode

**Curl Command:**
```bash
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "test_mode3"}' \
  -o test_mode3.json
```

**Expected Response:**
```json
{
  "status": "success",
  "test": "mode3_rgb_mask",
  "input_mode": "RGB + separate mask",
  "image_size": [512, 512],
  "mask_size": [512, 512],
  "combined_mode": "RGBA",
  "inference_time": 3.7,
  "mesh": {
    "vertices": 12567,
    "faces": 23789
  },
  "message": "✅ Mode 3 (RGB + mask) test passed"
}
```

**Success Criteria:**
- ✅ status = "success"
- ✅ combined_mode = "RGBA"
- ✅ Mask properly combined with RGB

---

### Phase 1 Summary Script

Run all minimalist tests:

```bash
#!/bin/bash

echo "TRELLIS 2 Minimalist Handler Test Suite"
echo "========================================"

ENDPOINT_URL="your-endpoint-url"
HF_TOKEN="your-token"

# Test 1: Health
echo -e "\n[1/7] Health Check..."
curl -s -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "health"}' | jq -r '.status'

# Test 2: Model Load
echo -e "\n[2/7] Model Load Test..."
curl -s -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "test_model_load"}' | jq -r '.message'

# Test 3: Inference 512
echo -e "\n[3/7] Inference Test (512³)..."
curl -s -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "test_inference", "resolution": "512"}' | jq -r '.message'

# Test 4: Inference 1024
echo -e "\n[4/7] Inference Test (1024³)..."
curl -s -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "test_inference", "resolution": "1024"}' | jq -r '.message'

# Test 5: Mode 1
echo -e "\n[5/7] Mode 1 Test (RGBA)..."
curl -s -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "test_mode1"}' | jq -r '.message'

# Test 6: Mode 2
echo -e "\n[6/7] Mode 2 Test (Auto)..."
curl -s -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "test_mode2"}' | jq -r '.message'

# Test 7: Mode 3
echo -e "\n[7/7] Mode 3 Test (RGB+Mask)..."
curl -s -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "test_mode3"}' | jq -r '.message'

echo -e "\n========================================"
echo "Phase 1 Testing Complete!"
```

**Expected Output:**
```
TRELLIS 2 Minimalist Handler Test Suite
========================================

[1/7] Health Check...
healthy

[2/7] Model Load Test...
✅ Model loaded successfully

[3/7] Inference Test (512³)...
✅ Inference completed in 3.8s

[4/7] Inference Test (1024³)...
✅ Inference completed in 17.3s

[5/7] Mode 1 Test (RGBA)...
✅ Mode 1 (RGBA) test passed

[6/7] Mode 2 Test (Auto)...
✅ Mode 2 (auto removal) test passed

[7/7] Mode 3 Test (RGB+Mask)...
✅ Mode 3 (RGB + mask) test passed

========================================
Phase 1 Testing Complete!
```

---

## Phase 2: Production Handler Testing

### Setup

Replace minimalist handler with production handler:

```bash
# Copy production handler
cp handler_v3.0.py handler.py

# Deploy to HuggingFace
# Configure S3 environment variables if testing S3 integration
```

---

### Test 2.1: Health Check (Production)

**Curl Command:**
```bash
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "health"}'
```

**Expected Response:**
```json
{
  "status": "healthy",
  "model_loaded": true,
  "s3_enabled": true,
  "upload_queue_size": 0,
  "version": "3.0"
}
```

**Success Criteria:**
- ✅ status = "healthy"
- ✅ model_loaded = true
- ✅ s3_enabled = true (if S3 configured)

---

### Test 2.2: Sync Inference with Immediate Download (V3.1)

**Purpose:** Verify sync inference and immediate file download

**Complete Example:**

```bash
# Step 1: Encode image
IMAGE_B64=$(python3 << 'PYTHON'
from PIL import Image, ImageDraw
import base64
from io import BytesIO

# Create test RGBA image
img = Image.new('RGB', (512, 512), 'red')
mask = Image.new('L', (512, 512), 0)
draw = ImageDraw.Draw(mask)
draw.ellipse([100, 100, 412, 412], fill=255)

r, g, b = img.split()
rgba = Image.merge('RGBA', (r, g, b, mask))

buffer = BytesIO()
rgba.save(buffer, format='PNG')
print(base64.b64encode(buffer.getvalue()).decode())
PYTHON
)

# Step 2: Send inference request
RESPONSE=$(curl -s -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \\"operation\\": \\"sync\\",
    \\"inputs\\": {\\"image\\": \\"$IMAGE_B64\\", \\"mode\\": \\"rgba\\"},
    \\"parameters\\": {\\"resolution\\": \\"1024\\"}
  }" | tee response.json)

echo "Inference Response:"
echo $RESPONSE | jq '{job_id, total_time, storage}'

# Step 3: Immediate download
JOB_ID=$(echo $RESPONSE | jq -r '.job_id')

echo "\nDownloading GLB..."
DOWNLOAD_RESPONSE=$(curl -s -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\\"operation\\": \\"download\\", \\"job_id\\": \\"$JOB_ID\\"}")

DOWNLOAD_STATUS=$(echo $DOWNLOAD_RESPONSE | jq -r '.status')

if [ "$DOWNLOAD_STATUS" = "success" ]; then
  # Small file - decode base64
  echo $DOWNLOAD_RESPONSE | jq -r '.data' | base64 -d > output.glb
  SIZE=$(echo $DOWNLOAD_RESPONSE | jq -r '.size_mb')
  echo "✅ Downloaded: output.glb ($SIZE MB)"
else
  # Large file - use S3
  echo "File too large for immediate download"
  echo "Use S3 download method (see Test 2.3)"
fi
```

**Expected Response (Sync):**
```json
{
  "job_id": "abc123ef",
  "glb_filename": "output_abc123ef.glb",
  "total_time": 24.6,
  "storage": {
    "local_available": true,
    "local_path": "/tmp/outputs/output_abc123ef.glb",
    "local_retention_seconds": 3600,
    "s3_enabled": true,
    "s3_status": "pending",
    "s3_upload_id": "upload_xyz789"
  },
  "download_endpoint": "/download/abc123ef",
  "message": "Use /download/{job_id} for immediate download or poll upload_status for S3 URL"
}
```

**Expected Response (Download - Small File):**
```json
{
  "status": "success",
  "job_id": "abc123ef",
  "filename": "output_abc123ef.glb",
  "size_mb": 3.2,
  "encoding": "base64",
  "data": "base64_glb_data...",
  "message": "Decode base64 data and save as .glb file"
}
```

**Success Criteria:**
- ✅ Sync response time < 30s
- ✅ job_id present in response
- ✅ Download returns success for files <5MB
- ✅ GLB file saved correctly (can open in viewer)

---

### Test 2.3: Upload Status Check

**Purpose:** Verify S3 upload status endpoint

**Curl Command:**
```bash
# Extract upload_id from previous response
UPLOAD_ID=$(cat sync_response.json | jq -r '.storage.s3_upload_id')

# Check status
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"operation\": \"upload_status\", \"upload_id\": \"$UPLOAD_ID\"}" | jq '.'
```

**Expected Response (Uploading):**
```json
{
  "upload_id": "upload_xyz789",
  "status": "uploading",
  "progress": 0.65,
  "bytes_uploaded": 22000000,
  "bytes_total": 34000000,
  "started_at": "2025-12-28T22:31:20Z"
}
```

**Expected Response (Completed):**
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

**Success Criteria:**
- ✅ status progresses: pending → uploading → completed
- ✅ s3_url present when completed
- ✅ download_url is presigned URL

---

### Test 2.4: Wait for Upload Completion

**Bash Script:**
```bash
#!/bin/bash

UPLOAD_ID=$(cat sync_response.json | jq -r '.storage.s3_upload_id')

echo "Waiting for upload $UPLOAD_ID to complete..."

for i in {1..60}; do
  RESPONSE=$(curl -s -X POST "$ENDPOINT_URL" \
    -H "Authorization: Bearer $HF_TOKEN" \
    -H "Content-Type: application/json" \
    -d "{\"operation\": \"upload_status\", \"upload_id\": \"$UPLOAD_ID\"}")
  
  STATUS=$(echo $RESPONSE | jq -r '.status')
  
  echo "[$i/60] Status: $STATUS"
  
  if [ "$STATUS" = "completed" ]; then
    echo "✅ Upload completed!"
    echo $RESPONSE | jq '{s3_url, download_url}'
    exit 0
  elif [ "$STATUS" = "failed" ] || [ "$STATUS" = "failed_permanent" ]; then
    echo "❌ Upload failed!"
    echo $RESPONSE | jq '.error'
    exit 1
  fi
  
  sleep 1
done

echo "⏰ Timeout waiting for upload"
exit 1
```

---

### Test 2.5: All Three Input Modes (Production)

**Python Test Script:**
```python
#!/usr/bin/env python3
"""
Test all three input modes with production handler
"""
import requests
import base64
from PIL import Image, ImageDraw
from io import BytesIO
import os

ENDPOINT_URL = os.environ['ENDPOINT_URL']
HF_TOKEN = os.environ['HF_TOKEN']

def create_rgba_image():
    """Create RGBA test image"""
    img = Image.new('RGB', (512, 512), 'red')
    mask = Image.new('L', (512, 512), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse([100, 100, 412, 412], fill=255)
    r, g, b = img.split()
    rgba = Image.merge('RGBA', (r, g, b, mask))
    
    buffer = BytesIO()
    rgba.save(buffer, format='PNG')
    return base64.b64encode(buffer.getvalue()).decode()

def create_rgb_image():
    """Create RGB test image"""
    img = Image.new('RGB', (512, 512), 'blue')
    buffer = BytesIO()
    img.save(buffer, format='JPEG')
    return base64.b64encode(buffer.getvalue()).decode()

def create_mask():
    """Create mask image"""
    mask = Image.new('L', (512, 512), 0)
    draw = ImageDraw.Draw(mask)
    draw.rectangle([128, 128, 384, 384], fill=255)
    buffer = BytesIO()
    mask.save(buffer, format='PNG')
    return base64.b64encode(buffer.getvalue()).decode()

def test_mode1():
    """Test Mode 1: RGBA"""
    print("\n" + "="*60)
    print("TEST MODE 1: RGBA")
    print("="*60)
    
    rgba_b64 = create_rgba_image()
    
    response = requests.post(
        ENDPOINT_URL,
        headers={"Authorization": f"Bearer {HF_TOKEN}"},
        json={
            "operation": "sync",
            "inputs": {"image": rgba_b64, "mode": "rgba"},
            "parameters": {"resolution": "512"}
        },
        timeout=300
    )
    
    assert response.status_code == 200, f"Failed: {response.status_code}"
    result = response.json()
    
    print(f"✅ Mode 1 passed!")
    print(f"   Time: {result['total_time']:.2f}s")
    print(f"   Upload ID: {result['storage']['s3_upload_id']}")
    
    return result

def test_mode2():
    """Test Mode 2: Auto Background Removal"""
    print("\n" + "="*60)
    print("TEST MODE 2: Auto Background Removal")
    print("="*60)
    
    rgb_b64 = create_rgb_image()
    
    response = requests.post(
        ENDPOINT_URL,
        headers={"Authorization": f"Bearer {HF_TOKEN}"},
        json={
            "operation": "sync",
            "inputs": {"image": rgb_b64, "mode": "auto"},
            "parameters": {"resolution": "512"}
        },
        timeout=300
    )
    
    assert response.status_code == 200
    result = response.json()
    
    print(f"✅ Mode 2 passed!")
    print(f"   Time: {result['total_time']:.2f}s")
    
    return result

def test_mode3():
    """Test Mode 3: RGB + Mask"""
    print("\n" + "="*60)
    print("TEST MODE 3: RGB + Mask")
    print("="*60)
    
    rgb_b64 = create_rgb_image()
    mask_b64 = create_mask()
    
    response = requests.post(
        ENDPOINT_URL,
        headers={"Authorization": f"Bearer {HF_TOKEN}"},
        json={
            "operation": "sync",
            "inputs": {
                "image": rgb_b64,
                "mask": mask_b64,
                "mode": "rgb+mask"
            },
            "parameters": {"resolution": "1024"}
        },
        timeout=300
    )
    
    assert response.status_code == 200
    result = response.json()
    
    print(f"✅ Mode 3 passed!")
    print(f"   Time: {result['total_time']:.2f}s")
    
    return result

if __name__ == "__main__":
    print("TRELLIS 2 Production Handler - All Modes Test")
    print("=" * 60)
    
    result1 = test_mode1()
    result2 = test_mode2()
    result3 = test_mode3()
    
    print("\n" + "="*60)
    print("✅ ALL TESTS PASSED!")
    print("="*60)
```

---

### Test 2.6: Async Job Submission

**Curl Command:**
```bash
# Submit async job
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"operation\": \"async\",
    \"inputs\": {
      \"image\": \"$IMAGE_B64\",
      \"mode\": \"rgba\"
    },
    \"parameters\": {
      \"resolution\": \"1024\"
    }
  }" \
  -o async_submit.json

# Extract job_id
JOB_ID=$(cat async_submit.json | jq -r '.job_id')
echo "Job ID: $JOB_ID"

# Poll job status
for i in {1..60}; do
  curl -s -X POST "$ENDPOINT_URL" \
    -H "Authorization: Bearer $HF_TOKEN" \
    -H "Content-Type: application/json" \
    -d "{\"operation\": \"status\", \"job_id\": \"$JOB_ID\"}" | jq '.'
  
  sleep 2
done
```

---

## Test Payloads Reference

### Payload 1: Health Check
```json
{
  "operation": "health"
}
```

### Payload 2: Sync RGBA (Base64)
```json
{
  "operation": "sync",
  "inputs": {
    "image": "iVBORw0KGgoAAAANSUhEU...(base64)...",
    "mode": "rgba"
  },
  "parameters": {
    "resolution": "1024",
    "seed": 42,
    "decimation_target": 1000000,
    "texture_size": 2048
  }
}
```

### Payload 3: Sync RGB + Auto (URL)
```json
{
  "operation": "sync",
  "inputs": {
    "image_url": "https://example.com/photo.jpg",
    "mode": "auto"
  },
  "parameters": {
    "resolution": "512"
  }
}
```

### Payload 4: Sync RGB + Mask (S3 URLs)
```json
{
  "operation": "sync",
  "inputs": {
    "image_url": "s3://my-bucket/inputs/image.jpg",
    "mask_url": "s3://my-bucket/inputs/mask.png",
    "mode": "rgb+mask"
  },
  "parameters": {
    "resolution": "1024"
  }
}
```

### Payload 5: Upload Status
```json
{
  "operation": "upload_status",
  "upload_id": "upload_abc123xyz"
}
```

### Payload 6: Async Job Submit
```json
{
  "operation": "async",
  "inputs": {
    "image": "base64_data",
    "mode": "rgba"
  },
  "parameters": {
    "resolution": "1536"
  }
}
```

### Payload 7: Job Status
```json
{
  "operation": "status",
  "job_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

---

## Curl Commands Reference

### Basic Health Check
```bash
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "health"}'
```

### Sync with File Upload
```bash
# Create base64 image
IMAGE_B64=$(base64 -w 0 test_image.png)

# Send request
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"operation\": \"sync\",
    \"inputs\": {
      \"image\": \"$IMAGE_B64\",
      \"mode\": \"rgba\"
    },
    \"parameters\": {
      \"resolution\": \"1024\"
    }
  }" | jq '.'
```

### Check Upload with Retry
```bash
#!/bin/bash
UPLOAD_ID="upload_xyz789"

for i in {1..30}; do
  curl -s -X POST "$ENDPOINT_URL" \
    -H "Authorization: Bearer $HF_TOKEN" \
    -H "Content-Type: application/json" \
    -d "{\"operation\": \"upload_status\", \"upload_id\": \"$UPLOAD_ID\"}" \
    | jq '{status, progress, error}'
  sleep 2
done
```

---

## Performance Benchmarking

### Benchmark Script

```python
#!/usr/bin/env python3
"""
Performance benchmark for TRELLIS 2
"""
import requests
import time
import statistics
from PIL import Image, ImageDraw
from io import BytesIO
import base64

ENDPOINT_URL = "your-endpoint-url"
HF_TOKEN = "your-token"
NUM_RUNS = 10

def create_test_image():
    """Create synthetic test image"""
    img = Image.new('RGB', (512, 512), 'red')
    mask = Image.new('L', (512, 512), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse([100, 100, 412, 412], fill=255)
    r, g, b = img.split()
    rgba = Image.merge('RGBA', (r, g, b, mask))
    buffer = BytesIO()
    rgba.save(buffer, format='PNG')
    return base64.b64encode(buffer.getvalue()).decode()

def run_benchmark(resolution="512"):
    """Run benchmark at given resolution"""
    print(f"\n{'='*60}")
    print(f"Benchmarking at {resolution}³ resolution ({NUM_RUNS} runs)")
    print(f"{'='*60}")
    
    image_b64 = create_test_image()
    times = []
    
    for i in range(NUM_RUNS):
        print(f"Run {i+1}/{NUM_RUNS}...", end=' ')
        
        start = time.time()
        
        response = requests.post(
            ENDPOINT_URL,
            headers={"Authorization": f"Bearer {HF_TOKEN}"},
            json={
                "operation": "sync",
                "inputs": {"image": image_b64, "mode": "rgba"},
                "parameters": {"resolution": resolution}
            },
            timeout=300
        )
        
        elapsed = time.time() - start
        times.append(elapsed)
        
        print(f"{elapsed:.2f}s")
        
        # Wait between runs
        time.sleep(2)
    
    # Statistics
    print(f"\nResults for {resolution}³:")
    print(f"  Mean: {statistics.mean(times):.2f}s")
    print(f"  Median: {statistics.median(times):.2f}s")
    print(f"  Min: {min(times):.2f}s")
    print(f"  Max: {max(times):.2f}s")
    print(f"  StdDev: {statistics.stdev(times):.2f}s")
    
    return times

if __name__ == "__main__":
    print("TRELLIS 2 Performance Benchmark")
    
    times_512 = run_benchmark("512")
    times_1024 = run_benchmark("1024")
    
    print(f"\n{'='*60}")
    print("Benchmark Complete!")
    print(f"{'='*60}")
```

**Expected Results (A10G):**
```
Benchmarking at 512³ resolution (10 runs)
============================================================
Run 1/10... 3.8s
Run 2/10... 3.5s
Run 3/10... 3.6s
...

Results for 512³:
  Mean: 3.7s
  Median: 3.6s
  Min: 3.5s
  Max: 4.1s
  StdDev: 0.2s

Benchmarking at 1024³ resolution (10 runs)
============================================================
Run 1/10... 17.3s
Run 2/10... 17.1s
Run 3/10... 17.5s
...

Results for 1024³:
  Mean: 17.3s
  Median: 17.2s
  Min: 17.0s
  Max: 17.8s
  StdDev: 0.3s
```

---

## Troubleshooting Test Failures

### Issue: Model Loading Timeout

**Symptoms:**
```json
{
  "status": "failed",
  "error": "Model loading timeout"
}
```

**Solutions:**
1. Check internet connectivity from endpoint
2. Verify HuggingFace Hub access
3. Increase timeout if first download
4. Check disk space for model cache

---

### Issue: CUDA Out of Memory

**Symptoms:**
```json
{
  "error": "CUDA out of memory"
}
```

**Solutions:**
1. Use 512³ instead of 1024³ for testing
2. Verify GPU has 24GB+ VRAM
3. Check for memory leaks (restart endpoint)
4. Enable memory management env vars

---

### Issue: S3 Upload Pending Forever

**Symptoms:**
- upload_status shows "pending" after 5+ minutes
- No error message

**Solutions:**
1. Check S3 credentials in environment variables
2. Verify network egress allows S3 access
3. Check upload queue worker logs
4. Verify S3 bucket exists and is accessible

---

### Issue: Test Handler Not Found

**Symptoms:**
```
404 Not Found
```

**Solutions:**
1. Verify handler.py is deployed
2. Check HuggingFace endpoint is running
3. Verify ENDPOINT_URL is correct
4. Check authentication token

---

## Quick Reference Card

### Minimalist Handler Operations
```
health          - Check handler status
test_model_load - Test model download/load
test_inference  - Basic inference test
test_mode1      - Test RGBA input
test_mode2      - Test auto removal
test_mode3      - Test RGB+mask
```

### Production Handler Operations
```
health         - Check handler status
sync           - Synchronous inference
async          - Asynchronous job submit
status         - Check job status
upload_status  - Check S3 upload status
```

### Recommended Test Sequence

**Phase 1 (Minimalist):**
1. health
2. test_model_load
3. test_inference (512)
4. test_inference (1024)
5. test_mode1, test_mode2, test_mode3

**Phase 2 (Production):**
1. health
2. sync (mode: rgba)
3. upload_status
4. sync (mode: auto)
5. sync (mode: rgb+mask)
6. async + status

---

**Document Version:** 3.0  
**Last Updated:** 2025-12-28  
**Status:** Production Ready - Comprehensive Testing
