# Chạy YOLOv8 của bạn trên JetBot / Jetson Nano qua SSH

Gói này dành cho **YOLOv8 detection** (khung + tên đối tượng), camera CSI và Jetson Nano đang có:

| Thành phần | Phiên bản đã báo |
|---|---|
| Ubuntu / L4T | 18.04.6 / 32.7.1 (JetPack 4.6.1) |
| Python hệ thống | `/usr/bin/python3`, 3.6.9 |
| CUDA / TensorRT | 10.2 / 8.2.1.8 |
| PyTorch | 1.10.0, CUDA available=True |
| NumPy / OpenCV | 1.13.3 / 3.2.0, OpenCV GStreamer=NO |
| RAM | 4 GB |

Quy trình: xuất `.pt` thành ONNX trên PC → chuyển ONNX và tên lớp sang Jetson → tạo engine ngay trên Jetson → chạy camera và xem trình duyệt qua SSH.

TensorRT thực hiện suy luận; PyTorch chỉ cấp phát/chuyển các tensor GPU cho TensorRT. Không cần PyCUDA. Camera được đọc qua PyGObject/GStreamer, nên OpenCV không cần được build lại với GStreamer. OpenCV dùng để resize, vẽ và mã hóa JPEG. Không có lệnh điều khiển động cơ trong gói này.

## 1. Chuyển code sang JetBot

Giải nén ZIP trên máy tính. Thư mục sau giải nén là `jetbot_yolov8_trt`.
Trong terminal/PowerShell tại thư mục chứa nó, thay `IP_JETBOT` bằng địa chỉ bạn đang SSH tới:

```bash
scp -r jetbot_yolov8_trt jetbot@IP_JETBOT:~/
```

Ví dụ nếu kết nối USB của bạn thực sự dùng `192.168.55.1`, thay bằng địa chỉ đó. Không cần đổi sang một IP khác chỉ để chạy mô hình.

## 2. Chuẩn bị camera — chạy trên JetBot

Nếu terminal có `(base)`, chạy `conda deactivate`. Tất cả lệnh Python trên JetBot dưới đây đều ghi rõ `/usr/bin/python3`.

```bash
sudo apt-get update
sudo apt-get install --no-install-recommends python3-gi python3-gst-1.0 gir1.2-gstreamer-1.0 gir1.2-gst-plugins-base-1.0 gstreamer1.0-tools gstreamer1.0-plugins-base
cd ~/jetbot_yolov8_trt
gst-inspect-1.0 nvarguscamerasrc
```

Nếu apt hoặc kiểm tra plugin báo lỗi, giữ lại thông báo để xử lý. Lệnh trên không cài lại CUDA, TensorRT, PyTorch hay OpenCV. Các thư viện NVIDIA đang có phải được giữ tương thích với L4T.

## 3. Mở đường hầm SSH — chạy trên MÁY TÍNH

Mở một terminal/PowerShell riêng trên PC và giữ nó chạy:

```bash
ssh -N -o ExitOnForwardFailure=yes -L 8080:127.0.0.1:8080 jetbot@IP_JETBOT
```

Sau khi nhập mật khẩu, cửa sổ đứng im là bình thường. Lệnh này chuyển cổng 8080 của máy tính tới cổng 8080 trên JetBot. Web server của code chỉ nghe ở `127.0.0.1` trên JetBot, không công khai ra Internet.

Nếu PC đã dùng cổng 8080, đổi số đầu thành 8081:

```bash
ssh -N -o ExitOnForwardFailure=yes -L 8081:127.0.0.1:8080 jetbot@IP_JETBOT
```

Khi đó mở `http://127.0.0.1:8081` trên máy tính.

## 4. Thử riêng camera — chạy trên JetBot

```bash
cd ~/jetbot_yolov8_trt
/usr/bin/python3 run_jetbot.py --camera-only --source csi
```

Mở **http://127.0.0.1:8080** bằng trình duyệt trên PC. Không cần màn hình HDMI, X11 forwarding hay `cv2.imshow()` trên JetBot. Nhấn Ctrl+C tại terminal JetBot để dừng trước khi chạy lệnh khác.

Mặc định: camera `sensor-id=0`, yêu cầu thu 1280×720, 30 FPS, đổi thành ảnh BGR 640×360 trước xử lý. 30 FPS là tốc độ camera yêu cầu, không phải cam kết tốc độ nhận diện. Chỉ dùng một chương trình truy cập camera tại một thời điểm.

Nếu hình bị xoay ngược:

```bash
/usr/bin/python3 run_jetbot.py --camera-only --flip 2
```

Nếu camera thực sự ở cổng sensor 1:

```bash
/usr/bin/python3 run_jetbot.py --camera-only --sensor-id 1
```

Nếu sensor không hỗ trợ chế độ mặc định, xem các mode trong log Argus và điều chỉnh `--capture-width`, `--capture-height`, `--fps`. Không kết luận camera hỏng chỉ từ lỗi thương lượng mode.

