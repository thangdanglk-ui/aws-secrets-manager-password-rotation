# Thiết kế Kiến trúc Hệ thống v2 (Architecture Design v2)

> **Dự án:** Automated Database Password Rotation with Secrets Manager (Group: Databases)  
> **Thành viên 1:** Trần Đăng Thắng – MSSV: `24110333` (Hạ tầng AWS, Rotation tự động, CloudWatch Rotation & Sơ đồ v2)  
> **Thành viên 2:** Nguyễn Công Vinh – MSSV: `24110384` (Ứng dụng Caching, Xử lý lỗi `1045` & CloudWatch Application Monitoring)  
> **Môn học:** Điện toán đám mây (Đợt 2 – HK1 2026-2027) – GVHD: TS. Huỳnh Xuân Phụng  

---

## 1. Tổng quan Kiến trúc Hệ thống v2

So với phiên bản v1 ở Tuần 1, **Kiến trúc v2 (Tuần 3)** hoàn thiện toàn bộ chu trình vận hành thực tế trên AWS (`us-east-1`):
1. **Kết nối nội bộ cho Lambda Rotation qua VPC Interface Endpoint (`vpce-secretsmanager`):** Cho phép hàm `lambda-rotation-mysql` đặt trong Private Subnets (`10.0.2.0/24`, `10.0.3.0/24`) gọi API AWS Secrets Manager qua Private DNS mà không cần NAT Gateway.
2. **Xoay vòng mật khẩu tự động theo lịch 7 ngày (4 bước chuẩn AWS):** `createSecret -> setSecret -> testSecret -> finishSecret` (kèm cơ chế tự gỡ nhãn `AWSPENDING` sau khi promote `AWSCURRENT`).
3. **Luồng tự phục hồi phía Ứng dụng (`Zero-Downtime Cache Invalidation`):** Ứng dụng Flask trên EC2 (`LabInstanceProfile`) đọc secret qua `aws-secretsmanager-caching`, tự động bắt lỗi MySQL `1045`, chờ exponential backoff, xóa cache để nạp `AWSCURRENT` mới và thử lại kết nối trong giới hạn `max_attempts`.
4. **Giám sát và Cảnh báo 2 tầng trên Amazon CloudWatch:**
   - **Tầng Rotation (`infra/rotation-monitoring.yaml`):** Theo dõi `/aws/lambda/lambda-rotation-mysql`, phát cảnh báo khi quá trình xoay vòng gặp lỗi.
   - **Tầng Ứng dụng (`infra/app-monitoring.yaml`):** Theo dõi `/aws/ec2/password-rotation-app`, lọc sự kiện có cấu trúc `APP_MYSQL_1045_RETRY` và kích hoạt CloudWatch Alarm (`pwrot-app-mysql-1045-exhausted`) khi xuất hiện `APP_MYSQL_1045_EXHAUSTED`.

```mermaid
flowchart TD
    subgraph Client["Tầng Người dùng / Kiểm thử E2E"]
        User["HTTP Client / test_e2e_endpoints.py"]
    end

    subgraph AWSCloud["AWS Cloud (Region: us-east-1)"]
        subgraph VPC["Amazon VPC (10.0.0.0/16)"]
            subgraph PublicSubnet["Public Subnet (10.0.1.0/24)"]
                AppServer["Amazon EC2 (t3.micro)<br/>Flask App + SecretCacheManager<br/>IAM: LabInstanceProfile"]
            end

            subgraph PrivateSubnets["Private Subnets (10.0.2.0/24 & 10.0.3.0/24)"]
                RDS["Amazon RDS MySQL 8.0 (db.t3.micro)<br/>SG: sg-rds-mysql-internal (3306 VPC)"]
                LambdaRot["AWS Lambda: lambda-rotation-mysql<br/>4-Step Rotation (IAM: LabRole)"]
                VPCE["VPC Interface Endpoint<br/>vpce-secretsmanager (443 Private DNS)"]
            end
        end

        subgraph Security["Security & Secrets Layer"]
            SM["AWS Secrets Manager<br/>rds-db-credentials-app (7-day Schedule)"]
            KMS["AWS KMS (aws/secretsmanager)"]
        end

        subgraph Monitoring["Observability & Alerting Layer"]
            CWLambda["CloudWatch Log Group<br/>/aws/lambda/lambda-rotation-mysql"]
            CWApp["CloudWatch Log Group<br/>/aws/ec2/password-rotation-app"]
            Alarms["CloudWatch Metric Filters & Alarms<br/>(Rotation Error Alarm + App 1045 Exhausted Alarm)"]
        end
    end

    User -->|"HTTP (:8080) /health, /db-check, /items"| AppServer
    AppServer -->|"1. Cache Miss / Refresh AWSCURRENT"| SM
    AppServer -->|"2. PyMySQL (Port 3306)"| RDS
    SM <-->|"Encrypt / Decrypt"| KMS
    SM -->|"3. Trigger 7-day Schedule"| LambdaRot
    LambdaRot <-->|"4. Describe/Get/Put/UpdateStage via 443"| VPCE
    VPCE <--> SM
    LambdaRot -->|"5. ALTER USER & Test Login (3306)"| RDS
    LambdaRot -.->|"4-Step Logs"| CWLambda
    AppServer -.->|"Structured 1045 Events"| CWApp
    CWLambda -.-> Alarms
    CWApp -.-> Alarms
```

---

## 2. Chi tiết Luồng Ứng dụng: Cache → DB → Xử lý lỗi `1045` → Invalidate → Retry & CloudWatch

