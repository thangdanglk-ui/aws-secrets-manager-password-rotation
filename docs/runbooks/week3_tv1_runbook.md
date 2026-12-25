# Runbook Tuần 3 – Thành viên 1: Rotation tự động & CloudWatch Rotation Monitoring

> **Tài khoản:** AWS Academy Learner Lab `0438-4072-4239` – Region `us-east-1`  
> **Tài nguyên liên quan:** Secret `rds-db-credentials-app` (`…-qVFLwY`), Lambda `lambda-rotation-mysql`, RDS `rds-mysql-password-rotation`, EC2 `i-05129520536239757`, Log Group `/aws/lambda/lambda-rotation-mysql`.  
> **Nguyên tắc:** Không in/lưu mật khẩu, Access Key hay Session Token vào repo/ảnh. Không xóa Secret, Lambda hoặc stack Tuần 1–2; chỉ Stop RDS/EC2 khi nghỉ.

---

## 1. Bật lại tài nguyên & kiểm tra lịch rotation

1. Trong Learner Lab bấm **Start Lab** (đợi biểu tượng AWS sáng xanh), lấy lại CLI credentials và cập nhật `~/.aws/credentials` (không lưu vào repo).
2. Bật RDS và EC2 đã Stop từ Tuần 2 (Console → RDS → `rds-mysql-password-rotation` → **Actions → Start temporarily**; EC2 → `ec2-app-password-rotation` → **Instance state → Start instance**):
   ```bash
   aws rds describe-db-instances --db-instance-identifier rds-mysql-password-rotation \
     --query "DBInstances[0].DBInstanceStatus" --region us-east-1
   aws ec2 describe-instances --instance-ids i-05129520536239757 \
     --query "Reservations[0].Instances[0].State.Name" --region us-east-1
   ```
3. Kiểm tra secret và lịch rotation:
   ```bash
   aws secretsmanager describe-secret --secret-id rds-db-credentials-app --region us-east-1 \
     --query "{Enabled:RotationEnabled,Lambda:RotationLambdaARN,Rules:RotationRules,LastRotated:LastRotatedDate,Next:NextRotationDate,Stages:VersionIdsToStages}"
   ```
   - Lần kiểm tra ngày 25/12/2026: `LastRotatedDate = 2026-12-17 14:41:56 +07:00`, `NextRotationDate = 2026-12-26 06:59:59 +07:00`, tồn tại version `66b95630…` mang nhãn `AWSPENDING` do lần rotation tự động 24/12 chưa hoàn tất.

---

## 2. Triển khai CloudFormation `pwrot-rotation-monitoring`

### 2.1. Cách 1 – Console (CloudFormation → Create stack)

1. **Create stack → With new resources (standard)** → Upload `infra/rotation-monitoring.yaml`.
2. Stack name: `pwrot-rotation-monitoring`.
3. Tham số:
   - `AlarmEmail = 24110333@student.hcmute.edu.vn` (để trống nếu không dùng SNS).
   - Giữ mặc định `LambdaLogGroupName=/aws/lambda/lambda-rotation-mysql`, `MetricNamespace=PasswordRotation`, `ErrorMetricName=RotationErrors`, `AlarmName=pwrot-rotation-error-alarm`, `AlarmPeriodSeconds=60`.
4. Tick **I acknowledge that AWS CloudFormation might create IAM resources** (nếu có) → **Submit**; chờ `CREATE_COMPLETE`.
5. Mở hộp thư `24110333@student.hcmute.edu.vn`, bấm **Confirm subscription** của SNS topic `pwrot-rotation-alerts` (nếu chưa bấm, trạng thái là `PendingConfirmation`).

### 2.2. Cách 2 – AWS CLI

```bash
aws cloudformation deploy \
  --template-file infra/rotation-monitoring.yaml \
  --stack-name pwrot-rotation-monitoring \
  --parameter-overrides AlarmEmail=24110333@student.hcmute.edu.vn \
  --region us-east-1
aws cloudformation describe-stacks --stack-name pwrot-rotation-monitoring \
  --query "Stacks[0].{Status:StackStatus,Outputs:Outputs}" --region us-east-1
```

### 2.3. Kiểm tra tài nguyên sau khi tạo

```bash
aws logs describe-metric-filters --log-group-name /aws/lambda/lambda-rotation-mysql \
  --query "metricFilters[?filterName=='pwrot-rotation-error-filter']"
aws cloudwatch describe-alarms --alarm-names pwrot-rotation-error-alarm \
  --query "MetricAlarms[0].{Name:AlarmName,State:StateValue,Namespace:Namespace,Metric:MetricName,Threshold:Threshold,Period:Period,Treat:TreatMissingData,Actions:AlarmActions,OkActions:OKActions}"
aws sns list-subscriptions-by-topic --topic-arn arn:aws:sns:us-east-1:043840724239:pwrot-rotation-alerts
```

