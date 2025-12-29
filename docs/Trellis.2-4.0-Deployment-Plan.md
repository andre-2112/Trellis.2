# TRELLIS 2 V4.0 - Deployment Plan

**Version:** 4.0  
**Date:** 2025-12-28  
**Status:** Production Ready  
**For:** Claude Code Deployment Automation

---

## Overview

This document provides step-by-step deployment instructions for TRELLIS 2 V4.0 on HuggingFace Inference Endpoints. Follow the two-phase approach: test handler first, then production handler.

---

## Prerequisites

### Required
- HuggingFace account with Inference Endpoints access
- Python 3.10+ environment
- CUDA-capable GPU (A10G 24GB or A100 40GB+ recommended)

### Optional (for S3 integration)
- AWS S3 bucket
- AWS IAM credentials with S3 access

---

## File References

### Implementation Files

| File | Lines | Size | Purpose |
|------|-------|------|---------|
| `Trellis.2-4.0-handler-min.py` | 657 | ~24KB | Testing & validation |
| `Trellis.2-4.0-handler-full.py` | 1,176 | ~43KB | Production deployment |
| `Trellis.2-4.0-requirements.txt` | 32 | ~500B | Python dependencies |
| `Trellis.2-4.0-README.md` | ~150 | ~8KB | Endpoint documentation |

### Deploy As

When deploying to HuggingFace, rename files:
```bash
Trellis.2-4.0-handler-min.py  → handler.py  (Phase 1)
Trellis.2-4.0-handler-full.py → handler.py  (Phase 2)
Trellis.2-4.0-requirements.txt → requirements.txt
Trellis.2-4.0-README.md → README.md
```

---

## Phase 1: Deploy Test Handler (10-15 minutes)

### Purpose
- Verify environment setup
- Test model loading (16.2GB download)
- Validate all features work
- Test parameter validation (NEW in V4.0)
- Test input validation (NEW in V4.0)

### Step 1.1: Prepare Files

```bash
# Copy test handler
cp Trellis.2-4.0-handler-min.py handler.py
cp Trellis.2-4.0-requirements.txt requirements.txt
cp Trellis.2-4.0-README.md README.md
```

### Step 1.2: Create HuggingFace Endpoint

**Via Web UI:**
1. Go to https://huggingface.co/inference-endpoints
2. Click "Create new endpoint"
3. **Model Repository**: Leave empty (custom handler)
4. **Endpoint Name**: `trellis2-v4-test`
5. **Cloud Provider**: AWS
6. **Region**: us-east-1
7. **Instance Type**: 
   - **Recommended**: GPU [medium] - 1x Nvidia A10G (24GB)
   - **Alternative**: GPU [xlarge] - 1x Nvidia A100 (40GB)
8. **Automatic Scaling**: Off (for testing)
9. Click "Create Endpoint"

### Step 1.3: Upload Files

**Via Web UI:**
1. Go to endpoint settings
2. Upload `handler.py` (test handler)
3. Upload `requirements.txt`
4. Upload `README.md`
5. Click "Deploy"

**Model Download Time:** First deployment will download TRELLIS.2-4B model (~16.2GB, 5-10 minutes)

### Step 1.4: Wait for Ready Status

Monitor endpoint logs:
```
🧪 Initializing TRELLIS 2 Test Handler V4.0
🔍 Testing environment...
   PyTorch version: 2.x.x
   CUDA available: True
   GPU: NVIDIA A10G
📦 Pre-loading model...
🔄 Loading TRELLIS.2-4B model...
✅ Model loaded in XX.XXs
✅ Test handler ready
```

**Expected Time:** 
- First deployment: ~10-15 minutes (includes model download)
- Subsequent deployments: ~2-3 minutes

### Step 1.5: Run Test Suite

See **Trellis.2-4.0-Testing-Guide.md** for complete test procedures.

**Quick Test:**
```bash
export ENDPOINT_URL="https://your-endpoint.endpoints.huggingface.cloud"
export HF_TOKEN="hf_..."

# Test 1: Health check
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "health"}'

# Expected response:
{
  "status": "healthy",
  "handler": "minimalist-test",
  "version": "4.0",
  "model_loaded": true,
  "features": {
    "parameter_validation": "enabled",
    "input_validation": "enabled",
    "error_codes": "enabled"
  }
}

# Test 2: NEW - Validation tests
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "test_validation"}'

# Expected: All validation tests pass

# Test 3: Model loading
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "test_model_load"}'

# Test 4: Basic inference
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "test_inference", "resolution": "512"}'

# Test 5-7: All input modes
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "test_mode1"}'  # RGBA

curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "test_mode2"}'  # Auto removal

curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "test_mode3"}'  # RGB + mask
```

**✅ Phase 1 Complete When:**
- All 7 tests pass
- Version shows "4.0"
- Parameter validation working
- Input validation working
- Error codes present in responses

