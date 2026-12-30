# Checklist ảnh minh chứng Tuần 4 – Thành viên 1 (TV1)

> **Tài khoản:** `0438-4072-4239` – **Region:** `us-east-1`  
> **Thư mục lưu ảnh:** `evidence/w4/`  
> **Quy ước tên file:** `tv1_<số thứ tự>_<nội dung>_<ngày chụp>.png` (ví dụ `tv1_01_secret_schedule_28dec.png`).  
> **Trạng thái cập nhật lúc `13:10 +07` ngày 30/12/2026:** đã có **27 tệp** trong `evidence/w4/` của TV1 (5 ảnh ngày 28/12, 1 ảnh Versions chụp 30/12 02:37, 20 ảnh chụp trong phiên 30/12 11:53–13:03 và 1 tệp audit tag `.txt`). Các ảnh còn thiếu là ảnh trước cửa sổ 29/12 (không chụp kịp, đã đối chiếu API), ảnh email SNS (không chạy lại test trong Tuần 4) và ảnh cleanup cuối kỳ (chỉ chụp sau khi quay video demo).

---

## 1. Yêu cầu bắt buộc cho mọi ảnh

- [x] Chụp **full-screen**, không cắt, không crop; thấy rõ **Account ID** và **Region `us-east-1`** trên thanh điều hướng AWS (các ảnh CloudTrail/Billing hiển thị `United States (N. Virginia)` hoặc `Global` + Account ID).
- [x] Thấy **ngày/giờ trên máy** (taskbar) để chứng minh thời điểm chụp.
- [x] Ảnh sắc nét, đọc được nội dung chính; không bị hộp thoại che khuất.
- [x] **Tuyệt đối không** để lộ mật khẩu RDS, `SecretString`, Access Key, Secret Access Key hoặc Session Token.
- [x] Không mở tab **Secret value** khi chụp; chỉ chụp tab **Rotation**, **Versions**, **CloudWatch Logs**, **SNS**, **EC2/RDS**, **Cost Explorer**, **CloudFormation**.
- [x] Định dạng `.png` (ưu tiên) hoặc `.txt` cho audit; không đặt tên có dấu tiếng Việt/khoảng trắng.
- [x] Mỗi ảnh chỉ minh chứng một nhóm nội dung rõ ràng; màn hình CloudWatch Logs quá dài được tách thành 3 ảnh `tv1_08a/08b/08c` thay vì ghép/cắt.
- [x] Ghi lại **thời điểm chụp thực tế** vào worklog Tuần 4 và bảng theo dõi bên dưới.

---

## 2. Danh sách ảnh bắt buộc (P0)

