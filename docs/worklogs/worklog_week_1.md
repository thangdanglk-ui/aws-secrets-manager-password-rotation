# Appendix A – Weekly Worklog (Tuần 1)

* **Tuần thực hiện:** Tuần 1 (Từ ngày 01/12/2026 đến ngày 07/12/2026)  
* **Đề tài:** Automated Database Password Rotation with Secrets Manager (Group: Databases)  
* **Giảng viên hướng dẫn:** TS. Huỳnh Xuân Phụng  
* **Thành viên 1 (Hạ tầng AWS, KMS & Lambda Rotation):** Trần Đăng Thắng – MSSV: `24110333`  
* **Thành viên 2 (Ứng dụng Caching, CloudWatch & Kiểm thử):** `[Chờ cập nhật Họ tên – MSSV]`  

---

### 1. Nhật ký công việc Thành viên 1 (Trần Đăng Thắng – 24110333)

| Ngày làm | Nhiệm vụ cụ thể đã thực hiện | Số giờ (Hours) | Dịch vụ AWS / Tài nguyên thao tác | Minh chứng (Link Git / File) | Sự cố kỹ thuật gặp phải & Cách đã khắc phục |
| :--- | :--- | :---: | :--- | :--- | :--- |
| **01/12/2026** | Nghiên cứu yêu cầu đề tài, tạo repo GitHub `aws-secrets-manager-password-rotation`, viết `README.md`, `.gitignore` và quy chuẩn Tagging Plan (`Project`, `Owner`). | **3.0** | GitHub, Git CLI | [README.md](../../README.md) | Máy tính lưu tài khoản Git cũ trong Windows Credential Manager -> Đã xóa cache và đăng nhập lại bằng tài khoản `thangdanglk-ui`. |
| **03/12/2026** | Nghiên cứu sâu dịch vụ RDS, Secrets Manager, KMS, Lambda VPC và đối chiếu giới hạn tài nguyên của AWS Learner Lab (`us-east-1`, `LabRole`, ngân sách $100). | **3.0** | Amazon VPC, RDS, Secrets Manager, KMS, Lambda | Tài liệu phân tích hạ tầng | Cần đặt RDS và Lambda trong cùng VPC -> Đã thiết kế tách dải CIDR cho Public Subnet (`10.0.1.0/24`) và 2 Private Subnets (`10.0.2.0/24`, `10.0.3.0/24`). |
| **05/12/2026** | Viết template CloudFormation (`infra/vpc-rds-foundation.yaml`) dựng mạng VPC, 3 Subnets, Security Group cổng 3306 nội bộ, RDS MySQL `db.t3.micro` và Secret ban đầu. | **2.5** | AWS CloudFormation, VPC, RDS, Secrets Manager | [vpc-rds-foundation.yaml](../../infra/vpc-rds-foundation.yaml) | Lúc đầu chỉ để 1 Private Subnet khiến CloudFormation báo lỗi rollback `DBSubnetGroup does not cover at least 2 Availability Zones` -> Đã bổ sung Subnet thứ 2 ở `us-east-1b`. |
| **Tổng cộng** | **Tổng số giờ làm việc của Thành viên 1 (Tuần 1)** | **8.5 giờ** | *(Đạt yêu cầu tối thiểu ≥ 8.0 giờ/tuần/sinh viên)* | | |

---

### 2. Nhật ký công việc Thành viên 2 (`[Chờ cập nhật Họ tên – MSSV]`)

| Ngày làm | Nhiệm vụ cụ thể đã thực hiện | Số giờ (Hours) | Dịch vụ AWS / Tài nguyên thao tác | Minh chứng (Link Git / File) | Sự cố kỹ thuật gặp phải & Cách đã khắc phục |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `[Chờ cập nhật]` | Nghiên cứu cơ chế caching secret và `LabRole`; vẽ sơ đồ kiến trúc v1; lập bảng giải trình dịch vụ; tạo khung thư mục `src/`. | `[≥ 8.0]` | Secrets Manager, EC2, KMS, CloudWatch | [architecture_diagram_v1.png](../architecture/architecture_diagram_v1.png) | `[Thành viên 2 tự bổ sung các sự cố thực tế gặp phải]` |

---

### Những bỡ ngỡ, sai sót và bài học kinh nghiệm (Thành viên 1):
1. **Lỗi thiếu Subnet cho CSDL RDS:** Ban đầu chỉ tạo 1 Private Subnet ở `us-east-1a` nên CloudFormation báo lỗi rollback vì AWS bắt buộc DB Subnet Group phải trải trên ít nhất 2 Availability Zones. Đã bổ sung Private Subnet 2 ở `us-east-1b`.
2. **Mở nhầm cổng Security Group:** Lúc đầu suýt cấu hình mở cổng 3306 cho `0.0.0.0/0`. Nhớ lại nguyên tắc bảo mật CSDL, đã sửa ngay thành chỉ cho phép dải IP nội bộ VPC `10.0.0.0/16`.
3. **Nhắc nhở tắt RDS sau khi thử nghiệm:** Do RDS tính phí theo giờ nên đặt quy tắc ngay sau khi tạo và chụp ảnh minh chứng phải vào RDS Console bấm **Stop temporarily** để bảo vệ ngân sách $100.
4. **Xung đột tài khoản Git:** Máy tính lưu cache tài khoản Git cũ khiến `git push` bị lỗi, đã xóa trong Windows Credential Manager và đăng nhập lại `thangdanglk-ui`.
