# TRELLIS 2 API Investigation Report

## Investigation Date
2025-12-28

## Primary Sources Examined
1. HuggingFace Gradio App: https://huggingface.co/spaces/prithivMLmods/TRELLIS.2-Text-to-3D/raw/f17a7b021d65962b7369f287659c04af7fad06d4/app.py
2. GitHub Repository: https://github.com/microsoft/TRELLIS.2
3. O-Voxel Documentation: https://github.com/microsoft/TRELLIS.2/tree/main/o-voxel
4. Example Code: https://github.com/microsoft/TRELLIS.2/blob/main/example.py

---

## API: pipeline.run() Signature

```python
outputs, latents = pipeline.run(
    image,                          # PIL Image (RGB or RGBA)
    seed=42,                        # Random seed (int)
    preprocess_image=False,         # Auto background removal (bool)
    sparse_structure_sampler_params={
        "steps": 12,               # int, default: 12
        "guidance_strength": 7.5,  # float, default: 7.5
        "guidance_rescale": 0.0,   # float, default: 0.0
        "rescale_t": 0.0,          # float, default: 0.0
    },
    shape_slat_sampler_params={
        "steps": 12,               # int, default: 12
        "guidance_strength": 3.0,  # float, default: 3.0
        "guidance_rescale": 0.0,   # float, default: 0.0
        "rescale_t": 0.0,          # float, default: 0.0
    },
    tex_slat_sampler_params={
        "steps": 12,               # int, default: 12
        "guidance_strength": 3.0,  # float, default: 3.0
        "guidance_rescale": 0.0,   # float, default: 0.0
        "rescale_t": 0.0,          # float, default: 0.0
    },
    pipeline_type="1024"           # "512", "1024", or "1536"
)
```

---

## INPUT MODES (CONFIRMED)

### Mode 1: RGBA Image (preprocess_image=False)
- **Input**: Single PIL Image in RGBA mode
- **Alpha Channel**: User-provided mask embedded in alpha channel
- **Usage**: `pipeline.run(rgba_image, preprocess_image=False)`
- **Source**: Gradio app uses `image_mode="RGBA"` with `preprocess_image=False`

### Mode 2: RGB Image with Auto Background Removal (preprocess_image=True)
- **Input**: Single PIL Image in RGB mode
- **Processing**: Pipeline uses built-in `rembg` to automatically remove background
- **Usage**: `pipeline.run(rgb_image, preprocess_image=True)`
- **Note**: Pipeline has `rembg_model` attribute that can be enabled/disabled

### Mode 3: RGB + Separate Mask → RGBA (Handler Preprocessing)
- **NOT NATIVE TO PIPELINE**: The pipeline.run() does NOT accept separate mask parameter
- **Handler Implementation**: We combine RGB image + separate grayscale mask into RGBA before calling pipeline
- **Code**:
```python
rgb_image = Image.open("image.jpg").convert("RGB")
mask = Image.open("mask.png").convert("L")
r, g, b = rgb_image.split()
rgba_image = Image.merge("RGBA", (r, g, b, mask))
pipeline.run(rgba_image, preprocess_image=False)
```

---

## OUTPUTS (CONFIRMED)

### Primary Output: O-Voxel Mesh
```python
outputs, latents = pipeline.run(image)
mesh = outputs[0]  # O-Voxel mesh object
```

**Mesh Attributes:**
- `mesh.vertices` - Vertex positions
- `mesh.faces` - Face indices
- `mesh.attrs` - Volumetric attributes (Base Color, Metallic, Roughness, Opacity)
- `mesh.coords` - Voxel coordinates
- `mesh.layout` - PBR attribute layout
- `mesh.voxel_size` - Voxel size
- `mesh.simplify(target_faces)` - Mesh simplification method

**Latents:**
- `latents[0]` - Sparse structure latent
- `latents[1]` - Shape SLAT latent
- `latents[2]` - Grid size (required for GLB export!)
- `latents[3]` - Texture SLAT latent

### Export Format 1: GLB (Primary)
```python
glb = o_voxel.postprocess.to_glb(
    vertices=mesh.vertices,
    faces=mesh.faces,
    attr_volume=mesh.attrs,
    coords=mesh.coords,
    attr_layout=mesh.layout,      # OR pipeline.pbr_attr_layout
    grid_size=latents[2],          # REQUIRED: From latents!
    voxel_size=mesh.voxel_size,
    aabb=[[-0.5, -0.5, -0.5], [0.5, 0.5, 0.5]],
    decimation_target=1000000,     # Target triangle count
    texture_size=4096,             # Texture resolution
    remesh=True,                   # Enable remeshing
    remesh_band=1,                 # Remesh band
    remesh_project=0,              # Remesh projection
    verbose=True,                  # Progress output
    use_tqdm=True                  # Progress bar
)
glb.export("output.glb", extension_webp=True)
```

**GLB Parameters:**
- `decimation_target`: Triangle count (50,000 - 5,000,000)
  - 50k-150k: Low poly / mobile
  - 150k-500k: Standard quality
  - 1M-5M: High quality / desktop
- `texture_size`: Texture resolution (512, 1024, 2048, 4096)
  - 512: Low quality / fast
  - 1024: Standard
  - 2048: High quality
  - 4096: Maximum quality
