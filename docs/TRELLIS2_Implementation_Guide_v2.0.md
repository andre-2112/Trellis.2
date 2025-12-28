# TRELLIS 2 Production Deployment - Implementation Guide

**Version:** 2.0  
**Date:** 2025-12-28  
**Status:** Production Ready - Corrected

---

## Executive Summary

This guide provides a comprehensive, production-ready deployment strategy for Microsoft's TRELLIS.2-4B model on HuggingFace Inference Endpoints. The implementation supports:

- ✅ **Three input modes**: RGBA single file, RGB + auto removal, RGB + separate mask
- ✅ **Multiple output formats**: GLB, PLY, OBJ, VXZ
- ✅ **Sync and async inference modes**
- ✅ **Job tracking and status endpoints**
- ✅ **Model caching with warm-start optimization**
- ✅ **Comprehensive error handling and logging**
- ✅ **Full parameter control** (resolution, sampling, export)
- ✅ **Local and S3 storage options** (see S3 addendum)

---

## Understanding TRELLIS 2's Input Requirements

### Three Supported Input Modes

**Mode 1: RGBA Image (Single File with Alpha Channel)**
```python
# User provides single RGBA PNG with transparency/mask as alpha channel
rgba_image = Image.open("image_with_alpha.png")
# Must be RGBA mode with valid alpha channel
outputs, latents = pipeline.run(rgba_image, preprocess_image=False)
```

**Mode 2: RGB Image with Auto Background Removal**
```python
# User provides regular RGB image, pipeline auto-removes background
rgb_image = Image.open("photo.jpg").convert("RGB")
# Pipeline uses built-in rembg to create alpha channel
outputs, latents = pipeline.run(rgb_image, preprocess_image=True)
```

**Mode 3: RGB Image + Separate Mask (Handler Preprocessing)**
```python
# User provides TWO files: image.jpg + mask.png
rgb_image = Image.open("image.jpg").convert("RGB")
mask = Image.open("mask.png").convert("L")  # Grayscale

# Handler combines them into RGBA
r, g, b = rgb_image.split()
rgba_image = Image.merge("RGBA", (r, g, b, mask))

# Pass combined RGBA to pipeline
outputs, latents = pipeline.run(rgba_image, preprocess_image=False)
```

**CRITICAL NOTE**: The `pipeline.run()` method does **NOT** accept a separate `mask` parameter. Our handler must preprocess RGB+mask into RGBA before calling the pipeline.

---

## Complete Pipeline API Signature

```python
outputs, latents = pipeline.run(
    image,                          # PIL.Image (RGB or RGBA)
    seed=42,                        # int: Random seed
    preprocess_image=False,         # bool: Auto background removal
    
    # Sparse structure generation (geometry scaffolding)
    sparse_structure_sampler_params={
        "steps": 12,                # int: Sampling steps (1-50)
        "guidance_strength": 7.5,   # float: CFG strength (1.0-15.0)
        "guidance_rescale": 0.0,    # float: Rescale factor (0.0-1.0)
        "rescale_t": 0.0,           # float: Time rescale (0.0-6.0)
    },
    
    # Shape generation (detailed geometry)
    shape_slat_sampler_params={
        "steps": 12,                # int: Sampling steps (1-50)
        "guidance_strength": 3.0,   # float: CFG strength (1.0-10.0)
        "guidance_rescale": 0.0,    # float: Rescale factor (0.0-1.0)
        "rescale_t": 0.0,           # float: Time rescale (0.0-6.0)
    },
    
    # Texture generation (PBR materials)
    tex_slat_sampler_params={
        "steps": 12,                # int: Sampling steps (1-50)
        "guidance_strength": 3.0,   # float: CFG strength (1.0-10.0)
        "guidance_rescale": 0.0,    # float: Rescale factor (0.0-1.0)
        "rescale_t": 0.0,           # float: Time rescale (0.0-6.0)
    },
    
    pipeline_type="1024"            # str: "512", "1024", or "1536"
)

# Returns:
# - outputs[0]: O-Voxel mesh object
# - latents[0]: Sparse structure latent
# - latents[1]: Shape SLAT latent
# - latents[2]: Grid size (REQUIRED for GLB export!)
# - latents[3]: Texture SLAT latent
```

