"""Capture CSI frames through PyGObject, independent of OpenCV GStreamer support."""
import numpy as np


class Camera:
    def __init__(self, sensor=0, capture_width=1280, capture_height=720,
                 width=640, height=360, fps=30, flip=0, test=False):
        import gi
        gi.require_version("Gst", "1.0")
        gi.require_version("GstVideo", "1.0")
        from gi.repository import Gst, GstVideo
        self.Gst, self.GstVideo = Gst, GstVideo
        Gst.init(None)
        if test:
            description = (
                "videotestsrc is-live=true pattern=ball ! "
                "video/x-raw,width={w},height={h},framerate={fps}/1 ! "
                "videoconvert ! video/x-raw,format=BGR ! "
                "appsink name=frames max-buffers=1 drop=true sync=false"
            ).format(w=width, h=height, fps=fps)
        else:
            description = (
                "nvarguscamerasrc sensor-id={sensor} ! "
                "video/x-raw(memory:NVMM),width={cw},height={ch},format=NV12,framerate={fps}/1 ! "
                "nvvidconv flip-method={flip} ! "
                "video/x-raw,width={w},height={h},format=BGRx ! "
                "videoconvert ! video/x-raw,format=BGR ! "
                "appsink name=frames max-buffers=1 drop=true sync=false"
            ).format(sensor=sensor, cw=capture_width, ch=capture_height,
                     fps=fps, flip=flip, w=width, h=height)
        print("GStreamer:", description, flush=True)
        self.pipeline = Gst.parse_launch(description)
        self.sink = self.pipeline.get_by_name("frames")
        self.bus = self.pipeline.get_bus()
        result = self.pipeline.set_state(Gst.State.PLAYING)
        if result == Gst.StateChangeReturn.FAILURE:
            self.close()
            raise RuntimeError("Cannot start camera pipeline")

    def read(self, timeout_seconds=10):
        Gst = self.Gst
        sample = self.sink.emit("try-pull-sample", int(timeout_seconds * Gst.SECOND))
        if sample is None:
            message = self.bus.timed_pop_filtered(0, Gst.MessageType.ERROR | Gst.MessageType.EOS)
            if message and message.type == Gst.MessageType.ERROR:
                error, debug = message.parse_error()
                raise RuntimeError("Camera error: {}\n{}".format(error.message, debug))
            if message and message.type == Gst.MessageType.EOS:
                raise RuntimeError("Camera pipeline reached EOS")
            raise RuntimeError("No camera frame within {} seconds. Check sensor/mode/busy camera.".format(timeout_seconds))
        info = self.GstVideo.VideoInfo()
        if not info.from_caps(sample.get_caps()):
            raise RuntimeError("Cannot read frame caps")
        buffer = sample.get_buffer()
        success, mapped = buffer.map(Gst.MapFlags.READ)
        if not success:
            raise RuntimeError("Cannot map camera buffer")
        try:
            # Honour row padding; do not assume the raw buffer is exactly h*w*3 bytes.
            frame = np.ndarray((info.height, info.width, 3), dtype=np.uint8,
                               buffer=mapped.data, offset=int(info.offset[0]),
                               strides=(int(info.stride[0]), 3, 1)).copy()
        finally:
            buffer.unmap(mapped)
        return frame

    def close(self):
        self.pipeline.set_state(self.Gst.State.NULL)

