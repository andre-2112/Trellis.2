# Claude Code: TRELLIS 2 V4.0 Autonomous Deployment & Testing

**Document Purpose:** Comprehensive execution prompt for Claude Code to autonomously deploy and test TRELLIS 2 V4.0  
**Created:** 2025-12-29  
**Priority:** **COMPLETENESS AND ACCURACY OVER SPEED**  
**Success Criteria:** End-to-end testing successful with zero critical errors

---

## Executive Summary

You are Claude Code, an autonomous AI agent tasked with deploying and comprehensively testing the TRELLIS 2 V4.0 image-to-3D generation system on HuggingFace Inference Endpoints. This system converts 2D images into high-quality 3D models (GLB format) with PBR materials.

**DO NOT STOP until all end-to-end tests pass successfully.**

**Your Mission:**
1. Deploy TRELLIS 2 handler to HuggingFace
2. Execute complete validation test suite
3. Perform end-to-end inference testing with real images
4. Verify all three input modes work correctly
5. Confirm S3 integration functions properly
6. Validate error handling and edge cases

---

## 🎯 Critical Instructions

### Execution Philosophy

> [!CAUTION]
> **OPTIMIZE FOR COMPLETENESS, NOT SPEED**
> - Take time to understand each step
> - Verify every operation before proceeding
> - Do not skip validation steps
> - Log all results comprehensively
> - If something fails, debug thoroughly before moving on

### Success Criteria

**You have NOT completed your task until:**
- [ ] Handler deploys successfully to HuggingFace
- [ ] All 7 minimalist handler tests pass
- [ ] All validation tests pass
- [ ] End-to-end inference completes for ALL three input modes:
  - [ ] RGBA (single image with alpha channel)
  - [ ] RGB + auto background removal
  - [ ] RGB + mask (two separate files)
- [ ] S3 uploads complete successfully (if S3 configured)
- [ ] All error codes return structured responses
- [ ] Download endpoint works for both sync and async jobs
- [ ] Generated 3D models (GLB files) are valid and can be opened

**DO NOT REPORT SUCCESS until ALL checkboxes above are verified.**

---

## 📚 Architectural Context

### System Overview

**TRELLIS 2** is a state-of-the-art image-to-3D generation model that:
- Converts single 2D images into full 3D models
- Outputs GLB files with physically-based rendering (PBR) materials
- Supports multiple input modes and output formats
- Integrates with AWS S3 for persistent storage
- Provides both synchronous (immediate) and asynchronous (queued) inference

### Core Architecture

#### Three Input Modes

**CRITICAL:** The TRELLIS 2 pipeline has specific requirements for each input mode.

1. **Mode: "rgba"** (Single RGBA Image)
   - User provides ONE image with embedded alpha channel
   - Image must be in RGBA mode (4 channels: Red, Green, Blue, Alpha)
   - Alpha channel defines object foreground (255) vs background (0)
   - Pipeline called with `preprocess_image=False`
   - **Test requirement:** RGBA PNG file with transparency

2. **Mode: "auto"** (Automatic Background Removal)
   - User provides ONE RGB image (3 channels)
   - Pipeline automatically removes background using built-in rembg
   - Pipeline called with `preprocess_image=True`
   - **Test requirement:** RGB JPEG/PNG with clear subject

3. **Mode: "rgb+mask"** (RGB + Separate Mask)
   - User provides TWO files: RGB image + grayscale mask
   - Handler must combine into RGBA before passing to pipeline
   - Mask: 0 (transparent/background) to 255 (opaque/foreground)
   - Pipeline called with `preprocess_image=False`
   - **Test requirement:** RGB image + matching grayscale mask

> [!IMPORTANT]
> The TRELLIS 2 pipeline does NOT accept a separate `mask` parameter. For mode "rgb+mask", the handler must combine RGB + mask into RGBA before inference.

#### Output Formats

**Primary Output:** GLB (GL Transmission Format Binary)
- 3D mesh with PBR materials (base color, metallic, roughness, normal maps)
- Includes texture maps (up to 4096x4096 resolution)
- Compatible with all major 3D viewers (Blender, Three.js, Unity, etc.)

**Other Supported Formats:**
- PLY: Point cloud (for Gaussian splatting)
- OBJ: Traditional mesh (WARNING: loses PBR materials)
- VXZ: Native sparse voxel format (lossless)

#### Job Tracking System (V4.0)

