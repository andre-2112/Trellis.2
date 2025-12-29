# TRELLIS 2 S3 Integration Addendum

**Version:** 2.0  
**Date:** 2025-12-28  
**Status:** Production Ready - Corrected

---

## Overview

This document extends the base TRELLIS 2 deployment (v2.0) with Amazon S3 storage integration for persistent input/output storage. This enables:

- ✅ **Persistent storage** beyond container lifecycle
- ✅ **Direct download URLs** with signed access  
- ✅ **Zero disk usage** on the endpoint instance
- ✅ **Automatic lifecycle policies** for cleanup
- ✅ **Multi-region support** for global deployment
- ✅ **All three input modes** supported (RGBA, auto, rgb+mask)

---

## Architecture with S3

```
┌─────────────────────────────────────────────────────────────────┐
│                   HuggingFace Inference Endpoint                 │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │              Request Handler                              │  │
│  │  1. Receive inputs (base64, URLs, or S3 paths)          │  │
│  │  2. Download from S3/HTTP if URL provided               │  │
│  │  3. Validate and preprocess (Mode 1/2/3)                │  │
│  │  4. Run TRELLIS 2 inference                             │  │
│  │  5. Upload outputs to S3                                │  │
│  │  6. Return S3 presigned URLs                            │  │
│  └──────────────────────────────────────────────────────────┘  │
│                           │                                      │
└───────────────────────────┼──────────────────────────────────────┘
                            │
                            ▼
        ┌───────────────────────────────────────┐
        │          Amazon S3 Bucket              │
        ├───────────────────────────────────────┤
        │                                        │
        │  inputs/{job_id}/                     │
        │    ├── image.png     (RGB or RGBA)   │
        │    └── mask.png      (if Mode 3)     │
        │                                        │
        │  outputs/{job_id}/                    │
        │    ├── output.glb                     │
        │    ├── output.ply    (optional)       │
        │    ├── output.obj    (optional)       │
        │    └── output.vxz    (optional)       │
        │                                        │
        │  Lifecycle Policy:                    │
        │    • inputs: Delete after 1 day       │
        │    • outputs: Delete after 30 days    │
        │                                        │
        └───────────────────────────────────────┘
```

---

## S3 Setup

### 1. Create S3 Bucket

```bash
# Using AWS CLI
aws s3 mb s3://trellis2-storage --region us-east-1

# Set public access block (recommended for security)
aws s3api put-public-access-block \
  --bucket trellis2-storage \
  --public-access-block-configuration \
    "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true"

# Enable versioning (optional, for disaster recovery)
aws s3api put-bucket-versioning \
  --bucket trellis2-storage \
  --versioning-configuration Status=Enabled
```

### 2. Create IAM User for Endpoint

```bash
# Create IAM user
aws iam create-user --user-name trellis2-endpoint

# Create policy
cat > trellis2-policy.json << 'EOF'
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:PutObject",
        "s3:GetObject",
        "s3:DeleteObject",
        "s3:ListBucket"
      ],
      "Resource": [
        "arn:aws:s3:::trellis2-storage",
        "arn:aws:s3:::trellis2-storage/*"
      ]
    }
  ]
}
EOF

# Create and attach policy
aws iam create-policy \
  --policy-name Trellis2S3Access \
  --policy-document file://trellis2-policy.json

aws iam attach-user-policy \
  --user-name trellis2-endpoint \
  --policy-arn arn:aws:iam::YOUR_ACCOUNT_ID:policy/Trellis2S3Access

# Create access keys
aws iam create-access-key --user-name trellis2-endpoint
```

**Save the output:**
```json
{
  "AccessKey": {
    "AccessKeyId": "AKIAIOSFODNN7EXAMPLE",
    "SecretAccessKey": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
  }
}
```

### 3. Set Lifecycle Policy

