# Báo cáo Kiểm thử Cuối kỳ – Thành viên 2 (Tuần 4)

> **Dự án:** Automated Database Password Rotation with Secrets Manager (Group: Databases – Mã nhóm 618)  
> **Người thực hiện:** Nguyễn Công Vinh – MSSV: `24110384` (Thành viên 2 – GitHub: `CongVinh12`)  
> **Môi trường kiểm thử riêng của TV2:** AWS Academy Learner Lab Account ID `2249-8152-2404` · Region `us-east-1`  
> **Tài nguyên kiểm thử:** EC2 `i-09f2fd4c0db03e43e` (`ec2-app-password-rotation`, gắn `LabInstanceProfile`), RDS `rds-mysql-password-rotation` (MySQL `8.0.46`, DB `appdb`), Secret `rds-db-credentials-app`, Lambda `lambda-rotation-mysql`, Log Group `/aws/ec2/password-rotation-app`, CloudWatch Alarm `pwrot-app-mysql-1045-exhausted`.  

---

## 1. Kiểm tra trạng thái môi trường ban đầu (Ngày 28/12/2026)

* **Thời điểm kiểm tra:** `Mon Dec 28 01:16:32 UTC 2026` (`08:16` giờ Việt Nam).
* **Phương thức kết nối:** AWS Systems Manager (SSM Session Manager) trên EC2 `i-09f2fd4c0db03e43e` (dùng IAM Role `LabRole` / `LabInstanceProfile`, không mở SSH và không in Secret value).
* **Minh chứng:** [evidence/w4/tv2_env_status.png](../evidence/w4/tv2_env_status.png)

| Hạng mục kiểm tra | Kết quả ghi nhận thực tế (28/12/2026) | Nhận xét / Hướng xử lý |
| :--- | :--- | :--- |
| **Account ID & Region** | `2249-8152-2404` · `us-east-1` | Khớp tài khoản Learner Lab riêng của TV2. |
| **RDS MySQL** | `rds-mysql-password-rotation` đã khởi động lại (`Start temporarily` -> `Backing-up` -> `Available`) | Sẵn sàng phục vụ các bài kiểm thử Tuần 4. |
| **EC2 Ứng dụng** | `i-09f2fd4c0db03e43e` (`Running`), SSM Session Manager hoạt động ổn định | Đã `git pull origin CongVinh` đồng bộ đầy đủ tài liệu & code Tuần 3. |
| **Secret & Lịch Rotation** | `RotationEnabled: True`; `RotationRules: {'AutomaticallyAfterDays': 1, 'ScheduleExpression': 'cron(0 5 * * ? *)'}` | `LastRotatedDate: 2026-12-25 05:19:02 UTC`; `NextRotationDate: 2026-12-28 23:59:59 UTC`. |
| **Các phiên bản Secret (`VersionIdsToStages`)** | `f41aef90…` (`AWSCURRENT`), `a8043c4c…` (`AWSPREVIOUS`), **`81d8a38b…` (`AWSPENDING`)** | Xuất hiện bản `81d8a38b…` còn nhãn `AWSPENDING`; **nghi ngờ/khả năng do** phiên Learner Lab không hoạt động trong kỳ xoay vòng ngày 26–27/12 nên bị SCP chặn (chưa kiểm tra CloudTrail/log để khẳng định nguyên nhân gốc). **Không xóa nhãn `AWSPENDING` thủ công**; sẽ kiểm tra CloudTrail và CloudWatch Logs `/aws/lambda/lambda-rotation-mysql` trong phiên ngày 29/12. |
| **Kế hoạch điều chỉnh lịch Rotation (29/12)** | `NextRotationDate` hiện tại (`28/12 23:59:59 UTC` = `06:59:59` sáng `29/12` giờ VN) rơi ngoài giờ theo dõi trực tiếp | Dự kiến lúc `02:00` sáng `29/12` giờ VN (`19:00 UTC` ngày `28/12`, khi RDS đang `Available`) sẽ cập nhật lịch sang `ScheduleExpression = cron(0 20 28 12 ? *)`, `Window duration = 1h`, `RotateImmediately = False` (cửa sổ `20:00–21:00 UTC` ngày `28/12` = `03:00–04:00` sáng `29/12` giờ VN có người theo dõi trực tiếp) để kiểm tra CloudWatch Logs & xem Lambda có xử lý bản `AWSPENDING` cũ (`81d8a38b…`) hay không. |
| **CloudWatch Alarm ứng dụng** | `pwrot-app-mysql-1045-exhausted` -> Trạng thái **`OK`** (cập nhật lần cuối `2026-12-23 15:31:43 UTC`) | Đã tự phục hồi từ `In alarm` về `OK` sau bài test giả lập Tuần 3; sẵn sàng kiểm chứng lại ở Mục 4. |

---

## 2. Kết quả chạy lại Bộ Unit Test (10/10) và End-to-End 5 nhóm Endpoint (Dự kiến 29/12/2026)

> *(Sẽ cập nhật kết quả đo thực tế, thời gian chạy và link ảnh `evidence/w4/tv2_unittest_10_10.png`, `evidence/w4/tv2_e2e_final.png` trong phiên làm việc ngày 29/12/2026.)*

---

## 3. Kiểm chứng Ứng dụng tự phục hồi sau Rotation (Dự kiến 29/12/2026)

> *(Sẽ cập nhật số liệu đo thực tế `refreshes: 0 -> 1`, độ trễ phục hồi, `AWSCURRENT`/`AWSPREVIOUS` mới và link ảnh `evidence/w4/tv2_app_recover_w4.png`, `evidence/w4/tv2_secret_versions_w4.png` trong phiên kiểm thử ngày 29/12/2026.)*

---

## 4. Kiểm chứng CloudWatch Metric Filter & Alarm ứng dụng (Dự kiến 29/12/2026)

> *(Sẽ cập nhật kết quả kiểm chứng sự kiện giả lập `[APP_MYSQL_1045_EXHAUSTED]` -> Alarm `pwrot-app-mysql-1045-exhausted` chuyển `In alarm` / History và link ảnh `evidence/w4/tv2_app_alarm_w4.png` trong phiên làm việc ngày 29/12/2026.)*