Kiểm tra web/GStreamer bằng ảnh kiểm tra chuyển động, không dùng camera thật:

```bash
/usr/bin/python3 run_jetbot.py --camera-only --source test
```

Thu 30 khung rồi lưu một ảnh, không mở web:

```bash
/usr/bin/python3 run_jetbot.py --camera-only --no-web --frames 30 --save camera_test.jpg
```

## 5. Xuất mô hình — chạy trên MÁY TÍNH

Dùng môi trường Python trên PC đã chạy được mô hình của bạn. Đặt `best.pt` cạnh `export_on_pc.py`, hoặc truyền đường dẫn thật của tệp. `best.pt` ở đây là ví dụ tên tệp, gói ZIP không kèm trọng số.

Nếu cần tạo môi trường mới trên Windows, ví dụ với Python 3.10 đã được cài:

```powershell
py -3.10 -m venv .venv-export
.\.venv-export\Scripts\python.exe -m pip install ultralytics onnx
.\.venv-export\Scripts\python.exe export_on_pc.py --weights best.pt --imgsz 640
```

Nếu đã có môi trường huấn luyện/chạy mô hình, ưu tiên dùng nó để giữ đúng phiên bản Ultralytics:

```bash
python export_on_pc.py --weights best.pt --imgsz 640
```

Nếu môi trường này thiếu ONNX thì cài ONNX vào chính môi trường PC đó. Không chạy các lệnh cài Ultralytics trên Python 3.6 của Jetson.

Kết quả với tên đầu vào `best.pt`:

- `best.onnx`: FP32, opset 12, batch 1, kích thước cố định, không nhúng NMS.
- `best.labels.json`: tên lớp theo đúng thứ tự của mô hình.
- `best.export.json`: phiên bản phần mềm và kích thước tensor để chẩn đoán.

Script kiểm tra đầu ra kiểu YOLOv8 detect `[1, 4 + số_lớp, số_điểm]`. Nó không hỗ trợ segmentation, pose, OBB hoặc đầu ra đã nhúng NMS. Model có lớp tự viết có thể cần thêm bước chuyển đổi; không thể đảm bảo parser TensorRT 8.2 chấp nhận mọi model chỉ từ đuôi `.pt`.

Chuyển các tệp từ PC sang JetBot:

```bash
scp best.onnx best.labels.json best.export.json jetbot@IP_JETBOT:~/jetbot_yolov8_trt/
```

## 6. Tạo TensorRT engine — chạy trên JetBot

Dừng chương trình thử camera trước bằng Ctrl+C, sau đó:

```bash
cd ~/jetbot_yolov8_trt
/usr/bin/python3 build_engine.py --onnx best.onnx --engine best_fp16.engine --fp16 --workspace-mb 512
```

Quá trình có thể mất vài phút hoặc lâu hơn tùy mô hình. Nó chưa chạy nhận diện camera. Giới hạn workspace 512 MiB không phải giới hạn tổng RAM; model lớn vẫn có thể thiếu bộ nhớ. Swap không thay thế hiệu năng RAM/GPU. Dùng tên đầu ra mới nếu engine đã tồn tại.

Engine phải được tạo với GPU và bộ TensorRT đích. Không tạo `.engine` trên GPU laptop rồi mặc định nó chạy được trên Nano. Nếu ONNX parse lỗi, gửi log parser, `best.export.json` và phiên bản Ultralytics; không nâng cấp TensorRT hệ thống bằng pip.

Để đối chiếu độ chính xác FP32/FP16, có thể tạo thêm một engine FP32 riêng:

```bash
/usr/bin/python3 build_engine.py --onnx best.onnx --engine best_fp32.engine --workspace-mb 512
```

## 7. Chạy nhận diện

Thử ảnh tĩnh trước (chép `test.jpg` vào thư mục JetBot):

```bash
/usr/bin/python3 run_jetbot.py --engine best_fp16.engine --labels best.labels.json --source test.jpg --no-web --save result.jpg
```

So sánh ảnh này với kết quả `.pt` trên PC, dùng cùng `imgsz`, `conf`, `iou` và ảnh nguồn. Ví dụ trong môi trường PC:

```bash
yolo predict model=best.pt source=test.jpg imgsz=640 rect=False conf=0.25 iou=0.45 device=cpu save=True
```

Sau đó chạy camera trên JetBot:

```bash
/usr/bin/python3 run_jetbot.py --engine best_fp16.engine --labels best.labels.json --source csi --conf 0.25 --iou 0.45
```

Giữ đường hầm SSH ở bước 3 và mở trình duyệt PC tại **http://127.0.0.1:8080**. Hình có khung, tên lớp, độ tin cậy; trang cũng hiển thị JSON tọa độ và tốc độ xử lý. `inference_pipeline_ms` gồm tiền xử lý, chuyển dữ liệu, TensorRT và hậu xử lý, không phải riêng thời gian kernel GPU.