---

## Output Formats & Export Options

### Output Format 1: GLB (Primary - Game Ready)

```python
import o_voxel

# Get mesh and latents from inference
mesh = outputs[0]
mesh.simplify(16777216)  # nvdiffrast limit

# Export to GLB with PBR materials
glb = o_voxel.postprocess.to_glb(
    vertices=mesh.vertices,
    faces=mesh.faces,
    attr_volume=mesh.attrs,
    coords=mesh.coords,
    attr_layout=pipeline.pbr_attr_layout,  # From pipeline, not mesh!
    grid_size=latents[2],                  # CRITICAL: Required from inference!
    aabb=[[-0.5, -0.5, -0.5], [0.5, 0.5, 0.5]],
    decimation_target=1000000,     # Triangle count: 50k-5M
    texture_size=4096,             # Texture resolution: 512, 1024, 2048, 4096
    remesh=True,                   # Enable quad remeshing
    remesh_band=1,                 # Remesh band width
    remesh_project=0,              # Remesh projection mode
    verbose=True,                  # Print progress
    use_tqdm=True                  # Show progress bar
)

glb.export("output.glb", extension_webp=True)
```

**GLB Export Parameters:**
- `decimation_target`: Final triangle count
  - 50,000-150,000: Mobile/AR/VR
  - 150,000-500,000: Standard desktop
  - 1,000,000-5,000,000: High-end/cinematic
- `texture_size`: Texture map resolution
  - 512: Low quality, small files
  - 1024: Standard quality
  - 2048: High quality
  - 4096: Maximum quality, large files
- `remesh`: Enable quad-dominant remeshing for better topology
- `extension_webp`: Use WebP compression (smaller files, same quality)

**PBR Materials Included:**
- Base Color (RGB)
- Metallic (0-1)
- Roughness (0-1)
- Opacity/Alpha (0-1)

### Output Format 2: PLY (Point Cloud)

```python
mesh.save_ply("output.ply")
```

**Use Cases:**
- Gaussian splatting workflows
- Point cloud visualization
- Scientific data analysis

### Output Format 3: OBJ (Traditional Mesh)

```python
mesh.save_obj("output.obj")
```

**⚠️ WARNING**: PBR materials are **LOST** in OBJ export. Only geometry is preserved.

**Use Cases:**
- Legacy 3D software compatibility
- Geometry-only workflows

### Output Format 4: VXZ (Native O-Voxel)

```python
o_voxel.io.write("output.vxz", mesh.coords, mesh.attrs)
```

