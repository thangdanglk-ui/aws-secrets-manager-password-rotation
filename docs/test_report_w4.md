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

## 2. Kết quả chạy lại Bộ Unit Test (10/10) và End-to-End 5 nhóm Endpoint (Ngày 29/12/2026)

* **Thời điểm thực hiện:** `02:12 – 02:14` sáng `29/12/2026` giờ VN (`2026-12-28 19:12 – 19:13 UTC`) trên EC2 `i-09f2fd4c0db03e43e` (`us-east-1`, Account `2249-8152-2404`).

### 2.1. Bộ kiểm thử tự động (`python3 -m unittest discover -s src/tests -v`)
* **Kết quả:** **`Ran 10 tests in 35.821s` – `OK`** (0 FAIL, 0 ERROR).
* **Phạm vi đạt:** 9 ca trong `src/tests/test_app_and_caching.py` (SecretCacheManager caching & invalidate, DatabaseClient retry + exponential backoff `0.2s/0.4s`, fail-fast với lỗi ngoài `1045`, Flask HTTP `500` không treo khi hết lượt retry, CloudWatch structured logger) + 1 ca E2E in-process trong `src/tests/test_e2e_endpoints.py`.
* **Minh chứng:** [evidence/w4/tv2_unittest_10_10.png](../evidence/w4/tv2_unittest_10_10.png)

### 2.2. Kiểm thử End-to-End 5 nhóm Endpoint Flask với RDS MySQL thật (`--spawn-server`)
* **Kết quả:** **`ALL 5 ENDPOINT GROUPS PASSED E2E VERIFICATION`** (11 bước thực thi từ `19:13:06.971 UTC` đến `19:13:10.793 UTC`, tổng thời gian ~`3.82 giây`).
* **Thông số ghi nhận thực tế:**
  * Credentials lấy động qua `IAM Role: LabRole` (`LabInstanceProfile`), không dùng Access Key.
  * `POST /init-db` -> `HTTP 200` (`initialized`); `GET /db-check` -> `HTTP 200` (`ok: 1`, `mysql_version: 8.0.46-eol-2-rds.20260908`, `refreshes: 0`, `total_reads: 2`).
  * `POST /cache/invalidate` -> `HTTP 200` (`invalidated`, `refreshes: 1`).
  * Chu trình CRUD `/items`: `POST` rỗng -> `400 bad_request`; `POST` hợp lệ -> `201` (`id=5`, `W3-E2E-Item`); `GET /items` -> `200` (`count: 1`); `GET /items/5` -> `200`; `PUT /items/5` -> `200` (`W3-E2E-Item-Updated`); `DELETE /items/5` -> `200` (`deleted`); `GET /items/5` sau khi xóa -> `404 not_found`.
* **Minh chứng:** [evidence/w4/tv2_e2e_final.png](../evidence/w4/tv2_e2e_final.png)

---

## 3. Kiểm chứng Ứng dụng tự phục hồi sau Rotation (Ngày 29/12/2026)

* **Thời điểm thực hiện:** `02:17 – 02:22` sáng `29/12/2026` giờ VN (`2026-12-28 19:17 – 19:22 UTC`) trên EC2 `i-09f2fd4c0db03e43e` (`us-east-1`, Account `2249-8152-2404`).
* **Cơ chế kích hoạt rotation thực tế:** Sau khi bật lại Lab/RDS/EC2, TV2 bấm **Rotate secret immediately** trên Console trong lúc vẫn còn bản `81d8a38b…` mang nhãn `AWSPENDING` (chưa hoàn tất từ kỳ trước). Secrets Manager trả thông báo *"A previous rotation isn't complete. That rotation will be reattempted."* và **tự động retry hoàn tất bản `81d8a38b…`** lúc `2026-12-28 19:18:13 UTC`:
  * Version mới `AWSCURRENT`: `81d8a38b-901c-40c0-b442-3663d8d5df92` (`Created on: December 28, 2026 at 19:18:13 UTC`).
  * Version cũ `AWSPREVIOUS`: `f41aef90-8d5a-44ee-992a-7b26442da83b` (`Created on: December 25, 2026 at 05:19:01 UTC`).
  * Không còn nhãn `AWSPENDING`; sau khi kiểm tra cửa sổ ngày 30/12 (xem ghi chú bên dưới), đã khôi phục lịch về **`rate(7 days)`** (`Last rotated date: Mon, Dec 28, 2026 at 19:18:14 UTC`, `Next rotation date: Tue, Jan 5, 2027 at 00:59:59 UTC`).
  * **Xác minh CloudWatch Logs Lambda `/aws/lambda/lambda-rotation-mysql`** (`2026-12-28T19:18:13–14Z`): đủ 4 bước chuẩn (`createSecret` `654.79 ms` -> `setSecret: RDS MySQL password updated for user admin` `139.04 ms` -> `testSecret: connection with AWSPENDING succeeded` `100.16 ms` -> `finishSecret: AWSCURRENT moved & AWSPENDING removed from 81d8a38b…` `175.74 ms`; tổng thời gian Lambda ~**`1.07 giây`**).
  * **Ghi nhận trung thực về cửa sổ `cron(0 19 29 12 ? *)` (02:00–03:00 sáng 30/12 giờ VN):** TV2 đã bật RDS `Available` và đặt `cron(0 19 29 12 ? *)` (`Duration=1h`, `RotateImmediately=False`), nhưng do `19:00 UTC 29/12` chỉ cách `LastRotatedDate` (`19:18:14 UTC 28/12`) **23 giờ 41 phút** (chưa đủ chu kỳ tối thiểu 24 giờ), AWS Secrets Manager không kích hoạt thêm kỳ rotation mới trong cửa sổ này; TV2 đã đổi lịch về lại `rate(7 days)` và dừng tài nguyên.
