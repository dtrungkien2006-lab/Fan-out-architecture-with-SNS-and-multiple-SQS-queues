# BÁO CÁO TUẦN 3

- **Họ và tên:** Đoàn Trung Kiên
- **MSSV:** 24110262
- **Đề tài:** Fan-out architecture with SNS and multiple SQS queues (AWS Learner Lab - `us-east-1`)
- **Link repo GitHub:** https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues
- **Commit mới nhất tuần 3:** `<ĐIỀN_HASH_COMMIT_SAU_KHI_PUSH>`
- **Tổng số giờ tuần 3:** 9.5 giờ *(bạn điều chỉnh lại giờ thực tế theo từng ngày nếu cần)*

---

## A. Khai báo sử dụng công cụ AI

| Công cụ AI | Phần được hỗ trợ | Mức độ hỗ trợ & phần sinh viên tự làm |
| :--- | :--- | :--- |
| Gemini | Soạn khung template CloudFormation (`infra/fanout-stack.yaml`), nâng cấp `scripts/publisher.py` (`--workers`), viết `scripts/verify_burst.py`, rà soát cú pháp YAML/Python và hỗ trợ biên tập tài liệu (`docs/retry-dlq-analysis.md`, `README.md`, bản nháp báo cáo). | Sinh viên tự chốt các lựa chọn kiến trúc (KMS SNS, `CommaDelimitedList` cho Filter Policy, tính `lagMs` từ `SentTimestamp`), tự thao tác deploy/debug trên AWS Learner Lab (`us-east-1`), tự xác nhận email, chạy toàn bộ kịch bản kiểm thử (lọc 5 event, lỗi giả lập DLQ, burst 2.000 event), chụp và kiểm tra 31 ảnh minh chứng, dọn dẹp tài nguyên và hiểu rõ toàn bộ cấu hình để giải trình vấn đáp. |

---

## B. Nhận diện tài khoản AWS & Môi trường thực hành

- **AWS Account ID:** `059978810139` (`voclabs/user5715102=24110262@student.hcmute.edu.vn`)
- **Region:** `us-east-1` (US East — N. Virginia)
- **IAM Role sử dụng:** `arn:aws:iam::059978810139:role/LabRole` (không tạo IAM User/Role mới)
- **Minh chứng tài khoản & LabRole:** Hiển thị đồng bộ trên thanh tiêu đề của toàn bộ ảnh Console tuần 3, tab Outputs ([`04_cfn_stack_outputs.png`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/04_cfn_stack_outputs.png)), và tab Permissions của cả 3 Lambda ([`05a`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/05a_lambda_inventory_permissions.png), [`06a`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/06a_lambda_payment_permissions.png), [`07a`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/07a_lambda_email_permissions.png)).

---

## 1. Tóm tắt công việc đã thực hiện trong tuần 3

Hoàn thành đầy đủ **6 mục đã cam kết** với GVHD và **4 yêu cầu nâng cao** của đề bài:

1. **Đóng gói hạ tầng bằng 1 template CloudFormation duy nhất (`infra/fanout-stack.yaml`):** Gồm 20 tài nguyên (SNS `order-events`, SNS `dlq-alert` + email subscription, 3 SQS queues + `order-dlq`, 3 Queue Policies theo `aws:SourceArn`, 3 Subscriptions bật `RawMessageDelivery` với tham số Filter Policy kiểu `CommaDelimitedList`, DynamoDB `order-processing-logs`, 3 Lambda tham chiếu `LabRole` có `ReservedConcurrentExecutions = 3`, 3 Event Source Mappings bật `ReportBatchItemFailures`, CloudWatch Alarm `order-dlq-alarm`, CloudWatch Dashboard `order-fanout-dashboard`), không tạo bất kỳ `AWS::IAM::Role` nào.
2. **Bổ sung đầy đủ bằng chứng còn thiếu từ tuần 2:** Đã chụp tab **Permissions** (hiển thị `LabRole`) và **Reserved concurrency = 3** của **cả 3 Lambda** (`consumer-inventory`, `consumer-payment`, `consumer-email`), đồng thời đổi tên 2 file ảnh bị lỗi chính tả của tuần 2 (`02_sns_filter_policy_inventory.png` và `10_cloudwatch_lambda_inventory_logs.png`).
3. **Cảnh báo DLQ qua CloudWatch Alarm & SNS Email:** Kiểm thử lỗi giả lập (`--simulate-failure`), xác nhận message vào `order-dlq`, alarm `order-dlq-alarm` chuyển `OK -> ALARM` và nhận được email cảnh báo từ `dlq-alert`.
4. **Burst Test 2.000 events (4.569 bản ghi fan-out):** Nâng cấp `consumer.py` (lưu `sentTimestamp`, `lagMs`, log `ApproximateReceiveCount`), `publisher.py` (`--workers 5`), viết `scripts/verify_burst.py` đo trước/sau; đạt **0% message loss**, thu thập đầy đủ throughput, per-consumer lag và metrics CloudWatch (`ConcurrentExecutions`, `Throttles`, `Invocations`, `Duration`, `ApproximateAgeOfOldestMessage`).
5. **Tài liệu hóa Retry/DLQ, Multi-AZ & Bảo mật:** Viết [`docs/retry-dlq-analysis.md`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/docs/retry-dlq-analysis.md) và [`README.md`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/README.md); xác minh mã hóa bật thành công trên cả SNS (`alias/aws/sns`), SQS (`SSE-SQS`), DynamoDB (`AWS managed key`) và Queue Policy giới hạn theo `aws:SourceArn`.
6. **Dọn dẹp tài nguyên & Theo dõi ngân sách:** Xóa stack bằng 1 lệnh (`DELETE_COMPLETE`) sau mỗi buổi thực hành; tổng ngân sách Learner Lab sử dụng đến hết tuần 3 là **`$0 / $50`**.

---

## 2. Kết quả triển khai CloudFormation & Kiểm thử chức năng

### 2.1. Triển khai Stack `order-fanout-stack`
- Validate cú pháp thành công (`aws cloudformation validate-template`) và deploy lên `CREATE_COMPLETE` với 7 tham số (`ProjectTag`, `OwnerTag`, `AlertEmail`, `EnableSnsEncryption`, `InventoryFilterEvents`, `PaymentFilterEvents`, `EmailFilterEvents`).
- Mã nguồn nhúng `ZipFile` trong template dài 2.490 ký tự (dưới giới hạn 4.096 ký tự của CloudFormation), đồng bộ logic với [`lambda/consumer.py`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/lambda/consumer.py).

### 2.2. Kiểm thử lọc 5 loại event (có `order_viewed`)
- Gửi lần lượt 1 event cho mỗi loại (`order_created`, `order_paid`, `order_cancelled`, `order_shipped`, `order_viewed`).
- Kết quả quét DynamoDB ([`10_filter_test_5_events_dynamodb.png`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/10_filter_test_5_events_dynamodb.png)): ghi nhận **đúng 8/8 bản ghi** (`order_created`: 3, `order_paid`: 2, `order_cancelled`: 2, `order_shipped`: 1, `order_viewed`: 0), kèm đầy đủ `lagMs` (45–754 ms) và `status = PROCESSED`. Đồng thời xác nhận mã hóa SNS `alias/aws/sns` hoạt động bình thường trên Learner Lab.

### 2.3. Kiểm thử lỗi giả lập, Retry/DLQ và CloudWatch Alarm
- Gửi 1 event `order_paid` có `simulateFailure = true` lúc `14:22:42Z` (21:22:42 giờ VN, `eventId = aad20b7e-9430-4e76-b462-48f79f80a0cc`).
- Log của `consumer-payment` ([`14_retry_logs_receive_count.png`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/14_retry_logs_receive_count.png)) ghi nhận đúng 5 lần nhận cách đều nhau **60 giây**: `14:22:42` $\rightarrow$ `14:23:42` $\rightarrow$ `14:24:42` $\rightarrow$ `14:25:42` $\rightarrow$ `14:26:42Z`.
- Sau lần 5 + 60s (`~14:27:42Z`), message chuyển sang `order-dlq` ([`11_dlq_message_received.png`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/11_dlq_message_received.png)).
- CloudWatch bắt datapoint `1.0` lúc `14:28:00Z`, alarm `order-dlq-alarm` chuyển `OK -> ALARM` ([`12_cloudwatch_dlq_alarm.png`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/12_cloudwatch_dlq_alarm.png)) và gửi email cảnh báo lúc `14:30:01Z` / 21:30 VN ([`13_dlq_alert_email.png`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/13_dlq_alert_email.png)).
- Chi tiết phân tích Retry/DLQ và tính khả dụng Multi-AZ được trình bày đầy đủ tại [`docs/retry-dlq-analysis.md`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/docs/retry-dlq-analysis.md).

