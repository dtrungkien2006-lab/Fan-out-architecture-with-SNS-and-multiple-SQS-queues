# BÁO CÁO TỔNG KẾT ĐỒ ÁN ĐIỆN TOÁN ĐÁM MÂY

## Thông tin đồ án

| Mục | Nội dung |
| :--- | :--- |
| **Môn học / Đợt** | Điện toán đám mây (Cloud Computing) — Đợt 2, HK1 2026–2027 (Đợt 16) |
| **Tên đề tài** | Fan-out architecture with SNS and multiple SQS queues (Group: Integration & IoT) |
| **Sinh viên thực hiện** | Đoàn Trung Kiên — MSSV: `24110262` (Nhóm đơn lẻ — 1 thành viên) |
| **Giảng viên hướng dẫn** | ThS. Huỳnh Xuân Phụng (`phunghx@hcmute.edu.vn`) |
| **Thời gian thực hiện** | 07/12/2026 – 01/01/2027 (4 tuần, tổng 34,0 giờ) |
| **Môi trường triển khai** | AWS Academy Learner Lab — Account `059978810139`, Region `us-east-1` |
| **Kho mã nguồn (GitHub)** | https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues |
| **Video Demo (≤ 10 phút)** | https://drive.google.com/file/d/1WpFejef5gaxjJC5aG2ep13RmkY6vLXLT/view?usp=drive_link |

---

## 1. Mở đầu (Introduction)

### 1.1. Bài toán đặt ra
Trong các hệ thống thương mại điện tử hiện đại, khi một sự kiện đơn hàng (*order event*) phát sinh (tạo đơn, thanh toán, hủy đơn, giao hàng), nhiều dịch vụ hạ nguồn cần xử lý đồng thời như cập nhật tồn kho (**Inventory**), xử lý thanh toán (**Payment**) và gửi thông báo khách hàng (**Email**). Nếu dịch vụ đặt hàng gọi trực tiếp đồng bộ đến từng dịch vụ hạ nguồn:
- Các dịch vụ bị **phụ thuộc chặt chẽ (tight coupling)**: một dịch vụ chậm hoặc gặp sự cố có thể làm tắc nghẽn toàn bộ luồng đặt hàng.
- Khi lưu lượng đơn hàng tăng đột biến (**traffic burst**), dịch vụ hạ nguồn dễ bị quá tải hoặc làm mất dữ liệu.
- Khó mở rộng thêm dịch vụ mới mà không phải sửa mã nguồn của dịch vụ phát sự kiện.

### 1.2. Mục tiêu đồ án
Xây dựng hoàn chỉnh kiến trúc **Publish/Subscribe Fan-out** thuần Serverless trên AWS nhằm:
1. Phân phối một sự kiện đơn hàng từ **1 Amazon SNS Topic** đến **3 Amazon SQS Queues** độc lập (`inventory`, `payment`, `email`) thông qua **Subscription Filter Policies** (chỉ định tuyến đúng loại sự kiện cần thiết).
2. Xử lý song song bằng **3 AWS Lambda consumers** (giới hạn `ReservedConcurrentExecutions = 3` mỗi hàm, tổng 9 ≤ 10) và ghi log xử lý chống trùng vào **Amazon DynamoDB**.
3. Cô lập lỗi an toàn bằng cơ chế retry (5 lần × 60 giây) và **Dead-Letter Queue (`order-dlq`)**, kết hợp **CloudWatch Alarm** gửi email cảnh báo tự động qua SNS topic `dlq-alert`.
4. Hoàn thành đầy đủ **4 yêu cầu nâng cao** của đợt 16:
   - **Yêu cầu nâng cao 1:** Bắn tải đột biến (burst test) 1.000–5.000 sự kiện, chứng minh **0% message loss**, đo **fan-out throughput** và **per-consumer lag**.
   - **Yêu cầu nâng cao 2:** Đảm bảo SQS và Lambda vận hành **Multi-AZ** và tài liệu hóa chi tiết hành vi retry/DLQ dưới lỗi giả lập.
   - **Yêu cầu nâng cao 3:** Tạo **CloudWatch Alarm** giám sát số message trong DLQ và gửi **SNS Notification** qua email khi có message rơi vào DLQ.
   - **Yêu cầu nâng cao 4:** Đóng gói toàn bộ hạ tầng vào **1 template CloudFormation duy nhất** có tham số hóa Filter Policy.

### 1.3. Phạm vi (Scope)
- **Trong phạm vi:** Toàn bộ tầng messaging (SNS, SQS, DLQ), compute (3 Lambda consumers), lưu trữ log kiểm chứng (DynamoDB), giám sát & cảnh báo (CloudWatch Dashboard, Alarm, Log Groups, `dlq-alert`), hạ tầng dưới dạng mã (CloudFormation), kịch bản kiểm thử tự động và bảo mật tuân thủ AWS Learner Lab.
- **Ngoài phạm vi:** Không xây dựng giao diện người dùng (Frontend), không kết nối cổng thanh toán thật hay gửi email thương mại qua Amazon SES (nghiệp vụ 3 consumer được mô phỏng bằng log và bản ghi DynamoDB); không tạo IAM User/Role tùy chỉnh.