**Use Cases:**
- Lossless storage
- Further processing in O-Voxel format
- Research and development

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                   HuggingFace Inference Endpoint                 │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────────────────────────────────────────────┐       │
│  │           Input Validation & Preprocessing            │       │
│  │  • Detect input mode (RGBA, RGB+auto, RGB+mask)     │       │
│  │  • Validate image formats and sizes                  │       │
│  │  • Combine RGB+mask → RGBA if needed                │       │
│  │  • Log input characteristics                         │       │
│  └──────────────────────────────────────────────────────┘       │
│                           │                                       │
│                           ▼                                       │
│  ┌──────────────────────────────────────────────────────┐       │
│  │           Model Cache (Warm-Start)                    │       │
│  │  • TRELLIS.2-4B (16.2GB)                            │       │
│  │  • Optional: rembg for auto background removal       │       │
│  │  • Cached at /root/.cache/huggingface/             │       │
│  │  • Warm-start with dummy inference                  │       │
│  └──────────────────────────────────────────────────────┘       │
│                           │                                       │
│                           ▼                                       │
│  ┌──────────────────────────────────────────────────────┐       │
│  │           Inference Engine                            │       │
│  │  • Sparse structure generation (geometry scaffold)   │       │
│  │  • Shape SLAT generation (detailed geometry)        │       │
│  │  • Texture SLAT generation (PBR materials)          │       │
│  │  • Returns: mesh + latents                          │       │
│  └──────────────────────────────────────────────────────┘       │
│                           │                                       │
│                           ▼                                       │
│  ┌──────────────────────────────────────────────────────┐       │
│  │           Post-Processing & Export                    │       │
│  │  • Mesh simplification                               │       │
│  │  • GLB export with PBR materials                    │       │
│  │  • Optional: PLY, OBJ, VXZ export                   │       │
│  │  • Texture baking and compression                   │       │
│  └──────────────────────────────────────────────────────┘       │
│                           │                                       │
│                           ▼                                       │
│  ┌──────────────────────────────────────────────────────┐       │
│  │              Enhanced Handler                         │       │
│  ├──────────────────────────────────────────────────────┤       │
│  │  Endpoints:                                           │       │
│  │    • POST /health        - Health check              │       │
│  │    • POST /sync          - Direct inference          │       │
│  │    • POST /async         - Submit job                │       │
│  │    • POST /status        - Check job status          │       │
│  │    • POST /result        - Retrieve result           │       │
│  │                                                       │       │
│  │  Features:                                            │       │
│  │    • Job queue with worker threads                   │       │
│  │    • Comprehensive error handling                    │       │
│  │    • Structured JSON logging                         │       │
│  │    • Progress tracking                               │       │
│  │    • Input mode detection                            │       │
│  └──────────────────────────────────────────────────────┘       │
│                           │                                       │
│                           ▼                                       │
│  ┌──────────────────────────────────────────────────────┐       │
│  │              Output Storage                           │       │
│  │  • Local: /tmp/outputs/                              │       │
│  │  • S3: s3://bucket/outputs/ (optional)               │       │
│  │  • Formats: GLB, PLY, OBJ, VXZ                       │       │
│  └──────────────────────────────────────────────────────┘       │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

---

## Resolution Control (Three Independent Levels)

### Level 1: Voxel Grid Resolution (Geometry Detail)

Controlled by `pipeline_type` parameter:

```python
# Low resolution - Fast preview
pipeline.run(image, pipeline_type="512")   # 512³ voxels
# Generation time: ~3-5s on A10G, ~2-3s on H100
# Use for: Rapid prototyping, previews

# Standard resolution - Production default
pipeline.run(image, pipeline_type="1024")  # 1024³ voxels
# Generation time: ~15-20s on A10G, ~10-15s on H100
# Use for: Most production assets

# High resolution - Maximum quality
pipeline.run(image, pipeline_type="1536")  # 1536³ voxels
# Generation time: ~50-60s on H100 (OOM on A10G)
# Use for: Hero assets, close-ups, cinematics
```

### Level 2: Triangle Count (Mesh Complexity)

Controlled by mesh simplification and decimation:

```python
# Simplify during inference (nvdiffrast limit)
mesh.simplify(16777216)  # 16M triangles maximum

# Simplify during GLB export
glb = o_voxel.postprocess.to_glb(
    ...,
    decimation_target=100000,   # 100k triangles (mobile/AR/VR)
    decimation_target=500000,   # 500k triangles (desktop games)
    decimation_target=1000000,  # 1M triangles (high-end)
    decimation_target=5000000,  # 5M triangles (offline rendering)
)
```

### Level 3: Texture Resolution (Appearance Detail)

Controlled by `texture_size` in GLB export:

```python
glb = o_voxel.postprocess.to_glb(
    ...,
    texture_size=512,   # Low quality, fast loading
    texture_size=1024,  # Standard quality
    texture_size=2048,  # High quality
    texture_size=4096,  # Maximum quality
)
```

**Key Insight**: These three resolutions are **INDEPENDENT**:
- Can have: 1536³ voxels + 100k triangles + 512px texture (detailed generation, optimized export)
- Can have: 512³ voxels + 5M triangles + 4096px texture (fast generation, detailed export)
- Any combination is valid based on your use case

---

## API Endpoint Specifications

### 1. Health Check

**Endpoint:** `POST /`  
**Body:**
```json
{
  "operation": "health"
}
```

**Response:**
```json
{
  "status": "healthy",
  "model_loaded": true,
  "device": "cuda",
  "gpu_memory_gb": 18.2,
  "queue_size": 0,
  "total_jobs": 5,
  "rembg_available": true,
  "timestamp": "2025-12-28T22:30:00Z"
}
```

### 2. Synchronous Inference

