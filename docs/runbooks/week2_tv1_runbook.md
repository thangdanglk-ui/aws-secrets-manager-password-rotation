# Runbook Tuần 2 – Thành viên 1 (Hạ tầng, EC2, Lambda Rotation & KMS)

> Người thực hiện: **Trần Đăng Thắng – MSSV 24110333**
> Thời gian: **12/12/2026 – 18/12/2026** · Region: **us-east-1** · Môi trường: **AWS Academy Learner Lab**
> Mục tiêu: hoàn thành 5 đầu việc trong `Ke_hoach_Tuan_2.docx` (tổng 9.5 giờ), mỗi đầu việc có commit/evidence rõ ràng.

---

## 0. Chuẩn bị
- [ ] Bật **Learner Lab → Start Lab**, đợi biểu tượng AWS chuyển xanh; xác nhận **Account ID `0438-4072-4239`**, **Region `us-east-1`**.
- [ ] Mở sẵn CloudShell hoặc AWS Console tab EC2 / RDS / Secrets Manager / Lambda / S3.
- [ ] Lấy Outputs của stack Tuần 1 (`stack-password-rotation-w1`):
  `VpcId`, `PublicSubnetId`, `RdsEndpoint`, `RdsPort`, `SecretArn`.
  Nếu stack chưa có `PrivateSubnet1Id`, `PrivateSubnet2Id`, `RdsSecurityGroupId`: vào **CloudFormation → stack `stack-password-rotation-w1` → Update stack → Make a direct update → Replace existing template → Upload a template file** → chọn `infra/vpc-rds-foundation.yaml` → Next. Ở bước Parameters giữ nguyên toàn bộ giá trị cũ (với `DbMasterPassword` chọn **Use existing value**, tuyệt đối không nhập mật khẩu mới) → Next → Update stack. Việc này chỉ thêm Outputs, không thay đổi tài nguyên.
- [ ] Quy tắc vàng: **không chụp/không lưu mật khẩu, không gửi Access Key**; ảnh minh chứng phải **full-screen, không cắt**, thấy Account ID, Region, ngày/giờ máy.

---

## 1. Kiểm tra hạ tầng Tuần 1 (1.0 giờ) – commit/evidence đầu tiên
Kiểm tra và ghi lại (không cần tạo mới):
1. **RDS**: trạng thái `Available`, endpoint, port `3306`, `PubliclyAccessible = No`, `db.t3.micro`.
2. **Security Group** `sg-rds-mysql-internal`: chỉ mở TCP 3306 từ `10.0.0.0/16`.
3. **Secret** `rds-db-credentials-app`: có các key `engine, host, port, username, password, dbname`; xem **Encryption key** (KMS) ở tab Secret details.
4. **LabInstanceProfile**: IAM → Roles → `LabRole`; EC2 → Instance profiles → `LabInstanceProfile` (gắn `LabRole`).

**Ảnh cần chụp:** `evidence/w2/w2_infra_check.png` (RDS + SG), `evidence/w2/w2_secret_kms.png` (Secret details có KMS key).
**Bàn giao cho TV2 ngay khi xong:** endpoint, port, username, tên secret, tên DB (`appdb`), VPC ID, Public Subnet ID.

---

## 2. Dựng EC2 cho ứng dụng (1.5 giờ)
Template: `infra/app-ec2.yaml` (tạo `AppSecurityGroup` + `ec2-app-password-rotation` dùng `LabInstanceProfile`, cài sẵn Python 3, boto3, aws-secretsmanager-caching, PyMySQL, mariadb105).

