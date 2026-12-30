# Checklist ảnh minh chứng Tuần 4 – Thành viên 1 (TV1)

> **Tài khoản:** `0438-4072-4239` – **Region:** `us-east-1`  
> **Thư mục lưu ảnh:** `evidence/w4/`  
> **Quy ước tên file:** `tv1_<số thứ tự>_<nội dung>_<ngày chụp>.png` (ví dụ `tv1_01_secret_schedule_28dec.png`).  
> **Trạng thái cập nhật lúc `11:42 +07` ngày 30/12/2026:** đã có 6 ảnh trong `evidence/w4/` (5 ảnh ngày 28/12 và ảnh Versions sau rotation ngày 29/12). Các ảnh còn thiếu đang chờ phiên Lab ngắn tiếp theo để chụp bổ sung.

---

## 1. Yêu cầu bắt buộc cho mọi ảnh

- [ ] Chụp **full-screen**, không cắt, không crop; thấy rõ **Account ID** và **Region `us-east-1`** trên thanh điều hướng AWS.
- [ ] Thấy **ngày/giờ trên máy** (taskbar hoặc đồng hồ hệ thống) để chứng minh thời điểm chụp.
- [ ] Ảnh sắc nét, đọc được nội dung chính; không bị hộp thoại/che khuất.
- [ ] **Tuyệt đối không** để lộ mật khẩu RDS, `SecretString`, Access Key, Secret Access Key hoặc Session Token.
- [ ] Không mở tab **Secret value** khi chụp; chỉ chụp tab **Rotation**, **Versions**, **CloudWatch Logs**, **SNS**, **EC2/RDS**, **Cost Explorer**, **CloudFormation**.
- [ ] Định dạng `.png` (ưu tiên) hoặc `.jpg`; không đặt tên có dấu tiếng Việt/khoảng trắng.
- [ ] Mỗi ảnh chỉ minh chứng một nhóm nội dung rõ ràng; nếu một màn hình không đủ, chụp thành 2 ảnh riêng thay vì ghép/cắt.
- [ ] Ghi lại **thời điểm chụp thực tế** vào worklog Tuần 4 và bảng theo dõi bên dưới.

---

## 2. Danh sách ảnh bắt buộc (P0)