Kết quả mong đợi:

| Tài nguyên | Giá trị |
| :--- | :--- |
| Metric Filter | `pwrot-rotation-error-filter`, pattern `?ERROR ?Error ?Exception ?Traceback ?"Task timed out" ?"Access denied" ?"AccessDenied" ?"not authorized"` |
| Metric | Namespace `PasswordRotation`, tên `RotationErrors`, giá trị `1` cho mỗi dòng khớp, `DefaultValue=0` |
| Alarm | `pwrot-rotation-error-alarm`, `Sum >= 1`, `Period=60`, `EvaluationPeriods=1`, `TreatMissingData=notBreaching` |
| SNS | Topic `pwrot-rotation-alerts`, subscription email `PendingConfirmation` (cho đến khi bấm xác nhận) |

---

## 3. Kiểm chứng cảnh báo bằng log lỗi giả lập

Script `scripts/test_rotation_alarm.py` ghi 1 dòng lỗi vào log stream riêng `manual-alarm-test` (không sửa secret/RDS/Lambda), sau đó chờ Alarm chuyển `ALARM` rồi trở về `OK`:

```bash
python scripts/test_rotation_alarm.py --region us-east-1 --wait 240
```

Kết quả thực tế ngày 25/12/2026 (đã chạy 2 lần):

| Lần | Thời điểm (giờ VN) | Trạng thái / sự kiện |
| :--- | :--- | :--- |
| 1 | 07:41:10 | Alarm khởi tạo ở `INSUFFICIENT_DATA` |
| 1 | 07:41:20 | Ghi log `[ERROR] simulated rotation failure for CloudWatch alarm test` vào stream `manual-alarm-test` |
| 1 | 07:41 → 07:42 | Metric `PasswordRotation/RotationErrors` có datapoint `Sum = 1.0` |
| 1 | 07:42:15 | Alarm chuyển `INSUFFICIENT_DATA → ALARM`; SNS action thực thi thành công |
| 1 | 07:48:15 | Alarm tự trở về `OK` (1 chu kỳ không có datapoint lỗi, `notBreaching`); SNS action thực thi thành công. Script lần 1 báo `TimeoutError` vì thời gian chờ `OK` cũ chỉ 300 giây |
| 2 | 08:31:31 | Ghi log lỗi giả lập lần 2 (sau khi sửa script: chờ `OK` tối đa `--wait + 240` giây) |
| 2 | 08:32:15 | Alarm chuyển `OK → ALARM`; SNS action thực thi thành công |
| 2 | 08:38:15 | Alarm tự trở về `OK`; SNS action thực thi thành công. Script lần 2 **PASS** hoàn toàn |

> **Lưu ý:** CloudWatch có thể mất ~6 phút để chuyển Alarm từ `ALARM` về `OK` dù `Period=60s`; script đã được sửa để mặc định chờ `OK` tối đa 480 giây (`--wait 240` + 240). Có thể kiểm tra thủ công bằng `aws cloudwatch describe-alarm-history --alarm-name pwrot-rotation-error-alarm --history-item-type StateUpdate`.

Lệnh kiểm tra nhanh:

```bash
aws cloudwatch describe-alarm-history --alarm-name pwrot-rotation-error-alarm \
  --history-item-type StateUpdate --max-records 10 --region us-east-1 \
  --query "AlarmHistoryItems[].{Time:Timestamp,Summary:HistorySummary}"
aws cloudwatch describe-alarm-history --alarm-name pwrot-rotation-error-alarm \
  --history-item-type Action --max-records 10 --region us-east-1 \
  --query "AlarmHistoryItems[].{Time:Timestamp,Summary:HistorySummary}"
```

---

## 4. Theo dõi rotation tự động & xử lý khi rotation dở dang

### 4.1. Kiểm tra log rotation

```bash
aws logs describe-log-streams --log-group-name /aws/lambda/lambda-rotation-mysql \
  --order-by LastEventTime --descending --max-items 5 --region us-east-1
aws logs filter-log-events --log-group-name /aws/lambda/lambda-rotation-mysql \
  --start-time 1766623000000 --region us-east-1 \
  --query "events[].{Time:timestamp,Msg:message}" --output table
# hoặc xem CloudWatch Console → Log groups → /aws/lambda/lambda-rotation-mysql → stream mới nhất
```

### 4.2. Bài học từ lần tự động 24/12/2026

- Lịch 7 ngày kích hoạt 5 lần lúc **10:08:11 → 10:14:56 (giờ VN)** ngày 24/12; CloudTrail ghi `RotationFailed` ở bước `createSecret` vì `secretsmanager:DescribeSecret` bị **SCP `p-1yba087n` explicit deny** khi phiên Learner Lab không hoạt động. Mật khẩu không đổi.
- Ngày 25/12 sau khi bật lại Lab, gọi `rotate-secret`:
  ```bash
  aws secretsmanager rotate-secret --secret-id rds-db-credentials-app --region us-east-1
  ```
  Secrets Manager trả `InvalidRequestException: A previous rotation isn't complete. That rotation will be reattempted.` và **tự chạy lại rotation dở** lúc **07:38:37 → 07:38:38** (VN).
