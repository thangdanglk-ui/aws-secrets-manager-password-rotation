# Rotation Lambda (RDS MySQL)

Lambda thực hiện xoay vòng mật khẩu RDS MySQL theo mô hình 4 bước của AWS Secrets Manager:

| Bước | Hàm | Việc làm |
|---|---|---|
| 1 | `createSecret` | Sinh mật khẩu mới (32 ký tự), lưu thành phiên bản `AWSPENDING` |
| 2 | `setSecret` | Kết nối RDS MySQL bằng mật khẩu hiện tại (hoặc pending nếu gặp lỗi 1045), chạy `ALTER USER ... IDENTIFIED BY ...` |
| 3 | `testSecret` | Kết nối RDS bằng mật khẩu mới và chạy `SELECT 1` |
| 4 | `finishSecret` | Chuyển nhãn `AWSCURRENT` sang phiên bản mới |

## Yêu cầu môi trường
- Runtime: **Python 3.12** (x86_64), timeout **30 giây**, bộ nhớ 128 MB.
- IAM Role: `LabRole` (của AWS Academy Learner Lab) — cần quyền `secretsmanager:GetSecretValue`, `PutSecretValue`, `DescribeSecret`, `UpdateSecretVersionStage` và quyền kết nối RDS trong VPC.
- Đặt Lambda **trong VPC** (2 private subnet), gắn security group `LambdaSgId` từ stack `infra/rotation-network.yaml`.
- Secret phải chứa đủ các trường: `engine` (`mysql`), `host`, `port`, `username`, `password` (đúng định dạng secret Tuần 1 đã tạo).

## Đóng gói
Chạy trong thư mục `lambda/rotation`:

```powershell
powershell -ExecutionPolicy Bypass -File build_lambda.ps1
```

Kết quả: `dist/rotation_lambda.zip` (đã kèm PyMySQL và handler `lambda_function.lambda_handler`).
Thư mục `build/` và `dist/` được `.gitignore` bỏ qua, không commit file zip.

## Xử lý sự cố nhanh
- **Timeout khi gọi Secrets Manager**: kiểm tra stack `rotation-network.yaml` (VPC Interface Endpoint `secretsmanager`, `PrivateDnsEnabled = true`) và security group của endpoint.
- **Lỗi 1045 khi `setSecret`**: Lambda tự thử `AWSCURRENT` trước rồi `AWSPENDING`; nếu vẫn lỗi, kiểm tra username trong secret có đúng master user RDS không.
- **Lỗi xác thực `caching_sha2_password`**: dùng `build_lambda.ps1` bản mới (có tùy chọn tải wheel `cryptography` cho Linux), hoặc chuyển user RDS sang `mysql_native_password` trong phạm vi bài lab.
- **`AccessDeniedException`**: kiểm tra `LabRole` còn đủ quyền Secrets Manager hay không.
