# TRELLIS 2 - Complete Parameters Reference

**Version:** 4.0  
**Date:** 2025-12-28  
**Status:** Authoritative Reference

---

## Overview

This document provides complete specifications for all inference parameters accepted by TRELLIS 2 V4.0. All parameters are validated before inference - invalid values return clear error messages with `error_code`.

---

## Core Parameters

### resolution

**Type:** string  
**Valid Values:** `"512"`, `"1024"`, `"1536"`  
**Default:** `"1024"`  
**Description:** Output mesh grid resolution. Higher values = more detail but longer processing.

**Performance Impact:**
| Value | Inference Time | Output Size | Vertices | Use Case |
|-------|----------------|-------------|----------|----------|
| `"512"` | 3-5s | 2-5MB | 10K-50K | Quick previews, testing |
| `"1024"` | 17-25s | 8-20MB | 50K-200K | Standard production |
| `"1536"` | 60-90s | 30-80MB | 200K-500K | High-quality exports |

**Example:**
```json
{"resolution": "1024"}
```

**Validation:**
- Invalid value → `INVALID_RESOLUTION` error
- Must be exact string match (not integer)

---

### seed

**Type:** integer  
**Valid Range:** `0` to `2147483647` (2^31 - 1)  
**Default:** Random  
**Description:** Random seed for reproducible results. Same seed + same input = same output.

**Use Cases:**
- **Reproducibility**: Use specific seed to recreate exact result
- **Variations**: Change seed to generate different interpretations
- **A/B Testing**: Compare parameter changes with fixed seed

**Example:**
```json
{"seed": 42}
```

**Validation:**
- Value < 0 → `PARAMETER_OUT_OF_RANGE` error
- Value > 2147483647 → `PARAMETER_OUT_OF_RANGE` error
- Non-integer → Type error

---

### decimation_target

**Type:** integer  
**Valid Range:** `10,000` to `10,000,000`  
**Default:** `1,000,000`  
**Description:** Target polygon count after mesh simplification. Lower = smaller files but less detail.

**Quality Guidelines:**
| Target | Output Size | Detail Level | Use Case |
|--------|-------------|--------------|----------|
| 10,000-50,000 | ~1-2MB | Low detail | Mobile, web preview |
| 100,000-500,000 | ~3-8MB | Medium detail | Standard viewing |
| 1,000,000 | ~8-15MB | High detail | Recommended default |
| 2,000,000-5,000,000 | ~15-40MB | Very high | Professional use |
| 5,000,000-10,000,000 | ~40-80MB | Maximum | Archival quality |

**Example:**
```json
{"decimation_target": 1000000}
```

**Validation:**
- Value < 10,000 → `PARAMETER_OUT_OF_RANGE` error
- Value > 10,000,000 → `PARAMETER_OUT_OF_RANGE` error

---

### texture_size

**Type:** integer  
**Valid Values:** `512`, `1024`, `2048`, `4096`  
**Default:** `2048`  
**Description:** Texture resolution in pixels (square). Higher = better quality but larger files.

**Size Impact:**
| Value | File Size Impact | Quality | Use Case |
|-------|-----------------|---------|----------|
| 512 | +0.5-1MB | Low | Quick previews |
| 1024 | +1-2MB | Medium | Web viewing |
| 2048 | +2-5MB | High | Recommended default |
| 4096 | +5-15MB | Very high | Print, professional |

**Example:**
```json
{"texture_size": 2048}
```

**Validation:**
- Invalid value → `INVALID_PARAMETER` error
- Must be power of 2 in range [512, 4096]

---

## Advanced Sampler Parameters

### Sparse Structure Sampler

#### ss_steps
**Type:** integer  
**Valid Range:** `1` to `50`  
**Default:** `12`  
**Description:** Number of sampling steps for sparse structure generation.

**Quality vs Speed:**
- **1-5 steps**: Very fast, low quality
- **8-12 steps**: Balanced (recommended)
- **15-25 steps**: High quality, slower
- **25-50 steps**: Diminishing returns

#### ss_guidance
**Type:** float  
**Valid Range:** `0.0` to `15.0`  
**Default:** `7.5`  
**Description:** Guidance strength for sparse structure. Higher = more adherence to input.

**Guidelines:**
- **0-3**: Weak guidance, more variation
- **5-10**: Balanced (recommended range)
- **10-15**: Strong guidance, may over-fit

**Example:**
```json
{
  "ss_steps": 12,
  "ss_guidance": 7.5
}
```

---

### Shape SLAT Sampler

#### shape_steps
**Type:** integer  
**Valid Range:** `1` to `50`  
**Default:** `12`  
**Description:** Number of sampling steps for shape generation.

#### shape_guidance
**Type:** float  
**Valid Range:** `0.0` to `10.0`  
**Default:** `3.0`  
**Description:** Guidance strength for shape. Lower than ss_guidance typically.

