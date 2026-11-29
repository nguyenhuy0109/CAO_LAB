#!/usr/bin/env python3
"""Run on the PC that can load your trained YOLOv8 .pt checkpoint."""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights", required=True)
    parser.add_argument("--imgsz", type=int, default=640)
    args = parser.parse_args()
    weights = Path(args.weights).expanduser().resolve()
    if not weights.is_file():
        parser.error("Weights file does not exist: {}".format(weights))
    if args.imgsz < 32 or args.imgsz % 32:
        parser.error("imgsz must be a positive multiple of 32")
    from ultralytics import YOLO
    import ultralytics
    model = YOLO(str(weights))
    if model.task != "detect":
        raise RuntimeError("This package supports YOLOv8 detection only; task={}".format(model.task))
    # Keep batch and input dimensions fixed for the legacy TensorRT 8.2 parser.
    # FP16 is enabled later, while building the engine on the Jetson.
    exported = model.export(format="onnx", imgsz=args.imgsz, batch=1,
                            opset=12, dynamic=False, simplify=False,
                            half=False, nms=False, device="cpu")
    onnx_path = Path(exported).resolve()
    import onnx
    graph = onnx.load(str(onnx_path))
    onnx.checker.check_model(graph)
    if len(graph.graph.input) != 1 or len(graph.graph.output) != 1:
        raise RuntimeError("Expected one input and one raw detection output")
    names = model.names
    if isinstance(names, dict):
        names = [str(names[i]) for i in range(len(names))]
    else:
        names = [str(n) for n in names]
    input_shape = [d.dim_value for d in graph.graph.input[0].type.tensor_type.shape.dim]
    output_shape = [d.dim_value for d in graph.graph.output[0].type.tensor_type.shape.dim]
    if input_shape != [1, 3, args.imgsz, args.imgsz]:
        raise RuntimeError("Unexpected input shape: {}".format(input_shape))
    expected_anchors = sum((args.imgsz // stride) ** 2 for stride in (8, 16, 32))
    if output_shape != [1, 4 + len(names), expected_anchors]:
        raise RuntimeError("Expected standard YOLOv8 raw output [1,4+nc,N], got {}".format(output_shape))
    labels_path = onnx_path.with_suffix(".labels.json")
    labels_path.write_text(json.dumps(names, ensure_ascii=False, indent=2), encoding="utf-8")
    metadata = {"weights": weights.name, "task": model.task,
                "ultralytics_version": ultralytics.__version__,
                "input_shape": input_shape, "output_shape": output_shape,
                "opset": [(o.domain, o.version) for o in graph.opset_import],
                "labels_file": labels_path.name}
    onnx_path.with_suffix(".export.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    print("ONNX:", onnx_path)
    print("Labels:", labels_path)
    print("Input/output:", input_shape, output_shape)
    print("Copy ONNX and labels to Jetson. Build the engine ON THE JETSON.")


if __name__ == "__main__":
    main()