| STT | Tên file dự kiến | Thời điểm chụp | Nội dung bắt buộc thấy trong ảnh | Trạng thái |
| :---: | :--- | :--- | :--- | :---: |
| 1 | `tv1_01_secret_schedule_28dec.png` | 28/12/2026 | Secrets Manager → `rds-db-credentials-app` → tab **Rotation**: `RotationEnabled`, `cron(0 13 29 12 ? *)`, `Duration = 1h`, `NextRotationDate = 29/12/2026 20:59:59 +07:00`, `LastRotatedDate = 25/12/2026 07:38:38 +07:00`, không hiện mật khẩu | ☑ Đã chụp 28/12 |
| 2 | `tv1_02_testsecret_logs_28dec.png` | 28/12/2026 | CloudWatch → Log groups → `/aws/lambda/lambda-rotation-mysql` → stream mới nhất: các dòng `testSecret: connection with AWSPENDING succeeded` (08:15:52, 08:34:25, 08:35:28 +07) | ☑ Đã chụp 28/12 |
| 3 | `tv1_03_ec2_stopped_28dec.png` | 28/12/2026 | EC2 → Instances → `i-05129520536239757` (`ec2-app-password-rotation`): trạng thái `Stopped` | ☑ Đã chụp 28/12 |
| 4 | `tv1_04_rds_stopped_28dec.png` | 28/12/2026 | RDS → Databases → `rds-mysql-password-rotation`: trạng thái `Stopped`, engine MySQL, class `db.t3.micro` | ☑ Đã chụp 28/12 |
| 5 | `tv1_05_sns_confirmed_28dec.png` | 28/12/2026 | SNS → Topics → `pwrot-rotation-alerts` → Subscriptions: subscription email `24110333@student.hcmute.edu.vn` trạng thái `Confirmed`, `SubscriptionsConfirmed = 1`, `Pending = 0` | ☑ Đã chụp 28/12 |
| 6 | `tv1_06_ec2_rds_running_29dec.png` | 29/12/2026, trước 20:00 | EC2 `i-05129520536239757` đang `Running` và RDS `rds-mysql-password-rotation` đang `Available` trước cửa sổ rotation (có thể chụp 2 ảnh riêng nếu một màn hình không đủ) | ☒ Không chụp kịp trước cửa sổ; đã xác nhận bằng API: RDS `available` lúc 19:52:16, EC2 `running` |
| 7 | `tv1_07_secret_before_window_29dec.png` | 29/12/2026, trước 20:00 | Secrets Manager → tab Rotation: lịch `cron(0 13 29 12 ? *)`, `NextRotationDate` khung 29/12/2026, version hiện tại vẫn là `66b95630…` (`AWSCURRENT`), không có `AWSPENDING` | ☒ Không chụp riêng; đối chiếu bằng `tv1_01_secret_schedule_28dec.png` và snapshot API trước cửa sổ |
| 8 | `tv1_08_rotation_logs_success_29dec.png` | 29/12/2026, sau khi rotation xong | CloudWatch Logs `/aws/lambda/lambda-rotation-mysql`, stream của kỳ 29/12: đủ 4 bước `createSecret`, `setSecret`, `testSecret`, `finishSecret` (cùng RequestId) và không có dòng ERROR | ☐ Chưa chụp được (ảnh thử bị che/nhiễu, đã xóa); chờ phiên Lab ngắn để chụp lại |
| 9 | `tv1_09_rotation_versions_after_29dec.png` | 30/12/2026 02:37 (ảnh chụp lại; dữ liệu ngày 29/12) | Secrets Manager → `rds-db-credentials-app` → tab **Versions**: version mới `ab489a1d…` mang `AWSCURRENT`, version `66b95630…` chuyển thành `AWSPREVIOUS`, không còn `AWSPENDING`; không mở Secret value | ☑ Đã chụp (xem `evidence/w4/tv1_09_rotation_versions_after_29dec.png`) |
| 10 | `tv1_10_rotation_schedule_reset_29dec.png` | 29/12/2026, sau khi đổi lịch về 7 ngày | Secrets Manager → tab Rotation: `AutomaticallyAfterDays = 7`, `NextRotationDate` sau `01/01/2027`, `LastRotatedDate` ngày 29/12/2026 | ☐ Chờ phiên Lab ngắn để chụp |
| 11 | `tv1_11_ec2_stopped_after_29dec.png` | 29/12/2026, sau cleanup | EC2 `i-05129520536239757` trạng thái `Stopped` sau buổi kiểm chứng | ☐ Chờ phiên Lab ngắn để chụp (API xác nhận `stopped` lúc 02:35:53 ngày 30/12) |
| 12 | `tv1_12_rds_stopped_after_29dec.png` | 29/12/2026, sau cleanup | RDS `rds-mysql-password-rotation` trạng thái `Stopped` sau buổi kiểm chứng | ☐ Chờ phiên Lab ngắn để chụp (snapshot API lúc 20:30:07 ngày 29/12 và 02:35:18 ngày 30/12 xác nhận `stopped`) |
| 13 | `tv1_13_cost_explorer_service.png` | 30/12/2026 | Cost Explorer → chi phí tháng 12/2026 nhóm theo **Service**: thấy tổng chi phí, RDS, VPC, Secrets Manager, EC2, CloudWatch; thấy rõ ngày chụp | ☐ Chưa chụp |
| 14 | `tv1_14_cost_explorer_tag.png` | 30/12/2026 | Cost Explorer nhóm theo tag `Project`/`Owner` (hoặc ảnh Tag Editor/Resource Groups nếu Cost Explorer không hỗ trợ tag) – ghi chú rõ nguồn ảnh | ☐ Chưa chụp |

---

## 3. Ảnh bổ sung/điểm cao (P1)

| STT | Tên file dự kiến | Thời điểm chụp | Nội dung cần thấy | Trạng thái |
| :---: | :--- | :--- | :--- | :---: |
| 15 | `tv1_15_cloudtrail_rotation_succeeded_29dec.png` | 29/12/2026 sau rotation | CloudTrail Event history: sự kiện `RotationStarted` / `RotationSucceeded` (hoặc `RotationFailed` nếu có sự cố) của `rds-db-credentials-app` trong ngày 29/12/2026 | ☐ Chưa chụp |
| 16 | `tv1_16_alarm_ok_after_rotation_29dec.png` | 29/12/2026 sau rotation | CloudWatch → Alarms → `pwrot-rotation-error-alarm` trạng thái `OK`; thấy `AlarmActions`/`OKActions` trỏ tới SNS topic | ☐ Chưa chụp |
| 17 | `tv1_17_sns_alarm_email_29dec.png` | 29/12/2026 (nếu chạy lại test Alarm) | Email SNS nhận được trong hộp thư `24110333@student.hcmute.edu.vn` (che thông tin nhạy cảm nếu có) – minh chứng luồng SNS hoạt động | ☐ Chưa chụp |
| 18 | `tv1_18_dashboard_overview.png` | 30/12/2026 | CloudWatch Dashboard `pwrot-overview-dashboard` (hoặc tên thực tế): widget Rotation Lambda, RotationErrors, RDS, App 1045 metrics | ☐ Chưa chụp |
| 19 | `tv1_19_sg_hardened.png` | 30/12/2026 | EC2 → Security Groups → Security Group của app: inbound rules sau hardening, không còn SSH `0.0.0.0/0` | ☐ Chưa chụp |
| 20 | `tv1_20_alarm_test_state.png` | 30/12/2026 (nếu test lại) | CloudWatch Alarm `pwrot-rotation-error-alarm` ở trạng thái `ALARM` trong lúc test log giả lập | ☐ Chưa chụp |
| 21 | `tv1_21_cleanup_final_cloudformation.png` | Sau khi quay video demo | CloudFormation các stack dự án ở trạng thái `DELETE_COMPLETE` (nếu thực hiện cleanup cuối kỳ) | ☐ Chưa chụp |
| 22 | `tv1_22_cleanup_final_resources.png` | Sau khi quay video demo | Xác nhận RDS/EC2/Secret không còn tồn tại hoặc đã xóa (nếu thực hiện cleanup cuối kỳ) | ☐ Chưa chụp |

