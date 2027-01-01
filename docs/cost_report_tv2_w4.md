# Báo cáo Chi phí & Kiểm kê Tag Tài khoản Thành viên 2 (Tuần 4)

> **Dự án:** Automated Database Password Rotation with Secrets Manager (Group: Databases – Mã nhóm 618)  
> **Người thực hiện:** Nguyễn Công Vinh – MSSV: `24110384` (Thành viên 2 – GitHub: `CongVinh12`)  
> **Tài khoản AWS:** AWS Academy Learner Lab Account ID `2249-8152-2404` · Region `us-east-1`  
> **Kỳ thống kê:** `01/12/2026 – 30/12/2026` (truy xuất lúc `02:13 – 02:17` ngày `30/12/2026` giờ VN = `19:13 – 19:17 UTC` ngày `29/12/2026`).  

---

## 1. Chi phí tháng 12/2026 theo Dịch vụ (Cost Explorer – Usage, chưa trừ Credit)

* **Phương pháp đo:** Trên AWS Academy Learner Lab, khoản `Credit` (giá trị âm) bù trừ `Usage` (giá trị dương) khiến tổng ròng hiển thị `$0.00`. Để phản ánh đúng chi phí tiêu thụ thực tế so với **hạn mức `$50` hiển thị trên giao diện Learner Lab** (`Used $17.8 of $50` lúc `16:05` ngày `31/12/2026`), báo cáo lọc theo `Charge type / RECORD_TYPE = Usage` trên cả giao diện **Cost Explorer** và API **`ce.get_cost_and_usage`**.
* **Minh chứng:** [evidence/w4/tv2_cost_service.png](../evidence/w4/tv2_cost_service.png) · [evidence/w4/tv2_tag_audit.png](../evidence/w4/tv2_tag_audit.png) · [evidence/w4/tv2_account_context_w4.png](../evidence/w4/tv2_account_context_w4.png) · [evidence/w4/tv2_budget_limit.png](../evidence/w4/tv2_budget_limit.png)

| Dịch vụ AWS | Chi phí tháng 12/2026 (USD) | Tỷ trọng | Ghi chú thực tế |
| :--- | :---: | :---: | :--- |
| **Amazon Relational Database Service (RDS)** | **$10.60** (`$10.6036`) | 64.4% | Thành phần lớn nhất (`rds-mysql-password-rotation`, `db.t3.micro` + 20 GB gp3); luôn `Stop temporarily` ngay sau mỗi phiên kiểm thử, phần storage vẫn phát sinh vài cent/ngày. |
| **Amazon Virtual Private Cloud (VPC)** | **$5.37** (`$5.3653`) | 32.6% | Chủ yếu từ VPC Interface Endpoint `vpce-0e31c4783abeb96f5` (`secretsmanager`) tính phí theo giờ (~`$0.01/giờ/AZ`) kể cả khi RDS/EC2 đã Stop. |
| **EC2 – Other** | **$0.26** (`$0.2572`) | 1.6% | Ổ đĩa EBS gp3 gắn với EC2 ứng dụng. |
| **AWS Secrets Manager** | **$0.16** (`$0.1638`) | 1.0% | Phí lưu trữ 1 secret (`$0.40/tháng` tính theo ngày sử dụng) + số lượng API call nhỏ nhờ cơ chế caching (`aws-secretsmanager-caching`). |
| **Amazon EC2 – Compute** | **$0.05** (`$0.0520`) | 0.3% | Instance `t3.micro` (`i-09f2fd4c0db03e43e`) chỉ bật ngắn trong các phiên kiểm thử. |
| **Amazon CloudWatch** | **$0.02** (`$0.0219`) | 0.1% | Log Groups (`/aws/ec2/password-rotation-app`, `/aws/lambda/lambda-rotation-mysql`), Metric Filters và CloudWatch Alarm. |
| **AWS KMS / Amazon S3 / CloudWatch Events** | **< $0.01** (`$0.0003`) | ~0.0% | KMS `$0.0002`, S3 `$0.0001`, CloudWatch Events `$0.0000`. |
| **Tổng cộng** | **$16.46** (`$16.4641`) | **100%** | **An toàn trong hạn mức `$50` Learner Lab (`Used $17.8 of $50` trên màn hình Lab lúc `16:05` ngày `31/12/2026`, tức ~`35.6%` hạn mức).** |

---

## 2. Phân tích Chi phí theo Tag & Kiểm kê Tag Tài nguyên (Tag Audit)

