# TRELLIS 2 - Complete Version History and Changes

**Document Purpose:** Consolidated change log for all TRELLIS 2 versions  
**Last Updated:** 2025-12-29  
**Versions Covered:** 2.0, 3.0, 3.1, 3.1.1, 4.0

---

## Version 4.0 (2025-12-28)

**Status:** ✅ Production Ready - Zero Critical Gaps

### Major Architectural Changes

**✅ Unified Job Tracking**
- Both sync and async jobs use the same JobQueue system
- Status endpoint now works for sync jobs (not just async)
- Consistent UUID job_ids for all jobs
- Download endpoint works for both sync and async

**✅ Parameter Validation**
- All parameters validated before inference
- Invalid values return clear errors with error codes
- Complete parameters reference with all valid ranges

**✅ Input Validation**
- Image size validation (max 4096x4096, min 256x256)
- Format validation (PNG, JPEG, WEBP)
- Mask auto-conversion (RGB → grayscale)
- Early detection prevents wasted compute

**✅ Error Code System**
- 20+ structured error codes
- Each error includes: code, details, suggestion
- Complete error reference catalog

**✅ Configurable S3**
- Presigned URL expiration now configurable
- Default: 24 hours (86400 seconds)
- Set via S3_PRESIGNED_URL_EXPIRATION env var

### Breaking Changes from V3.1

1. **Sync job_ids now UUIDs** (was 8-char)
2. **Error format includes error_code** field
3. **Early validation** may reject requests before processing

### New Features

1. Parameter validation before inference
2. Input size validation  
3. Status endpoint works for sync jobs
4. Download endpoint works for async jobs
5. Configurable S3 URL expiration
6. Structured error responses

### Performance

- Same inference speed as V3.1
- 11% faster responses (maintained from V3.0)
- No performance regressions

### Gap Closure

**Critical Gaps Fixed: 4/4 (100%)**
1. Download endpoint scope → FIXED (unified job tracking)
2. Parameters reference missing → FIXED (complete reference + validation)
3. Input size limits undocumented → FIXED (validation + docs)
4. Error scenarios incomplete → FIXED (20+ error codes + complete reference)

**Important Gaps Fixed: 8/8 (100%)**
5. Workflow decision matrix → FIXED (in Input-Output-Spec.md)
6. Concurrency documentation → FIXED (in Implementation-Guide.md)
7. Mask validation unclear → FIXED (auto-conversion documented)
8. S3 URL expiration fixed → FIXED (configurable via env var)
9. Sync job tracking missing → FIXED (unified JobQueue)
10. Large file testing absent → FIXED (in Testing-Guide.md)
11. File cleanup details → FIXED (complete in S3-Integration.md)
12. Version inconsistency → FIXED (4.0 everywhere)

**Minor Gaps:** 11 deferred to V4.1+

---

## Version 3.1.1 (2025-12-28)

**Status:** Critical Patch Release  
**Type:** Documentation + Minor Code Fixes  
**Base:** V3.1

### Overview

This patch addresses **5 critical gaps** identified in V3.1 architecture analysis.

### Changes Summary

**Documentation Updates (4 files)**

1. **Input_Output_Specification_v3.1.md**
   - Added "Download Endpoint Scope" section
   - Added complete "Parameters Reference"
   - Added "Input Size Limits"
   - Added "Error Reference"
   - Added "Workflow Decision Matrix"

2. **Implementation_Guide_v3.1.md**
   - Updated download endpoint documentation with scope
   - Referenced parameters from I/O spec
   - Added error handling section

3. **Testing_Guide_v3.1.md**
   - Added test for async job with S3 download  
   - Added parameter validation tests
   - Added error scenario tests

4. **AUTHORITATIVE_DOCS_README.md**
   - Updated with V3.1.1 changes
   - Added "Known Limitations" section

**Code Updates (1 file)**

5. **handler_v3.1.py → handler_v3.1.1.py**
   - Fixed version string (3.0 → 3.1.1)
   - Improved download endpoint error messages
   - Added UUID detection for async job_ids

### Critical Gaps Fixed

