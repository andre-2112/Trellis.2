# TRELLIS 2 V4.0 - Complete Testing Guide

**Version:** 4.0  
**Date:** 2025-12-28  
**Status:** Production Ready

---

## Overview

This guide provides comprehensive testing procedures for TRELLIS 2 V4.0. Tests are organized in two phases:
1. **Phase 1**: Minimalist Handler (7 tests + validation)
2. **Phase 2**: Production Handler (10+ tests)

**New in V4.0:**
- Parameter validation tests
- Input validation tests
- Error code verification
- Sync job status tests

---

## Table of Contents

1. [Phase 1: Minimalist Handler Tests](#phase-1)
2. [Phase 2: Production Handler Tests](#phase-2)
3. [Validation Testing](#validation-testing)
4. [Error Scenario Testing](#error-scenarios)
5. [Performance Benchmarking](#performance)
6. [Automation Scripts](#automation)

---

## <a name="phase-1"></a>Phase 1: Minimalist Handler Tests

**Purpose:** Verify environment, model loading, and basic features

**Duration:** ~10-15 minutes

**Prerequisites:**
```bash
export ENDPOINT_URL="https://your-endpoint.endpoints.huggingface.cloud"
export HF_TOKEN="hf_your_token_here"
```

### Test 1.1: Health Check

**Purpose:** Verify handler is running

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
  "version": "4.0",
  "model_loaded": true,
  "device": "cuda",
  "cuda_available": true,
  "features": {
    "parameter_validation": "enabled",
    "input_validation": "enabled",
    "error_codes": "enabled"
  },
  "test_operations": [
    "test_model_load",
    "test_inference",
    "test_validation",
    "test_mode1",
    "test_mode2",
    "test_mode3"
  ]
}
```

**Success Criteria:**
- ✅ status: "healthy"
- ✅ version: "4.0"
- ✅ model_loaded: true
- ✅ All 3 new features enabled

---

### Test 1.2: Model Loading

**Purpose:** Test model download and loading (first time ~5-10 min)

```bash
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "test_model_load"}'
```

**Expected Response:**
```json
{
  "status": "success",
  "test": "model_load",
  "model_loaded": true,
  "device": "cuda",
  "load_time": 105.23,
  "message": "✅ Model loaded successfully",
  "version": "4.0"
}
```

**Success Criteria:**
- ✅ status: "success"
- ✅ model_loaded: true
- ✅ load_time reasonable (2-5s if cached, ~105s first time)

---

### Test 1.3: NEW - Validation Tests

**Purpose:** Test parameter and input validation (NEW in V4.0)

```bash
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "test_validation"}'
```

**Expected Response:**
```json
{
  "status": "success",
  "test": "validation",
  "parameter_validation": {
    "total_tests": 6,
    "passed": 6,
    "failed": 0
  },
  "input_validation": {
    "total_tests": 4,
    "passed": 4,
    "failed": 0
  },
  "message": "✅ Validation tests complete",
  "version": "4.0"
}
```

**Success Criteria:**
- ✅ All parameter validation tests pass
- ✅ All input validation tests pass
- ✅ failed: 0 for both

**What's Tested:**
- Invalid resolution values
- Seed out of range
- Decimation too low/high
- Invalid texture size
- Steps out of range
- Image too large/small

---

### Test 1.4: Basic Inference (512³)

**Purpose:** Test inference at lowest resolution

```bash
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "test_inference", "resolution": "512"}'
```

**Expected Response:**
```json
{
  "status": "success",
  "test": "inference",
  "resolution": "512",
  "inference_time": 3.8,
  "mesh": {
    "vertices": 15234,
    "faces": 29876
  },
  "output": {
    "path": "/tmp/test_output.glb",
    "size_mb": 2.3
  },
  "message": "✅ Inference completed in 3.8s",
  "version": "4.0"
}
```

**Success Criteria:**
- ✅ status: "success"
- ✅ inference_time: 3-5s
- ✅ output file created

---

### Test 1.5: Standard Inference (1024³)

**Purpose:** Test standard resolution

```bash
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "test_inference", "resolution": "1024"}'
```

**Expected Response:** Similar to Test 1.4 but:
- inference_time: 17-25s
- size_mb: 8-15MB

**Success Criteria:**
- ✅ Completes in reasonable time
- ✅ Larger output than 512

---

### Test 1.6: Mode 1 - RGBA

**Purpose:** Test RGBA input mode

```bash
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "test_mode1"}'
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
    "vertices": 14532,
    "faces": 28743
  },
  "message": "✅ Mode 1 (RGBA) test passed",
  "version": "4.0"
}
```

**Success Criteria:**
- ✅ status: "success"
- ✅ input_mode: "RGBA"
- ✅ alpha_range includes 0 and 255

---

### Test 1.7: Mode 2 - Auto Background Removal

**Purpose:** Test automatic background removal

```bash
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "test_mode2"}'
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
  "message": "✅ Mode 2 (auto removal) test passed",
  "version": "4.0"
}
```

**Success Criteria:**
- ✅ status: "success"
- ✅ preprocess_image: true
- ✅ Slightly slower than mode1 (~0.5-1s overhead)

---

### Test 1.8: Mode 3 - RGB + Mask

**Purpose:** Test separate mask input

```bash
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "test_mode3"}'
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
  "inference_time": 3.6,
  "message": "✅ Mode 3 (RGB + mask) test passed",
  "version": "4.0"
}
```

**Success Criteria:**
- ✅ status: "success"
- ✅ combined_mode: "RGBA"
- ✅ Mask properly combined

---

### Phase 1 Summary

Run all tests with this bash script:

```bash
#!/bin/bash
echo "Running TRELLIS 2 V4.0 Phase 1 Tests"
echo "===================================="

