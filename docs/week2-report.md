# BÁO CÁO TUẦN 2

- **Họ và tên:** Đoàn Trung Kiên
- **MSSV:** 24110262
- **Đề tài:** Fan-out architecture with SNS and multiple SQS queues (AWS Learner Lab - `us-east-1`)
- **Link repo GitHub:** https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues
- **Tổng số giờ tuần 2:** 8 giờ (16/12: 3 giờ; 17/12: 3 giờ; 18/12: 2 giờ)

## 1. Tóm tắt công việc tuần 2

1. Chuẩn bị môi trường (AWS CloudShell tại `us-east-1`) và chốt schema order event cùng Filter Policy cho 3 queue.
2. Triển khai tầng messaging: SNS topic `order-events`, 3 SQS queue (`inventory`, `payment`, `email`), DLQ `order-dlq`, subscription có Filter Policy; kiểm thử lọc message.
3. Tạo bảng DynamoDB `order-processing-logs` và 3 Lambda consumer (dùng `LabRole`) nhận message từ SQS; đặt Reserved concurrency = 3 cho mỗi function.
4. Viết script publisher chạy trên CloudShell; kiểm thử từng loại event, burst 200 event và test lỗi giả lập (message vào DLQ).
5. Chụp bằng chứng, dọn dẹp tài nguyên sau buổi thực hành, đẩy code, tài liệu và bằng chứng lên GitHub.

---

## 2. Công việc đã thực hiện

### Bước 1. Chuẩn bị môi trường
Dùng AWS CloudShell tại `us-east-1` để chạy script publisher (boto3 và credentials có sẵn). Ảnh chạy script trên CloudShell là bằng chứng môi trường hoạt động. Ảnh `aws sts get-caller-identity` và ARN của `LabRole` chưa chụp được do tài nguyên đã được dọn dẹp trước khi chụp; sẽ bổ sung ở tuần 3.

### Bước 2. Chốt schema và Filter Policy
Thiết kế được ghi trong [docs/event-schema.md](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/docs/event-schema.md). Filter dựa trên một message attribute `eventType`, mỗi queue lọc theo danh sách giá trị riêng (có chồng lấn), nên một event có thể đến 1 đến 3 queue:

| `eventType` | inventory | payment | email | Số queue nhận |
| :--- | :---: | :---: | :---: | :---: |
| `order_created` | ✔ | ✔ | ✔ | 3 |
| `order_paid` | | ✔ | ✔ | 2 |
| `order_cancelled` | ✔ | | ✔ | 2 |
| `order_shipped` | | | ✔ | 1 |
| giá trị khác (ví dụ `order_viewed`) | | | | 0 |

Filter Policy (scope Message attributes):
- inventory: `{"eventType": ["order_created", "order_cancelled"]}`
- payment: `{"eventType": ["order_created", "order_paid"]}`
- email: `{"eventType": ["order_created", "order_paid", "order_cancelled", "order_shipped"]}`

### Bước 3. Tầng messaging
Tạo bằng Console, gắn tag `Project = FanOut-SNS-SQS` và `Owner = 24110262`: SNS topic `order-events`, DLQ `order-dlq`, 3 queue `inventory`, `payment`, `email` (mỗi queue có redrive policy trỏ về `order-dlq`), subscription từ topic tới từng queue kèm Filter Policy ở trên, queue policy chỉ cho phép topic gửi vào.

### Bước 4. Kiểm thử lọc message
Publish event kèm message attribute `eventType` lên `order-events` khi các queue chưa gắn Lambda, rồi xem số message của từng queue (kết quả ở mục 3.1).

### Bước 5. DynamoDB
Bảng `order-processing-logs`: Partition Key `eventId` (String), Sort Key `consumer` (String), chế độ On-demand. Mỗi consumer ghi một bản ghi (`eventId`, `consumer`, `orderId`, `eventType`, `status`, `processedAt`, `messageId`, `result`).

