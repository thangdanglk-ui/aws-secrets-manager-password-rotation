# Automated Database Password Rotation with Secrets Manager

> **Đồ án môn học:** Điện toán đám mây (Cloud Computing đợt 2) – HK1 2026-2027  
> **Giảng viên hướng dẫn:** TS. Huỳnh Xuân Phụng  
> **Nhóm thực hiện (2 thành viên):**  
> - **Thành viên 1:** Trần Đăng Thắng – MSSV: `24110333` (`thangdanglk-ui`) — Hạ tầng AWS, KMS & Lambda Rotation  
> - **Thành viên 2:** Nguyễn Công Vinh — MSSV: `24110384` — Ứng dụng (Caching), CloudWatch & Kiểm thử  
> **Môi trường triển khai:** AWS Academy Learner Lab (`us-east-1`, IAM: `LabRole` & `LabInstanceProfile`)  

---

## 1. Giới thiệu tổng quan đề tài

Trong các hệ thống ứng dụng truyền thống, thông tin đăng nhập cơ sở dữ liệu (Database Credentials) thường bị lưu cứng (*hard-coded*) vào tệp cấu hình hoặc mã nguồn. Điều này tiềm ẩn nguy cơ bảo mật nghiêm trọng khi lộ mã nguồn và gây khó khăn cho việc định kỳ thay đổi mật khẩu do sợ làm gián đoạn ứng dụng.

Đề tài **Automated Database Password Rotation with Secrets Manager** xây dựng giải pháp toàn diện:
* Quản lý tập trung và mã hóa thông tin kết nối CSDL (Amazon RDS MySQL) bằng **AWS Secrets Manager** và **AWS KMS**.
* Tự động hóa chu kỳ đổi mật khẩu định kỳ nhờ **Lambda rotation template** đặt trong cùng VPC với RDS (sử dụng quyền `LabRole`).
* Xây dựng ứng dụng Python/Node.js trên **Amazon EC2** (`LabInstanceProfile`) đọc secret động **có cơ chế caching** và tự động làm mới cache khi mật khẩu xoay vòng, đảm bảo hệ thống hoạt động bình thường với **0 giây downtime**.

---

## 2. Kế hoạch gắn thẻ tài nguyên (Tagging Plan)

Tuân thủ quy định quản lý chi phí và giám sát tài nguyên của AWS Learner Lab, toàn bộ tài nguyên tạo ra trong đồ án bắt buộc phải được gắn các thẻ (Tags) sau:

| Tên thẻ (Tag Key) | Giá trị (Tag Value) | Mục đích sử dụng |
| :--- | :--- | :--- |
| `Project` | `PasswordRotation` | Phân loại và lọc chi phí trong AWS Cost Explorer |
| `Owner` | `TranDangThang-24110333` | Định danh quyền sở hữu của sinh viên |
| `Environment` | `Dev` | Xác định môi trường phát triển và kiểm thử |
| `ManagedBy` | `CloudFormation` | Đánh dấu tài nguyên được quản lý bởi IaC |

Ghi chú: template Tuần 1 đã gắn 3 thẻ `Project`, `Owner`, `Environment`; thẻ `ManagedBy` sẽ được bổ sung khi chuẩn hóa IaC.

---

## 3. Cấu trúc thư mục dự án

