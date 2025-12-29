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
---

# TRELLIS 2 Production Endpoint V3.0

High-performance private endpoint with integrated S3 storage and async upload architecture.

## Version

**Current Version**: 3.0  
**Last Updated**: 2025-12-28

## Features

- ✅ **Three Input Modes**: RGBA, RGB+auto, RGB+mask
- ✅ **Multiple Output Formats**: GLB, PLY, OBJ, VXZ
- ✅ **S3 Integration**: Async uploads with retry
- ✅ **Sync/Async Modes**: Direct or queued inference
- ✅ **Upload Tracking**: Check S3 upload progress
- ✅ **Auto Cleanup**: Delete local files after upload

## API Endpoints

### Sync Inference (Fast!)

```json
{
  "operation": "sync",
  "inputs": {
    "image": "base64_data",
    "mode": "rgba"
  },
  "parameters": {
    "resolution": "1024"
  }
}
```

Response includes `s3_upload_id` for tracking.

### Check Upload Status

```json
{
  "operation": "upload_status",
  "upload_id": "upload_xyz"
}
```

### Async Inference

```json
{
  "operation": "async",
  "inputs": {
    "image_url": "s3://bucket/image.jpg",
    "mode": "auto"
  }
}
```

## Configuration

Required environment variables:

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

## Links

- **GitHub**: https://github.com/microsoft/TRELLIS.2
- **HuggingFace**: https://huggingface.co/microsoft/TRELLIS.2-4B