TESTS=("health" "test_model_load" "test_validation" "test_inference" "test_mode1" "test_mode2" "test_mode3")

for TEST in "${TESTS[@]}"; do
  echo ""
  echo "Running: $TEST"
  RESPONSE=$(curl -s -X POST "$ENDPOINT_URL" \
    -H "Authorization: Bearer $HF_TOKEN" \
    -H "Content-Type: application/json" \
    -d "{\"operation\": \"$TEST\"}")
  
  STATUS=$(echo $RESPONSE | jq -r '.status // "error"')
  
  if [ "$STATUS" = "success" ] || [ "$STATUS" = "healthy" ]; then
    echo "✅ PASS: $TEST"
  else
    echo "❌ FAIL: $TEST"
    echo $RESPONSE | jq '.'
  fi
done

echo ""
echo "Phase 1 Complete"
```

---

## <a name="phase-2"></a>Phase 2: Production Handler Tests

**Purpose:** Test full production features

**Duration:** ~15-30 minutes

**Prerequisites:**
- Phase 1 tests passed
- Production handler deployed
- S3 configured (optional but recommended)

### Test 2.1: Health Check (Production)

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
  "version": "4.0",
  "model_loaded": true,
  "s3_enabled": true,
  "upload_queue_size": 0,
  "parameters_validation": "enabled",
  "input_validation": "enabled",
  "error_codes": "enabled"
}
```

**Success Criteria:**
- ✅ version: "4.0"
- ✅ All validation features enabled
- ✅ s3_enabled matches configuration

---

### Test 2.2: Sync Inference with Validation

**Purpose:** Test sync inference with parameter validation

### Using Repository Test Images

The workspace includes sample test images in the `images/` folder:
- **chiller.jpg** (430KB) - Industrial chiller equipment
- **coil.jpg** (179KB) - HVAC coil system
- **pump.jpg** (133KB) - Industrial pump

**Load and Encode Test Image:**
```bash
# Option 1: Use workspace images
IMAGE_B64=$(base64 -i ../images/chiller.jpg)

# Option 2: Use Python to load and encode
IMAGE_B64=$(python3 << 'PYTHON'
from PIL import Image
import base64
from io import BytesIO

# Load image from workspace
img = Image.open('../images/chiller.jpg').convert('RGB')

# Create mask for testing
mask = Image.new('L', img.size, 0)
from PIL import ImageDraw
draw = ImageDraw.Draw(mask)
# Create circular mask in center
width, height = img.size
draw.ellipse([width*0.2, height*0.2, width*0.8, height*0.8], fill=255)

# Combine to RGBA for mode testing
r, g, b = img.split()
rgba = Image.merge('RGBA', (r, g, b, mask))

buffer = BytesIO()
rgba.save(buffer, format='PNG')
print(base64.b64encode(buffer.getvalue()).decode())
PYTHON
)
```

