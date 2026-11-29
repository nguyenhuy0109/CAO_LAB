# Thử phát hiện bàn tay trên JetBot — YOLOv8n / TensorRT 8.2

Gói đã có **mô hình bàn tay xuất sẵn ONNX**, code chạy, ảnh thử và kết quả CPU để đối chiếu. Không cần cài Ultralytics hay chuyển mô hình trên máy tính của bạn để dùng demo này.

Đầu ra: khung bàn tay, nhãn `hand` và độ tin cậy. Đây là phát hiện bàn tay; không phân loại cử chỉ hay đếm ngón tay.

## Cấu hình đích

Jetson Nano 4 GB, Ubuntu 18.04.6, L4T 32.7.1 / JetPack 4.6.1, Python hệ thống 3.6.9, CUDA 10.2, TensorRT 8.2.1.8, PyTorch 1.10.0 có CUDA, NumPy 1.13.3, OpenCV 3.2.0 không có GStreamer. Camera CSI, truy cập qua SSH.

TensorRT thực hiện suy luận. PyTorch cấp phát/chuyển dữ liệu GPU, không cần PyCUDA. Camera được đọc bằng GStreamer qua PyGObject, không cần build lại OpenCV. Không có thao tác với động cơ.

## 1. Chép gói sang JetBot — chạy trên MÁY TÍNH

Giải nén `JetBot_Hand_Demo.zip`. Mở terminal/PowerShell tại thư mục chứa `jetbot_hand_demo`:

```bash
scp -r jetbot_hand_demo jetbot@IP_JETBOT:~/
```

Thay `IP_JETBOT` bằng địa chỉ đang dùng để SSH. Gói này tự chứa đầy đủ code; không cần chép đè lên gói YOLOv8 trước đó.

## 2. Chuẩn bị phần camera — chạy trên JETBOT

Nếu đang có `(base)`, chạy `conda deactivate`. Dùng `/usr/bin/python3` cho mọi lệnh Python trên JetBot.

```bash
sudo apt-get update
sudo apt-get install --no-install-recommends python3-gi python3-gst-1.0 gir1.2-gstreamer-1.0 gir1.2-gst-plugins-base-1.0 gstreamer1.0-tools gstreamer1.0-plugins-base
cd ~/jetbot_hand_demo
gst-inspect-1.0 nvarguscamerasrc
```

Nếu apt hoặc plugin báo lỗi, giữ nguyên thông báo để chẩn đoán. Không cài lại CUDA/PyTorch/TensorRT. Không dùng `pip install ultralytics` trên Python 3.6 của JetBot.

Thử camera độc lập, thu 30 khung rồi lưu ảnh:

```bash
/usr/bin/python3 run_jetbot.py --camera-only --no-web --frames 30 --save camera_test.jpg
```

Nếu chưa có camera hoạt động, vẫn có thể thử engine với ảnh mẫu ở bước 4.

## 3. Tạo engine trên JETBOT

```bash
cd ~/jetbot_hand_demo
/usr/bin/python3 build_engine.py --onnx hand_yolov8n_320.onnx --engine hand_fp16.engine --fp16 --workspace-mb 512
```

Chờ tới dòng `Saved`. Quá trình tối ưu có thể mất vài phút; chưa thể biết thời gian trên máy của bạn. 512 MiB là giới hạn workspace, không phải giới hạn toàn bộ RAM. Tệp engine phải được tạo trên Nano đích vì phụ thuộc GPU và TensorRT; gói không chứa engine tạo sẵn trên máy khác.

Nếu `hand_fp16.engine` đã tồn tại, dùng lại engine đó hoặc chọn tên mới cho lần build khác. Script không tự ghi đè.

## 4. Chạy ảnh mẫu trên GPU — chạy trên JETBOT

```bash
/usr/bin/python3 run_jetbot.py --engine hand_fp16.engine --labels hand_yolov8n_320.labels.json --source sample_hands.jpg --no-web --save result_jetson.jpg
```

Terminal in JSON các bàn tay phát hiện được. Ảnh mẫu có 2 bàn tay; bản ONNX CPU đã phát hiện được cả 2 với confidence khoảng 0.85 và 0.84. FP16 có thể có sai khác số nhỏ, nên không yêu cầu kết quả trùng tuyệt đối.

Trong gói có `sample_result_cpu.jpg` để đối chiếu. Muốn lấy kết quả JetBot về PC, chạy trên PC:

```bash
scp jetbot@IP_JETBOT:~/jetbot_hand_demo/result_jetson.jpg .
```

## 5. Nhận diện trực tiếp từ camera CSI

Trên JETBOT:

```bash
cd ~/jetbot_hand_demo
/usr/bin/python3 run_jetbot.py --engine hand_fp16.engine --labels hand_yolov8n_320.labels.json --source csi --conf 0.25
```

Trên MÁY TÍNH, mở terminal/PowerShell khác và giữ chạy:

