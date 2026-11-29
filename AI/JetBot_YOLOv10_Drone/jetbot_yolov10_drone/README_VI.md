# Thử YOLOv10m P2 phát hiện drone trên Jetson Nano

Gói này được chuẩn bị riêng cho file bạn gửi: `yolov10m_p2_drone_optimized (1).onnx`.

**Trạng thái:** đã kiểm tra ONNX và chạy đối chiếu trên CPU x86_64. Chưa kiểm thử parser/build engine, TensorRT FP16, camera, FPS hoặc RAM đỉnh trên Nano. Gói có bản ONNX đã sửa một toán tử và code chạy; không có engine tạo sẵn.

## 1. Kết quả kiểm tra file gốc

| Thuộc tính | Giá trị đọc từ file |
|---|---|
| Dung lượng | 59,189,352 byte; khoảng 59.19 MB / 56.45 MiB |
| Mô tả trong metadata | YOLOv10m_p2_drone, huấn luyện với drone_data.yaml |
| Lớp đối tượng | `0: drone` |
| Input | `images`, float32, `[1,3,640,640]` cố định |
| Output | `output0`, float32, `[1,300,6]` |
| Ý nghĩa một dòng output | `[x1,y1,x2,y2,confidence,class_id]` |
| ONNX opset / IR | 12 / 7 |
| Kiểu head | `v10Detect`, end-to-end, nhánh one-to-one |
| Đồ thị | 567 node; 291 initializer float32, tổng 14,598,132 phần tử trọng số |
| Các mức phát hiện | 160×160, 80×80, 40×40, 20×20; tổng 34,000 vị trí trước chọn TopK |
| ONNX checker | Đạt |

Thông tin tên kiến trúc/huấn luyện do metadata của file khai báo. Input, output, các nhánh head, số node và trọng số được đọc trực tiếp từ đồ thị. Metadata không phải bằng chứng về độ chính xác của model trên dữ liệu thực tế.

Model này nặng hơn demo bàn tay YOLOv8n ở 320×320. Dung lượng file không phải lượng RAM khi chạy. Chưa thể cam kết FPS hoặc đủ bộ nhớ ở bước build chỉ từ kích thước file.

## 2. Bản sửa tương thích gồm những gì?

File gốc có node `/model.29/Mod`: chỉ số nguyên do TopK trả về lấy dư cho số lớp, ở đây là 1. Kết quả luôn bằng 0 vì chỉ có lớp `drone`.