| STT | Tên file thực tế | Thời điểm chụp | Nội dung bắt buộc thấy trong ảnh | Trạng thái |
| :---: | :--- | :--- | :--- | :---: |
| 1 | `tv1_01_secret_schedule_28dec.png` | 28/12/2026 | Secrets Manager → `rds-db-credentials-app` → tab **Rotation**: `RotationEnabled`, `cron(0 13 29 12 ? *)`, `Duration = 1h`, `NextRotationDate = 29/12/2026 20:59:59 +07:00`, `LastRotatedDate = 25/12/2026 07:38:38 +07:00`, không hiện mật khẩu | ☑ Đã chụp 28/12 |
| 2 | `tv1_02_testsecret_logs_28dec.png` | 28/12/2026 | CloudWatch → Log groups → `/aws/lambda/lambda-rotation-mysql` → stream mới nhất: các dòng `testSecret: connection with AWSPENDING succeeded` (08:15:52, 08:34:25, 08:35:28 +07) | ☑ Đã chụp 28/12 |
| 3 | `tv1_03_ec2_stopped_28dec.png` | 28/12/2026 | EC2 → Instances → `i-05129520536239757` (`ec2-app-password-rotation`): trạng thái `Stopped` | ☑ Đã chụp 28/12 |
| 4 | `tv1_04_rds_stopped_28dec.png` | 28/12/2026 | RDS → Databases → `rds-mysql-password-rotation`: trạng thái `Stopped`, engine MySQL, class `db.t3.micro` | ☑ Đã chụp 28/12 |
| 5 | `tv1_05_sns_confirmed_28dec.png` | 28/12/2026 | SNS → Topics → `pwrot-rotation-alerts` → Subscriptions: subscription email `24110333@student.hcmute.edu.vn` trạng thái `Confirmed`, `SubscriptionsConfirmed = 1`, `Pending = 0` | ☑ Đã chụp 28/12 |
| 6 | `tv1_06_ec2_rds_running_29dec.png` | 29/12/2026, trước 20:00 | EC2 `i-05129520536239757` đang `Running` và RDS `rds-mysql-password-rotation` đang `Available` trước cửa sổ rotation | ☒ Không chụp kịp trước cửa sổ; đã xác nhận bằng API: RDS `available` lúc 19:52:16, EC2 `running` |
| 7 | `tv1_07_secret_before_window_29dec.png` | 29/12/2026, trước 20:00 | Secrets Manager → tab Rotation: lịch `cron(0 13 29 12 ? *)`, `NextRotationDate` khung 29/12/2026, version hiện tại vẫn là `66b95630…` (`AWSCURRENT`), không có `AWSPENDING` | ☒ Không chụp riêng; đối chiếu bằng `tv1_01_secret_schedule_28dec.png` và snapshot API trước cửa sổ |
| 8a | `tv1_08a_rotation_logs_create_set_29dec.png` | 30/12/2026 12:00 | Log stream `2026/12/29/[$LATEST]f932be0356e84900ba7253cd95821aa7`: `createSecret` 20:08:03.464, `setSecret` 20:08:03.737/.761, `testSecret` 20:08:03.908 (cột message bị cắt chữ ở mép phải) | ☑ Đã chụp (một phần `testSecret`) |
| 8b | `tv1_08b_rotation_logs_test_finish_29dec.png` | 30/12/2026 12:00 | Cùng stream: `testSecret` 20:09:34.300 (từ lần đổi lịch về 7 ngày) và `finishSecret` 20:08:04.173/.189 | ☑ Đã chụp |
| 8c | `tv1_08c_rotation_logs_finish_expanded_29dec.png` | 30/12/2026 12:03 | Cùng stream: mở rộng dòng `finishSecret` 20:08:04.173 với đầy đủ nội dung `finishSecret: AWSCURRENT moved to the new version`, dòng kế tiếp `finishSecret: AWSPENDING removed from ...`; dòng `testSecret` vẫn bị cắt | ☑ Đã chụp (bổ trợ cho 08a/08b) |
| 9 | `tv1_09_rotation_versions_after_29dec.png` | 30/12/2026 02:37 (dữ liệu ngày 29/12) | Secrets Manager → `rds-db-credentials-app` → tab **Versions**: version mới `ab489a1d…` mang `AWSCURRENT`, version `66b95630…` chuyển thành `AWSPREVIOUS`, không còn `AWSPENDING`; không mở Secret value | ☑ Đã chụp |
| 10 | `tv1_10_rotation_schedule_reset_29dec.png` | 30/12/2026 11:53 | Secrets Manager → tab Rotation: `7 days`, `Last rotated Dec 29 13:08:04 UTC`, `Next Jan 5 2027 23:59:59 UTC` (tức `2027-01-06 06:59:59 +07:00`) | ☑ Đã chụp |
| 11 | `tv1_11_ec2_stopped_after_29dec.png` | 30/12/2026 12:04 | EC2 `i-05129520536239757` (`ec2-app-password-rotation`, t3.micro) trạng thái `Stopped` sau buổi kiểm chứng | ☑ Đã chụp (instance cũ, trước khi CloudFormation thay thế lúc 12:08–12:09) |
| 11b | `tv1_11b_ec2_replaced_stopped_30dec.png` | 30/12/2026 12:20 | EC2 `i-0b0469f6e1efadf19` (`ec2-app-password-rotation`, t3.micro, `LabRole`, VPC `vpc-0538c104578bd19f1`) trạng thái `Stopped` – instance hiện tại sau khi cập nhật Security Group | ☑ Đã chụp |
| 12 | `tv1_12_rds_stopped_after_29dec.png` | 30/12/2026 12:04 | RDS `rds-mysql-password-rotation` trạng thái `Stopped temporarily`, `db.t3.micro`, MySQL Community, `us-east-1a` | ☑ Đã chụp |
| 13 | `tv1_13_cost_explorer_service.png` | 30/12/2026 12:36 | Cost Explorer `2026-12-01 → 2026-12-30`, Monthly, Group by `Service`: chart + bảng Cost and usage breakdown | ☑ Đã chụp |
| 13a | `tv1_13a_cost_explorer_service_params.png` | 30/12/2026 12:29 | Cost Explorer cùng tham số thời gian, phần đầu trang (Report parameters: `2026-12-01 → 2026-12-30`, Monthly, Service) | ☑ Đã chụp |
| 13b | `tv1_13b_billing_bills_dec.png` | 30/12/2026 12:27 | Billing → Bills tháng 12/2026 (đối chiếu số theo dõi chi phí) | ☑ Đã chụp |
| 13c | `tv1_13c_cost_breakdown.png` | 30/12/2026 12:39 | Cost and usage breakdown (Service) phần trên | ☑ Đã chụp |
| 13d | `tv1_13d_cost_breakdown_rows.png` | 30/12/2026 12:42 | Cost and usage breakdown (Service) phần các dòng chi tiết theo từng service | ☑ Đã chụp |
| 14 | `tv1_14b_cost_explorer_tag_no_tags.png` | 30/12/2026 13:03 | Cost Explorer Group by = `Tag`: ô chọn tag hiển thị **No tags** – xác nhận Cost Allocation Tags chưa được bật trong Learner Lab nên không thể nhóm chi phí theo tag; bổ sung `tv1_17_tag_audit.txt` (Resource Groups Tagging API) | ☑ Đã chụp + audit `.txt` |
| 17 | `tv1_17_tag_audit.txt` | 30/12/2026 13:03 | Kết quả `resourcegroupstaggingapi get_resources(Project=PasswordRotation)`: 23 tài nguyên gắn `Project=PasswordRotation`, `Owner=TranDangThang-24110333`; kèm trạng thái EC2/RDS/Alarm/Stack | ☑ Đã tạo (không phải ảnh) |