---

## 3. Kết quả Burst Test 2.000 events (Đo Trước/Sau, Throughput & Lag)

Thực hiện trên stack mới dựng sạch ngày 23/12/2026:
- **Trước burst ([`15_burst_before_and_publish.png`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/15_burst_before_and_publish.png)):** `python3 scripts/verify_burst.py` xác nhận DynamoDB có **0 bản ghi** (`inventory: 0`, `payment: 0`, `email: 0`).
- **Lệnh bắn tải:** `python3 scripts/publisher.py --count 2000 --type mix --workers 5 --log burst-2000.csv`
  - Gửi thành công: **2.000 / 2.000 events** (0 lỗi) trong **18,35 giây** $\rightarrow$ **Publish throughput = 109,0 message/giây**.
- **Sau burst ([`16_burst_after_verify.png`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/16_burst_after_verify.png)):** Sau khi cả 3 SQS queue và `order-dlq` rút về `0`, chạy `python3 scripts/verify_burst.py --expected-csv burst-2000.csv`:

### 3.1. Bảng đối chiếu Message Loss, Per-Consumer Lag & Throughput (DynamoDB)

| Consumer | Trước burst | Kỳ vọng | Thực tế sau burst | Mất message | Lag min (ms) | Lag avg (ms) | Lag p95 (ms) | Lag max (ms) | Thời gian xử lý (s) | Throughput (msg/s) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `inventory` | 0 | 1.185 | 1.185 | 0 (0,00%) | 68 | 3.719,3 | 7.476 | 10.180 | 28,35 | 41,8 |
| `payment` | 0 | 1.384 | 1.384 | 0 (0,00%) | 299 | 5.339,7 | 10.097 | 17.289 | 30,66 | 45,1 |
| `email` | 0 | 2.000 | 2.000 | 0 (0,00%) | 701 | 10.392,4 | 18.444 | 25.983 | 40,89 | 48,9 |
| **Tổng** | **0** | **4.569** | **4.569** | **0 (0,00%)** | **68** | **7.131,2** | **17.529** | **25.983** | **40,89** | **111,7** |

*(Ghi chú: `lagMs` được tính từ `processedAt - SentTimestamp` do server SQS gắn nên không bị sai lệch đồng hồ với CloudShell.)*

### 3.2. Bảng số liệu CloudWatch Metrics sau Burst ([`17a`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/17a_cloudwatch_dashboard_top.png), [`17b`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/17b_cloudwatch_dashboard_bottom.png), [`17c`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/17c_cloudwatch_metrics_cli.png))

| Consumer | Max `ConcurrentExecutions` | Sum `Throttles` | Sum `Invocations` | Sum `Errors` | Avg `Duration` (ms) | Max SQS Age (s) | Sum SQS Sent |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `inventory` | 3 | 71 | 127 | 0 | 354,9 | 0 | 1.185 |
| `payment` | 3 | 72 | 141 | 0 | 384,4 | 6 | 1.384 |
| `email` | 3 | 116 | 203 | 0 | 355,9 | 0 | 2.000 |

### 3.3. Phân tích hiệu năng
- **Khớp tuyệt đối 100%:** `Sum SQS Sent` (`1.185 + 1.384 + 2.000 = 4.569`) khớp hoàn toàn với số bản ghi thực tế trong DynamoDB (`4.569`) và số kỳ vọng từ `burst-2000.csv` (`4.569`) $\rightarrow$ **0% message loss**.
- **Tác động của giới hạn Concurrency $\le 10$:** Cả 3 Lambda đều chạm đúng trần `ConcurrentExecutions = 3` (tổng 9). Do `email` nhận 100% số event (2.000 message), hàng đợi này tích lũy sâu nhất nên có `Throttles = 116` và lag trung bình lớn nhất (~10,4 giây), cao hơn `payment` (~5,3 giây) và `inventory` (~3,7 giây). Tuy nhiên nhờ SQS làm bộ đệm, toàn bộ lượt gọi bị throttle đều được Event Source Mapping tự thử lại an toàn với `Errors = 0` và `order-dlq = 0`.

