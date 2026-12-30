# Runbook Tuần 4 – Thành viên 1: Xác nhận kỳ rotation kế tiếp, SNS, Dashboard & Cleanup

> **Tài khoản:** AWS Academy Learner Lab `0438-4072-4239` – Region `us-east-1`  
> **Tài nguyên chính:** Secret `rds-db-credentials-app` (`…-qVFLwY`), Lambda `lambda-rotation-mysql`, RDS `rds-mysql-password-rotation`, EC2 `i-0b0469f6e1efadf19` (`ec2-app-password-rotation`, thay thế `i-05129520536239757` khi cập nhật Security Group ngày 30/12/2026), SNS topic `pwrot-rotation-alerts`, CloudWatch Alarm `pwrot-rotation-error-alarm`, Dashboard `pwrot-overview-dashboard`.  
> **Hạn nộp Tuần 4:** `01/01/2027` – thư mục `P618_24110333_24110384`.  
> **Nguyên tắc bảo mật:** Không in/lưu mật khẩu RDS, `SecretString`, Access Key hay Session Token trong repo, tài liệu, ảnh chụp hoặc tin nhắn. Chỉ Stop RDS/EC2 khi nghỉ; không xóa Secret/Lambda/CloudFormation stack trước khi quay video demo.

---

## 0. Trạng thái đã kiểm tra ngày 28/12/2026

Thời điểm kiểm tra cuối: **08:40 +07:00 ngày 28/12/2026** (01:40 UTC).

| Hạng mục | Giá trị ghi nhận |
| :--- | :--- |
| EC2 `i-05129520536239757` | `stopped` |
| RDS `rds-mysql-password-rotation` | `stopped` |
| Secret `rds-db-credentials-app` | `RotationEnabled = True` |
| Lịch rotation hiện tại | `cron(0 13 29 12 ? *)`, `Duration = 1h` (UTC) |
| Khung giờ rotation (giờ VN) | **20:00 – 21:00 ngày 29/12/2026** (13:00 – 14:00 UTC ngày 29/12/2026) |
| `NextRotationDate` | `2026-12-29 20:59:59 +07:00` (thời điểm đóng cửa sổ rotation) |
| `LastRotatedDate` | `2026-12-25 07:38:38 +07:00` |
| `AWSCURRENT` | `66b95630-1419-4079-86c7-9c35e6da38e8` |
| `AWSPREVIOUS` | `9bb29f9a-0535-416f-9825-67d0824307b4` |
| `AWSPENDING` | Không còn version nào mang nhãn này |
| Kiểm tra `testSecret` | Thành công lúc `08:15:52`, `08:34:25`, `08:35:28` (+07) – log `testSecret: connection with AWSPENDING succeeded` |
| SNS subscription | 1 subscription `Confirmed`, 0 `Pending`, 0 `Deleted` |
| CloudWatch Alarm `pwrot-rotation-error-alarm` | `OK`; có `AlarmActions` và `OKActions` trỏ tới `pwrot-rotation-alerts` |
| Chi phí tháng 12 (Cost Explorer, 01–28/12) | **$42.38 / $50** – còn khoảng **$7.62**; RDS `$36.96`, VPC `$4.92`, các dịch vụ khác `$0.50` |

> **Ghi chú:** `RotationRules` có thêm `AutomaticallyAfterDays = 4` là giá trị AWS tự tính từ lần rotation trước đến lịch kế tiếp, không phải một lịch rotation thứ hai chạy song song. Lịch đang có hiệu lực là `ScheduleExpression = cron(0 13 29 12 ? *)` với cửa sổ 1 giờ.

---

## 1. Nguyên tắc vận hành trong Tuần 4

1. **Không để RDS/EC2 chạy qua đêm.** Chỉ bật trong buổi kiểm thử, Stop ngay sau khi chụp đủ ảnh.
2. **Bật Lab và RDS trước cửa sổ rotation.** Nếu phiên Learner Lab không hoạt động, SCP `p-1yba087n` có thể chặn Lambda và gây lỗi rotation như ngày 24/12/2026.
3. **Không can thiệp thủ công vào `AWSPENDING`.** Nếu rotation lỗi, đọc CloudWatch Logs/CloudTrail trước; để Secrets Manager tự retry hoặc gọi `rotate-secret` khi Lab đã hoạt động.
4. **Không chụp hoặc dán giá trị bí mật.** Ảnh chỉ chụp tab Rotation / Versions / Logs / trạng thái tài nguyên, tuyệt đối không mở hoặc chụp `Secret value`.
5. **Mỗi đầu việc có commit riêng, đúng người, trải theo phiên.** Không commit dồn nhiều đầu việc trong vài phút; không backdate; luôn xác nhận với nhóm trước khi commit/merge.
6. **Bảo vệ ngân sách còn lại (~$7.62).** Ưu tiên xác nhận rotation trước 01/01/2027, sau đó mới làm dashboard/chi phí; không bật lại tài nguyên khi chưa cần.