```bash
cat > lifecycle-policy.json << 'EOF'
{
  "Rules": [
    {
      "Id": "DeleteInputsAfter1Day",
      "Status": "Enabled",
      "Filter": {
        "Prefix": "inputs/"
      },
      "Expiration": {
        "Days": 1
      }
    },
    {
      "Id": "DeleteOutputsAfter30Days",
      "Status": "Enabled",
      "Filter": {
        "Prefix": "outputs/"
      },
      "Expiration": {
        "Days": 30
      }
    }
  ]
}
EOF

aws s3api put-bucket-lifecycle-configuration \
  --bucket trellis2-storage \
  --lifecycle-configuration file://lifecycle-policy.json
```

---

## Enhanced Handler with S3 Support

### Modified requirements.txt

Add to existing `requirements.txt`:
```txt
# S3 integration
boto3>=1.28.0
botocore>=1.31.0
```

### S3 Storage Class

```python
import boto3
from botocore.exceptions import ClientError
from urllib.parse import urlparse

class S3Storage:
    """S3 storage handler for inputs and outputs"""
    
    def __init__(self, bucket_name: str, aws_access_key_id: str, 
                 aws_secret_access_key: str, region: str = "us-east-1"):
        self.bucket_name = bucket_name
        self.s3_client = boto3.client(
            's3',
            aws_access_key_id=aws_access_key_id,
            aws_secret_access_key=aws_secret_access_key,
            region_name=region
        )
        logger.info(f"✅ S3 storage initialized: s3://{bucket_name}")
        
    def upload_file(self, local_path: str, s3_key: str) -> str:
        """
        Upload file to S3
        
        Args:
            local_path: Path to local file
            s3_key: S3 object key (e.g., "outputs/abc123/output.glb")
            
        Returns:
            S3 URL (s3://bucket/key format)
        """
        try:
            logger.info(f"📤 Uploading to S3: {s3_key}")
            
            # Determine content type
            content_type = "application/octet-stream"
            if s3_key.endswith(".glb"):
                content_type = "model/gltf-binary"
            elif s3_key.endswith(".ply"):
                content_type = "application/ply"
            elif s3_key.endswith(".obj"):
                content_type = "model/obj"
            elif s3_key.endswith(".vxz"):
                content_type = "application/octet-stream"
            elif s3_key.endswith(".png"):
                content_type = "image/png"
            elif s3_key.endswith(".jpg") or s3_key.endswith(".jpeg"):
                content_type = "image/jpeg"
            
            self.s3_client.upload_file(
                local_path,
                self.bucket_name,
                s3_key,
                ExtraArgs={'ContentType': content_type}
            )
            
            url = f"s3://{self.bucket_name}/{s3_key}"
            logger.info(f"✅ Uploaded: {url}")
            return url
            
        except ClientError as e:
            logger.error(f"❌ S3 upload failed: {e}")
            raise
            
    def download_file(self, s3_url: str, local_path: str) -> str:
        """
        Download file from S3
        
        Args:
            s3_url: S3 URL (s3://bucket/key or https://...)
            local_path: Where to save locally
            
        Returns:
            Local path
        """
        try:
            # Parse S3 URL
            if s3_url.startswith("s3://"):
                # s3://bucket/key format
                parts = s3_url[5:].split("/", 1)
                bucket = parts[0]
                key = parts[1] if len(parts) > 1 else ""
            elif s3_url.startswith("https://") and ".s3." in s3_url:
                # https://bucket.s3.region.amazonaws.com/key format
                parsed = urlparse(s3_url)
                bucket = parsed.netloc.split(".")[0]
                key = parsed.path.lstrip("/")
            else:
                raise ValueError(f"Invalid S3 URL: {s3_url}")
            
            logger.info(f"📥 Downloading from S3: {key}")
            
            os.makedirs(os.path.dirname(local_path), exist_ok=True)
            self.s3_client.download_file(bucket, key, local_path)
            
            logger.info(f"✅ Downloaded to: {local_path}")
            return local_path
            
        except ClientError as e:
            logger.error(f"❌ S3 download failed: {e}")
            raise
            
    def generate_presigned_url(self, s3_key: str, expiration: int = 86400) -> str:
        """
        Generate presigned URL for download
        
        Args:
            s3_key: S3 object key
            expiration: URL validity in seconds (default: 24 hours)
            
        Returns:
            Presigned HTTPS URL
        """
        try:
            url = self.s3_client.generate_presigned_url(
                'get_object',
                Params={'Bucket': self.bucket_name, 'Key': s3_key},
                ExpiresIn=expiration
            )
            return url
        except ClientError as e:
            logger.error(f"❌ Failed to generate presigned URL: {e}")
            raise
            
    def delete_file(self, s3_key: str):
        """Delete file from S3"""
        try:
            self.s3_client.delete_object(Bucket=self.bucket_name, Key=s3_key)
            logger.info(f"🗑️  Deleted: {s3_key}")
        except ClientError as e:
            logger.warning(f"⚠️  Delete failed: {e}")
```

