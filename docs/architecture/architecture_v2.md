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

### 1.1. Sơ đồ kiến trúc v2 (hình ảnh)

![Architecture Diagram v2](./architecture_v2.png)

> **Ghi chú:** Sơ đồ v2 do TV1 vẽ lại từ kiến trúc thực tế đã triển khai trong Tuần 3, gồm 3 phần: (1) luồng Rotation tự động 7 ngày với Lambda trong Private Subnet và VPC Interface Endpoint; (2) luồng ứng dụng Flask trên EC2 đọc secret có cache, xử lý lỗi MySQL `1045` bằng backoff + cache invalidation; (3) hai tầng giám sát CloudWatch (Rotation Monitoring của TV1 và Application Monitoring của TV2).

### 1.2. Sơ đồ luồng dữ liệu chi tiết (Mermaid)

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

---

## 3. Luồng Rotation Tự động & Giám sát CloudWatch Rotation (Thành viên 1)

### 3.1. Kết quả theo dõi Rotation tự động theo lịch 7 ngày (tài khoản `0438-4072-4239`, `us-east-1`)

| Thời điểm (giờ VN, UTC+7) | Sự kiện thực tế | Kết quả / Minh chứng |
| :--- | :--- | :--- |
| 17/12/2026 14:41:56 | Kiểm thử rotation thủ công Tuần 2 | Thành công; `AWSCURRENT` = `9bb29f9a…`, `AWSPREVIOUS` = `ba4fd378…` |
| 24/12/2026 10:08:11 → 10:14:56 (03:08 → 03:14 UTC) | **Lịch rotation tự động 7 ngày** kích hoạt Lambda 5 lần (lần lượt 10:08:11, 10:09:52, 10:11:34, 10:13:15, 10:14:56) | Cả 5 lần đều **thất bại ở bước `createSecret`** vì Lambda gọi `secretsmanager:DescribeSecret` bị SCP `p-1yba087n` từ chối (`explicit deny`) khi phiên Learner Lab không còn ở trạng thái hoạt động; CloudTrail ghi `RotationFailed`, `LastRotatedDate` chưa đổi |
| 25/12/2026 07:37:57 | Gọi `RotateSecret` sau khi bật lại Learner Lab | Secrets Manager trả `InvalidRequestException: A previous rotation isn't complete. That rotation will be reattempted.` |
| 25/12/2026 07:38:37 → 07:38:38 (00:38:37 → 00:38:38 UTC) | Secrets Manager **thử lại rotation đang dở** và chạy đủ 4 bước `createSecret → setSecret → testSecret → finishSecret` | **Thành công**: `LastRotatedDate = 2026-12-25 07:38:38.716 +07:00`; `AWSCURRENT` = `66b95630-1419-4079-86c7-9c35e6da38e8`; `AWSPREVIOUS` = `9bb29f9a-0535-416f-9825-67d0824307b4`; không còn version mang nhãn `AWSPENDING` |
| 25/12/2026 07:38:38 | `NextRotationDate` được lên lịch lại | `2027-01-02 06:59:59 +07:00` (7 ngày, cửa sổ 06:59–07:59 VN) |

> **Bài học vận hành:** Lịch rotation của Secrets Manager vẫn kích hoạt khi RDS đang Stop hoặc phiên Lab đã hết hạn, nhưng Lambda sẽ không gọi được Secrets Manager do SCP của Learner Lab và mật khẩu không đổi. Cần bật lại Learner Lab/RDS trước cửa sổ rotation (06:59–07:59 giờ VN) và theo dõi CloudTrail/CloudWatch; nếu rotation dở dang, Secrets Manager sẽ tự retry khi Lab hoạt động trở lại.

### 3.2. CloudWatch Rotation Monitoring (`infra/rotation-monitoring.yaml`, stack `pwrot-rotation-monitoring`)

