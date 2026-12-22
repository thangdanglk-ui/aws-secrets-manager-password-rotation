# Ứng dụng Web Python – Secret Caching, CRUD RDS & CloudWatch Monitoring (`src/`)

Ứng dụng Flask chạy trên **Amazon EC2 (`LabInstanceProfile`)** đọc thông tin đăng nhập CSDL động từ **AWS Secrets Manager** qua thư viện `aws-secretsmanager-caching`, kết hợp cơ chế **Exponential Backoff + Cache Invalidation khi gặp lỗi MySQL `1045`** và đẩy log sự kiện có cấu trúc lên **Amazon CloudWatch Logs**.

## Cấu trúc mã nguồn
```text
src/
├── requirements.txt                # Thư viện Python (boto3, aws-secretsmanager-caching, PyMySQL, cryptography, Flask)
├── config.py                       # Đọc cấu hình từ biến môi trường (AWS_REGION, SECRET_NAME, TTL, backoff, CW_LOG_GROUP)
├── secret_cache.py                 # SecretCacheManager (aws-secretsmanager-caching + refresh_secret_now)
├── cloudwatch_logger.py            # Định dạng & đẩy log 1045 có cấu trúc lên CloudWatch Logs
├── db.py                           # DatabaseClient (CRUD MySQL + retry backoff khi lỗi 1045)
├── app.py                          # REST API Flask (/health, /db-check, /init-db, /cache/invalidate, /items)
├── test_crud_and_rotation.py       # Script CLI kiểm thử trực tiếp CRUD & phục hồi sau rotation trên EC2
└── tests/
    ├── test_app_and_caching.py     # Unit test: caching, backoff, hết retry 1045 & CloudWatch structured log
    └── test_e2e_endpoints.py       # Kiểm thử End-to-End tự động cả 5 nhóm endpoint Flask
```

## 1. Chạy toàn bộ Unit Test & E2E Test cục bộ (không cần AWS)
```bash
python -m unittest discover -s src/tests -v
```

## 2. Kiểm thử End-to-End 5 nhóm Endpoint trên Amazon EC2 (Tuần 3)
Khi RDS và EC2 (`LabInstanceProfile`) đang chạy, chỉ cần 1 cửa sổ SSM Session Manager duy nhất:
```bash
cd ~/aws-secrets-manager-password-rotation/src
export AWS_REGION=us-east-1
export SECRET_NAME=rds-db-credentials-app
export CW_LOG_GROUP=/aws/ec2/password-rotation-app

# Tự bật Flask server tạm trong tiến trình và kiểm thử đủ 5 nhóm endpoint với RDS thật:
python3 tests/test_e2e_endpoints.py --spawn-server
```
*(Nếu đã bật sẵn `python3 app.py` ở cổng `8080`, có thể chạy `python3 tests/test_e2e_endpoints.py --base-url http://127.0.0.1:8080`.)*

## 3. Kiểm chứng CloudWatch Metric Filter & Alarm (`pwrot-app-mysql-1045-exhausted`)
Sau khi deploy stack CloudFormation `infra/app-monitoring.yaml`:
```bash
cd ~/aws-secrets-manager-password-rotation/src
export AWS_REGION=us-east-1
export CW_LOG_GROUP=/aws/ec2/password-rotation-app
python3 cloudwatch_logger.py --event APP_MYSQL_1045_EXHAUSTED
```
Đợi khoảng 1 phút trên CloudWatch Console để quan sát metric `AppMysql1045ExhaustedCount` tăng lên `1` và Alarm chuyển sang `ALARM` (sau đó tự trở về `OK` ở chu kỳ kế tiếp).