### Updated EndpointHandler with S3

```python
class EndpointHandler:
    def __init__(self, path: str = ""):
        logger.info("="*60)
        logger.info("🚀 Initializing TRELLIS 2 Endpoint Handler V2.0")
        logger.info("="*60)
        
        # Initialize components
        self.preprocessor = ImagePreprocessor()
        self.model_cache = ModelCache()
        self.job_queue = JobQueue(self.model_cache, max_workers=1)
        
        # Initialize S3 storage (optional)
        self.s3_storage = None
        if all([
            os.environ.get("S3_BUCKET_NAME"),
            os.environ.get("AWS_ACCESS_KEY_ID"),
            os.environ.get("AWS_SECRET_ACCESS_KEY")
        ]):
            self.s3_storage = S3Storage(
                bucket_name=os.environ.get("S3_BUCKET_NAME"),
                aws_access_key_id=os.environ.get("AWS_ACCESS_KEY_ID"),
                aws_secret_access_key=os.environ.get("AWS_SECRET_ACCESS_KEY"),
                region=os.environ.get("AWS_REGION", "us-east-1")
            )
            logger.info("✅ S3 storage enabled")
        else:
            logger.info("ℹ️  S3 storage disabled (using local storage)")
        
        # Start workers
        self.job_queue.start_workers()
        
        # Pre-load model
        try:
            self.model_cache.load_model()
        except Exception as e:
            logger.warning(f"⚠️  Model pre-loading failed: {str(e)}")
            
        logger.info("="*60)
        logger.info("✅ Handler initialization complete")
        logger.info("="*60)
        
    def _download_input_from_url(self, url: str) -> str:
        """Download input file from URL (HTTP or S3)"""
        local_path = f"/tmp/inputs/{uuid.uuid4()}.png"
        os.makedirs(os.path.dirname(local_path), exist_ok=True)
        
        if url.startswith("s3://") or (".s3." in url and url.startswith("https://")):
            # S3 URL
            if not self.s3_storage:
                raise ValueError("S3 storage not configured but S3 URL provided")
            return self.s3_storage.download_file(url, local_path)
        else:
            # HTTP URL
            logger.info(f"📥 Downloading from HTTP: {url}")
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            with open(local_path, "wb") as f:
                f.write(response.content)
            logger.info(f"✅ Downloaded to: {local_path}")
            return local_path
            
    def _save_output_to_s3(self, local_path: str, job_id: str, 
                          filename: str) -> dict:
        """Save output to S3 and return URLs"""
        if not self.s3_storage:
            # S3 not configured, return local path
            return {
                "local_path": local_path,
                "download_url": None,
                "s3_url": None,
                "storage": "local"
            }
        
        # Upload to S3
        s3_key = f"outputs/{job_id}/{filename}"
        s3_url = self.s3_storage.upload_file(local_path, s3_key)
        
        # Generate presigned URL (valid for 24 hours)
        presigned_url = self.s3_storage.generate_presigned_url(s3_key, expiration=86400)
        
        # Clean up local file
        try:
            os.remove(local_path)
            logger.info(f"🧹 Cleaned up local file: {local_path}")
        except Exception as e:
            logger.warning(f"⚠️  Failed to clean up local file: {e}")
        
        return {
            "s3_url": s3_url,
            "download_url": presigned_url,
            "storage": "s3"
        }
```