**OR Create Test Image Programmatically:**
```bash
IMAGE_B64=$(python3 << 'PYTHON'
from PIL import Image, ImageDraw
import base64
from io import BytesIO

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
```

**Run Inference:**
```bash
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"operation\": \"sync\",
    \"inputs\": {\"image\": \"$IMAGE_B64\", \"mode\": \"rgba\"},
    \"parameters\": {\"resolution\": \"1024\", \"seed\": 42}
  }" | tee sync_response.json
```

**Expected Response:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "glb_filename": "550e8400-e29b-41d4-a716-446655440000.glb",
  "total_time": 24.6,
  "storage": {
    "local_available": true,
    "local_path": "/tmp/outputs/550e8400-e29b-41d4-a716-446655440000.glb",
    "local_retention_seconds": 3600,
    "s3_enabled": true,
    "s3_status": "pending",
    "s3_upload_id": "upload_abc123xyz"
  },
  "download_endpoint": "/download/550e8400-e29b-41d4-a716-446655440000",
  "message": "Use /download/{job_id} for immediate download...",
  "version": "4.0"
}
```

**Success Criteria:**
- ✅ job_id is UUID format (not 8-char)
- ✅ total_time < 30s
- ✅ storage includes all fields
- ✅ version: "4.0"

---

### Test 2.3: NEW - Status for Sync Job

**Purpose:** Verify status endpoint works for sync jobs (NEW in V4.0)

```bash
JOB_ID=$(cat sync_response.json | jq -r '.job_id')

curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"operation\": \"status\", \"job_id\": \"$JOB_ID\"}"
```

**Expected Response:**
```json
{
  "job_id": "550e8400-...",
  "status": "completed",
  "result": {
    "job_id": "550e8400-...",
    "glb_path": "/tmp/outputs/...",
    "glb_filename": "550e8400-....glb"
  },
  "uploads": {
    "glb": "upload_abc123"
  },
  "submitted_at": "2025-12-28T12:00:00.000Z",
  "started_at": "2025-12-28T12:00:01.000Z",
  "completed_at": "2025-12-28T12:00:25.000Z"
}
```

**Success Criteria:**
- ✅ status: "completed"
- ✅ result includes glb_path
- ✅ timestamps present

---

### Test 2.4: Download Small File

**Purpose:** Test immediate download for small files

```bash
JOB_ID=$(cat sync_response.json | jq -r '.job_id')

curl -s -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"operation\": \"download\", \"job_id\": \"$JOB_ID\"}" \
  > download_response.json

# Check response
cat download_response.json | jq '{status, size_mb}'

# If successful, decode and save
if [ "$(cat download_response.json | jq -r '.status')" = "success" ]; then
  cat download_response.json | jq -r '.data' | base64 -d > output.glb
  echo "✅ Downloaded: output.glb"
  ls -lh output.glb
fi
```

**Success Criteria:**
- ✅ status: "success" (if file <5MB)
- ✅ GLB file decoded successfully
- ✅ File opens in 3D viewer

---

### Test 2.5: S3 Upload Status

**Purpose:** Test S3 upload completion

```bash
UPLOAD_ID=$(cat sync_response.json | jq -r '.storage.s3_upload_id')

# Poll until complete
while true; do
  RESPONSE=$(curl -s -X POST "$ENDPOINT_URL" \
    -H "Authorization: Bearer $HF_TOKEN" \
    -H "Content-Type: application/json" \
    -d "{\"operation\": \"upload_status\", \"upload_id\": \"$UPLOAD_ID\"}")
  
  STATUS=$(echo $RESPONSE | jq -r '.status')
  echo "Upload status: $STATUS"
  
  if [ "$STATUS" = "completed" ]; then
    echo $RESPONSE | jq '.'
    break
  fi
  
  sleep 1
