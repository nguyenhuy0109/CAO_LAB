#!/usr/bin/env python3
"""Compare original and Mod-patched ONNX on CPU; not a detection accuracy test."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from detection import preprocess, postprocess


def main():
    import cv2
    import onnx
    import onnxruntime as ort
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--original', required=True)
    p.add_argument('--patched', default='drone_modfix.onnx')
    p.add_argument('--report', default='validation_cpu.json')
    args = p.parse_args()
    a, b = onnx.load(args.original), onnx.load(args.patched)
    onnx.checker.check_model(a)
    onnx.checker.check_model(b)
    wa = {t.name: t.SerializeToString() for t in a.graph.initializer}
    wb = {t.name: t.SerializeToString() for t in b.graph.initializer}
    assert wa == wb, 'Learned weights changed'
    assert len(a.graph.node) == len(b.graph.node)
    changed = [(x.name, x.op_type, y.op_type) for x, y in zip(a.graph.node, b.graph.node)
               if x.SerializeToString() != y.SerializeToString()]
    assert changed == [('/model.29/Mod', 'Mod', 'Constant')], changed
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    opts.inter_op_num_threads = 1
    sa = ort.InferenceSession(args.original, sess_options=opts, providers=['CPUExecutionProvider'])
    sb = ort.InferenceSession(args.patched, sess_options=opts, providers=['CPUExecutionProvider'])
    # Deterministic smoke image: geometric pattern, not a real drone photograph.
    yy, xx = np.indices((360, 640))
    frame = np.stack(((xx * 255 // 639), (yy * 255 // 359), ((xx // 32 + yy // 32) % 2) * 180), axis=-1).astype(np.uint8)
    smoke_path = Path(args.report).parent / 'smoke_test.jpg'
    assert cv2.imwrite(str(smoke_path), frame)
    frame = cv2.imread(str(smoke_path))
    pattern, transform = preprocess(frame, 640, 640)
    inputs = [
        ('uniform_gray', np.full((1, 3, 640, 640), 114.0 / 255, dtype=np.float32)),
        ('random_seed_2026', np.random.RandomState(2026).rand(1, 3, 640, 640).astype(np.float32)),
        ('geometric_smoke_image', pattern)
    ]
    cases = []
    for name, x in inputs:
        ya = sa.run(None, {'images': x})[0]
        yb = sb.run(None, {'images': x})[0]
        assert ya.shape == yb.shape == (1, 300, 6)
        assert np.isfinite(ya).all() and np.isfinite(yb).all()
        np.testing.assert_array_equal(ya, yb)
        assert np.all(yb[:, :, 5] == 0)
        item = {'case': name, 'output_shape': list(yb.shape), 'all_finite': True,
                'exact_cpu_output_values': True,
                'max_abs_output_difference': float(np.max(np.abs(ya - yb))),
                'max_confidence': float(yb[:, :, 4].max())}
        if name == 'geometric_smoke_image':
            rows = postprocess(yb, 1, transform, frame.shape)
            item['detections_above_0_25_after_clipping'] = rows.tolist()
        cases.append(item)
        print(name, ': exact CPU output match', flush=True)
    result = {
        'backend': 'ONNX Runtime CPU x86_64; NOT Jetson TensorRT',
        'onnx': onnx.__version__, 'onnxruntime': ort.__version__,
        'original_sha256': hashlib.sha256(Path(args.original).read_bytes()).hexdigest(),
        'patched_sha256': hashlib.sha256(Path(args.patched).read_bytes()).hexdigest(),
        'onnx_checker': 'passed for both files',
        'all_291_weight_initializers_byte_identical': True,
        'changed_nodes': changed, 'cases': cases,
        'test_purpose': 'Numerical equivalence of the compatibility patch on synthetic inputs; no drone accuracy claim',
        'jetson_parser_build_fp16_camera_fps': 'not tested; pending on user hardware'
    }
    Path(args.report).write_text(json.dumps(result, indent=2), encoding='utf-8')
    print('Saved:', args.report)


if __name__ == '__main__':
    main()
