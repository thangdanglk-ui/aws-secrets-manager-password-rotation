# Appendix A – Weekly Worklog (Tuần 1)

* **Tuần thực hiện:** Tuần 1 (Từ ngày 30/11/2026 đến ngày 11/12/2026)  
* **Đề tài:** Automated Database Password Rotation with Secrets Manager (Group: Databases)  
* **Giảng viên hướng dẫn:** TS. Huỳnh Xuân Phụng  
* **Thành viên 1 (Hạ tầng AWS, KMS & Lambda Rotation):** Trần Đăng Thắng – MSSV: `24110333`  
* **Thành viên 2 (Ứng dụng Caching, CloudWatch & Kiểm thử):** Nguyễn Công Vinh – MSSV: `24110384`  

---

### 1. Nhật ký công việc Thành viên 1 (Trần Đăng Thắng – 24110333)

| Nhiệm vụ cụ thể đã thực hiện | Số giờ (Hours) | Dịch vụ AWS / Tài nguyên thao tác | Minh chứng (Commit) | Sự cố kỹ thuật gặp phải & Cách đã khắc phục |
| :--- | :---: | :--- | :--- | :--- |
| Nghiên cứu yêu cầu đề tài, tạo repo GitHub `aws-secrets-manager-password-rotation`, viết `README.md`, `.gitignore`, khung worklog và quy chuẩn Tagging Plan. | **3.0** | GitHub, Git CLI | [a3c56fa](https://github.com/thangdanglk-ui/aws-secrets-manager-password-rotation/commit/a3c56fa) | Máy tính lưu tài khoản Git cũ trong Windows Credential Manager -> đã xóa cache và đăng nhập lại bằng tài khoản `thangdanglk-ui`. |
| Viết template CloudFormation (`infra/vpc-rds-foundation.yaml`) dựng mạng VPC, 3 Subnets, Security Group cổng 3306 nội bộ, RDS MySQL `db.t3.micro` và Secret ban đầu. | **2.5** | AWS CloudFormation, VPC, RDS, Secrets Manager | [a3c56fa](https://github.com/thangdanglk-ui/aws-secrets-manager-password-rotation/commit/a3c56fa) | Rà soát template phát hiện `DeletionPolicy` đặt sai trong `Properties` và mật khẩu mặc định bị lộ trong Git -> đã sửa về đúng cấp resource và bỏ mật khẩu mặc định. |
| Nghiên cứu sâu dịch vụ RDS, Secrets Manager, KMS, Lambda VPC và đối chiếu giới hạn tài nguyên của AWS Learner Lab (`us-east-1`, `LabRole`, ngân sách $100). | **3.0** | Amazon VPC, RDS, Secrets Manager, KMS, Lambda | [architecture_diagram_v1.md](../../docs/architecture/architecture_diagram_v1.md) (commit `8e3e136`) | Cần đặt RDS và Lambda trong cùng VPC -> đã tách dải CIDR: Public `10.0.1.0/24`, Private `10.0.2.0/24` và `10.0.3.0/24`. |
| Hoàn thiện `README.md`, worklog Tuần 1 và render sơ đồ kiến trúc v1 (PNG). | **0.5** | GitHub, Amazon VPC | [8e3e136](https://github.com/thangdanglk-ui/aws-secrets-manager-password-rotation/commit/8e3e136) | Không có sự cố đáng kể, chỉ chỉnh lại nội dung cho khớp với sơ đồ. |
| Triển khai stack CloudFormation trên AWS Learner Lab, kiểm tra RDS MySQL và Secret, chụp ảnh minh chứng tại `evidence/w1/` và stop RDS sau khi kiểm tra. | **1.5** | CloudFormation, RDS, Secrets Manager | [evidence/w1/](https://github.com/thangdanglk-ui/aws-secrets-manager-password-rotation/tree/main/evidence/w1) | CloudFormation hiện 2 stack -> kiểm tra Resources, xác định đúng stack của nhóm và giữ nguyên stack có sẵn của Lab. |
| **Tổng cộng** | **10.5 giờ** | *(Đạt yêu cầu tối thiểu ≥ 8.0 giờ/tuần/sinh viên)* | | |

---

### 2. Nhật ký công việc Thành viên 2 (Nguyễn Công Vinh – 24110384)

| Nhiệm vụ cụ thể đã thực hiện | Số giờ (Hours) | Dịch vụ AWS / Tài nguyên thao tác | Minh chứng (Commit) | Sự cố kỹ thuật gặp phải & Cách đã khắc phục |
| :--- | :---: | :--- | :--- | :--- |
| Nghiên cứu cơ chế caching secret trên ứng dụng (`aws-secretsmanager-caching`, TTL + invalidate khi lỗi 1045) và quy chuẩn `LabRole` / `LabInstanceProfile` trên Learner Lab. | **3.0** | IAM (`LabRole`, `LabInstanceProfile`), Secrets Manager, EC2 | [7e58b0a](https://github.com/thangdanglk-ui/aws-secrets-manager-password-rotation/commit/7e58b0a) | Chưa rõ EC2 lấy quyền đọc secret thế nào khi Learner Lab cấm tạo IAM Role mới -> xác định dùng `LabInstanceProfile` gắn vào EC2 và `LabRole` cho Lambda. |
| Vẽ sơ đồ kiến trúc v1 (Mermaid + hình ảnh) cho toàn hệ thống: tách Public Subnet (EC2) và Private Subnets (RDS + Lambda), thể hiện luồng đọc secret và luồng rotation. | **2.5** | Amazon VPC, EC2, RDS, Lambda, Secrets Manager, KMS | [27f1508](https://github.com/thangdanglk-ui/aws-secrets-manager-password-rotation/commit/27f1508) | Sơ đồ ban đầu gộp EC2 vào Private Subnet khiến ứng dụng không nhận được HTTP từ Internet -> đã tách EC2 sang Public Subnet (`10.0.1.0/24`). |
| Lập bảng giải trình lý do chọn từng dịch vụ AWS (VPC, RDS, Secrets Manager, KMS, Lambda, EC2, CloudWatch) và đối chiếu với giới hạn của AWS Learner Lab. | **2.0** | Secrets Manager, KMS, Lambda, CloudWatch | [27f1508](https://github.com/thangdanglk-ui/aws-secrets-manager-password-rotation/commit/27f1508) | Cần đảm bảo RDS và Lambda đặt cùng VPC để rotation kết nối nội bộ -> ghi rõ trong bảng giải trình. |
| Tạo khung thư mục `src/` (kèm `.gitkeep`) và rà soát cấu trúc repo. | **1.0** | — (cấu trúc repo) | [7e58b0a](https://github.com/thangdanglk-ui/aws-secrets-manager-password-rotation/commit/7e58b0a) | Thêm tệp `.gitkeep` để `src/` lưu vào repo. |
| **Tổng cộng** | **8.5 giờ** | *(Đạt yêu cầu tối thiểu ≥ 8.0 giờ/tuần/sinh viên)* | | |

---

### Những bỡ ngỡ, sai sót và bài học kinh nghiệm (Thành viên 1):
1. **Vị trí thuộc tính DeletionPolicy trong template:** Khi rà soát lại file CloudFormation, phát hiện `DeletionPolicy` bị đặt trong `Properties` (thuộc tính không hợp lệ của RDS) nên nếu deploy sẽ lỗi. Đã chuyển ra cấp resource và thêm `DeletionProtection: false` để việc dọn dẹp không bị chặn.
2. **Mật khẩu mặc định trong template:** Template ban đầu có `Default` cho mật khẩu RDS, nếu đẩy lên Git là lộ thông tin. Đã bỏ giá trị mặc định, bắt buộc nhập mật khẩu khi tạo stack.
3. **Nhắc nhở tắt RDS sau khi thử nghiệm:** RDS tính phí theo giờ nên sau khi kiểm tra và chụp ảnh minh chứng phải vào RDS Console bấm **Stop temporarily** để bảo vệ ngân sách $100.
4. **Xung đột tài khoản Git:** Máy tính lưu cache tài khoản Git cũ khiến `git push` bị lỗi, đã xóa trong Windows Credential Manager và đăng nhập lại `thangdanglk-ui`.

### Những bỡ ngỡ, sai sót và bài học kinh nghiệm (Thành viên 2):
1. **Dùng IAM Role thay vì Access Key:** Ứng dụng trên EC2 nên đọc secret qua IAM Role `LabInstanceProfile` gắn sẵn, không lưu Access Key trong mã nguồn hay file cấu hình.
2. **Vị trí mạng của EC2 và RDS:** EC2 cần ở Public Subnet để nhận HTTP từ Internet, còn RDS và Lambda phải ở Private Subnet cùng VPC để rotation kết nối nội bộ an toàn.
3. **Caching cần cân nhắc TTL:** Đọc secret ở mỗi request sẽ tốn chi phí và tăng độ trễ, nên cần cơ chế cache có thời hạn — sẽ triển khai cụ thể ở tuần sau.