**Example:**
```json
{
  "shape_steps": 12,
  "shape_guidance": 3.0
}
```

---

### Texture SLAT Sampler

#### tex_steps
**Type:** integer  
**Valid Range:** `1` to `50`  
**Default:** `12`  
**Description:** Number of sampling steps for texture generation.

#### tex_guidance
**Type:** float  
**Valid Range:** `0.0` to `10.0`  
**Default:** `3.0`  
**Description:** Guidance strength for texture generation.

**Example:**
```json
{
  "tex_steps": 12,
  "tex_guidance": 3.0
}
```

---

## Parameter Presets

### Fast (Low Quality)
```json
{
  "resolution": "512",
  "ss_steps": 8,
  "ss_guidance": 6.0,
  "shape_steps": 8,
  "shape_guidance": 2.5,
  "tex_steps": 8,
  "tex_guidance": 2.5,
  "decimation_target": 100000,
  "texture_size": 1024
}
```
**Performance:** ~3-4s  
**Use Case:** Quick previews, iteration

---

### Balanced (Recommended)
```json
{
  "resolution": "1024",
  "ss_steps": 12,
  "ss_guidance": 7.5,
  "shape_steps": 12,
  "shape_guidance": 3.0,
  "tex_steps": 12,
  "tex_guidance": 3.0,
  "decimation_target": 1000000,
  "texture_size": 2048
}
```
**Performance:** ~17-25s  
**Use Case:** Standard production

---

### High Quality (Slow)
```json
{
  "resolution": "1536",
  "ss_steps": 20,
  "ss_guidance": 9.0,
  "shape_steps": 20,
  "shape_guidance": 4.0,
  "tex_steps": 20,
  "tex_guidance": 4.0,
  "decimation_target": 5000000,
  "texture_size": 4096
}
```
**Performance:** ~60-120s  
**Use Case:** Final renders, archival

---

## Complete Parameter Example

```json
{
  "operation": "sync",
  "inputs": {
    "image": "base64_data...",
    "mode": "rgba"
  },
  "parameters": {
    "resolution": "1024",
    "seed": 42,
    "decimation_target": 1000000,
    "texture_size": 2048,
    "ss_steps": 12,
    "ss_guidance": 7.5,
    "shape_steps": 12,
    "shape_guidance": 3.0,
    "tex_steps": 12,
    "tex_guidance": 3.0
  }
}
```

---

## Validation Behavior

### How Validation Works

1. **Before inference**: All parameters validated
2. **Invalid parameter**: Request rejected with error
3. **Error response**: Includes error_code and details
4. **No partial processing**: If validation fails, no resources consumed

### Validation Error Example

**Request:**
```json
{"parameters": {"resolution": "2048"}}
```

**Response:**
```json
{
  "error": "Invalid resolution: 2048",
  "error_code": "INVALID_RESOLUTION",
  "details": {
    "valid_values": ["512", "1024", "1536"],
    "provided": "2048"
  },
  "suggestion": "Use: 512, 1024, or 1536"
}
```

---

## Performance Optimization Guide

### For Speed
- Use `resolution="512"`
- Reduce steps to 8-10
- Lower `decimation_target` to 100,000
- Use `texture_size=1024`

### For Quality
- Use `resolution="1536"`
- Increase steps to 15-20
- Higher `decimation_target` (2M-5M)
- Use `texture_size=4096`

### For File Size
- Lower `decimation_target`
- Lower `texture_size`
- Accept slightly lower quality

---

## GPU Memory Requirements

| Resolution | Steps | Decimation | GPU Memory | Recommended |
|------------|-------|------------|------------|-------------|
| 512 | 8-12 | 100K | ~4GB | Any 24GB+ |
| 1024 | 12 | 1M | ~8GB | A10G, A100 |
| 1024 | 20 | 1M | ~10GB | A10G, A100 |
| 1536 | 12 | 1M | ~16GB | A100 40GB+ |
| 1536 | 20 | 5M | ~20GB | A100 40GB+ |

---

## Common Questions

**Q: What's the difference between steps and guidance?**  
A: Steps = how many iterations, Guidance = how strongly to follow input

**Q: Should I use same steps for all samplers?**  
A: Usually yes, but you can adjust individually for fine control

**Q: Why is resolution a string not integer?**  
A: TRELLIS 2 uses predefined pipeline configurations per resolution

**Q: Can I use custom resolutions?**  
A: No, only 512, 1024, 1536 are supported (model architecture limitation)

**Q: Does higher decimation always mean better quality?**  
A: Not always - above ~2M you may see diminishing returns

---

**Document Version:** 4.0  
**Status:** Authoritative Reference  
**Last Updated:** 2025-12-28