---

## 3. Ảnh bổ sung/điểm cao (P1)

| STT | Tên file thực tế | Thời điểm chụp | Nội dung cần thấy | Trạng thái |
| :---: | :--- | :--- | :--- | :---: |
| 15 | `tv1_15_cloudtrail_rotation_succeeded_29dec.png` | 30/12/2026 12:06 | CloudTrail Event history, Lookup `Event name = RotationSucceeded`: `RotationSucceeded` lúc `December 29, 2026, 20:08:04` (giờ máy +07), `secretsmanager.amazonaws.com` | ☑ Đã chụp |
| 15b | `tv1_15b_cloudtrail_rotation_started_29dec.png` | 30/12/2026 12:07 | CloudTrail Event history, Lookup `Event name = RotationStarted`: `RotationStarted` lúc `December 29, 2026, 20:08:01` (giờ máy +07) | ☑ Đã chụp |
| 16 | `tv1_16_alarm_ok_after_rotation_29dec.png` | 30/12/2026 12:05 | CloudWatch → Alarms → `pwrot-rotation-error-alarm` trạng thái `OK`, graph `RotationErrors >= 1 for 1 datapoint within 1 minute` | ☑ Đã chụp |
| 17 | `tv1_17_sns_alarm_email_29dec.png` | 29/12/2026 (nếu chạy lại test Alarm) | Email SNS nhận được trong hộp thư `24110333@student.hcmute.edu.vn` | ☒ Không chạy lại test; kế thừa kết quả Tuần 3 (4/4 SNS actions) và `tv1_05` |
| 18 | `tv1_18_dashboard_overview.png` | 30/12/2026 12:15 | CloudWatch Dashboard `pwrot-overview-dashboard` (stack `pwrot-dashboard`): tiêu đề, Account, Region, widget Alarm `OK`, Rotation Lambda invocations/errors/throttles, duration | ☑ Đã chụp |
| 18b | `tv1_18b_dashboard_widgets.png` | 30/12/2026 12:18 | Cùng dashboard: widget Rotation error metric (metric filter), RDS MySQL connections & CPU, Application EC2 CPU/status check, Rotation Lambda logs | ☑ Đã chụp |
| 19 | `tv1_19_sg_hardened.png` | 30/12/2026 12:12 | EC2 → Security Groups → `sg-00e95e583c7cd8f54` (`pwrot-app-ec2-AppSecurityGroup-…`): Inbound rules `SSH TCP 22` chỉ từ `10.0.0.0/16`, không còn `0.0.0.0/0` | ☑ Đã chụp |
| 20 | `tv1_20_alarm_test_state.png` | 30/12/2026 (nếu test lại) | CloudWatch Alarm ở trạng thái `ALARM` trong lúc test log giả lập | ☒ Không chạy lại test trong Tuần 4 |
| 21 | `tv1_21_cleanup_final_cloudformation.png` | Sau khi quay video demo | CloudFormation các stack dự án ở trạng thái `DELETE_COMPLETE` (nếu thực hiện cleanup cuối kỳ) | ☐ Chưa chụp (sau video demo) |
| 22 | `tv1_22_cleanup_final_resources.png` | Sau khi quay video demo | Xác nhận RDS/EC2/Secret không còn tồn tại hoặc đã xóa (nếu thực hiện cleanup cuối kỳ) | ☐ Chưa chụp (sau video demo) |