---

## 2. Lịch thực hiện Tuần 4 (TV1)

| Ngày | Công việc chính | Sản phẩm / Minh chứng |
| :--- | :--- | :--- |
| **28/12/2026** | Chốt lịch rotation 29/12 20:00–21:00; xác nhận `testSecret` thành công; kiểm tra SNS đã Confirmed; Stop EC2/RDS; chụp ảnh trạng thái ban đầu; hoàn thiện runbook và checklist. | Runbook này, checklist evidence, ảnh `evidence/w4/tv1_*_28dec.png` |
| **29/12/2026, 19:45–21:15** | Start Lab; bật RDS + EC2; xác nhận RDS `available` trước 20:00; theo dõi rotation tự động trong khung 20:00–21:00; kiểm tra 4 bước Lambda, version mới, Alarm/SNS; đổi lịch về 7 ngày; Stop RDS + EC2. | Ảnh log rotation, Versions, schedule sau rotation, EC2/RDS stopped; ghi kết quả thực tế vào Mục 7 |
| **30/12/2026** | Rà chi phí theo service và theo tag; hoàn thiện CloudWatch Dashboard (IaC) và hardening Security Group; cập nhật README cleanup; chụp ảnh minh chứng cost/dashboard/SG. | `infra/cloudwatch-dashboard.yaml`, cập nhật `infra/app-ec2.yaml`, ảnh cost/dashboard/SG |
| **31/12/2026** | Hoàn thiện demo runbook, AI declaration, worklog Tuần 4; quay video demo cùng TV2; rà link và commit bàn giao. | `week4_demo_runbook.md`, `worklog_week_4.md`, video demo (lưu ngoài repo), báo cáo tổng kết |

---

## 3. Quy trình kiểm chứng rotation ngày 29/12/2026

### 3.1. Khoảng 19:45 – Start Lab và chuẩn bị credentials

1. Vào AWS Academy Learner Lab của tài khoản `0438-4072-4239`, bấm **Start Lab** một lần, chờ biểu tượng AWS chuyển xanh.
2. Vào **AWS Details → AWS CLI → Show**, copy bộ credentials mới và cập nhật `~/.aws/credentials` trên máy.
3. Không lưu credentials vào repo, không gửi qua chat/ảnh.
4. Kiểm tra tài khoản và thời hạn credentials (không in key/token):

```bash
aws sts get-caller-identity --query "Account" --region us-east-1
```

Kết quả mong đợi: `043840724239`.

### 3.2. Khoảng 19:45–19:55 – Bật RDS và EC2

```bash
aws rds start-db-instance \
  --db-instance-identifier rds-mysql-password-rotation \
  --region us-east-1

aws ec2 start-instances \
  --instance-ids i-05129520536239757 \
  --region us-east-1
```

Chờ RDS chuyển hẳn sang `available` (thường 2–4 phút; có thể qua trạng thái `starting` → `backing-up` → `configuring-enhanced-monitoring` → `available`):

```bash
aws rds describe-db-instances \
  --db-instance-identifier rds-mysql-password-rotation \
  --query "DBInstances[0].DBInstanceStatus" --region us-east-1

aws ec2 describe-instances \
  --instance-ids i-05129520536239757 \
  --query "Reservations[0].Instances[0].State.Name" --region us-east-1
```

**Điều kiện bắt buộc trước 20:00:** RDS phải ở trạng thái `available`; EC2 có thể `running`. Nếu RDS chưa `available`, tiếp tục chờ và ghi lại thời điểm thực tế.

### 3.3. Khoảng 19:55 – Kiểm tra secret và Alarm trước cửa sổ rotation

```bash
aws secretsmanager describe-secret \
  --secret-id rds-db-credentials-app --region us-east-1 \
  --query "{Enabled:RotationEnabled,Rules:RotationRules,LastRotated:LastRotatedDate,Next:NextRotationDate,Stages:VersionIdsToStages}"

aws cloudwatch describe-alarms \
  --alarm-names pwrot-rotation-error-alarm --region us-east-1 \
  --query "MetricAlarms[0].{State:StateValue,Actions:AlarmActions,OkActions:OKActions,Updated:StateUpdatedTimestamp}"
```

Xác nhận trước 20:00:

- `NextRotationDate = 2026-12-29 20:59:59 +07:00` (hoặc giá trị AWS trả về trong khung 29/12).
- `RotationEnabled = True`, `ScheduleExpression = cron(0 13 29 12 ? *)`, `Duration = 1h`.
- Chỉ có `AWSCURRENT` và `AWSPREVIOUS`; không có `AWSPENDING`.
- Alarm đang `OK`.

