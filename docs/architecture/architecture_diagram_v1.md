# Thiết kế Kiến trúc Hệ thống v1 (Architecture Design v1)

> **Dự án:** Automated Database Password Rotation with Secrets Manager (Group: Databases)  
> **Thành viên 1:** Trần Đăng Thắng – MSSV: `24110333`  
> **Thành viên 2:** Nguyễn Công Vinh – MSSV: `24110384`  
> **Môn học:** Điện toán đám mây (Đợt 2 – HK1 2026-2027) – GVHD: TS. Huỳnh Xuân Phụng  

---

## 1. Sơ đồ kiến trúc tổng thể (Architecture Diagram v1)

![Architecture Diagram v1](./architecture_diagram_v1.png)

```mermaid
flowchart TD
    subgraph Client["Tầng Người dùng (Client)"]
        User["Web Browser / Client (HTTP Port 80)"]
    end

    subgraph AWSCloud["AWS Cloud Environment (Region: us-east-1)"]
        subgraph VPC["Amazon VPC: 10.0.0.0/16"]
            subgraph PublicSubnet["Public Subnet (10.0.1.0/24 - us-east-1a)"]
                AppServer["Amazon EC2 Web Server (t3.micro)<br/>Python/Node.js App (Secret Caching)<br/>IAM: LabInstanceProfile"]
            end

            subgraph PrivateSubnets["Private Subnets (10.0.2.0/24 in 1a & 10.0.3.0/24 in 1b)"]
                RDS["Amazon RDS MySQL (db.t3.micro)<br/>Port 3306 (VPC Internal Only)"]
                LambdaRotation["AWS Lambda Rotation Function<br/>(Đặt cùng VPC với RDS - IAM: LabRole)"]
            end
        end

        subgraph SecurityServices["Storage & Security Layer"]
            SecretsManager["AWS Secrets Manager<br/>(Secret: rds-db-credentials-app)"]
            KMS["AWS KMS<br/>(Mã hóa Secret at-rest)"]
        end

        subgraph Monitoring["Monitoring Layer"]
            CloudWatch["Amazon CloudWatch<br/>(Logs, Metrics & Alarms)"]
        end
    end

    User -->|HTTP/HTTPS| AppServer
    AppServer -->|1. Đọc secret động có caching| SecretsManager
    AppServer -->|2. Kết nối MySQL Port 3306| RDS
    SecretsManager <-->|Mã hóa at-rest| KMS
    SecretsManager -->|3. Kích hoạt Rotation định kỳ| LambdaRotation
    LambdaRotation -->|4. Đổi mật khẩu DB| RDS
    LambdaRotation -->|5. Cập nhật version AWSCURRENT| SecretsManager
    AppServer -.->|Logs & Metrics| CloudWatch
    LambdaRotation -.->|Rotation Logs| CloudWatch
```

---

## 2. Bảng giải trình lý do lựa chọn các dịch vụ AWS

| Dịch vụ AWS | Vai trò trong hệ thống | Lý do kỹ thuật lựa chọn & Tuân thủ Learner Lab |
| :--- | :--- | :--- |
| **Amazon VPC** | Hạ tầng mạng riêng cô lập tài nguyên | Phân tách rõ Public Subnet (EC2) và Private Subnets (RDS và Lambda), đảm bảo RDS và Lambda nằm cùng VPC và chặn truy cập trực tiếp từ Internet. |
| **Amazon RDS MySQL** | Cơ sở dữ liệu quan hệ chính | Managed Service tự động sao lưu; dùng `db.t3.micro` Single-AZ (không Enhanced Monitoring) tối ưu chi phí trong ngân sách $100. |
| **AWS Secrets Manager** | Lưu trữ và xoay vòng thông tin bí mật | Loại bỏ mật khẩu *hard-coded*; hỗ trợ kích hoạt xoay vòng tự động qua Lambda rotation template ($0.40/secret/tháng). |
| **AWS KMS** | Mã hóa thông tin bí mật | Mã hóa dữ liệu secret ở trạng thái lưu trữ (*at-rest*) bằng khóa quản lý `aws/secretsmanager` theo đúng yêu cầu bảo mật đề tài. |
| **AWS Lambda** | Thực thi logic xoay vòng mật khẩu | Serverless, đặt trong cùng VPC với RDS để kết nối nội bộ và chạy bằng quyền `LabRole` có sẵn của Learner Lab. |
| **Amazon EC2** | Máy chủ chạy ứng dụng web | Dùng 1 instance `t3.micro` gắn `LabInstanceProfile` để ứng dụng đọc secret động **có caching** mà không cần lưu Access Key. |
| **Amazon CloudWatch** | Giám sát và cảnh báo sự cố | Thu thập logs quá trình xoay vòng mật khẩu, theo dõi metrics và phát cảnh báo Alarms khi rotation gặp lỗi. |
