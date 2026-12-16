# Thiết kế Kiến trúc Hệ thống v1 (Kiến trúc mục tiêu)

> **Dự án:** Automated Database Password Rotation with Secrets Manager (Group: Databases)  
> **Thành viên 1:** Trần Đăng Thắng – MSSV: `24110333`  
> **Thành viên 2:** Nguyễn Công Vinh – MSSV: `24110384`  
> **Môn học:** Điện toán đám mây (Đợt 2 – HK1 2026-2027) – GVHD: TS. Huỳnh Xuân Phụng  

---

## 1. Sơ đồ kiến trúc tổng thể (Architecture Diagram v1)

![Architecture Diagram v1](./architecture_diagram_v1.png)

> **Ghi chú:** Đây là sơ đồ **kiến trúc mục tiêu v1**. Ở Tuần 1 mới triển khai VPC, Public/Private Subnets, Internet Gateway + Route Table, Security Group, RDS MySQL và Secret. Các thành phần EC2, Lambda Rotation và CloudWatch sẽ triển khai ở Tuần 2–3; khi đó sơ đồ sẽ được vẽ bổ sung Internet Gateway của Public Subnet và VPC Endpoint/NAT Gateway cho Lambda.

```mermaid
flowchart TD
    subgraph Client["Tầng Người dùng (Client)"]
        User["Web Browser / Client<br/>(HTTP/HTTPS)"]
    end

    subgraph AWSCloud["AWS Cloud Environment (Region: us-east-1)<br/>Kiến trúc mục tiêu v1"]
        IGW["Internet Gateway"]
        subgraph VPC["Amazon VPC: 10.0.0.0/16"]
            subgraph PublicSubnet["Public Subnet (10.0.1.0/24 - us-east-1a)"]
                AppServer["Amazon EC2 Web Server (t3.micro)<br/>Python/Node.js App (Secret Caching)<br/>IAM: LabInstanceProfile"]
            end

            subgraph PrivateSubnets["Private Subnets (10.0.2.0/24 - 1a và 10.0.3.0/24 - 1b)"]
                SG["Security Group: sg-rds-mysql-internal<br/>Inbound 3306 từ 10.0.0.0/16"]
                RDS["Amazon RDS MySQL 8.0 (db.t3.micro)<br/>Port 3306 - PubliclyAccessible: No<br/>DB Subnet Group: 2 private subnets"]
                LambdaRotation["AWS Lambda Rotation Function<br/>(cùng VPC với RDS - IAM: LabRole)"]
                VPCE["VPC Endpoint: secretsmanager<br/>(hoặc NAT Gateway cho Lambda)"]
            end
        end

        subgraph SecurityServices["Storage & Security Layer"]
            SecretsManager["AWS Secrets Manager<br/>(Secret: rds-db-credentials-app)"]
            KMS["AWS KMS<br/>(Mã hóa Secret at-rest - aws/secretsmanager)"]
        end

        subgraph Monitoring["Monitoring Layer"]
            CloudWatch["Amazon CloudWatch<br/>(Logs, Metrics và Alarms)"]
        end
    end

    User -->|HTTP/HTTPS| IGW
    IGW --> AppServer
    AppServer -->|1. Đọc secret động có caching| SecretsManager
    AppServer -->|2. Kết nối MySQL Port 3306| SG
    SG --> RDS
    SecretsManager <-->|Mã hóa at-rest| KMS
    SecretsManager -->|3. Kích hoạt Rotation định kỳ| LambdaRotation
    LambdaRotation -->|4. Đổi mật khẩu DB| RDS
    LambdaRotation -->|5. Update AWSCURRENT| VPCE
    VPCE --> SecretsManager
    AppServer -.->|Logs & Metrics| CloudWatch
    LambdaRotation -.->|Rotation Logs| CloudWatch
```

---

## 2. Bảng giải trình lý do lựa chọn các dịch vụ AWS

| Dịch vụ AWS | Vai trò trong hệ thống | Lý do kỹ thuật lựa chọn & Tuân thủ Learner Lab |
| :--- | :--- | :--- |
| **Amazon VPC** | Hạ tầng mạng riêng cô lập tài nguyên | Phân tách rõ Public Subnet (EC2) và Private Subnets (RDS và Lambda), đảm bảo RDS và Lambda nằm cùng VPC và chặn truy cập trực tiếp từ Internet. Có Internet Gateway cho Public Subnet và VPC Endpoint/NAT cho Lambda gọi Secrets Manager. |
| **Amazon RDS MySQL** | Cơ sở dữ liệu quan hệ chính | Managed Service tự động sao lưu; dùng `db.t3.micro` Single-AZ (không Enhanced Monitoring) tối ưu chi phí trong ngân sách $100. RDS nằm trong DB Subnet Group gồm 2 Private Subnets ở 2 Availability Zone. |
| **AWS Secrets Manager** | Lưu trữ và xoay vòng thông tin bí mật | Loại bỏ mật khẩu *hard-coded*; hỗ trợ kích hoạt xoay vòng tự động qua Lambda rotation template ($0.40/secret/tháng). |
| **AWS KMS** | Mã hóa thông tin bí mật | Mã hóa dữ liệu secret ở trạng thái lưu trữ (*at-rest*) bằng khóa quản lý `aws/secretsmanager` theo đúng yêu cầu bảo mật đề tài. |
| **AWS Lambda** | Thực thi logic xoay vòng mật khẩu | Serverless, đặt trong cùng VPC với RDS để kết nối nội bộ và chạy bằng quyền `LabRole` có sẵn của Learner Lab. |
| **Amazon EC2** | Máy chủ chạy ứng dụng web | Dùng 1 instance `t3.micro` gắn `LabInstanceProfile` để ứng dụng đọc secret động **có caching** mà không cần lưu Access Key. |
| **Amazon CloudWatch** | Giám sát và cảnh báo sự cố | Thu thập logs quá trình xoay vòng mật khẩu, theo dõi metrics và phát cảnh báo Alarms khi rotation gặp lỗi. |