1. ✅ **Download scope** - Now crystal clear (sync-only)
2. ✅ **Parameters** - Complete reference with valid ranges
3. ✅ **Size limits** - All constraints documented
4. ✅ **Errors** - Comprehensive error reference
5. ✅ **Version** - Fixed to 3.1.1

### Migration Notes

**No Breaking Changes** - This is a documentation and clarification release.
All V3.1 requests work identically in V3.1.1.

---

## Version 3.0 (2025-12-28)

**Status:** Production Ready  
**Type:** Major Feature Release

### What's New in V3.0

✅ **Integrated S3 Storage** - First-class S3 support, not an add-on  
✅ **Async Upload Queue** - 11% faster responses (no blocking)  
✅ **Automatic Retry** - Failed uploads retried automatically  
✅ **Upload Status Endpoint** - Track S3 upload progress  
✅ **Local Cleanup** - Auto-delete after successful upload

### Performance Improvements

| Operation | V2.0 | V3.0 | Improvement |
|-----------|------|------|-------------|
| User Wait Time | 27.5s | 24.6s | **11% faster** |
| S3 Upload | Blocking | Async | **Non-blocking** |

### New Features

- ✅ **Three Input Modes**: RGBA, RGB+auto, RGB+mask
- ✅ **Multiple Output Formats**: GLB, PLY, OBJ, VXZ
- ✅ **S3 Integration**: Async uploads with retry
- ✅ **Sync/Async Modes**: Direct or queued inference
- ✅ **Upload Tracking**: Check S3 upload progress
- ✅ **Auto Cleanup**: Delete local files after upload

### Architecture Changes

**Async Upload Queue**
- Non-blocking S3 uploads using background workers
- Automatic retry on failure (configurable max retries)
- Upload status tracking endpoint
- Configurable cleanup delay

**S3 Integration**
- First-class S3 support (not bolt-on)
- Presigned URLs for secure downloads
- Multi-part upload support for large files
- Automatic local file cleanup after successful upload

### Configuration

New environment variables:
```bash
# S3 (Required for V3.0)
S3_BUCKET_NAME=trellis2-storage
AWS_ACCESS_KEY_ID=AKIA...
AWS_SECRET_ACCESS_KEY=...
AWS_REGION=us-east-1

# Upload Queue (Optional)
S3_UPLOAD_WORKERS=2
S3_MAX_RETRIES=5
S3_RETRY_INTERVAL=300
S3_LOCAL_CLEANUP_DELAY=3600
```

---

## Version 2.0 (2025-12-28)

**Status:** CORRECTED - Based on actual source code investigation  
**Type:** Critical Corrections & Documentation Overhaul

### Critical Corrections from V1.0

**❌ INCORRECT ASSUMPTIONS IN V1.0**

**1. Input Mode Handling - INCORRECT**
- **V1.0 claimed**: Pipeline accepts separate `image` and `mask` parameters
- **REALITY**: Pipeline.run() does NOT have a `mask` parameter
- **Fix**: Handler must combine RGB+mask into RGBA before calling pipeline

**2. preprocess_image Parameter - INCOMPLETE**
- **V1.0**: Mentioned but not fully explained
- **REALITY**: 
  - `preprocess_image=True`: Uses built-in rembg for auto background removal (RGB input)
  - `preprocess_image=False`: Expects RGBA with alpha channel already set

**3. Missing Critical Parameter - latents[2]**
- **V1.0**: Did not mention `grid_size` requirement
- **REALITY**: `o_voxel.postprocess.to_glb()` REQUIRES `grid_size=latents[2]` from inference output
- **Impact**: Without this, GLB export fails

### Corrected Input Modes (V2.0)

**Mode 1: RGBA Image** (Single File with Alpha Channel)
- User provides RGBA image with embedded alpha mask
- Pass to pipeline with `preprocess_image=False`

**Mode 2: RGB Image with Auto Background Removal**
- User provides RGB image
- Pipeline removes background automatically with `preprocess_image=True`

**Mode 3: RGB + Separate Mask Files** (Handler Preprocessing)
- User provides TWO separate files
- Handler combines into RGBA before passing to pipeline
- Pass combined RGBA with `preprocess_image=False`

### Corrected Output Formats (V2.0)

**Output 1: O-Voxel Mesh** (Primary)
- Attributes: vertices, faces, attrs, coords, layout, voxel_size