---

## Configuration via Environment Variables

Add these to your HuggingFace Endpoint configuration:

```yaml
# In endpoint settings → Environment Variables
S3_BUCKET_NAME: trellis2-storage
AWS_ACCESS_KEY_ID: AKIAIOSFODNN7EXAMPLE
AWS_SECRET_ACCESS_KEY: wJalrXUtnFEMI/K7MDENG/bPxRfiCY
AWS_REGION: us-east-1
```

**Security Note:** These are stored encrypted by HuggingFace and only available to your endpoint.

---

## Updated API Usage with S3

### Mode 1: RGBA from S3

```json
{
  "operation": "sync",
  "inputs": {
    "image_url": "s3://my-bucket/inputs/rgba-image.png",
    "mode": "rgba"
  },
  "parameters": {
    "resolution": "1024"
  }
}
```

### Mode 2: RGB with Auto Removal from S3

```json
{
  "operation": "sync",
  "inputs": {
    "image_url": "s3://my-bucket/inputs/photo.jpg",
    "mode": "auto"
  },
  "parameters": {
    "resolution": "512"
  }
}
```

### Mode 3: RGB + Mask from S3

```json
{
  "operation": "sync",
  "inputs": {
    "image_url": "s3://my-bucket/inputs/rgb-image.jpg",
    "mask_url": "s3://my-bucket/inputs/mask.png",
    "mode": "rgb+mask"
  },
  "parameters": {
    "resolution": "1024"
  }
}
```

### Mixed Input Sources

```json
{
  "operation": "sync",
  "inputs": {
    "image_url": "https://example.com/photo.jpg",
    "mask_url": "s3://my-bucket/masks/segmentation.png",
    "mode": "rgb+mask"
  }
}
```

### Response with S3

```json
{
  "download_url": "https://trellis2-storage.s3.amazonaws.com/outputs/abc123/output.glb?X-Amz-...",
  "s3_url": "s3://trellis2-storage/outputs/abc123/output.glb",
  "filename": "output.glb",
  "mesh_vertices": 45678,
  "mesh_faces": 89234,
  "file_size_mb": 34.2,
  "inference_time": 17.3,
  "export_time": 7.2,
  "total_time": 24.5,
  "storage": "s3",
  "input_mode": "rgb+mask",
  "timestamp": "2025-12-28T22:31:15Z"
}
```

---

## Testing S3 Integration

### Test Script with All Three Modes