- `extension_webp`: Use WebP format (smaller files)

### Export Format 2: PLY (Point Cloud)
```python
mesh.save_ply("output.ply")
```
- Point cloud format
- Useful for Gaussian splatting workflows
- Preserves color and opacity

### Export Format 3: OBJ (Traditional Mesh)
```python
mesh.save_obj("output.obj")
```
- Traditional mesh format
- Compatible with most 3D software (Blender, Maya, 3ds Max)
- Does NOT include PBR materials (materials lost)

### Export Format 4: VXZ (O-Voxel Native)
```python
o_voxel.io.write("output.vxz", coords, data)
```
- Native sparse voxel format
- Compressed storage
- Lossless

---

## RESOLUTION CONTROL

### Via pipeline_type Parameter
```python
pipeline.run(image, pipeline_type="512")   # 512³ voxels, ~3s on H100
pipeline.run(image, pipeline_type="1024")  # 1024³ voxels, ~17s on H100
pipeline.run(image, pipeline_type="1536")  # 1536³ voxels, ~60s on H100
```

### Via Mesh Simplification (Post-Processing)
```python
mesh.simplify(16777216)  # nvdiffrast limit (16M triangles)
mesh.simplify(1000000)   # 1M triangles
mesh.simplify(100000)    # 100k triangles
```

---

## PBR MATERIAL ATTRIBUTES

TRELLIS 2 generates full PBR materials:
- **Base Color** (RGB): Diffuse color
- **Metallic** (Grayscale): 0 = dielectric, 1 = metal
- **Roughness** (Grayscale): 0 = smooth, 1 = rough
- **Opacity/Alpha** (Grayscale): 0 = transparent, 1 = opaque

These are stored in `mesh.attrs` and baked into textures during GLB export.

---

## IMPORTANT DISCOVERIES

1. **Grid Size from Latents is REQUIRED**: The `to_glb()` export REQUIRES `grid_size=latents[2]`. Missing this causes export failures.

2. **Alpha Channel in GLB**: By default, GLB exports in OPAQUE mode. Alpha channel is in texture but not connected. Users must manually connect in 3D software.

3. **No Separate Mask Input**: The `pipeline.run()` does NOT accept a separate `mask` parameter. Handler must combine RGB+mask into RGBA before calling pipeline.

4. **preprocess_image Boolean**: 
   - `False`: Use provided alpha channel (RGBA input required)
   - `True`: Auto remove background with rembg (RGB input OK)

5. **Mesh Resolution vs Texture Resolution**:
   - `pipeline_type`: Controls voxel grid resolution (geometry detail)
   - `texture_size`: Controls texture map resolution (appearance detail)
   - These are INDEPENDENT - can have high-poly mesh with low-res texture or vice versa

---

## PARAMETERS THAT CANNOT BE CONTROLLED

Based on investigation, these are FIXED or NOT EXPOSED:
- Specific rembg model (uses default u2net)
- VAE encoding resolution (fixed at 16× downsampling)
- Number of attention heads
- Model architecture (4B parameters fixed)
- Training data distribution

---

## API DOCUMENTATION LINK

**Official Sources:**
- GitHub: https://github.com/microsoft/TRELLIS.2
- HuggingFace: https://huggingface.co/microsoft/TRELLIS.2-4B
- O-Voxel: https://github.com/microsoft/TRELLIS.2/tree/main/o-voxel
- Example Code: https://github.com/microsoft/TRELLIS.2/blob/main/example.py
- Gradio Demo: https://huggingface.co/spaces/prithivMLmods/TRELLIS.2-Text-to-3D

**Note**: No official API documentation exists beyond source code and examples.

---

## RECOMMENDED DEFAULT PARAMETERS

Based on Gradio app and example code:

**For Fast Preview (512³):**
```python
pipeline.run(
    image,
    seed=42,
    preprocess_image=True,  # Auto background removal
    sparse_structure_sampler_params={"steps": 12, "guidance_strength": 7.5},
    shape_slat_sampler_params={"steps": 12, "guidance_strength": 3.0},
    tex_slat_sampler_params={"steps": 12, "guidance_strength": 3.0},
    pipeline_type="512"
)
```

**For Production Quality (1024³):**
```python
pipeline.run(
    image,
    seed=42,
    preprocess_image=False,  # Use provided RGBA
    sparse_structure_sampler_params={"steps": 12, "guidance_strength": 7.5},
    shape_slat_sampler_params={"steps": 12, "guidance_strength": 3.0},
    tex_slat_sampler_params={"steps": 12, "guidance_strength": 3.0},
    pipeline_type="1024"
)
```

**For Maximum Quality (1536³):**
```python
pipeline.run(
    image,
    seed=42,
    preprocess_image=False,
    sparse_structure_sampler_params={"steps": 12, "guidance_strength": 7.5},
    shape_slat_sampler_params={"steps": 12, "guidance_strength": 3.0},
    tex_slat_sampler_params={"steps": 12, "guidance_strength": 3.0},
    pipeline_type="1536"
)
```

---

**Investigation Completed:** 2025-12-28  
**Confidence Level:** High (based on actual source code examination)
