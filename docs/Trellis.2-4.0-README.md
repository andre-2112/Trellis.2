---
license: mit
pipeline_tag: image-to-3d
library_name: trellis2
tags:
- image-to-3d
- 3d-generation
- trellis
- production
- s3-integration
- async-uploads
- validation
---

# TRELLIS 2 Production Endpoint V4.0

Production-ready HuggingFace Inference Endpoint for TRELLIS.2-4B 3D generation model.

## Version 4.0 Features

### Major Improvements
- ✅ **Unified Job Tracking** - Both sync and async use same tracking system
- ✅ **Parameter Validation** - All parameters validated with clear error messages
- ✅ **Input Validation** - Image size and format validation
- ✅ **Error Code System** - Structured errors with error codes and suggestions
- ✅ **Status for Sync Jobs** - Track sync jobs just like async
- ✅ **Download for Both** - Download endpoint works for sync and async

### Core Features
- **Three Input Modes**: RGBA, RGB+auto, RGB+mask
- **Async S3 Uploads**: Non-blocking with automatic retry
- **Smart Download**: Base64 for small files, S3 for large
- **Parameter Validation**: Prevent invalid parameter errors
- **Input Validation**: Catch size/format issues early

## API Endpoints

### Operations
- `sync` - Synchronous inference (returns job_id)
- `async` - Asynchronous inference (returns job_id)
- `status` - Check job status (works for both sync and async)
- `upload_status` - Check S3 upload status
- `download` - Download GLB file (works for both sync and async)
- `health` - Health check

### Example Request (Sync)
```json
{
  "operation": "sync",
  "inputs": {
    "image": "base64_encoded_image_data",
    "mode": "rgba"
  },
  "parameters": {
    "resolution": "1024",
    "seed": 42
  }
}
```

### Example Response
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "glb_filename": "550e8400-e29b-41d4-a716-446655440000.glb",
  "total_time": 24.6,
  "storage": {
    "local_available": true,
    "s3_enabled": true,
    "s3_status": "pending",
    "s3_upload_id": "upload_abc123xyz"
  },
  "version": "4.0"
}
```

## Configuration

### Required Environment Variables (for S3)
```bash
S3_BUCKET_NAME=your-bucket-name
AWS_ACCESS_KEY_ID=AKIA...
AWS_SECRET_ACCESS_KEY=...
AWS_REGION=us-east-1
```

### Optional Configuration
```bash
# Upload queue
S3_UPLOAD_WORKERS=2
S3_MAX_RETRIES=5
S3_LOCAL_CLEANUP_DELAY=3600

# Validation limits
MAX_INPUT_DIMENSION=4096
MIN_INPUT_DIMENSION=256

# S3 URL expiration
S3_PRESIGNED_URL_EXPIRATION=86400
```

## Parameters Reference

| Parameter | Valid Values | Default | Description |
|-----------|-------------|---------|-------------|
| resolution | 512, 1024, 1536 | 1024 | Output mesh resolution |
| seed | 0-2147483647 | random | Random seed |
| decimation_target | 10000-10000000 | 1000000 | Target polygon count |
| texture_size | 512, 1024, 2048, 4096 | 2048 | Texture resolution |
| ss_steps | 1-50 | 12 | Sparse structure steps |
| shape_steps | 1-50 | 12 | Shape SLAT steps |
| tex_steps | 1-50 | 12 | Texture SLAT steps |

## Input Limits

- **Max image size**: 4096 x 4096 pixels
- **Min image size**: 256 x 256 pixels
- **Supported formats**: PNG, JPEG, WEBP
- **Base64 recommended max**: 10MB

## Performance

| Resolution | Inference Time | Output Size | Use Case |
|------------|----------------|-------------|----------|
| 512 | 3-5s | 2-5MB | Quick previews |
| 1024 | 17-25s | 8-20MB | Standard production |
| 1536 | 60-90s | 30-80MB | High quality |

## Error Codes

All errors include:
- `error`: Human-readable message
- `error_code`: Machine-readable code
- `details`: Additional context (optional)
- `suggestion`: How to fix (optional)

Common error codes:
- `INVALID_RESOLUTION` - Invalid resolution value
- `IMAGE_TOO_LARGE` - Image exceeds size limits
- `INVALID_MODE` - Invalid input mode
- `MISSING_IMAGE` - No image provided

## Resources

- **GitHub**: https://github.com/microsoft/TRELLIS.2
- **HuggingFace**: https://huggingface.co/microsoft/TRELLIS.2-4B
- **Documentation**: See deployment documentation for complete guide

## Version History

### V4.0 (2025-12-28)
- Unified job tracking for sync and async
- Complete parameter validation
- Input size validation
- Error code system
- Configurable S3 URL expiration
- Status endpoint for sync jobs
- Download endpoint for both types

### V3.1 (2025-12-28)
- Added download endpoint
- Smart download routing
- Complete I/O specification

### V3.0 (2025-12-28)
- Integrated S3 storage
- Async uploads with retry
- 11% faster responses

---

**Version**: 4.0  
**Status**: Production Ready  
**License**: MIT