done
```

**Expected Response:**
```json
{
  "upload_id": "upload_abc123",
  "job_id": "550e8400-...",
  "status": "completed",
  "progress": 1.0,
  "s3_url": "s3://bucket/outputs/...",
  "download_url": "https://bucket.s3.amazonaws.com/...?X-Amz-..."
}
```

**Success Criteria:**
- ✅ status: "completed" (within 2-3s)
- ✅ download_url present
- ✅ download_url accessible

---

### Test 2.6: Async Job

**Purpose:** Test async job submission

```bash
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"operation\": \"async\",
    \"inputs\": {\"image\": \"$IMAGE_B64\", \"mode\": \"rgba\"},
    \"parameters\": {\"resolution\": \"512\"}
  }" | tee async_response.json
```

**Expected Response:**
```json
{
  "job_id": "650e8400-e29b-41d4-a716-446655440001",
  "status": "submitted",
  "message": "Poll 'status' endpoint for progress"
}
```

**Poll Status:**
```bash
ASYNC_JOB_ID=$(cat async_response.json | jq -r '.job_id')

while true; do
  STATUS_RESP=$(curl -s -X POST "$ENDPOINT_URL" \
    -H "Authorization: Bearer $HF_TOKEN" \
    -H "Content-Type: application/json" \
    -d "{\"operation\": \"status\", \"job_id\": \"$ASYNC_JOB_ID\"}")
  
  STATUS=$(echo $STATUS_RESP | jq -r '.status')
  echo "Job status: $STATUS"
  
  if [ "$STATUS" = "completed" ]; then
    echo $STATUS_RESP | jq '.'
    break
  fi
  
  sleep 2
done
```

**Success Criteria:**
- ✅ Async job submitted successfully
- ✅ Status polling works
- ✅ Job completes

---

## <a name="validation-testing"></a>Validation Testing (NEW in V4.0)

### Test Invalid Parameters

```bash
# Test 1: Invalid resolution
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -d "{
    \"operation\": \"sync\",
    \"inputs\": {\"image\": \"$IMAGE_B64\", \"mode\": \"rgba\"},
    \"parameters\": {\"resolution\": \"2048\"}
  }"

# Expected: error_code "INVALID_RESOLUTION"

# Test 2: Seed out of range
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -d "{
    \"operation\": \"sync\",
    \"inputs\": {\"image\": \"$IMAGE_B64\", \"mode\": \"rgba\"},
    \"parameters\": {\"seed\": -1}
  }"

# Expected: error_code "PARAMETER_OUT_OF_RANGE"

# Test 3: Invalid texture size
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -d "{
    \"operation\": \"sync\",
    \"inputs\": {\"image\": \"$IMAGE_B64\", \"mode\": \"rgba\"},
    \"parameters\": {\"texture_size\": 3000}
  }"

# Expected: error_code "INVALID_PARAMETER"
```

**Success Criteria:**
- ✅ All invalid parameters rejected
- ✅ Clear error_code in response
- ✅ Suggestion provided

---

### Test Input Validation

```bash
# Create oversized image
LARGE_IMAGE=$(python3 << 'PYTHON'
from PIL import Image
import base64
from io import BytesIO

img = Image.new('RGB', (5000, 5000), 'red')
buffer = BytesIO()
img.save(buffer, format='PNG')
print(base64.b64encode(buffer.getvalue()).decode())
PYTHON
)

curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -d "{
    \"operation\": \"sync\",
    \"inputs\": {\"image\": \"$LARGE_IMAGE\", \"mode\": \"auto\"}
  }"

# Expected: error_code "IMAGE_TOO_LARGE"
```

**Success Criteria:**
- ✅ Oversized image rejected
- ✅ error_code: "IMAGE_TOO_LARGE"
- ✅ Details include max_dimension

---

## <a name="error-scenarios"></a>Error Scenario Testing

### Test Missing Image

```bash
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -d '{"operation": "sync", "inputs": {"mode": "rgba"}}'

# Expected: error_code "MISSING_IMAGE"
```

### Test Invalid Mode

```bash
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -d "{
    \"operation\": \"sync\",
    \"inputs\": {\"image\": \"$IMAGE_B64\", \"mode\": \"invalid\"}
  }"

# Expected: error_code "INVALID_MODE"
```

### Test Missing Mask (rgb+mask mode)

```bash
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -d "{
    \"operation\": \"sync\",
    \"inputs\": {\"image\": \"$IMAGE_B64\", \"mode\": \"rgb+mask\"}
  }"

