# Appendix A – Weekly Worklog (Tuần 1)

* **Tuần thực hiện:** Tuần 1 (Từ ngày 01/12/2026 đến ngày 07/12/2026)  
* **Sinh viên thực hiện:** Trần Đăng Thắng  
* **MSSV:** 24110333  
* **Đề tài:** Automated Database Password Rotation with Secrets Manager  
* **Giảng viên hướng dẫn:** TS. Huỳnh Xuân Phụng  

---

### Bảng nhật ký công việc chi tiết

| Ngày làm | Nhiệm vụ cụ thể đã thực hiện | Số giờ (Hours) | Dịch vụ AWS / Tài nguyên thao tác | Minh chứng (Link Git / File ảnh) | Sự cố kỹ thuật gặp phải & Cách khắc phục |
| :--- | :--- | :---: | :--- | :--- | :--- |
| **01/12/2026** | Nghiên cứu tài liệu đồ án, phân tích yêu cầu Rubric của Thầy Phụng. Khởi tạo kho lưu trữ GitHub `aws-secrets-manager-password-rotation`, thiết lập cấu trúc thư mục dự án và viết `README.md` kèm quy chuẩn gắn thẻ Tagging Plan. | **3.0** | GitHub, Git CLI | [README.md](../../README.md), Commit đầu tiên trên repo Git | Cần cấu hình Git sao cho khớp định danh sinh viên; đã thiết lập `user.name` và `user.email` chuẩn trên máy tính. |
| **03/12/2026** | Thiết kế Sơ đồ kiến trúc hệ thống phiên bản 1 (Architecture Diagram v1). Lập bảng giải trình lý do lựa chọn các dịch vụ AWS đối chiếu với giới hạn của AWS Learner Lab (`us-east-1`, `LabRole`, budget $100). | **3.0** | Draw.io, AWS Architecture Icons | [architecture_diagram_v1.md](../architecture/architecture_diagram_v1.md) | Cần đảm bảo CSDL RDS phải phân bổ trên tối thiểu 2 Availability Zones khác nhau theo quy định DB Subnet Group của AWS -> Đã thiết kế 2 Private Subnet (`us-east-1a` và `us-east-1b`). |
| **05/12/2026** | Viết tệp mẫu mã nguồn hạ tầng tự động hóa AWS CloudFormation (`infra/vpc-rds-foundation.yaml`) để dựng mạng VPC (1 Public Subnet, 2 Private Subnet), Security Group nội bộ mở cổng 3306, CSDL RDS MySQL `db.t3.micro` và khởi tạo Secret đầu tiên trên Secrets Manager. | **2.5** | AWS CloudFormation, Amazon VPC, Amazon RDS, AWS Secrets Manager | [vpc-rds-foundation.yaml](../../infra/vpc-rds-foundation.yaml) | CloudFormation báo lỗi thiếu tham số DBSubnetGroup khi khởi tạo RDS -> Đã bổ sung tài nguyên `AWS::RDS::DBSubnetGroup` liên kết cả 2 Private Subnets. |
| **Tổng cộng** | **Tổng số giờ làm việc thực tế trong Tuần 1** | **8.5 giờ** | *(Đạt yêu cầu tối thiểu ≥ 8.0 giờ/tuần của Thầy Phụng)* | | |

---

### Đánh giá tiến độ hoàn thành Tuần 1:
* ✅ Đã hoàn thành 100% mục tiêu Checkpoint Tuần 1 theo đúng quy định của tài liệu hướng dẫn.
* ✅ Tài nguyên được định nghĩa hoàn toàn dưới dạng mã nguồn (Infrastructure as Code - IaC) sẵn sàng nạp vào CloudFormation.
* ✅ Toàn bộ mã nguồn, tài liệu thiết kế và nhật ký được lưu trữ đồng bộ trên Git.