```text
CloudWatch Log Group: /aws/lambda/lambda-rotation-mysql
        │  FilterPattern: ?ERROR ?Error ?Exception ?Traceback ?"Task timed out" ?"Access denied" ?"AccessDenied" ?"not authorized"
        ▼
Metric Filter: pwrot-rotation-error-filter → Namespace PasswordRotation / Metric RotationErrors (Sum, 1 cho mỗi dòng lỗi)
        ▼
Alarm: pwrot-rotation-error-alarm → Sum >= 1 trong 60 giây, 1 datapoint, TreatMissingData = notBreaching
        ▼
SNS Topic: pwrot-rotation-alerts → Email subscription (AlarmActions + OKActions)
```

| Tài nguyên CloudFormation | Tên / tham số | Vai trò |
| :--- | :--- | :--- |
| `AWS::Logs::MetricFilter` | `pwrot-rotation-error-filter` trên `/aws/lambda/lambda-rotation-mysql` | Chuyển các dòng log lỗi của Lambda rotation thành metric `PasswordRotation/RotationErrors` |
| `AWS::CloudWatch::Alarm` | `pwrot-rotation-error-alarm` | Báo động khi có ≥ 1 lỗi rotation trong 1 phút; tự về `OK` nhờ `TreatMissingData: notBreaching` |
| `AWS::SNS::Topic` + `AWS::SNS::Subscription` | `pwrot-rotation-alerts` → email `24110333@student.hcmute.edu.vn` | Gửi thông báo khi Alarm vào `ALARM` và khi trở lại `OK` (subscription đang chờ người nhận bấm **Confirm subscription**) |
| Outputs | `RotationErrorAlarmName`, `RotationErrorMetricName`, `RotationMetricNamespace`, `RotationAlertTopicArn`, `MonitoredLogGroupName` | Phục vụ kiểm chứng và vận hành |

### 3.3. Kiểm chứng cảnh báo bằng log lỗi giả lập (`scripts/test_rotation_alarm.py`)

- Script ghi các dòng `[ERROR] simulated rotation failure for CloudWatch alarm test` vào log stream riêng `manual-alarm-test` của log group `/aws/lambda/lambda-rotation-mysql` (không tác động secret, RDS hay Lambda). Đã chạy kiểm chứng **2 lần** trong ngày 25/12/2026:

| Lần chạy | Thời điểm ghi log (VN) | Alarm chuyển trạng thái | Kết quả script |
| :--- | :--- | :--- | :--- |
| Lần 1 | 07:41:20 | `INSUFFICIENT_DATA → ALARM` lúc **07:42:15**; `ALARM → OK` lúc **07:48:15** | Script dừng do `TimeoutError` khi chờ `OK` (thời gian chờ cũ 300 giây; CloudWatch mất ~6 phút để clear) — đã tăng timeout chờ `OK` lên `--wait + 240` giây |
| Lần 2 (sau khi sửa timeout) | 08:31:31 | `OK → ALARM` lúc **08:32:15**; `ALARM → OK` lúc **08:38:15** | **PASS hoàn toàn** (`[ok] alarm fired...`, `[ok] alarm returned to OK...`) |

- Metric `PasswordRotation/RotationErrors` nhận datapoint `Sum = 1.0` tại 07:41 (lần 1) và 08:31 (lần 2). Alarm `pwrot-rotation-error-alarm` có 4 lần chuyển trạng thái trong ngày 25/12.
- Lịch sử hành động (`Action`) của Alarm ghi nhận **SNS `pwrot-rotation-alerts` được thực thi thành công** cho cả 4 lần chuyển trạng thái `ALARM`/`OK`. Subscription email hiện ở trạng thái `PendingConfirmation` (cần người nhận bấm **Confirm subscription** để nhận email thực tế).
- Minh chứng: `evidence/w3/metric_filter.png`, `alarm_state_alarm.png`, `alarm_state_ok.png`, `alarm_list_ok.png`, `sns_subscription.png`.

---

## 4. Tổng hợp hạ tầng triển khai & kiểm soát chi phí