* **Số liệu đo lường phục hồi kết nối của ứng dụng (`test_crud_and_rotation.py --mode rotation`, `SECRET_CACHE_TTL_SECONDS=3600`):**
  * **Trước rotation (`19:17:17.020 UTC`):** `Pre-rotation DB check: {'ok': 1, 'mysql_version': '8.0.46-eol-2-rds.20260908'}`; `total_reads: 1`, `refreshes: 0`.
  * **Sau rotation (`19:18:57.084 UTC` -> `19:19:01.923 UTC`):**
    * Request dùng mật khẩu cũ trong cache gặp đúng **1 lần lỗi `1045`** lúc `19:18:57.196 UTC`, ghi log có cấu trúc `[APP_MYSQL_1045_RETRY]` (`attempt: 1/2`, `backoff_seconds: 0.5`).
    * Sau backoff `0.50s` (`19:18:57.697 UTC`), gọi `invalidate()` -> `refresh_secret_now()` nạp `AWSCURRENT` mới (`81d8a38b…`) và mở lại kết nối RDS thành công lúc `19:19:01.923 UTC` (`Post-rotation DB check: {'ok': 1, ...}`, `total_reads: 3`, `refreshes: 1`).
    * **Tổng độ trễ phục hồi đo từ timestamp log:** **`4.84 giây`** (từ `19:18:57.084` đến `19:19:01.923 UTC`, gồm `0.50s` backoff và `~4.2s` làm mới `aws-secretsmanager-caching` + kết nối lại MySQL).
* **Minh chứng:** [evidence/w4/tv2_app_recover_w4.png](../evidence/w4/tv2_app_recover_w4.png) · [evidence/w4/tv2_secret_versions_w4.png](../evidence/w4/tv2_secret_versions_w4.png) · [evidence/w4/tv2_rotation_schedule_w4.png](../evidence/w4/tv2_rotation_schedule_w4.png) · [evidence/w4/tv2_lambda_rotation_logs_w4.png](../evidence/w4/tv2_lambda_rotation_logs_w4.png)

---

## 4. Kiểm chứng CloudWatch Metric Filter & Alarm ứng dụng (Ngày 29/12/2026)

* **Mục đích:** Kiểm chứng có chủ đích chuỗi sự kiện `Structured Log -> Metric Filter -> Custom Metric -> CloudWatch Alarm` bằng sự kiện giả lập `source: manual_alarm_verification` (không phải sự cố thật).
* **Thao tác & Kết quả thực tế:**
  * Chạy `python3 cloudwatch_logger.py --event APP_MYSQL_1045_EXHAUSTED` đẩy log vào Log Group `/aws/ec2/password-rotation-app` (stream `ec2-flask-app`).
  * Metric Filter `AppMysql1045ExhaustedFilter` khớp chuỗi `"APP_MYSQL_1045_EXHAUSTED"`, tăng chỉ số `AppMysql1045ExhaustedCount` (namespace `PasswordRotation/Application`) >= 1.
  * CloudWatch Alarm **`pwrot-app-mysql-1045-exhausted`** chuyển sang trạng thái **`In alarm`** lúc **`2026-12-28 19:20:16 UTC`** (`02:20:16` sáng `29/12` giờ VN).
* **Minh chứng:** [evidence/w4/tv2_app_alarm_w4.png](../evidence/w4/tv2_app_alarm_w4.png)

---

## 5. Xác nhận dừng tài nguyên sau kiểm thử & sau khi quay Video Demo

* Sau phiên kiểm thử ngày `29–30/12/2026`, TV2 đã dừng EC2 `i-09f2fd4c0db03e43e` (`Stopped`) và `Stop temporarily` cho RDS `rds-mysql-password-rotation` (chuyển sang `Stopped temporarily` lúc `03:08` sáng `30/12/2026`): [evidence/w4/tv2_ec2_stopped_29_12.png](../evidence/w4/tv2_ec2_stopped_29_12.png) · [evidence/w4/tv2_rds_stopping_29_12.png](../evidence/w4/tv2_rds_stopping_29_12.png) · [evidence/w4/tv2_rds_stopped_30_12.png](../evidence/w4/tv2_rds_stopped_30_12.png).
* Ngay sau khi hoàn tất quay Video Demo cuối kỳ (ngày `01/01/2027`, lúc `13:32 – 13:38` giờ VN), TV2 tiếp tục dừng chốt cuối kỳ cả EC2 `i-09f2fd4c0db03e43e` (`Stopped`) và RDS `rds-mysql-password-rotation` (chuyển sang `Stopped temporarily` lúc `13:32` ngày `01/01/2027`): [evidence/w4/tv2_ec2_stopped.png](../evidence/w4/tv2_ec2_stopped.png) · [evidence/w4/tv2_rds_stopped.png](../evidence/w4/tv2_rds_stopped.png).
