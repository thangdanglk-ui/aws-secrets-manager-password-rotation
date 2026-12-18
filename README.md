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
│   │   ├── architecture_diagram_v1.md     # Sơ đồ kiến trúc v1 & giải trình dịch vụ
│   │   └── architecture_diagram_v1.png    # Hình ảnh sơ đồ kiến trúc v1
│   ├── research/
│   │   └── secret_caching_and_labrole.md  # Nghiên cứu Secret Caching & quy chuẩn LabRole
│   ├── runbooks/
│   │   └── week2_tv1_runbook.md           # Hướng dẫn triển khai Tuần 2 (EC2, Lambda rotation)
│   └── worklogs/
│       ├── worklog_week_1.md              # Worklog Tuần 1 (TV1: 10.5h; TV2: 8.5h)
│       └── worklog_week_2.md              # Worklog Tuần 2 (TV1: 9.5h; TV2: 9.0h)
├── evidence/
│   ├── w1/                                # Ảnh chụp màn hình minh chứng Tuần 1
│   └── w2/                                # Ảnh minh chứng Tuần 2 (EC2, VPC Endpoint, Lambda, rotation, CRUD/1045)
├── infra/
│   ├── vpc-rds-foundation.yaml            # Template CloudFormation dựng hạ tầng (Tuần 1)
│   ├── app-ec2.yaml                       # EC2 ứng dụng t3.micro + LabInstanceProfile (Tuần 2)
│   ├── rotation-network.yaml              # SG + VPC Interface Endpoint cho Secrets Manager (Tuần 2)
│   └── rotation-lambda.yaml               # Lambda rotation + RotationSchedule (Tuần 2)
├── lambda/
│   └── rotation/
│       ├── lambda_function.py             # Lambda xoay vòng mật khẩu RDS MySQL (4 bước)
│       ├── requirements.txt               # PyMySQL
│       ├── build_lambda.ps1               # Đóng gói dist/rotation_lambda.zip
│       └── README.md
├── scripts/
│   └── verify_rotation.py                  # Kiểm thử CRUD + lỗi 1045 với mật khẩu mới (chạy trên EC2)
├── src/
│   ├── app.py                             # Flask API (/health, /db-check, /init-db, /items)
│   ├── secret_cache.py                    # SecretCacheManager dùng aws-secretsmanager-caching
│   ├── db.py                              # DatabaseClient: CRUD MySQL + xử lý lỗi 1045 & backoff retry
│   ├── config.py                          # Cấu hình biến môi trường (AWS_REGION, SECRET_NAME, TTL, backoff)
│   ├── requirements.txt                   # boto3, aws-secretsmanager-caching, PyMySQL, cryptography, Flask
│   ├── test_crud_and_rotation.py          # Script chạy kiểm thử CRUD & rotation cache invalidate trên EC2
│   ├── tests/test_app_and_caching.py      # Unit test (mock Secrets Manager & MySQL)
│   └── README.md                          # Hướng dẫn chạy unit test & kiểm thử trên EC2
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

### Dọn dẹp / Tắt tài nguyên bảo vệ Budget (Cleanup):
* **Sau mỗi buổi thực hành**: Truy cập AWS RDS Console, chọn database `rds-mysql-password-rotation` -> chọn **Actions** -> **Stop temporarily** (và Stop EC2 `ec2-app-password-rotation` nếu đang chạy) để dừng tính phí máy chủ.
* **Xóa hoàn toàn khi kết thúc đồ án**: Vào AWS CloudFormation Console -> Chọn các stack `pwrot-rotation-network`, `pwrot-app-ec2`, stack Tuần 1 -> Bấm **Delete** để giải phóng toàn bộ tài nguyên, đảm bảo an toàn tuyệt đối cho ngân sách $100.