---

## 4. Thứ tự chụp thực tế

### Ngày 28/12/2026 (đã commit `36bfcfa`)
1. `tv1_01_secret_schedule_28dec.png` (09:30)
2. `tv1_02_testsecret_logs_28dec.png` (09:33)
3. `tv1_03_ec2_stopped_28dec.png` (09:35)
4. `tv1_04_rds_stopped_28dec.png` (09:36)
5. `tv1_05_sns_confirmed_28dec.png` (09:36)

### Ngày 29/12/2026, trước 20:00
6. `tv1_06_ec2_rds_running_29dec.png` – không chụp kịp
7. `tv1_07_secret_before_window_29dec.png` – không chụp riêng

### Ngày 29/12/2026, sau khi rotation xong
8. `tv1_09_rotation_versions_after_29dec.png` (chụp 30/12 02:37) – đã commit `36bfcfa`

### Phiên ngày 30/12/2026 (11:45–13:05 +07)
9. `tv1_10_rotation_schedule_reset_29dec.png` (11:53)
10. `tv1_08a_rotation_logs_create_set_29dec.png` (12:00)
11. `tv1_08b_rotation_logs_test_finish_29dec.png` (12:00)
12. `tv1_08c_rotation_logs_finish_expanded_29dec.png` (12:03)
13. `tv1_11_ec2_stopped_after_29dec.png` (12:04)
14. `tv1_12_rds_stopped_after_29dec.png` (12:04)
15. `tv1_16_alarm_ok_after_rotation_29dec.png` (12:05)
16. `tv1_15_cloudtrail_rotation_succeeded_29dec.png` (12:06)
17. `tv1_15b_cloudtrail_rotation_started_29dec.png` (12:07)
18. `tv1_19_sg_hardened.png` (12:12) – sau khi cập nhật stack `pwrot-app-ec2`
19. `tv1_18_dashboard_overview.png` (12:15) – sau khi tạo stack `pwrot-dashboard`
20. `tv1_18b_dashboard_widgets.png` (12:18)
21. `tv1_11b_ec2_replaced_stopped_30dec.png` (12:20) – instance mới của stack `pwrot-app-ec2`
22. `tv1_13b_billing_bills_dec.png` (12:27)
23. `tv1_13a_cost_explorer_service_params.png` (12:29)
24. `tv1_13_cost_explorer_service.png` (12:36)
25. `tv1_13c_cost_breakdown.png` (12:39)
26. `tv1_13d_cost_breakdown_rows.png` (12:42)
27. `tv1_14b_cost_explorer_tag_no_tags.png` (13:03)
28. `tv1_17_tag_audit.txt` (13:03–13:04)

