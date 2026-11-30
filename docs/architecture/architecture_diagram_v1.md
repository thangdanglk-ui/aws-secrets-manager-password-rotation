# Thiết kế Kiến trúc Hệ thống v1 (Architecture Design v1)

> **Dự án:** Automated Database Password Rotation with Secrets Manager  
> **Sinh viên:** Trần Đăng Thắng – MSSV: 24110333  
> **Môn học:** Điện toán đám mây – GVHD: TS. Huỳnh Xuân Phụng  

---

## 1. Sơ đồ kiến trúc tổng thể (Architecture Diagram v1)

```mermaid
flowchart TD
    subgraph Client["Tầng Người dùng (Client)"]
        User["Người dùng Web / Mobile Client"]
    end

    subgraph AWSCloud["Hạ tầng AWS Cloud (Region: us-east-1)"]
        subgraph VPC["Amazon VPC: 10.0.0.0/16"]
            subgraph PublicSubnet["Public Subnet (10.0.1.0/24 - AZ us-east-1a)"]
                AppServer["EC2 Web Server (t3.micro)<br/>Python FastAPI / Boto3<br/>Attached: LabInstanceProfile"]
                IGW["Internet Gateway"]
            end

            subgraph PrivateSubnets["Private Subnets (Multi-AZ DB Subnet Group)"]
                RDS["Amazon RDS MySQL (db.t3.micro)<br/>(Private Subnet 1: 10.0.2.0/24 in us-east-1a)"]
                RDS_Subnet2["(Private Subnet 2: 10.0.3.0/24 in us-east-1b)"]
                LambdaRotation["AWS Lambda Rotation Function<br/>(Triển khai trong VPC - LabRole)"]
            end
        end

        subgraph ManagementServices["Dịch vụ Quản trị & Bảo mật AWS"]
            SecretsManager["AWS Secrets Manager<br/>(Secret: rds!secret-mysql-app)"]
            KMS["AWS Key Management Service (KMS)<br/>(Mã hóa Secret at-rest)"]
            CloudWatch["Amazon CloudWatch<br/>(Metrics, Alarms & Logs)"]
        end
    end

    User -->|HTTP GET/POST: Port 80/5000| IGW
    IGW --> AppServer
    AppServer -->|1. Lấy thông tin đăng nhập động| SecretsManager
    AppServer -->|2. Kết nối Database: Port 3306 nội bộ| RDS
    SecretsManager -->|Kích hoạt Rotation định kỳ 30 ngày| LambdaRotation
    LambdaRotation -->|Đổi mật khẩu tài khoản DB| RDS
    LambdaRotation -->|Xác nhận mật khẩu mới hợp lệ| SecretsManager
    SecretsManager -.->|Ghi nhật ký xoay vòng mật khẩu| CloudWatch
    AppServer -.->|Ghi log truy vấn & bắt lỗi Auth| CloudWatch
```

---

## 2. Bảng giải trình lý do lựa chọn các dịch vụ AWS

| Dịch vụ AWS | Vai trò trong hệ thống | Lý do kỹ thuật lựa chọn & Tuân thủ Learner Lab |
| :--- | :--- | :--- |
| **Amazon VPC** | Hạ tầng mạng riêng biệt cô lập tài nguyên | Phân tách rõ ràng giữa tầng Public (chứa Web Server kết nối Internet) và tầng Private (chứa RDS và Lambda), ngăn chặn triệt để nguy cơ truy cập trái phép vào cơ sở dữ liệu từ bên ngoài Internet. |
| **Amazon RDS MySQL** | Cơ sở dữ liệu quan hệ lưu trữ dữ liệu ứng dụng | Dịch vụ CSDL được AWS quản lý toàn diện (Managed Service), tự động sao lưu và bảo trì. Lựa chọn dòng `db.t3.micro` On-Demand hoàn toàn nằm trong giới hạn và ngân sách của AWS Learner Lab. |
| **AWS Secrets Manager** | Lưu trữ, mã hóa và xoay vòng thông tin bí mật | Giải pháp chuyên dụng của AWS giúp loại bỏ hoàn toàn mật khẩu lưu cứng (*hard-coded*). Tích hợp sẵn cơ chế kích hoạt xoay vòng mật khẩu tự động qua hàm Lambda. Chi phí chỉ $0.40/secret/tháng. |
| **AWS Lambda** | Hàm thực thi logic xoay vòng mật khẩu (Rotation) | Kiến trúc không máy chủ (Serverless), chỉ chạy và tính phí trong vài giây khi có chu kỳ đổi mật khẩu. Sử dụng quyền `LabRole` có sẵn của Learner Lab. |
| **Amazon EC2** | Máy chủ lưu trữ ứng dụng web | Triển khai 1 phiên bản `t3.micro` chạy Ubuntu Linux, gắn vai trò `LabInstanceProfile` để ứng dụng có quyền gọi API Secrets Manager mà không cần lưu khóa truy cập AWS Access Key. |
| **Amazon CloudWatch** | Giám sát và cảnh báo sự cố | Theo dõi số lượng yêu cầu lấy secret, ghi nhật ký hoạt động xoay vòng mật khẩu và phát cảnh báo Alarms khi tiến trình đổi mật khẩu gặp trục trặc. |