> **Chụp ảnh:** `tv1_06_ec2_rds_running_29dec.png` và `tv1_07_secret_before_window_29dec.png` (xem checklist).

### 3.4. Khoảng 20:00–21:15 – Theo dõi rotation tự động

Trong cửa sổ 20:00–21:00, Secrets Manager có thể gọi Lambda bất kỳ lúc nào. Không gọi thủ công nếu chưa hết cửa sổ.

**Kiểm tra CloudWatch Logs:**

```bash
aws logs describe-log-streams \
  --log-group-name /aws/lambda/lambda-rotation-mysql \
  --order-by LastEventTime --descending --max-items 5 --region us-east-1

aws logs filter-log-events \
  --log-group-name /aws/lambda/lambda-rotation-mysql \
  --start-time 1798549200000 --region us-east-1 \
  --query "events[].{Time:timestamp,Msg:message}" --output table
```

> Lưu ý: `--start-time 1798549200000` tương ứng `20:00 +07:00 ngày 29/12/2026` (13:00 UTC). Có thể lấy stream mới nhất từ lệnh `describe-log-streams` rồi xem trên Console hoặc dùng `--log-stream-name`.

Log thành công cần thấy đủ 4 bước (theo thứ tự):

1. `createSecret`
2. `setSecret`
3. `testSecret`
4. `finishSecret`

**Kiểm tra secret sau mỗi 30–60 giây:**

```bash
aws secretsmanager describe-secret \
  --secret-id rds-db-credentials-app --region us-east-1 \
  --query "{LastRotated:LastRotatedDate,Next:NextRotationDate,Stages:VersionIdsToStages}"
```

Kết quả đúng cần thấy:

- `LastRotatedDate` được cập nhật trong ngày 29/12/2026 (giờ VN).
- `AWSCURRENT` là một version ID **mới**, khác `66b95630-1419-4079-86c7-9c35e6da38e8`.
- `AWSPREVIOUS` là `66b95630-1419-4079-86c7-9c35e6da38e8` (version cũ vừa bị thay thế) hoặc version previous hợp lệ mới nhất.
- Không còn version nào mang nhãn `AWSPENDING`.

**Kiểm tra CloudTrail (nếu cần):**

- Vào **CloudTrail → Event history**, lọc theo `Event source = secretsmanager.amazonaws.com`, `Event name = RotationSucceeded` hoặc `RotationFailed` trong ngày 29/12/2026.
- Ghi lại thời điểm thực tế của `RotationStarted` / `RotationSucceeded` để đưa vào báo cáo.

**Kiểm tra Alarm/SNS:**

```bash
aws cloudwatch describe-alarms \
  --alarm-names pwrot-rotation-error-alarm --region us-east-1 \
  --query "MetricAlarms[0].{State:StateValue,StateReason:StateReason,Updated:StateUpdatedTimestamp}"
```

- Nếu rotation thành công, Alarm giữ `OK`.
- Nếu rotation lỗi, Alarm chuyển `ALARM` và gửi email tới `24110333@student.hcmute.edu.vn`; đọc log để tìm bước lỗi. Không xóa `AWSPENDING` thủ công.

### 3.5. Sau khi rotation thành công – điều chỉnh lịch về 7 ngày

Sau khi đã xác nhận `LastRotatedDate` mới và đủ 4 bước log, đổi lịch về chu kỳ 7 ngày để tránh lịch cron 29/12 lặp lại vào năm sau. Thao tác này có thể kích hoạt lại `testSecret` (không đổi `AWSCURRENT`), vì vậy phải giữ RDS `available` cho đến khi bước này hoàn tất.

Cách 1 – boto3 (khuyến nghị nếu máy không có AWS CLI):

```python
import boto3

sm = boto3.client("secretsmanager", region_name="us-east-1")
sm.rotate_secret(
    SecretId="rds-db-credentials-app",
    RotationRules={"AutomaticallyAfterDays": 7},
    RotateImmediately=False,
)
print("Đã gửi yêu cầu đổi lịch rotation về 7 ngày")
```

Cách 2 – AWS CLI:

```bash
aws secretsmanager rotate-secret \
  --secret-id rds-db-credentials-app \
  --rotation-rules '{"AutomaticallyAfterDays":7}' \
  --no-rotate-immediately \
  --region us-east-1
```

Sau 10–30 giây, kiểm tra lại:

```bash
aws secretsmanager describe-secret \
  --secret-id rds-db-credentials-app --region us-east-1 \
  --query "{Enabled:RotationEnabled,Rules:RotationRules,LastRotated:LastRotatedDate,Next:NextRotationDate,Stages:VersionIdsToStages}"
```

Kết quả mong đợi:

- `RotationRules` chỉ còn `{"AutomaticallyAfterDays": 7}` (không còn `ScheduleExpression` cron 29/12).
- `NextRotationDate` rơi vào **sau ngày 01/01/2027** (khoảng 05/01/2027, tùy thời điểm rotation thực tế).
- `AWSCURRENT` vẫn là version mới vừa rotate; không còn `AWSPENDING`.
- `LastRotatedDate` vẫn là thời điểm rotation thành công ngày 29/12/2026.

> Nếu `testSecret` sau khi đổi lịch bị lỗi, đọc log stream mới nhất; thường do RDS chưa sẵn sàng hoặc phiên Lab kết thúc. Không stop RDS cho đến khi bước này ổn định.

### 3.6. Stop RDS và EC2 sau khi hoàn tất

```bash
aws ec2 stop-instances --instance-ids i-05129520536239757 --region us-east-1
aws rds stop-db-instance --db-instance-identifier rds-mysql-password-rotation --region us-east-1
```

- Nếu RDS báo `InvalidDBInstanceState: ... is not in available state` (thường do đang `backing-up` sau khi bật/rotation), chờ RDS về `available` rồi gọi lại `stop-db-instance`.
- Chờ RDS `stopped` (có thể mất 3–6 phút) và EC2 `stopped`.
- Xác minh lại cả hai trạng thái, secret, lịch rotation và Alarm; chụp ảnh minh chứng.

```bash
aws rds describe-db-instances \
  --db-instance-identifier rds-mysql-password-rotation \
  --query "DBInstances[0].DBInstanceStatus" --region us-east-1

aws ec2 describe-instances \
  --instance-ids i-05129520536239757 \
  --query "Reservations[0].Instances[0].State.Name" --region us-east-1

aws secretsmanager describe-secret \
  --secret-id rds-db-credentials-app --region us-east-1 \
  --query "{Enabled:RotationEnabled,Rules:RotationRules,LastRotated:LastRotatedDate,Next:NextRotationDate,Stages:VersionIdsToStages}"
```

### 3.7. Xử lý nếu đến 21:00 rotation chưa chạy

Thứ tự kiểm tra:

1. Lab còn xanh không? Credentials còn hạn không?
2. RDS còn `available` không? Có bị Stop/Auto minor upgrade/backing-up không?
3. `NextRotationDate` và `RotationRules` có đúng là cron 29/12 không?
4. CloudWatch Logs có stream mới nào trong 20:00–21:00 không? CloudTrail có `RotationStarted`/`RotationFailed` không?
5. Nếu 21:15 vẫn chưa có dấu hiệu rotation, có thể gọi `rotate-secret` thủ công để hoàn tất kiểm chứng; ghi rõ trong báo cáo là thao tác thủ công sau cửa sổ, không ghi thành tự động.

---

## 4. Kiểm chứng SNS và CloudWatch Alarm

### 4.1. Xác nhận trạng thái subscription SNS

```bash
aws sns get-topic-attributes \
  --topic-arn arn:aws:sns:us-east-1:043840724239:pwrot-rotation-alerts \
  --region us-east-1 \
  --query "Attributes.{Confirmed:SubscriptionsConfirmed,Pending:SubscriptionsPending,Deleted:SubscriptionsDeleted}"
```

Kết quả ngày 28/12/2026: `Confirmed = 1`, `Pending = 0`, `Deleted = 0`. Chụp ảnh màn hình **SNS → Topics → pwrot-rotation-alerts → Subscriptions** (hoặc trang chi tiết subscription) làm minh chứng `tv1_05_sns_confirmed.png`.

### 4.2. Kiểm chứng cảnh báo SNS (khuyến nghị chạy lại 1 lần trong Tuần 4)

Script ghi 1 dòng lỗi giả lập vào stream riêng `manual-alarm-test` của Log Group `/aws/lambda/lambda-rotation-mysql` (không sửa Secret/RDS/Lambda), sau đó chờ Alarm chuyển `ALARM` rồi về `OK`:

```bash
python scripts/test_rotation_alarm.py --region us-east-1 --wait 240
```

Kết quả mong đợi:

- Log lỗi giả lập xuất hiện lúc bắt đầu test.
- Alarm `pwrot-rotation-error-alarm` chuyển `OK → ALARM` sau khoảng 1–2 phút; SNS gửi email đến `24110333@student.hcmute.edu.vn`.
- Alarm tự về `OK` sau khoảng 6 phút; SNS gửi email thông báo trở lại bình thường.
- Lưu ý: chờ `OK` có thể mất ~6–7 phút dù `Period = 60s`; nếu script timeout, kiểm tra Alarm History thay vì ghi thêm log lỗi.
- Chụp ảnh trạng thái `ALARM`, `OK` và email SNS nhận được (nếu có) vào `evidence/w4/`.

