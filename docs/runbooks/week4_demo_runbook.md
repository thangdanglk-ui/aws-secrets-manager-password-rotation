# Kịch bản quay Video Demo Tuần 4 (≤ 10 phút)

> **Đề tài:** Automated Database Password Rotation with Secrets Manager – Mã đề tài 618  
> **Nhóm:** Trần Đăng Thắng (`24110333`, TV1) – Nguyễn Công Vinh (`24110384`, TV2)  
> **Yêu cầu rubric:** Video ≤ 10 phút, **cả 2 sinh viên xuất hiện/nói**, quay **hệ thống đang chạy thật trên AWS** (không chỉ slide/ảnh chụp), thể hiện **key features + monitoring**.  
> **Nguyên tắc bảo mật:** Tuyệt đối không mở tab **Secret value**, không hiện mật khẩu, Access Key, Secret Access Key hay Session Token trên màn hình khi quay.

---

## 1. Chuẩn bị trước khi quay (làm trước 15–20 phút)

### 1.1. Tài khoản và tài nguyên (cả 2 tài khoản)

| Hạng mục | TV1 (`0438-4072-4239`) | TV2 (`2249-8152-2404`) |
| :--- | :--- | :--- |
| Start Lab | Bấm Start Lab, chờ biểu tượng AWS xanh | Bấm Start Lab, chờ biểu tượng AWS xanh |
| RDS `rds-mysql-password-rotation` | Bật lên `Available` trước khi quay | Bật lên `Available` trước khi quay |
| EC2 ứng dụng | Bật `i-0b0469f6e1efadf19` (nếu cần demo trong VPC) | Bật `i-09f2fd4c0db03e43e`, kết nối SSM Session Manager |
| Region trình duyệt | `us-east-1` (N. Virginia) | `us-east-1` (N. Virginia) |
| Cửa sổ trình duyệt cần mở sẵn | Secrets Manager → tab Rotation + tab Versions; CloudTrail Event history lọc `RotationSucceeded`; CloudWatch Alarm `pwrot-rotation-error-alarm`; CloudWatch Dashboard `pwrot-overview-dashboard`; CloudFormation stacks; EC2 Security Group `sg-00e95e583c7cd8f54`; Cost Explorer (01–30/12, Service) | SSM Session Manager tới EC2; CloudWatch Alarm `pwrot-app-mysql-1045-exhausted`; CloudWatch Logs `/aws/ec2/password-rotation-app`; Cost Explorer (01–30/12, Service); Tag Editor/Tagging API |

> **Lưu ý:** Không mở sẵn trang Secrets Manager ở tab **Secret value**; khi chia sẻ màn hình phải kiểm tra không có cửa sổ credentials/terminal chứa Access Key. Nếu dùng chung một máy, chuẩn bị sẵn 2 cửa sổ Chrome profile khác nhau hoặc đăng nhập lần lượt.

### 1.2. Ghi hình

- **Cách 1 (khuyến nghị):** TV1 và TV2 ở cùng chỗ → dùng OBS Studio quay toàn màn hình 1366×768 kèm webcam 2 người (góc dưới) và micro; hoặc điện thoại quay màn hình + giọng nói.
- **Cách 2 (quay riêng từ xa):** Họp Google Meet/Zoom, bật ghi hình cuộc họp (có ghi âm + cửa sổ chia sẻ màn hình + camera 2 người), sau đó TV1 cắt ghép lại các đoạn, đảm bảo ≤ 10 phút.
- **Kiểm tra trước:** tắt thông báo Windows (Focus Assist/Notifications), tắt email/SNS popup có thể lộ thông tin, tăng cỡ chữ trình duyệt 110–125% nếu chữ nhỏ, đồng hồ taskbar hiển thị ngày giờ, Account ID + Region hiển thị trên thanh điều hướng AWS.
- **Ngôn ngữ:** tiếng Việt; nói rõ ràng, chậm, mỗi phần đúng thời lượng để không vượt 10:00.

---

## 2. Khung thời lượng tổng thể (mục tiêu 9:15 – tối đa 10:00)