---

## 2. Kiến trúc hệ thống (Architecture & Design)

### 2.1. Sơ đồ kiến trúc v2 (khớp 100% triển khai thực tế)

![Sơ đồ kiến trúc hệ thống v2](./architecture-v2.png)

*Ghi chú nâng cấp từ v1 ([`docs/architecture-v1.png`](./architecture-v1.png)) lên v2 ([`docs/architecture-v2.png`](./architecture-v2.png)):* bổ sung khung CloudFormation (25 tài nguyên, 7 tham số, 0 IAM Role), mã hóa dữ liệu trên cả 3 tầng (SNS KMS `alias/aws/sns`, SQS `SSE-SQS`, DynamoDB KMS), Queue Policy `aws:SourceArn`, Lambda `LabRole` + `Concurrency = 3` + `No VPC (Multi-AZ)`, CloudWatch Dashboard (5 biểu đồ) và 3 CloudWatch Log Groups (`Retention 7d`).

### 2.2. Luồng hoạt động 8 bước của hệ thống
1. **Phát sự kiện (Publish):** Script `scripts/publisher.py` trên AWS CloudShell sinh order event JSON (có `eventId` dạng UUID) và gửi lên SNS topic `order-events` kèm message attribute `eventType`.
2. **Phân phối & Lọc (Fan-out & Filter Policy):** `order-events` đối chiếu `eventType` với Filter Policy của 3 subscription (bật **Raw message delivery**) để chuyển bản sao JSON gốc vào đúng các SQS queue phù hợp.
3. **Đọc xử lý song song (Poll & Consume):** SQS Event Source Mapping kéo tối đa 10 message mỗi batch và kích hoạt các Lambda consumer tương ứng (`consumer-inventory`, `consumer-payment`, `consumer-email`), mỗi hàm tối đa 3 lượt chạy đồng thời.
4. **Lưu kết quả chống trùng (Idempotent Write):** Mỗi Lambda tính độ trễ `lagMs = processedAt - SentTimestamp`, ghi vào bảng DynamoDB `order-processing-logs` với điều kiện `attribute_not_exists(eventId)` để chống xử lý trùng, và chỉ báo lỗi đúng `messageId` thất bại (*partial batch response*).
5. **Thử lại & Chuyển DLQ (Retry & Redrive):** Khi Lambda trả về lỗi, message ẩn trong `VisibilityTimeout = 60` giây rồi hiện lại thử lại; sau 5 lần nhận thất bại (`maxReceiveCount = 5`), SQS tự động chuyển sang `order-dlq` (lưu giữ 14 ngày).
6. **Giám sát (Metrics & Dashboard):** Toàn bộ chỉ số của SNS, SQS, DLQ và Lambda được tập trung trên `order-fanout-dashboard` (5 biểu đồ); CloudWatch Alarm `order-dlq-alarm` theo dõi `ApproximateNumberOfMessagesVisible > 0` của `order-dlq` theo chu kỳ 60 giây.
7. **Kích hoạt cảnh báo (Alarm):** Khi có ít nhất 1 message trong `order-dlq`, `order-dlq-alarm` chuyển `OK -> ALARM` và gọi SNS topic `dlq-alert`.
8. **Thông báo quản trị (Email Notification):** `dlq-alert` gửi email cảnh báo chi tiết tới địa chỉ quản trị đã truyền qua tham số `AlertEmail`.

### 2.3. Ma trận định tuyến (Event Schema & Filter Policy)
Chi tiết schema được đặc tả tại [`docs/event-schema.md`](./event-schema.md). Hệ thống lọc theo 1 attribute `eventType` (scope `MessageAttributes`):

| `eventType` | Ý nghĩa | `inventory` | `payment` | `email` | Số queue nhận |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `order_created` | Đơn mới tạo | ✔ | ✔ | ✔ | 3 |
| `order_paid` | Đã thanh toán | | ✔ | ✔ | 2 |
| `order_cancelled` | Đơn bị hủy | ✔ | | ✔ | 2 |
| `order_shipped` | Đã giao vận | | | ✔ | 1 |
| Giá trị khác (vd: `order_viewed`) | Kiểm thử lọc bỏ | | | | 0 |

### 2.4. Lý do lựa chọn dịch vụ AWS & Tuân thủ giới hạn Learner Lab