### Bước 6. Lambda consumer
3 function `consumer-inventory`, `consumer-payment`, `consumer-email` dùng chung một file code [lambda/consumer.py](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/lambda/consumer.py), khác nhau ở biến môi trường `CONSUMER`. Mỗi function dùng role có sẵn `LabRole` (chọn Use an existing role khi tạo), có trigger SQS. Code xử lý theo batch, ghi kết quả vào DynamoDB với điều kiện `attribute_not_exists(eventId)` để không xử lý trùng, và chỉ báo lỗi các message thất bại (partial batch response). Nghiệp vụ của 3 consumer được mô phỏng bằng log và bản ghi DynamoDB.

### Bước 7. Concurrency
Đặt Reserved concurrency = 3 cho từng function (tổng 9, trong ràng buộc ≤ 10 của đề). Ảnh minh chứng cho `consumer-payment` ở file 07. Trang tổng quan Lambda của tài khoản hiển thị Full account concurrency = 400 và Unreserved account concurrency = 400 (chụp lúc 20:47 ngày 16/12, trước khi đặt Reserved concurrency lúc 20:50). Giá trị 400 khác với con số 10 trong tài liệu của môn; thiết kế vẫn giữ tổng Reserved concurrency ≤ 10 theo yêu cầu của đề.

### Bước 8. Script publisher
[scripts/publisher.py](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/scripts/publisher.py) sinh order event theo schema (`eventId` là UUID), gửi lên SNS theo nhóm 10 message, in số bản ghi kỳ vọng của từng queue theo bảng filter và ghi file log `publish-log-*.csv`. Tham số: `--count`, `--type` (một `eventType` hoặc `mix`), `--simulate-failure`.

### Bước 9. Kiểm thử lỗi giả lập và dọn dẹp
Chạy `python3 scripts/publisher.py --count 1 --type order_paid --simulate-failure` để consumer `payment` cố tình báo lỗi (kết quả ở mục 3.4). Sau buổi thực hành, đã xóa các tài nguyên của dự án.

### Thông số cấu hình chính

| Thành phần | Thông số |
| :--- | :--- |
| Queue `inventory`/`payment`/`email` | Standard, SSE-SQS, Visibility timeout 60 giây, Maximum receives 5, Dead-letter queue = `order-dlq` |
| `order-dlq` | Standard, SSE-SQS, Message retention 14 ngày |
| Subscription | Raw message delivery bật, Filter Policy theo Message attributes |
| Lambda | Python 3.12, timeout 10 giây, memory 128 MB, batch size 10, bật Report batch item failures, Reserved concurrency 3 |
| DynamoDB | On-demand, Partition Key `eventId`, Sort Key `consumer` |

---

## 3. Kết quả kiểm thử

### 3.1 Test lọc message (bước 4)
Ảnh [03_sqs_queues_message_filtering.png](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-2/03_sqs_queues_message_filtering.png) cho thấy số message available: inventory 2, payment 2, email 4, `order-dlq` 0. Các event đã publish trong lần test này (khi các queue chưa gắn Lambda): lần lượt `order_created`, `order_paid`, `order_cancelled`, `order_shipped` và một event có `eventType` không khớp filter nào (`order_viewed`). Số message của từng queue khớp với kết quả kỳ vọng theo Filter Policy: inventory nhận 2 (created, cancelled), payment nhận 2 (created, paid), email nhận 4 (created, paid, cancelled, shipped), event không khớp không vào queue nào.

### 3.2 Test từng loại event (bước 8)
Publish từng loại `eventType` bằng script và kiểm tra các bản ghi tương ứng trong DynamoDB (ảnh 08): mỗi event chỉ tạo bản ghi cho đúng các consumer theo bảng filter.

### 3.3 Burst 200 event
Lệnh: `python3 scripts/publisher.py --count 200 --type mix` (tỉ lệ 40% created, 30% paid, 20% cancelled, 10% shipped). Đối chiếu số bản ghi trong DynamoDB (ảnh [09_cloudshell_publisher_script.png](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-2/09_cloudshell_publisher_script.png)):

| Consumer | Kỳ vọng từ burst (script in ra) | Bản ghi trong bảng sau burst (quét bảng) |
| :--- | :---: | :---: |
| inventory | 111 | 116 |
| payment | 146 | 151 |
| email | 200 | 207 |
| **Tổng** | **457** | **474** |

