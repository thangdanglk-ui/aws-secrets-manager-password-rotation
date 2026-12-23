# Appendix A – Weekly Worklog (Tuần 3)

* **Tuần thực hiện:** Tuần 3 (Từ ngày 19/12/2026 đến ngày 25/12/2026)  
* **Đề tài:** Automated Database Password Rotation with Secrets Manager (Group: Databases)  
* **Giảng viên hướng dẫn:** TS. Huỳnh Xuân Phụng  
* **Thành viên 1 (Hạ tầng AWS, Rotation tự động, CloudWatch & Kiến trúc v2):** Trần Đăng Thắng – MSSV: `24110333`  
* **Thành viên 2 (Ứng dụng Caching, Kiểm thử End-to-end & CloudWatch ứng dụng):** Nguyễn Công Vinh – MSSV: `24110384`  

---

### 1. Nhật ký công việc Thành viên 1 (Trần Đăng Thắng – 24110333)

> *(Thành viên 1 cập nhật phần này khi gộp nhánh Tuần 3 – dự kiến 10.0 giờ).*

| Ngày làm | Nhiệm vụ cụ thể đã thực hiện | Số giờ (Hours) | Dịch vụ AWS / Tài nguyên thao tác | Minh chứng (Commit / File) | Sự cố kỹ thuật gặp phải & Cách đã khắc phục |
| :--- | :--- | :---: | :--- | :--- | :--- |
| *(Thành viên 1 cập nhật)* | | | | | |
| **Tổng cộng** | **Tổng số giờ làm việc của Thành viên 1 (Tuần 3)** | **10.0 giờ (dự kiến)** | *(Đạt yêu cầu tối thiểu ≥ 8.0 giờ/tuần/sinh viên)* | | |

---

### 2. Nhật ký công việc Thành viên 2 (Nguyễn Công Vinh – 24110384)

> **Môi trường kiểm thử riêng của TV2:** AWS Academy Learner Lab Account ID `2249-8152-2404` (Region `us-east-1`), EC2 instance `i-09f2fd4c0db03e43e` (`ec2-app-password-rotation`, gắn `LabInstanceProfile`), RDS `rds-mysql-password-rotation` và Secret `rds-db-credentials-app` (lịch rotation tự động 7 ngày hẹn lúc `04:47 UTC` / `11:47` giờ VN ngày `25/12/2026`).