| Mốc | Nội dung | Người nói | Hình ảnh / thao tác trên màn hình |
| :--- | :--- | :--- | :--- |
| 0:00 – 0:40 | Mở đầu: giới thiệu 2 thành viên, đề tài, tài khoản Lab, mục tiêu demo | TV1 + TV2 (mỗi người 1 câu) | Slide tiêu đề hoặc màn hình Desktop; hiện Account/Region AWS |
| 0:40 – 2:15 | Kiến trúc tổng thể, IaC & tài nguyên đang chạy | TV1 | Sơ đồ kiến trúc v2; CloudFormation stacks (`pwrot-*`) `CREATE/UPDATE_COMPLETE` |
| 2:15 – 4:15 | **Key feature 1:** Rotation tự động + log 4 bước + Versions + CloudTrail | TV1 | Secrets Manager tab Rotation/Versions; CloudWatch Logs stream 29/12; CloudTrail `RotationSucceeded` 20:08:04 29/12 |
| 4:15 – 6:15 | **Key feature 2:** Ứng dụng đọc secret có cache, CRUD RDS, tự phục hồi khi mật khẩu đổi | TV2 | SSM Session Manager trên EC2 TV2: chạy `curl`/Python gọi `/health`, `/db-check`, `/items`; trình bày kết quả `1045 → backoff → invalidate → reconnect` (log/ảnh chụp nếu không chạy lại) |
| 6:15 – 7:30 | **Monitoring & Alerting:** Dashboard, Alarm rotation, Alarm ứng dụng, SNS | TV1 (dashboard rotation) + TV2 (alarm ứng dụng) | CloudWatch Dashboard `pwrot-overview-dashboard`; Alarm `pwrot-rotation-error-alarm` `OK`; Alarm `pwrot-app-mysql-1045-exhausted` |
| 7:30 – 8:30 | **Bảo mật & Chi phí:** SG hardening, IAM LabRole, không lưu secret; Cost Explorer 2 tài khoản + tag | TV1 (SG) + TV2 (chi phí TV2) | EC2 Security Group inbound chỉ `10.0.0.0/16`; Cost Explorer Service TV1 `$44.06`, TV2 `$16.46`; tag audit |
| 8:30 – 9:20 | Sự cố thực tế & bài học; cleanup; kết luận | TV1 + TV2 (mỗi người 2–3 câu) | RDS/EC2 trạng thái `Stopped`; CloudFormation/Tagging; lời cảm ơn |
| 9:20 – 10:00 | Dự phòng trả lời câu hỏi / giới thiệu GitHub repo | TV1 | GitHub repo public + README |

> Nếu chạy dài hơn dự kiến, cắt bớt phần hỏi đáp; **không vượt 10:00** (video dài quá có thể bị trừ điểm theo rubric).

---

## 3. Kịch bản chi tiết theo từng đoạn

### Đoạn 1 – Mở đầu (0:00 – 0:40)
- **TV1:** "Xin chào thầy và các bạn, nhóm em gồm Trần Đăng Thắng MSSV 24110333 và Nguyễn Công Vinh MSSV 24110384. Đề tài 618: Automated Database Password Rotation with Secrets Manager. Hôm nay nhóm em demo trên hệ thống thật ở AWS Learner Lab, region `us-east-1`, hai tài khoản riêng: `0438-4072-4239` của Thắng và `2249-8152-2404` của Vinh."
- **TV2:** "Em là Công Vinh, phụ trách ứng dụng Flask đọc secret có cache, kiểm thử và giám sát phía ứng dụng. Em sẽ trình bày luồng ứng dụng tự phục hồi sau khi mật khẩu RDS được xoay vòng."