**Output 2: GLB Export** (Most Common)
- Requires `grid_size=latents[2]` parameter (CRITICAL)
- Requires `attr_layout=pipeline.pbr_attr_layout` (from pipeline, NOT mesh)
- Controllable parameters: decimation_target, texture_size, remesh, extension_webp

**Output 3: PLY** (Point Cloud)
- Point cloud format
- Useful for Gaussian splatting
- Preserves colors and opacity

**Output 4: OBJ** (Traditional Mesh)
- Compatible with Blender, Maya, etc.
- **WARNING**: PBR materials are LOST in OBJ export

**Output 5: VXZ** (Native O-Voxel)
- Compressed sparse voxel format
- Lossless storage
- Can be reloaded for further processing

### Complete Parameter List (V2.0)

**Inference Parameters (pipeline.run)**
- `image`: PIL.Image (RGB or RGBA)
- `seed`: int (random seed)
- `preprocess_image`: bool (auto background removal)
- `sparse_structure_sampler_params`: steps, guidance_strength, guidance_rescale, rescale_t
- `shape_slat_sampler_params`: steps, guidance_strength, guidance_rescale, rescale_t
- `tex_slat_sampler_params`: steps, guidance_strength, guidance_rescale, rescale_t
- `pipeline_type`: "512", "1024", or "1536"

**Post-Processing Parameters**
- `mesh.simplify()`: target_faces
- `o_voxel.postprocess.to_glb()`: decimation_target, texture_size, remesh, extension_webp

### Resolution Control (V2.0)

**Voxel Grid Resolution** (Geometry Detail)
- 512³ voxels: ~3-5s
- 1024³ voxels: ~15-20s
- 1536³ voxels: ~50-60s

**Mesh Triangle Count** (Post-Processing)
- 100k triangles: low poly, mobile
- 500k triangles: standard quality
- 1M triangles: high quality
- 16M triangles: nvdiffrast limit

**Texture Resolution** (Appearance Detail)
- 512: Low quality, small file
- 1024: Standard quality
- 2048: High quality
- 4096: Maximum quality, large file

**Independence**: These three resolutions are INDEPENDENT and can be combined in any way.

### Version 2.0 Changelog

**Added**
- ✅ Complete documentation of all three input modes (RGBA, RGB+auto, RGB+mask)
- ✅ Comprehensive parameter documentation for inference and export
- ✅ Error checking and validation code examples
- ✅ Detailed logging examples for production debugging
- ✅ Multiple output format documentation (GLB, PLY, OBJ, VXZ)
- ✅ Resolution control at three levels (voxel, triangle, texture)
- ✅ API documentation links section
- ✅ PBR material attribute documentation

**Fixed**
- ❌ Corrected input mode handling (pipeline does NOT accept separate mask param)
- ❌ Fixed preprocess_image parameter explanation
- ❌ Added missing grid_size requirement from latents[2]
- ❌ Corrected mesh attribute access (pipeline.pbr_attr_layout, not mesh.layout)
- ❌ Fixed export parameter documentation

**Changed**
- 🔄 Reorganized input modes for clarity (RGBA, RGB+auto, RGB+mask handler)
- 🔄 Expanded parameter documentation with value ranges
- 🔄 Enhanced validation and logging examples
- 🔄 Improved resolution control explanations

---

## API Documentation Links

### Official Resources
- **GitHub Repository**: https://github.com/microsoft/TRELLIS.2
- **HuggingFace Model**: https://huggingface.co/microsoft/TRELLIS.2-4B
- **O-Voxel Library**: https://github.com/microsoft/TRELLIS.2/tree/main/o-voxel
- **Example Code**: https://github.com/microsoft/TRELLIS.2/blob/main/example.py
- **Gradio Demo**: https://huggingface.co/spaces/prithivMLmods/TRELLIS.2-Text-to-3D

### Community Resources
- **3DTrellis.com**: https://3dtrellis.com/
- **Trellis2.com**: https://trellis2.com/
- **Trellis2.pro**: https://trellis2.pro/

---

**Document Version:** 1.0  
**Created:** 2025-12-29  
**Status:** Complete - All versions consolidated