```python
#!/usr/bin/env python3
"""
Test TRELLIS 2 endpoint with S3 integration
All three input modes
"""

import boto3
import requests
import os
from PIL import Image, ImageDraw

# Configuration
ENDPOINT_URL = os.environ["ENDPOINT_URL"]
HF_TOKEN = os.environ["HF_TOKEN"]
S3_BUCKET = "trellis2-storage"
AWS_ACCESS_KEY_ID = os.environ["AWS_ACCESS_KEY_ID"]
AWS_SECRET_ACCESS_KEY = os.environ["AWS_SECRET_ACCESS_KEY"]

# Initialize S3 client
s3 = boto3.client(
    's3',
    aws_access_key_id=AWS_ACCESS_KEY_ID,
    aws_secret_access_key=AWS_SECRET_ACCESS_KEY
)

def upload_test_files():
    """Upload test files for all three modes"""
    
    # Mode 1: RGBA image
    rgba = Image.new('RGB', (512, 512), 'red')
    mask = Image.new('L', (512, 512), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse([100, 100, 412, 412], fill=255)
    r, g, b = rgba.split()
    rgba_img = Image.merge('RGBA', (r, g, b, mask))
    rgba_img.save("/tmp/rgba_test.png")
    
    s3.upload_file("/tmp/rgba_test.png", S3_BUCKET, "test/mode1_rgba.png")
    print("✅ Uploaded Mode 1 (RGBA)")
    
    # Mode 2: RGB for auto removal
    rgb = Image.new('RGB', (512, 512), 'blue')
    rgb.save("/tmp/rgb_test.jpg")
    s3.upload_file("/tmp/rgb_test.jpg", S3_BUCKET, "test/mode2_rgb.jpg")
    print("✅ Uploaded Mode 2 (RGB for auto)")
    
    # Mode 3: RGB + separate mask
    rgb3 = Image.new('RGB', (512, 512), 'green')
    rgb3.save("/tmp/rgb3_test.jpg")
    mask3 = Image.new('L', (512, 512), 0)
    draw3 = ImageDraw.Draw(mask3)
    draw3.rectangle([128, 128, 384, 384], fill=255)
    mask3.save("/tmp/mask3_test.png")
    
    s3.upload_file("/tmp/rgb3_test.jpg", S3_BUCKET, "test/mode3_rgb.jpg")
    s3.upload_file("/tmp/mask3_test.png", S3_BUCKET, "test/mode3_mask.png")
    print("✅ Uploaded Mode 3 (RGB + Mask)")

def test_mode1_rgba():
    """Test Mode 1: RGBA from S3"""
    print("\n" + "="*60)
    print("TEST MODE 1: RGBA from S3")
    print("="*60)
    
    response = requests.post(
        ENDPOINT_URL,
        headers={
            "Authorization": f"Bearer {HF_TOKEN}",
            "Content-Type": "application/json"
        },
        json={
            "operation": "sync",
            "inputs": {
                "image_url": f"s3://{S3_BUCKET}/test/mode1_rgba.png",
                "mode": "rgba"
            },
            "parameters": {
                "resolution": "512"
            }
        },
        timeout=300
    )
    
    assert response.status_code == 200
    result = response.json()
    
    print("✅ Mode 1 test passed!")
    print(f"   Download URL: {result['download_url'][:80]}...")
    print(f"   S3 URL: {result['s3_url']}")
    print(f"   Storage: {result['storage']}")

def test_mode2_auto():
    """Test Mode 2: Auto background removal from S3"""
    print("\n" + "="*60)
    print("TEST MODE 2: Auto Background Removal from S3")
    print("="*60)
    
    response = requests.post(
        ENDPOINT_URL,
        headers={
            "Authorization": f"Bearer {HF_TOKEN}",
            "Content-Type": "application/json"
        },
        json={
            "operation": "sync",
            "inputs": {
                "image_url": f"s3://{S3_BUCKET}/test/mode2_rgb.jpg",
                "mode": "auto"
            },
            "parameters": {
                "resolution": "512"
            }
        },
        timeout=300
    )
    
    assert response.status_code == 200
    result = response.json()
    
    print("✅ Mode 2 test passed!")
    print(f"   Download URL: {result['download_url'][:80]}...")

def test_mode3_rgb_mask():
    """Test Mode 3: RGB + Mask from S3"""
    print("\n" + "="*60)
    print("TEST MODE 3: RGB + Mask from S3")
    print("="*60)
    
    response = requests.post(
        ENDPOINT_URL,
        headers={
            "Authorization": f"Bearer {HF_TOKEN}",
            "Content-Type": "application/json"
        },
        json={
            "operation": "sync",
            "inputs": {
                "image_url": f"s3://{S3_BUCKET}/test/mode3_rgb.jpg",
                "mask_url": f"s3://{S3_BUCKET}/test/mode3_mask.png",
                "mode": "rgb+mask"
            },
            "parameters": {
                "resolution": "1024"
            }
        },
        timeout=300
    )
    
    assert response.status_code == 200
    result = response.json()
    
    print("✅ Mode 3 test passed!")
    print(f"   Download URL: {result['download_url'][:80]}...")
    print(f"   Input mode: {result['input_mode']}")
    
    # Download GLB from S3
    download_url = result['download_url']
    glb_response = requests.get(download_url)
    with open("test_mode3_output.glb", "wb") as f:
        f.write(glb_response.content)
    
    print("   GLB downloaded: test_mode3_output.glb")

if __name__ == "__main__":
    upload_test_files()
    test_mode1_rgba()
    test_mode2_auto()
    test_mode3_rgb_mask()
    print("\n✅ ALL S3 TESTS PASSED!")
```

