# TRELLIS 2 V3.1 - Authoritative Documentation

**Version:** 3.1  
**Date:** 2025-12-28  
**Status:** ✅ AUTHORITATIVE - Production Ready

---

## 🎯 What's New in V3.1

### Critical Enhancement: Complete Input/Output Data Flow

**Problem in V3.0:**
- Unclear how to pass image/mask data (base64? URL? S3?)
- Sync response returned `glb_local_path` users couldn't access
- Only S3 download available (2-3 second wait)
- No examples showing actual data encoding/decoding

**Solution in V3.1:**
- ✅ **Complete I/O Specification** - Dedicated document explaining everything
- ✅ **Immediate Download** - New `/download/{job_id}` endpoint
- ✅ **Smart Download Logic** - Base64 for small files, S3 for large
- ✅ **Concrete Examples** - Python, Bash, Curl with actual encoding
- ✅ **Three Input Methods** - Base64, HTTP URL, S3 URL fully documented
- ✅ **Two Output Options** - Immediate (base64) or S3 (persistent)

---

## 📦 Complete V3.1 Document Package

### Core Implementation Files

1. **handler_v3.1.py** (1,180 lines)
   - Production handler with download endpoint
   - Smart download: base64 <5MB, S3 redirect >=5MB
   - All three input modes supported
   - Async S3 upload with retry

2. **handler_test_v3.0.py** (508 lines)
   - Minimalist test handler (unchanged - still valid)
   - Use for initial environment verification
   - Deploy this FIRST before production handler

3. **requirements_v3.0.txt** (32 lines)
   - Python dependencies (unchanged - still valid)
   - Includes boto3 for S3 integration

4. **README_v3.0.md** (107 lines)
   - HuggingFace endpoint README (unchanged - still valid)
   - Can be updated with V3.1 features if desired

---

### Authoritative Guides (The Master Documents)

5. **TRELLIS2_Implementation_Guide_v3.1.md**
   - **THE master implementation guide**
   - Complete architecture diagrams
   - API specifications with V3.1 download endpoint
   - References input/output specification
   - S3 configuration
   - Performance benchmarks
   - Migration paths
   - **Use this for:** Understanding system architecture

6. **TRELLIS2_Deployment_Script_v3.1.md**
   - **THE master deployment guide**
   - References handler_v3.1.py
   - Step-by-step deployment instructions
   - Environment variable configuration
   - Testing reference
   - **Use this for:** Deploying to HuggingFace

7. **TRELLIS2_Testing_Guide_v3.1.md**
   - **THE master testing guide**
   - Phase 1: Minimalist handler tests
   - Phase 2: Production handler tests
   - Complete curl commands with examples
   - Python test scripts
   - Input encoding examples (NEW)
   - Output decoding examples (NEW)
   - **Use this for:** Testing deployments

---

### Specialized Documentation

8. **TRELLIS2_Input_Output_Specification_v3.1.md** (NEW!)
   - **THE definitive I/O reference**
   - Three input methods fully explained
   - Two output options with examples
   - Base64 encoding examples
   - Download flow diagrams
   - Decision matrices
   - Complete Python/Bash examples
   - **Use this for:** Understanding data flow

9. **TRELLIS2_S3_Integration_Addendum_v3.1.md**
   - Async upload architecture
   - Upload queue design
   - Retry logic
   - Performance analysis
   - **Use this for:** S3 integration details

---

## 🚀 Quick Start

### 1. Deploy Minimalist Handler (Verify Environment)

```bash
# Copy test handler
cp handler_test_v3.0.py handler.py

# Deploy to HuggingFace with requirements_v3.0.txt

# Test
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "health"}'
```

### 2. Deploy Production Handler V3.1

```bash
# Copy production handler
cp handler_v3.1.py handler.py

# Configure S3 environment variables
# - S3_BUCKET_NAME
# - AWS_ACCESS_KEY_ID
# - AWS_SECRET_ACCESS_KEY

# Redeploy
```

### 3. Test Complete Flow

**See:** `TRELLIS2_Testing_Guide_v3.1.md`

**Quick test:**
```bash
# Encode image
IMAGE_B64=$(base64 -w 0 test.png)

# Inference
RESPONSE=$(curl -s -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"operation\": \"sync\",
    \"inputs\": {\"image\": \"$IMAGE_B64\", \"mode\": \"rgba\"},
    \"parameters\": {\"resolution\": \"1024\"}
  }")

# Download immediately
JOB_ID=$(echo $RESPONSE | jq -r '.job_id')
curl -s -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"operation\": \"download\", \"job_id\": \"$JOB_ID\"}" \
  | jq -r '.data' | base64 -d > output.glb
```