**Unified JobQueue** - Key V4.0 improvement:
- Both sync and async jobs tracked in same system
- All jobs use UUID job_ids (not 8-char strings)
- Status endpoint works for ALL jobs (sync + async)
- Download endpoint works for ALL jobs (sync + async)

**Sync Jobs:**
- High priority, execute immediately
- Block until completion
- Return result in response (base64 or S3 URL)
- Typical time: 3-90 seconds depending on resolution

**Async Jobs:**
- Normal priority, queued if busy
- Return job_id immediately
- Poll status endpoint for completion
- Results available via S3 download

#### S3 Integration

**Optional but Recommended:**
- Asynchronous upload queue (non-blocking)
- Presigned URLs for secure downloads (24-hour default expiration)
- Automatic retry on upload failure (5 retries default)
- Local file cleanup after successful upload
- Multi-part upload for large files

**Environment Variables:**
```bash
S3_BUCKET_NAME=your-bucket-name
AWS_ACCESS_KEY_ID=AKIA...
AWS_SECRET_ACCESS_KEY=...
AWS_REGION=us-east-1
S3_PRESIGNED_URL_EXPIRATION=86400  # 24 hours
```

#### Parameter Specification

**Resolution** (pipeline_type):
- "512": 512³ voxel grid, ~3-5s inference, 2-5MB output
- "1024": 1024³ voxel grid, ~17-25s inference, 8-20MB output (default)
- "1536": 1536³ voxel grid, ~60-90s inference, 30-80MB output

**Core Parameters:**
- `seed`: 0 to 2147483647 (random if not specified)
- `decimation_target`: 10,000 to 10,000,000 (default: 1,000,000 polys)
- `texture_size`: 512, 1024, 2048, or 4096 (default: 2048)

**Advanced Sampler Parameters:**
- `ss_steps`: 1-50 (default: 12) - Sparse structure sampling steps
- `ss_guidance`: 0.0-15.0 (default: 7.5) - CFG strength
- `shape_steps`: 1-50 (default: 12) - Shape generation steps
- `shape_guidance`: 0.0-10.0 (default: 3.0) - Shape CFG strength
- `tex_steps`: 1-50 (default: 12) - Texture generation steps
- `tex_guidance`: 0.0-10.0 (default: 3.0) - Texture CFG strength

#### Input Validation (V4.0)

**Image Dimension Limits:**
- Recommended max: 2048x2048 pixels
- Absolute max: 4096x4096 pixels (may OOM on 24GB GPU)
- Minimum: 256x256 pixels

**File Size Limits:**
- Base64: 10MB recommended (larger causes slow JSON parsing)
- HTTP URL: No limit (30s download timeout)
- S3 URL: No limit (uses streaming)

**Supported Formats:**
- Images: PNG, JPG, JPEG, WEBP
- Color modes: RGB, RGBA, L (grayscale)
- Unsupported: BMP, TIFF, GIF, animated formats

#### Error Handling (V4.0)

**Structured Error Response Format:**
```json
{
  \"error\": \"Human-readable message\",
  \"error_code\": \"MACHINE_READABLE_CODE\",
  \"details\": \"Additional context\",
  \"suggestion\": \"How to fix\"
}
```

**20+ Error Codes Including:**
- Input validation: INVALID_IMAGE_FORMAT, IMAGE_TOO_LARGE, INVALID_MODE
- Parameter errors: INVALID_RESOLUTION, INVALID_PARAMETER
- Processing: INFERENCE_FAILED, GPU_OUT_OF_MEMORY, EXPORT_FAILED
- File/job: FILE_NOT_FOUND, JOB_NOT_FOUND, UPLOAD_FAILED

---

## 📋 Deployment Plan

### Prerequisites

**Before Starting:**
1. HuggingFace account with Inference Endpoint access
2. HuggingFace API token with write permissions
3. (Optional) AWS S3 bucket configured
4. (Optional) AWS credentials with S3 write access

### Phase 1: Deploy Test Handler (Minimalist)

**File:** `Trellis.2-4.0-handler-min.py`  
**Purpose:** Validation and testing (no  S3, no full inference)  
**Size:** ~650 lines

**Deployment Steps:**
1. Copy `Trellis.2-4.0-handler-min.py` to `handler.py`
2. Copy `Trellis.2-4.0-requirements.txt` to `requirements.txt`
3. Deploy to HuggingFace Inference Endpoint:
   - Model: microsoft/TRELLIS.2-4B
   - GPU: A10G or A100 (24GB+ VRAM)
   - Instance type: GPU
   - Minimum: 1 replica