| Dịch vụ AWS | Lý do lựa chọn | Tuân thủ giới hạn Learner Lab |
| :--- | :--- | :--- |
| **Amazon SNS (Standard)** | Publish 1 lần phân phối nhiều nơi, hỗ trợ `FilterPolicy` và `RawMessageDelivery`, tự động Multi-AZ. | Triển khai tại `us-east-1`, bật KMS `alias/aws/sns`, gắn tag `Project`/`Owner`. |
| **Amazon SQS (Standard + DLQ)** | Bộ đệm hấp thụ tải đột biến (burst), tách biệt tốc độ từng consumer, hỗ trợ Redrive Policy sang DLQ. Chọn Standard thay vì FIFO để đạt thông lượng cao hơn và phù hợp bài toán fan-out kết hợp idempotency ở DynamoDB. | Bật `SSE-SQS`, `VisibilityTimeout = 60s` (≥ 6 × Lambda Timeout 10s), `maxReceiveCount = 5`. |
| **AWS Lambda (Python 3.12)** | Serverless tự động co giãn, tích hợp trực tiếp SQS Event Source Mapping hỗ trợ `ReportBatchItemFailures`. | Tham chiếu `LabRole` có sẵn (0 IAM Role mới), `ReservedConcurrentExecutions = 3` mỗi hàm (tổng 9 ≤ 10), không gắn VPC (Multi-AZ). |
| **Amazon DynamoDB** | NoSQL độ trễ thấp, khóa `(eventId, consumer)` hỗ trợ ghi có điều kiện `attribute_not_exists(eventId)` chống trùng và đối chiếu chính xác 0% loss. | Chế độ `PAY_PER_REQUEST` (On-Demand) tránh tốn phí nhàn rỗi, bật mã hóa KMS. |
| **Amazon CloudWatch** | Tập trung Logs, Dashboard 5 biểu đồ và Alarm cảnh báo DLQ. | Đưa 3 `LogGroup` (`RetentionInDays: 7`) vào CloudFormation để tự xóa sạch khi `delete-stack`. |
| **AWS CloudFormation** | Tái lập nhất quán toàn bộ hạ tầng bằng 1 lệnh và dọn sạch 100% cuối mỗi phiên. | 1 template duy nhất (25 tài nguyên, 7 tham số, 0 `AWS::IAM::*`). |

---

## 3. Triển khai hệ thống (Implementation & IaC)

### 3.1. Tiến trình xây dựng qua 4 tuần
- **Tuần 1:** Nghiên cứu 7 dịch vụ, vẽ sơ đồ v1, chốt quy ước tag (`Project = FanOut-SNS-SQS`, `Owner = 24110262`), tạo thử SNS/SQS trên Learner Lab và dọn sạch.
- **Tuần 2:** Triển khai thủ công tầng lõi trên Console, viết `lambda/consumer.py` và `scripts/publisher.py`, kiểm thử lọc 5 event (2/2/4/0), burst 200 events (457 kỳ vọng / 474 quét bảng gồm 17 bản ghi test trước) và test lỗi vào DLQ (~5–6 phút).
- **Tuần 3:** Đóng gói toàn bộ vào `infra/fanout-stack.yaml` (22 tài nguyên, 7 tham số Filter Policy kiểu `CommaDelimitedList`), bật mã hóa KMS trên SNS, bổ sung `sentTimestamp`/`lagMs`/`receiveCount`, nâng cấp `publisher.py` (`--workers 5`), viết `scripts/verify_burst.py`, chạy burst 2.000 events (4.569/4.569, 0% loss), kiểm chứng DLQ Alarm + Email và viết `docs/retry-dlq-analysis.md`.
- **Tuần 4:** Vẽ sơ đồ v2 (`docs/architecture-v2.png`), nâng cấp `infra/fanout-stack.yaml` lên **25 tài nguyên** (thêm 3 `AWS::Logs::LogGroup`), viết `scripts/run_e2e_verify.sh` và mục hướng dẫn kiểm chứng độc lập trong `README.md`, chạy End-to-End hoàn chỉnh (bổ sung ảnh tab VPC Multi-AZ), kiểm tra Cost Explorer, dọn sạch 100% và quay video demo ≤ 10 phút.

### 3.2. Cấu trúc Template CloudFormation (`infra/fanout-stack.yaml` — 25 tài nguyên)
- **7 tham số (`Parameters`):** `ProjectTag`, `OwnerTag`, `AlertEmail`, `EnableSnsEncryption` (`true`/`false`), và 3 tham số Filter Policy kiểu `CommaDelimitedList` (`InventoryFilterEvents`, `PaymentFilterEvents`, `EmailFilterEvents`).
- **25 tài nguyên (`Resources`):** 2 SNS Topics (`order-events`, `dlq-alert`), 4 SNS Subscriptions (3 SQS + 1 Email), 4 SQS Queues (3 consumer + `order-dlq`), 3 SQS Queue Policies (`aws:SourceArn`), 1 DynamoDB Table (`order-processing-logs`), 3 CloudWatch Log Groups (`RetentionInDays: 7`), 3 Lambda Functions (`consumer-inventory`, `consumer-payment`, `consumer-email`), 3 Lambda Event Source Mappings (`ReportBatchItemFailures`), 1 CloudWatch Alarm (`order-dlq-alarm`), 1 CloudWatch Dashboard (`order-fanout-dashboard`). **0 tài nguyên `AWS::IAM::*`.**
- **Mã nguồn consumer:** Để nằm dưới giới hạn 4.096 ký tự của `Code.ZipFile` trong CloudFormation, bản nhúng trong `infra/fanout-stack.yaml` dài **2.490 ký tự** là bản rút gọn của [`lambda/consumer.py`](../lambda/consumer.py) (~3.700 ký tự, đầy đủ comment tiếng Việt). Bản nhúng cùng logic xử lý chính (ghi có điều kiện, tính lagMs, batchItemFailures), nhưng gộp ba hàm nghiệp vụ thành một hàm handle, bỏ docstring, comment và bước kiểm tra giá trị CONSUMER.