---

## 4. Thứ tự chụp thực tế

### Ngày 28/12/2026 (có thể chụp ngay sau khi Start Lab)
1. `tv1_01_secret_schedule_28dec.png`
2. `tv1_02_testsecret_logs_28dec.png`
3. `tv1_03_ec2_stopped_28dec.png`
4. `tv1_04_rds_stopped_28dec.png`
5. `tv1_05_sns_confirmed_28dec.png`

### Ngày 29/12/2026, trước 20:00
6. `tv1_06_ec2_rds_running_29dec.png`
7. `tv1_07_secret_before_window_29dec.png`

### Ngày 29/12/2026, sau khi rotation xong
8. `tv1_08_rotation_logs_success_29dec.png`
9. `tv1_09_rotation_versions_after_29dec.png`
10. `tv1_15_cloudtrail_rotation_succeeded_29dec.png` (P1)
11. `tv1_16_alarm_ok_after_rotation_29dec.png` (P1)
12. `tv1_10_rotation_schedule_reset_29dec.png` (sau khi đổi lịch về 7 ngày)

### Ngày 29/12/2026, sau khi Stop tài nguyên
13. `tv1_11_ec2_stopped_after_29dec.png`
14. `tv1_12_rds_stopped_after_29dec.png`

### Ngày 30/12/2026
15. `tv1_13_cost_explorer_service.png`
16. `tv1_14_cost_explorer_tag.png`
17. `tv1_18_dashboard_overview.png`
18. `tv1_19_sg_hardened.png`
19. `tv1_17_sns_alarm_email_29dec.png` / `tv1_20_alarm_test_state.png` nếu chạy lại test Alarm

### Sau khi quay video demo (nếu cleanup cuối kỳ)
20. `tv1_21_cleanup_final_cloudformation.png`
21. `tv1_22_cleanup_final_resources.png`

---

## 5. Bảng theo dõi tiến độ chụp ảnh

| Hạng mục | P0 bắt buộc | P1 bổ sung | Ghi chú |
| :--- | :---: | :---: | :--- |
| Ảnh lịch sử / trạng thái ngày 28/12 (`tv1_01`–`tv1_05`) | 5/5 | – | Đã chụp đủ 5 ảnh ngày 28/12 |
| Ảnh trước cửa sổ 29/12 (`tv1_06`–`tv1_07`) | 0/2 | – | Không chụp kịp trước cửa sổ; đã đối chiếu bằng API và ảnh `tv1_01` |
| Ảnh rotation thành công (`tv1_08`–`tv1_09`) | 1/2 | `tv1_15`, `tv1_16` | Đã có `tv1_09`; còn `tv1_08` (log) chờ chụp lại, `tv1_15`/`tv1_16` chưa chụp |
| Ảnh lịch sau rotation (`tv1_10`) | 0/1 | – | API đã xác nhận lịch 7 ngày; chờ chụp |
| Ảnh cleanup sau 29/12 (`tv1_11`–`tv1_12`) | 0/2 | – | API xác nhận RDS/EC2 `stopped`; chờ chụp |
| Ảnh chi phí (`tv1_13`–`tv1_14`) | 0/2 | – | Chờ phiên Lab ngày 30/12 |
| Ảnh Dashboard/SG/SNS test (`tv1_18`–`tv1_20`) | – | 0/3 | Chưa chụp |
| Ảnh cleanup cuối kỳ (`tv1_21`–`tv1_22`) | – | 0/2 | Chỉ sau khi quay video xong |

---

## 6. Mẫu ghi chú minh chứng (dùng khi đưa vào báo cáo/worklog)

```text
- File: evidence/w4/tv1_08_rotation_logs_success_29dec.png
- Thời điểm chụp: 29/12/2026 __:__ +07:00
- Nội dung: CloudWatch Logs /aws/lambda/lambda-rotation-mysql, stream ...
- RequestId: ...
- Kết quả: đủ 4 bước createSecret → setSecret → testSecret → finishSecret
- Ghi chú: không có lỗi; rotation tự động trong cửa sổ 20:00–21:00
```