### 2.1. Sơ đồ tuần tự xử lý Request khi Mật khẩu vừa Xoay vòng

```mermaid
sequenceDiagram
    autonumber
    participant C as HTTP Client
    participant A as Flask App (app.py)
    participant D as DatabaseClient (db.py)
    participant S as SecretCacheManager (aws-secretsmanager-caching)
    participant SM as AWS Secrets Manager
    participant DB as Amazon RDS MySQL
    participant CW as CloudWatch Logs (/aws/ec2/password-rotation-app)

    C->>A: GET /items (hoặc /db-check, POST /items...)
    A->>D: execute_with_retry(operation)
    D->>S: get_secret() [Attempt 1/max_attempts]
    S-->>D: Trả về credentials từ RAM Cache (mật khẩu cũ trước khi rotate)
    D->>DB: Mở kết nối PyMySQL (port 3306)
    DB-->>D: OperationalError(1045, "Access denied")

    Note over D,CW: Phát hiện lỗi 1045 & còn lượt retry (attempt < max_attempts)
    D->>CW: Emit [APP_MYSQL_1045_RETRY] (JSON có cấu trúc, không chứa password)
    D->>D: Chờ Exponential Backoff (backoff_seconds * 2^attempt)
    D->>S: invalidate() -> cache.refresh_secret_now()
    S->>SM: DescribeSecret + GetSecretValue (AWSCURRENT mới)
    SM-->>S: Trả về SecretString (mật khẩu mới sau rotation)
    S-->>D: Cập nhật RAM Cache

    D->>S: get_secret() [Attempt 2/max_attempts]
    S-->>D: Credentials mới (AWSCURRENT)
    D->>DB: Mở kết nối PyMySQL với mật khẩu mới
    DB-->>D: Kết nối & thực thi SQL thành công
    D-->>A: Kết quả truy vấn
    A-->>C: HTTP 200 / 201 JSON (0 giây downtime)
```

### 2.2. Xử lý Tình huống Hết lượt Retry (`1045` kéo dài) & Giám sát CloudWatch
Trong trường hợp lỗi xác thực kéo dài bất thường (ví dụ mật khẩu trong Secret bị lệch so với RDS):
1. **Giới hạn vòng lặp (`DB_RETRY_MAX_ATTEMPTS`, mặc định `2`):** Sau khi thử hết số lần cho phép với exponential backoff (`0.5s`, `1.0s`, ...), `DatabaseClient` dừng ngay thay vì lặp vô hạn gây treo worker.
2. **Phát sự kiện cảnh báo có cấu trúc:** `CloudWatchStructuredLogger` (`src/cloudwatch_logger.py`) ghi nhận dòng log chuẩn hóa:
   ```text
   [APP_MYSQL_1045_EXHAUSTED] {"error_code": 1045, "event": "APP_MYSQL_1045_EXHAUSTED", "max_attempts": 2, "secret_name": "rds-db-credentials-app", "timestamp": ...}
   ```
3. **Phản hồi nhanh cho Client:** Tầng Flask (`src/app.py`) bắt ngoại lệ và trả về ngay `HTTP 500` JSON (`{"status": "error", "error": "..."}`), đảm bảo **không treo HTTP request**.
4. **Kích hoạt Cảnh báo CloudWatch (`infra/app-monitoring.yaml`):**
   - Metric Filter `AppMysql1045RetryFilter` đếm chỉ số `AppMysql1045RetryCount` (theo dõi tần suất ứng dụng tự phục hồi sau các kỳ rotation).
   - Metric Filter `AppMysql1045ExhaustedFilter` đếm chỉ số `AppMysql1045ExhaustedCount`; khi `Sum >= 1` trong chu kỳ `60 giây`, **CloudWatch Alarm `pwrot-app-mysql-1045-exhausted`** lập tức chuyển sang trạng thái **`ALARM`** (và tự động trở về **`OK`** khi hết lỗi nhờ `TreatMissingData: notBreaching`).

### 2.3. Tổng hợp 5 Nhóm Endpoint của Ứng dụng Flask (`src/app.py`)

| Nhóm | Method & Path | Chức năng | Kiểm thử E2E (`test_e2e_endpoints.py`) |
| :---: | :--- | :--- | :--- |
| **1** | `GET /health` | Kiểm tra trạng thái tiến trình Flask và thống kê cache (`cache_valid`, `total_reads`, `refreshes`) | Xác nhận `HTTP 200`, không lộ mật khẩu trong JSON |
| **2** | `POST /init-db` | Khởi tạo bảng mẫu `items` trên RDS MySQL (`CREATE TABLE IF NOT EXISTS`) | Xác nhận `HTTP 200` (`status: initialized`) |
| **3** | `GET /db-check` | Thực thi `SELECT 1 AS ok, VERSION()` kiểm tra kết nối sống tới RDS qua cached secret | Xác nhận `HTTP 200` (`db.ok == 1`) |
| **4** | `POST /cache/invalidate` | Chủ động xóa & nạp lại `AWSCURRENT` từ Secrets Manager vào `SecretCache` | Xác nhận `HTTP 200`, bộ đếm `refreshes` tăng |
| **5** | `GET/POST/PUT/DELETE /items` | Chu trình CRUD đầy đủ trên bảng `items` (kèm kiểm tra `400` khi thiếu `name` và `404` sau khi xóa) | Xác nhận `201 -> 200 -> 200 -> 200 -> 404` |