```text
aws-secrets-manager-password-rotation/
├── docs/
│   ├── architecture/
│   │   ├── architecture_diagram_v1.md     # Sơ đồ kiến trúc v1 & giải trình dịch vụ (Tuần 1)
│   │   ├── architecture_diagram_v1.png    # Hình ảnh sơ đồ kiến trúc v1
│   │   ├── architecture_v2.md             # Thiết kế kiến trúc v2: Rotation tự động, Cache Retry & CloudWatch (Tuần 3)
│   │   ├── architecture_v2.png            # Hình ảnh sơ đồ kiến trúc v2 (Tuần 3)
│   │   └── architecture_final.png         # Sơ đồ kiến trúc cuối cùng (Tuần 4: bổ sung Dashboard, SG hardening, NextRotationDate 06/01/2027)
│   ├── research/
│   │   └── secret_caching_and_labrole.md  # Nghiên cứu Secret Caching & quy chuẩn LabRole
│   ├── runbooks/
│   │   ├── week2_tv1_runbook.md           # Hướng dẫn triển khai Tuần 2 (EC2, Lambda rotation)
│   │   ├── week3_tv1_runbook.md           # Hướng dẫn triển khai Tuần 3: Rotation monitoring, SNS Alarm, kiểm chứng
│   │   ├── week4_demo_runbook.md          # Kịch bản quay video demo cuối kỳ (≤ 10 phút, 2 thành viên)
│   │   ├── week4_tv1_runbook.md           # Runbook Tuần 4: xác nhận rotation kế tiếp, Dashboard, SG hardening, chi phí, cleanup
│   │   └── week4_tv1_evidence_checklist.md # Checklist ảnh minh chứng Tuần 4 (TV1)
│   └── worklogs/
│       ├── worklog_week_1.md              # Worklog Tuần 1 (TV1: 10.5h; TV2: 8.5h)
│       ├── worklog_week_2.md              # Worklog Tuần 2 (TV1: 9.5h; TV2: 9.0h)
│       ├── worklog_week_3.md              # Worklog Tuần 3 (TV1 & TV2)
│       └── worklog_week_4.md              # Worklog Tuần 4 (TV1 & TV2)
├── evidence/
│   ├── w1/                                # Ảnh chụp màn hình minh chứng Tuần 1
│   ├── w2/                                # Ảnh minh chứng Tuần 2 (EC2, VPC Endpoint, Lambda, rotation, CRUD/1045)
│   ├── w3/                                # Ảnh minh chứng Tuần 3 (Auto rotation, CloudWatch Alarm, E2E endpoints)
│   └── w4/                                # Ảnh minh chứng Tuần 4 (rotation 29/12, Dashboard, SG hardening, chi phí, tag audit)
├── infra/
│   ├── vpc-rds-foundation.yaml            # Template CloudFormation dựng hạ tầng (Tuần 1)
│   ├── app-ec2.yaml                       # EC2 ứng dụng t3.micro + LabInstanceProfile (Tuần 2; Tuần 4: SshAllowedCidr mặc định 10.0.0.0/16)
│   ├── rotation-network.yaml              # SG + VPC Interface Endpoint cho Secrets Manager (Tuần 2)
│   ├── rotation-lambda.yaml               # Lambda rotation + RotationSchedule (Tuần 2)
│   ├── app-monitoring.yaml                # CloudWatch Log Group, Metric Filter & Alarm cho lỗi 1045 ứng dụng (Tuần 3)
│   ├── rotation-monitoring.yaml           # CloudWatch Metric Filter + Alarm + SNS cho lỗi rotation Lambda (Tuần 3)
│   └── cloudwatch-dashboard.yaml          # CloudWatch Dashboard tổng hợp pwrot-overview-dashboard (Tuần 4)
├── lambda/
│   └── rotation/
│       ├── lambda_function.py             # Lambda xoay vòng mật khẩu RDS MySQL (4 bước)
│       ├── requirements.txt               # PyMySQL
│       ├── build_lambda.ps1               # Đóng gói dist/rotation_lambda.zip
│       └── README.md
├── scripts/
│   ├── verify_rotation.py                  # Kiểm thử CRUD + lỗi 1045 với mật khẩu mới (chạy trên EC2)
│   └── test_rotation_alarm.py              # Ghi log lỗi giả lập & kiểm chứng Alarm rotation (Tuần 3)
├── src/
│   ├── app.py                             # Flask API (/health, /db-check, /init-db, /cache/invalidate, /items)
│   ├── secret_cache.py                    # SecretCacheManager dùng aws-secretsmanager-caching
│   ├── db.py                              # DatabaseClient: CRUD MySQL + xử lý lỗi 1045, backoff retry & structured log
│   ├── cloudwatch_logger.py               # Ghi nhận sự kiện 1045 có cấu trúc lên CloudWatch Logs
│   ├── config.py                          # Cấu hình biến môi trường (AWS_REGION, SECRET_NAME, TTL, backoff, CW_LOG_GROUP)
│   ├── requirements.txt                   # boto3, aws-secretsmanager-caching, PyMySQL, cryptography, Flask
│   ├── test_crud_and_rotation.py          # Script chạy kiểm thử CRUD & rotation cache invalidate trên EC2
│   ├── tests/
│   │   ├── test_app_and_caching.py        # Unit test caching, backoff, hết retry 1045 & CloudWatch logger
│   │   └── test_e2e_endpoints.py          # Kiểm thử End-to-End tự động cả 5 nhóm endpoint Flask
│   └── README.md                          # Hướng dẫn chạy unit test, E2E test & CloudWatch monitoring trên EC2
├── .gitignore
└── README.md
```

---

## 4. Hướng dẫn triển khai & Dọn dẹp tài nguyên (Deploy & Cleanup)

### Triển khai hạ tầng Tuần 1 (Deploy):
1. Đăng nhập vào **AWS Academy Learner Lab**, chọn Region **`us-east-1` (N. Virginia)**.
2. Truy cập dịch vụ **AWS CloudFormation** -> Chọn **Create stack (with new resources)**.
3. Tải lên tệp template `infra/vpc-rds-foundation.yaml`.
4. Đặt tên Stack: `stack-password-rotation-w1`.
5. Điền tham số cấu hình: username (mặc định `admin`), mật khẩu khởi tạo RDS (8–32 ký tự, không dùng `/`, `@`, `"` và khoảng trắng — template không lưu mật khẩu mặc định) và tên database (mặc định `appdb`), sau đó bấm **Submit**.
6. Chờ khoảng 5 - 15 phút để CloudFormation hoàn tất khởi tạo mạng VPC, Subnets, Security Group, RDS MySQL và Secret trong Secrets Manager.