---

## 4. Rà soát bảo mật & Bảng bằng chứng tuần 3

### 4.1. Rà soát bảo mật
- **SQS Queue Policy:** Chỉ cho phép `sns.amazonaws.com` thực hiện `sqs:SendMessage` với điều kiện `ArnEquals` trên `aws:SourceArn` trỏ đúng `order-events` ([`08a`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/08a_sqs_policy.png), [`08b`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/08b_sqs_policy.png)).
- **Mã hóa dữ liệu:** Bật `alias/aws/sns` trên SNS `order-events` ([`09a`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/09a_sns_encryption.png)), `SSE-SQS` trên tất cả queue ([`08c`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/08c_sqs_encryption.png)), và `AWS managed key` trên DynamoDB ([`09b`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/09b_dynamodb_encryption.png), [`09c`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/09c_dynamodb_encryption.png)).
- **An toàn mã nguồn:** Không lưu AWS credentials hay hardcode địa chỉ email thật trong `infra/fanout-stack.yaml` và các file code trên GitHub.

### 4.2. Danh sách bằng chứng (`evidence/week-3/` — 31 ảnh)

| Nhóm bằng chứng | File trong `evidence/week-3/` |
| :--- | :--- |
| CloudFormation `CREATE_COMPLETE`, Parameters, Resources, Outputs | [`01a`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/01a_cfn_stack_create_complete.png), [`01b`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/01b_cfn_stack_create_complete.png), [`02`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/02_cfn_stack_parameters.png), [`03a`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/03a_cfn_stack_resources.png), [`03b`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/03b_cfn_stack_resources.png), [`03c`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/03c_cfn_stack_resources.png), [`04`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/04_cfn_stack_outputs.png) |
| Lambda Permissions (`LabRole`) & Reserved Concurrency = 3 (cả 3 hàm) | [`05a`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/05a_lambda_inventory_permissions.png), [`05b`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/05b_lambda_inventory_concurrency.png), [`06a`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/06a_lambda_payment_permissions.png), [`06b`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/06b_lambda_payment_concurrency.png), [`07a`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/07a_lambda_email_permissions.png), [`07b`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/07b_lambda_email_concurrency.png) |
| Bảo mật (SQS Policy `aws:SourceArn`, SSE-SQS, SNS KMS, DynamoDB KMS + Tags) | [`08a`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/08a_sqs_policy.png), [`08b`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/08b_sqs_policy.png), [`08c`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/08c_sqs_encryption.png), [`09a`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/09a_sns_encryption.png), [`09b`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/09b_dynamodb_encryption.png), [`09c`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/09c_dynamodb_encryption.png) |
| Test lọc 5 event, DLQ, CloudWatch Alarm, Email cảnh báo, Log Retry | [`10`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/10_filter_test_5_events_dynamodb.png), [`11`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/11_dlq_message_received.png), [`12`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/12_cloudwatch_dlq_alarm.png), [`13`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/13_dlq_alert_email.png), [`14`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/14_retry_logs_receive_count.png) |
| Burst Test 2.000 events (Trước/Sau) & CloudWatch Dashboard + Metrics CLI | [`15`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/15_burst_before_and_publish.png), [`16`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/16_burst_after_verify.png), [`17a`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/17a_cloudwatch_dashboard_top.png), [`17b`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/17b_cloudwatch_dashboard_bottom.png), [`17c`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/17c_cloudwatch_metrics_cli.png) |
| Xóa Stack `DELETE_COMPLETE` & Ngân sách Learner Lab (`$0 / $50`) | [`18`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/18_cfn_stack_delete_complete.png), [`19`](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-3/19_learner_lab_budget_after.png) |

---

## 5. Vấn đề gặp phải & Bài học kinh nghiệm