---

## Phase 2: Deploy Production Handler (5-10 minutes)

### Purpose
- Full feature set
- S3 integration
- Async job support
- Production-ready error handling

### Step 2.1: Configure Environment Variables

**Required for S3 Integration:**

```bash
# S3 Storage (Required for S3 features)
S3_BUCKET_NAME=trellis2-storage
AWS_ACCESS_KEY_ID=AKIA...
AWS_SECRET_ACCESS_KEY=...
AWS_REGION=us-east-1

# Upload Queue Configuration (Optional - defaults shown)
S3_UPLOAD_WORKERS=2
S3_MAX_RETRIES=5
S3_RETRY_INTERVAL=300
S3_LOCAL_CLEANUP_DELAY=3600
S3_MULTIPART_THRESHOLD=5242880

# NEW in V4.0
S3_PRESIGNED_URL_EXPIRATION=86400  # 24 hours (configurable)

# Input Validation Limits (Optional - defaults shown)
MAX_INPUT_DIMENSION=4096
MIN_INPUT_DIMENSION=256
```

**To Set Environment Variables in HuggingFace:**
1. Go to endpoint settings
2. Navigate to "Environment Variables" section
3. Add each variable as key-value pairs
4. Save changes

**Note:** S3 configuration is optional. Without S3:
- Local file storage only (1-hour retention)
- No persistent storage
- No presigned download URLs
- Handler will work but without S3 features

### Step 2.2: Prepare Production Files

```bash
# Copy production handler
cp Trellis.2-4.0-handler-full.py handler.py
# requirements.txt and README.md same as Phase 1
```

### Step 2.3: Update Endpoint

**Via Web UI:**
1. Go to endpoint settings
2. Stop endpoint (if running)
3. Replace `handler.py` with production version
4. Click "Deploy"

**Model Already Cached:** Deployment will be faster (~2-3 minutes) since model is cached

### Step 2.4: Verify Production Features

```bash
# Test 1: Health check
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "health"}'

# Expected response:
{
  "status": "healthy",
  "version": "4.0",
  "model_loaded": true,
  "s3_enabled": true,  # or false if S3 not configured
  "parameters_validation": "enabled",
  "input_validation": "enabled",
  "error_codes": "enabled"
}

# Test 2: Sync inference (with validation)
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

curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"operation\": \"sync\",
    \"inputs\": {\"image\": \"$IMAGE_B64\", \"mode\": \"rgba\"},
    \"parameters\": {\"resolution\": \"1024\", \"seed\": 42}
  }" | tee sync_response.json

# Expected response includes:
# - job_id (UUID format)
# - version: "4.0"
# - storage.s3_enabled
# - storage.s3_upload_id (if S3 configured)

# Test 3: Parameter validation (NEW)
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"operation\": \"sync\",
    \"inputs\": {\"image\": \"$IMAGE_B64\", \"mode\": \"rgba\"},
    \"parameters\": {\"resolution\": \"2048\"}
  }"

# Expected: Error with error_code "INVALID_RESOLUTION"

# Test 4: Status endpoint (NEW - works for sync)
JOB_ID=$(cat sync_response.json | jq -r '.job_id')
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"operation\": \"status\", \"job_id\": \"$JOB_ID\"}"

# Test 5: Download endpoint
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"operation\": \"download\", \"job_id\": \"$JOB_ID\"}"

# Test 6: S3 upload status (if configured)
UPLOAD_ID=$(cat sync_response.json | jq -r '.storage.s3_upload_id')
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"operation\": \"upload_status\", \"upload_id\": \"$UPLOAD_ID\"}"

# Test 7: Async job
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"operation\": \"async\",
    \"inputs\": {\"image\": \"$IMAGE_B64\", \"mode\": \"rgba\"},
    \"parameters\": {\"resolution\": \"512\"}
  }"
```

**✅ Phase 2 Complete When:**
- Health check shows version "4.0"
- Sync inference returns UUID job_id
- Parameter validation rejects invalid values
- Status endpoint works for sync jobs
- Download endpoint works
- S3 integration working (if configured)
- Async jobs working

---

## Environment Variable Reference

### S3 Configuration

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| S3_BUCKET_NAME | Yes* | - | S3 bucket for storage |
| AWS_ACCESS_KEY_ID | Yes* | - | AWS access key |
| AWS_SECRET_ACCESS_KEY | Yes* | - | AWS secret key |
| AWS_REGION | No | us-east-1 | AWS region |

*Required only if using S3 features

### Upload Queue Tuning