**Validation Tests (7 operations):**
```bash
# Test 1: Health check
curl -X POST \"$ENDPOINT_URL\" \\
  -H \"Authorization: Bearer $HF_TOKEN\" \\
  -d '{\"operation\": \"health\"}'
# Expected: {\"status\": \"healthy\", \"version\": \"4.0\", \"model\": \"minimalist\"}

# Test 2: Validation tests
curl -X POST \"$ENDPOINT_URL\" \\
  -H \"Authorization: Bearer $HF_TOKEN\" \\
  -d '{\"operation\": \"test_validation\"}'
# Expected: All validation tests pass

# Test 3-7: See Testing-Guide.md for complete suite
```

**Success Criteria:**
- Endpoint starts without errors
- Health check returns version \"4.0\"
- All 7 test operations complete successfully
- test_validation returns all PASS results

### Phase 2: Deploy Production Handler

**File:** `Trellis.2-4.0-handler-full.py`  
**Purpose:** Full production deployment with inference  
**Size:** ~1,400 lines

**Deployment Steps:**
1. Set S3 environment variables (if using S3):
   ```bash
   S3_BUCKET_NAME=your-bucket
   AWS_ACCESS_KEY_ID=AKIA...
   AWS_SECRET_ACCESS_KEY=...
   AWS_REGION=us-east-1
   ```

2. Copy `Trellis.2-4.0-handler-full.py` to `handler.py`
3. Redeploy endpoint (automatically picks up new handler)
4. Wait for model loading (~3-5 minutes on first start)

**Verification:**
```bash
# Check version
curl -X POST \"$ENDPOINT_URL\" \\
  -H \"Authorization: Bearer $HF_TOKEN\" \\
  -d '{\"operation\": \"health\"}' | jq '.version'
# Expected: \"4.0\"

curl -X POST \"$ENDPOINT_URL\" \\
  -H \"Authorization: Bearer $HF_TOKEN\" \\
  -d '{\"operation\": \"health\"}' | jq '.model'
# Expected: \"production\" or \"microsoft/TRELLIS.2-4B\"
```

---

## 🧪 Testing Requirements

### Test Data Preparation

**YOU MUST HAVE TEST IMAGES BEFORE TESTING INFERENCE.**

#### Option 1: Generate Test Images (RECOMMENDED)

Use your image generation capabilities to create:

1. **RGBA Image** (`test_rgba.png`):
   - Subject: Simple 3D object (e.g., a coffee mug, toy car, or plant)
   - Background: Transparent (alpha = 0)
   - Foreground: Fully opaque (alpha = 255)
   - Size: 1024x1024 pixels
   - Format: PNG with alpha channel

2. **RGB Image** (`test_rgb.jpg`):
   - Subject: Same or similar object as RGBA test
   - Background: Solid color or simple gradient
   - Size: 1024x1024 pixels
   - Format: JPEG or PNG

3. **Mask Image** (`test_mask.png`):
   - Matches subject from RGB image
   - Grayscale (L mode)
   - White (255) where object is, black (0) for background
   - Same size as RGB image (1024x1024)
   - Format: PNG

**Save to:** `/tmp/test_images/` directory

#### Option 2: Download from Internet

```bash
# Example: Download sample images
mkdir -p /tmp/test_images
wget -O /tmp/test_images/test_rgb.jpg \"https://example.com/sample.jpg\"
# Convert to required formats using PIL/Pillow
```

#### Option 3: Request from User

> [!WARNING]
> Only use this option if you CANNOT generate or download test images.

**Ask user for:**
- Path to RGBA image (PNG with transparency)
- Path to RGB image (JPEG or PNG)
- Path to corresponding mask (grayscale PNG)

### End-to-End Test Suite

**Test 1: RGBA Input Mode**

