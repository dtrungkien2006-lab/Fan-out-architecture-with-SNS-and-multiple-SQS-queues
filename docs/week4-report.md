# BÁO CÁO TUẦN 4 (TỔNG KẾT & KIỂM THỬ END-TO-END)

- **Họ và tên:** Đoàn Trung Kiên
- **MSSV:** 24110262
- **Đề tài:** Fan-out architecture with SNS and multiple SQS queues (AWS Learner Lab - `us-east-1`)
- **Link repo GitHub:** https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues
- **Link Video Demo (≤ 10 phút):** https://drive.google.com/file/d/1WpFejef5gaxjJC5aG2ep13RmkY6vLXLT/view?usp=drive_link
- **Tổng số giờ tuần 4:** 9.0 giờ (29/12: 2.0 giờ; 30/12: 3.5 giờ; 31/12: 1.5 giờ; 01/01: 2.0 giờ)

---

## A. Khai báo sử dụng công cụ AI

| Công cụ AI | Phần được hỗ trợ | Mức độ hỗ trợ & phần sinh viên tự làm |
| :--- | :--- | :--- |
| Gemini | Hỗ trợ cập nhật `infra/fanout-stack.yaml` (thêm 3 `AWS::Logs::LogGroup`), viết `scripts/run_e2e_verify.sh`, cập nhật mục "Hướng dẫn kiểm chứng độc lập" trong `README.md`, soạn bản nháp báo cáo tuần 4 / báo cáo tổng kết. | Sinh viên tự chỉnh sửa và xuất sơ đồ `docs/architecture-v2.png` trên draw.io, tự chạy toàn bộ kịch bản End-to-End tuần 4 trên AWS Learner Lab (`us-east-1`), tự chụp 24+ ảnh bằng chứng, tự kiểm tra Cost Explorer và dọn sạch 100% tài nguyên, quay video demo và hoàn thiện báo cáo. |

---

## B. Nhận diện tài khoản AWS & Môi trường thực hành

- **AWS Account ID:** `059978810139` (`voclabs/user5715102=24110262@student.hcmute.edu.vn`)
- **Region:** `us-east-1` (US East — N. Virginia)
- **IAM Role sử dụng:** `arn:aws:iam::059978810139:role/LabRole` (không tạo IAM User/Role mới)
- **Minh chứng tài khoản & LabRole:** [`01_sts_identity.png`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/01_sts_identity.png), [`05a_lambda_permissions.png`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/05a_lambda_permissions.png), và hiển thị đồng bộ trên thanh tiêu đề của toàn bộ ảnh Console tuần 4.

---

## 1. Tóm tắt công việc đã thực hiện trong tuần 4

Hoàn thành các yêu cầu GVHD giao ở cuối tuần 3 và tiêu chí của Student Guide & Evaluation Rubric:

1. **Cập nhật Sơ đồ kiến trúc v2 (`docs/architecture-v2.png`):** Khớp với hệ thống đã triển khai (CloudFormation 25 tài nguyên, SNS bật KMS `alias/aws/sns`, 3 SQS bật SSE-SQS + Queue Policy `aws:SourceArn`, 3 Lambda dùng `LabRole` + Reserved Concurrency 3 + `No VPC`, DynamoDB KMS, CloudWatch Dashboard 5 biểu đồ + 3 Log Groups, DLQ + Alarm + `dlq-alert`, ghi chú Multi-AZ).
2. **Nâng cấp CloudFormation quản lý luôn CloudWatch Log Groups (`infra/fanout-stack.yaml`):** Bổ sung 3 tài nguyên `AWS::Logs::LogGroup` (`/aws/lambda/consumer-inventory`, `/aws/lambda/consumer-payment`, `/aws/lambda/consumer-email`, `RetentionInDays: 7`) nâng tổng stack lên **25 tài nguyên** (0 `AWS::IAM::*`), giúp `delete-stack` xóa luôn cả 3 Log Groups.
3. **Chuẩn hóa khả năng tái lập & kiểm chứng độc lập:** Viết script [`scripts/run_e2e_verify.sh`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/scripts/run_e2e_verify.sh) và bổ sung mục **"Hướng dẫn tái lập & kiểm chứng độc lập"** trong [`README.md`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/README.md) để GVHD/GVPB có thể tự dựng lại stack và đối chiếu lại số liệu trong ~15 phút.
4. **Kiểm thử End-to-End toàn quy trình & Bổ sung bằng chứng tab VPC:** Chạy lại trên stack 25 tài nguyên mới dựng ngày 30/12/2026 (chụp tab VPC của Lambda hiện *No VPC configuration*, test lọc 5 event, burst 1.000 events 0% loss, DLQ 5×60s + Alarm + Email, Dashboard).
5. **Báo cáo chi phí (Cost Explorer + tối ưu chi phí) & Dọn dẹp tài nguyên:** Kiểm tra Cost Explorer (`$0.00`), ghi nhận ngân sách Learner Lab **`$0 / $50`**, chạy `delete-stack` (`DELETE_COMPLETE`) và xác minh bằng CLI các dịch vụ SQS, DynamoDB, SNS, Alarm và **3 CloudWatch Log Groups** đều trống.
6. **Quay Video Demo (≤ 10 phút) & Hoàn thiện Báo cáo tổng kết 4 tuần:** Đã quay và xuất video demo End-to-End (< 10 phút) tại https://drive.google.com/file/d/1WpFejef5gaxjJC5aG2ep13RmkY6vLXLT/view?usp=drive_link và tổng hợp đầy đủ 9 mục + 2 Phụ lục theo Student Guide tại [`docs/final-report.md`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/docs/final-report.md).

