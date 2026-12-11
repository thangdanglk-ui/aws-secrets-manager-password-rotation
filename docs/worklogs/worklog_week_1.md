# Appendix A – Weekly Worklog (Tuần 1)

* **Tuần thực hiện:** Tuần 1 (Từ ngày 01/12/2026 đến ngày 07/12/2026)  
* **Đề tài:** Automated Database Password Rotation with Secrets Manager (Group: Databases)  
* **Giảng viên hướng dẫn:** TS. Huỳnh Xuân Phụng  
* **Thành viên 1 (Hạ tầng AWS, KMS & Lambda Rotation):** Trần Đăng Thắng – MSSV: `24110333`  
* **Thành viên 2 (Ứng dụng Caching, CloudWatch & Kiểm thử):** Nguyễn Công Vinh – MSSV: `24110384`  

---

### 1. Nhật ký công việc Thành viên 1 (Trần Đăng Thắng – 24110333)

| Ngày làm | Nhiệm vụ cụ thể đã thực hiện | Số giờ (Hours) | Dịch vụ AWS / Tài nguyên thao tác | Minh chứng (Link Git / File) | Sự cố kỹ thuật gặp phải & Cách đã khắc phục |
| :--- | :--- | :---: | :--- | :--- | :--- |
| **01/12/2026** | Nghiên cứu yêu cầu đề tài, tạo repo GitHub `aws-secrets-manager-password-rotation`, viết `README.md`, `.gitignore` và quy chuẩn Tagging Plan (`Project`, `Owner`). | **3.0** | GitHub, Git CLI | [README.md](../../README.md) | Máy tính lưu tài khoản Git cũ trong Windows Credential Manager -> Đã xóa cache và đăng nhập lại bằng tài khoản `thangdanglk-ui`. |
| **03/12/2026** | Nghiên cứu sâu dịch vụ RDS, Secrets Manager, KMS, Lambda VPC và đối chiếu giới hạn tài nguyên của AWS Learner Lab (`us-east-1`, `LabRole`, ngân sách $100). | **3.0** | Amazon VPC, RDS, Secrets Manager, KMS, Lambda | Tài liệu phân tích hạ tầng | Cần đặt RDS và Lambda trong cùng VPC -> Đã thiết kế tách dải CIDR cho Public Subnet (`10.0.1.0/24`) và 2 Private Subnets (`10.0.2.0/24`, `10.0.3.0/24`). |
| **05/12/2026** | Viết template CloudFormation (`infra/vpc-rds-foundation.yaml`) dựng mạng VPC, 3 Subnets, Security Group cổng 3306 nội bộ, RDS MySQL `db.t3.micro` và Secret ban đầu. | **2.5** | AWS CloudFormation, VPC, RDS, Secrets Manager | [vpc-rds-foundation.yaml](../../infra/vpc-rds-foundation.yaml) | Lúc đầu chỉ để 1 Private Subnet khiến CloudFormation báo lỗi rollback `DBSubnetGroup does not cover at least 2 Availability Zones` -> Đã bổ sung Subnet thứ 2 ở `us-east-1b`. |
| **Tổng cộng** | **Tổng số giờ làm việc của Thành viên 1 (Tuần 1)** | **8.5 giờ** | *(Đạt yêu cầu tối thiểu ≥ 8.0 giờ/tuần/sinh viên)* | | |

---

### 2. Nhật ký công việc Thành viên 2 (Nguyễn Công Vinh – 24110384)

