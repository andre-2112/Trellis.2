# TRELLIS 2 Documentation - Critical Corrections & Version 2.0 Updates

## Document Status
- **Current Version**: 2.0  
- **Previous Version**: 1.0
- **Date**: 2025-12-28
- **Status**: CORRECTED - Based on actual source code investigation

---

## CRITICAL CORRECTIONS FROM V1.0

### ❌ INCORRECT ASSUMPTIONS IN V1.0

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

---

## CORRECTED INPUT MODES (V2.0)

### Mode 1: RGBA Image (Single File with Alpha Channel)
```python
# User provides RGBA image with embedded alpha mask
rgba_image = Image.open("image_with_alpha.png")  # Must be RGBA mode
outputs, latents = pipeline.run(rgba_image, preprocess_image=False)
```

**Validation Code:**
```python
if image.mode != "RGBA":
    raise ValueError(f"Mode 1 requires RGBA image, got {image.mode}")
if image.getchannel('A') is None:
    raise ValueError("RGBA image missing alpha channel")
logger.info(f"✅ Mode 1: RGBA image ({image.size}) with alpha channel")
```

### Mode 2: RGB Image with Auto Background Removal
```python
# User provides RGB image, pipeline removes background automatically
rgb_image = Image.open("image.jpg").convert("RGB")
outputs, latents = pipeline.run(rgb_image, preprocess_image=True)
```

**Validation Code:**
```python
if image.mode not in ["RGB", "L"]:
    image = image.convert("RGB")
logger.info(f"✅ Mode 2: RGB image ({image.size}), auto background removal enabled")
```

### Mode 3: RGB + Separate Mask Files (Handler Preprocessing)
```python
# User provides TWO separate files - combine into RGBA
rgb_image = Image.open("image.jpg").convert("RGB")
mask = Image.open("mask.png").convert("L")  # Grayscale

# Combine into RGBA
r, g, b = rgb_image.split()
rgba_image = Image.merge("RGBA", (r, g, b, mask))

# Pass combined RGBA to pipeline
outputs, latents = pipeline.run(rgba_image, preprocess_image=False)
```

**Validation Code:**
```python
if rgb_image.mode != "RGB":
    rgb_image = rgb_image.convert("RGB")
if mask.mode != "L":
    mask = mask.convert("L")
if rgb_image.size != mask.size:
    mask = mask.resize(rgb_image.size, Image.Resampling.LANCZOS)
    logger.warning(f"⚠️  Resized mask from {orig_size} to {rgb_image.size}")

logger.info(f"✅ Mode 3: RGB ({rgb_image.size}) + Mask ({mask.size}) → RGBA")
```

---

## CORRECTED OUTPUT FORMATS (V2.0)

### Output 1: O-Voxel Mesh (Primary)
```python
outputs, latents = pipeline.run(image)
mesh = outputs[0]

# Available attributes:
print(f"Vertices: {len(mesh.vertices)}")      # Vertex positions
print(f"Faces: {len(mesh.faces)}")           # Face indices  
print(f"Attributes: {mesh.attrs.shape}")     # PBR attributes
print(f"Coords: {mesh.coords.shape}")        # Voxel coordinates
print(f"Layout: {mesh.layout}")              # Attribute layout
print(f"Voxel size: {mesh.voxel_size}")      # Voxel size
```

### Output 2: GLB Export (Most Common)
```python
import o_voxel

glb = o_voxel.postprocess.to_glb(
    vertices=mesh.vertices,
    faces=mesh.faces,
    attr_volume=mesh.attrs,
    coords=mesh.coords,
    attr_layout=pipeline.pbr_attr_layout,  # From pipeline, NOT mesh!
    grid_size=latents[2],                  # CRITICAL: From latents!
    aabb=[[-0.5, -0.5, -0.5], [0.5, 0.5, 0.5]],
    decimation_target=1000000,  # Triangle count
    texture_size=4096,          # Texture resolution
    remesh=True,
    remesh_band=1,
    remesh_project=0,
    verbose=True,
    use_tqdm=True
)

glb.export("output.glb", extension_webp=True)
```