```python
import requests
import base64
import json
from PIL import Image

# Load and encode RGBA image
with open('/tmp/test_images/test_rgba.png', 'rb') as f:
    image_data = base64.b64encode(f.read()).decode('utf-8')

# Submit request
response = requests.post(
    ENDPOINT_URL,
    headers={\"Authorization\": f\"Bearer {HF_TOKEN}\"},
    json={
        \"operation\": \"sync\",
        \"inputs\": {
            \"image\": image_data,
            \"mode\": \"rgba\"
        },
        \"parameters\": {
            \"resolution\": \"512\",  # Faster for testing
            \"seed\": 42
        }
    },
    timeout=300  # 5 minutes max
)

print(f\"Status: {response.status_code}\")
result = response.json()
print(json.dumps(result, indent=2))

# Verify response
assert response.status_code == 200, f\"Request failed: {response.text}\"
assert 'job_id' in result, \"Missing job_id in response\"
assert 'outputs' in result or 's3_urls' in result, \"Missing outputs\"

# If base64 output, save GLB file
if 'outputs' in result and 'glb' in result['outputs']:
    glb_data = base64.b64decode(result['outputs']['glb'])
    with open('/tmp/test_rgba_output.glb', 'wb') as f:
        f.write(glb_data)
    print(f\"✅ Saved GLB: {len(glb_data)} bytes\")
    
# If S3 output, download from S3
elif 's3_urls' in result and 'glb' in result['s3_urls']:
    glb_url = result['s3_urls']['glb']
    glb_response = requests.get(glb_url)
    with open('/tmp/test_rgba_output.glb', 'wb') as f:
        f.write(glb_response.content)
    print(f\"✅ Downloaded GLB from S3: {len(glb_response.content)} bytes\")

# Validate GLB file
with open('/tmp/test_rgba_output.glb', 'rb') as f:
    header = f.read(4)
    assert header == b'glTF', \"Invalid GLB file format\"
print(\"✅ TEST 1 PASSED: RGBA mode works correctly\")
```

**Test 2: Auto Background Removal Mode**

```python
# Load and encode RGB image
with open('/tmp/test_images/test_rgb.jpg', 'rb') as f:
    image_data = base64.b64encode(f.read()).decode('utf-8')

response = requests.post(
    ENDPOINT_URL,
    headers={\"Authorization\": f\"Bearer {HF_TOKEN}\"},
    json={
        \"operation\": \"sync\",
        \"inputs\": {
            \"image\": image_data,
            \"mode\": \"auto\"
        },
        \"parameters\": {
            \"resolution\": \"512\",
            \"seed\": 42
        }
    },
    timeout=300
)

assert response.status_code == 200
result = response.json()

# Save output
if 'outputs' in result and 'glb' in result['outputs']:
    glb_data = base64.b64decode(result['outputs']['glb'])
    with open('/tmp/test_auto_output.glb', 'wb') as f:
        f.write(glb_data)
elif 's3_urls' in result:
    glb_url = result['s3_urls']['glb']
    glb_data = requests.get(glb_url).content
    with open('/tmp/test_auto_output.glb', 'wb') as f:
        f.write(glb_data)

print(\"✅ TEST 2 PASSED: Auto removal mode works correctly\")
```

**Test 3: RGB + Mask Mode**

```python
# Load and encode RGB image and mask
with open('/tmp/test_images/test_rgb.jpg', 'rb') as f:
    image_data = base64.b64encode(f.read()).decode('utf-8')
with open('/tmp/test_images/test_mask.png', 'rb') as f:
    mask_data = base64.b64encode(f.read()).decode('utf-8')

response = requests.post(
    ENDPOINT_URL,
    headers={\"Authorization\": f\"Bearer {HF_TOKEN}\"},
    json={
        \"operation\": \"sync\",
        \"inputs\": {
            \"image\": image_data,
            \"mask\": mask_data,
            \"mode\": \"rgb+mask\"
        },
        \"parameters\": {
            \"resolution\": \"512\",
            \"seed\": 42
        }
    },
    timeout=300
)

assert response.status_code == 200
result = response.json()

# Save output
if 'outputs' in result and 'glb' in result['outputs']:
    glb_data = base64.b64decode(result['outputs']['glb'])
    with open('/tmp/test_mask_output.glb', 'wb') as f:
        f.write(glb_data)
elif 's3_urls' in result:
    glb_url = result['s3_urls']['glb']
    glb_data = requests.get(glb_url).content
    with open('/tmp/test_mask_output.glb', 'wb') as f:
        f.write(glb_data)

print(\"✅ TEST 3 PASSED: RGB+mask mode works correctly\")
```

**Test 4: Parameter Validation**

