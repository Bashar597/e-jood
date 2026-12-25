"""Build a TensorRT engine from the FP16 ONNX model. Needs an NVIDIA GPU.

TensorRT merges layers and times several GPU kernels for each one, on this exact GPU,
then keeps the fastest. The engine therefore only suits the GPU type it was built on.

  python src/build_trt.py
"""
import argparse
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build_engine(onnx_path, engine_path, batches=(1, 8, 32)):
    import tensorrt as trt

    logger = trt.Logger(trt.Logger.WARNING)
    builder = trt.Builder(logger)
    network = builder.create_network()
    parser = trt.OnnxParser(network, logger)
    if not parser.parse(Path(onnx_path).read_bytes()):
        errors = "\n".join(str(parser.get_error(i)) for i in range(parser.num_errors))
        raise RuntimeError(f"TensorRT could not read {onnx_path}:\n{errors}")

    config = builder.create_builder_config()
    profile = builder.create_optimization_profile()
    smallest, usual, largest = [(n, 3, 224, 224) for n in batches]
    profile.set_shape("images", smallest, usual, largest)
    config.add_optimization_profile(profile)

    engine = builder.build_serialized_network(network, config)
    if engine is None:
        raise RuntimeError("TensorRT failed to build the engine. The messages above say why.")
    Path(engine_path).write_bytes(engine)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--onnx", type=Path, default=ROOT / "runs" / "export" / "classifier_fp16.onnx")
    parser.add_argument("--engine", type=Path, default=ROOT / "runs" / "export" / "classifier_fp16.engine")
    args = parser.parse_args()
    start = time.time()
    build_engine(args.onnx, args.engine)
    print(f"built {args.engine} in {time.time() - start:.0f} s, {args.engine.stat().st_size / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
