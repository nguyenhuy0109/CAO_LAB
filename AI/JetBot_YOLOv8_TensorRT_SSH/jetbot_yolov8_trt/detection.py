"""YOLOv8 detection preprocessing/postprocessing; NumPy 1.13 compatible."""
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
    # BGR -> RGB; HWC -> NCHW; uint8 -> float32 [0,1].
    tensor = np.ascontiguousarray(padded[:, :, ::-1].transpose(2, 0, 1)[None], dtype=np.float32)
    tensor *= np.float32(1.0 / 255.0)
    return tensor, (ratio, left, top)


def nms(boxes, scores, classes, iou_threshold=0.45, max_det=100):
    """Greedy class-aware NMS for continuous xyxy coordinates (no +1 pixel)."""
    if not len(boxes):
        return np.empty(0, dtype=np.int64)
    areas = np.maximum(boxes[:, 2] - boxes[:, 0], 0) * np.maximum(boxes[:, 3] - boxes[:, 1], 0)
    order = np.argsort(-scores, kind="mergesort")
    keep = []
    while order.size and len(keep) < max_det:
        i = int(order[0])
        keep.append(i)
        rest = order[1:]
        if not rest.size:
            break
        top_left = np.maximum(boxes[i, :2], boxes[rest, :2])
        bottom_right = np.minimum(boxes[i, 2:], boxes[rest, 2:])
        wh = np.maximum(bottom_right - top_left, 0)
        inter = wh[:, 0] * wh[:, 1]
        overlap = inter / np.maximum(areas[i] + areas[rest] - inter, 1e-9)
        suppress = (classes[rest] == classes[i]) & (overlap > iou_threshold)
        order = rest[~suppress]
    return np.asarray(keep, dtype=np.int64)


def postprocess(raw, nc, transform, image_shape, conf=0.25, iou=0.45, max_det=100):
    """Return [x1,y1,x2,y2,score,class_id] rows for standard raw YOLOv8 output."""
    a = np.asarray(raw)
    if a.ndim != 3 or a.shape[0] != 1 or a.shape[1] != 4 + nc:
        raise ValueError("Expected [1,4+nc,N] raw YOLOv8 output, got {}".format(a.shape))
    a = a[0].T.astype(np.float32)
    valid = np.isfinite(a).all(axis=1) & (a[:, 2] > 0) & (a[:, 3] > 0)
    a = a[valid]
    if not len(a):
        return np.empty((0, 6), dtype=np.float32)
    classes = a[:, 4:].argmax(axis=1)
    scores = a[np.arange(len(a)), 4 + classes]
    selected = scores >= conf
    a, scores, classes = a[selected], scores[selected], classes[selected]
    if not len(a):
        return np.empty((0, 6), dtype=np.float32)
    # Cap pathological candidate counts, preserving the most confident entries.
    if len(scores) > 10000:
        top = np.argsort(-scores)[:10000]
        a, scores, classes = a[top], scores[top], classes[top]
    boxes = np.empty((len(a), 4), dtype=np.float32)
    boxes[:, :2] = a[:, :2] - a[:, 2:4] / 2.0
    boxes[:, 2:] = a[:, :2] + a[:, 2:4] / 2.0
    keep = nms(boxes, scores, classes, iou, max_det)
    boxes, scores, classes = boxes[keep], scores[keep], classes[keep]
    ratio, left, top = transform
    boxes[:, [0, 2]] = (boxes[:, [0, 2]] - left) / ratio
    boxes[:, [1, 3]] = (boxes[:, [1, 3]] - top) / ratio
    h, w = image_shape[:2]
    boxes[:, [0, 2]] = np.clip(boxes[:, [0, 2]], 0, w)
    boxes[:, [1, 3]] = np.clip(boxes[:, [1, 3]], 0, h)
    good = (boxes[:, 2] > boxes[:, 0]) & (boxes[:, 3] > boxes[:, 1])
    return np.column_stack((boxes[good], scores[good], classes[good])).astype(np.float32)