Bộ đọc ONNX-TensorRT bổ sung hỗ trợ `Mod` từ TensorRT 8.5, trong khi Nano của bạn dùng 8.2.1. Xem [changelog chính thức ONNX-TensorRT](https://github.com/onnx/onnx-tensorrt/blob/main/docs/Changelog.md), mục TensorRT 8.5 GA. Đây là trở ngại cụ thể được tìm thấy khi kiểm tra file, chưa phải log parser từ Nano.

`drone_modfix.onnx` thay duy nhất node Mod đó bằng hằng INT64 toàn số 0 có shape `[1,300]`. Toàn bộ 291 initializer trọng số và các node khác giữ nguyên. Không huấn luyện lại, không đổi kích thước ảnh, không lượng tử hóa và không chuyển model thành YOLOv8. Các trường metadata gốc, gồm thông tin giấy phép, được giữ lại.

Kết quả CPU trên ba đầu vào (ảnh xám, nhiễu ngẫu nhiên cố định seed, ảnh hình học) trùng hoàn toàn giữa hai model: sai khác đầu ra lớn nhất bằng 0. Xem `validation_cpu.json`. Đây là kiểm thử tính tương đương của bản sửa, không đánh giá khả năng phát hiện drone và không thay cho kiểm thử TensorRT FP16.

Code hậu xử lý cũng được đổi cho output `[1,300,6]`: dùng tọa độ xyxy sẵn có, lọc confidence và đổi tọa độ về ảnh camera. Không chạy thêm NMS và không giải mã theo output YOLOv8 `[1,4+nc,N]`.

## 3. Cấu hình Nano và phần cài đặt

Gói hướng đến cấu hình bạn đã cung cấp: Nano 4 GB, Ubuntu 18.04.6, L4T 32.7.1 / JetPack 4.6.1, CUDA 10.2, TensorRT 8.2.1.8, Python hệ thống 3.6.9, PyTorch 1.10.0 có CUDA, NumPy 1.13.3, OpenCV 3.2.0.

Nếu terminal có `(base)`, chạy `conda deactivate`. Luôn dùng `/usr/bin/python3` trên Nano. Theo kết quả trước đó của bạn, không cần cài lại CUDA/TensorRT/PyTorch/NumPy/OpenCV. Không cần cài Ultralytics, ONNX Runtime hay PyCUDA lên Nano.

Nếu phần camera chưa được cài:

```bash
sudo apt-get update
sudo apt-get install --no-install-recommends \
  python3-gi python3-gst-1.0 \
  gir1.2-gstreamer-1.0 gir1.2-gst-plugins-base-1.0 \
  gstreamer1.0-tools gstreamer1.0-plugins-base
gst-inspect-1.0 nvarguscamerasrc
gst-inspect-1.0 nvvidconv
```

Camera được đọc qua `gi`/GStreamer, không qua backend GStreamer của OpenCV. Vì vậy OpenCV báo `GStreamer: NO` không cản trở bộ chạy này. Các plugin NVIDIA phải có từ JetPack.

## 4. Chép sang Nano

Giải nén `JetBot_YOLOv10_Drone.zip` trên PC. Mở PowerShell ở thư mục chứa `jetbot_yolov10_drone`:

```powershell
scp -r jetbot_yolov10_drone jetbot@IP_JETBOT:~/
```

Thay `IP_JETBOT` bằng địa chỉ SSH hiện tại. Dùng thư mục riêng này để giữ nguyên demo bàn tay.

## 5. Kiểm tra parser trước khi build

Trên Nano:

```bash
cd ~/jetbot_yolov10_drone
/usr/bin/python3 build_engine.py --onnx drone_modfix.onnx --parse-only
```

Kết quả mong đợi: `ONNX parser: OK` và `Parse-only check passed`. Lệnh này chưa tạo engine và chưa chạy suy luận. Nếu lỗi, gửi nguyên phần thông báo parser; không tự nâng TensorRT bằng pip.

## 6. Tạo engine FP16 trên chính Nano

Sau khi parser đạt:

```bash
/usr/bin/python3 build_engine.py \
  --onnx drone_modfix.onnx \
  --engine drone_fp16.engine \
  --fp16 --workspace-mb 512
```

Đợi dòng `Saved: .../drone_fp16.engine` rồi mới chạy nhận diện. Chỉ build một lần tại một thời điểm. Model này có thể mất thời gian hơn demo bàn tay. Có thể theo dõi ở phiên SSH khác bằng `tegrastats`.

512 MiB là giới hạn workspace, không phải giới hạn tổng RAM. `Local timing cache in use...` là thông báo về cache đo thời gian, không phải lỗi. Chế độ FP16 cho TensorRT chọn phép tính FP16 phù hợp, không bắt toàn bộ binding/layer phải FP16.

Script không ghi đè engine đã tồn tại. Chọn tên khác khi cần build lại. Nếu gặp `Killed`, lỗi cấp phát bộ nhớ hoặc lỗi CUDA, giữ log để xác định bước lỗi; không thể kết luận nguyên nhân chỉ từ dung lượng file ONNX.

## 7. Thử một lượt suy luận trước camera

Gói có `smoke_test.jpg`, một ảnh hình học do code tạo, **không chứa drone**. Nó chỉ dùng kiểm tra luồng đọc ảnh/suy luận/lưu ảnh:

```bash
/usr/bin/python3 run_jetbot.py \
  --engine drone_fp16.engine --labels drone.labels.json \
  --source smoke_test.jpg --no-web --save smoke_result_jetson.jpg
```

Ở bản ONNX CPU, ảnh này không tạo detection trên ngưỡng 0.25. Việc không thấy khung drone trên ảnh này là bình thường. Muốn đánh giá nhận diện, thay `smoke_test.jpg` bằng ảnh drone thật của bạn, ví dụ `drone_test.jpg`:

```bash
/usr/bin/python3 run_jetbot.py \
  --engine drone_fp16.engine --labels drone.labels.json \
  --source drone_test.jpg --no-web --save drone_result.jpg
```

Lấy ảnh kết quả về PC:

```powershell
scp jetbot@IP_JETBOT:~/jetbot_yolov10_drone/drone_result.jpg .
```

Nếu output có NaN/Inf, code sẽ báo lỗi thay vì âm thầm bỏ qua. Khi đó thử engine FP32 mới để phân biệt lỗi số học FP16:

```bash
/usr/bin/python3 build_engine.py --onnx drone_modfix.onnx --engine drone_fp32.engine --workspace-mb 512
```

Chạy lại cùng ảnh với `--engine drone_fp32.engine` và gửi hai kết quả. Chỉ cần làm bước FP32 này nếu có lỗi hoặc kết quả FP16 đáng ngờ.

## 8. Nhận diện qua camera CSI và xem trên PC

Kiểm tra camera riêng nếu chưa chạy được:

```bash
/usr/bin/python3 run_jetbot.py --camera-only --no-web --frames 30 --save camera_test.jpg
```

Chạy nhận diện trên Nano:

```bash
/usr/bin/python3 run_jetbot.py \
  --engine drone_fp16.engine --labels drone.labels.json \
  --source csi --conf 0.25
```

Trên PC, mở PowerShell khác và giữ chạy:

```powershell
ssh -N -o ExitOnForwardFailure=yes -L 8080:127.0.0.1:8080 jetbot@IP_JETBOT
```

Mở [http://127.0.0.1:8080](http://127.0.0.1:8080). Nếu đã có đường hầm đúng thì dùng lại. Nếu cổng 8080 trên PC bận, đổi thành `-L 8081:127.0.0.1:8080` và mở cổng 8081.

Camera mặc định sensor 0, nhận 1280×720 ở 30 FPS rồi chuyển ra BGR 640×360. Điều chỉnh mode/sensor theo camera nếu cần. 30 FPS là yêu cầu camera, không phải tốc độ suy luận. Dùng `--flip 2` nếu ảnh bị ngược. Chỉ một chương trình dùng camera tại một thời điểm. Ctrl+C dừng chương trình.

Code chỉ xử lý ảnh, không điều khiển động cơ. Muốn chỉnh cáp CSI thì tắt nguồn trước.

## 9. Lưu ý kích thước 640 và nhánh P2

Đồ thị hiện tại có input 640×640 cố định và các hằng số giải mã theo 34,000 vị trí. Không đổi model sang 320 bằng cách sửa một con số shape trong ONNX. Các cờ `--width` và `--height` của runner chỉ đổi ảnh sau camera; đầu vào model vẫn là 640×640.

Nếu tốc độ hoặc RAM không phù hợp sau khi đo, nên lấy checkpoint `.pt` cùng mã kiến trúc tùy chỉnh P2 và xuất lại ở kích thước phù hợp. Không dùng nguyên exporter YOLOv8 của demo trước để xử lý kiến trúc tùy chỉnh này. Giảm kích thước đầu vào có thể ảnh hưởng khả năng phát hiện drone nhỏ/xa.

## 10. Thành phần và phạm vi kiểm thử

| Tệp | Vai trò |
|---|---|
| `drone_modfix.onnx` | Bản sao đã thay Mod bằng hằng 0 cho đúng model một lớp này |
| `drone.labels.json` | Nhãn drone |
| `build_engine.py` | Kiểm tra parser/tạo engine trên Nano |
| `run_jetbot.py`, `detection.py` | Suy luận và xử lý output YOLOv10 |
| `camera_gst.py`, `preview.py` | Camera và web qua SSH |
| `smoke_test.jpg` | Ảnh hình học kiểm tra luồng chạy, không phải ảnh drone |
| `original_model_info.json` | Thông số và metadata của file gốc |
| `validation_cpu.json` | Kết quả so sánh bản gốc/bản sửa trên CPU |
| `test_cpu.py` | Năm kiểm thử tiền/hậu xử lý |
| `patch_model_on_pc.py` | Tái tạo bản sửa; kiểm tra hash để tránh áp dụng nhầm model |
| `validate_on_pc.py` | Tái chạy đối chiếu bằng ONNX Runtime trên PC |
| `MANIFEST.json` | SHA-256 các tệp trong gói |

Đã kiểm tra: ONNX checker cho hai bản, tất cả initializer byte-identical, chỉ một node được thay đổi, ba đầu vào CPU cho output trùng hoàn toàn, năm kiểm thử xử lý ảnh đạt, cú pháp Python 3.6 hợp lệ. Runtime CPU kiểm thử dùng thư viện mới hơn trên x86_64, chưa thay cho kiểm thử bộ thư viện thực tế trên Nano.

Môi trường đối chiếu trên PC: Python 3.12, ONNX 1.16.2, ONNX Runtime 1.20.1, NumPy 1.26.4, OpenCV 4.10.0. Không cần cài các phiên bản PC này lên Nano và không cần chạy lại bước sửa file khi sử dụng gói.

Chưa kiểm tra: độ chính xác trên ảnh drone thật, TensorRT parser/build/FP16 trên Nano, CSI, FPS và RAM đỉnh. Kết quả parser ở bước 5 là thông tin tiếp theo cần xác nhận.
