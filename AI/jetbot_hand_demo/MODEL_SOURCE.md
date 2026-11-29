# Nguồn mô hình và ảnh mẫu

## Trọng số bàn tay

- Tác giả/phát hành: **Bingsu**, repository **Bingsu/adetailer**.
- Model card: https://huggingface.co/Bingsu/adetailer
- Tệp: https://huggingface.co/Bingsu/adetailer/blob/main/hand_yolov8n.pt
- URL tải: https://huggingface.co/Bingsu/adetailer/resolve/main/hand_yolov8n.pt
- SHA-256 trọng số đã tải: `3991202eb69e9ddcb3b9ba80cdeb41e734ffaf844403d6c9f47d515cd88c6f29`.
- Tệp nguồn 6,237,883 byte. Model card công bố mục tiêu là bàn tay ảnh thật và ảnh 2D, với nhãn `hand`.
- Model card ghi giấy phép **Apache-2.0**; bản văn trong `LICENSE_MODEL_APACHE_2.0.txt`.
- Đây là model bàn tay do bên thứ ba huấn luyện, không phải checkpoint COCO gốc của Ultralytics.

## Bản chuyển đổi kèm theo

`hand_yolov8n_320.onnx` được xuất từ trọng số trên bằng Ultralytics 8.3.0 / PyTorch 2.5.1 CPU / ONNX 1.16.2, với opset 12, input tĩnh 320×320, FP32, batch 1, simplify=False, dynamic=False, nms=False. SHA-256 và kết quả kiểm thử được ghi trong `validation_cpu.json`.

Đây là thay đổi định dạng triển khai và kích thước đầu vào; không huấn luyện lại trọng số. Các thư viện xuất/chạy giữ giấy phép riêng của chúng. Gói không kèm mã nguồn hay bộ cài các thư viện đó.

## Ảnh mẫu

- Ảnh gốc: [Unsplash](https://unsplash.com/photos/mt2fyrdXxzk).
- Bản ảnh dùng trong ví dụ chính thức MediaPipe: https://storage.googleapis.com/mediapipe-tasks/hand_landmarker/woman_hands.jpg
- Notebook dẫn nguồn ảnh: https://github.com/google-ai-edge/mediapipe-samples/blob/main/examples/hand_landmarker/python/hand_landmarker.ipynb
- Ảnh lưu dưới tên `sample_hands.jpg`; SHA-256 `70cbeb38e198c9862202e0979c21a99b40ca980d3e7b250176c85b1636a40f12`.
- `sample_result_cpu.jpg` là ảnh trên có thêm khung, nhãn và confidence từ mô hình YOLOv8n bàn tay. Không phải ảnh sinh bởi AI.

Không dùng kết quả trên một ảnh mẫu để suy ra độ chính xác của model trên toàn bộ dữ liệu hoặc tốc độ trên Jetson Nano.
