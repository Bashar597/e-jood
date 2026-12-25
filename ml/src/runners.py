"""One interface for every engine: a function from an image batch to logits.

Input and output are PyTorch tensors that stay on the GPU, so the benchmark times
the model and not the copying of images between CPU and GPU.
"""
import numpy as np
import torch

from models import load_checkpoint


def pytorch_runner(checkpoint, device, half=False):
    model, _ = load_checkpoint(checkpoint, device)
    if half:
        model.half()

    @torch.inference_mode()
    def run(images):
        return model(images.half() if half else images).float()

    return run


def onnx_runner(path, device, num_classes):
    import onnxruntime as ort

    kind = torch.device(device).type
    if kind == "cuda":
        ort.preload_dlls()
    wanted = "CUDAExecutionProvider" if kind == "cuda" else "CPUExecutionProvider"
    session = ort.InferenceSession(str(path), providers=[wanted])
    if wanted not in session.get_providers():
        # ONNX Runtime quietly falls back to the CPU, which would ruin the comparison.
        raise RuntimeError(f"ONNX Runtime could not start {wanted}")

    def run(images):
        images = images.contiguous()
        logits = torch.empty((len(images), num_classes), device=device)
        binding = session.io_binding()
        binding.bind_input("images", kind, 0, np.float32, tuple(images.shape), images.data_ptr())
        binding.bind_output("logits", kind, 0, np.float32, tuple(logits.shape), logits.data_ptr())
        session.run_with_iobinding(binding)
        return logits

    return run


def tensorrt_runner(path, num_classes):
    import tensorrt as trt

    runtime = trt.Runtime(trt.Logger(trt.Logger.WARNING))
    engine = runtime.deserialize_cuda_engine(open(path, "rb").read())
    context = engine.create_execution_context()
    stream = torch.cuda.current_stream().cuda_stream

    def run(images):
        images = images.contiguous()
        logits = torch.empty((len(images), num_classes), device="cuda")
        context.set_input_shape("images", tuple(images.shape))
        context.set_tensor_address("images", images.data_ptr())
        context.set_tensor_address("logits", logits.data_ptr())
        if not context.execute_async_v3(stream):
            raise RuntimeError("TensorRT inference failed")
        return logits

    return run