```bash
ssh -N -o ExitOnForwardFailure=yes -L 8080:127.0.0.1:8080 jetbot@IP_JETBOT
```

Sau khi nhập mật khẩu, cửa sổ không in gì thêm là bình thường. Mở **http://127.0.0.1:8080** bằng trình duyệt trên PC. Web server chỉ nghe localhost trên JetBot; đường hầm SSH chuyển ảnh về máy tính.

Nếu cổng 8080 của PC đã được dùng, đổi cổng local:

```bash
ssh -N -o ExitOnForwardFailure=yes -L 8081:127.0.0.1:8080 jetbot@IP_JETBOT
```

Khi đó mở **http://127.0.0.1:8081**. Nếu đã có đường hầm đúng từ lần trước, dùng lại nó.

Đưa bàn tay rõ trước camera, đủ sáng và tránh ở quá xa. Nhấn Ctrl+C trong terminal JetBot để dừng. Bắt đầu ở 320×320 để giảm khối lượng tính toán; bàn tay nhỏ/xa có thể khó phát hiện hơn khi dùng ảnh đầu vào lớn.

## Chẩn đoán camera và kết nối

- Thử riêng camera: `/usr/bin/python3 run_jetbot.py --camera-only` rồi xem qua cùng đường hầm SSH.
- Thử hình chuyển động giả lập, không dùng camera: `/usr/bin/python3 run_jetbot.py --camera-only --source test`.
- Nếu hình ngược, thêm `--flip 2` vào lệnh camera.
- Mặc định camera sensor 0, mode 1280×720 / 30 FPS, chuyển ra BGR 640×360. Có thể dùng `--sensor-id 1` nếu camera ở sensor 1, hoặc đổi `--capture-width`, `--capture-height`, `--fps` theo mode camera hỗ trợ.
- Chỉ để một chương trình dùng camera tại một thời điểm. Nếu cần chỉnh cáp CSI, tắt nguồn trước.
- `GStreamer: NO` trong OpenCV không chặn code này; `No module named gi` cần xử lý các gói apt ở bước 2 và đúng Python hệ thống.
- Nếu lỗi ONNX parser hoặc tạo engine, gửi phần log lỗi và phiên bản TensorRT. Không nâng cấp TensorRT bằng pip để thử ngẫu nhiên.

## Đã kiểm tra những gì?

- SHA-256 của trọng số tải từ Bingsu/adetailer khớp giá trị công bố.
- Xuất ONNX thành công: opset 12, FP32, batch 1, input `[1,3,320,320]`, output `[1,5,2100]`.
- ONNX checker và ONNX Runtime CPU chạy thành công trên ảnh mẫu, phát hiện 2 bàn tay.
- Đối chiếu với PyTorch ở cùng tensor đầu vào vuông: sai số tuyệt đối lớn nhất của tensor thô khoảng `0.0003663`; khung và confidence khớp trong ngưỡng kiểm thử.
- Tiền xử lý, NMS và khôi phục tọa độ đối chiếu với các hàm tương ứng của Ultralytics.

Chi tiết ở `validation_cpu.json`. Đây là kiểm thử CPU x86_64, **chưa phải kiểm thử TensorRT/GPU/camera trên JetBot của bạn**. Tạo engine và chạy ảnh mẫu trên JetBot là hai bước xác nhận tiếp theo. Không suy ra FPS của Nano từ CPU dùng để chuẩn bị gói.

## Thành phần gói

| Tệp | Vai trò |
|---|---|
| `hand_yolov8n_320.onnx` | Mô hình xuất sẵn, dùng để tạo engine trên Jetson |
| `hand_yolov8n_320.labels.json` | Nhãn `hand` |
| `hand_yolov8n.pt` | Trọng số nguồn để có thể xuất lại trên PC |
| `build_engine.py` | Build engine bằng TensorRT 8.x |
| `run_jetbot.py` | Chạy ảnh tĩnh/camera và xem web qua SSH |
| `camera_gst.py`, `detection.py`, `preview.py` | Camera, xử lý kết quả và MJPEG |
| `sample_hands.jpg`, `sample_result_cpu.jpg` | Ảnh thử và kết quả tham chiếu |
| `validate_hand_cpu.py` | Kiểm thử lại trên PC có Ultralytics/ONNX Runtime, không cần chạy trên Jetson |
| `MODEL_SOURCE.md` | Nguồn model, ảnh mẫu và thông tin giấy phép |

Để xuất lại ở kích thước khác, dùng môi trường PC phù hợp và script `export_on_pc.py --weights hand_yolov8n.pt --imgsz 640`. Sau đó tạo engine mới trên Jetson. Môi trường đã dùng để xuất gói này: Python 3.12, torch 2.5.1 CPU, Ultralytics 8.3.0, ONNX 1.16.2. Không cài bộ phiên bản PC này lên JetBot.