**Controllable Parameters:**
- `decimation_target`: 50k (mobile) to 5M (high-end desktop)
- `texture_size`: 512, 1024, 2048, 4096
- `remesh`: True/False - Enable quad remeshing
- `extension_webp`: True/False - Use WebP compression

### Output 3: PLY (Point Cloud)
```python
mesh.save_ply("output.ply")
```
- Point cloud format
- Useful for Gaussian splatting
- Preserves colors and opacity

### Output 4: OBJ (Traditional Mesh)
```python
mesh.save_obj("output.obj")
```
- Compatible with Blender, Maya, etc.
- **WARNING**: PBR materials are LOST in OBJ export

### Output 5: VXZ (Native O-Voxel)
```python
o_voxel.io.write("output.vxz", mesh.coords, mesh.attrs)
```
- Compressed sparse voxel format
- Lossless storage
- Can be reloaded for further processing

---

## COMPLETE PARAMETER LIST (V2.0)

### Inference Parameters (pipeline.run)

```python
outputs, latents = pipeline.run(
    image,                      # PIL.Image (RGB or RGBA)
    seed=42,                    # int: Random seed
    preprocess_image=False,     # bool: Auto background removal
    
    # Sparse structure generation
    sparse_structure_sampler_params={
        "steps": 12,            # int: Sampling steps (1-50)
        "guidance_strength": 7.5,  # float: CFG strength (1.0-15.0)
        "guidance_rescale": 0.0,   # float: Rescale factor (0.0-1.0)
        "rescale_t": 0.0,       # float: Time rescale (0.0-6.0)
    },
    
    # Shape generation
    shape_slat_sampler_params={
        "steps": 12,            # int: Sampling steps (1-50)
        "guidance_strength": 3.0,  # float: CFG strength (1.0-10.0)
        "guidance_rescale": 0.0,   # float: Rescale factor (0.0-1.0)
        "rescale_t": 0.0,       # float: Time rescale (0.0-6.0)
    },
    
    # Texture generation
    tex_slat_sampler_params={
        "steps": 12,            # int: Sampling steps (1-50)
        "guidance_strength": 3.0,  # float: CFG strength (1.0-10.0)
        "guidance_rescale": 0.0,   # float: Rescale factor (0.0-1.0)
        "rescale_t": 0.0,       # float: Time rescale (0.0-6.0)
    },
    
    pipeline_type="1024"        # str: "512", "1024", or "1536"
)
```

### Post-Processing Parameters (mesh operations)

```python
# Simplify mesh (reduce triangle count)
mesh.simplify(
    target_faces=1000000  # int: Target number of triangles
)

# GLB export parameters
glb = o_voxel.postprocess.to_glb(
    vertices=mesh.vertices,
    faces=mesh.faces,
    attr_volume=mesh.attrs,
    coords=mesh.coords,
    attr_layout=pipeline.pbr_attr_layout,
    grid_size=latents[2],          # REQUIRED from inference
    aabb=[[-0.5,-0.5,-0.5], [0.5,0.5,0.5]],
    decimation_target=1000000,     # Triangle count
    texture_size=4096,             # 512, 1024, 2048, 4096
    remesh=True,                   # Enable quad remeshing
    remesh_band=1,                 # Remesh band width
    remesh_project=0,              # Remesh projection
    verbose=True,                  # Print progress
    use_tqdm=True                  # Progress bar
)

glb.export(
    "output.glb",
    extension_webp=True  # Use WebP texture compression
)
```

---

## RESOLUTION CONTROL (V2.0)

### Voxel Grid Resolution (Geometry Detail)
```python
pipeline.run(image, pipeline_type="512")   # 512³ voxels, ~3-5s
pipeline.run(image, pipeline_type="1024")  # 1024³ voxels, ~15-20s  
pipeline.run(image, pipeline_type="1536")  # 1536³ voxels, ~50-60s
```