| Variable | Default | Range | Description |
|----------|---------|-------|-------------|
| S3_UPLOAD_WORKERS | 2 | 1-5 | Concurrent upload threads |
| S3_MAX_RETRIES | 5 | 1-10 | Max upload retry attempts |
| S3_RETRY_INTERVAL | 300 | 60-600 | Retry check interval (seconds) |
| S3_LOCAL_CLEANUP_DELAY | 3600 | 60-7200 | File cleanup delay (seconds) |
| S3_MULTIPART_THRESHOLD | 5242880 | 1MB-100MB | Multipart upload threshold (bytes) |

### NEW in V4.0

| Variable | Default | Range | Description |
|----------|---------|-------|-------------|
| S3_PRESIGNED_URL_EXPIRATION | 86400 | 3600-604800 | Presigned URL expiration (seconds) |
| MAX_INPUT_DIMENSION | 4096 | 1024-8192 | Maximum image dimension |
| MIN_INPUT_DIMENSION | 256 | 128-1024 | Minimum image dimension |

---

## Deployment Checklist

### Phase 1: Test Handler
- [ ] Files prepared (handler-min.py → handler.py)
- [ ] Endpoint created on HuggingFace
- [ ] Files uploaded
- [ ] Model downloaded (~16.2GB)
- [ ] Health check passes
- [ ] Validation tests pass (NEW)
- [ ] Model load test passes
- [ ] Inference tests pass (all resolutions)
- [ ] All 3 input modes work
- [ ] Version shows "4.0"

### Phase 2: Production Handler
- [ ] S3 environment variables configured (if using S3)
- [ ] Validation limits configured (if custom)
- [ ] Production handler deployed (handler-full.py → handler.py)
- [ ] Health check shows S3 status
- [ ] Sync inference works with validation
- [ ] Parameter validation rejects invalid values
- [ ] Input validation rejects oversized images
- [ ] Status endpoint works for sync jobs
- [ ] Download endpoint works for both types
- [ ] S3 uploads working (if configured)
- [ ] Async jobs working
- [ ] Error responses include error_code

---

## Troubleshooting

### Model Loading Fails

**Symptoms:** Handler never reaches "ready" state

**Solutions:**
1. Check endpoint logs for errors
2. Verify GPU instance has 24GB+ memory
3. Check network connectivity to HuggingFace Hub
4. Try restarting endpoint
5. Check CUDA compatibility

### Parameter Validation Not Working

**Symptoms:** Invalid parameters accepted

**Check:**
1. Handler version is 4.0 (check health endpoint)
2. Using production handler (not test handler)
3. Check logs for validation errors

### S3 Uploads Failing

**Symptoms:** `s3_status: "failed"`

**Solutions:**
1. Verify S3 credentials are correct
2. Check bucket permissions (PutObject, GetObject)
3. Verify bucket exists in specified region
4. Check IAM policy allows S3 access
5. Review endpoint logs for detailed error

### Downloads Timing Out

**Symptoms:** Download requests take >30s

**Solutions:**
1. Check if file is large (>20MB)
2. Use S3 download for large files
3. Verify local file hasn't expired (>1 hour)
4. Check endpoint isn't under heavy load

### Jobs Stuck in "processing"

**Symptoms:** Status never changes from "processing"

**Solutions:**
1. Check if endpoint has sufficient GPU memory
2. Review logs for inference errors
3. Try lower resolution
4. Restart endpoint if hung

---

## Performance Optimization

### For Speed
```bash
# Use lower resolution
{"resolution": "512"}

# Reduce sampling steps
{"ss_steps": 8, "shape_steps": 8, "tex_steps": 8}

# Lower decimation
{"decimation_target": 100000}
```

### For Quality
```bash
# Use higher resolution
{"resolution": "1536"}

# Increase sampling steps
{"ss_steps": 20, "shape_steps": 20, "tex_steps": 20}

# Higher decimation
{"decimation_target": 5000000}
```

### For File Size
```bash
# Lower texture size
{"texture_size": 1024}

# Lower decimation
{"decimation_target": 100000}
```

---

## Next Steps

After successful deployment:

1. **Read Testing Guide** for comprehensive testing
   → `Trellis.2-4.0-Testing-Guide.md`

2. **Read Implementation Guide** to understand architecture
   → `Trellis.2-4.0-Implementation-Guide.md`

3. **Read Parameters Reference** for parameter tuning
   → `Trellis.2-4.0-Parameters-Reference.md`

4. **Read Error Reference** for debugging
   → `Trellis.2-4.0-Error-Reference.md`

---

## Version History

### V4.0 (2025-12-28) - Current
- Unified job tracking
- Parameter validation
- Input validation
- Error code system
- Configurable S3 expiration
- Status works for sync
- Download works for both

### V3.1 (2025-12-28) - Previous
- Added download endpoint
- Smart download routing
- Complete I/O specification

### V3.0 (2025-12-28)
- Integrated S3 storage
- Async uploads
- 11% faster responses

---

**Document Version:** 4.0  
**Status:** Production Ready  
**Last Updated:** 2025-12-28
