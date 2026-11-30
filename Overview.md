# Overview

## Yêu cầu bài toán

```mermaid
flowchart TD
    PAYLOAD(Nâng tải) --> LOGISTIC
    COOPERATIVE(Điều khiển hợp tác) --> LOGISTIC
    LOGISTIC(Vận chuyển) --> FORMATION(Điều khiển đội hình)
    RECONFIG(Tái cấu trúc đội hình) --> FORMATION
    PATH_PLANNING(Tự lập kế hoạch đường đi) --> FORMATION
    COLISION_AVOIDANCE(Tránh va chạm nội bộ) --> PATH_PLANNING
    COLISION_AVOIDANCE1(Tránh va chạm địa hình) --> PATH_PLANNING
    CONNECTION(Giữ liên kết thông tin) --> PATH_PLANNING

    FORMATION --> ALGORITHM(Thuật toán điều khiển)
    FORMATION --> AI(Nhận diện ảnh, xử lí địa hình)

    ALGORITHM --> GRAPH_THEORY(Lí thuyết đồ thị)
    ALGORITHM --> CONSENSUS(Điều khiển đồng thuận)
    ALGORITHM --> FORM(Điều khiển đội hình)
    
    AI --> CAMERA(Nhận diện bằng camera)

    CAMERA --> DRONE(Nhận diện Drone)
    CAMERA --> VECTOR(Xác định hướng)

    AI --> LIDAR(Quét địa hình bằng LiDar)

    LIDAR --> DEPTH(Đo độ sâu, hình dạng địa hình + vật cản)

    linkStyle default stroke:red,stroke-width:3px
    
```

## Chia nhiệm vụ từng nhóm

### Nhóm thuật toán điều khiển đội hình
- Thiết kế thuật toán trên lí thuyết sử dụng các thuật toán điều khiển bền vững, dự báo, mạng noron,...
- Thiết kế trình mô phỏng, kiểm thử thuật toán

### Nhóm AI, xử lí ảnh
- Sử dụng, tùy chỉnh các mô hình nhận diện ảnh có sẵn để nhận diện Drone, con người
- Thực hiện thử nghiệm trên máy tính nhúng
- Tìm hiểu, triển các mô hình TinyML trên vi điều khiển ESP32

---

# Các công cụ thiết kế + mô phỏng
## Mô phỏng + kiểm thử thuật toán, công thức
- Matlab/Simulink
- C/C++
- Python

## Nhúng thuật toán + mô phỏng trong môi trường thực tế ảo
### NVIDIA Iaac Sim (Issac Lab / Pegasus Simulator)
- Do hoa cao
- Phu hop voi viec mo phong cam bien Camera/Lidar, vat li PhysX GPU
- Co ho tro UAV + PX4 + ROS 2
- Yeu cau VRAM > 8Gb

### MuJoCo (MuJoCo MJX)
- Do chinh xac vat li va tiep xuc/day cap hang
- Chay song song GPU -> Nhe hon Issac Sim
- Tu dong ket noi ROS2
- Co plugin ROS2 / de boc bang Python/C++
- Yeu cau khong qua cao, co the chay muot ngay ca voi 4Gb VRAM


### Genesis
- Da vat li tren GPU (vat ran, day cap/vat mem, chat long), chay cuc nhanh bang Python
- Tu dong ket noi qua ROS2, Python / UDP
- Yeu cau: GPU NVIDIA (CUDA) hoac AMD/Intel, nhe hon Issac Sim (4-6Gb VRAM)

### Chuyên dụng cho hàng không (UAV)
- Flightmare (Đồ họa đẹp, tốc độ cao)
- X-Plane / FlightGear (Mô phỏng khí động học thực tế)
- RotorTM (Mô phỏng UAV bầy đàn mang tải treo dây cáp)

## Nguyen li hoat dong
### RotorTM
- Su dung ket gop voi Rviz va Ros1 noetic
- Tao cac mo hinh drone va day cap bang file yaml
- Mo phong dong hoc + dieu khien bang cac node Ros1 bang Python

### MuJoCo
- Sử dụng thư viện tính toán vật lí viết bằng C/C++, được compile ra thư viện .o
- MuJoCo là một thư viện: Chương trình nằm trong vòng lặp chính, còn MuJoCo chỉ đóng vai trò như một hàm toán học. Mỗi chu kì thời gian, code đẩy lệnh điều khiển vào và gọi hàm mj_step() để MuJoCo tính ra trạng thái vật lí tiếp theo.




# Hướng dẫn sử dụng phần mềm mô phỏng
## RotorTM

