"""CPU contract tests; no CUDA, TensorRT or camera required."""
import unittest
import numpy as np
from detection import preprocess, postprocess


class DetectionTests(unittest.TestCase):
    def test_letterbox_and_rgb(self):
        frame = np.zeros((360, 640, 3), dtype=np.uint8)
        frame[:] = [10, 20, 240]
        data, transform = preprocess(frame, 640, 640)
        self.assertEqual(data.shape, (1, 3, 640, 640))
        self.assertEqual(transform, (1.0, 0, 140))
        np.testing.assert_allclose(data[0, :, 200, 200], np.array([240, 20, 10]) / 255.0, atol=1e-6)

    def test_xyxy_recovery_and_no_nms(self):
        # Two overlapping detections must both survive this NMS-free decoder.
        raw = np.array([[[50, 165, 150, 215, .9, 0], [51, 166, 149, 214, .8, 0]]], dtype=np.float32)
        rows = postprocess(raw, 1, (.5, 0, 140), (720, 1280, 3))
        self.assertEqual(len(rows), 2)
        np.testing.assert_allclose(rows[0], [100, 50, 300, 150, .9, 0], atol=1e-5)

    def test_clip_threshold_padding(self):
        raw = np.array([[[-10, 130, 30, 180, .9, 0], [20, 10, 30, 20, .8, 0],
                         [50, 150, 70, 190, .1, 0]]], dtype=np.float32)
        rows = postprocess(raw, 1, (1, 0, 140), (360, 640))
        self.assertEqual(len(rows), 1)
        np.testing.assert_allclose(rows[0, :4], [0, 0, 30, 40])

    def test_wrong_contract_and_invalid_values_fail(self):
        for raw in (np.zeros((1, 5, 34000), dtype=np.float32),
                    np.array([[[0, 0, 20, 20, np.nan, 0]]]),
                    np.array([[[0, 0, 20, 20, .8, 1]]]),
                    np.array([[[0, 0, 20, 20, .8, .4]]])):
            with self.assertRaises(ValueError):
                postprocess(raw, 1, (1, 0, 0), (100, 100))

    def test_max_det_keeps_best(self):
        raw = np.array([[[0, 0, 20, 20, .4, 0], [25, 25, 40, 40, .9, 0]]], dtype=np.float32)
        rows = postprocess(raw, 1, (1, 0, 0), (100, 100), max_det=1)
        self.assertEqual(len(rows), 1)
        self.assertAlmostEqual(float(rows[0, 4]), .9, places=6)


if __name__ == '__main__':
    unittest.main(verbosity=2)