Số bản ghi trong bảng sau burst lớn hơn số kỳ vọng 17 bản ghi (5 + 5 + 7). Đây là các bản ghi từ những lần test trước burst (test lọc và test từng loại event) còn nằm trong bảng, vì lệnh quét tính cả toàn bộ bảng (`ScannedCount` = 474). Tổng 474 = 457 + 17, nên không thấy dấu hiệu mất message ở mức tổng. Hạn chế: chưa ghi lại số bản ghi của bảng ngay trước burst nên phần chênh lệch 17 được suy ra, chưa đo trực tiếp. Metric `Throttles` và `ConcurrentExecutions` chưa được thu thập trong lần burst này. Tuần 3 sẽ ghi số bản ghi trước khi chạy và đo throughput, lag từng consumer với burst lớn hơn.

### 3.4 Lỗi giả lập và DLQ
- Gửi 1 event `order_paid` có `simulateFailure = true`; consumer `payment` cố tình báo lỗi.
- Sau khi message vượt số lần nhận cho phép (Maximum receives = 5), message nằm trong `order-dlq` (ảnh [11_sqs_dlq_message_received.png](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-2/11_sqs_dlq_message_received.png)); các queue `inventory`, `payment`, `email` về 0 message.
- Thời gian từ lúc publish tới khi message xuất hiện trong DLQ chưa đo chính xác. Theo dấu thời gian của ảnh, publish lúc khoảng 21:14 và `order-dlq` có 1 message lúc 21:19 ngày 16/12, nên khoảng 5 đến 6 phút. Con số này phù hợp với cấu hình: 5 lần nhận × visibility timeout 60 giây ≈ 300 giây.

### 3.5 Concurrency
Reserved concurrency = 3 đặt thành công (không báo lỗi); xem Bước 7.

---

## 4. Bằng chứng

Thư mục: https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/tree/main/evidence/week-2

| Nội dung | File |
| :--- | :--- |
| SNS subscriptions | [01_sns_subscriptions.png](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-2/01_sns_subscriptions.png) |
| Filter Policy (inventory) | [02_sns_filter_policy_inventory.pngpng.png](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-2/02_sns_filter_policy_inventory.pngpng.png) |
| Số message các queue sau test lọc | [03_sqs_queues_message_filtering.png](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-2/03_sqs_queues_message_filtering.png) |
| DLQ và redrive policy | [04_sqs_dlq_redrive_policy.png](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-2/04_sqs_dlq_redrive_policy.png) |
| Trigger SQS của Lambda inventory | [05_lambda_inventory_trigger_overview.png](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-2/05_lambda_inventory_trigger_overview.png), [06_lambda_inventory_trigger_details.png](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-2/06_lambda_inventory_trigger_details.png) |
| Reserved concurrency (consumer-payment) | [07_lambda_payment_concurrency.png](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-2/07_lambda_payment_concurrency.png) |
| Bản ghi trong DynamoDB | [08_dynamodb_processing_logs.png](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-2/08_dynamodb_processing_logs.png) |
| CloudShell chạy script, burst, đếm bản ghi | [09_cloudshell_publisher_script.png](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-2/09_cloudshell_publisher_script.png) |
| Log CloudWatch của Lambda inventory | [10_cloudwatch_lambda_inventory_logs.pn.png](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-2/10_cloudwatch_lambda_inventory_logs.pn.png) |
| Message trong DLQ | [11_sqs_dlq_message_received.png](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-2/11_sqs_dlq_message_received.png) |
| Tag của tài nguyên | [12_resource_tags.png](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-2/12_resource_tags.png) |
| Giới hạn concurrency của tài khoản (400) | [13_lambda_account_concurrency.png](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-2/13_lambda_account_concurrency.png) |

Mã nguồn và tài liệu: `lambda/consumer.py`, `scripts/publisher.py`, `docs/event-schema.md`.

---

## 5. Vấn đề gặp phải và bài học

