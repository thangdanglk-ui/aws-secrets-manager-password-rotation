# Nghiên cứu Cơ chế Secret Caching trên Ứng dụng & Quy chuẩn `LabRole`

> **Dự án:** Automated Database Password Rotation with Secrets Manager (Group: Databases)  
> **Thực hiện:** Nguyễn Công Vinh – MSSV: `24110384` (Thành viên 2)  
> **Môn học:** Điện toán đám mây (Đợt 2 – HK1 2026-2027) – GVHD: TS. Huỳnh Xuân Phụng  

---

## 1. Nghiên cứu cơ chế Secret Caching trên ứng dụng

### 1.1. Vấn đề khi không sử dụng Caching
Nếu ứng dụng web trên Amazon EC2 gọi trực tiếp API `secretsmanager:GetSecretValue` ở mỗi HTTP request hoặc mỗi lần mở kết nối MySQL:
* **Tăng độ trễ (Latency):** Mỗi lần gọi API qua mạng tới AWS Secrets Manager tốn thêm ~20–100 ms.
* **Tăng chi phí (Cost):** Secrets Manager tính phí theo số lượng API call (`$0.05 / 10,000 API calls`). Khi lưu lượng truy cập cao, chi phí gọi API liên tục sẽ tăng nhanh.
* **Nguy cơ chạm ngưỡng giới hạn (Throttling):** Có thể gặp lỗi `ThrottlingException` khi số lượng request đồng thời lớn.

### 1.2. Cơ chế Client-Side Caching & Xử lý khi Password Rotation (Zero-Downtime)
Để giải quyết các vấn đề trên nhưng vẫn đảm bảo ứng dụng cập nhật kịp thời khi Lambda xoay vòng mật khẩu, hệ thống áp dụng cơ chế **Caching kết hợp làm mới chủ động khi lỗi xác thực (TTL + Refresh-on-Auth-Error)**:

1. **In-Memory Cache theo TTL (Time-To-Live):**
   * Có thể sử dụng thư viện chính thức `aws-secretsmanager-caching` (Python `SecretCache`) hoặc bộ nhớ đệm in-memory có TTL (ví dụ: `cache_ttl = 300` giây / 5 phút).
   * Trong thời gian TTL còn hiệu lực, ứng dụng đọc thông tin đăng nhập (`username`, `password`, `host`, `port`, `dbname`) trực tiếp từ RAM mà không gọi ra Secrets Manager.
2. **Làm mới tức thì khi Rotation xảy ra (Cache Invalidation on Auth Failure):**
   * Khi AWS Lambda thực hiện xoay vòng mật khẩu trên Amazon RDS MySQL và cập nhật phiên bản `AWSCURRENT` mới trên Secrets Manager, bản sao trong cache của EC2 có thể vẫn giữ mật khẩu cũ cho đến khi hết TTL.
   * Khi ứng dụng dùng mật khẩu cũ trong cache để kết nối RDS và nhận mã lỗi xác thực MySQL (`1045 - Access denied for user`), ứng dụng **chủ động xóa (invalidate) cache**, gọi `GetSecretValue` để lấy mật khẩu `AWSCURRENT` mới nhất từ Secrets Manager, lưu lại vào cache và **thử kết nối lại (retry)** ngay trong request đó.
   * Nhờ cơ chế này, quá trình xoay vòng mật khẩu diễn ra với **0 giây downtime**.

```mermaid
flowchart TD
    A["Ứng dụng nhận Request cần truy vấn DB"] --> B{"Secret có trong Cache<br/>và còn hạn TTL?"}
    B -- "Có (Cache Hit)" --> C["Lấy credentials từ RAM"]
    B -- "Không / Hết hạn (Cache Miss)" --> D["Gọi Secrets Manager: GetSecretValue"]
    D --> E["Lưu Secret vào Cache + đặt TTL"]
    E --> C
    C --> F["Kết nối Amazon RDS MySQL (Port 3306)"]
    F --> G{"Kết nối thành công?"}
    G -- "Thành công" --> H["Thực thi truy vấn & trả kết quả"]
    G -- "Lỗi 1045 Access Denied<br/>(Do vừa Rotate)" --> I["Xóa Cache hiện tại (Invalidate)"]
    I --> J["Gọi lại GetSecretValue lấy AWSCURRENT mới"]
    J --> K["Cập nhật Cache & Retry kết nối DB"]
    K --> H
```

---

## 2. Quy chuẩn sử dụng `LabRole` và `LabInstanceProfile` trong AWS Academy Learner Lab

### 2.1. Giới hạn của môi trường AWS Academy Learner Lab
Trong môi trường **AWS Academy Learner Lab** (Region `us-east-1`, ngân sách giới hạn `$100`):
* Sinh viên **không có quyền tạo IAM Role hoặc IAM Policy mới** (`iam:CreateRole`, `iam:AttachRolePolicy` bị từ chối bởi SCP/Permissions Boundary của hệ thống Lab).
* Toàn bộ tài nguyên cần quyền truy cập dịch vụ AWS phải sử dụng các định danh IAM được cấp sẵn: **`LabRole`** và **`LabInstanceProfile`**.

### 2.2. Quy chuẩn áp dụng cho từng thành phần trong hệ thống

| Thành phần | Định danh IAM sử dụng | Cách thức hoạt động & Mục đích |
| :--- | :--- | :--- |
| **Amazon EC2** (`AppServer`) | `LabInstanceProfile` | Gắn Instance Profile cho EC2 khi khởi tạo. Ứng dụng sử dụng AWS SDK (`boto3`) tự động lấy temporary credentials qua EC2 Instance Metadata Service (IMDSv2) để gọi `secretsmanager:GetSecretValue` và gửi logs tới CloudWatch **mà không cần lưu Access Key / Secret Key** trong mã nguồn hay biến môi trường. |
| **AWS Lambda** (`LambdaRotation`) | `LabRole` | Gán làm Execution Role cho hàm Lambda Rotation. Cung cấp quyền đọc/cập nhật secret (`AWSPENDING` -> `AWSCURRENT`) trên Secrets Manager, giải mã/mã hóa qua KMS, quản lý network interface (ENI) trong VPC và ghi log ra Amazon CloudWatch Logs. |

### 2.3. Nguyên tắc bảo mật bắt buộc tuân thủ
1. **Không hard-code thông tin nhạy cảm:** Tuyệt đối không lưu `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` hay mật khẩu RDS trong `src/`, file `.env` đẩy lên Git hoặc CloudFormation template.
2. **Đặt đúng phạm vi mạng:** EC2 nằm ở Public Subnet để nhận lưu lượng HTTP; RDS và Lambda Rotation đặt trong Private Subnets thuộc cùng VPC (`10.0.0.0/16`) và chỉ mở cổng `3306` nội bộ VPC.
3. **Gắn thẻ tài nguyên (Tagging):** Mọi tài nguyên triển khai phải tuân thủ Tagging Plan (`Project=PasswordRotation`, `Owner`, `Environment=Dev`) để kiểm soát ngân sách `$100`.