| Ngày làm | Nhiệm vụ cụ thể đã thực hiện | Số giờ (Hours) | Dịch vụ AWS / Tài nguyên thao tác | Minh chứng (Link Git / File) | Sự cố kỹ thuật gặp phải & Cách đã khắc phục |
| :--- | :--- | :---: | :--- | :--- | :--- |
| **20/12/2026** | Viết script kiểm thử End-to-End cả 5 nhóm endpoint Flask (`/health`, `/init-db`, `/db-check`, `/cache/invalidate`, CRUD `/items`) tích hợp cả vào `unittest` cục bộ và chế độ `--spawn-server` chạy trực tiếp trên EC2. | **2.5** | EC2 (`i-09f2fd4c0db03e43e`), Secrets Manager, RDS MySQL | [75deefa](https://github.com/thangdanglk-ui/aws-secrets-manager-password-rotation/commit/75deefa) · [test_e2e_endpoints.py](../../src/tests/test_e2e_endpoints.py) · [e2e_endpoints.png](../../evidence/w3/e2e_endpoints.png) | Trên SSM Session Manager chỉ mở được 1 phiên terminal nên khó vừa chạy `app.py` vừa bắn `curl` -> bổ sung cờ `--spawn-server` dùng `werkzeug.serving.make_server` trong background thread; đã chạy PASS đủ 5 nhóm endpoint với RDS thật (`id=4`, `404 after delete`). |
| **21/12/2026** | Bổ sung unit test tình huống hết lượt retry khi lỗi MySQL `1045` kéo dài ở cả tầng `DatabaseClient` và HTTP Flask (`/db-check`, `/items`), xác nhận ném lỗi rõ ràng (`HTTP 500`), không treo request và đúng chuỗi exponential backoff. | **1.5** | Python (`unittest`, `PyMySQL`, `Flask`) | [c51ddb4](https://github.com/thangdanglk-ui/aws-secrets-manager-password-rotation/commit/c51ddb4) · [test_app_and_caching.py](../../src/tests/test_app_and_caching.py) · [test_retry_exhausted.png](../../evidence/w3/test_retry_exhausted.png) | Cần đảm bảo lỗi mạng khác (như `2003`) không bị retry nhầm làm chậm phản hồi -> bổ sung thêm test `test_non_1045_error_fails_fast`; chạy trên EC2 đạt **10/10 tests PASS** (`36.231s`). |
| **22/12/2026** | Cấu hình cảnh báo CloudWatch cho ứng dụng: chuẩn hóa log sự kiện `[APP_MYSQL_1045_RETRY]` & `[APP_MYSQL_1045_EXHAUSTED]` (không lộ password), viết `cloudwatch_logger.py` và CloudFormation `infra/app-monitoring.yaml` (Log Group, Metric Filters, Alarm `pwrot-app-mysql-1045-exhausted`). | **1.0** | CloudFormation, CloudWatch Logs, Metric Filter, CloudWatch Alarm | [9d26c57](https://github.com/thangdanglk-ui/aws-secrets-manager-password-rotation/commit/9d26c57) · [app-monitoring.yaml](../../infra/app-monitoring.yaml) · [app_cw_emit_1045.png](../../evidence/w3/app_cw_emit_1045.png) · [app_alarm_in_alarm.png](../../evidence/w3/app_alarm_in_alarm.png) | Ứng dụng chạy trên EC2 không tự động đẩy stdout lên CloudWatch như Lambda -> viết `CloudWatchStructuredLogger` gọi `logs:PutLogEvents` qua `LabInstanceProfile`; đã deploy stack và kiểm chứng Alarm `pwrot-app-mysql-1045-exhausted` chuyển trạng thái **In alarm**. |
| **23/12/2026** | Bổ sung tài liệu Kiến trúc v2 phần ứng dụng (sơ đồ sequence luồng `Cache -> DB -> 1045 -> Backoff -> Invalidate -> Retry -> CloudWatch Alarm`, bảng 5 nhóm endpoint) và cập nhật `README.md`, `src/README.md`. | **1.0** | GitHub, Mermaid Architecture Docs | [091b760](https://github.com/thangdanglk-ui/aws-secrets-manager-password-rotation/commit/091b760) · [architecture_v2.md](../architecture/architecture_v2.md) · [README.md](../../README.md) | Thống nhất tên Log Group `/aws/ec2/password-rotation-app` và Metric Namespace `PasswordRotation/Application` khớp giữa code, template YAML và tài liệu kiến trúc v2. |
| **25/12/2026** | Kiểm tra End-to-End sau lần rotation tự động theo lịch 7 ngày (`04:47 UTC` / `11:47` VN ngày 25/12 trên tài khoản `2249-8152-2404`): xác nhận app gặp `1045`, tự invalidate cache, đọc `AWSCURRENT` mới và phục hồi CRUD + toàn bộ endpoint. | **2.0** | Secrets Manager, Lambda Rotation, EC2, RDS MySQL, CloudWatch | *(chờ cập nhật ảnh `evidence/w3/app_recover_after_auto_rotation.png` ngày 25/12)* | `[Cập nhật sau khi chạy kiểm chứng ngày 25/12]` |
| **25/12/2026** | Tổng hợp worklog, kiểm tra toàn bộ ảnh minh chứng full-screen trong `evidence/w3/` và rà soát liên kết GitHub trước khi nộp. | **1.0** | GitHub, `evidence/w3/` | [worklog_week_3.md](./worklog_week_3.md) | `[Cập nhật sau khi hoàn tất rà soát link]` |
| **Tổng cộng** | **Tổng số giờ làm việc của Thành viên 2 (Tuần 3)** | **9.0 giờ** | *(Đạt yêu cầu tối thiểu ≥ 8.0 giờ/tuần/sinh viên)* | | |