### Đoạn 2 – Kiến trúc & IaC (0:40 – 2:15)
- TV1 trình bày sơ đồ kiến trúc v2 (`docs/architecture/architecture_v2.png`):
  - RDS MySQL `db.t3.micro` trong private subnet, mã hóa bằng KMS key do Secrets Manager quản lý.
  - Secret `rds-db-credentials-app` bật rotation với Lambda `lambda-rotation-mysql` (Python 3.12, `LabRole`, đặt trong cùng VPC), gọi Secrets Manager qua VPC Interface Endpoint `secretsmanager`.
  - Ứng dụng Flask trên EC2 `t3.micro` (`LabInstanceProfile`) dùng `aws-secretsmanager-caching`, cache TTL 3600s, retry backoff khi gặp lỗi MySQL `1045`.
  - Hai tầng giám sát: Metric Filter `pwrot-rotation-error-filter` → metric `PasswordRotation/RotationErrors` → Alarm `pwrot-rotation-error-alarm` → SNS `pwrot-rotation-alerts`; và phía ứng dụng: Log Group `/aws/ec2/password-rotation-app` → metric `PasswordRotation/Application` → Alarm `pwrot-app-mysql-1045-exhausted`.
- Thao tác màn hình: mở CloudFormation → chỉ các stack `stack-password-rotation-w1`, `pwrot-rotation-network`, `pwrot-rotation-monitoring`, `pwrot-app-ec2`, `pwrot-dashboard` đang `CREATE_COMPLETE/UPDATE_COMPLETE`. (Nêu các template nằm trong `infra/` và được commit trên GitHub.)
- Nhấn mạnh: mọi tài nguyên gắn tag `Project=PasswordRotation`, `Owner`, `Environment=Dev`; không tạo IAM user/role mới, dùng `LabRole`/`LabInstanceProfile`.

### Đoạn 3 – Key feature 1: Rotation tự động (2:15 – 4:15) – TV1
- Mở **Secrets Manager → `rds-db-credentials-app` → tab Rotation** (không mở Secret value):
  - Nói: lịch hiện tại `AutomaticallyAfterDays = 7` (sau khi đã đổi về chu kỳ 7 ngày), `Last rotated` 29/12/2026 20:08:04 (+07) / 13:08:04 UTC, `Next rotation` 06/01/2027 06:59:59 (+07).
  - Giải thích ngắn: kỳ tự động đã chạy trong cửa sổ `cron(0 13 29 12 ? *)` (`Duration=1h`) lúc `20:08:01–20:08:04 +07` ngày 29/12/2026.
- Mở **tab Versions**: `ab489a1d…` đang `AWSCURRENT`, `66b95630…` là `AWSPREVIOUS`, không còn `AWSPENDING`; nói rõ không mở giá trị.
- Mở **CloudWatch Logs** stream `2026/12/29/[$LATEST]f932be0356e84900ba7253cd95821aa7` (hoặc ảnh `tv1_08a/08b/08c` nếu tải chậm): chỉ 4 bước `createSecret` → `setSecret` → `testSecret` → `finishSecret` cùng request, không có ERROR.
- Mở **CloudTrail → Event history** đã lọc `EventName=RotationSucceeded` (và `RotationStarted`): chỉ sự kiện ngày 29/12/2026 lúc 20:08:04 (+07).
- (Tùy chọn, nếu còn thời gian và RDS TV1 đang `Available`): Có thể bấm **Rotate secret immediately** trên Console để demo trực tiếp một lần rotation mới; **chỉ làm nếu đã chuẩn bị trước** và sau đó chụp lại màn hình Versions/CloudTrail. Nếu không chắc, bỏ qua và dùng bằng chứng kỳ 29/12 để tránh phát sinh lỗi thời gian thực.

### Đoạn 4 – Key feature 2: Ứng dụng & tự phục hồi (4:15 – 6:15) – TV2
- TV2 chia sẻ màn hình **SSM Session Manager** trên EC2 TV2 `i-09f2fd4c0db03e43e` (hoặc chạy lệnh qua SSM từ xa), trong thư mục dự án:
  - Gọi `curl -s http://127.0.0.1:5000/health` → thấy `status ok`.
  - Gọi `curl -s http://127.0.0.1:5000/db-check` → thấy `ok: 1`, `mysql_version: 8.0.46…`, `refreshes`, `total_reads`.
  - Gọi thử `POST /items` + `GET /items` (+ `DELETE /items/{id}`) để chứng minh CRUD thật vào RDS MySQL; giữ 1 request `400` nếu muốn minh họa validation.
  - Nêu cơ chế cache: `SecretCacheManager` dùng `aws-secretsmanager-caching` (TTL 3600s), không gọi Secrets Manager mỗi request; khi gặp `1045` thì `DatabaseClient` backoff rồi `invalidate()` và `refresh_secret_now()`.
