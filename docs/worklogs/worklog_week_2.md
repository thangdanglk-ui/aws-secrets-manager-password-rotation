# Appendix B – Weekly Worklog (Tuần 2)

* **Tuần thực hiện:** Tuần 2 (Từ ngày 08/12/2026 đến ngày 14/12/2026)  
* **Đề tài:** Automated Database Password Rotation with Secrets Manager (Group: Databases)  
* **Giảng viên hướng dẫn:** TS. Huỳnh Xuân Phụng  
* **Thành viên 1 (Hạ tầng AWS, KMS & Lambda Rotation):** Trần Đăng Thắng – MSSV: `24110333`  
* **Thành viên 2 (Ứng dụng Caching, CloudWatch & Kiểm thử):** Nguyễn Công Vinh – MSSV: `24110384`  

---

### 2. Nhật ký công việc Thành viên 2 (Nguyễn Công Vinh – 24110384)

| Ngày làm | Nhiệm vụ cụ thể đã thực hiện | Số giờ (Hours) | Dịch vụ AWS / Tài nguyên thao tác | Minh chứng (Link Git / File) | Sự cố kỹ thuật gặp phải & Cách đã khắc phục |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `[Chờ cập nhật]` | Viết ứng dụng Python đọc secret qua `aws-secretsmanager-caching`, kết nối RDS MySQL. | **2.5** | Secrets Manager, EC2 (`LabInstanceProfile`), RDS | [app.py](../../src/app.py), [secret_cache.py](../../src/secret_cache.py), [requirements.txt](../../src/requirements.txt) | `[Bổ sung thực tế khi chạy trên EC2]` |
| `[Chờ cập nhật]` | Test chu kỳ CRUD đầy đủ (Create, Read, Update, Delete) trên RDS MySQL. | **2.0** | EC2, Amazon RDS MySQL | [test_crud_and_rotation.py](../../src/test_crud_and_rotation.py) *(bổ sung log + ảnh vào `evidence/w2/`)* | `[Bổ sung thực tế khi chạy trên EC2]` |
| `[Chờ cập nhật]` | Test cache invalidate: xoay vòng mật khẩu, gặp `1045`, xóa cache, đọc secret mới và kết nối lại. | **2.0** | Secrets Manager, Lambda Rotation, RDS | *(bổ sung log trước/sau + ảnh vào `evidence/w2/`)* | `[Bổ sung thực tế khi test rotation]` |
| `[Chờ cập nhật]` | Xử lý lỗi `1045` trong code: bắt exception `OperationalError(1045)`, invalidate cache, retry với secret mới và exponential backoff hợp lý. | **1.5** | Python (`PyMySQL`, `aws-secretsmanager-caching`) | [db.py](../../src/db.py), [test_app_and_caching.py](../../src/tests/test_app_and_caching.py) | Cần giới hạn số lần retry (`max_attempts`) kèm backoff tránh lặp vô hạn nếu DB lỗi xác thực thật -> đã xử lý và kiểm chứng bằng unit test. |
| `[Chờ cập nhật]` | Tổng hợp worklog và minh chứng Tuần 2. | **1.0** | GitHub, `evidence/w2/` | [worklog_week_2.md](./worklog_week_2.md) | — |
| **Tổng cộng** | **Tổng số giờ làm việc của Thành viên 2 (Tuần 2)** | **9.0 giờ** | *(Đạt yêu cầu tối thiểu ≥ 8.0 giờ/tuần/sinh viên)* | | |