---

## 📊 Document Hierarchy

```
AUTHORITATIVE GUIDES (Read These First)
├── TRELLIS2_Implementation_Guide_v3.1.md ← Architecture & API
├── TRELLIS2_Deployment_Script_v3.1.md    ← Deployment steps  
└── TRELLIS2_Testing_Guide_v3.1.md        ← Testing procedures

SPECIALIZED REFERENCES (Deep Dives)
├── TRELLIS2_Input_Output_Specification_v3.1.md ← I/O data flow
└── TRELLIS2_S3_Integration_Addendum_v3.1.md    ← S3 details

IMPLEMENTATION FILES (Deploy These)
├── handler_v3.1.py          ← Production handler
├── handler_test_v3.0.py     ← Test handler
├── requirements_v3.0.txt    ← Dependencies
└── README_v3.0.md           ← HF endpoint README
```

---

## 🎓 Which Document for Which Task?

| Task | Document |
|------|----------|
| Understand architecture | Implementation Guide V3.1 |
| Deploy to HuggingFace | Deployment Script V3.1 |
| Test deployment | Testing Guide V3.1 |
| Encode images for input | Input/Output Specification V3.1 |
| Download GLB outputs | Input/Output Specification V3.1 |
| Setup S3 integration | S3 Integration Addendum V3.1 |
| Troubleshoot issues | Implementation Guide V3.1 + Testing Guide V3.1 |
| Understand upload queue | S3 Integration Addendum V3.1 |

---

## ✨ Key Features - V3.1 Architecture

### Input Options (3 Methods)
1. **Base64** - Embedded in JSON (simple, <10MB recommended)
2. **HTTP URL** - Public images (no auth required)
3. **S3 URL** - Private buckets (with credentials)

### Input Modes (3 Types)
1. **RGBA** - Single image with alpha channel
2. **RGB + Auto** - Built-in background removal
3. **RGB + Mask** - Separate mask file

### Output Options (2 Paths)
1. **Immediate** - `/download/{job_id}` returns base64 for files <5MB
2. **S3** - Presigned URL after 2-3 second upload (all sizes, persistent)

### Processing Modes
1. **Sync** - Immediate response with job_id, download ready instantly
2. **Async** - Job queue, poll for completion

---

## 📈 Version History

### V3.1 (Current) - Complete I/O Documentation
- ✅ Added download endpoint
- ✅ Smart download logic (size-based)
- ✅ Complete I/O specification document
- ✅ Concrete input/output examples
- ✅ Improved sync response format

### V3.0 (Previous) - Async S3 Uploads
- ✅ Integrated S3 storage
- ✅ Async upload queue
- ✅ 11% faster responses
- ❌ Unclear input/output handling (fixed in V3.1)

### V2.0 - Corrections
- ✅ Fixed input mode handling
- ✅ Corrected GLB export parameters
- ❌ No S3 integration

---

## 🎯 Success Criteria

**You know you've successfully deployed V3.1 when:**

1. ✅ Minimalist tests all pass (health, model_load, all modes)
2. ✅ Production handler returns `job_id` in sync responses
3. ✅ `/download/{job_id}` returns base64 data for small files
4. ✅ S3 upload completes within 2-3 seconds
5. ✅ All three input modes work (RGBA, auto, rgb+mask)
6. ✅ Can download via both immediate and S3 methods

---

## 📝 Change Log Summary

### V3.0 → V3.1 Changes

**Added:**
- Download endpoint for immediate file retrieval
- Input/Output Specification document
- Complete encoding/decoding examples
- Smart download logic (size-based routing)

**Changed:**
- Sync response format (job_id instead of local_path)
- Output strategy (dual path instead of S3-only)

**Fixed:**
- Accessibility (users can now download immediately)
- Documentation clarity (complete I/O data flow explained)

---

## 🔗 Related Resources

- **GitHub**: https://github.com/microsoft/TRELLIS.2
- **HuggingFace**: https://huggingface.co/microsoft/TRELLIS.2-4B
- **O-Voxel**: https://github.com/hzxie/O-Voxel

---

**Last Updated:** 2025-12-28  
**Status:** ✅ AUTHORITATIVE DOCUMENTATION  
**Version:** 3.1