- **Message vào DLQ mất khoảng 5 phút.** Nguyên nhân là mỗi lần Lambda thất bại, message chỉ hiện lại sau visibility timeout (60 giây) và phải thất bại đủ 5 lần nhận trước khi được chuyển sang DLQ. Khi test lỗi cần chờ đủ thời gian này; có thể giảm visibility timeout hoặc `maxReceiveCount` khi test để nhanh hơn.
- **Số bản ghi quét từ bảng gồm cả bản ghi của các lần test trước.** Phải ghi lại số bản ghi trước khi burst (hoặc xóa bảng) mới đối chiếu chính xác từng consumer. Sẽ làm đúng cách này ở tuần 3.
- **Dọn dẹp tài nguyên trước khi chụp đủ bằng chứng.** Vì vậy chưa có ảnh `sts get-caller-identity`, ARN của `LabRole`, và ảnh Reserved concurrency của hai function còn lại. Rút kinh nghiệm: kiểm tra danh sách bằng chứng trước khi xóa. Các ảnh này sẽ bổ sung ở tuần 3 khi dựng lại hệ thống bằng CloudFormation.
- **Tên hai file ảnh bằng chứng bị lỗi chính tả** (`02_...pngpng.png` và `10_...pn.png`). Các link trong báo cáo dùng đúng tên file hiện có trong repo.

---

## 6. Worklog tuần 2

| Ngày | Đầu việc đã thực hiện | Số giờ | Dịch vụ / Tài nguyên AWS | Minh chứng | Vấn đề gặp phải & Cách khắc phục |
| :--- | :--- | :---: | :--- | :--- | :--- |
| 16/12/2026 | Chuẩn bị CloudShell; chốt schema và Filter Policy; tạo SNS topic, DLQ, 3 SQS queue, subscription; test lọc; tạo DynamoDB; tạo 3 Lambda, trigger SQS, Reserved concurrency 3; chạy script publisher (từng loại event, burst 200, lỗi giả lập); chụp bằng chứng; dọn dẹp tài nguyên | 4.0 | SNS, SQS, DynamoDB, Lambda, CloudShell, CloudWatch | `evidence/week-2/` ảnh 01–12 | Message vào DLQ mất khoảng 5 phút do visibility timeout × số lần nhận; số bản ghi quét từ bảng gồm cả bản ghi test trước |
| 17/12/2026 | Sắp xếp và đẩy ảnh bằng chứng, code và tài liệu lên GitHub | 2.0 | GitHub | Repo, thư mục `evidence/week-2/` | Hai file ảnh bị lỗi chính tả tên, dùng đúng tên hiện có trong link |
| 18/12/2026 | Đối chiếu số liệu với ảnh, viết báo cáo tuần 2 | 2.0 | — | Báo cáo này | — |
| **Tổng** | | **8.0** | | | **Đạt tối thiểu 8.0 giờ/tuần** |



---

## 7. Kế hoạch tuần 3

Mục tiêu: tích hợp, bảo mật, giám sát và tự động hóa bằng CloudFormation.

1. Viết **một template CloudFormation duy nhất** gồm: SNS topic, 3 SQS queue, DLQ, 3 Lambda (tham chiếu `LabRole` bằng ARN), Event Source Mapping, DynamoDB, alarm; **tham số Filter Policy** cho từng queue. Dựng lại toàn bộ hệ thống từ template và chụp bổ sung các bằng chứng còn thiếu (`sts get-caller-identity`, `LabRole`, Reserved concurrency của cả 3 function).
2. Tạo CloudWatch alarm trên số message của DLQ (`ApproximateNumberOfMessagesVisible > 0`) và SNS topic `dlq-alert` gửi email cảnh báo; kiểm thử bằng lỗi giả lập.
3. Burst test 1.000–5.000 event: ghi số bản ghi bảng trước khi chạy, đo throughput và lag từng consumer (`ApproximateAgeOfOldestMessage`, `NumberOfMessagesSent`), thu thập `Throttles` và `ConcurrentExecutions`; đối chiếu không mất message.
4. Tài liệu hóa hành vi retry/DLQ khi lỗi giả lập (visibility timeout, `maxReceiveCount`, thời gian tới DLQ được đo bằng dấu thời gian).
5. Bảo mật: kiểm tra queue policy giới hạn theo `aws:SourceArn`, bật mã hóa, không để lộ credential; bổ sung README (cách deploy và cleanup).
6. Tạo CloudWatch dashboard; commit đều trong tuần; ghi worklog (tối thiểu 8 giờ); dọn dẹp sau mỗi buổi và giữ bằng chứng trước khi xóa.