<img width="1920" height="1080" alt="image" src="https://github.com/user-attachments/assets/64c4c634-00e2-49b3-98d7-bd1d5bd85dff" />


### Các lệnh khởi tạo môi trường docker mô phỏng

1) Khởi tạo docker

```bash
# Kiểm tra xem docker tồn tại chưa
groups

# Kiểm tra xem images rotortm đã tồn tại chưa
docker ps -a

# Nếu image chưa tồn tại thì build lại

# Khởi tạo môi trường docker
newgrp docker        # Phải chạy lại mỗi khi mở terminal mới

xhost +local:docker
docker start -ai rotortm_sim

```
2) Khởi tạo container chứa rotorTM

```bash
docker run -it --name rotortm_sim \
  --net=host \
  -e DISPLAY=$DISPLAY \
  -e QT_X11_NO_MITSHM=1 \
  -v /tmp/.X11-unix:/tmp/.X11-unix:rw \
  -v ~/rotortm_ws/src:/root/catkin_ws/src \
  --device /dev/dri \
  rotortm:noetic bash

```

3) Clone dự án RotorTM vào docker vừa tạo

```bash
cd src
git clone https://github.com/arplaboratory/RotorTM.git

cd ..

# Build RÓS
catkin_make

# Setup environment cho ROS chạy trong docker
source devel/setup.bash
```

4) Cấu hình tự động source ROS cho container
```bash
echo "source /opt/rós/noetic/setup.bash" >> ~/.bashrc
echo "source /root/catkin_ws/devel/setup.bash" >> ~/.bashrc
source ~/.bashrc
```

5) Bát đầu mô phỏng
```bash
# Tìm các file tự động chạy mô phỏng (launch)
find /root/catkin_ws/src/RotorTM -name "*.launch"

# Chạy thử 1 kịch bản
roslaunch <package_name> <file_name>.launch

# Tìm package ứng với file launch hoặc node
find /root/catkin_ws/src/RotorTM -name "package.xml" -exec -H "<name>" {} \;

```

6) Các lệnh sử dụng trong ROS
```bash
# Đăng nhập vào cùng container
docker exec -it rotortm_sim bash

# Xem các topic
rostopic list

# Xem trực tiếp số liệu của một topic
rostopic echo <topic_name>

```


## MuJoCo
<img width="1920" height="1080" alt="image" src="https://github.com/user-attachments/assets/2fceff1f-5476-41a1-afdd-2ba1990e63e9" />


---

# Sử dụng tích hợp ROS2 cho mô phỏng và chạy thực tế
## Các lệnh cơ bản cho ROS2

```bash
# Tạo package mới
# C++
ros2 pkg create --build-type ament_cmake <package_name> \ --dependencies rclcpp <add_package>

# Python
ros2 pkg create --build-type ament_python <

# Build package
colcon build --packages-select <package_name> --cmake-args -DCMAKE_BUILD_TYPE=Release    # Build package chỉ định
colcon build    # Build toàn bộ code
```


---

# Hướng dẫn sử dụng Jetson Nano

## Kết nối terminal thông qua laptop bằng UART/SSH

### UART

1) Windows
```bash
# Kiểm tra Port USB khả dụng
Get-CimInstance Win32_SerialPort

# Cài đặt putty để kết nối terminal
# Kiểm tra xem có putty chưa
where.exe putty
# Install
winget install PuTTY.PuTTY

# Khởi chạy PuTTY
putty.exe -serial COM4 -sercfg 115200,8,n,1,N
```

2) Ubuntu/MacOS
```bash
# Kiểm tra port
ls /dev/ttyACM*

# Kết nối thông qua screen
# Nếu chưa có thì install
sudo apt update
sudo apt install screen

# Kết nối
sudo screen /dev/ttyACM0 115200
```

3) Setup mạng và active ssh
```bash

```

## Chạy thử model AI nhận diện drone sử dụng YOLOv10 + TensorRT

### Kết quả thử nghiệm nhận diện 1 drone
![alt text](image.png)


---

# Server Mạng
| Port | Type |
| --- | --- |
| 22 | SSH |
| 80 | Web |
| 443 | HTTPS |
| 3306 | MySQL |
| 8080 | Jupyter |

1) Xem các kết nối hiện tại
```bash
sudo ss -tnp

//

sudo ss -antp # For tcp connection

//

sudo ss -uapn # For UDP connection
```

2) Xem các dịch vụ UDP/TCP đang lắng nghe
```bash
# For TCP
sudo ss -ltnp

# For UDP
sudo ss -lunp
```

3) Mở dịch vụ port udp trên ubuntu
```bash
nc -u -l 9999 # For port 9999
```