### 3.3. Hướng dẫn tái lập & kiểm chứng độc lập (Independent Verification Guide)
Đáp ứng yêu cầu kiểm chứng độc lập của GVHD, bất kỳ ai có tài khoản AWS Learner Lab (`us-east-1`, có `LabRole`) đều có thể tự dựng lại và kiểm chứng toàn bộ kết quả trong ~15 phút trên **AWS CloudShell**:

```bash
# 1. Clone repo & kiểm tra cú pháp template
git clone https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues.git
cd Fan-out-architecture-with-SNS-and-multiple-SQS-queues
aws cloudformation validate-template --template-body file://infra/fanout-stack.yaml --region us-east-1

# 2. Deploy toàn bộ 25 tài nguyên (thay <your-email@example.com> bằng email nhận cảnh báo)
aws cloudformation deploy \
  --template-file infra/fanout-stack.yaml \
  --stack-name order-fanout-stack \
  --region us-east-1 \
  --parameter-overrides AlertEmail=<your-email@example.com> EnableSnsEncryption=true \
  --tags Project=FanOut-SNS-SQS Owner=24110262
# (Mở hộp thư bấm Confirm subscription cho topic dlq-alert)

# 3. Chạy kiểm thử tự động End-to-End bằng scripts/run_e2e_verify.sh
bash scripts/run_e2e_verify.sh --mode filter
bash scripts/run_e2e_verify.sh --mode burst --count 2000 --workers 5
bash scripts/run_e2e_verify.sh --mode dlq
bash scripts/run_e2e_verify.sh --mode metrics

# 4. Dọn sạch 100% tài nguyên (kể cả 3 Log Groups)
aws cloudformation delete-stack --stack-name order-fanout-stack --region us-east-1
aws cloudformation wait stack-delete-complete --stack-name order-fanout-stack --region us-east-1
```

*Tiêu chí kiểm chứng:* Stack `CREATE_COMPLETE` với 25 tài nguyên và 0 IAM Role; `verify_burst.py --expected-csv` đạt `0 (0.00%)` message loss; lọc 5 event tạo đúng 8 bản ghi (`order_viewed = 0`); sau 5–7 phút chạy `--mode dlq`, log `/aws/lambda/consumer-payment` hiện đủ 5 lần `receiveCount=1..5` cách nhau 60 giây, `order-dlq` có 1 message, `order-dlq-alarm` chuyển `In alarm` và hộp thư nhận email cảnh báo.

---

## 4. Bảo mật & Tuân thủ giới hạn Lab (Security & Compliance)

1. **IAM (`LabRole`):** Tuyệt đối không tạo IAM User/Role. Cả 3 Lambda tự ghép ARN `!Sub "arn:${AWS::Partition}:iam::${AWS::AccountId}:role/LabRole"` — minh chứng trên cả 3 hàm tại [`evidence/week-3/05a`–`07a`](../evidence/week-3/) và [`evidence/week-4/05a`](../evidence/week-4/05a_lambda_permissions.png).
2. **Nguyên tắc đặc quyền tối thiểu trên SQS Queue Policy:** Mỗi hàng đợi chỉ cho phép duy nhất dịch vụ `sns.amazonaws.com` gọi `sqs:SendMessage` với điều kiện `ArnEquals` trên `aws:SourceArn` khớp ARN của `order-events` ([`evidence/week-3/08a`–`08b`](../evidence/week-3/08a_sqs_policy.png)).
3. **Mã hóa dữ liệu lưu trữ (Encryption at rest):**
   - SNS `order-events`: bật KMS khóa AWS quản lý sẵn `alias/aws/sns` ([`evidence/week-3/09a`](../evidence/week-3/09a_sns_encryption.png)).
   - Toàn bộ 4 SQS queues (`inventory`, `payment`, `email`, `order-dlq`): bật **SSE-SQS** ([`evidence/week-3/08c`](../evidence/week-3/08c_sqs_encryption.png)).
   - DynamoDB `order-processing-logs`: bật **AWS managed KMS key** ([`evidence/week-3/09b`–`09c`](../evidence/week-3/09b_dynamodb_encryption.png)).