**Mode 1: RGBA Input**
```json
{
  "operation": "sync",
  "inputs": {
    "image": "base64_rgba_png_data",
    "mode": "rgba"
  },
  "parameters": {
    "resolution": "1024",
    "seed": 42,
    "ss_steps": 12,
    "ss_guidance": 7.5,
    "shape_steps": 12,
    "shape_guidance": 3.0,
    "tex_steps": 12,
    "tex_guidance": 3.0,
    "decimation_target": 1000000,
    "texture_size": 2048,
    "export_formats": ["glb", "ply"]
  }
}
```

**Mode 2: RGB with Auto Background Removal**
```json
{
  "operation": "sync",
  "inputs": {
    "image": "base64_rgb_jpg_data",
    "mode": "auto"
  },
  "parameters": {
    "resolution": "512"
  }
}
```

**Mode 3: RGB + Separate Mask**
```json
{
  "operation": "sync",
  "inputs": {
    "image": "base64_rgb_jpg",
    "mask": "base64_grayscale_png",
    "mode": "rgb+mask"
  },
  "parameters": {
    "resolution": "1024"
  }
}
```

**Response:**
```json
{
  "glb_base64": "...",
  "ply_base64": "...",
  "mesh_vertices": 45678,
  "mesh_faces": 89234,
  "inference_time": 17.3,
  "export_time": 7.2,
  "total_time": 24.5,
  "input_mode": "rgb+mask",
  "resolution": "1024",
  "timestamp": "2025-12-28T22:31:15Z"
}
```

### 3. Asynchronous Job Submission

**Endpoint:** `POST /`  
**Body:**
```json
{
  "operation": "async",
  "inputs": {
    "image_url": "https://example.com/image.jpg",
    "mask_url": "https://example.com/mask.png",
    "mode": "rgb+mask"
  },
  "parameters": {
    "resolution": "1536",
    "export_formats": ["glb", "obj", "ply"]
  }
}
```