- Trình bày kết quả kiểm thử đã chạy ngày 29/12 (mở `evidence/w4/tv2_unittest_10_10.png`, `tv2_e2e_final.png`, `tv2_app_recover_w4.png` hoặc `docs/test_report_w4.md`):
  - Unit test `Ran 10 tests in 35.821s – OK`; E2E 5 nhóm endpoint PASS (~3.82s, CRUD `id=5`, `404` sau xóa).
  - Sau rotation lúc `19:18:14 UTC 28/12`: request cũ gặp 1 lần `1045` lúc `19:18:57.196`, backoff `0.50s`, refresh cache và kết nối lại RDS lúc `19:19:01.923` – tổng độ trễ phục hồi `4.84s`, không cần khởi động lại ứng dụng.
- Nói rõ giới hạn: đây là "zero-downtime ở mức yêu cầu mới bị trễ một lần rồi tự phục hồi ngay", không phải không có bất kỳ lỗi nào; cache TTL 3600s cố ý để mô phỏng trường hợp xấu nhất.

### Đoạn 5 – Monitoring & Alerting (6:15 – 7:30)
- **TV1:** mở **CloudWatch → Dashboards → `pwrot-overview-dashboard`**, chỉ nhanh:
  - Widget Alarm `pwrot-rotation-error-alarm` đang `OK`;
  - Widget Lambda rotation: `Invocations`, `Errors` (=0), `Throttles`, `Duration` có đỉnh ngày 29/12;
  - Widget `Rotation error metric` ngưỡng 1; widget RDS MySQL connections & CPU; widget EC2 CPU/status check; widget log Lambda 4 bước.
- **TV2:** mở **CloudWatch → Alarms → `pwrot-app-mysql-1045-exhausted`** (hoặc ảnh `tv2_app_alarm_w4.png`): nói đã kiểm chứng chuỗi `structured log → metric filter → alarm` chuyển `In alarm` lúc `2026-12-28 19:20:16 UTC` khi gửi log giả lập `APP_MYSQL_1045_EXHAUSTED`; trạng thái hiện tại `OK`. Nêu SNS/email là kênh cảnh báo đã được kiểm chứng ở Tuần 3 (4/4 SNS actions thành công, subscription `Confirmed`).

### Đoạn 6 – Bảo mật & Chi phí (7:30 – 8:30)
- **TV1 (Bảo mật):** mở **EC2 → Security Groups → `sg-00e95e583c7cd8f54`**: inbound chỉ `SSH TCP 22` từ `10.0.0.0/16` (VPC CIDR), không còn `0.0.0.0/0`; nêu dùng SSM Session Manager để truy cập EC2, không dùng SSH công khai; Secrets Manager mã hóa bằng KMS; không commit secret/credentials; RDS `StorageEncrypted=False` là hạn chế chưa xử lý do Learner Lab/không tạo lại DB để tránh rủi ro dữ liệu.
- **TV1 (Chi phí TV1):** mở **Cost Explorer** (01–30/12, Monthly, Service): tổng Usage `$44.06` (RDS `$37.34`, VPC `$6.10`, còn lại ~`$0.62`), hạn mức Lab hiển thị `$50`; nêu RDS stopped vẫn tốn storage và VPC Endpoint tốn theo giờ.
- **TV2 (Chi phí TV2):** mở Cost Explorer TV2: tổng Usage `$16.46` (RDS `$10.60`, VPC `$5.37`, còn lại ~`$0.49`); hạn mức hiển thị trên Lab TV2 là `$100` (đề nghị đối chiếu lại khi nộp); nêu Cost Explorer theo tag chưa phân tách được do chưa bật Cost Allocation Tags, bù bằng Tagging API (`17` tài nguyên TV2, `23` tài nguyên TV1 mang `Project=PasswordRotation`).