1. **Lỗi `AlreadyExists (409)` trên `EmailEventSourceMapping` khi deploy CloudFormation lần đầu:** Do khi dọn tài nguyên thủ công cuối tuần 2 còn sót các Lambda Event Source Mapping cũ. **Khắc phục:** Dùng `aws lambda list-event-source-mappings` và `delete-event-source-mapping` xóa sạch mapping cũ, xóa stack bị rollback và deploy lại thành công 100%. Đây là minh chứng thực tế cho lợi ích dọn dẹp đồng bộ của IaC (CloudFormation).
2. **Xác nhận email `dlq-alert` sau mỗi lần dựng lại Stack:** Do SNS Email Subscription được quản lý trong template, mỗi lần xóa và dựng lại stack cần bấm *Confirm subscription* ở email mới nhất (bỏ qua email cũ của stack đã xóa).
3. **Sửa tên 2 file ảnh tuần 2:** Đã đổi tên `02_sns_filter_policy_inventory.png` (commit `037d0bc`) và `10_cloudwatch_lambda_inventory_logs.png` (commit `cedc043`) cho nhất quán.

---

## 6. Worklog Tuần 3

| Ngày | Đầu việc đã thực hiện | Số giờ | Dịch vụ / Tài nguyên AWS | Minh chứng | Vấn đề & Khắc phục |
| :--- | :--- | :---: | :--- | :--- | :--- |
| 22/12/2026 | Viết `infra/fanout-stack.yaml` (20 tài nguyên, không IAM Role, tham số Filter Policy); deploy CloudFormation, xử lý lỗi Event Source Mapping sót từ tuần 2; chụp bằng chứng Stack, Lambda Permissions/Concurrency (3 hàm), Bảo mật (Queue Policy, KMS, SSE); chạy test lọc 5 event và test `--simulate-failure` kích hoạt DLQ + Alarm + Email; thu log 5 lần retry; xóa stack | 4.5 | CloudFormation, SNS, SQS, Lambda, DynamoDB, CloudWatch, CloudShell | Commit `13ac72e`, `evidence/week-3/` ảnh `01a`–`14` | Sót Event Source Mapping tuần 2 gây lỗi 409 $\rightarrow$ xóa mapping cũ bằng CLI rồi deploy lại thành công |
| 23/12/2026 | Nâng cấp `lambda/consumer.py`, `scripts/publisher.py` (`--workers 5`), tạo `scripts/verify_burst.py`; dựng lại stack bằng 1 lệnh; chạy Burst Test 2.000 events đo trước/sau (4.569/4.569, 0% loss); chụp Dashboard & truy xuất CloudWatch Metrics CLI; xóa stack (`DELETE_COMPLETE`), chụp ngân sách `$0 / $50` và đẩy 31 ảnh bằng chứng lên GitHub | 3.0 | CloudFormation, SNS, SQS, Lambda, DynamoDB, CloudWatch, Learner Lab | Commit `41d55d4`, `57221b7`, `evidence/week-3/` ảnh `15`–`19` | `Throttles` tăng (71–116) khi chạm trần concurrency 3/hàm nhưng SQS đệm tốt, 0 lỗi & 0 mất message |
| 24/12/2026 | Viết tài liệu phân tích `docs/retry-dlq-analysis.md` (bảng retry 60s & Multi-AZ), hoàn thiện `README.md`, rà soát bảo mật repo, tổng hợp báo cáo `docs/week3-report.md` và nộp bài | 2.0 | GitHub | `docs/retry-dlq-analysis.md`, `README.md`, `docs/week3-report.md` | — |
| **Tổng** | | **9.5** | | | **Đạt tối thiểu 8.0 giờ/tuần** |

---

## 7. Kế hoạch tuần 4

Mục tiêu: kiểm thử tổng thể End-to-End, đánh giá chi phí cuối đợt, dọn dẹp hoàn toàn, hoàn thiện báo cáo tổng kết và quay video demo ($\le 10$ phút).

1. Dựng lại hệ thống 1 lần cuối từ `infra/fanout-stack.yaml` để chạy kịch bản **End-to-End** và quay **video demo $\le 10$ phút** (trình bày kiến trúc, deploy CloudFormation với tham số Filter Policy, test lọc, burst test, lỗi giả lập vào DLQ + cảnh báo, Dashboard).
2. Tổng hợp báo cáo chi phí cuối đợt (đối chiếu ngân sách Learner Lab và ước tính chi phí theo bảng giá AWS Serverless) và dọn dẹp sạch tài nguyên (bao gồm cả CloudWatch Log Groups).
3. Hoàn thiện báo cáo tổng kết cuối kỳ (tổng hợp đủ 4 tuần, sơ đồ kiến trúc, kết quả đo đạc, khai báo AI đầy đủ) và ôn tập giải trình cấu hình/code cho buổi vấn đáp.
