# Application Source Skeleton (`src/`)

> **Tuần 1:** Khung mã nguồn ứng dụng Python trên Amazon EC2 (`LabInstanceProfile`), chuẩn bị cho việc triển khai cơ chế Secret Caching và kết nối Amazon RDS MySQL ở Tuần 2.

## Cấu trúc thư mục

```text
src/
├── README.md            # Tài liệu hướng dẫn cấu trúc & lộ trình triển khai
├── requirements.txt     # Danh sách thư viện Python cần thiết
├── config.py            # Cấu hình ứng dụng (AWS Region, Secret Name, Cache TTL)
├── secret_cache.py      # Module quản lý Secret Caching (TTL + Invalidation)
├── db.py                # Module kết nối Amazon RDS MySQL & xử lý retry khi Rotate
└── app.py               # Web server Flask (endpoints /health, /db-check)
```

## Biến môi trường dự kiến (Tuần 2)
* `AWS_REGION`: mặc định `us-east-1`
* `SECRET_NAME`: mặc định `rds-db-credentials-app`
* `SECRET_CACHE_TTL_SECONDS`: mặc định `300` (5 phút)
* `APP_PORT`: mặc định `80`

> **Lưu ý bảo mật:** Không lưu `AWS_ACCESS_KEY_ID` hay `AWS_SECRET_ACCESS_KEY` trong mã nguồn. Khi chạy trên EC2, `boto3` tự động lấy quyền thông qua `LabInstanceProfile`.