### Đoạn 7 – Sự cố, bài học & kết luận (8:30 – 9:20)
- TV1 nêu 2–3 sự cố thật:
  1. Kỳ rotation 24/12 thất bại 5 lần vì SCP chặn khi Lab không hoạt động → bài học phải bật Lab/RDS trước cửa sổ; kỳ 29/12 đã thành công.
  2. Sau rotation, AWS tạm tính lịch `AutomaticallyAfterDays=365` do cron chỉ định ngày → chủ động đổi về 7 ngày (`NextRotationDate=2027-01-06 06:59:59 +07`).
  3. Hardening SG làm CloudFormation thay thế EC2 instance → cập nhật lại `AppInstanceId` cho Dashboard và Stop instance mới.
- TV2 nêu 1–2 sự cố thật:
  1. Bản `AWSPENDING` tồn đọng từ 26–27/12 do Lab tắt; khi bật lại và bấm Rotate immediately, Secrets Manager tự retry hoàn tất thay vì tạo bản mới.
  2. Cửa sổ cron 29/12 19:00 UTC cách lần rotate trước 23h41 (<24h) nên không kích hoạt kỳ mới; ghi nhận trung thực và đổi lại `rate(7 days)`.
- Cả hai nêu bài học: bật/stop tài nguyên đúng lúc, không xóa `AWSPENDING` thủ công, mỗi đầu việc commit riêng và kiểm tra link trước khi nộp.
- Cleanup: nêu trạng thái hiện tại RDS/EC2 đều `Stopped`; sau quay video nhóm sẽ chụp ảnh xác nhận cuối kỳ (và xóa stack nếu quyết định kết thúc hoàn toàn); cam kết không xóa trước khi vấn đáp.
- **TV2 lời kết:** cảm ơn thầy và các bạn đã theo dõi; giới thiệu repo GitHub public `https://github.com/thangdanglk-ui/aws-secrets-manager-password-rotation`.

---

## 4. Checklist trước khi bấm Record

- [ ] Cả 2 tài khoản đã Start Lab, RDS `Available`, EC2 `Running` (nếu cần); Region `us-east-1`.
- [ ] Đã kiểm tra không có tab/cửa sổ nào hiện mật khẩu, `Secret value`, Access Key, Session Token.
- [ ] Đã tắt thông báo hệ thống; email/SNS không bật popup.
- [ ] Camera/micro của 2 người hoạt động; đã thử ghi âm 10 giây.
- [ ] Cửa sổ trình duyệt và tab đã mở sẵn theo bảng 1.1; dashboard và Cost Explorer đã tải xong dữ liệu.
- [ ] Sơ đồ kiến trúc v2 (`docs/architecture/architecture_v2.png`) và các ảnh minh chứng cần dùng đã mở sẵn.
- [ ] Đã thống nhất ai nói đoạn nào và bấm đồng hồ bấm giờ; mục tiêu kết thúc ở 9:20–9:40.

## 5. Checklist sau khi quay

- [ ] Video ≤ 10 phút, cả 2 sinh viên xuất hiện và nói, thấy hệ thống chạy live trên AWS, thấy Account ID/Region/ngày giờ trên màn hình.
- [ ] Lưu video ngoài GitHub (OneDrive/Google Drive/YouTube unlisted) — **không commit video vào repo**; đặt tên rõ `Demo_P618_24110333_24110384.mp4`.
- [ ] Stop RDS `rds-mysql-password-rotation` và EC2 (cả 2 tài khoản), xác minh `Stopped`; chụp ảnh trạng thái cuối kỳ (`tv2_ec2_stopped.png`, `tv2_rds_stopped.png`, bổ sung `tv1_*` nếu có thay đổi).
- [ ] Ghi lại thời gian quay thực tế vào worklog Tuần 4 (mục TV2 31/12 và TV1 nếu có).
- [ ] (Nếu nhóm quyết định cleanup cuối kỳ) Xóa các CloudFormation stack theo thứ tự trong README rồi chụp ảnh `DELETE_COMPLETE`; nếu chỉ Stop thì ghi rõ trong báo cáo tổng kết là đã Stop, chưa xóa.
- [ ] Kiểm tra lại link GitHub/commit trong báo cáo tổng kết trả HTTP 200 khi không đăng nhập.