* **Trạng thái Cost Explorer theo Tag (`Project`):** Khi nhóm theo `Tag: Project` (`tv2_cost_tag.png` & API `ce.get_cost_and_usage`), toàn bộ `$16.4641` hiển thị dưới nhóm `Project$` (chưa phân tách được theo giá trị thẻ) do **Cost Allocation Tags** chưa được kích hoạt/không cấp quyền bật trên môi trường AWS Academy Learner Lab.
* **Kiểm kê Tag thực tế bằng `resourcegroupstaggingapi` (`tv2_tag_audit.png`):**
  * Ghi nhận **17 tài nguyên** đang mang thẻ **`Project=PasswordRotation`** trong tài khoản `2249-8152-2404` (`us-east-1`):
    * **2 tài nguyên thuộc stack Tuần 3 `pwrot-app-monitoring`** (`/aws/ec2/password-rotation-app`, `pwrot-app-mysql-1045-exhausted`): gắn đầy đủ 4 thẻ chuẩn `Project=PasswordRotation`, `Owner=NguyenCongVinh-24110384`, `Environment=Dev`, `ManagedBy=CloudFormation`.
    * **15 tài nguyên thuộc hạ tầng nền Tuần 1–2** (VPC `vpc-0c6acf1e7290942f`, 3 Subnets, IGW, 2 Route Tables, 3 Security Groups, DBSubnetGroup, RDS `rds-mysql-password-rotation`, Secret `rds-db-credentials-app-0JC7oj`, Lambda `lambda-rotation-mysql`, VPC Endpoint `vpce-0e31c4783abeb96f5`): mang thẻ `Project=PasswordRotation` và giá trị mặc định `Owner=TranDangThang-24110333` của bộ template IaC dùng chung của nhóm (TV2 giữ nguyên tham số mặc định theo đúng quy ước không tự ý sửa template Tuần 1–2 của TV1).
* **Minh chứng:** [evidence/w4/tv2_cost_tag.png](../evidence/w4/tv2_cost_tag.png) · [evidence/w4/tv2_tag_audit.png](../evidence/w4/tv2_tag_audit.png)

---

## 3. Phân tích ngắn & Kế hoạch Dừng tài nguyên (Cleanup)

1. **Dịch vụ chi phối chi phí:** RDS MySQL (`$10.60`, 64.4%) và VPC Interface Endpoint (`$5.37`, 32.6%) chiếm tới **97% tổng chi phí**. Việc dừng tạm thời RDS/EC2 sau mỗi phiên kiểm thử giúp tài khoản TV2 giữ mức tiêu thụ chỉ `$16.46` (thấp hơn đáng kể so với tài khoản TV1 do thời gian bật RDS ngắn hơn), tuy nhiên phí lưu trữ RDS và phí theo giờ của VPC Interface Endpoint vẫn tiếp tục phát sinh cho tới khi xóa stack cuối đồ án.
2. **Trạng thái Dừng tài nguyên & Cleanup cuối kỳ (01/01/2027):**
   * **Dừng chốt cuối kỳ ngay sau quay Video Demo (`13:32 – 13:38` ngày `01/01/2027`):** Đã dừng EC2 `i-09f2fd4c0db03e43e` (`Stopped`) và `Stop temporarily` RDS `rds-mysql-password-rotation` (`Stopped temporarily`): [evidence/w4/tv2_ec2_stopped.png](../evidence/w4/tv2_ec2_stopped.png) · [evidence/w4/tv2_rds_stopped.png](../evidence/w4/tv2_rds_stopped.png).
   * **Hoàn tất xóa toàn bộ tài nguyên (Cleanup) lúc `14:15 – 14:20` ngày `01/01/2027`:**
     * Xóa sạch **4/4 CloudFormation stacks** theo đúng thứ tự (`pwrot-app-monitoring` → `pwrot-rotation-lambda` → `pwrot-rotation-network` → `stack-password-rotation`), tất cả đạt trạng thái **`DELETE_COMPLETE`** (đồng thời terminate thủ công EC2 `i-09f2fd4c0db03e43e` và xóa Security Group `launch-wizard-1` tạo từ Tuần 2): [evidence/w4/tv2_cleanup_cfn_deleted.png](../evidence/w4/tv2_cleanup_cfn_deleted.png).
     * Xác minh danh sách tài nguyên trên tài khoản `2249-8152-2404` (`us-east-1`) đã sạch hoàn toàn: EC2 `i-09f2fd4c0db03e43e` ở trạng thái **`Terminated`** ([evidence/w4/tv2_cleanup_ec2.png](../evidence/w4/tv2_cleanup_ec2.png)), RDS **`Databases (0)`** ([evidence/w4/tv2_cleanup_rds.png](../evidence/w4/tv2_cleanup_rds.png)), Secrets Manager **`No secrets`** ([evidence/w4/tv2_cleanup_secrets.png](../evidence/w4/tv2_cleanup_secrets.png)), CloudWatch Alarms **`Alarms (0)`** ([evidence/w4/tv2_cleanup_alarms.png](../evidence/w4/tv2_cleanup_alarms.png)), và Lambda `lambda-rotation-mysql` cùng Log Group `/aws/ec2/password-rotation-app` đã bị xóa kèm stack tương ứng (không còn phát sinh chi phí định kỳ sau thời điểm cleanup).