```python
# Test invalid resolution
response = requests.post(
    ENDPOINT_URL,
    headers={\"Authorization\": f\"Bearer {HF_TOKEN}\"},
    json={
        \"operation\": \"sync\",
        \"inputs\": {
            \"image\": image_data,
            \"mode\": \"rgba\"
        },
        \"parameters\": {
            \"resolution\": \"2048\"  # Invalid!
        }
    }
)

assert response.status_code == 400, \"Should reject invalid resolution\"
error = response.json()
assert 'error_code' in error, \"Missing error_code\"
assert error['error_code'] == 'INVALID_RESOLUTION', f\"Wrong error code: {error['error_code']}\"
print(\"✅ TEST 4 PASSED: Parameter validation works\")
```

**Test 5: Error Handling**

```python
# Test with oversized image (if possible)
# Test with corrupted base64
# Test with missing required fields
# Verify all return proper error_code

response = requests.post(
    ENDPOINT_URL,
    headers={\"Authorization\": f\"Bearer {HF_TOKEN}\"},
    json={
        \"operation\": \"sync\",
        \"inputs\": {
            \"image\": \"invalid_base64!!!\",
            \"mode\": \"rgba\"
        }
    }
)

assert response.status_code in [400, 500]
error = response.json()
assert 'error_code' in error
print(f\"✅ TEST 5 PASSED: Error handling works ({error['error_code']})\")
```

**Test 6: Async Job Flow**

```python
# Submit async job
response = requests.post(
    ENDPOINT_URL,
    headers={\"Authorization\": f\"Bearer {HF_TOKEN}\"},
    json={
        \"operation\": \"async\",
        \"inputs\": {
            \"image\": image_data,
            \"mode\": \"auto\"
        },
        \"parameters\": {
            \"resolution\": \"512\"
        }
    }
)

assert response.status_code == 200
result = response.json()
job_id = result['job_id']
print(f\"Job ID: {job_id}\")

# Poll status
import time
max_wait = 300  # 5 minutes
start = time.time()
while time.time() - start < max_wait:
    status_response = requests.post(
        ENDPOINT_URL,
        headers={\"Authorization\": f\"Bearer {HF_TOKEN}\"},
        json={
            \"operation\": \"status\",
            \"job_id\": job_id
        }
    )
    status = status_response.json()
    print(f\"Status: {status['status']}\")
    
    if status['status'] == 'completed':
        # Get S3 URL if available
        if 'uploads' in status and 'glb' in status['uploads']:
            upload_id = status['uploads']['glb']
            upload_status_response = requests.post(
                ENDPOINT_URL,
                headers={\"Authorization\": f\"Bearer {HF_TOKEN}\"},
                json={
                    \"operation\": \"upload_status\",
                    \"upload_id\": upload_id
                }
            )
            upload_status = upload_status_response.json()
            if 'download_url' in upload_status:
                glb_data = requests.get(upload_status['download_url']).content
                with open('/tmp/test_async_output.glb', 'wb') as f:
                    f.write(glb_data)
                print(\"✅ TEST 6 PASSED: Async job completed\")
        break
    elif status['status'] == 'failed':
        print(f\"❌ Job failed: {status.get('error')}\")
        break
    
    time.sleep(5)
```

**Test 7: Download Endpoint** (V4.0 feature)

```python
# Test download for sync job
response = requests.post(
    ENDPOINT_URL,
    headers={\"Authorization\": f\"Bearer {HF_TOKEN}\"},
    json={
        \"operation\": \"sync\",
        \"inputs\": {\"image\": image_data, \"mode\": \"rgba\"},
        \"parameters\": {\"resolution\": \"512\"}
    }
)

job_id = response.json()['job_id']

# Try download endpoint
download_response = requests.post(
    ENDPOINT_URL,
    headers={\"Authorization\": f\"Bearer {HF_TOKEN}\"},
    json={
        \"operation\": \"download\",
        \"job_id\": job_id
    }
)

assert download_response.status_code == 200
download_result = download_response.json()
if 'data' in download_result:
    glb_data = base64.b64decode(download_result['data'])
    with open('/tmp/test_download_output.glb', 'wb') as f:
        f.write(glb_data)
    print(\"✅ TEST 7 PASSED: Download endpoint works\")
```

### S3 Integration Testing (If Configured)

