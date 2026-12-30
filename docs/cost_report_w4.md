# Báo cáo chi phí Tuần 4 – Thành viên 1 (TV1)

> **Tài khoản:** AWS Academy Learner Lab `0438-4072-4239` – **Region:** `us-east-1`  
> **Kỳ lấy số liệu:** `2026-12-01` → `2026-12-31` (dữ liệu mới nhất tại thời điểm truy vấn `13:03 +07` ngày 30/12/2026)  
> **Nguồn:** AWS Cost Explorer API (`ce.get_cost_and_usage`, Metrics `UnblendedCost`, Filter `RECORD_TYPE=Usage`, GroupBy `SERVICE`/`DAILY`) + Cost Explorer Console + Resource Groups Tagging API.  
> **Nguyên tắc:** chỉ ghi số liệu thật truy vấn được; không ước lượng thay cho số liệu; không đưa mật khẩu/Access Key vào báo cáo.

---

## 1. Kết quả tổng quan

| Chỉ tiêu | Giá trị |
| :--- | ---: |
| Tổng chi phí Usage tháng 12/2026 (01–30/12, gồm mọi khoản dịch vụ tính phí) | **$44.0585** |
| Hạn mức AWS Academy Learner Lab hiển thị trên tài khoản TV1 | **$50.00** |
| Còn lại (ước tính theo Usage) | **≈ $5.94** |
| Số liệu ghi nhận ngày 28/12/2026 lúc 08:40 (01–28/12) | $42.38 |
| Số liệu truy vấn lại ngày 30/12/2026 cho 01–28/12 | $43.3889 |
| Chi phí riêng ngày 29/12/2026 (ngày rotation tự động) | $0.6696 |
| Chi phí riêng ngày 30/12/2026 tại thời điểm truy vấn | $0.0000 (chưa chốt/ chưa ghi nhận trong Cost Explorer) |

> **Ghi chú về chênh lệch:** số `$42.38` ngày 28/12 là số Cost Explorer xuất hiện tại thời điểm đó; khi truy vấn lại ngày 30/12, cùng khoảng 01–28/12 đã là `$43.3889` do dữ liệu tính phí (chủ yếu RDS storage/backup và VPC Endpoint theo giờ) được cập nhật trễ vài giờ. Báo cáo dùng số truy vấn mới nhất và giữ nguyên số cũ để đối chiếu.

## 2. Chi tiết theo dịch vụ (01–30/12/2026, Usage)

| Dịch vụ | Chi phí (USD) | Tỷ trọng | Ghi chú |
| :--- | ---: | ---: | :--- |
| Amazon Relational Database Service (RDS) | 37.3371 | 84.74% | RDS MySQL `db.t3.micro` chạy nhiều phiên + storage/backup tính cả khi stopped |
| Amazon Virtual Private Cloud (VPC) | 6.1038 | 13.85% | VPC Interface Endpoint `secretsmanager` tính phí theo giờ + NAT/Public IPv4 nếu có |
| EC2 - Other | 0.2563 | 0.58% | EBS của EC2, Public IPv4 |
| AWS Secrets Manager | 0.2430 | 0.55% | Secret `rds-db-credentials-app`, API calls, rotation |
| AWS Cost Explorer | 0.0500 | 0.11% | Phí truy vấn Cost Explorer API/Console |
| Amazon Elastic Compute Cloud - Compute | 0.0489 | 0.11% | EC2 `t3.micro` chạy các phiên ngắn |
| AmazonCloudWatch | 0.0191 | 0.04% | Logs, alarms, dashboard |
| AWS Key Management Service | 0.0001 | 0.00% | KMS key do Secrets Manager dùng |
| Amazon Simple Storage Service | 0.0001 | 0.00% | Lưu trữ nhỏ |
| Amazon SNS, CloudWatch Events, CloudShell, CloudFormation, Lambda | 0.0000 | 0.00% | Trong free tier / không vượt ngưỡng tính phí |
| **Tổng** | **44.0585** | **100%** | |

### 2.1. Chi tiết theo ngày (25–30/12/2026)

| Ngày | Chi phí (USD) | Ghi chú |
| :--- | ---: | :--- |
| 25/12/2026 | 1.0512 | Ngày rotation đầu (07:38 +07) và kiểm thử Alarm |
| 26/12/2026 | 0.5910 | |
| 27/12/2026 | 0.5910 | |
| 28/12/2026 | 0.6772 | Ngày kiểm tra `testSecret`, chụp ảnh Tuần 4 đợt 1 |
| 29/12/2026 | 0.6696 | Ngày rotation tự động 20:08 +07; RDS/EC2 bật trong cửa sổ |
| 30/12/2026 | 0.0000 | Chưa ghi nhận khi truy vấn lúc 13:03 +07 |

## 3. Phân tích ngân sách và rủi ro

