"""Preprocessing and NMS-free YOLOv10 end-to-end output, NumPy 1.13 compatible."""
import numpy as np


def preprocess(frame, height, width):
    import cv2
    old_h, old_w = frame.shape[:2]
    ratio = min(float(width) / old_w, float(height) / old_h)
    new_w, new_h = int(round(old_w * ratio)), int(round(old_h * ratio))
    dw, dh = (width - new_w) / 2.0, (height - new_h) / 2.0
    left, right = int(round(dw - 0.1)), int(round(dw + 0.1))
    top, bottom = int(round(dh - 0.1)), int(round(dh + 0.1))
    resized = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
    padded = cv2.copyMakeBorder(resized, top, bottom, left, right,
                               cv2.BORDER_CONSTANT, value=(114, 114, 114))
    tensor = np.ascontiguousarray(padded[:, :, ::-1].transpose(2, 0, 1)[None], dtype=np.float32)
    tensor *= np.float32(1.0 / 255.0)
    return tensor, (ratio, left, top)


def postprocess(raw, nc, transform, image_shape, conf=0.25, max_det=300):
    """Decode [1,N,6] rows: x1,y1,x2,y2,score,class_id in input-image pixels.

    The graph already selects top detections from the one-to-one branch.
    Do not interpret xyxy as xywh and do not apply YOLOv8 NMS.
    """
    a = np.asarray(raw)
    if a.ndim != 3 or a.shape[0] != 1 or a.shape[2] != 6:
        raise ValueError('Expected [1,N,6] YOLOv10 end-to-end output; got {}'.format(a.shape))
    if nc < 1 or not 0 <= conf <= 1 or max_det < 1:
        raise ValueError('Invalid class count, confidence threshold or max_det')
    rows = a[0].astype(np.float32, copy=True)
    if not np.isfinite(rows).all():
        raise ValueError('Non-finite model output. Compare a new FP32 engine before using FP16.')
    if np.any((rows[:, 4] < 0) | (rows[:, 4] > 1)):
        raise ValueError('Scores outside [0,1]; wrong model/output contract')
    cls = rows[:, 5]
    if np.any((cls < 0) | (cls >= nc) | (np.abs(cls - np.rint(cls)) > 1e-4)):
        raise ValueError('Invalid class IDs; check labels and model/output contract')
    selected = ((rows[:, 4] >= conf) & (rows[:, 2] > rows[:, 0]) &
                (rows[:, 3] > rows[:, 1]))
    rows = rows[selected]
    if not len(rows):
        return np.empty((0, 6), dtype=np.float32)
    ratio, left, top = transform
    rows[:, [0, 2]] = (rows[:, [0, 2]] - left) / ratio
    rows[:, [1, 3]] = (rows[:, [1, 3]] - top) / ratio
    h, w = image_shape[:2]
    rows[:, [0, 2]] = np.clip(rows[:, [0, 2]], 0, w)
    rows[:, [1, 3]] = np.clip(rows[:, [1, 3]], 0, h)
    good = (rows[:, 2] > rows[:, 0]) & (rows[:, 3] > rows[:, 1])
    rows = rows[good]
    order = np.argsort(-rows[:, 4], kind='mergesort')[:max_det]
    return rows[order]