> Nếu không chạy lại test do giới hạn thời gian/ngân sách, ghi rõ trong báo cáo rằng đã kế thừa kết quả kiểm chứng ngày 25/12/2026 (4/4 SNS actions thành công) và trạng thái SNS Confirmed ngày 28/12/2026.

---

## 5. CloudWatch Dashboard & Security Hardening (đã thực hiện ngày 30/12/2026)

> Kết quả thực tế trong phiên 30/12/2026 (11:45–13:05 +07). Mọi thay đổi tài nguyên đều thực hiện bằng boto3/CloudFormation, không sửa tay trên Console (trừ thao tác đọc/chụp ảnh).

### 5.1. CloudWatch Dashboard – ĐÃ TRIỂN KHAI

- Template: `infra/cloudwatch-dashboard.yaml` (CloudFormation, `AWS::CloudWatch::Dashboard` tên `pwrot-overview-dashboard`), tag `Project=PasswordRotation`, `Owner=TranDangThang-24110333`, `Environment=Dev`, `ManagedBy=CloudFormation`.
- Stack: `pwrot-dashboard` tại `us-east-1` – trạng thái `CREATE_COMPLETE`, sau đó `UPDATE_COMPLETE` để cập nhật tham số `AppInstanceId` từ `i-05129520536239757` sang `i-0b0469f6e1efadf19` (instance hiện tại sau khi cập nhật Security Group).
- Nội dung dashboard:
  - Tiêu đề + dòng ngữ cảnh (Region, Account, Project, Owner, danh sách widget).
  - Widget alarm `pwrot-rotation-error-alarm` (trạng thái `OK`).
  - Widget `Rotation Lambda - invocations, errors, throttles` và `Rotation Lambda - duration (ms)`.
  - Widget `Rotation error metric (metric filter)` ngưỡng cảnh báo 1.
  - Widget `RDS MySQL - connections and CPU`.
  - Widget `Application EC2 - CPU and status check failures`.
  - Widget `Rotation Lambda logs (createSecret -> setSecret -> testSecret -> finishSecret)` dùng Logs Insights `SOURCE '/aws/lambda/lambda-rotation-mysql' ...`.
- Minh chứng: `evidence/w4/tv1_18_dashboard_overview.png` (12:15) và `evidence/w4/tv1_18b_dashboard_widgets.png` (12:18); ảnh chụp ở cửa sổ `3d`, thấy Account `0438-4072-4239`, Region `us-east-1`, taskbar.
- Lưu ý khi chụp: CloudWatch Dashboard tải chậm; nên chờ ~14–16 giây, bấm `3d` (hoặc dùng URL `...dashboard/pwrot-overview-dashboard?start=PT72H`) rồi cuộn xuống để chụp đủ các widget.

### 5.2. Hardening Security Group của EC2 ứng dụng – ĐÃ THỰC HIỆN

Hiện trạng trước khi sửa: `infra/app-ec2.yaml` có tham số `SshAllowedCidr` mặc định `0.0.0.0/0` cho cổng 22. Nhóm đã chuyển sang dùng **SSM Session Manager** để truy cập EC2, không cần mở SSH ra toàn Internet.

Đã thực hiện:

- Sửa default `SshAllowedCidr` trong `infra/app-ec2.yaml` từ `0.0.0.0/0` thành `10.0.0.0/16` (VPC CIDR); bổ sung mô tả: dùng SSM Session Manager, chỉ override `/32` khi cần SSH trực tiếp.
- Cập nhật stack `pwrot-app-ec2` với tham số `SshAllowedCidr=10.0.0.0/16` – `UPDATE_COMPLETE` lúc khoảng `12:08–12:09 +07` ngày 30/12/2026.
- **Lưu ý quan trọng:** CloudFormation tạo instance mới `i-0b0469f6e1efadf19` (thay cho `i-05129520536239757` bị terminate) trong quá trình update; instance mới được Stop ngay sau đó (khoảng `12:09–12:10`) để giữ chi phí thấp. Cả hai instance cùng tên `ec2-app-password-rotation`, `t3.micro`, `LabRole`, VPC `vpc-0538c104578bd19f1`; instance mới có private IP `10.0.1.69`.
- Kiểm tra bằng API (`describe_security_groups`): Security Group `sg-00e95e583c7cd8f54` chỉ còn 1 inbound rule `tcp/22` từ `10.0.0.0/16`, không còn `0.0.0.0/0`; egress `-1` tới `0.0.0.0/0`.
- Minh chứng: `evidence/w4/tv1_19_sg_hardened.png` (12:12), `evidence/w4/tv1_11b_ec2_replaced_stopped_30dec.png` (12:20), `evidence/w4/tv1_11_ec2_stopped_after_29dec.png` (12:04, instance cũ trước khi thay thế).
- **Hạn chế ghi nhận:** Không thay đổi RDS `StorageEncrypted` trong Tuần 4 vì có thể yêu cầu thay thế/tạo lại DB instance, ảnh hưởng dữ liệu và thời gian nộp; API xác nhận `StorageEncrypted=False` – ghi nhận là hạn chế/lesson learned trong báo cáo.