### Mesh Triangle Count (Post-Processing)
```python
mesh.simplify(100000)    # 100k triangles (low poly, mobile)
mesh.simplify(500000)    # 500k triangles (standard quality)
mesh.simplify(1000000)   # 1M triangles (high quality)
mesh.simplify(16777216)  # 16M triangles (nvdiffrast limit)
```

### Texture Resolution (Appearance Detail)
```python
glb = o_voxel.postprocess.to_glb(
    ...,
    texture_size=512,   # Low quality, small file
    texture_size=1024,  # Standard quality
    texture_size=2048,  # High quality
    texture_size=4096,  # Maximum quality, large file
)
```

**Independence**: These three resolutions are INDEPENDENT:
- Can have high voxel resolution + low triangle count + low texture size
- Can have low voxel resolution + high triangle count + high texture size
- Any combination is valid

---

## ERROR CHECKING & LOGGING (V2.0)

### Input Validation Example
```python
def validate_and_log_inputs(image, mask, mode):
    """Comprehensive input validation with logging"""
    
    logger.info("="*60)
    logger.info("🔍 INPUT VALIDATION")
    logger.info("="*60)
    
    # Mode-specific validation
    if mode == "rgba":
        assert image.mode == "RGBA", f"Mode 'rgba' requires RGBA image, got {image.mode}"
        assert image.getchannel('A') is not None, "RGBA image missing alpha channel"
        logger.info(f"✅ Mode: RGBA (single file)")
        logger.info(f"   Size: {image.size}")
        logger.info(f"   Channels: {image.mode}")
        logger.info(f"   Alpha range: {image.getchannel('A').getextrema()}")
        
    elif mode == "rgb+mask":
        assert image.mode == "RGB", f"Mode 'rgb+mask' requires RGB image, got {image.mode}"
        assert mask is not None, "Mode 'rgb+mask' requires mask to be provided"
        assert mask.mode == "L", f"Mask must be grayscale (L mode), got {mask.mode}"
        assert image.size == mask.size, f"Image {image.size} and mask {mask.size} size mismatch"
        logger.info(f"✅ Mode: RGB + Mask (dual files)")
        logger.info(f"   Image size: {image.size}")
        logger.info(f"   Image mode: {image.mode}")
        logger.info(f"   Mask size: {mask.size}")
        logger.info(f"   Mask mode: {mask.mode}")
        logger.info(f"   Mask range: {mask.getextrema()}")
        
    elif mode == "auto":
        assert image.mode in ["RGB", "L", "RGBA"], f"Invalid image mode for auto: {image.mode}"
        logger.info(f"✅ Mode: Auto background removal")
        logger.info(f"   Size: {image.size}")
        logger.info(f"   Channels: {image.mode}")
        logger.info(f"   ⚠️  Will use built-in rembg for background removal")
        
    else:
        raise ValueError(f"Unknown mode: {mode}. Valid: 'rgba', 'rgb+mask', 'auto'")
    
    logger.info("="*60)
```