**Test S3 Upload:**
```python
# Submit job
response = requests.post(
    ENDPOINT_URL,
    headers={\"Authorization\": f\"Bearer {HF_TOKEN}\"},
    json={
        \"operation\": \"sync\",
        \"inputs\": {\"image\": image_data, \"mode\": \"rgba\"},
        \"parameters\": {\"resolution\": \"512\"}
    }
)

result = response.json()

# Check for S3 upload ID
assert 's3_upload_id' in result or 'uploads' in result, \"S3 upload not initiated\"

# If upload_id provided, check status
if 's3_upload_id' in result:
    upload_id = result['s3_upload_id']
    
    # Poll upload status
    for _ in range(30):  # Max 30 retries (30 seconds)
        upload_status_response = requests.post(
            ENDPOINT_URL,
            headers={\"Authorization\": f\"Bearer {HF_TOKEN}\"},
            json={
                \"operation\": \"upload_status\",
                \"upload_id\": upload_id
            }
        )
        upload_status = upload_status_response.json()
        
        if upload_status['status'] == 'completed':
            assert 'download_url' in upload_status, \"Missing S3 download URL\"
            # Verify URL is accessible
            s3_response = requests.head(upload_status['download_url'])
            assert s3_response.status_code == 200, \"S3 URL not accessible\"
            print(\"✅ S3 INTEGRATION TEST PASSED\")
            break
        elif upload_status['status'] == 'failed':
            print(f\"❌ S3 upload failed: {upload_status.get('error')}\")
            break
        
        time.sleep(1)
```

### Output Validation

**For each generated GLB file, verify:**

1. **File exists and has content:**
   ```python
   import os
   assert os.path.exists('/tmp/test_rgba_output.glb')
   assert os.path.getsize('/tmp/test_rgba_output.glb') > 1000  # At least 1KB
   ```

2. **Valid GLB format:**
   ```python
   with open('/tmp/test_rgba_output.glb', 'rb') as f:
       magic = f.read(4)
       assert magic == b'glTF', \"Invalid GLB magic number\"
       version = int.from_bytes(f.read(4), 'little')
       assert version == 2, f\"Unsupported glTF version: {version}\"
       length = int.from_bytes(f.read(4), 'little')
       assert length == os.path.getsize('/tmp/test_rgba_output.glb'), \"GLB length mismatch\"
   ```

3. **Can be loaded (optional, if glTF library available):**
   ```python
   try:
       import pygltflib
       glb = pygltflib.GLTF2().load('/tmp/test_rgba_output.glb')
       assert len(glb.meshes) > 0, \"GLB contains no meshes\"
       print(f\"✅ GLB valid: {len(glb.meshes)} meshes, {len(glb.materials)} materials\")
   except ImportError:
       print(\"⚠️  pygltflib not available, skipping deep validation\")
   ```

---

## 📊 Success Metrics

### Minimum Requirements

**ALL of the following must be true:**
- ✅ Handler deploys without errors
- ✅ Health endpoint returns version \"4.0\"
- ✅ All 7 minimalist tests pass (if testing minimalist handler)
- ✅ At least ONE end-to-end inference completes successfully
- ✅ Generated GLB files are valid glTF 2.0 format
- ✅ No unhandled exceptions in logs

### Optimal Results

**Strive for ALL of these:**
- ✅ All three input modes (RGBA, auto, rgb+mask) work correctly
- ✅ Parameter validation rejects invalid inputs with proper error codes
- ✅ Error handling returns structured responses
- ✅ S3 integration uploads and provides download URLs (if configured)
- ✅ Both sync and async workflows function properly
- ✅ Download endpoint works for ALL job types
- ✅ Generated 3D models are high quality and accurately represent input images
- ✅ Performance meets expectations (512: <10s, 1024: <30s)

---

## 🚨 Troubleshooting Guide

### Common Issues and Solutions

**Issue: Endpoint fails to start**
- Check logs for \"Model failed to load\" or import errors
- Verify GPU availability (requires 24GB+ VRAM)
- Ensure all dependencies in requirements.txt are compatible
- Try restarting endpoint

**Issue: \"GPU_OUT_OF_MEMORY\" errors**
- Use resolution=\"512\" instead of \"1024\"
- Reduce image size to 1024x1024 or smaller
- Restart endpoint to clear GPU memory
- Check for memory leaks in logs

**Issue: \"INFERENCE_FAILED\" errors**
- Verify input image quality (not blurry, good lighting)
- Ensure object is clearly visible with good contrast
- Try simpler background
- Reduce guidance parameters (e.g., ss_guidance=5.0)

**Issue: S3 uploads fail**
- Verify S3 environment variables are set correctly
- Check AWS credentials have s3:PutObject permission
- Ensure bucket exists and is in correct region
- Check bucket CORS configuration