---

## 6. Chi phí & Cleanup

### 6.1. Rà soát chi phí

- Dùng **Cost Explorer** (hoặc Cost Explorer API) với khoảng thời gian từ `01/12/2026` đến ngày hiện tại:
  - Nhóm theo `SERVICE` để thấy RDS, VPC, Secrets Manager, EC2, CloudWatch, Cost Explorer.
  - Nhóm theo tag `Project` / `Owner` nếu dữ liệu tag khả dụng; nếu Cost Explorer không hỗ trợ đầy đủ, dùng **Tag Editor / Resource Groups** để liệt kê tài nguyên và ghi chú trung thực trong báo cáo.
- Ghi nhận số liệu thực tế vào `docs/cost_report_w4.md` (không ước lượng thay cho số liệu thật).
- **Kết quả ngày 30/12/2026 (Cost Explorer API, `2026-12-01` → `2026-12-31`, lọc `RECORD_TYPE=Usage`):** tổng `$44.0585` – RDS `$37.3371`, VPC `$6.1038`, EC2-Other `$0.2563`, Secrets Manager `$0.2430`, Cost Explorer `$0.0500`, EC2-Compute `$0.0489`, CloudWatch `$0.0191`, KMS/S3/SNS/Events/CloudShell/CloudFormation/Lambda `$0.0002`; các ngày 25–29/12: `$1.0512`, `$0.5910`, `$0.5910`, `$0.6772`, `$0.6696` (ngày 30/12 chưa có dữ liệu tại thời điểm truy vấn). Ngân sách Lab hiển thị `$50`; còn khoảng `$5.94`. Ghi nhận đây là **usage** theo Cost Explorer (chưa thấy credit Lab trừ vào trong API).
- **Theo tag:** Cost Explorer `Group by = Tag` hiển thị `No tags` (Cost Allocation Tags chưa được bật trong Learner Lab – minh chứng `tv1_14b_cost_explorer_tag_no_tags.png`); bù bằng `evidence/w4/tv1_17_tag_audit.txt` từ Resource Groups Tagging API: 23 tài nguyên gắn `Project=PasswordRotation`, `Owner=TranDangThang-24110333`.

### 6.2. Cleanup sau mỗi buổi

- Stop RDS `rds-mysql-password-rotation` và EC2 `i-05129520536239757`; xác minh `stopped`; chụp ảnh.
- Không xóa Secret, Lambda, Log Group, SNS topic hoặc các CloudFormation stack trước khi quay video demo.

### 6.3. Cleanup cuối kỳ (sau khi quay video xong)

Chỉ thực hiện sau khi đã quay xong video demo và xác nhận không cần bật lại hệ thống để trình diễn/vấn đáp:

1. Chụp ảnh trạng thái tài nguyên trước khi xóa.
2. Xóa theo thứ tự phụ thuộc: `pwrot-rotation-monitoring` (nếu có), `pwrot-dashboard` (nếu tạo), `pwrot-app-ec2`, `pwrot-rotation-network`, sau đó stack nền `stack-password-rotation-w1`.
3. Chụp ảnh CloudFormation `DELETE_COMPLETE` và trạng thái RDS/EC2/Secret không còn tồn tại (hoặc đã xóa).
4. Không xóa nhầm tài nguyên của tài khoản TV2 (`2249-8152-2404`) hoặc stack ngoài dự án.

> Nếu chưa chắc chắn về phạm vi xóa hoặc còn cần demo lại, chỉ Stop tài nguyên và ghi rõ trong báo cáo là đã stop; không tuyên bố đã xóa hoàn toàn.

---

## 7. Biên bản kết quả thực tế ngày 29/12/2026

> Điền số liệu thật sau khi thực hiện; không điền trước.