| Nhóm | Stack / tài nguyên | Trạng thái cuối Tuần 3 |
| :--- | :--- | :--- |
| Mạng & CSDL (Tuần 1) | `stack-password-rotation-w1`: VPC, Public/Private Subnets, IGW, Security Group, RDS MySQL `rds-mysql-password-rotation`, Secret `rds-db-credentials-app` | RDS **Stopped** sau khi hoàn tất kiểm thử; secret vẫn giữ nguyên (không xóa) |
| Rotation (Tuần 2) | `pwrot-rotation-network` (SG + `vpce-secretsmanager`), `pwrot-app-ec2` (EC2 `i-05129520536239757`), Lambda `lambda-rotation-mysql` + `RotationSchedule` 7 ngày | EC2 **Stopped**; Lambda, VPC Endpoint và Secret Rotation vẫn giữ nguyên |
| Giám sát Rotation (Tuần 3 – TV1) | `pwrot-rotation-monitoring`: Metric Filter `pwrot-rotation-error-filter`, Alarm `pwrot-rotation-error-alarm`, SNS `pwrot-rotation-alerts` | `CREATE_COMPLETE`; Alarm đã test `ALARM → OK` |
| Giám sát Ứng dụng (Tuần 3 – TV2) | `pwrot-app-monitoring`: Log Group `/aws/ec2/password-rotation-app`, 2 Metric Filter, Alarm `pwrot-app-mysql-1045-exhausted` | Triển khai trên tài khoản TV2 `2249-8152-2404`; đã test `ALARM` |
| Kiểm soát chi phí | Stop RDS + Stop EC2 khi không thực hành; chỉ giữ Lambda, Metric Filter, Alarm, SNS (chi phí gần như bằng 0) | RDS `rds-mysql-password-rotation` = **Stopped**, EC2 `i-05129520536239757` = **Stopped** lúc 08:55–08:57 ngày 25/12/2026 (`evidence/w3/resources_stopped.png`, `evidence/w3/ec2_stopped.png`, `evidence/w3/cost_review.png`) |

### 4.1. Số liệu rà soát chi phí (Cost Explorer API, tài khoản `0438-4072-4239`)

- **Tổng chi phí tháng 12/2026 (01/12 → 25/12, ước tính):** **$37.60** (dự báo cuối tháng theo Console Home: **$43.09**).
- **Phân bổ theo dịch vụ (tháng 12):** Amazon RDS $33.74; Amazon VPC $3.51 (chủ yếu là VPC Interface Endpoint `vpce-secretsmanager` chạy liên tục ~$0.01/giờ); AWS Secrets Manager $0.17; EC2 – Other $0.15; EC2 – Compute $0.02; CloudWatch, Lambda, SNS, KMS, CloudFormation, S3 đều ~$0.00.
- **Tuần 3 (19/12 → 25/12):** khoảng **$3.94**, trong đó 19–23/12 mỗi ngày ~$0.58 (VPC $0.48, RDS storage $0.07, EC2-Other $0.02, Secrets Manager $0.01); ngày 24/12 ~$1.04 (RDS $0.76 do DB chạy trong lúc rotation tự động, VPC $0.26); ngày 25/12 chưa ghi nhận chi phí tại thời điểm rà soát.
- **Hành động tiết giảm:** đã Stop RDS và EC2 lúc 08:49 ngày 25/12/2026 (xác nhận `stopped` lúc 08:55–08:57). RDS đã Stop vẫn tính chi phí storage (~$0.07/ngày); VPC Interface Endpoint vẫn tính ~$0.01/giờ nếu còn tồn tại. Không xóa Secret, Lambda hay CloudFormation stack để giữ kết quả kiểm thử.
- **Lưu ý quyền truy cập:** trang Billing → Bills trên console trả về “You need permissions” với tài khoản Learner Lab; số liệu chi tiết được lấy bằng Cost Explorer API (`ce.get_cost_and_usage`) và đối chiếu widget “Cost and usage” trên AWS Console Home (`evidence/w3/cost_review.png`).