### Triển khai hạ tầng Tuần 2 (EC2 + Lambda Rotation):
Chi tiết từng bước xem tại [`docs/runbooks/week2_tv1_runbook.md`](docs/runbooks/week2_tv1_runbook.md). Thứ tự thực hiện:
1. Cập nhật stack Tuần 1 bằng `infra/vpc-rds-foundation.yaml` mới (chỉ thêm Outputs `PrivateSubnet1Id`, `PrivateSubnet2Id`, `RdsSecurityGroupId`).
2. Deploy `infra/app-ec2.yaml` (stack `pwrot-app-ec2`) — EC2 `t3.micro` ở Public Subnet, dùng `LabInstanceProfile`.
3. Deploy `infra/rotation-network.yaml` (stack `pwrot-rotation-network`) — Security Group cho Lambda và VPC Interface Endpoint `secretsmanager`.
4. Chạy `lambda/rotation/build_lambda.ps1` để tạo `dist/rotation_lambda.zip`, tạo Lambda `lambda-rotation-mysql` (Python 3.12, `LabRole`, VPC private subnets) rồi upload zip.
5. Bật rotation 7 ngày cho secret `rds-db-credentials-app` và bấm **Rotate secret immediately** để kiểm thử.

### Giám sát & Kiểm thử Tuần 3 (CloudWatch, End-to-End):
1. **Giám sát Rotation Lambda (TV1):** Deploy stack `pwrot-rotation-monitoring` từ `infra/rotation-monitoring.yaml` (Metric Filter `pwrot-rotation-error-filter` → metric `PasswordRotation/RotationErrors` → Alarm `pwrot-rotation-error-alarm` → SNS `pwrot-rotation-alerts`):
   ```bash
   aws cloudformation deploy \
     --template-file infra/rotation-monitoring.yaml \
     --stack-name pwrot-rotation-monitoring \
     --parameter-overrides AlarmEmail=24110333@student.hcmute.edu.vn \
     --region us-east-1
   ```
   Kiểm chứng cảnh báo bằng log lỗi giả lập (không tác động secret/RDS):
   ```bash
   python scripts/test_rotation_alarm.py --region us-east-1 --wait 240
   ```
   Chi tiết từng bước và xử lý sự cố xem tại [`docs/runbooks/week3_tv1_runbook.md`](docs/runbooks/week3_tv1_runbook.md).
2. **Triển khai giám sát ứng dụng (TV2):** Vào CloudFormation tạo stack `pwrot-app-monitoring` từ tệp `infra/app-monitoring.yaml` (tạo Log Group `/aws/ec2/password-rotation-app`, Metric Filters và Alarm `pwrot-app-mysql-1045-exhausted`).
3. **Chạy toàn bộ Unit Test & E2E Test cục bộ (10 tests – kiểm chứng ngày 25/12/2026: `Ran 10 tests ... OK`):**
   ```bash
   python -m unittest discover -s src/tests -v
   ```
4. **Chạy kiểm thử End-to-End 5 nhóm endpoint Flask trên EC2 kết nối RDS thật:**
   ```bash
   cd src
   export AWS_REGION=us-east-1
   export SECRET_NAME=rds-db-credentials-app
   export CW_LOG_GROUP=/aws/ec2/password-rotation-app
   python3 tests/test_e2e_endpoints.py --spawn-server
   ```
5. **Kiểm chứng CloudWatch Alarm cho ứng dụng:** Chạy `python3 cloudwatch_logger.py --event APP_MYSQL_1045_EXHAUSTED` trên EC2 để gửi log lỗi giả lập và kiểm tra Alarm chuyển sang `ALARM` rồi tự phục hồi về `OK`.