| Nội dung | Giá trị thực tế |
| :--- | :--- |
| Thời điểm Start Lab | Khoảng `19:45` ngày 29/12/2026 (EC2 `LaunchTime = 19:45:02 +07`); credentials mới được cập nhật lúc `19:47:23 +07` |
| Thời điểm RDS `available` | `19:52:16 +07` ngày 29/12/2026 (yêu cầu Start RDS lúc `19:47:58 +07`) |
| Thời điểm log bắt đầu rotation | `20:08:01 +07` (CloudTrail `RotationStarted`); log `INIT_START` lúc `20:08:01.968 +07` |
| Thời điểm hoàn tất (`finishSecret`) | `20:08:04.173` – `20:08:04.189 +07`; CloudTrail `RotationSucceeded` lúc `20:08:04 +07` |
| `LastRotatedDate` mới | `2026-12-29 20:08:04.203 +07:00` |
| Version `AWSCURRENT` mới | `ab489a1d-8906-489a-92ff-f256e77ea8f2` (`ab489a1d…`) |
| Version `AWSPREVIOUS` | `66b95630-1419-4079-86c7-9c35e6da38e8` (`66b95630…`) |
| Còn `AWSPENDING`? | Không (log `finishSecret: AWSPENDING removed from version ab489a1d…`; mô tả secret chỉ còn 2 version `AWSCURRENT` và `AWSPREVIOUS`) |
| Alarm trong lúc rotation | `OK` (không có log ERROR trong stream rotation; alarm giữ trạng thái `OK`) |
| Email SNS nhận được? | Không chạy lại test cảnh báo trong buổi này; subscription SNS được kiểm tra `Confirmed = 1`, `Pending = 0` lúc `19:47:57 +07`; luồng gửi email đã kiểm chứng ở Tuần 3 (4/4 SNS actions) |
| `RotationRules` sau khi đổi về 7 ngày | `{'AutomaticallyAfterDays': 7}` (gọi `rotate_secret(..., RotateImmediately=False)` lúc `20:09:33 +07`; version `AWSCURRENT`/`AWSPREVIOUS` không đổi) |
| `NextRotationDate` sau khi đổi | `2027-01-06 06:59:59 +07:00` (sau mốc 01/01/2027) |
| EC2 sau cleanup | `stopped` – đã Stop lúc `02:35:39 +07` ngày 30/12/2026 (do snapshot `20:30:07 +07` ngày 29/12 ghi nhận EC2 vẫn `running`), trạng thái `stopped` xác nhận qua API lúc `02:35:53 +07`. Ảnh `tv1_11_ec2_stopped_after_29dec.png` chụp lúc `12:04` ngày 30/12 (instance `i-05129520536239757`). Khi cập nhật Security Group lúc `12:08–12:09`, CloudFormation thay thế instance cũ bằng `i-0b0469f6e1efadf19`; instance mới đã được Stop và chụp ảnh `tv1_11b_ec2_replaced_stopped_30dec.png` lúc `12:20`. |
| RDS sau cleanup | `stopped` – snapshot API lúc `20:30:07 +07` ngày 29/12 và `02:35:18 +07` ngày 30/12 xác nhận `stopped`; ảnh `tv1_12_rds_stopped_after_29dec.png` chụp lúc `12:04` ngày 30/12 (`Stopped temporarily`); API lúc `13:03` ngày 30/12 vẫn `stopped`. |
| Ảnh minh chứng bổ sung ngày 30/12 | Log rotation: `tv1_08a`, `tv1_08b`, `tv1_08c` (12:00–12:03); lịch sau rotation: `tv1_10` (11:53); CloudTrail `RotationSucceeded` 20:08:04: `tv1_15` (12:06); `RotationStarted` 20:08:01: `tv1_15b` (12:07); Alarm `OK`: `tv1_16` (12:05); Dashboard: `tv1_18`, `tv1_18b` (12:15, 12:18); Security Group: `tv1_19` (12:12). |
| Dashboard / Security Group | Stack `pwrot-dashboard` `CREATE_COMPLETE` rồi `UPDATE_COMPLETE` (cập nhật `AppInstanceId`) – dashboard `pwrot-overview-dashboard` hiển thị đủ widget; stack `pwrot-app-ec2` `UPDATE_COMPLETE` với `SshAllowedCidr=10.0.0.0/16` – inbound `tcp/22` chỉ từ `10.0.0.0/16` (`sg-00e95e583c7cd8f54`). |
| Chi phí lúc 13:03 ngày 30/12 | Usage `01–30/12`: `$44.0585` (RDS `$37.3371`, VPC `$6.1038`, còn lại `$0.6176`); hạn mức Lab hiển thị `$50`. Tag Cost Explorer `No tags` (chưa bật Cost Allocation Tags); Tagging API: 23 tài nguyên `Project=PasswordRotation`. |
| Ghi chú sự cố (nếu có) | Không có sự cố rotation. Sau khi rotation thành công, lịch tạm thời do Secrets Manager tính `AutomaticallyAfterDays = 365` với `NextRotationDate = 2027-12-29 20:59:59 +07`; nhóm đã chủ động cập nhật về 7 ngày. Phiên Lab kết thúc lúc khoảng `20:40:20 +07` (API trả `AccessDeniedException`/`ExpiredToken`), nên cần phiên ngắn ngày 30/12 để chụp bổ sung minh chứng và xác nhận trạng thái Stop cuối cùng. |