### Sau khi quay video demo (nếu cleanup cuối kỳ)
29. `tv1_21_cleanup_final_cloudformation.png`
30. `tv1_22_cleanup_final_resources.png`

---

## 5. Bảng theo dõi tiến độ chụp ảnh

| Hạng mục | P0 bắt buộc | P1 bổ sung | Ghi chú |
| :--- | :---: | :---: | :--- |
| Ảnh lịch sử / trạng thái ngày 28/12 (`tv1_01`–`tv1_05`) | 5/5 | – | Đã chụp đủ 5 ảnh, đã commit `36bfcfa` |
| Ảnh trước cửa sổ 29/12 (`tv1_06`–`tv1_07`) | 0/2 | – | Không chụp kịp trước cửa sổ; đã đối chiếu bằng API và ảnh `tv1_01` |
| Ảnh rotation thành công (`tv1_08a–c`, `tv1_09`) | 4/4 | `tv1_15`, `tv1_15b`, `tv1_16` | Log tách 3 ảnh `08a/08b/08c` (một số dòng bị cắt mép phải do độ rộng màn hình, đã bù bằng ảnh mở rộng và API); CloudTrail + Alarm đã chụp |
| Ảnh lịch sau rotation (`tv1_10`) | 1/1 | – | Đã chụp 11:53 |
| Ảnh cleanup sau 29/12 (`tv1_11`, `tv1_11b`, `tv1_12`) | 2/2 | – | `tv1_11` là instance cũ trước khi bị CloudFormation thay thế; `tv1_11b` là instance hiện tại `i-0b0469f6e1efadf19` stopped |
| Ảnh chi phí (`tv1_13`, `tv1_13a–d`, `tv1_14b`) | 2/2 | – | Tag Cost Explorer không có dữ liệu (`No tags`); bù bằng `tv1_17_tag_audit.txt` |
| Ảnh Dashboard/SG (`tv1_18`, `tv1_18b`, `tv1_19`) | – | 3/3 | Đã chụp |
| SNS test lại (`tv1_17`, `tv1_20`) | – | 0/2 | Không chạy lại test cảnh báo trong Tuần 4; kế thừa kết quả Tuần 3 |
| Ảnh cleanup cuối kỳ (`tv1_21`–`tv1_22`) | – | 0/2 | Chỉ sau khi quay video xong |

---

## 6. Mẫu ghi chú minh chứng (dùng khi đưa vào báo cáo/worklog)

```text
- File: evidence/w4/tv1_08a_rotation_logs_create_set_29dec.png
- Thời điểm chụp: 30/12/2026 12:00 +07:00 (dữ liệu kỳ rotation 29/12/2026)
- Nội dung: CloudWatch Logs /aws/lambda/lambda-rotation-mysql, stream 2026/12/29/[$LATEST]f932be0356e84900ba7253cd95821aa7
- RequestId: ...
- Kết quả: createSecret → setSecret (testSecret/finishSecret xem 08b, 08c)
- Ghi chú: không có lỗi; rotation tự động trong cửa sổ 20:00–21:00; một phần chữ ở mép phải bị cắt do màn hình 1366x768, đã đối chiếu bằng API/ảnh 08b–08c
```