**Issue: Generated GLB files are corrupted**
- Verify complete response was received (check Content-Length)
- Ensure base64 decoding is correct (no whitespace)
- Check for truncation in logs
- Try different resolution setting

**Issue: Tests time out**
- Increase timeout values (e.g., 600s for 1536 resolution)
- Check endpoint isn't cold-starting (first request slower)
- Verify no other jobs are blocking the queue
- Monitor GPU utilization

---

## 📄 Reference Documents

**CRITICAL:** Read these documents for complete technical specifications:

1. **[Trellis.2-4.0-Deployment-Plan.md](file:///Users/andre/Documents/Workspace/Antigravity/Trellis.2/docs/Trellis.2-4.0-Deployment-Plan.md)**
   - Step-by-step deployment instructions
   - Environment configuration
   - Deployment verification

2. **[Trellis.2-4.0-Testing-Guide.md](file:///Users/andre/Documents/Workspace/Antigravity/Trellis.2/docs/Trellis.2-4.0-Testing-Guide.md)**
   - Complete test procedures
   - Test data requirements
   - Validation criteria

3. **[Trellis.2-4.0-Implementation-Guide.md](file:///Users/andre/Documents/Workspace/Antigravity/Trellis.2/docs/Trellis.2-4.0-Implementation-Guide.md)**
   - System architecture
   - API specifications
   - Internal workflows

4. **[Trellis.2-4.0-Input-Output-Spec.md](file:///Users/andre/Documents/Workspace/Antigravity/Trellis.2/docs/Trellis.2-4.0-Input-Output-Spec.md)**
   - Input encoding/decoding
   - Output format details
   - Data flow diagrams

5. **[Trellis.2-4.0-Parameters-Reference.md](file:///Users/andre/Documents/Workspace/Antigravity/Trellis.2/docs/Trellis.2-4.0-Parameters-Reference.md)**
   - Complete parameter specifications
   - Valid value ranges
   - Performance trade-offs

6. **[Trellis.2-4.0-Error-Reference.md](file:///Users/andre/Documents/Workspace/Antigravity/Trellis.2/docs/Trellis.2-4.0-Error-Reference.md)**
   - All error codes
   - Troubleshooting steps
   - Error scenarios

7. **[Trellis.2-4.0-S3-Integration.md](file:///Users/andre/Documents/Workspace/Antigravity/Trellis.2/docs/Trellis.2-4.0-S3-Integration.md)**
   - S3 architecture
   - Configuration details
   - Upload workflows

8. **[Trellis.2-4.0-AUTHORITATIVE-INDEX.md](file:///Users/andre/Documents/Workspace/Antigravity/Trellis.2/docs/Trellis.2-4.0-AUTHORITATIVE-INDEX.md)**
   - Master documentation index
   - Quick start guide
   - File inventory

9. **[Trellis.2-Changes.md](file:///Users/andre/Documents/Workspace/Antigravity/Trellis.2/docs/Trellis.2-Changes.md)**
   - Complete version history
   - All changes across versions
   - Migration notes

---

## ✅ Final Checklist

**Before reporting completion, verify:**

- [ ] Read all reference documents listed above
- [ ] Deployed handler to HuggingFace successfully
- [ ] Health endpoint returns correct version
- [ ] Generated or obtained test images for all three modes
- [ ] Test 1 (RGBA mode) completed successfully
- [ ] Test 2 (auto mode) completed successfully
- [ ] Test 3 (rgb+mask mode) completed successfully
- [ ] Test 4 (parameter validation) completed successfully
- [ ] Test 5 (error handling) completed successfully
- [ ] Test 6 (async workflow) completed successfully OR documented why skipped
- [ ] Test 7 (download endpoint) completed successfully
- [ ] All generated GLB files validated
- [ ] S3 integration tested (if configured) OR documented as not configured
- [ ] Performance meets expectations
- [ ] No critical errors in logs
- [ ] Documentation updated with any findings or issues

**ONLY AFTER ALL ITEMS CHECKED:**
- [ ] Create comprehensive test report
- [ ] Document any failures or limitations
- [ ] Provide recommendations for improvement (if any)

---

**Remember:**
- **COMPLETENESS over SPEED**
- **ACCURACY over CONVENIENCE**
- **DO NOT STOP until ALL tests pass**
- **DOCUMENT everything thoroughly**
- **ASK for help if truly blocked**

Good luck! 🚀
