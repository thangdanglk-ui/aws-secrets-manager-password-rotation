# Ứng dụng Web Python – Secret Caching & CRUD Amazon RDS MySQL (`src/`)

Ứng dụng Flask chạy trên **Amazon EC2 (`LabInstanceProfile`)** đọc thông tin đăng nhập CSDL động từ **AWS Secrets Manager** có cơ chế **TTL Caching + tự động làm mới cache khi gặp lỗi MySQL `1045`** (đảm bảo 0 giây downtime khi xoay vòng mật khẩu).

## Cấu trúc mã nguồn
```text
src/
├── requirements.txt                # Thư viện Python (boto3, PyMySQL, Flask, ...)
├── config.py                       # Đọc cấu hình từ biến môi trường
├── secret_cache.py                 # SecretCacheManager (thread-safe TTL cache + invalidate)
├── db.py                           # DatabaseClient (CRUD MySQL + retry 1 lần khi lỗi 1045)
├── app.py                          # REST API Flask (/health, /db-check, /init-db, /items)
└── tests/
    └── test_app_and_caching.py     # Unit test (mock Secrets Manager & MySQL)
```

## 1. Chạy kiểm thử cục bộ (Unit Test)
```bash
cd src
pip install -r requirements.txt
python -m unittest discover -s tests -v
```

## 2. Triển khai & Kiểm thử trên Amazon EC2 (khi hạ tầng đã sẵn sàng)
Đảm bảo EC2 đã gắn IAM **`LabInstanceProfile`** và Security Group của RDS cho phép cổng `3306` từ EC2:
```bash
export AWS_REGION=us-east-1
export SECRET_NAME=<ten-secret-tu-cloudformation>
export SECRET_CACHE_TTL_SECONDS=300
export APP_PORT=8080

python app.py
```

Kiểm tra nhanh các API CRUD:
```bash
curl http://localhost:8080/health
curl http://localhost:8080/db-check
curl -X POST http://localhost:8080/init-db
curl -X POST http://localhost:8080/items -H "Content-Type: application/json" -d '{"name":"Test Item","description":"RDS CRUD check"}'
curl http://localhost:8080/items
```
