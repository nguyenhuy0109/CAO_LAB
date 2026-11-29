#!/usr/bin/env python3
"""CSI + YOLOv8 detection via TensorRT 8.x and a localhost MJPEG preview."""
import argparse
import json
import time
from pathlib import Path
import numpy as np
from detection import preprocess, postprocess
from preview import FrameHub, start_server


class Detector:
    def __init__(self, engine_path, labels_path):
        import torch
        import tensorrt as trt
        if not torch.cuda.is_available():
            raise RuntimeError("PyTorch cannot access CUDA. Use /usr/bin/python3 outside Conda.")
        if not trt.__version__.startswith("8."):
            raise RuntimeError("This runner targets TensorRT 8.x")
        self.torch = torch
        torch.set_num_threads(1)
        torch.cuda.set_device(0)
        self.labels = json.loads(Path(labels_path).read_text(encoding="utf-8"))
        if not isinstance(self.labels, list) or not self.labels or not all(isinstance(x, str) for x in self.labels):
            raise ValueError("Labels JSON must be a non-empty list of class names")
        self.logger = trt.Logger(trt.Logger.WARNING)
        trt.init_libnvinfer_plugins(self.logger, "")
        self.runtime = trt.Runtime(self.logger)
        self.engine = self.runtime.deserialize_cuda_engine(Path(engine_path).read_bytes())
        if self.engine is None:
            raise RuntimeError("Cannot load engine. Build it on this Jetson with build_engine.py.")
        self.context = self.engine.create_execution_context()
        if self.context is None:
            raise RuntimeError("Cannot create TensorRT execution context")
        self.inputs, self.outputs, self.buffers = [], [], []
        dtypes = {trt.float32: torch.float32, trt.float16: torch.float16}
        for i in range(self.engine.num_bindings):
            shape = tuple(self.engine.get_binding_shape(i))
            dtype = self.engine.get_binding_dtype(i)
            if not shape or min(shape) <= 0 or dtype not in dtypes:
                raise ValueError("Expected static float bindings; found {} {}".format(shape, dtype))
            if self.engine.get_location(i) != trt.TensorLocation.DEVICE:
                raise ValueError("Only device bindings are supported")
            if self.engine.get_binding_format(i) != trt.TensorFormat.LINEAR:
                raise ValueError("Expected LINEAR tensor layout")
            self.buffers.append(torch.empty(shape, dtype=dtypes[dtype], device="cuda:0"))
            (self.inputs if self.engine.binding_is_input(i) else self.outputs).append(i)
        if len(self.inputs) != 1 or len(self.outputs) != 1:
            raise ValueError("Expected one input and one output")
        self.input = self.buffers[self.inputs[0]]
        self.output = self.buffers[self.outputs[0]]
        if len(self.input.shape) != 4 or tuple(self.input.shape[:2]) != (1, 3):
            raise ValueError("Expected fixed NCHW [1,3,H,W] input")
        if len(self.output.shape) != 3 or self.output.shape[0] != 1 or self.output.shape[1] != 4 + len(self.labels):
            raise ValueError("Output/labels mismatch. Use raw YOLOv8 detect export, nms=False.")
        self.height, self.width = int(self.input.shape[2]), int(self.input.shape[3])
        # PyTorch owns GPU allocations. Keep the tensors alive for the lifetime of inference.
        self.bindings = [tensor.data_ptr() for tensor in self.buffers]
        self.stream = torch.cuda.current_stream()
        print("GPU:", torch.cuda.get_device_name(0), "TensorRT:", trt.__version__)
        print("Input:", tuple(self.input.shape), "Output:", tuple(self.output.shape), flush=True)
        self.input.zero_()
        for _ in range(3):
            self._execute()
        self.stream.synchronize()

    def _execute(self):
        ok = self.context.execute_async_v2(bindings=self.bindings, stream_handle=self.stream.cuda_stream)
        if not ok:
            raise RuntimeError("TensorRT execution failed")

    def infer(self, frame, conf, iou):
        started = time.perf_counter()
        data, transform = preprocess(frame, self.height, self.width)
        with self.torch.cuda.stream(self.stream):
            self.input.copy_(self.torch.from_numpy(data), non_blocking=False)
            self._execute()
            raw = self.output.cpu().numpy()
        # Complete CUDA operations before reading the CPU result.
        self.stream.synchronize()
        detections = postprocess(raw, len(self.labels), transform, frame.shape, conf, iou)
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        return detections, elapsed_ms


