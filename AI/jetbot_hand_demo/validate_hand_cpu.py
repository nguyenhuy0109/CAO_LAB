#!/usr/bin/env python3
"""Optional PC validation, not a dependency of the Jetson runner."""
import argparse
import hashlib
import json
from pathlib import Path


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--weights', default='hand_yolov8n.pt')
    p.add_argument('--onnx', default='hand_yolov8n_320.onnx')
    p.add_argument('--image', default='sample_hands.jpg')
    p.add_argument('--out-dir', default='.')
    args = p.parse_args()
    import cv2
    import numpy as np
    import onnx
    import onnxruntime as ort
    import torch
    import ultralytics
    from ultralytics import YOLO
    from ultralytics.data.augment import LetterBox
    from ultralytics.utils import ops
    from detection import preprocess, postprocess
    from run_jetbot import annotate
    torch.set_num_threads(2)
    onnx.checker.check_model(onnx.load(args.onnx))
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    session = ort.InferenceSession(args.onnx, sess_options=options, providers=['CPUExecutionProvider'])
    frame = cv2.imread(args.image)
    if frame is None:
        raise ValueError('Cannot read image')
    shape = session.get_inputs()[0].shape
    data, transform = preprocess(frame, shape[2], shape[3])
    reference_image = LetterBox(new_shape=(shape[2], shape[3]), auto=False)(image=frame)
    reference_input = np.ascontiguousarray(reference_image[:, :, ::-1].transpose(2, 0, 1)[None], dtype=np.float32) / 255.0
    np.testing.assert_allclose(data, reference_input, atol=1e-7, rtol=1e-6)
    raw_onnx = session.run(None, {session.get_inputs()[0].name: data})[0]
    model = YOLO(args.weights)
    names = [model.names[i] for i in range(len(model.names))]
    model.model.float().eval().fuse()
    with torch.inference_mode():
        raw_torch = model.model(torch.from_numpy(data))
        if isinstance(raw_torch, (tuple, list)):
            raw_torch = raw_torch[0]
        raw_torch = raw_torch.cpu().numpy()
    assert np.isfinite(raw_onnx).all()
    np.testing.assert_allclose(raw_onnx, raw_torch, rtol=1e-4, atol=1e-3)
    detections = postprocess(raw_onnx, len(names), transform, frame.shape, conf=0.25, iou=0.45)
    # Compare identical square input. Older Ultralytics predictors can use a
    # rectangular input for .pt even when the exported ONNX shape is square.
    reference = ops.non_max_suppression(torch.from_numpy(raw_torch.copy()),
                                       conf_thres=0.25, iou_thres=0.45, max_det=100)[0]
    reference[:, :4] = ops.scale_boxes((shape[2], shape[3]), reference[:, :4], frame.shape)
    reference_boxes = reference.cpu().numpy()
    assert len(detections) == len(reference_boxes)
    np.testing.assert_allclose(detections[:, :4], reference_boxes[:, :4], atol=0.1, rtol=1e-4)
    np.testing.assert_allclose(detections[:, 4:], reference_boxes[:, 4:], atol=1e-4, rtol=1e-4)
    output = Path(args.out_dir)
    output.mkdir(parents=True, exist_ok=True)
    result = annotate(frame, detections, names)
    if not cv2.imwrite(str(output/'sample_result_cpu.jpg'), result):
        raise RuntimeError('Cannot save preview')
    graph = onnx.load(args.onnx)
    report = {
        'backend': 'ONNX Runtime CPU on x86_64; NOT Jetson TensorRT',
        'ultralytics': ultralytics.__version__, 'torch': torch.__version__,
        'onnx': onnx.__version__, 'onnxruntime': ort.__version__,
        'input_shape': shape, 'output_shape': list(raw_onnx.shape),
        'onnx_opset': [(x.domain, x.version) for x in graph.opset_import],
        'labels': names, 'image_shape_hwc': list(frame.shape),
        'weights_sha256': sha256(args.weights), 'onnx_sha256': sha256(args.onnx),
        'sample_sha256': sha256(args.image),
        'raw_max_abs_error_vs_pytorch': float(np.max(np.abs(raw_onnx-raw_torch))),
        'detections_match_ultralytics': True,
        'comparison': 'Identical square input, Ultralytics LetterBox(auto=False), NMS and scale_boxes',
        'confidence_threshold': 0.25, 'iou_threshold': 0.45,
        'detections': [{'label': names[int(d[5])], 'class_id': int(d[5]),
                        'confidence': float(d[4]), 'xyxy': [float(v) for v in d[:4]]}
                       for d in detections],
        'jetson_build_and_camera_test': 'pending on user hardware',
    }
    (output/'validation_cpu.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
