"""Install the GPU packages that fit the CUDA version of the installed PyTorch.

  python src/gpu_deps.py
"""
import subprocess
import sys

import torch


def packages(cuda_version):
    # ONNX Runtime's default GPU package moved from CUDA 12 to CUDA 13 in version 1.27.
    cuda12 = cuda_version.startswith("12")
    runtime = "onnxruntime-gpu==1.26.*" if cuda12 else "onnxruntime-gpu>=1.27"
    # The CUDA 12 build of TensorRT carries what it needs and also runs on newer drivers.
    return [runtime, "tensorrt-cu12==11.5.0.63"]


def main():
    if not torch.cuda.is_available():
        raise SystemExit("No NVIDIA GPU here. In Colab: Runtime > Change runtime type > T4 GPU.")
    pip = [sys.executable, "-m", "pip"]
    # The CPU and GPU builds of ONNX Runtime share files, so removing one breaks the other.
    # Remove both, then install only the GPU build.
    subprocess.run([*pip, "uninstall", "-qy", "onnxruntime", "onnxruntime-gpu"], check=True)
    subprocess.run([*pip, "install", "-q", *packages(torch.version.cuda)], check=True)


if __name__ == "__main__":
    main()