4. **Tính khả dụng Đa AZ (Multi-AZ):** Ảnh tab VPC của Lambda (`No VPC configuration`, [`evidence/week-4/04_lambda_vpc_multiaz.png`](../evidence/week-4/04_lambda_vpc_multiaz.png)) xác nhận Lambda không gắn vào VPC đơn lẻ. Theo tài liệu AWS, SNS, SQS, Lambda và DynamoDB là các dịch vụ cấp Region, mặc định vận hành trên nhiều AZ. Em chưa thử nghiệm mô phỏng sự cố AZ.
5. **Quản lý bí mật & Gắn tag:** Repo không chứa AWS Access Key/Secret Key, không hardcode email cá nhân (truyền qua parameter `AlertEmail`); mọi tài nguyên hỗ trợ tag đều mang `Project = FanOut-SNS-SQS` và `Owner = 24110262`.

---

## 5. Kiểm thử, Giám sát & Kết quả (Testing, Monitoring & Results)

### 5.1. Kiểm thử lọc thông điệp (Filter Policy)
Đã kiểm thử thành công xuyên suốt Tuần 2, Tuần 3 ([`evidence/week-3/10`](../evidence/week-3/10_filter_test_5_events_dynamodb.png)) và Tuần 4 ([`evidence/week-4/06`](../evidence/week-4/06_e2e_filter_test.png)): 5 sự kiện (`order_created`, `order_paid`, `order_cancelled`, `order_shipped`, `order_viewed`) tạo chính xác **8 bản ghi** trong DynamoDB (3 + 2 + 2 + 1 + 0); `order_viewed` bị lọc bỏ hoàn toàn.

### 5.2. Burst Test #1 — 2.000 sự kiện trên bảng trống 0 bản ghi (Tuần 3 — 23/12/2026)
- **Đầu vào (`15_burst_before_and_publish.png`):** Bảng trước burst = **0 bản ghi**; gửi **2.000/2.000 events** (`--workers 5`, 0 lỗi) trong **18,35 giây** → **Publish throughput = 109,0 event/giây** (trung bình ~2,28 bản ghi/event).
- **Đối chiếu DynamoDB (`16_burst_after_verify.png`):**

| Consumer | Trước burst | Kỳ vọng | Thực tế | Mất message | Lag min (ms) | Lag avg (ms) | Lag p95 (ms) | Lag max (ms) | Thời gian xử lý (s) | Throughput xử lý (bản ghi/giây) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `inventory` | 0 | 1.185 | 1.185 | 0 (0,00%) | 68 | 3.719,3 | 7.476 | 10.180 | 28,35 | 41,8 |
| `payment` | 0 | 1.384 | 1.384 | 0 (0,00%) | 299 | 5.339,7 | 10.097 | 17.289 | 30,66 | 45,1 |
| `email` | 0 | 2.000 | 2.000 | 0 (0,00%) | 701 | 10.392,4 | 18.444 | 25.983 | 40,89 | 48,9 |
| **Tổng** | **0** | **4.569** | **4.569** | **0 (0,00%)** | **68** | **7.131,2** | **17.529** | **25.983** | **40,89** | **111,7** |

- **CloudWatch Metrics (`17a`, `17b`, `17c`):**

| Consumer | Max `ConcurrentExecutions` | Sum `Throttles` | Sum `Invocations` | Sum `Errors` | Avg `Duration` (ms) | Max SQS Age (s) | Sum SQS Sent |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `inventory` | 3 | 71 | 127 | 0 | 354,9 | 0 | 1.185 |
| `payment` | 3 | 72 | 141 | 0 | 384,4 | 6 | 1.384 |
| `email` | 3 | 116 | 203 | 0 | 355,9 | 0 | 2.000 |

- **Phân tích:** `Sum SQS Sent` (`1.185 + 1.384 + 2.000 = 4.569`) khớp 100% DynamoDB (**0% loss**). Cả 3 Lambda chạm đúng trần `ConcurrentExecutions = 3`. Queue `email` nhận 100% event nên chịu nhiều throttle nhất (`116`) và có lag trung bình cao nhất (~10,4s), nhưng nhờ SQS đệm nên `Errors = 0` và `order-dlq = 0`. Metric `ApproximateAgeOfOldestMessage` lấy mẫu theo chu kỳ 60 giây trong khi đợt burst chỉ kéo dài 40,89 giây nên dễ bỏ lỡ đỉnh; `lagMs` đo trực tiếp từng bản ghi phản ánh chính xác độ trễ hơn.

### 5.3. Burst Test #2 — Kiểm thử End-to-End 1.000 sự kiện trên Stack v2 (Tuần 4 — 30/12/2026)
- Thực hiện trên stack 25 tài nguyên (`evidence/week-4/07`–`09b`): gửi **1.000/1.000 events** trong **8,69 giây** (**115,1 event/giây**), bảng trước burst có sẵn 9 bản ghi nền từ bước test lọc và nhánh email của lỗi giả lập.
- Đối chiếu theo từng `eventId`: kỳ vọng **2.276 bản ghi**, tổng trong bảng sau burst **2.285 bản ghi** (`2.276 + 9` nền), **Thiếu (message loss): `0 (0,00%)`**. Đối chiếu theo `eventId`: 2.276/2.276 bản ghi của burst; thống kê lag gồm cả 9 bản ghi nền (`inventory` 2.971,7 ms, `payment` 3.182,9 ms, `email` 6.743,6 ms; tổng trung bình 4.695,8 ms, p95: 12.320 ms, max: 21.351 ms). Không có message nào của đợt burst (lúc `15:33 UTC`) rơi vào `order-dlq`; 1 message trong `order-dlq` từ `~15:32:25 UTC` là của sự kiện `--simulate-failure` gửi trước đó lúc `15:27:25 UTC`.