**Response:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "submitted",
  "message": "Job submitted successfully",
  "estimated_time": "45-60s"
}
```

### 4. Check Job Status

**Endpoint:** `POST /`  
**Body:**
```json
{
  "operation": "status",
  "job_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**Response:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "processing",
  "progress": 0.6,
  "stage": "texture_generation",
  "created_at": "2025-12-28T22:30:00Z",
  "started_at": "2025-12-28T22:30:05Z",
  "estimated_completion": "2025-12-28T22:31:00Z"
}
```

### 5. Retrieve Job Result

**Endpoint:** `POST /`  
**Body:**
```json
{
  "operation": "result",
  "job_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**Response (Success):**
```json
{
  "result": {
    "glb_base64": "...",
    "obj_base64": "...",
    "ply_base64": "...",
    "mesh_vertices": 89234,
    "mesh_faces": 156789,
    "inference_time": 53.2,
    "export_time": 12.1,
    "total_time": 65.3
  },
  "status": "completed",
  "completed_at": "2025-12-28T22:31:05Z"
}
```

---

## Input Validation & Error Checking

### Comprehensive Input Validation Example

```python
def validate_inputs(image, mask, mode):
    """
    Validate inputs with comprehensive error checking and logging
    
    Args:
        image: PIL.Image
        mask: PIL.Image or None
        mode: str ("rgba", "auto", "rgb+mask")
    
    Returns:
        validated image (PIL.Image in RGBA mode)
    
    Raises:
        ValueError: If validation fails
    """
    logger.info("="*60)
    logger.info("🔍 INPUT VALIDATION")
    logger.info("="*60)
    
    if mode == "rgba":
        # Mode 1: RGBA single file
        if image.mode != "RGBA":
            raise ValueError(f"Mode 'rgba' requires RGBA image, got {image.mode}")
        
        alpha = image.getchannel('A')
        if alpha is None:
            raise ValueError("RGBA image missing alpha channel")
        
        alpha_min, alpha_max = alpha.getextrema()
        if alpha_min == alpha_max:
            logger.warning(f"⚠️  Alpha channel is constant ({alpha_min}), no transparency variation")
        
        logger.info(f"✅ Mode 1: RGBA (single file)")
        logger.info(f"   Size: {image.size}")
        logger.info(f"   Format: {image.format}")
        logger.info(f"   Alpha range: [{alpha_min}, {alpha_max}]")
        logger.info(f"   File size: {image.tell() if hasattr(image, 'tell') else 'N/A'}")
        
        return image
        
    elif mode == "auto":
        # Mode 2: Auto background removal
        if image.mode not in ["RGB", "L", "RGBA"]:
            logger.warning(f"⚠️  Converting {image.mode} to RGB for auto background removal")
            image = image.convert("RGB")
        
        logger.info(f"✅ Mode 2: Auto background removal")
        logger.info(f"   Size: {image.size}")
        logger.info(f"   Input mode: {image.mode}")
        logger.info(f"   Will use: Built-in rembg")
        logger.info(f"   Note: preprocess_image=True")
        
        # Return as-is, pipeline will handle background removal
        return image
        
    elif mode == "rgb+mask":
        # Mode 3: RGB + separate mask
        if mask is None:
            raise ValueError("Mode 'rgb+mask' requires mask to be provided")
        
        if image.mode != "RGB":
            logger.warning(f"⚠️  Converting {image.mode} to RGB")
            image = image.convert("RGB")
        
        if mask.mode != "L":
            logger.warning(f"⚠️  Converting mask from {mask.mode} to L (grayscale)")
            mask = mask.convert("L")
        
        if image.size != mask.size:
            orig_mask_size = mask.size
            mask = mask.resize(image.size, Image.Resampling.LANCZOS)
            logger.warning(f"⚠️  Resized mask from {orig_mask_size} to {image.size}")
        
        mask_min, mask_max = mask.getextrema()
        if mask_min == mask_max:
            raise ValueError(f"Mask is constant ({mask_min}), no foreground/background separation")
        
        logger.info(f"✅ Mode 3: RGB + Mask (dual files)")
        logger.info(f"   Image size: {image.size}")
        logger.info(f"   Image mode: {image.mode}")
        logger.info(f"   Mask size: {mask.size}")
        logger.info(f"   Mask mode: {mask.mode}")
        logger.info(f"   Mask range: [{mask_min}, {mask_max}]")
        
        # Combine into RGBA
        r, g, b = image.split()
        rgba_image = Image.merge("RGBA", (r, g, b, mask))
        
        logger.info(f"   Combined → RGBA ({rgba_image.size})")
        
        return rgba_image
        
    else:
        raise ValueError(f"Invalid mode: {mode}. Valid modes: 'rgba', 'auto', 'rgb+mask'")
    
    logger.info("="*60)
```

### Parameter Validation Example

```python
def validate_parameters(params):
    """Validate inference and export parameters"""
    
    # Resolution validation
    resolution = params.get("resolution", "1024")
    if resolution not in ["512", "1024", "1536"]:
        raise ValueError(f"Invalid resolution: {resolution}. Valid: 512, 1024, 1536")
    
    # Seed validation
    seed = params.get("seed", 42)
    if not isinstance(seed, int) or seed < 0:
        raise ValueError(f"Seed must be non-negative integer, got {seed}")
    
    # Steps validation
    for stage in ["ss", "shape", "tex"]:
        steps = params.get(f"{stage}_steps", 12)
        if not (1 <= steps <= 50):
            raise ValueError(f"{stage}_steps must be 1-50, got {steps}")
    
    # Guidance validation
    for stage in ["ss", "shape", "tex"]:
        guidance = params.get(f"{stage}_guidance", 3.0)
        if not (1.0 <= guidance <= 15.0):
            raise ValueError(f"{stage}_guidance must be 1.0-15.0, got {guidance}")
    
    # Decimation validation
    decimation = params.get("decimation_target", 1000000)
    if not (10000 <= decimation <= 10000000):
        raise ValueError(f"decimation_target must be 10k-10M, got {decimation}")
    
    # Texture size validation
    texture_size = params.get("texture_size", 2048)
    if texture_size not in [512, 1024, 2048, 4096]:
        raise ValueError(f"texture_size must be 512/1024/2048/4096, got {texture_size}")
    
    logger.info("✅ Parameters validated successfully")
```

---

## Logging & Monitoring

### Structured Logging Format

All logs follow this format with emojis for quick visual scanning:

```
{timestamp} - {level} - {emoji} {message}
```

**Emoji Key:**
- 🚀 Initialization/startup
- 🔍 Validation/inspection
- 🔄 Processing/inference
- ✅ Success
- ❌ Error
- ⚠️  Warning
- 📨 Request received
- 📊 Statistics/metrics
- 📦 Export/packaging
- 🧹 Cleanup
- 💾 Storage operations

### Example Log Output

```
2025-12-28 22:15:00 - INFO - 🚀 Initializing TRELLIS 2 Handler
2025-12-28 22:15:01 - INFO - 🔄 Loading model from microsoft/TRELLIS.2-4B
2025-12-28 22:16:46 - INFO - ✅ Model loaded in 105.3s
2025-12-28 22:16:51 - INFO - 🔥 Warm-starting with dummy inference
2025-12-28 22:16:58 - INFO - ✅ Warm-start complete
2025-12-28 22:16:58 - INFO - ✅ Handler ready
2025-12-28 22:17:00 - INFO - ============================================================
2025-12-28 22:17:00 - INFO - 📨 Received request: operation=sync
2025-12-28 22:17:00 - INFO - ============================================================
2025-12-28 22:17:00 - INFO - 🔍 INPUT VALIDATION
2025-12-28 22:17:00 - INFO - ✅ Mode 3: RGB + Mask (dual files)
2025-12-28 22:17:00 - INFO -    Image size: (1024, 1024)
2025-12-28 22:17:00 - INFO -    Mask range: [0, 255]
2025-12-28 22:17:00 - INFO -    Combined → RGBA (1024, 1024)
2025-12-28 22:17:01 - INFO - 🔄 Running inference at resolution 1024³
2025-12-28 22:17:01 - INFO - 📊 Parameters:
2025-12-28 22:17:01 - INFO -    Seed: 42
2025-12-28 22:17:01 - INFO -    SS Steps: 12, Guidance: 7.5
2025-12-28 22:17:01 - INFO -    Shape Steps: 12, Guidance: 3.0
2025-12-28 22:17:01 - INFO -    Tex Steps: 12, Guidance: 3.0
2025-12-28 22:17:18 - INFO - ✅ Inference complete in 17.2s
2025-12-28 22:17:18 - INFO - 📊 Mesh Stats:
2025-12-28 22:17:18 - INFO -    Vertices: 45,678
2025-12-28 22:17:18 - INFO -    Faces: 89,234
2025-12-28 22:17:18 - INFO -    Grid size: 1024
2025-12-28 22:17:19 - INFO - 📦 Exporting GLB...
2025-12-28 22:17:19 - INFO -    Target triangles: 1,000,000
2025-12-28 22:17:19 - INFO -    Texture size: 2048
2025-12-28 22:17:26 - INFO - ✅ GLB export complete in 7.1s
2025-12-28 22:17:26 - INFO - 💾 Saved: /tmp/outputs/abc123.glb (34.2 MB)
2025-12-28 22:17:26 - INFO - ✅ Request complete: 24.5s total
2025-12-28 22:17:26 - INFO - ============================================================
```

---

## Performance Optimization

### Model Loading Optimization

**Pre-download during container build:**
```dockerfile
RUN python -c "from trellis2.pipelines import Trellis2ImageTo3DPipeline; \
    pipeline = Trellis2ImageTo3DPipeline.from_pretrained('microsoft/TRELLIS.2-4B'); \
    print('Model cached successfully')"
```

**Warm-start in handler:**
```python
def warm_start_model(self):
    """Run dummy inference to compile CUDA kernels"""
    logger.info("🔥 Warm-starting model")
    dummy_rgba = Image.new('RGBA', (512, 512), (255, 255, 255, 255))
    try:
        _ = self.model.run(dummy_rgba, preprocess_image=False, pipeline_type="512")
        torch.cuda.empty_cache()
        logger.info("✅ Warm-start complete")
    except Exception as e:
        logger.warning(f"⚠️  Warm-start failed (non-critical): {e}")
```

### Memory Management

```python
import torch

# After each inference
torch.cuda.empty_cache()

# Monitor GPU memory
def log_gpu_memory():
    if torch.cuda.is_available():
        allocated = torch.cuda.memory_allocated() / 1e9
        reserved = torch.cuda.memory_reserved() / 1e9
        logger.info(f"📊 GPU Memory: {allocated:.2f}GB allocated, {reserved:.2f}GB reserved")
```

### Batch Processing Strategy

```python
# DON'T do this (reloads context each time)
for image in images:
    pipeline = load_model()  # ❌ Slow
    result = pipeline.run(image)

# DO this (keep model warm)
pipeline = load_model()  # ✅ Once
for image in images:
    result = pipeline.run(image)
    torch.cuda.empty_cache()  # Clear between runs
```

---

## Troubleshooting Guide

### Issue 1: "ModuleNotFoundError: No module named 'trellis2'"

**Symptoms:**
```
ModuleNotFoundError: No module named 'trellis2'
Exit code: 3
```

**Cause:** TRELLIS 2 not installed from GitHub

**Solution:** Verify `requirements.txt` includes:
```txt
git+https://github.com/microsoft/TRELLIS.2.git
```

**Check build logs for:**
```
Successfully installed trellis2
```

---

### Issue 2: "TypeError: to_glb() missing required argument: 'grid_size'"

**Symptoms:**
```
TypeError: to_glb() missing 1 required positional argument: 'grid_size'
```

**Cause:** Missing `grid_size=latents[2]` in GLB export

**Solution:**
```python
# ❌ WRONG
glb = o_voxel.postprocess.to_glb(
    vertices=mesh.vertices,
    faces=mesh.faces,
    ...
)

# ✅ CORRECT
glb = o_voxel.postprocess.to_glb(
    vertices=mesh.vertices,
    faces=mesh.faces,
    grid_size=latents[2],  # REQUIRED!
    ...
)
```

---

### Issue 3: "ValueError: Image mode must be RGBA"

**Symptoms:**
```
ValueError: Mode 'rgba' requires RGBA image, got RGB
```

**Cause:** Incorrect mode specified for input type

**Solution:** Match mode to input:
- RGBA image → `mode="rgba"`
- RGB image (auto removal) → `mode="auto"`
- RGB + mask → `mode="rgb+mask"`

---

### Issue 4: "CUDA out of memory"

**Symptoms:**
```
torch.cuda.OutOfMemoryError: CUDA out of memory
```

**Solutions:**
1. **Reduce resolution:**
   ```python
   pipeline.run(image, pipeline_type="512")  # Instead of 1024
   ```

2. **Upgrade GPU:**
   - A10G (24GB) → 512³, 1024³ OK
   - A100 (40GB/80GB) → 512³, 1024³, 1536³ OK

3. **Enable memory management:**
   ```python
   os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
   torch.cuda.empty_cache()  # After each inference
   ```

---

### Issue 5: Invalid Mask (Constant Values)

**Symptoms:**
```
ValueError: Mask is constant (0), no foreground/background separation
```

**Cause:** Mask image is all black or all white

**Solution:** Verify mask has variation:
```python
mask_min, mask_max = mask.getextrema()
if mask_min == mask_max:
    raise ValueError(f"Invalid mask: all pixels are {mask_min}")
```

---

## Testing Strategy

### End-to-End Test Plan

**Test 1: Health Check**
```bash
curl -X POST "$ENDPOINT_URL" \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"operation": "health"}'

# Expected: {"status": "healthy", "model_loaded": true}
```

**Test 2: Mode 1 - RGBA Input**
```python
# Create RGBA test image
image = Image.new('RGB', (512, 512), 'red')
mask = Image.new('L', (512, 512), 0)
draw = ImageDraw.Draw(mask)
draw.ellipse([100, 100, 412, 412], fill=255)
r, g, b = image.split()
rgba = Image.merge('RGBA', (r, g, b, mask))

# Encode and send
rgba_b64 = base64.b64encode(...)
response = requests.post(ENDPOINT_URL, json={
    "operation": "sync",
    "inputs": {"image": rgba_b64, "mode": "rgba"},
    "parameters": {"resolution": "512"}
})

assert response.status_code == 200
assert "glb_base64" in response.json()
```

**Test 3: Mode 2 - Auto Background Removal**
```python
# RGB image
rgb_image = Image.new('RGB', (512, 512), 'blue')
rgb_b64 = base64.b64encode(...)

response = requests.post(ENDPOINT_URL, json={
    "operation": "sync",
    "inputs": {"image": rgb_b64, "mode": "auto"},
    "parameters": {"resolution": "512"}
})

assert response.status_code == 200
```

**Test 4: Mode 3 - RGB + Mask**
```python
# Separate files
rgb_b64 = base64.b64encode(...)
mask_b64 = base64.b64encode(...)

response = requests.post(ENDPOINT_URL, json={
    "operation": "sync",
    "inputs": {
        "image": rgb_b64,
        "mask": mask_b64,
        "mode": "rgb+mask"
    },
    "parameters": {"resolution": "1024"}
})

assert response.status_code == 200
```

**Test 5: Async Workflow**
```python
# Submit
submit_resp = requests.post(ENDPOINT_URL, json={
    "operation": "async",
    "inputs": {...},
    "parameters": {"resolution": "1536"}
})
job_id = submit_resp.json()["job_id"]

# Poll status
while True:
    status_resp = requests.post(ENDPOINT_URL, json={
        "operation": "status",
        "job_id": job_id
    })
    if status_resp.json()["status"] == "completed":
        break
    time.sleep(5)

# Get result
result_resp = requests.post(ENDPOINT_URL, json={
    "operation": "result",
    "job_id": job_id
})
assert "glb_base64" in result_resp.json()["result"]
```

---

## API Documentation Links

### Official Documentation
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

## Cost Estimation

### GPU Instance Pricing (HuggingFace)

| Instance | VRAM | Cost/hour | Recommended For |
|----------|------|-----------|-----------------|
| nvidia-a10g-small | 24GB | ~$1.30 | Development, 512³/1024³ |
| nvidia-a10g-large | 48GB | ~$2.60 | Production, 1024³ batch |
| nvidia-a100-small | 40GB | ~$4.00 | High-volume, 1536³ |
| nvidia-a100-large | 80GB | ~$8.00 | Enterprise, batch 1536³ |

### Monthly Cost Examples

**Development (8 hours/day, 22 days):**
- Instance: A10G Small
- Usage: 176 hours/month
- Cost: **~$229/month**

**Production 24/7:**
- Instance: A10G Large
- Usage: 730 hours/month
- Cost: **~$1,898/month**

**On-Demand (Auto-scale):**
- Min: 0, Max: 1
- Actual: ~100 hours/month
- Cost: **~$130/month**

---

## Next Steps

1. ✅ Review this implementation guide
2. ✅ Check the deployment script (v2.0)
3. ✅ Prepare test images and masks
4. ✅ Set environment variables (HF_TOKEN, org)
5. ✅ Run deployment
6. ✅ Execute test suite
7. ✅ Monitor logs
8. ⚙️ (Optional) Set up S3 integration

---

## Version 2.0 Changelog

### Added ✅
- Complete documentation of all three input modes (RGBA, RGB+auto, RGB+mask)
- Comprehensive parameter documentation for all inference stages
- Multiple output format documentation (GLB, PLY, OBJ, VXZ)
- Three-level resolution control explanation
- Input validation and error checking examples
- Structured logging examples with emojis
- API documentation links section
- Troubleshooting guide with actual solutions
- Performance optimization strategies

### Fixed ❌
- Corrected input mode handling (pipeline does NOT accept separate mask parameter)
- Fixed `preprocess_image` parameter explanation
- Added missing `grid_size=latents[2]` requirement for GLB export
- Corrected mesh attribute access (`pipeline.pbr_attr_layout`, not `mesh.layout`)
- Fixed parameter value ranges and defaults

### Changed 🔄
- Reorganized input modes for clarity
- Expanded API endpoint specifications
- Enhanced validation examples
- Improved architecture diagram
- Updated troubleshooting with v2.0-specific issues

---

**Document Version:** 2.0  
**Previous Version:** 1.0  
**Last Updated:** 2025-12-28  
**Status:** Production Ready - Corrected  
**Author:** Generated for production deployment