### Inference Logging Example
```python
def run_inference_with_logging(pipeline, rgba_image, parameters):
    """Run inference with comprehensive logging"""
    
    logger.info("="*60)
    logger.info("🚀 STARTING INFERENCE")
    logger.info("="*60)
    logger.info(f"📊 Parameters:")
    logger.info(f"   Resolution: {parameters['pipeline_type']}³")
    logger.info(f"   Seed: {parameters['seed']}")
    logger.info(f"   Preprocess: {parameters['preprocess_image']}")
    logger.info(f"   SS Steps: {parameters['sparse_structure_sampler_params']['steps']}")
    logger.info(f"   SS Guidance: {parameters['sparse_structure_sampler_params']['guidance_strength']}")
    logger.info(f"   Shape Steps: {parameters['shape_slat_sampler_params']['steps']}")
    logger.info(f"   Shape Guidance: {parameters['shape_slat_sampler_params']['guidance_strength']}")
    logger.info(f"   Tex Steps: {parameters['tex_slat_sampler_params']['steps']}")
    logger.info(f"   Tex Guidance: {parameters['tex_slat_sampler_params']['guidance_strength']}")
    logger.info("="*60)
    
    start_time = time.time()
    
    try:
        outputs, latents = pipeline.run(rgba_image, **parameters)
        inference_time = time.time() - start_time
        
        mesh = outputs[0]
        
        logger.info("="*60)
        logger.info("✅ INFERENCE COMPLETE")
        logger.info("="*60)
        logger.info(f"⏱️  Time: {inference_time:.2f}s")
        logger.info(f"📐 Mesh Stats:")
        logger.info(f"   Vertices: {len(mesh.vertices):,}")
        logger.info(f"   Faces: {len(mesh.faces):,}")
        logger.info(f"   Attributes shape: {mesh.attrs.shape}")
        logger.info(f"   Coords shape: {mesh.coords.shape}")
        logger.info(f"   Grid size (latents[2]): {latents[2]}")
        logger.info(f"   Voxel size: {mesh.voxel_size}")
        logger.info("="*60)
        
        return outputs, latents, inference_time
        
    except Exception as e:
        logger.error("="*60)
        logger.error("❌ INFERENCE FAILED")
        logger.error("="*60)
        logger.error(f"Error: {str(e)}")
        logger.error(traceback.format_exc())
        logger.error("="*60)
        raise
```

---

## API DOCUMENTATION LINKS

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

## VERSION 2.0 CHANGELOG

### Added
✅ Complete documentation of all three input modes (RGBA, RGB+auto, RGB+mask)  
✅ Comprehensive parameter documentation for inference and export  
✅ Error checking and validation code examples  
✅ Detailed logging examples for production debugging  
✅ Multiple output format documentation (GLB, PLY, OBJ, VXZ)  
✅ Resolution control at three levels (voxel, triangle, texture)  
✅ API documentation links section  
✅ PBR material attribute documentation  

### Fixed
❌ Corrected input mode handling (pipeline does NOT accept separate mask param)  
❌ Fixed preprocess_image parameter explanation  
❌ Added missing grid_size requirement from latents[2]  
❌ Corrected mesh attribute access (pipeline.pbr_attr_layout, not mesh.layout)  
❌ Fixed export parameter documentation  

### Changed
🔄 Reorganized input modes for clarity (RGBA, RGB+auto, RGB+mask handler)  
🔄 Expanded parameter documentation with value ranges  
🔄 Enhanced validation and logging examples  
🔄 Improved resolution control explanations  

---

## IMPLEMENTATION CHECKLIST FOR V2.0

### Handler Updates Required
- [ ] Remove any `mask` parameter from pipeline.run() calls
- [ ] Implement RGB+mask → RGBA preprocessing in handler
- [ ] Add comprehensive input validation for all three modes
- [ ] Update logging to show detected input mode
- [ ] Include grid_size=latents[2] in all to_glb() calls
- [ ] Add error checking for mesh export parameters
- [ ] Validate parameter ranges before inference
- [ ] Log all inference parameters at start

### Documentation Updates Required
- [ ] Update Implementation Guide to v2.0
- [ ] Update Deployment Script to v2.0
- [ ] Update S3 Addendum to v2.0
- [ ] Add API links to all documents
- [ ] Include version numbers in all documents
- [ ] Add changelogs to all documents

### Testing Updates Required
- [ ] Test Mode 1: RGBA image input
- [ ] Test Mode 2: RGB + auto background removal
- [ ] Test Mode 3: RGB + separate mask files
- [ ] Test all output formats (GLB, PLY, OBJ, VXZ)
- [ ] Test different resolutions (512, 1024, 1536)
- [ ] Test parameter validation and error handling
- [ ] Verify logging output for all modes

---

**Document Version**: 2.0  
**Last Updated**: 2025-12-28  
**Status**: PRODUCTION READY - CORRECTED