### 5.4. Kiểm thử lỗi giả lập, Retry (5 × 60s), DLQ & CloudWatch Alarm
Chi tiết đầy đủ nằm tại [`docs/retry-dlq-analysis.md`](./retry-dlq-analysis.md). Kết quả lặp lại nhất quán tuyệt đối ở cả Tuần 3 (22/12) và Tuần 4 (30/12):

| Mốc kiểm chứng | Đợt Tuần 3 (22/12/2026 — `14_retry_logs_receive_count.png`) | Đợt Tuần 4 (30/12/2026 — `10_e2e_retry_logs.png`) |
| :--- | :--- | :--- |
| Lần nhận 1 → 5 (`consumer-payment`) | `14:22:42` → `14:23:42` → `14:24:42` → `14:25:42` → `14:26:42Z` (cách nhau đúng 60s) | `15:27:25` → `15:28:25` → `15:29:25` → `15:30:25` → `15:31:25Z` (cách nhau đúng 60s) |
| Chuyển sang `order-dlq` | `~14:27:42Z` (sau 5 × 60s = 5 phút) | `~15:32:25Z` (sau 5 × 60s = 5 phút) |
| Alarm `OK -> ALARM` & Email `dlq-alert` | Datapoint `14:28:00Z`, email lúc `14:30:01Z` (21:30 VN) | Datapoint `15:33:00Z`, email lúc `15:35:17Z` (22:35 VN) |
| Cô lập lỗi (Fault Isolation) | `consumer-email` vẫn xử lý thành công sự kiện `order_paid` | `consumer-email` vẫn xử lý thành công sự kiện `order_paid` |

Hạn chế: Đã cài đặt ghi có điều kiện để chống trùng, nhưng chưa kiểm thử bằng cách gửi lại cùng một sự kiện.

---

## 6. Quản lý chi phí & Dọn dẹp (Cost Management & Cleanup)

### 6.1. Chi phí thực tế qua Cost Explorer & Ngân sách Learner Lab
- **AWS Cost Explorer ([`evidence/week-4/18_cost_explorer.png`](../evidence/week-4/18_cost_explorer.png)):** Kiểm tra ngày 31/12/2026 ghi nhận **`Total cost: $0.00`** và **`Average monthly cost: $0.00`**. Khi thử lọc theo Tag (`Choose tags`) hệ thống trả về `0 results` do trên AWS Academy Learner Lab, *Cost Allocation Tags* phải do tài khoản quản trị (Management Account) kích hoạt.
- **Ngân sách Learner Lab:** Duy trì **`Used $0 of $50`** xuyên suốt cả 4 tuần ([`00_budget_before.png`](../evidence/week-4/00_budget_before.png), [`17_budget_after.png`](../evidence/week-4/17_budget_after.png)).
- **Ước tính chi phí lý thuyết cho toàn bộ 4 tuần (~3.500 events / ~8.000 bản ghi tại `us-east-1`):** SNS (< $0,002) + SQS (< $0,010) + Lambda (< $0,001) + DynamoDB On-Demand (< $0,007) + CloudWatch (< $0,020) + AWS KMS (< $0,030 cho khóa AWS quản lý sẵn trên SNS/DynamoDB) → **Tổng ước tính < $0,08**.

### 6.2. Các biện pháp tối ưu chi phí & Chứng minh dọn dẹp 100%
- **Tối ưu chi phí:** 100% Serverless pay-per-use (không chạy EC2/RDS/NAT), DynamoDB On-Demand, `ReservedConcurrentExecutions = 3` chống vòng lặp vô hạn, `RetentionInDays = 7` cho 3 Log Groups, luôn `delete-stack` và **End Lab** cuối mỗi phiên.
- **Chứng minh dọn dẹp sạch 100%:** Stack `order-fanout-stack` đạt **`DELETE_COMPLETE`** ([`14_e2e_delete_complete.png`](../evidence/week-4/14_e2e_delete_complete.png)); kiểm tra CLI ([`15_cleanup_empty_services.png`](../evidence/week-4/15_cleanup_empty_services.png)) xác nhận SQS, DynamoDB, SNS (không còn `order-events`, `dlq-alert`), Alarm và **3 CloudWatch Log Groups `/aws/lambda/consumer-*`** đều đã trống hoàn toàn. (Tag Editor bị SCP Learner Lab chặn quyền `resource-explorer:ListResourceTypes`, đã ghi nhận bằng [`16_tag_editor_scp_denied.png`](../evidence/week-4/16_tag_editor_scp_denied.png).)