Tên lớp Unicode được giữ trong JSON. Chữ trên ảnh được chuyển về không dấu vì font mặc định OpenCV không hỗ trợ tiếng Việt đầy đủ.

Muốn lưu ảnh cuối khi dừng:

```bash
/usr/bin/python3 run_jetbot.py --engine best_fp16.engine --labels best.labels.json --save last_detection.jpg
```

Nhấn Ctrl+C; code đóng camera rồi lưu ảnh. Không ghi liên tục từng khung xuống thẻ nhớ.

## 8. Nếu tốc độ thấp

Trước hết đo bằng chính model của bạn. Không có số FPS bảo đảm khi chưa biết model n/s/m/l/x và nội dung cảnh.

- Xuất lại với `--imgsz 320`, giữ riêng tên ONNX/engine cũ nếu cần, rồi tạo engine mới. Ảnh đầu vào nhỏ hơn có thể làm giảm khả năng phát hiện vật thể nhỏ.
- Ngưỡng `--conf 0.4` có thể giảm số ứng viên hậu xử lý nhưng không làm nhỏ mạng.
- Kiểm tra tải/nhiệt bằng `tegrastats` trên terminal JetBot khác; Ctrl+C để dừng.
- Nếu model là bản lớn, giảm kích thước ảnh trước. Muốn đổi model lớn thành YOLOv8n cần trọng số phù hợp với kiến trúc mới, không thể chỉ đổi tên tệp.

## Lỗi thường gặp

| Dấu hiệu | Cách kiểm tra |
|---|---|
| `No module named gi` | Chạy bằng `/usr/bin/python3`; cài các gói apt ở bước 2 |
| Không tìm thấy `nvarguscamerasrc` | Kiểm tra gói camera NVIDIA theo L4T; gửi log `gst-inspect-1.0 nvarguscamerasrc` |
| `No cameras available` | Kiểm tra camera/cáp và driver; tắt nguồn trước khi chỉnh cáp CSI |
| Không có khung hình / camera busy | Dừng notebook hoặc chương trình khác đang dùng camera; kiểm tra mode/sensor-id |
| Trình duyệt không kết nối | Kiểm tra cửa sổ SSH tunnel, IP hiện tại, cổng local và chương trình JetBot còn chạy |
| `Address already in use` trên JetBot | Dừng phiên code cũ hoặc dùng `--port 8082` và tunnel tới cổng đích 8082 |
| Không load được engine | Tạo engine lại trên đúng Jetson/TensorRT; dùng engine từ `build_engine.py` |
| Khung sai/nhãn sai | Kiểm tra đúng `.labels.json`, đầu ra raw YOLOv8, kích thước và ảnh đối chiếu |
| Thiếu RAM khi build | Dừng ứng dụng khác, thử input nhỏ hơn; workspace không giới hạn tổng RAM |

## Phạm vi kiểm thử

Đã kiểm tra cú pháp của toàn bộ script theo Python 3.6. Cả 9 kiểm thử CPU trong `test_cpu.py` đều đạt: tiền xử lý, khôi phục tọa độ, NMS theo lớp, lọc dữ liệu lỗi và HTTP/MJPEG. Kiểm tra chạy ảnh tĩnh ở chế độ camera-only rồi lưu JPEG cũng đạt. Môi trường kiểm thử CPU: Python 3.12.14, NumPy 2.3.5, OpenCV 4.10.0 trên x86_64.

Việc parse ONNX, tạo engine, chạy GPU, đọc camera CSI thực và chạy trên bộ thư viện cũ của bạn **chưa được kiểm thử trực tiếp** vì chưa có model và phần cứng trong môi trường này. Cần thực hiện các bước kiểm tra trên JetBot để xác nhận.

## Tệp và tài liệu

| Tệp | Chạy ở đâu / mục đích |
|---|---|
| `export_on_pc.py` | PC: xuất model và tên lớp |
| `build_engine.py` | JetBot: tạo engine bằng TensorRT 8.x |
| `run_jetbot.py` | JetBot: ảnh tĩnh/camera, nhận diện, hiển thị web |
| `camera_gst.py` | Đọc CSI qua GStreamer/PyGObject |
| `detection.py` | Letterbox, RGB/NCHW, lọc kết quả, NMS |
| `preview.py` | MJPEG qua localhost |
| `test_cpu.py` | Kiểm thử CPU, không cần TensorRT/GPU |

- NVIDIA JetPack 4.6.1: https://developer.nvidia.com/embedded/jetpack-sdk-461
- NVIDIA L4T GStreamer: https://docs.nvidia.com/jetson/l4t/Tegra%20Linux%20Driver%20Package%20Development%20Guide/accelerated_gstreamer.html
- GStreamer appsink: https://gstreamer.freedesktop.org/documentation/app/appsink.html
- YOLOv8: https://docs.ultralytics.com/models/yolov8/
- Ultralytics export: https://docs.ultralytics.com/modes/export/
