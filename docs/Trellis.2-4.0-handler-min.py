"""
TRELLIS 2 Minimalist Test Handler V4.0
For testing installation, model loading, and basic inference

Version: 4.0
Purpose: Verify environment setup before deploying full handler
Deploy this FIRST, then switch to full handler after tests pass

Test Operations:
- health: Check handler status
- test_model_load: Test model download and loading
- test_inference: Run test inference
- test_validation: Test parameter and input validation
- test_mode1: Test RGBA mode
- test_mode2: Test auto background removal
- test_mode3: Test RGB + mask mode
"""

from typing import Dict, Any
import torch
from PIL import Image, ImageDraw
import base64
from io import BytesIO
import logging
import os
import time
import traceback

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MinimalistTestHandler:
    """Minimal handler for testing V4.0 features"""
    
    def __init__(self, path: str = ""):
        logger.info("="*60)
        logger.info("🧪 Initializing TRELLIS 2 Test Handler V4.0")
        logger.info("="*60)
        
        self.model = None
        self.device = None
        self.is_loaded = False
        self.pbr_attr_layout = None
        
        # Test environment
        self._test_environment()
        
        # Pre-load model
        logger.info("📦 Pre-loading model...")
        try:
            self._load_model()
            logger.info("✅ Model pre-loaded successfully")
        except Exception as e:
            logger.error(f"❌ Model pre-loading failed: {e}")
            
        logger.info("="*60)
        logger.info("✅ Test handler ready")
        logger.info("="*60)
    
    def _test_environment(self):
        """Test environment and dependencies"""
        logger.info("🔍 Testing environment...")
        
        # Test PyTorch
        logger.info(f"   PyTorch version: {torch.__version__}")
        logger.info(f"   CUDA available: {torch.cuda.is_available()}")
        if torch.cuda.is_available():
            logger.info(f"   CUDA version: {torch.version.cuda}")
            logger.info(f"   GPU: {torch.cuda.get_device_name(0)}")
            logger.info(f"   GPU memory: {torch.cuda.get_device_properties(0).total_memory / 1e9:.2f} GB")
        
        # Test imports
        try:
            from trellis2.pipelines import Trellis2ImageTo3DPipeline
            logger.info("   ✅ TRELLIS 2 installed")
        except ImportError as e:
            logger.error(f"   ❌ TRELLIS 2 not found: {e}")
            
        try:
            import o_voxel
            logger.info("   ✅ O-Voxel installed")
        except ImportError as e:
            logger.error(f"   ❌ O-Voxel not found: {e}")
        
        logger.info("✅ Environment check complete")
    
    def _load_model(self):
        """Load TRELLIS 2 model"""
        if self.is_loaded:
            logger.info("✅ Using cached model")
            return self.model
            
        logger.info("🔄 Loading TRELLIS.2-4B model...")
        start_time = time.time()
        
        try:
            from trellis2.pipelines import Trellis2ImageTo3DPipeline
            
            os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
            os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
            
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
            
            self.model = Trellis2ImageTo3DPipeline.from_pretrained(
                "microsoft/TRELLIS.2-4B",
                torch_dtype=torch.float16 if self.device == "cuda" else torch.float32
            )
            
            self.pbr_attr_layout = self.model.pbr_attr_layout
            self.model.low_vram = False
            
            if self.device == "cuda":
                self.model.cuda()
                
                # Warm-start
                logger.info("🔥 Warm-starting...")
                dummy_rgba = Image.new('RGBA', (512, 512), (255, 255, 255, 255))
                _ = self.model.run(dummy_rgba, preprocess_image=False, pipeline_type="512")
                torch.cuda.empty_cache()
                logger.info("✅ Warm-start complete")
            
            self.is_loaded = True
            load_time = time.time() - start_time
            
            logger.info(f"✅ Model loaded in {load_time:.2f}s")
            
            return self.model
            
        except Exception as e:
            logger.error(f"❌ Model loading failed: {e}")
            logger.error(traceback.format_exc())
            raise
    
    def _create_test_rgba_image(self, size=(512, 512)):
        """Create synthetic RGBA test image"""
        image = Image.new('RGB', size, 'red')
        mask = Image.new('L', size, 0)
        draw = ImageDraw.Draw(mask)
        
        # Draw circle
        margin = size[0] // 4
        draw.ellipse([margin, margin, size[0] - margin, size[1] - margin], fill=255)
        
        # Combine to RGBA
        r, g, b = image.split()
        rgba = Image.merge('RGBA', (r, g, b, mask))
        
        return rgba
    
    def _run_inference(self, image: Image.Image, resolution: str = "512"):
        """Run inference and return results"""
        logger.info(f"🔄 Running inference at {resolution}³...")
        start_time = time.time()
        
        outputs, latents = self.model.run(
            image,
            seed=42,
            preprocess_image=False,
            sparse_structure_sampler_params={"steps": 12, "guidance_strength": 7.5},
            shape_slat_sampler_params={"steps": 12, "guidance_strength": 3.0},
            tex_slat_sampler_params={"steps": 12, "guidance_strength": 3.0},
            pipeline_type=resolution
        )
        
        inference_time = time.time() - start_time
        
        mesh = outputs[0]
        mesh.simplify(16777216)
        
        logger.info(f"✅ Inference complete in {inference_time:.2f}s")
        logger.info(f"   Mesh: {len(mesh.vertices):,} vertices, {len(mesh.faces):,} faces")
        
        return mesh, latents, inference_time
    
    def _export_glb(self, mesh, latents):
        """Export mesh to GLB"""
        logger.info("📦 Exporting to GLB...")
        start_time = time.time()
        
        import o_voxel
        
        glb = o_voxel.postprocess.to_glb(
            vertices=mesh.vertices,
            faces=mesh.faces,
            attr_volume=mesh.attrs,
            coords=mesh.coords,
            attr_layout=self.pbr_attr_layout,
            grid_size=latents[2],
            aabb=[[-0.5, -0.5, -0.5], [0.5, 0.5, 0.5]],
            decimation_target=100000,
            texture_size=1024,
            remesh=True
        )
        
        output_path = "/tmp/test_output.glb"
        glb.export(output_path, extension_webp=True)
        
        export_time = time.time() - start_time
        file_size = os.path.getsize(output_path) / 1e6
        
        logger.info(f"✅ Export complete in {export_time:.2f}s")
        logger.info(f"   File: {output_path} ({file_size:.2f} MB)")
        
        return output_path, file_size
    
    def _test_parameter_validation(self) -> dict:
        """Test parameter validation"""
        logger.info("🧪 Testing parameter validation...")
        
        tests = [
            {"resolution": "2048", "should_fail": True, "reason": "Invalid resolution"},
            {"resolution": "1024", "seed": -1, "should_fail": True, "reason": "Seed out of range"},
            {"resolution": "512", "decimation_target": 5000, "should_fail": True, "reason": "Decimation too low"},
            {"resolution": "1024", "texture_size": 3000, "should_fail": True, "reason": "Invalid texture size"},
            {"resolution": "512", "ss_steps": 100, "should_fail": True, "reason": "Steps out of range"},
            {"resolution": "1024", "seed": 42, "should_fail": False, "reason": "Valid parameters"},
        ]
        
        results = []
        for test in tests:
            params = {k: v for k, v in test.items() if k not in ["should_fail", "reason"]}
            error = self._validate_parameters(params)
            
            passed = (error is not None) == test["should_fail"]
            results.append({
                "params": params,
                "expected": "fail" if test["should_fail"] else "pass",
                "actual": "fail" if error else "pass",
                "passed": passed,
                "reason": test["reason"],
                "error": error
            })
            
            status = "✅" if passed else "❌"
            logger.info(f"   {status} {test['reason']}: {passed}")
        
        return {
            "total_tests": len(tests),
            "passed": sum(r["passed"] for r in results),
            "failed": sum(not r["passed"] for r in results),
            "details": results
        }
    
    def _validate_parameters(self, params: dict) -> Optional[str]:
        """Simple parameter validation"""
        valid_resolutions = ["512", "1024", "1536"]
        resolution = params.get("resolution", "1024")
        if resolution not in valid_resolutions:
            return f"Invalid resolution: {resolution}"
        
        seed = params.get("seed")
        if seed is not None and (seed < 0 or seed > 2147483647):
            return f"Invalid seed: {seed}"
        
        decimation = params.get("decimation_target")
        if decimation is not None and (decimation < 10000 or decimation > 10000000):
            return f"Invalid decimation_target: {decimation}"
        
        texture_size = params.get("texture_size")
        if texture_size is not None and texture_size not in [512, 1024, 2048, 4096]:
            return f"Invalid texture_size: {texture_size}"
        
        for step_param in ["ss_steps", "shape_steps", "tex_steps"]:
            steps = params.get(step_param)
            if steps is not None and (steps < 1 or steps > 50):
                return f"Invalid {step_param}: {steps}"
        
        return None
    
    def _test_input_validation(self) -> dict:
        """Test input validation"""
        logger.info("🧪 Testing input validation...")
        
        tests = [
            {"size": (5000, 5000), "should_fail": True, "reason": "Image too large"},
            {"size": (100, 100), "should_fail": True, "reason": "Image too small"},
            {"size": (512, 512), "should_fail": False, "reason": "Valid size"},
            {"size": (2048, 2048), "should_fail": False, "reason": "Max valid size"},
        ]
        
        results = []
        for test in tests:
            img = Image.new('RGB', test["size"], 'red')
            error = self._validate_image(img)
            
            passed = (error is not None) == test["should_fail"]
            results.append({
                "size": test["size"],
                "expected": "fail" if test["should_fail"] else "pass",
                "actual": "fail" if error else "pass",
                "passed": passed,
                "reason": test["reason"],
                "error": error
            })
            
            status = "✅" if passed else "❌"
            logger.info(f"   {status} {test['reason']}: {passed}")
        
        return {
            "total_tests": len(tests),
            "passed": sum(r["passed"] for r in results),
            "failed": sum(not r["passed"] for r in results),
            "details": results
        }
    
    def _validate_image(self, image: Image.Image) -> Optional[str]:
        """Simple image validation"""
        max_dim = int(os.environ.get("MAX_INPUT_DIMENSION", "4096"))
        min_dim = int(os.environ.get("MIN_INPUT_DIMENSION", "256"))
        
        w, h = image.size
        
        if w > max_dim or h > max_dim:
            return f"Image too large: {w}x{h}, max: {max_dim}x{max_dim}"
        
        if w < min_dim or h < min_dim:
            return f"Image too small: {w}x{h}, min: {min_dim}x{min_dim}"
        
        return None
    
    def __call__(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Main handler endpoint"""
        operation = data.get("operation", "health")
        
        logger.info(f"📨 Received: operation={operation}")
        
        try:
            if operation == "health":
                return self._handle_health()
            elif operation == "test_model_load":
                return self._handle_test_model_load()
            elif operation == "test_inference":
                return self._handle_test_inference(data.get("resolution", "512"))
            elif operation == "test_validation":
                return self._handle_test_validation()
            elif operation == "test_mode1":
                return self._handle_test_mode1()
            elif operation == "test_mode2":
                return self._handle_test_mode2()
            elif operation == "test_mode3":
                return self._handle_test_mode3()
            else:
                return {
                    "error": f"Unknown operation: {operation}",
                    "error_code": "INVALID_OPERATION",
                    "available_operations": [
                        "health",
                        "test_model_load",
                        "test_inference",
                        "test_validation",
                        "test_mode1",
                        "test_mode2",
                        "test_mode3"
                    ]
                }
                
        except Exception as e:
            logger.error(f"❌ Operation failed: {e}")
            logger.error(traceback.format_exc())
            return {
                "status": "error",
                "error": str(e),
                "error_code": "INTERNAL_ERROR",
                "traceback": traceback.format_exc()
            }
    
    def _handle_health(self) -> dict:
        """Health check"""
        return {
            "status": "healthy",
            "handler": "minimalist-test",
            "version": "4.0",
            "model_loaded": self.is_loaded,
            "device": self.device,
            "cuda_available": torch.cuda.is_available(),
            "features": {
                "parameter_validation": "enabled",
                "input_validation": "enabled",
                "error_codes": "enabled"
            },
            "test_operations": [
                "test_model_load",
                "test_inference",
                "test_validation",
                "test_mode1",
                "test_mode2",
                "test_mode3"
            ]
        }
    
    def _handle_test_model_load(self) -> dict:
        """Test model loading"""
        logger.info("="*60)
        logger.info("🧪 TEST: Model Loading")
        logger.info("="*60)
        
        start_time = time.time()
        
        try:
            self._load_model()
            load_time = time.time() - start_time
            
            return {
                "status": "success",
                "test": "model_load",
                "model_loaded": self.is_loaded,
                "device": self.device,
                "load_time": load_time,
                "message": "✅ Model loaded successfully",
                "version": "4.0"
            }
        except Exception as e:
            return {
                "status": "failed",
                "test": "model_load",
                "error": str(e),
                "error_code": "MODEL_LOAD_FAILED",
                "traceback": traceback.format_exc()
            }
    
    def _handle_test_inference(self, resolution: str = "512") -> dict:
        """Test basic inference"""
        logger.info("="*60)
        logger.info(f"🧪 TEST: Basic Inference ({resolution}³)")
        logger.info("="*60)
        
        try:
            # Validate resolution
            if resolution not in ["512", "1024", "1536"]:
                return {
                    "status": "failed",
                    "test": "inference",
                    "error": f"Invalid resolution: {resolution}",
                    "error_code": "INVALID_RESOLUTION",
                    "valid_values": ["512", "1024", "1536"]
                }
            
            # Create test image
            test_image = self._create_test_rgba_image(size=(512, 512))
            logger.info("✅ Created synthetic test image")
            
            # Run inference
            mesh, latents, inference_time = self._run_inference(test_image, resolution)
            
            # Export GLB
            glb_path, file_size = self._export_glb(mesh, latents)
            
            # Cleanup
            torch.cuda.empty_cache()
            
            return {
                "status": "success",
                "test": "inference",
                "resolution": resolution,
                "inference_time": inference_time,
                "mesh": {
                    "vertices": len(mesh.vertices),
                    "faces": len(mesh.faces)
                },
                "output": {
                    "path": glb_path,
                    "size_mb": file_size
                },
                "message": f"✅ Inference completed in {inference_time:.2f}s",
                "version": "4.0"
            }
            
        except Exception as e:
            torch.cuda.empty_cache()
            return {
                "status": "failed",
                "test": "inference",
                "error": str(e),
                "error_code": "INFERENCE_FAILED",
                "traceback": traceback.format_exc()
            }
    
    def _handle_test_validation(self) -> dict:
        """Test validation features"""
        logger.info("="*60)
        logger.info("🧪 TEST: Validation (Parameters + Input)")
        logger.info("="*60)
        
        try:
            param_results = self._test_parameter_validation()
            input_results = self._test_input_validation()
            
            all_passed = (param_results["failed"] == 0 and input_results["failed"] == 0)
            
            return {
                "status": "success" if all_passed else "partial_failure",
                "test": "validation",
                "parameter_validation": param_results,
                "input_validation": input_results,
                "message": "✅ Validation tests complete" if all_passed else "⚠️  Some validation tests failed",
                "version": "4.0"
            }
            
        except Exception as e:
            return {
                "status": "failed",
                "test": "validation",
                "error": str(e),
                "error_code": "VALIDATION_TEST_FAILED"
            }
    
    def _handle_test_mode1(self) -> dict:
        """Test Mode 1: RGBA input"""
        logger.info("="*60)
        logger.info("🧪 TEST: Mode 1 (RGBA single file)")
        logger.info("="*60)
        
        try:
            rgba_image = self._create_test_rgba_image()
            logger.info(f"✅ Created RGBA test image: {rgba_image.mode}, {rgba_image.size}")
            
            if rgba_image.mode != "RGBA":
                raise ValueError(f"Expected RGBA, got {rgba_image.mode}")
                
            alpha = rgba_image.getchannel('A')
            alpha_min, alpha_max = alpha.getextrema()
            logger.info(f"   Alpha range: [{alpha_min}, {alpha_max}]")
            
            mesh, latents, inference_time = self._run_inference(rgba_image, "512")
            
            torch.cuda.empty_cache()
            
            return {
                "status": "success",
                "test": "mode1_rgba",
                "input_mode": "RGBA",
                "image_size": rgba_image.size,
                "alpha_range": [alpha_min, alpha_max],
                "inference_time": inference_time,
                "mesh": {
                    "vertices": len(mesh.vertices),
                    "faces": len(mesh.faces)
                },
                "message": "✅ Mode 1 (RGBA) test passed",
                "version": "4.0"
            }
            
        except Exception as e:
            torch.cuda.empty_cache()
            return {
                "status": "failed",
                "test": "mode1_rgba",
                "error": str(e),
                "error_code": "MODE1_TEST_FAILED"
            }
    
    def _handle_test_mode2(self) -> dict:
        """Test Mode 2: RGB + auto background removal"""
        logger.info("="*60)
        logger.info("🧪 TEST: Mode 2 (RGB + auto removal)")
        logger.info("="*60)
        
        try:
            rgb_image = Image.new('RGB', (512, 512), 'blue')
            draw = ImageDraw.Draw(rgb_image)
            draw.ellipse([128, 128, 384, 384], fill='green')
            
            logger.info(f"✅ Created RGB test image: {rgb_image.mode}, {rgb_image.size}")
            
            logger.info("🔄 Running inference with auto background removal...")
            start_time = time.time()
            
            outputs, latents = self.model.run(
                rgb_image,
                seed=42,
                preprocess_image=True,
                pipeline_type="512"
            )
            
            inference_time = time.time() - start_time
            
            mesh = outputs[0]
            mesh.simplify(16777216)
            
            logger.info(f"✅ Inference complete in {inference_time:.2f}s")
            
            torch.cuda.empty_cache()
            
            return {
                "status": "success",
                "test": "mode2_auto",
                "input_mode": "RGB + auto removal",
                "image_size": rgb_image.size,
                "preprocess_image": True,
                "inference_time": inference_time,
                "mesh": {
                    "vertices": len(mesh.vertices),
                    "faces": len(mesh.faces)
                },
                "message": "✅ Mode 2 (auto removal) test passed",
                "version": "4.0"
            }
            
        except Exception as e:
            torch.cuda.empty_cache()
            return {
                "status": "failed",
                "test": "mode2_auto",
                "error": str(e),
                "error_code": "MODE2_TEST_FAILED"
            }
    
    def _handle_test_mode3(self) -> dict:
        """Test Mode 3: RGB + separate mask"""
        logger.info("="*60)
        logger.info("🧪 TEST: Mode 3 (RGB + separate mask)")
        logger.info("="*60)
        
        try:
            rgb_image = Image.new('RGB', (512, 512), 'yellow')
            
            mask = Image.new('L', (512, 512), 0)
            draw = ImageDraw.Draw(mask)
            draw.rectangle([128, 128, 384, 384], fill=255)
            
            logger.info(f"✅ Created RGB image: {rgb_image.mode}, {rgb_image.size}")
            logger.info(f"✅ Created mask: {mask.mode}, {mask.size}")
            
            r, g, b = rgb_image.split()
            rgba_image = Image.merge('RGBA', (r, g, b, mask))
            
            logger.info(f"✅ Combined to RGBA: {rgba_image.mode}, {rgba_image.size}")
            
            mesh, latents, inference_time = self._run_inference(rgba_image, "512")
            
            torch.cuda.empty_cache()
            
            return {
                "status": "success",
                "test": "mode3_rgb_mask",
                "input_mode": "RGB + separate mask",
                "image_size": rgb_image.size,
                "mask_size": mask.size,
                "combined_mode": rgba_image.mode,
                "inference_time": inference_time,
                "mesh": {
                    "vertices": len(mesh.vertices),
                    "faces": len(mesh.faces)
                },
                "message": "✅ Mode 3 (RGB + mask) test passed",
                "version": "4.0"
            }
            
        except Exception as e:
            torch.cuda.empty_cache()
            return {
                "status": "failed",
                "test": "mode3_rgb_mask",
                "error": str(e),
                "error_code": "MODE3_TEST_FAILED"
            }
