# Automated Database Password Rotation with Secrets Manager

> **Đồ án môn học:** Điện toán đám mây (Cloud Computing đợt 2) – HK1 2026-2027  
> **Giảng viên hướng dẫn:** TS. Huỳnh Xuân Phụng  
> **Sinh viên thực hiện:** Trần Đăng Thắng – MSSV: 24110333  
> **Môi trường triển khai:** AWS Academy Learner Lab (`us-east-1`, IAM: `LabRole`)  

---

## 1. Giới thiệu tổng quan đề tài

Trong các hệ thống ứng dụng truyền thống, thông tin đăng nhập cơ sở dữ liệu (Database Credentials) thường bị lưu cứng (*hard-coded*) vào tệp cấu hình hoặc mã nguồn. Điều này tiềm ẩn nguy cơ bảo mật nghiêm trọng khi lộ mã nguồn và gây khó khăn cho việc định kỳ thay đổi mật khẩu do sợ làm gián đoạn ứng dụng.

Đề tài **Automated Database Password Rotation with Secrets Manager** xây dựng giải pháp toàn diện:
* Quản lý tập trung và mã hóa thông tin kết nối CSDL (Amazon RDS MySQL) bằng **AWS Secrets Manager** và **AWS KMS**.
* Tự động hóa chu kỳ đổi mật khẩu định kỳ không cần con người can thiệp nhờ hàm **AWS Lambda Rotation**.
* Xây dựng ứng dụng web thích ứng động: tự động truy vấn lại Secret mới nhất khi phát hiện mã lỗi xác thực, đảm bảo hệ thống duy trì hoạt động với **0 giây downtime**.

---

## 2. Kế hoạch gắn thẻ tài nguyên (Tagging Plan)

Tuân thủ quy định quản lý chi phí và giám sát tài nguyên của AWS Learner Lab, toàn bộ tài nguyên tạo ra trong đồ án bắt buộc phải được gắn các thẻ (Tags) sau:

| Tên thẻ (Tag Key) | Giá trị (Tag Value) | Mục đích sử dụng |
| :--- | :--- | :--- |
| `Project` | `PasswordRotation` | Phân loại và lọc chi phí trong AWS Cost Explorer |
| `Owner` | `TranDangThang-24110333` | Định danh quyền sở hữu của sinh viên |
| `Environment` | `Dev` | Xác định môi trường phát triển và kiểm thử |
| `ManagedBy` | `CloudFormation` | Đánh dấu tài nguyên được quản lý bởi IaC |

---

## 3. Cấu trúc thư mục dự án

```text
aws-secrets-manager-password-rotation/
├── docs/
│   ├── architecture/
│   │   └── architecture_diagram_v1.md    # Sơ đồ kiến trúc v1 & giải trình dịch vụ
│   └── worklogs/
│       └── worklog_week_1.md              # Nhật ký công việc Tuần 1 (≥ 8.0h)
├── evidence/
│   └── w1/                                # Ảnh chụp màn hình minh chứng Tuần 1
├── infra/
│   └── vpc-rds-foundation.yaml            # Template CloudFormation dựng hạ tầng
├── src/                                   # Mã nguồn ứng dụng web Python (Tuần 2)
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
5. Điền các tham số cấu hình (mật khẩu khởi tạo RDS, username) và bấm **Submit**.
6. Chờ khoảng 10 - 15 phút để CloudFormation hoàn tất khởi tạo mạng VPC, Subnets, Security Group, RDS MySQL và Secret trong Secrets Manager.

### Dọn dẹp / Tắt tài nguyên bảo vệ Budget (Cleanup):
* **Sau mỗi buổi thực hành**: Truy cập AWS RDS Console, chọn database `db-mysql-app` -> chọn **Actions** -> **Stop temporarily** để dừng tính phí máy chủ.
* **Xóa hoàn toàn khi kết thúc đồ án**: Vào AWS CloudFormation Console -> Chọn stack `stack-password-rotation-w1` -> Bấm **Delete** để giải phóng toàn bộ tài nguyên, đảm bảo an toàn tuyệt đối cho ngân sách $100.