1. **RDS là khoản lớn nhất (84.7%).** RDS `stopped` vẫn tính phí **storage** (và backup vượt free tier nếu có) nên chi phí mỗi ngày vẫn khoảng `$0.5–0.7` dù không bật instance. Đây là lý do từ 25/12 đến 29/12 mỗi ngày đều phát sinh chi phí dù phần lớn thời gian RDS ở trạng thái `Stopped`.
2. **VPC Interface Endpoint (~$0.01/giờ/AZ)** là khoản cố định thứ hai (13.85%); không thể tắt nếu muốn Lambda trong private subnet gọi Secrets Manager mà không dùng NAT.
3. **Còn lại ~$5.94 (tới $50).** Nếu giữ nguyên mức `$0.59–0.67/ngày`, đến hết 31/12 dự kiến phát sinh thêm khoảng `$0.6–0.7`, vẫn trong hạn mức `$50`. Tuy nhiên cần hạn chế bật RDS/EC2 ngoài các buổi demo/kiểm thử vì mỗi giờ RDS `db.t3.micro` chạy (~$0.017/giờ) cộng dồn nhanh nếu để quên.
4. **Hành động đã thực hiện để giảm chi phí:** Stop EC2 `i-0b0469f6e1efadf19` và RDS `rds-mysql-password-rotation` ngay sau khi hoàn tất kiểm chứng ngày 30/12; không bật lại tài nguyên khi chưa cần; không xóa Secret/Lambda/Log Group trước khi quay video demo.
5. **Chưa thấy credit thưởng Learner Lab trừ trong API Usage** (Cost Explorer API trả `UnblendedCost` phần Usage); số hiển thị ở AWS Academy (budget `$50`) có thể khác nhẹ so với Usage thực tế do cách tính credit của Learner Lab. Ghi nhận trung thực, không tự nâng hạn mức lên `$100`.

## 4. Phân tích theo tag

| Hạng mục | Kết quả |
| :--- | :--- |
| Cost Explorer `Group by = Tag` | Hiển thị **`No tags`** – Cost Allocation Tags (Project/Owner/Environment/ManagedBy) chưa được kích hoạt thành cost allocation tag trong Learner Lab nên Cost Explorer không nhóm được chi phí theo tag. Minh chứng: `evidence/w4/tv1_14b_cost_explorer_tag_no_tags.png`. |
| Resource Groups Tagging API (`get_resources`, `TagFilters=[Project=PasswordRotation]`) | **23 tài nguyên** trả về, tất cả gắn `Project=PasswordRotation` và `Owner=TranDangThang-24110333`; các stack/dashboard/alarm/SG/VPC Endpoint có thêm `Environment=Dev`; tài nguyên nền (VPC, subnet, route table, IGW, RDS, secret, subnet group) có `Project` + `Owner`. |
| Lưu ý | Tagging API còn liệt kê instance `i-05129520536239757` đã terminate (index trễ); instance hiện tại là `i-0b0469f6e1efadf19` (`stopped`). |

Chi tiết đầy đủ 23 tài nguyên: xem `evidence/w4/tv1_17_tag_audit.txt` (tạo lúc `13:03:52 +07` ngày 30/12/2026).

**Kiến nghị (lesson learned):** trong giai đoạn đầu cần bật **Cost Allocation Tags** cho `Project`/`Owner` (Billing → Cost allocation tags) và chờ 24 giờ để Cost Explorer phân tách chi phí theo tag; nếu không, chỉ có thể xác nhận tag bằng Tagging API như đã làm.

## 5. Minh chứng đã lưu (trong `evidence/w4/`)

| Tệp | Nội dung |
| :--- | :--- |
| `tv1_13_cost_explorer_service.png` | Cost Explorer 01–30/12, Monthly, Group by Service (chart + bảng Cost and usage breakdown) |
| `tv1_13a_cost_explorer_service_params.png` | Cùng tham số thời gian, phần Report parameters |
| `tv1_13b_billing_bills_dec.png` | Trang Bills tháng 12/2026 |
| `tv1_13c_cost_breakdown.png`, `tv1_13d_cost_breakdown_rows.png` | Bảng chi tiết theo dịch vụ |
| `tv1_14b_cost_explorer_tag_no_tags.png` | Group by Tag hiển thị `No tags` |
| `tv1_17_tag_audit.txt` | Audit tag qua Resource Groups Tagging API + trạng thái EC2/RDS/Alarm/Stack lúc 13:03 |

## 6. Hạn chế và việc tiếp theo

- Cost Explorer API không trả credit/khuyến mại Learner Lab; số liệu trong báo cáo là **Usage (UnblendedCost)** – cần đối chiếu với màn hình Budget của AWS Academy khi chốt báo cáo tổng kết.
- Chi phí ngày 30/12 chưa được Cost Explorer ghi nhận tại thời điểm truy vấn; số tổng thực tế có thể tăng nhẹ sau khi hoàn tất dữ liệu tính phí.
- Sau khi quay video demo, cần thực hiện cleanup cuối kỳ (xóa các CloudFormation stack) và chụp ảnh `tv1_21`/`tv1_22` nếu nhóm chọn xóa hoàn toàn; nếu chỉ Stop thì ghi rõ trong báo cáo tổng kết là đã Stop.