- Kiểm tra kết quả:
  ```bash
  aws secretsmanager describe-secret --secret-id rds-db-credentials-app --region us-east-1 \
    --query "{LastRotatedDate:LastRotatedDate,NextRotationDate:NextRotationDate,Stages:VersionIdsToStages}"
  aws secretsmanager list-secret-version-ids --secret-id rds-db-credentials-app --region us-east-1 \
    --query "Versions[?VersionStages!=null].{Id:VersionId,Stages:VersionStages,Created:CreatedDate}"
  ```
  Kết quả: `LastRotatedDate = 2026-12-25 07:38:38.716 +07:00`; `AWSCURRENT = 66b95630-1419-4079-86c7-9c35e6da38e8`; `AWSPREVIOUS = 9bb29f9a-0535-416f-9825-67d0824307b4`; `NextRotationDate = 2027-01-02 06:59:59 +07:00`; không còn nhãn `AWSPENDING`.

> **Khuyến nghị:** Trước cửa sổ rotation (06:59–07:59 giờ VN) phải bật lại Learner Lab và RDS; nếu không, rotation sẽ thất bại và tồn tại version `AWSPENDING` chờ retry. Tuyệt đối không tự ý gỡ nhãn `AWSPENDING` thủ công khi có thể để Secrets Manager tự retry an toàn.

---

## 5. Rà soát chi phí & Stop tài nguyên

1. Xem chi phí: **AWS Console → Billing and Cost Management → Cost Explorer** (hoặc tab **Bills** nếu Cost Explorer chưa kích hoạt) → lọc theo Region `us-east-1`, khoảng thời gian Tuần 3 (19/12–25/12/2026).
2. Sau khi hoàn tất kiểm thử và chụp ảnh, Stop RDS và EC2 (không xóa Secret, Lambda, CloudFormation stack):
   ```bash
   aws rds stop-db-instance --db-instance-identifier rds-mysql-password-rotation --region us-east-1
   aws ec2 stop-instances --instance-ids i-05129520536239757 --region us-east-1
   ```
3. Xác minh trạng thái:
   ```bash
   aws rds describe-db-instances --db-instance-identifier rds-mysql-password-rotation \
     --query "DBInstances[0].DBInstanceStatus" --region us-east-1
   aws ec2 describe-instances --instance-ids i-05129520536239757 \
     --query "Reservations[0].Instances[0].State.Name" --region us-east-1
   ```
   Kết quả mong đợi: `stopped` (RDS) và `stopped` (EC2). RDS đã Stop vẫn tính chi phí storage (vài cent/ngày); muốn dừng hoàn toàn chi phí RDS phải xóa DB/stack khi kết thúc đồ án.

---

## 6. Xử lý sự cố thường gặp

| Triệu chứng | Nguyên nhân | Cách xử lý |
| :--- | :--- | :--- |
| `AccessDenied … explicit deny in a service control policy` khi Lambda gọi Secrets Manager | Phiên Learner Lab không hoạt động / SCP tạm chặn | Bật lại Lab, đợi RDS `available`, gọi `rotate-secret` để Secrets Manager retry; theo dõi CloudTrail `RotationStarted/RotationSucceeded` |
| `A previous rotation isn't complete. That rotation will be reattempted.` | Còn version `AWSPENDING` từ lần rotation lỗi trước | Không tạo token mới; đợi Secrets Manager tự retry (thường 1–2 phút) và kiểm tra `describe-secret`; nếu quá lâu kiểm tra CloudTrail/Logs trước khi can thiệp |
| Alarm không vào `ALARM` sau khi ghi log test | Sai Log Group, filter pattern không khớp hoặc chưa đủ 1 phút | Kiểm tra `aws logs test-metric-filter --filter-pattern ... --log-event-messages "[ERROR] test"`; kiểm tra `describe-metric-filters`; đợi 1–2 phút |
| Alarm không trở về `OK` sau 5 phút | CloudWatch đánh giá chậm hoặc vẫn còn log lỗi mới | Đợi thêm 2–3 phút; kiểm tra `describe-alarm-history`; không ghi thêm log lỗi |
| SNS subscription `PendingConfirmation` | Người nhận chưa bấm link trong email | Mở email `AWS Notification - Subscription Confirmation` và bấm **Confirm subscription**; nếu không nhận được, kiểm tra thư rác hoặc tạo lại subscription |
| Script test báo `TimeoutError` khi chờ `OK` | CloudWatch có thể mất ~6–7 phút để clear trạng thái `ALARM` | Tăng `--wait 420`; trạng thái thực tế đã được ghi nhận trong alarm history |