def annotate(frame, detections, labels):
    import cv2
    import unicodedata
    result = frame.copy()
    for x1, y1, x2, y2, score, class_id in detections:
        class_id = int(class_id)
        color = ((37 * class_id + 60) % 256, (97 * class_id + 160) % 256, (17 * class_id + 100) % 256)
        a, b = (int(round(x1)), int(round(y1))), (int(round(x2)), int(round(y2)))
        cv2.rectangle(result, a, b, color, 2)
        # OpenCV's built-in font lacks Vietnamese glyphs; JSON keeps the full Unicode label.
        label = unicodedata.normalize("NFKD", labels[class_id].replace("đ", "d").replace("Đ", "D"))
        label = label.encode("ascii", "ignore").decode("ascii") or "class_{}".format(class_id)
        cv2.putText(result, "{} {:.2f}".format(label, score), (a[0], max(16, a[1] - 5)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1, cv2.LINE_AA)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", default="csi", help="csi, test (moving test pattern), or an image filename")
    p.add_argument("--camera-only", action="store_true")
    p.add_argument("--engine")
    p.add_argument("--labels")
    p.add_argument("--sensor-id", type=int, default=0)
    p.add_argument("--capture-width", type=int, default=1280)
    p.add_argument("--capture-height", type=int, default=720)
    p.add_argument("--width", type=int, default=640, help="Frame width after camera conversion")
    p.add_argument("--height", type=int, default=360)
    p.add_argument("--fps", type=int, default=30, help="Requested camera frame rate, not inference FPS")
    p.add_argument("--flip", type=int, choices=range(8), default=0)
    p.add_argument("--conf", type=float, default=0.25)
    p.add_argument("--iou", type=float, default=0.45)
    p.add_argument("--port", type=int, default=8080)
    p.add_argument("--no-web", action="store_true")
    p.add_argument("--frames", type=int, default=0, help="Stop after N frames; 0 means unlimited")
    p.add_argument("--save", help="Save the last annotated frame when stopping (JPEG/PNG)")
    args = p.parse_args()
    if not args.camera_only and (not args.engine or not args.labels):
        p.error("Use --engine and --labels, or --camera-only")
    if not 0 <= args.conf <= 1 or not 0 <= args.iou <= 1:
        p.error("conf and iou must be between 0 and 1")
    if min(args.capture_width, args.capture_height, args.width, args.height, args.fps) <= 0:
        p.error("Frame dimensions and FPS must be positive")
    if args.frames < 0 or not 1 <= args.port <= 65535:
        p.error("Invalid frames or port")
    import cv2
    camera, server, last_frame = None, None, None
    hub = FrameHub()
    try:
        detector = None if args.camera_only else Detector(args.engine, args.labels)
        is_image = args.source not in ("csi", "test")
        if is_image:
            frame = cv2.imread(args.source)
            if frame is None:
                raise RuntimeError("Cannot read image: " + args.source)
        else:
            from camera_gst import Camera
            camera = Camera(args.sensor_id, args.capture_width, args.capture_height,
                            args.width, args.height, args.fps, args.flip, args.source == "test")
        if not args.no_web:
            server = start_server(hub, args.port)
            print("Preview listens on 127.0.0.1:{} on Jetson. Use the SSH tunnel in README.".format(args.port), flush=True)
        count, last_log, smooth_fps = 0, 0.0, None
        while True:
            started = time.perf_counter()
            if camera is not None:
                frame = camera.read()
            if detector is None:
                dets = np.empty((0, 6), dtype=np.float32)
                inference_ms = 0.0
                view = frame.copy()
            else:
                dets, inference_ms = detector.infer(frame, args.conf, args.iou)
                view = annotate(frame, dets, detector.labels)
            message = "Camera preview" if detector is None else "Inference pipeline: {:.1f} ms".format(inference_ms)
            cv2.putText(view, message, (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                        (0, 255, 255), 1, cv2.LINE_AA)
            ok, jpeg = cv2.imencode(".jpg", view, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
            if not ok:
                raise RuntimeError("JPEG encoding failed")
            period = max(time.perf_counter() - started, 1e-9)
            smooth_fps = 1.0 / period if smooth_fps is None else 0.9 * smooth_fps + 0.1 / period
            count += 1
            details = {"frame": count, "timestamp_unix": time.time(),
                       "processed_fps": None if is_image else round(smooth_fps, 2),
                       "inference_pipeline_ms": round(inference_ms, 2),
                       "detections": []}
            if detector:
                for x1, y1, x2, y2, score, cls in dets:
                    details["detections"].append({"class_id": int(cls), "label": detector.labels[int(cls)],
                        "confidence": float(score), "xyxy": [float(x1), float(y1), float(x2), float(y2)]})
            hub.update(jpeg.tobytes(), details)
            last_frame = view
            if time.monotonic() - last_log >= 1:
                print(json.dumps(details, ensure_ascii=False), flush=True)
                last_log = time.monotonic()
            if args.frames and count >= args.frames:
                break
            if is_image:
                if args.no_web:
                    break
                print("Image ready. Press Ctrl+C to stop.", flush=True)
                while True:
                    time.sleep(0.2)
    except KeyboardInterrupt:
        print("Stopping...", flush=True)
    finally:
        if camera is not None:
            camera.close()
        hub.close()
        if server is not None:
            server.shutdown()
            server.server_close()
        if args.save and last_frame is not None:
            destination = Path(args.save)
            destination.parent.mkdir(parents=True, exist_ok=True)
            if not cv2.imwrite(str(destination), last_frame):
                raise RuntimeError("Could not save " + str(destination))
            print("Saved:", destination.resolve())


if __name__ == "__main__":
    main()