---

## 7. Vấn đề gặp phải & Bài học kinh nghiệm (Problems Met & Lessons Learned)

1. **Nộp sai định dạng báo cáo tuần 1 & tạo nhầm tag:** Ban đầu đính kèm file `.docx` thay vì nhập Markdown trực tiếp và gộp nhầm `Key=Project, Value=Owner` → đã tách đúng 2 tag riêng biệt và tuân thủ nộp Markdown trực tiếp kèm bằng chứng trên GitHub.
2. **Dọn tài nguyên sớm trước khi chụp đủ bằng chứng (Tuần 2):** Thiếu ảnh Account ID, `LabRole` và Reserved concurrency 2 hàm còn lại → rút kinh nghiệm kiểm tra checklist bằng chứng trước khi xóa và bổ sung đầy đủ khi dựng lại bằng CloudFormation ở tuần 3.
3. **Số bản ghi nền trước khi burst (Tuần 2):** Quét toàn bảng ra 474 so với 457 kỳ vọng (chênh 17 từ test trước) → tuần 3–4 khắc phục triệt để bằng `scripts/verify_burst.py` đo trước/sau và đối chiếu theo tập khóa `(eventId, consumer)` từ file CSV.
4. **Lỗi `AlreadyExists (409)` trên `EmailEventSourceMapping` khi deploy CloudFormation lần đầu (Tuần 3):** Còn tồn tại mapping cũ (UUID `b8e1c308-4111-4254-8f88-20a68372e78d`) → dùng CLI `list-event-source-mappings` và `delete-event-source-mapping` dọn sạch rồi deploy lại thành công.
5. **Chênh lệch `ApproximateAgeOfOldestMessage` vs `lagMs` (Tuần 3):** Hiểu rõ đặc trưng lấy mẫu chu kỳ 60 giây của CloudWatch SQS dễ bỏ lỡ đỉnh khi burst ngắn (< 60s), nên cần kết hợp đo `lagMs` trực tiếp theo `SentTimestamp`.
6. **Giới hạn thực tế của Learner Lab (Tuần 4):** Tag Editor bị chặn bởi SCP, *Cost Allocation Tags* không thể tự kích hoạt ở tài khoản sinh viên, và SQS yêu cầu chờ tối thiểu 60 giây sau khi xóa mới được tạo lại queue trùng tên → xử lý bằng kiểm chứng CLI trực tiếp, bổ sung bảng ước tính chi phí và `sleep 65` giữa các lần dựng lại stack.

---

## 8. Đóng góp & Minh bạch sử dụng AI (Contribution & AI Transparency)

| Sinh viên | MSSV | Vai trò & Trách nhiệm chính | Tổng số giờ (4 tuần) |
| :--- | :---: | :--- | :---: |
| Đoàn Trung Kiên | `24110262` | Nhóm trưởng (đơn lẻ) — thực hiện 100% nghiên cứu, thiết kế, triển khai trên AWS Learner Lab, kiểm thử, chụp bằng chứng, quay video demo và viết báo cáo | **34,0 giờ** (≥ 32,0 giờ) |

- **Tự đánh giá về việc sử dụng AI:** AI (Gemini, Claude) giúp đẩy nhanh tốc độ soạn khung IaC, viết script tự động hóa và rà soát lỗ hổng báo cáo, nhưng toàn bộ quyết định kiến trúc, triển khai thực tế, xử lý lỗi trên AWS Learner Lab (lỗi 409, giới hạn 4.096 ký tự `ZipFile`, kiểm chứng KMS, SCP Tag Editor) và kiểm soát số liệu đều do sinh viên trực tiếp thực hiện và nắm vững để giải trình vấn đáp.

---

## 9. Tài liệu tham khảo (References)

1. Amazon Web Services, *Amazon SNS Message Filtering & Fanout to Amazon SQS Queues*, https://docs.aws.amazon.com/sns/latest/dg/sns-sqs-as-subscriber.html
2. Amazon Web Services, *Using AWS Lambda with Amazon SQS & Reporting Batch Item Failures*, https://docs.aws.amazon.com/lambda/latest/dg/with-sqs.html
3. Amazon Web Services, *Amazon SQS Dead-Letter Queues & Visibility Timeout*, https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html
4. Amazon Web Services, *AWS CloudFormation Template Reference (SNS, SQS, Lambda, DynamoDB, CloudWatch, Logs)*, https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/
5. Amazon Web Services, *Amazon DynamoDB Conditional Writes & Pricing (`us-east-1`)*, https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Expressions.ConditionExpressions.html

---

## Phụ lục A — Tổng hợp Worklog 4 tuần (Appendix A)

