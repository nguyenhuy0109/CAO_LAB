"""CPU tests. Run with a Python environment containing NumPy and OpenCV."""
import json
import unittest
from urllib.request import urlopen
import numpy as np
from detection import preprocess, postprocess, nms
from preview import FrameHub, start_server


class DetectionTests(unittest.TestCase):
    def test_preprocess_color_layout_and_padding(self):
        frame = np.zeros((360, 640, 3), dtype=np.uint8)
        frame[:] = [10, 20, 240]  # BGR
        data, transform = preprocess(frame, 640, 640)
        self.assertEqual(data.shape, (1, 3, 640, 640))
        self.assertEqual(data.dtype, np.float32)
        self.assertTrue(data.flags.c_contiguous)
        self.assertEqual(transform, (1.0, 0, 140))
        np.testing.assert_allclose(data[0, :, 200, 200], np.array([240, 20, 10]) / 255.0, atol=1e-6)
        np.testing.assert_allclose(data[0, :, 0, 0], np.ones(3) * 114 / 255.0, atol=1e-6)

    def test_odd_padding(self):
        frame = np.zeros((101, 200, 3), dtype=np.uint8)
        data, transform = preprocess(frame, 320, 320)
        self.assertEqual(data.shape, (1, 3, 320, 320))
        self.assertEqual(transform, (1.6, 0, 79))

    def test_class_aware_nms(self):
        boxes = np.array([[0, 0, 100, 100], [1, 1, 99, 99], [0, 0, 100, 100], [150, 150, 180, 180]], dtype=np.float32)
        scores = np.array([0.9, 0.8, 0.7, 0.6])
        classes = np.array([0, 0, 1, 0])
        self.assertEqual(nms(boxes, scores, classes).tolist(), [0, 2, 3])

    def test_coordinate_recovery_and_yolov8_scores(self):
        # Original box [100,50,300,150], after letterboxing 1280x720 -> 640x640.
        raw = np.zeros((1, 6, 1), dtype=np.float32)
        raw[0, :, 0] = [100, 190, 100, 50, 0.1, 0.9]
        rows = postprocess(raw, 2, (0.5, 0, 140), (720, 1280, 3))
        np.testing.assert_allclose(rows[0], [100, 50, 300, 150, 0.9, 1], atol=1e-5)

    def test_invalid_and_low_confidence(self):
        raw = np.zeros((1, 5, 3), dtype=np.float32)
        raw[0, :, 0] = [100, 100, 20, 20, 0.1]
        raw[0, :, 1] = [100, 100, 20, 20, np.nan]
        raw[0, :, 2] = [100, 100, -20, 20, 0.9]
        self.assertEqual(postprocess(raw, 1, (1, 0, 0), (200, 200)).shape, (0, 6))

    def test_clip_and_remove_padding_only_boxes(self):
        raw = np.zeros((1, 5, 2), dtype=np.float32)
        raw[0, :, 0] = [10, 150, 40, 40, 0.9]
        raw[0, :, 1] = [100, 10, 20, 10, 0.8]
        rows = postprocess(raw, 1, (1, 0, 140), (360, 640))
        self.assertEqual(len(rows), 1)
        np.testing.assert_allclose(rows[0, :4], [0, 0, 30, 30])

    def test_wrong_output_rejected(self):
        with self.assertRaises(ValueError):
            postprocess(np.zeros((1, 300, 6)), 2, (1, 0, 0), (100, 100))

    def test_nms_limit(self):
        boxes = np.array([[0, 0, 10, 10], [20, 20, 30, 30]], dtype=np.float32)
        self.assertEqual(nms(boxes, np.array([0.5, 0.8]), np.array([0, 0]), max_det=1).tolist(), [1])


class PreviewTests(unittest.TestCase):
    def test_http_snapshot_json_and_mjpeg(self):
        import cv2
        hub = FrameHub()
        ok, image = cv2.imencode('.jpg', np.zeros((8, 8, 3), dtype=np.uint8))
        self.assertTrue(ok)
        payload = image.tobytes()
        hub.update(payload, {"detections": [{"label": "xe đạp"}]})
        server = start_server(hub, 0)
        self.assertEqual(server.server_address[0], '127.0.0.1')
        address = 'http://127.0.0.1:{}'.format(server.server_address[1])
        try:
            with urlopen(address + '/', timeout=3) as response:
                self.assertIn(b'/stream.mjpg', response.read())
            with urlopen(address + '/snapshot.jpg', timeout=3) as response:
                self.assertEqual(response.read(), payload)
            with urlopen(address + '/detections.json', timeout=3) as response:
                self.assertEqual(json.loads(response.read().decode('utf-8'))['detections'][0]['label'], 'xe đạp')
            with urlopen(address + '/stream.mjpg', timeout=3) as response:
                self.assertEqual(response.readline(), b'--frame\r\n')
                self.assertEqual(response.readline(), b'Content-Type: image/jpeg\r\n')
                self.assertIn(str(len(payload)).encode('ascii'), response.readline())
                self.assertEqual(response.readline(), b'\r\n')
                self.assertEqual(response.read(len(payload)), payload)
        finally:
            hub.close()
            server.shutdown()
            server.server_close()


if __name__ == '__main__':
    unittest.main(verbosity=2)