---

## 2. Kết quả kiểm thử End-to-End trên Stack v2 (25 tài nguyên — 30/12/2026)

### 2.1. Dựng Stack & Xác minh Multi-AZ / Bảo mật
- Stack `order-fanout-stack` dựng từ `infra/fanout-stack.yaml` đạt **`CREATE_COMPLETE`** với **7 tham số** và **25 tài nguyên** (bao gồm 3 `AWS::Logs::LogGroup`, 0 `AWS::IAM::Role`), gắn đủ tag `Project = FanOut-SNS-SQS` và `Owner = 24110262` ([`02a`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/02a_cfn_create_complete.png), [`02b`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/02b_cfn_stack_tags.png), [`03a`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/03a_cfn_parameters.png), [`03b`–`03d`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/03b_cfn_resources_1.png)).
- **Bằng chứng cấu hình VPC / Multi-AZ (bổ sung theo cam kết tuần 3):** Tab **Configuration → VPC** của Lambda hiển thị **`No VPC configuration — This function isn't connected to a VPC`** ([`04_lambda_vpc_multiaz.png`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/04_lambda_vpc_multiaz.png)). Theo tài liệu AWS, SNS, SQS, Lambda và DynamoDB là các dịch vụ cấp Region, mặc định vận hành trên nhiều AZ. Em chưa thử nghiệm mô phỏng sự cố AZ.
- **Quyền & Concurrency:** `LabRole` và `Reserved concurrency = 3` ([`05a`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/05a_lambda_permissions.png), [`05b`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/05b_lambda_concurrency.png)).

### 2.2. Test lọc 5 loại event & Burst Test 1.000 events
- **Test lọc 5 loại event ([`06_e2e_filter_test.png`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/06_e2e_filter_test.png)):** Gửi đủ 5 loại (`order_created`, `order_paid`, `order_cancelled`, `order_shipped`, `order_viewed`) sau khi đã gửi trước 1 event `order_paid --simulate-failure` (nhánh `email` thành công +1 bản ghi). Bảng DynamoDB ghi nhận đúng **9 bản ghi** (8 bản ghi khớp ma trận lọc, `order_viewed` = 0, cộng 1 bản ghi `email` từ event lỗi).
- **Burst Test 1.000 events ([`07`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/07_e2e_burst_before_publish.png), [`08`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/08_e2e_burst_after_verify.png)):**
  - Trước burst: **9 bản ghi nền** (`inventory: 2`, `payment: 2`, `email: 5`).
  - Publish: **1.000 / 1.000 events** (0 lỗi, `--workers 5`) trong **8,69 giây** → **Publish throughput = 115,1 event/giây**.
  - Đối chiếu theo từng `eventId` trong `e2e-burst-1000.csv`:

| Consumer | Bản ghi nền | Kỳ vọng burst | Tổng trong bảng sau burst | Mất message | Lag min (ms) | Lag avg (ms) | Lag p95 (ms) | Lag max (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `inventory` | 2 | 574 | 576 | 0 (0,00%) | 59 | 2.971,7 | 7.493 | 13.261 |
| `payment` | 2 | 702 | 704 | 0 (0,00%) | 52 | 3.182,9 | 7.039 | 11.075 |
| `email` | 5 | 1.000 | 1.005 | 0 (0,00%) | 54 | 6.743,6 | 13.015 | 21.351 |
| **Tổng** | **9** | **2.276** | **2.285** | **0 (0,00%)** | **52** | **4.695,8** | **12.320** | **21.351** |

*(Đối chiếu theo `eventId`: 2.276/2.276 bản ghi của burst. Thống kê lag gồm cả 9 bản ghi nền. Cột thời gian xử lý của `verify_burst.py` tính từ `min(sentTimestamp)` toàn bảng nên bao gồm cả 9 bản ghi nền từ bước trước; kết quả throughput xử lý sạch trên bảng 0 bản ghi đã đo ở Burst 2.000 events tuần 3 là 111,7 bản ghi/giây.)*

- **CloudWatch Dashboard ([`09a`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/09a_e2e_dashboard_top.png), [`09b`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/09b_e2e_dashboard_bottom.png)):** `ConcurrentExecutions` giữ đúng trần 3/hàm, `Errors = 0`. Không có message nào của đợt burst (lúc `15:33 UTC`) bị lỗi hay chuyển vào `order-dlq`; 1 message xuất hiện trong `order-dlq` từ mốc `~15:32:25 UTC` là của sự kiện `--simulate-failure` đã gửi trước đó lúc `15:27:25 UTC`.

### 2.3. Lỗi giả lập, Retry 5×60s, DLQ, Alarm & Email
- Event `order_paid --simulate-failure` (`eventId = 957509ac-e65e-4327-9a6d-3d191713344c`) thất bại đúng **5 lần nhận cách nhau 60 giây** trên CloudWatch Logs: `15:27:25` → `15:28:25` → `15:29:25` → `15:30:25` → `15:31:25Z` ([`10_e2e_retry_logs.png`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/10_e2e_retry_logs.png)).
- Sau lần 5 + 60 giây, message chuyển vào `order-dlq` ([`11_e2e_dlq_message.png`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/11_e2e_dlq_message.png)), alarm `order-dlq-alarm` bật đỏ **`In alarm`** ([`12_e2e_dlq_alarm.png`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/12_e2e_dlq_alarm.png)) và email cảnh báo gửi về hộp thư lúc **22:35** (`15:35:17 UTC`, [`13_e2e_dlq_email.png`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/13_e2e_dlq_email.png)).

---

## 3. Báo cáo chi phí & Kiểm chứng dọn dẹp 100%

### 3.1. Chi phí thực tế & Cost Explorer
- **Cost Explorer ([`18_cost_explorer.png`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/18_cost_explorer.png)):** Truy cập *Billing and Cost Management → Cost Explorer* ngày 31/12/2026 ghi nhận **`Total cost: $0.00`** và **`Average monthly cost: $0.00`**. Khi lọc theo Tag (`Choose tags`) hệ thống trả về `0 results` do trên AWS Academy Learner Lab, *User-defined Cost Allocation Tags* phải do tài khoản quản trị (Management Account) kích hoạt, tài khoản sinh viên không có quyền bật tính năng này.
- **Ngân sách AWS Academy Learner Lab:** Trước phiên chạy 30/12 là **`Used $0 of $50`** ([`00_budget_before.png`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/00_budget_before.png)); sau khi hoàn tất E2E, xóa stack và End Lab vẫn là **`Used $0 of $50`** ([`17_budget_after.png`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/17_budget_after.png)).
- **Ước tính chi phí lý thuyết cho toàn bộ 4 tuần (bảng giá AWS `us-east-1`, tổng ~3.500 events / ~8.000 bản ghi):**

| Dịch vụ AWS | Mức sử dụng ước tính (4 tuần) | Đơn giá tham khảo (`us-east-1`) | Chi phí ước tính |
| :--- | :--- | :--- | :---: |
| Amazon SNS | ~3.500 publishes + ~8.000 SQS deliveries | $0,50 / 1 triệu requests (SQS delivery miễn phí) | < $0,002 |
| Amazon SQS | ~25.000 requests (Send/Receive/Delete) | $0,40 / 1 triệu requests | < $0,010 |
| AWS Lambda | ~900 invocations × 360 ms × 128 MB | $0,20 / 1 triệu req + $0,00001667 / GB-s | < $0,001 |
| Amazon DynamoDB (On-Demand) | ~8.000 WCU + ~15.000 RCU, < 5 MB | $0,625 / 1 triệu WCU, $0,125 / 1 triệu RCU | < $0,007 |
| CloudWatch (Dashboard, Alarm, Logs) | 1 Dashboard + 1 Alarm (dựng ~4 giờ) + < 5 MB logs | Alarm $0,10/tháng, Dashboard $3/tháng (tính theo giờ) | < $0,020 |
| AWS KMS (SNS `alias/aws/sns` & DynamoDB) | ~3.500–8.000 KMS API requests (khóa AWS quản lý sẵn, không mất phí khóa hàng tháng) | $0,03 / 10.000 requests (Free Tier 20.000 req/tháng) | < $0,030 |
| **Tổng chi phí ước tính 4 tuần** | | | **< $0,08** *(hiển thị `$0 / $50`)* |

### 3.2. Các biện pháp tối ưu chi phí đã áp dụng
1. Chọn **100% dịch vụ Serverless pay-per-use** (không dùng EC2/NAT Gateway/RDS chạy nền).
2. Dùng **DynamoDB On-Demand** thay vì Provisioned capacity để không tốn phí khi nhàn rỗi.
3. Đặt **`ReservedConcurrentExecutions = 3`** cho mỗi Lambda để vừa tuân thủ giới hạn Lab (≤ 10), vừa tránh tăng đột biến chi phí nếu có lỗi vòng lặp.
4. Đặt **`RetentionInDays = 7`** cho cả 3 CloudWatch Log Groups và đưa trực tiếp vào `infra/fanout-stack.yaml`.
5. Luôn **xóa Stack ngay cuối mỗi phiên làm việc** bằng `aws cloudformation delete-stack` và bấm **End Lab**.

### 3.3. Bằng chứng dọn dẹp sạch 100% (kể cả Log Groups)
- CloudFormation `order-fanout-stack`: **`DELETE_COMPLETE`** ([`14_e2e_delete_complete.png`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/14_e2e_delete_complete.png)).
- Kiểm chứng CLI ([`15_cleanup_empty_services.png`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/15_cleanup_empty_services.png)): SQS queues trống, DynamoDB `TableNames: []`, SNS chỉ còn `RedshiftSNS` mặc định của Lab (không còn `order-events`, `dlq-alert`), **Log Groups `/aws/lambda/consumer-*`: `[]`**, Alarm `order-dlq-alarm`: `[]`.
- Tag Editor: Đã thử tìm theo tag `Project = FanOut-SNS-SQS`, bị SCP của Learner Lab chặn quyền `resource-explorer:ListResourceTypes` ([`16_tag_editor_scp_denied.png`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/16_tag_editor_scp_denied.png)), nên đã thay bằng kiểm chứng CLI trực tiếp cho từng dịch vụ ở ảnh 15.

---

## 4. Hướng dẫn kiểm chứng độc lập (tóm tắt)

GVHD/GVPB có thể tự kiểm chứng độc lập toàn bộ số liệu trong ~15 phút trên AWS CloudShell (`us-east-1`) theo hướng dẫn chi tiết tại [`README.md` (Mục 3)](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/README.md#3-hướng-dẫn-tái-lập--kiểm-chứng-độc-lập-independent-verification-guide):
1. `git clone` repo và `aws cloudformation deploy --template-file infra/fanout-stack.yaml ...` (truyền `AlertEmail`, bấm Confirm subscription).
2. Chạy `bash scripts/run_e2e_verify.sh --mode burst --count 2000 --workers 5`, `--mode filter`, `--mode dlq`, `--mode metrics`.
3. Đối chiếu 0% loss (`verify_burst.py --expected-csv`), 5 lần retry 60s, DLQ Alarm & Email, Dashboard.
4. Dọn sạch toàn bộ 25 tài nguyên (gồm 3 Log Groups) bằng `aws cloudformation delete-stack --stack-name order-fanout-stack --region us-east-1`.

Kết quả cần khớp: 0% mất message so với CSV của chính lần chạy, 5 lần retry cách nhau 60 giây, message vào DLQ và có cảnh báo. Số bản ghi, lag và throughput có thể khác giữa các lần chạy.

---

## 5. Danh sách bằng chứng tuần 4 (`evidence/week-4/`)

| Nhóm bằng chứng | File trong `evidence/week-4/` |
| :--- | :--- |
| Ngân sách trước & danh tính tài khoản | [`00_budget_before.png`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/00_budget_before.png), [`01_sts_identity.png`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/01_sts_identity.png) |
| CloudFormation v2 (25 tài nguyên, 7 tham số, Tags) | [`02a`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/02a_cfn_create_complete.png), [`02b`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/02b_cfn_stack_tags.png), [`03a`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/03a_cfn_parameters.png), [`03b`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/03b_cfn_resources_1.png), [`03c`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/03c_cfn_resources_2.png), [`03d`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/03d_cfn_resources_3.png) |
| Lambda Multi-AZ (`No VPC`), `LabRole` & Concurrency = 3 | [`04_lambda_vpc_multiaz.png`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/04_lambda_vpc_multiaz.png), [`05a`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/05a_lambda_permissions.png), [`05b`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/05b_lambda_concurrency.png) |
| E2E Test lọc 5 event, Burst 1.000 events & Dashboard | [`06`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/06_e2e_filter_test.png), [`07`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/07_e2e_burst_before_publish.png), [`08`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/08_e2e_burst_after_verify.png), [`09a`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/09a_e2e_dashboard_top.png), [`09b`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/09b_e2e_dashboard_bottom.png) |
| E2E Lỗi giả lập, Log Retry 5×60s, DLQ, Alarm & Email | [`10`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/10_e2e_retry_logs.png), [`11`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/11_e2e_dlq_message.png), [`12`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/12_e2e_dlq_alarm.png), [`13`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/13_e2e_dlq_email.png) |
| Dọn dẹp (`DELETE_COMPLETE`, CLI trống, Tag Editor SCP), Cost & Budget | [`14`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/14_e2e_delete_complete.png), [`15`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/15_cleanup_empty_services.png), [`16`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/16_tag_editor_scp_denied.png), [`17`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/17_budget_after.png), [`18_cost_explorer.png`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-4/18_cost_explorer.png) |

---


## 6. Worklog Tuần 4

| Ngày | Đầu việc đã thực hiện | Số giờ | Dịch vụ / Tài nguyên AWS | Minh chứng | Vấn đề & Khắc phục |
| :--- | :--- | :---: | :--- | :--- | :--- |
| 29/12/2026 | Vẽ sơ đồ kiến trúc v2 (`docs/architecture-v2.png`) trên draw.io; nâng cấp `infra/fanout-stack.yaml` lên 25 tài nguyên (thêm 3 `AWS::Logs::LogGroup` retention 7 ngày); viết `scripts/run_e2e_verify.sh`; cập nhật `README.md` bổ sung mục Hướng dẫn kiểm chứng độc lập | 2.0 | GitHub, CloudFormation | 5 commit (`fe61c4a` → `718d34d`) | — |
| 30/12/2026 | Chạy kiểm thử End-to-End hoàn chỉnh trên Stack v2 (25 tài nguyên): chụp tab VPC (`No VPC`), test lọc 5 event, burst 1.000 events (2.276/2.276, 0% loss), DLQ 5×60s + Alarm + Email, Dashboard; xóa stack (`DELETE_COMPLETE`), xác minh 3 Log Groups tự xóa sạch; đẩy 24 ảnh vào `evidence/week-4/` | 3.5 | CloudFormation, SNS, SQS, Lambda, DynamoDB, CloudWatch, Learner Lab | Commit `ae7013e`, `0017334`, `evidence/week-4/` ảnh `00`–`17` | Tag Editor bị SCP Learner Lab chặn quyền `resource-explorer:ListResourceTypes` → kiểm chứng dọn sạch từng dịch vụ bằng CLI (`15_cleanup_empty_services.png`) |
| 31/12/2026 | Kiểm tra Cost Explorer trên Learner Lab (`Total cost: $0.00`, chụp `18_cost_explorer.png` lúc 22:37 ngày 31/12), phân tích ước tính chi phí 4 tuần (gồm SNS, SQS, Lambda, DynamoDB, CloudWatch, KMS) và soạn khung báo cáo tuần 4 | 1.0 | Billing / Cost Explorer | Ảnh `18_cost_explorer.png` (dấu giờ 22:37 ngày 31/12, đẩy lên Git sáng 01/01) | Lọc theo Tag trả về `0 results` do Learner Lab không có quyền bật *Cost Allocation Tags* → ghi rõ lý do và bổ sung bảng ước tính đơn giá AWS |
| 01/01/2027 | Quay và biên tập Video Demo End-to-End (≤ 10 phút, upload Google Drive); đẩy `18_cost_explorer.png` lên GitHub; hoàn thiện và đẩy `docs/final-report.md`, `docs/week4-report.md`; rà soát và nộp báo cáo tuần 4 | 2.5 | AWS Learner Lab, OBS, CapCut, GitHub | Commit `08ca5c8`, link Video Demo, `docs/final-report.md`, `docs/week4-report.md` | |
| **Tổng** | | **9.0** | | | **Đạt tối thiểu 8.0 giờ/tuần** |