| Tuần | Thời gian | Nội dung thực hiện chính | Số giờ | Trạng thái |
| :---: | :--- | :--- | :---: | :---: |
| **Tuần 1** | 07/12 – 09/12/2026 | Nghiên cứu 7 dịch vụ AWS, vẽ kiến trúc v1, lập bảng dịch vụ & kế hoạch tag, khởi tạo repo GitHub, tạo thử SNS/SQS gắn tag trên Learner Lab (`us-east-1`) và dọn dẹp (`docs/week1-report.md`). | **8,5** | Đã duyệt |
| **Tuần 2** | 16/12 – 18/12/2026 | Chốt `docs/event-schema.md`, triển khai tầng lõi SNS → 3 SQS → 3 Lambda (`LabRole`, concurrency 3/3/3) → DynamoDB, viết `consumer.py` & `publisher.py`, test lọc 5 event, burst 200 event, test DLQ 5×60s (`docs/week2-report.md`). | **8,0** | Đã duyệt |
| **Tuần 3** | 22/12 – 23/12/2026 | Viết `infra/fanout-stack.yaml` (22 tài nguyên, 7 tham số Filter Policy, 0 IAM Role), xử lý lỗi 409 mapping cũ, test lọc + DLQ Alarm + Email, viết `verify_burst.py`, burst 2.000 events (4.569/4.569, 0% loss), Dashboard + Metrics CLI, viết `docs/retry-dlq-analysis.md` & `README.md` (`docs/week3-report.md`). | **8,5** | Đã duyệt |
| **Tuần 4** | 29/12/2026 – 01/01/2027 | Vẽ sơ đồ v2 (`docs/architecture-v2.png`), nâng cấp `fanout-stack.yaml` lên 25 tài nguyên (thêm 3 Log Groups), viết `scripts/run_e2e_verify.sh` & mục Kiểm chứng độc lập, chạy E2E 1.000 events + chụp tab VPC Multi-AZ, kiểm tra Cost Explorer (`$0.00`), dọn sạch 100%, quay video demo ≤ 10 phút, hoàn thiện báo cáo tổng kết (`docs/week4-report.md`, `docs/final-report.md`). | **9,0** | Đang nộp |
| **Tổng** | **4 tuần** | **Đạt yêu cầu ≥ 8,0 giờ/tuần (tổng ≥ 32,0 giờ)** | **34,0** | |

---

## Phụ lục B — Khai báo chi tiết sử dụng AI theo từng phần (Appendix B)

| Thành phần / Tệp | Công cụ AI | Mục đích sử dụng / Nội dung yêu cầu | Cách sinh viên kiểm tra, chỉnh sửa & xác nhận |
| :--- | :---: | :--- | :--- |
| Thiết kế kiến trúc & lựa chọn kỹ thuật (Tuần 1–4) | Claude, Gemini | So sánh phương án mã hóa SNS, kiểu tham số `CommaDelimitedList` cho Filter Policy, cách đo `lagMs` từ `SentTimestamp`, lập & rà soát checklist từng tuần. | Sinh viên tự chốt mọi phương án phù hợp giới hạn AWS Learner Lab (`us-east-1`, `LabRole`, concurrency ≤ 10) và đối chiếu thực tế. |
| `infra/fanout-stack.yaml` | Gemini | Sinh khung template CloudFormation 22 → 25 tài nguyên (gồm 3 `LogGroup`, Dashboard, Alarm, 0 IAM Role, code consumer rút gọn < 4.096 ký tự). | Sinh viên tự chạy `validate-template`, tự deploy trên CloudShell, xử lý lỗi 409 Event Source Mapping, kiểm tra từng tài nguyên trên Console và xác minh `delete-stack` dọn sạch 100%. |
| `lambda/consumer.py`, `scripts/publisher.py`, `scripts/verify_burst.py`, `scripts/run_e2e_verify.sh` | Gemini, Claude | Claude đề xuất bổ sung `sentTimestamp`, `lagMs`, `ApproximateReceiveCount`; Gemini viết mã mẫu và nâng cấp `--workers 5`, phân trang DynamoDB Scan, script E2E. | Sinh viên tự đọc hiểu từng dòng code, chạy thực tế trên CloudShell cho test lọc, burst 200 / 2.000 / 1.000 events, lỗi giả lập DLQ và đối chiếu số liệu khớp 100% giữa CSV, DynamoDB và CloudWatch. |
| `docs/architecture-v2.drawio` & `docs/architecture-v2.png` | Gemini | Sinh khung XML draw.io v2 dựa trên sơ đồ v1. | Sinh viên tự mở bằng draw.io chỉnh lại bố cục, nối lại 3 mũi tên Filter Policy, chỉnh vị trí mũi tên DynamoDB và xuất ảnh PNG 200%. |
| `docs/retry-dlq-analysis.md`, `README.md`, báo cáo tuần & tổng kết | Gemini, Claude | Gemini hỗ trợ biên tập bản nháp tài liệu từ số liệu thực nghiệm; Claude rà soát phản biện mâu thuẫn số liệu. | Sinh viên tự cung cấp 100% ảnh bằng chứng chụp thật từ tài khoản `059978810139`, tự kiểm tra từng con số, chỉnh Worklog khớp lịch sử commit và chịu trách nhiệm giải trình vấn đáp. |

