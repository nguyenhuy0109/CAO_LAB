# Theory

## UAVs Dynamics model

$$
\left\{
    \begin{array}{lcl}
        m_i \ddot{p}_i(t) & = & -sat(F_i(t)) R(\Theta_i(t)) e_z + m_i g e_z + T_i(t) R(\Theta_L(t)) e_i(t) \\
        \dot{\Theta}_i(t) & = & \Gamma(\Theta_i(t)) \omega_i(t)\\
        J_i \dot{\omega}_i(t) + S(\omega_i(t))J_i \omega_i(t) & = & \tau_i(t)
    \end{array}
\right.
$$
where
$$
sat(F_i(t)) = \left\{
    \begin{array}{lc}
        F_{Mi} & , F_i(t) \geq F_{Mi} \\
        F_i(t) & , F_i(t) < F_{Mi}
    \end{array}
\right.
$$

and $r_i \in R^3$ is attachment point on the payload by the $i^{th}$ link, $ e_i(t) \in S^2$ is the unit direction vector from the $i^{th}$ UAV mass center towards the $i^{th}$ link attachment point.

---

We can estimate the position and attitude of the load by:
$$
\begin{equation}
    \hat{f}_{cable,i} = T_i q_i = m_i (\hat{\ddot{p}}_i -g) - \hat{p}_{pro,i} - \hat{d}_i
\end{equation}
$$
where $q_i = R(\Theta_L) e_i$ is the unit direction in the inertial frame.

From the above equation, we have:
$$
\begin{equation}
    \begin{array}{l}
        \hat{T}_i = || \hat{f}_{cable,i} || \\[5px]
        \hat{q}_i = \dfrac{\hat{f}_{cable,i}}{|| \hat{f}_{cable,i} ||}
    \end{array}
\end{equation}
$$

---

Denote
$$
\begin{array}{lc}
    \Psi(\Theta_i) & = \Gamma^{-1}(\Theta_i) \\
    \omega_i & = \Psi(\Theta_i) \dot{\Theta}_i
\end{array}
$$

The angular motion dynamics of the UAV can be rewritten as:
$$
\begin{array}{lcl}
    J_i^T J_i (\Psi(\Theta_i)\ddot{\Theta}_i + \dot{\Psi}(\Theta_i) \dot{\Theta}_i) + J_i^T S(\Psi(\Theta_i) \dot{\Theta}_i)J_i \Psi(\Theta_i) \dot{\Theta}_i = J_i^T \tau_i \\[5pt]
    M_i(\Theta_i) \ddot{\Theta}_i + C_i(\Theta_i, \dot{\Theta}_i) \dot{\Theta}_i = \Psi^T(\Theta_i) J_i^T \tau_i
\end{array} 
$$

## Load Dynamics model

$$
\left\{
    \begin{array}{lcl}
        m_L \ddot{p}_L(t) & = & m_L g e_z - \displaystyle \sum_{i=1}^N T_i(t) R(\Theta_L(t)) e_i(t) \\
        \dot{\Theta}_L(t) & = & \Gamma(\Theta_L(t)) \omega_L(t) \\
        J_L \dot{\omega}_L(t) + S(\omega_L(t)) J_L \omega_L(t) & = & \displaystyle \sum_{i=1}^N S(r_i)(-T_i(t) e_i(t))
    \end{array}
\right.
$$

Similarly:
$$
M_L(\Theta_i(t))\ddot{\Theta}_L(t) + C_L(\Theta_L(t), \dot{\Theta}_L(t)) \dot{\Theta}_L = \Psi^T(\Theta_L(t)) J_L^T \displaystyle \sum_{i=1}^N S(r_i)(-T_i(t) e_i(t))
$$

---
# Extended Model System

$$
\left\{
    \begin{array}{lcl}
        \dfrac{d}{dt} \eta_{i}(t) = J(\eta_i) v_i(t) \\[10pt]
        M(\eta_i) \dfrac{d}{dt} v_i(t) + C(v_i) v_i + D(v_i) v_i + g(\eta_i) = \tau_i + \Delta_i \left(\eta_i, v_i, \frac{d}{dt}v_i, t\right)
    \end{array}
\right.
$$

## Error system  constraints
$$
\begin{equation}
    -\underline{e}_{ij}(t) < e_{ij}(t) < \overline{e}_{ij}(t), \ \forall i \in {2, \dots, N}, j \in [x, y, \psi]
\end{equation}
$$
with $e_{xi} = x_i(t) - x_{di}(t), e_{yi} = y_i(t) - y_{di}(t), e_{\psi_i} = \psi_i(t) - \psi_{di}(t)$

where
$$
\left\{
    \begin{array}{rcl}
        \overline{e}_{ij}(t) = (\overline{e}_{ji,0} - \overline{e}_{ji, \infty}) \exp(-k_{ji}t) + \overline{e}_{ji, \infty} \\[10pt]
        \underline{e}_{ji}(t) = (\underline{e}_{ji, 0} - \underline{e}_{ji, \infty}) \exp(-k_{ji}t) + \underline{e}_{ji, \infty}
    \end{array}
\right.
$$
with  $\overline{e}_{ji,0}, \overline{e}_{ji, \infty}, k_{ji}, \underline{e}_{ji,0}$ and $\underline{e}_{ji, \infty}$ being positive parameters, and $\overline{e}_{ji, \infty} $ and $\underline{e}_{ji, \infty}$ being the limits of tracking errors satisfying that $\underline{e}_{ji, \infty} \leq \underline{e}_{ji, 0}$ and $\overline{e}_{ji, \infty} \leq \overline{e}_{ji, 0}$. Note that $\overline{e}_{ji, 0}$ and $\underline{e}_{ji, 0}$ are chosen to guarantee the collision-free condition as: $\sqrt{e_{xi}^2 + e_{yi}^2} = e_{zi} < (d_i - \underline{d}_i) \ \forall t \geq 0$, where $d_i, \underline{d}_i$ are the desired distance and safety distance, respectively.

Several additional variables:
$$
\begin{equation}
    \left\{
    \begin{array}{l}
        \gamma_{ji}(t) = \dfrac{\underline{e}_{ji}(t)}{\overline{e}_{ji}(t)} \\[10pt]
        z_{ji} = \dfrac{1}{2} \ln \left( \dfrac{\underline{e}_{ji} + e_{ji}}{\gamma_{ji}(\overline{e}_{ji} - e_{ji})} \right) \\[10pt]
        T_{ji}(z_{ji}) = \dfrac{e^{z_{ji}} - e^{-z_{ji}}}{e^{z_{ji}} + \gamma_{ji}^{-1} e^{-z_{ji}}}
    \end{array}
    \right.
\end{equation}
$$

and the modified tracking error model is achieved as:

$$
\begin{equation}
    \left\{
    \begin{array}{rcl}
        \frac{d}{dt} z_{xi} = p_{xi} \left( u_i cos \psi_i - v_i sin \psi_i - \frac{d}{dt} x_{di} \right) - q_{xi} \\[10pt]
        \frac{d}{dt} z_{yi} = p_{yi} \left( u_i sin \psi_i + v_i cos \psi_i - \frac{d}{dt} y_{di} \right) - q_{yi} \\[10pt]
        \frac{d}{dt} z_{\psi i} = p_{\psi i} \left( d_i - \frac{d}{dt} \psi_{di} \right) - q_{\psi i}
    \end{array}
    \right.
\end{equation}
$$

where
$$
\begin{array}{l}
    p_{ji} = \dfrac{1}{2} \left[ \dfrac{1}{\underline{e}_{ji} + e_{ji}} + \dfrac{1}{\overline{e}_{ji} - e_{ji}} \right] \\[10pt]
    q_{ji} = -\dfrac{1}{2} \left[ \dfrac{\underline{\dot{e}}_{ji}}{\underline{e}_{ji} + e_{ji}} - \dfrac{\overline{\dot{e}}_{ji}}{\overline{e}_{ji} - e_{ji}} - \dfrac{\dot{\gamma}_{ji}}{\gamma_{ji}} \right]
\end{array}
$$

Define $\tau_i = \hat{u}_i^{rl} + \tau_{di}$ and $z_{vi} = v_i - v_{di}$ then:

$$
\begin{equation}
    M(\eta_i)\dfrac{d}{dt} \underbrace{\left( v_i - v_{di} \right)}_{z_{vi}} + \left[C(z_{vi} + v_{di}) + D(z_{vi} + v_{di}) \right](z_{vi} + v_{di}) + [C(v_{di}) + D(v_{di})]v_{di} = \hat{u}_{i}^{rl} + \Delta_i(\eta_i, v_i, \dfrac{d}{dt}v_i, t)
\end{equation}
$$

Let $X_i =[z_{vi}^T, v_{di}^T]^T \in R^6$ is variable state:

$$
\dfrac{d}{dt} X_i = F(X_i) + G(X_i)(\hat{u}_i^{rl} + \Delta_i)
$$
with
$$
F(X_i) = \begin{bmatrix}
-M^{-1}(z_{vi} + v_{di}) + M^{-1}l(v_{di}) \\[10pt]
h_1(v_{di})
\end{bmatrix}
$$ 
and,
$$
G(X_i) = \begin{bmatrix}
-M^{-1} \\[10pt]
0
\end{bmatrix}
$$

$$
\begin{equation}
    
\end{equation}
$$

---

# Estimator Using Extended Kalman Filter

## Lí thuyết

EKF nhận tín hiệu điều khiển đã áp dụng và dữ liệu cảm biến, rồi xuất ra trạng thái ước lượng cùng ma trận đánh giá độ bất định của trạng thái đó.

$$
    x_k = f(x_{k-1}, u_{k-1}) + w_{k-1} \\
    y_k = h(x_k) + v_k
$$


Giả sử nhiễu có trung bình bằng không, không tương quan với nhau:
$$
    Q_{k-1} = E[w_{k-1} w_{k-1}^T] \\
    R_k = E[v_k v_k^T]
$$

Input và output

Đại lượng | Nhóm
|---|---|
$u_{k-1}, y_k $ | Input mới mỗi chu kì
$ x_{k-1}^+ , P_{k-1}^+ $ | Bộ nhớ từ chu kì trước
$f, h, Q, R$, thời gian lấy mẫu và cách tính Jacobian | Thông tin phải cung cấp khi thiết kế
$\hat{x}_0^+, P_0^+$ | Giá trị khởi tạo
$\hat{x}_k^+$ : trạng thái đã hiệu chỉnh | Output chính
$P_k^+$ : hiệp phương sai sai số ước lượng | Output đi kèm

## Thuật toán
### 1) Dự đoán trạng thái và độ bất định

Từ trạng thái ước lượng trước đó:
$$
    \begin{equation}
        \hat{x}_k^- = f(\hat{x}_{k-1}^+, u_{k-1})
    \end{equation}
$$

Tính Jacobian của mô hình:
$$
    \begin{equation}
        \left. F_{k-1} = \dfrac{\partial f}{\partial x} \right|_{x=\hat{x}_{k-1}^+,\,u=u_{k-1}}
    \end{equation}
$$

Dự đoán hiệp phương sai:
$$
    \begin{equation}
        P_k^- = F_{k-1} P_{k-1}^+ F_{k-1}^T + Q_{k-1}
    \end{equation}
$$

### 2) Tính chênh lệch phép đo và Kalman gain
Phép đo mà mô hình dự kiến nhận được:
$$
    \begin{equation}
        \hat{y}_k = h(\hat{x}_k^-)
    \end{equation}
$$

Tính Jacobian của hàm đo:
$$
    \begin{equation}
        H_k = \left. \dfrac{\partial h}{\partial x} \right|_{x=\hat{x}_k^-}
    \end{equation}
$$

Hiệp phương sai của chênh lệch phép đo:
$$
    \begin{equation}
        S_k = H_k P_k^- H_k^T + R_k
    \end{equation}
$$

Kalman gain:
$$
    \begin{equation}
        K_k = P_k^- H_k^T S_k^{-1}
    \end{equation}
$$

### 3) Hiệu chỉnh và lưu kết quả
Trạng thái ước lượng cuối chu kì:
$$
    \begin{equation}
        \hat{x}_k^+ = \hat{x}_k^- + K_k r_k
    \end{equation}
$$

Hiệp phương sai sau hiệu chỉnh:
$$
    \begin{equation}
        P_k^+ = (I - K_k H_k) P_k^-
    \end{equation}
$$