| Ngày làm | Nhiệm vụ cụ thể đã thực hiện | Số giờ (Hours) | Dịch vụ AWS / Tài nguyên thao tác | Minh chứng (Link Git / File) | Sự cố kỹ thuật gặp phải & Cách đã khắc phục |
| :--- | :--- | :---: | :--- | :--- | :--- |
| **02/12/2026** | Nghiên cứu cơ chế caching secret trên ứng dụng (`aws-secretsmanager-caching`, TTL + invalidate khi lỗi 1045) và quy chuẩn `LabRole` / `LabInstanceProfile` trên Learner Lab. | **3.0** | IAM (`LabRole`, `LabInstanceProfile`), Secrets Manager, EC2 | [secret_caching_and_labrole.md](../research/secret_caching_and_labrole.md) | Chưa rõ EC2 lấy quyền đọc secret thế nào khi Learner Lab cấm tạo IAM Role mới -> xác định dùng `LabInstanceProfile` gắn vào EC2 và `LabRole` cho Lambda. |
| **04/12/2026** | Vẽ sơ đồ kiến trúc v1 (Mermaid + hình ảnh) cho toàn hệ thống: tách Public Subnet (EC2) và Private Subnets (RDS + Lambda), thể hiện luồng đọc secret và luồng rotation. | **2.5** | Amazon VPC, EC2, RDS, Lambda, Secrets Manager, KMS | [architecture_diagram_v1.png](../architecture/architecture_diagram_v1.png) | Sơ đồ ban đầu gộp EC2 vào Private Subnet khiến ứng dụng không nhận được HTTP từ Internet -> đã tách EC2 sang Public Subnet (`10.0.1.0/24`). |
| **06/12/2026** | Lập bảng giải trình lý do chọn từng dịch vụ AWS (VPC, RDS, Secrets Manager, KMS, Lambda, EC2, CloudWatch) và đối chiếu với giới hạn của AWS Learner Lab. | **2.0** | Secrets Manager, KMS, Lambda, CloudWatch | [architecture_diagram_v1.md](../architecture/architecture_diagram_v1.md) | Cần đảm bảo RDS và Lambda đặt cùng VPC để rotation kết nối nội bộ -> ghi rõ trong bảng giải trình. |
| **07/12/2026** | Tạo khung mã nguồn ứng dụng (`src/`): `app.py`, `secret_cache.py`, `db.py`, `config.py`, `requirements.txt`, `README.md` chuẩn bị cho Tuần 2; rà soát cấu trúc repo. | **1.0** | EC2, Secrets Manager, CloudWatch (chuẩn bị) | [src/](../../src/) | Git không theo dõi thư mục rỗng ban đầu -> đã khởi tạo khung module Python hoàn chỉnh kèm `.gitkeep` để sẵn sàng triển khai Tuần 2. |
| **Tổng cộng** | **Tổng số giờ làm việc của Thành viên 2 (Tuần 1)** | **8.5 giờ** | *(Đạt yêu cầu tối thiểu ≥ 8.0 giờ/tuần/sinh viên)* | | |

---

### Những bỡ ngỡ, sai sót và bài học kinh nghiệm (Thành viên 1):
1. **Lỗi thiếu Subnet cho CSDL RDS:** Ban đầu chỉ tạo 1 Private Subnet ở `us-east-1a` nên CloudFormation báo lỗi rollback vì AWS bắt buộc DB Subnet Group phải trải trên ít nhất 2 Availability Zones. Đã bổ sung Private Subnet 2 ở `us-east-1b`.
2. **Mở nhầm cổng Security Group:** Lúc đầu suýt cấu hình mở cổng 3306 cho `0.0.0.0/0`. Nhớ lại nguyên tắc bảo mật CSDL, đã sửa ngay thành chỉ cho phép dải IP nội bộ VPC `10.0.0.0/16`.
3. **Nhắc nhở tắt RDS sau khi thử nghiệm:** Do RDS tính phí theo giờ nên đặt quy tắc ngay sau khi tạo và chụp ảnh minh chứng phải vào RDS Console bấm **Stop temporarily** để bảo vệ ngân sách $100.
4. **Xung đột tài khoản Git:** Máy tính lưu cache tài khoản Git cũ khiến `git push` bị lỗi, đã xóa trong Windows Credential Manager và đăng nhập lại `thangdanglk-ui`.

### Những bỡ ngỡ, sai sót và bài học kinh nghiệm (Thành viên 2):
1. **Dùng IAM Role thay vì Access Key:** Ứng dụng trên EC2 nên đọc secret qua IAM Role `LabInstanceProfile` gắn sẵn, không lưu Access Key trong mã nguồn hay file cấu hình.
2. **Vị trí mạng của EC2 và RDS:** EC2 cần ở Public Subnet để nhận HTTP từ Internet, còn RDS và Lambda phải ở Private Subnet cùng VPC để rotation kết nối nội bộ an toàn.
3. **Caching cần cân nhắc TTL:** Đọc secret ở mỗi request sẽ tốn chi phí và tăng độ trễ, nên cần cơ chế cache có thời hạn — sẽ triển khai cụ thể ở tuần sau.
4. **Bám sát phạm vi từng tuần:** Tuần 1 chỉ cần khung thư mục `src/` và tài liệu thiết kế; phần mã nguồn caching để dành cho tuần kế tiếp, tránh làm vượt kế hoạch.