# Expected: error_code "MISSING_MASK"
```

---

## <a name="performance"></a>Performance Benchmarking

```bash
#!/bin/bash
echo "TRELLIS 2 V4.0 Performance Benchmark"
echo "====================================="

# Prepare test image
IMAGE_B64=$(python3 << 'PYTHON'
from PIL import Image, ImageDraw
import base64
from io import BytesIO
img = Image.new('RGB', (512, 512), 'blue')
mask = Image.new('L', (512, 512), 0)
draw = ImageDraw.Draw(mask)
draw.ellipse([128, 128, 384, 384], fill=255)
r, g, b = img.split()
rgba = Image.merge('RGBA', (r, g, b, mask))
buffer = BytesIO()
rgba.save(buffer, format='PNG')
print(base64.b64encode(buffer.getvalue()).decode())
PYTHON
)

# Test each resolution
for RESOLUTION in "512" "1024" "1536"; do
  echo ""
  echo "Testing resolution: $RESOLUTION"
  
  TIMES=()
  for i in {1..5}; do
    START=$(date +%s.%N)
    
    RESPONSE=$(curl -s -X POST "$ENDPOINT_URL" \
      -H "Authorization: Bearer $HF_TOKEN" \
      -H "Content-Type: application/json" \
      -d "{
        \"operation\": \"sync\",
        \"inputs\": {\"image\": \"$IMAGE_B64\", \"mode\": \"rgba\"},
        \"parameters\": {\"resolution\": \"$RESOLUTION\"}
      }")
    
    END=$(date +%s.%N)
    TIME=$(echo "$END - $START" | bc)
    TIMES+=($TIME)
    
    echo "  Run $i: ${TIME}s"
  done
  
  # Calculate average
  AVG=$(echo "${TIMES[@]}" | awk '{for(i=1;i<=NF;i++)sum+=$i; print sum/NF}')
  echo "  Average: ${AVG}s"
done
```

---

## <a name="automation"></a>Complete Automation Script

```bash
#!/bin/bash
# Complete V4.0 Test Suite

set -e

echo "TRELLIS 2 V4.0 - Complete Test Suite"
echo "====================================="

# Check prerequisites
if [ -z "$ENDPOINT_URL" ] || [ -z "$HF_TOKEN" ]; then
  echo "Error: Set ENDPOINT_URL and HF_TOKEN"
  exit 1
fi

PASSED=0
FAILED=0

test_operation() {
  local NAME=$1
  local OPERATION=$2
  local DATA=$3
  
  echo ""
  echo "Test: $NAME"
  
  RESPONSE=$(curl -s -X POST "$ENDPOINT_URL" \
    -H "Authorization: Bearer $HF_TOKEN" \
    -H "Content-Type: application/json" \
    -d "$DATA")
  
  STATUS=$(echo $RESPONSE | jq -r '.status // .error_code // "unknown"')
  
  if [[ "$STATUS" == "success" ]] || [[ "$STATUS" == "healthy" ]]; then
    echo "✅ PASS"
    ((PASSED++))
  else
    echo "❌ FAIL: $STATUS"
    echo $RESPONSE | jq '.'
    ((FAILED++))
  fi
}

# Run all tests
test_operation "Health Check" "health" '{"operation": "health"}'
test_operation "Validation Tests" "test_validation" '{"operation": "test_validation"}'
test_operation "Model Load" "test_model_load" '{"operation": "test_model_load"}'
test_operation "Inference 512" "test_inference" '{"operation": "test_inference", "resolution": "512"}'
test_operation "Mode 1 (RGBA)" "test_mode1" '{"operation": "test_mode1"}'
test_operation "Mode 2 (Auto)" "test_mode2" '{"operation": "test_mode2"}'
test_operation "Mode 3 (RGB+Mask)" "test_mode3" '{"operation": "test_mode3"}'

echo ""
echo "====================================="
echo "Results: $PASSED passed, $FAILED failed"

if [ $FAILED -eq 0 ]; then
  echo "✅ All tests passed!"
  exit 0
else
  echo "❌ Some tests failed"
  exit 1
fi
```

---

**Document Version:** 4.0  
**Status:** Complete Testing Guide  
**Last Updated:** 2025-12-28
