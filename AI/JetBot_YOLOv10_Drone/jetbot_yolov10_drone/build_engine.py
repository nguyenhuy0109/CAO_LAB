#!/usr/bin/env python3
"""Build the supplied YOLOv10 drone TensorRT 8.2 engine on Nano; no PyCUDA needed."""
import argparse
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--onnx", required=True)
    p.add_argument("--engine")
    p.add_argument("--parse-only", action="store_true", help="Check the ONNX parser without building an engine")
    p.add_argument("--workspace-mb", type=int, default=512)
    p.add_argument("--fp16", action="store_true")
    args = p.parse_args()
    src = Path(args.onnx)
    if not args.parse_only and not args.engine:
        p.error("Use --engine, or --parse-only for the parser check")
    dst = Path(args.engine) if args.engine else None
    if not src.is_file():
        p.error("ONNX does not exist: {}".format(src))
    if not args.parse_only and dst.exists():
        p.error("Engine already exists. Choose a new --engine filename.")
    if args.workspace_mb < 16:
        p.error("workspace-mb must be >=16")
    import tensorrt as trt
    if not trt.__version__.startswith("8."):
        raise RuntimeError("This builder targets TensorRT 8.x, found " + trt.__version__)
    logger = trt.Logger(trt.Logger.INFO)
    trt.init_libnvinfer_plugins(logger, "")
    builder = trt.Builder(logger)
    network = builder.create_network(1 << int(trt.NetworkDefinitionCreationFlag.EXPLICIT_BATCH))
    onnx_parser = trt.OnnxParser(network, logger)
    if not onnx_parser.parse(src.read_bytes()):
        for i in range(onnx_parser.num_errors):
            print(onnx_parser.get_error(i))
        raise RuntimeError("ONNX parse failed. Keep this log; do not upgrade TensorRT with pip.")
    if network.num_inputs != 1 or network.num_outputs != 1:
        raise RuntimeError("Expected one image input and one YOLOv10 end-to-end output")
    shape = tuple(network.get_input(0).shape)
    if shape != (1, 3, 640, 640):
        raise RuntimeError("Expected fixed [1,3,640,640] input; got {}".format(shape))
    output_shape = tuple(network.get_output(0).shape)
    if output_shape != (1, 300, 6):
        raise RuntimeError("Expected [1,300,6] output; got {}".format(output_shape))
    print("ONNX parser: OK. Input:", shape, "Output:", output_shape, flush=True)
    if args.parse_only:
        print("Parse-only check passed. Engine build and inference still need testing.", flush=True)
        return
    config = builder.create_builder_config()
    config.max_workspace_size = args.workspace_mb * 1024 * 1024
    if args.fp16:
        if not builder.platform_has_fast_fp16:
            raise RuntimeError("This device does not report fast FP16 support")
        config.set_flag(trt.BuilderFlag.FP16)
    print("Input:", shape, "workspace limit (MiB):", args.workspace_mb, flush=True)
    print("Building on this GPU. This can take several minutes.", flush=True)
    # The workspace limit is NOT the total RAM limit of the build process.
    serialized = builder.build_serialized_network(network, config)
    if serialized is None:
        raise RuntimeError("TensorRT build failed; inspect the preceding log")
    runtime = trt.Runtime(logger)
    engine = runtime.deserialize_cuda_engine(serialized)
    if engine is None:
        raise RuntimeError("Could not reload newly built engine")
    for i in range(engine.num_bindings):
        print("Binding:", engine.get_binding_name(i), tuple(engine.get_binding_shape(i)),
              engine.get_binding_dtype(i), "input=" + str(engine.binding_is_input(i)))
    dst.parent.mkdir(parents=True, exist_ok=True)
    with dst.open("xb") as f:
        f.write(bytes(serialized))
    print("Saved:", dst.resolve())


if __name__ == "__main__":
    main()