---

## Cost Considerations

### S3 Storage Costs (us-east-1)

| Item | Cost | Example |
|------|------|---------|
| Storage (Standard) | $0.023 per GB/month | 100 GB = $2.30/month |
| PUT requests | $0.005 per 1,000 | 10,000 uploads = $0.05 |
| GET requests | $0.0004 per 1,000 | 100,000 downloads = $0.04 |
| Data transfer out | $0.09 per GB (first 10TB) | 50 GB = $4.50 |

### Example Monthly Costs

**Scenario: 1,000 inferences/month**
- Input storage: 1,000 × 2 MB = 2 GB × $0.023 = $0.05
- Output storage: 1,000 × 10 MB = 10 GB × $0.023 = $0.23
- PUT requests: 3,000 × $0.005/1000 = $0.015
- Data transfer: 10 GB × $0.09 = $0.90
- **Total: ~$1.20/month**

**With lifecycle policies:**
- Without: Storage persists forever
- With: Auto-deleted → minimal long-term cost

---

## Best Practices

### 1. Security

- ✅ **Use IAM roles** when possible (better than access keys)
- ✅ **Restrict bucket policy** to specific IAM user
- ✅ **Enable encryption** at rest (S3 SSE)
- ✅ **Use presigned URLs** with short expiration (1-24 hours)
- ✅ **Enable bucket versioning** for disaster recovery

### 2. Performance

- ✅ **Use same region** as HuggingFace endpoint (us-east-1)
- ✅ **Enable transfer acceleration** for global access
- ✅ **Use multipart upload** for files >5 MB
- ✅ **Implement retry logic** for transient failures

### 3. Cost Optimization

- ✅ **Set lifecycle policies** (inputs: 1 day, outputs: 30 days)
- ✅ **Use Intelligent-Tiering** for variable access patterns
- ✅ **Monitor with CloudWatch** to track costs
- ✅ **Clean up failed jobs** immediately

---

## Troubleshooting S3 Integration

### Issue 1: "Access Denied" Errors

**Symptoms:**
```
ClientError: An error occurred (AccessDenied) when calling the PutObject operation
```

**Solutions:**
1. Verify IAM policy allows `s3:PutObject`, `s3:GetObject`
2. Check bucket policy doesn't block the action
3. Verify AWS credentials are correct
4. Ensure bucket name matches configuration

---

### Issue 2: Invalid S3 URL Format

**Symptoms:**
```
ValueError: Invalid S3 URL: example.com/file.jpg
```

**Solution:**
Valid formats:
- `s3://bucket/key/file.jpg`
- `https://bucket.s3.region.amazonaws.com/key/file.jpg`

Not valid:
- `example.com/file.jpg` (use HTTP mode)

---

## Version 2.0 Changelog

### Added ✅
- S3 support for all three input modes (RGBA, auto, rgb+mask)
- Comprehensive S3 testing examples
- Mixed input source support (HTTP + S3)
- Enhanced error handling for S3 operations

### Fixed ❌
- Corrected S3 integration to work with v2.0 handler
- Fixed input mode handling in S3 workflows
- Updated documentation for current handler structure

### Changed 🔄
- Reorganized S3 class for better integration
- Enhanced documentation with mode-specific examples
- Improved testing scripts

---

**Document Version:** 2.0  
**Previous Version:** 1.0  
**Last Updated:** 2025-12-28  
**Status:** Production Ready - Corrected