1. Console → **CloudFormation → Create stack → With new resources (standard)** → Upload template `infra/app-ec2.yaml`.
2. Stack name: `pwrot-app-ec2`.
3. Parameters:
   - `VpcId`, `PublicSubnetId`: lấy từ Outputs stack Tuần 1.
   - `KeyName`: `vockey` (mặc định Learner Lab).
   - `InstanceProfileName`: `LabInstanceProfile`.
   - `SshAllowedCidr`: thay `0.0.0.0/0` bằng **IP công khai của bạn `/32`** (lấy tại https://checkip.amazonaws.com). Chỉ dùng `0.0.0.0/0` nếu không thể xác định IP.
4. Chờ `CREATE_COMPLETE`; xem tab **Outputs**: `PublicIp`, `SshCommand`.

**Kiểm tra trên EC2** (CloudShell/SSH bằng key `vockey.pem` trong Learner Lab):
```bash
ssh -i vockey.pem ec2-user@<PublicDnsName>
python3 --version
python3 -c "import boto3, aws_secretsmanager_caching, pymysql; print('libs OK')"
```
**Ảnh cần chụp:** `evidence/w2/ec2_running.png` (EC2 Instance state = Running, có Instance profile `LabInstanceProfile`).

---

## 3. Mạng cho Lambda Rotation (thuộc đầu việc Lambda – 4.0 giờ)
Template: `infra/rotation-network.yaml` tạo `sg-lambda-rotation`, `sg-vpce-secretsmanager` và **VPC Interface Endpoint** `vpce-secretsmanager` (Private DNS bật) trong 2 private subnet.

1. CloudFormation → Create stack → Upload `infra/rotation-network.yaml`.
2. Stack name: `pwrot-rotation-network`.
3. Parameters: `VpcId`, `PrivateSubnet1Id`, `PrivateSubnet2Id` (từ Outputs stack Tuần 1).
4. Chờ `CREATE_COMPLETE`, ghi lại `LambdaSecurityGroupId`.

> Vì sao cần endpoint: Lambda nằm trong private subnet không có NAT sẽ không gọi được API `secretsmanager.amazonaws.com` nếu thiếu endpoint này.

**Ảnh cần chụp:** `evidence/w2/vpc_endpoint.png` (VPC → Endpoints: `vpce-secretsmanager` Available).

---

## 4. Đóng gói Lambda Rotation (4.0 giờ)
Tại thư mục repo, chạy:
```powershell
cd lambda\rotation
powershell -ExecutionPolicy Bypass -File build_lambda.ps1
```
Kết quả: `lambda\rotation\dist\rotation_lambda.zip` (gồm `lambda_function.py` + PyMySQL, tùy chọn kèm `cryptography` cho Linux).

Mã nguồn đã có: `lambda/rotation/lambda_function.py` (4 bước `createSecret → setSecret → testSecret → finishSecret`).

---

## 5. Tạo Lambda trên Console (4.0 giờ)
**Cách A – Console (khuyến nghị cho Learner Lab):**
1. Lambda → **Create function** → Author from scratch:
   - Function name: `lambda-rotation-mysql`
   - Runtime: **Python 3.12**, Architecture: **x86_64**
   - Permissions: **Use an existing role → `LabRole`**
2. Tab **Code → Upload from → .zip file** → chọn `rotation_lambda.zip` → Save.
3. **Configuration → General configuration → Edit**: Timeout **30 sec**, Memory **128 MB**.
4. **Configuration → VPC → Edit**:
   - VPC: VPC của dự án
   - Subnets: **2 Private Subnets** (us-east-1a, us-east-1b)
   - Security groups: `sg-lambda-rotation` (Output `LambdaSecurityGroupId`)
5. Kiểm tra `LabRole` có quyền Secrets Manager (`GetSecretValue`, `PutSecretValue`, `DescribeSecret`, `UpdateSecretVersionStage`).

**Cách B – CloudFormation (khi muốn IaC đầy đủ):**
- Upload `rotation_lambda.zip` lên một bucket S3 cùng region (ví dụ `rotation-lambda-<account-id>`).
- Deploy `infra/rotation-lambda.yaml` với các tham số: `LambdaCodeBucket`, `LambdaCodeKey`, `LambdaRoleArn` (ARN của `LabRole`), `LambdaSecurityGroupId`, `PrivateSubnet1Id`, `PrivateSubnet2Id`, `RotationIntervalDays = 7`.

**Ảnh cần chụp:** `evidence/w2/rotation_lambda_config.png` (Lambda Code + VPC config + LabRole).

---

## 6. Bật Rotation Schedule và chạy thử (2.0 giờ)
1. Secrets Manager → Secret `rds-db-credentials-app` → tab **Rotation → Edit rotation**:
   - Automatic rotation: **On**
   - Rotation interval: **7 days**
   - Rotation function: `lambda-rotation-mysql`
   - Save.
2. Bấm **Rotate secret immediately**; đợi trạng thái Rotation completed (có thể mất 30–90 giây).
3. Kiểm tra:
   - Tab **Versions**: xuất hiện phiên bản mới mang nhãn `AWSCURRENT`, phiên bản cũ là `AWSPREVIOUS`.
   - **Secret value**: vẫn đủ các key, `password` đã đổi so với trước.
   - RDS vẫn `Available`, kết nối `mysql` trên EC2 bằng mật khẩu mới thành công:
     ```bash
     mysql -h <RdsEndpoint> -P 3306 -u admin -p appdb -e "SELECT 1;"
     ```
   - CloudWatch Logs của Lambda `/aws/lambda/lambda-rotation-mysql`: thấy log `createSecret`, `setSecret`, `testSecret`, `finishSecret`.

**Ảnh cần chụp:** `evidence/w2/rotation_success.png` (Rotation status + versions), `evidence/w2/secret_versions.png` (AWSCURRENT/AWSPREVIOUS), `evidence/w2/lambda_logs.png` (log 4 bước).

**Sau khi xong việc:** stop EC2 và RDS nếu chưa dùng tiếp để tiết kiệm ngân sách Lab.

---

## 7. Xử lý sự cố thường gặp
| Hiện tượng | Nguyên nhân thường gặp | Cách xử lý |
|---|---|---|
| Lambda timeout / `Connection refused` ở bước gọi Secrets Manager | Thiếu VPC endpoint hoặc endpoint sai subnet/SG | Kiểm tra stack `pwrot-rotation-network`, `PrivateDnsEnabled = true` |
| `AccessDeniedException` khi Lambda gọi Secrets Manager | `LabRole` thiếu quyền | Kiểm tra policy của `LabRole` trong IAM Console |
| `1045 Access denied` ở `setSecret` | Mật khẩu `AWSCURRENT` cũ không còn đúng hoặc username sai | Kiểm tra username trong secret; Lambda đã tự fallback sang `AWSPENDING` |
| `cryptography is required for sha256_password / caching_sha2_password` | User RDS dùng `caching_sha2_password` | Chạy lại `build_lambda.ps1` (tải wheel `cryptography`), upload zip mới |
| Không SSH được EC2 | `SshAllowedCidr` chưa đúng IP | Sửa parameter stack `pwrot-app-ec2` hoặc dùng EC2 Instance Connect/SSM |
| EC2 Instance Connect báo `Error establishing SSH connection` | Security Group chỉ mở port 22 từ IP cá nhân, trong khi EIC kết nối từ dải IP của AWS | Dùng **SSM Session Manager** (agent có sẵn nhờ `LabInstanceProfile`) hoặc thêm ingress `18.206.107.24/29` (dải EIC us-east-1) |
| `ModuleNotFoundError: No module named 'boto3'` trên EC2 | Python hệ thống AL2023 chưa có thư viện, pip cũ không hỗ trợ `--break-system-packages` | Tạo venv: `python3 -m venv /tmp/venv && /tmp/venv/bin/pip install boto3 aws-secretsmanager-caching pymysql` rồi chạy `/tmp/venv/bin/python scripts/verify_rotation.py` |

---

## 8. Checklist minh chứng & bàn giao TV2
- [x] `evidence/w2/ec2_running.png`, `ec2_outputs.png`
- [x] `evidence/w2/w2_stack_outputs.png`, `w2_stack_outputs_2.png`
- [x] `evidence/w2/vpc_endpoint.png`, `w2_rotation_network_outputs.png`
- [x] `evidence/w2/rotation_lambda_code.png`, `rotation_lambda_config.png`, `rotation_lambda_vpc.png`
- [x] `evidence/w2/rotation_schedule.png`, `secret_versions.png`, `lambda_logs_1.png`, `lambda_logs_2.png`
- [x] `evidence/w2/crud_1045.png` (CRUD + lỗi 1045 với mật khẩu mới)
- [x] Gửi TV2: EC2 Public IP/DNS + hướng dẫn SSM, RDS endpoint/port, tên secret, VPC/SG.
- [x] Commit đã đẩy lên nhánh `Thang_W2`; cuối tuần gộp vào `main` và ghi worklog Tuần 2.

## 9. Đối chiếu giờ làm việc Tuần 2 (dự kiến 9.5 giờ)
| Đầu việc | Giờ |
|---|---|
| Rà soát RDS/Secret/KMS/SG/LabInstanceProfile | 1.0 |
| Dựng EC2 + kiểm tra SSH/thư viện | 1.5 |
| Thiết kế + viết Lambda rotation, đóng gói | 4.0 |
| VPC endpoint, bật rotation schedule, chạy thử | 2.0 |
| Worklog + báo cáo, kiểm tra link | 1.0 |
| **Tổng** | **9.5** |