### Xác nhận rotation kỳ 29/12/2026, Dashboard & Hardening Tuần 4:
Chi tiết từng bước, số liệu thật và danh sách ảnh xem tại [`docs/runbooks/week4_tv1_runbook.md`](docs/runbooks/week4_tv1_runbook.md) và [`docs/runbooks/week4_tv1_evidence_checklist.md`](docs/runbooks/week4_tv1_evidence_checklist.md). Tóm tắt:
1. **Bật lại tài nguyên trước cửa sổ rotation:** Start Lab, bật RDS `rds-mysql-password-rotation` về `available` và EC2 trước `20:00 +07` ngày có lịch (29/12/2026). Kỳ rotation tự động đã chạy lúc `20:08:01–20:08:04 +07`, `AWSCURRENT` mới `ab489a1d…`, `AWSPREVIOUS` là `66b95630…`, không còn `AWSPENDING`; sau đó đổi lịch về `AutomaticallyAfterDays=7` (`NextRotationDate = 2027-01-06 06:59:59 +07`). Xem Mục 7 của runbook Tuần 4.
2. **CloudWatch Dashboard (IaC):** Deploy `infra/cloudwatch-dashboard.yaml` (stack `pwrot-dashboard`, dashboard `pwrot-overview-dashboard`):
   ```bash
   aws cloudformation deploy \
     --template-file infra/cloudwatch-dashboard.yaml \
     --stack-name pwrot-dashboard \
     --region us-east-1
   ```
   Template gồm các widget: Alarm `pwrot-rotation-error-alarm`, Lambda `lambda-rotation-mysql` (invocations/errors/throttles/duration), metric filter `PasswordRotation/RotationErrors`, RDS MySQL (connections/CPU), EC2 ứng dụng (CPU/status check) và Logs Insights của Lambda rotation. Khi CloudFormation thay thế EC2 instance, cập nhật tham số `AppInstanceId` (hiện tại `i-0b0469f6e1efadf19`).
3. **Hardening Security Group:** `infra/app-ec2.yaml` đã đổi default `SshAllowedCidr` từ `0.0.0.0/0` thành `10.0.0.0/16` (chỉ SSH nội bộ VPC; truy cập bình thường qua SSM Session Manager). Cập nhật stack:
   ```bash
   aws cloudformation deploy \
     --template-file infra/app-ec2.yaml \
     --stack-name pwrot-app-ec2 \
     --parameter-overrides SshAllowedCidr=10.0.0.0/16 \
     --region us-east-1
   ```
   Lưu ý: CloudFormation tạo instance mới `i-0b0469f6e1efadf19` và terminate instance cũ `i-05129520536239757`; nhớ Stop instance mới sau khi kiểm tra.
4. **Chi phí & Cleanup:** xem mục dưới và `docs/cost_report_w4.md`.

### Dọn dẹp / Tắt tài nguyên bảo vệ Budget (Cleanup):
* **Sau mỗi buổi thực hành**: Stop RDS `rds-mysql-password-rotation` (**Actions → Stop temporarily**) và Stop EC2 `i-0b0469f6e1efadf19` (`ec2-app-password-rotation`) để dừng tính phí máy chủ. Luôn xác minh trạng thái `stopped` bằng Console/API và chụp ảnh minh chứng (`evidence/w4/tv1_11b_ec2_replaced_stopped_30dec.png`, `tv1_12_rds_stopped_after_29dec.png`).
* **Kiểm tra chi phí:** Cost Explorer/API ngày 30/12/2026 (01–30/12, Usage): **$44.0585 / $50** – RDS `$37.3371`, VPC `$6.1038`, EC2-Other `$0.2563`, Secrets Manager `$0.2430`, Cost Explorer `$0.0500`, EC2 `$0.0489`, CloudWatch `$0.0191`, còn lại `$0.0002`. Trước khi xóa, RDS stopped vẫn tính phí storage; VPC Interface Endpoint tính phí theo giờ. Chi tiết: `docs/cost_report_w4.md`.
* **Đã xóa hoàn toàn tài khoản TV1 ngày 31/12/2026 (sau khi quay video demo):** EC2 `i-0b0469f6e1efadf19` được Stop lúc 19:46:47 (+07), sau đó xóa theo thứ tự `pwrot-rotation-monitoring`, `pwrot-dashboard`, `pwrot-app-ec2`, `pwrot-rotation-network`, cuối cùng là `stack-password-rotation-w1` – cả 5 stack đều `DELETE_COMPLETE` (21:03:33–21:03:45 +07); RDS, Secret, Lambda, Log Group, SNS, Alarm, Dashboard và VPC Endpoint của dự án đều không còn. Stack Learner Lab `c240753a6036346l19067359t1w043840724239` được giữ nguyên. Minh chứng: `evidence/w4/tv1_21_cleanup_final_cli.txt` và ảnh Console `tv1_22_cleanup_rds_empty.png` … `tv1_27_cleanup_cloudformation.png` (Account ID `0438-4072-4239`, us-east-1).
* **Tài khoản TV2 (`2249-8152-2404`):** EC2 và RDS đang stopped (ảnh `evidence/w4/tv2_ec2_stopped_29_12.png`, `tv2_rds_stopped_30_12.png`); TV2 xóa stack `pwrot-app-monitoring` sau khi quay phần video của mình và bổ sung ảnh `DELETE_COMPLETE` trước khi nộp. Không xóa tài nguyên của tài khoản TV2 từ TV1.