---

## 8. Xử lý sự cố thường gặp

| Triệu chứng | Nguyên nhân thường gặp | Cách xử lý |
| :--- | :--- | :--- |
| Rotation không chạy lúc 20:00–21:00 | Lab chưa bật, RDS chưa `available`, credentials hết hạn | Kiểm tra trạng thái Lab/RDS/secret; chờ trong cửa sổ; nếu hết cửa sổ mới gọi thủ công và ghi chú |
| Log Lambda có `AccessDenied` / SCP | Phiên Learner Lab không hoạt động hoặc hết hạn | Bật lại Lab, chờ RDS `available`; theo dõi retry; không gỡ `AWSPENDING` thủ công |
| `InvalidDBInstanceState` khi Stop RDS | RDS đang `backing-up` / `configuring-enhanced-monitoring` / `modifying` | Chờ về `available` rồi gọi lại `stop-db-instance` |
| Sau khi đổi lịch về 7 ngày vẫn còn `AWSPENDING` | Bước `testSecret` đang chạy hoặc lỗi | Chờ 30–60 giây, xem log stream mới nhất; kiểm tra RDS còn `available` |
| SNS vẫn `PendingConfirmation` | Chưa bấm link xác nhận trong email | Mở email AWS Notification, bấm Confirm subscription; kiểm tra thư rác |
| Script test Alarm timeout chờ `OK` | CloudWatch mất ~6–7 phút để clear `ALARM` | Kiểm tra Alarm History; không ghi thêm log lỗi; tăng `--wait` nếu chạy lại |
| Máy không có lệnh `aws` | Chưa cài AWS CLI | Dùng AWS Console hoặc boto3 trong venv; không cài/lưu credentials vào repo |

---

## 9. Checklist trước khi kết thúc Tuần 4 (TV1)

> Cập nhật trạng thái sau phiên 30/12/2026 (13:10 +07).

- [ ] Có ảnh minh chứng lịch rotation trước cửa sổ 29/12. *(không chụp kịp; đã đối chiếu bằng ảnh `tv1_01_secret_schedule_28dec.png` và snapshot API trước cửa sổ)*
- [x] Có ảnh log `createSecret → setSecret → testSecret → finishSecret` của kỳ 29/12. (`tv1_08a`, `tv1_08b`, `tv1_08c` – tách 3 ảnh do màn hình 1366x768, một số dòng bị cắt mép phải; số liệu đầy đủ đã ghi trong Mục 7)
- [x] Có ảnh Versions với `AWSCURRENT` mới, `AWSPREVIOUS` cũ, không có `AWSPENDING`. (`tv1_09_rotation_versions_after_29dec.png`)
- [x] Có ảnh lịch rotation sau khi đổi về 7 ngày và `NextRotationDate` sau 01/01/2027. (`tv1_10_rotation_schedule_reset_29dec.png` – Next Jan 5 2027 23:59:59 UTC = 06/01/2027 06:59:59 +07)
- [x] Có ảnh EC2/RDS `stopped` sau buổi 29/12. (`tv1_11`, `tv1_11b`, `tv1_12`)
- [x] Có ảnh CloudTrail `RotationStarted`/`RotationSucceeded` và Alarm `OK`. (`tv1_15`, `tv1_15b`, `tv1_16`)
- [x] Có ảnh SNS `Confirmed`, 0 `Pending`. (`tv1_05_sns_confirmed_28dec.png`; không chạy lại test cảnh báo trong Tuần 4, kế thừa kiểm chứng Tuần 3)
- [x] Có ảnh Dashboard và Security Group sau khi hoàn thiện. (`tv1_18`, `tv1_18b`, `tv1_19`)
- [x] Có ảnh/minh chứng chi phí theo service và theo tag. (`tv1_13`, `tv1_13a–d`, `tv1_14b` + `tv1_17_tag_audit.txt`; Cost Explorer không có dữ liệu tag do chưa bật Cost Allocation Tags)
- [x] Đã điền đầy đủ Mục 7 bằng số liệu thật. *(đã bổ sung kết quả Dashboard/SG/chi phí ngày 30/12)*
- [ ] Đã cập nhật worklog Tuần 4, AI declaration và báo cáo tổng kết. *(đang thực hiện)*
- [x] Mọi ảnh nằm trong `evidence/w4/`, không chứa mật khẩu/Access Key/Session Token. *(đã kiểm tra bằng mắt toàn bộ ảnh TV1)*
- [x] Đã commit đúng người, đúng nhánh, trải phiên; không backdate. *(commit kết quả rotation ngày 30/12/2026 và các commit theo đầu việc)*

Chi tiết tên file và nội dung từng ảnh xem tại [`week4_tv1_evidence_checklist.md`](week4_tv1_evidence_checklist.md).
